"""HTTP transport for the Systemair SAVE Connect 2.0 web API.

Connect 2.0 units that do not expose Modbus TCP can still be reached over
their built-in web interface on port 80. The API takes register numbers in a
JSON-like query string::

    GET /mread?{"<register>":1,"<register>":1,...}
    GET /mwrite?{"<register>":<value>}

This module exposes the same public interface as ``ModbusTcpClient``
(``read_register_map``, ``read_ascii_registers``, ``write_register``,
``write_0_1c`` and ``async_close``) so the coordinator and entity platforms
need no transport-specific code.

Verified on IAM SW 1.4.0:
- /mread and /mwrite need no authentication.
- Keys are the same client offsets used by the model register maps
  (documented register - 1).
- uint32 is low word at address, high word at address + 1.
- Values are unsigned words; int16 registers need two's-complement decoding.
- There are no structured error responses: unknown addresses return 0,
  malformed JSON returns {}, and keys above 65535 wrap modulo 65536.
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from typing import Any

import aiohttp
import yarl

from .models.save import SaveModel
from .write_guard import WriteRejected, raw_0_1c, validate_write

_LOGGER = logging.getLogger(__name__)

# The unit's embedded web server is small: serialize requests, pace them and
# batch reads conservatively.
MAX_REGISTERS_PER_REQUEST = 40
REQUEST_TIMEOUT_S = 20
PACING_S = 1.0
MB_DISCONNECTED_RETRY_DELAY_S = 2.0
# Real responses are under 2 KB. Cap them so a hostile or broken device
# cannot exhaust memory (also bounds a gzip bomb, since aiohttp decompresses
# before the body is returned).
MAX_RESPONSE_BYTES = 64 * 1024

# SAVE model-text block start (0-based, PDF 8021).
SAVE_MODEL_TEXT_ADDRESS = SaveModel.ADDR_SYSTEM_MODEL_TEXT


async def _read_capped(response, limit: int) -> bytes | None:
    """Read the whole body, but never more than ``limit`` bytes.

    A single ``content.read(n)`` returns as soon as *some* data has arrived,
    so a reply split over several TCP segments was cut short. Read until the
    stream ends (``b""``). Returns None when the body exceeds ``limit``.
    """
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await response.content.read(limit + 1 - total)
        if not chunk:
            return b"".join(chunks)
        chunks.append(chunk)
        total += len(chunk)
        if total > limit:
            return None


class HttpModbusClient:
    """Async client for the SAVE Connect 2.0 HTTP register API.

    Interface-compatible with ``ModbusTcpClient`` for the methods used by the
    coordinator and the entity platforms.
    """

    def __init__(
        self,
        host: str,
        port: int,
        session: aiohttp.ClientSession | None = None,
    ) -> None:
        """Create the client.

        ``session`` should be Home Assistant's shared session
        (``async_get_clientsession(hass)``). It is never closed here. Without
        one, a private session is created and closed in ``async_close``.
        The HTTP API is pre-addressed and unauthenticated, so there is no
        slave id and no password.
        """
        self.host = host
        self.port = int(port)
        self._shared_session = session
        # Build with yarl so a crafted host cannot inject userinfo or a path
        # into the request target.
        self._base_url = yarl.URL.build(
            scheme="http", host=self.host, port=self.port
        )
        self._session: aiohttp.ClientSession | None = None
        self._lock = asyncio.Lock()
        self._last_request_at: float | None = None

    # ----------------------------
    # Session and request plumbing
    # ----------------------------

    def _ensure_session(self) -> aiohttp.ClientSession:
        if self._shared_session is not None:
            return self._shared_session
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession()
        return self._session

    async def _pace(self) -> None:
        """Keep at least PACING_S between requests to protect the device."""
        if self._last_request_at is None:
            return
        remaining = PACING_S - (time.monotonic() - self._last_request_at)
        if remaining > 0:
            await asyncio.sleep(remaining)

    async def _request(self, path: str) -> str:
        """GET one API path and return the response body.

        All authentication is applied here. Requests are serialized with a
        lock so the unit's web server never sees concurrent calls.
        """
        async with self._lock:
            for attempt in range(2):
                await self._pace()
                status = 0
                try:
                    # Resolve the session inside the lock: config-flow
                    # validation may close its client while an earlier
                    # instance's request is still finishing.
                    session = self._ensure_session()
                    # /mread and /mwrite need no authentication (verified on
                    # IAM SW 1.4.0; the web-UI password is a client-side gate
                    # only). If a future firmware adds real authentication,
                    # it belongs here.
                    async with session.get(
                        str(self._base_url) + path,
                        allow_redirects=False,
                        timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT_S),
                    ) as response:
                        status = response.status
                        raw = await _read_capped(response, MAX_RESPONSE_BYTES)
                        if raw is None:
                            raise RuntimeError(
                                "Systemair Connect 2.0 response too large "
                                f"({path})"
                            )
                        body = raw.decode("utf-8", errors="replace")
                except (
                    aiohttp.ClientError,
                    asyncio.TimeoutError,
                    ValueError,
                ) as err:
                    raise RuntimeError(
                        f"Systemair Connect 2.0 HTTP request failed ({path}): {err}"
                    ) from err
                finally:
                    self._last_request_at = time.monotonic()

                if status >= 400 or 300 <= status < 400:
                    raise RuntimeError(
                        f"Systemair Connect 2.0 HTTP request failed ({path}): "
                        f"HTTP {status}"
                    )

                if "MB DISCONNECTED" in body.upper():
                    if attempt == 0:
                        _LOGGER.debug(
                            "Connect 2.0 reported 'MB DISCONNECTED' for %s; "
                            "retrying once",
                            path,
                        )
                        await asyncio.sleep(MB_DISCONNECTED_RETRY_DELAY_S)
                        continue
                    raise RuntimeError(
                        f"Systemair Connect 2.0 reported 'MB DISCONNECTED' ({path})"
                    )

                return body

        raise RuntimeError(  # pragma: no cover - loop always returns or raises
            f"Systemair Connect 2.0 HTTP request failed ({path})"
        )

    # ----------------------------
    # Register address mapping
    # ----------------------------

    def _register_key(self, address: int) -> int:
        """Return the register number used on the wire for a client address.

        Verified against nornverk (their ``register - 1`` equals our address)
        and against the live device: keys are the model addresses unchanged.
        """
        return address

    @staticmethod
    def _valid_addresses(addresses: list[int]) -> list[int]:
        """Keep only integer addresses in 0..65535.

        The device silently wraps out-of-range keys modulo 65536, so an
        invalid address must never reach the wire.
        """
        return [
            address
            for address in addresses
            if type(address) is int and 0 <= address <= 65535
        ]

    def _read_path(self, addresses: list[int]) -> str:
        query = ",".join(
            f"%22{self._register_key(address)}%22:1"
            for address in sorted(set(addresses))
        )
        return f"/mread?{{{query}}}"

    def _write_path(self, address: int, value: int) -> str:
        return f"/mwrite?{{%22{self._register_key(address)}%22:{value}}}"

    # ----------------------------
    # Read helpers
    # ----------------------------

    @staticmethod
    def _reg_len(data_type: str) -> int:
        return 2 if data_type == "uint32" else 1

    async def _read_words(self, addresses: list[int]) -> dict[int, int]:
        """Read raw word values keyed by register address."""
        addresses = self._valid_addresses(addresses)
        if not addresses:
            return {}
        body = await self._request(self._read_path(addresses))
        try:
            payload = json.loads(body)
        except (TypeError, ValueError) as err:
            raise RuntimeError(
                f"Connect 2.0 returned a non-JSON read response: {body[:80]!r}"
            ) from err
        if not isinstance(payload, dict):
            raise RuntimeError(
                f"Connect 2.0 returned an unexpected read response: {body[:80]!r}"
            )

        words: dict[int, int] = {}
        for key, value in payload.items():
            # Only whole numbers are register values. Reject booleans and
            # decimals instead of truncating them (1.9 -> 1, true -> 1).
            if isinstance(value, bool):
                continue
            if isinstance(value, float):
                if not value.is_integer():
                    continue
                value = int(value)
            try:
                word = int(value)
                address = int(key)
            except (TypeError, ValueError):
                continue
            # A register is 16 bits. The API may send signed values (e.g.
            # -50 for -5.0 °C), so accept -32768..65535. Anything outside is
            # not a valid register value and is treated as missing instead
            # of being masked into a wrong number (65536 would become 0).
            if not -0x8000 <= word <= 0xFFFF:
                _LOGGER.debug("Connect 2.0 register %s: ignoring out-of-range value %r", key, value)
                continue
            words[address] = word
        return words

    def _decode_register(
        self, register: dict[str, Any], words: dict[int, int]
    ) -> Any | None:
        """Decode one register definition from raw words, or None if missing."""
        address = int(register["address"])
        data_type = register.get("data_type", "int16")
        try:
            if data_type == "uint32":
                # Systemair uses L/H register pairs: addr=low, addr+1=high.
                low = words[address] & 0xFFFF
                high = words[address + 1] & 0xFFFF
                raw = (high << 16) | low
            elif data_type == "uint16":
                raw = words[address] & 0xFFFF
            else:  # int16
                raw = words[address] & 0xFFFF
                if raw >= 0x8000:
                    raw -= 0x10000
        except KeyError:
            return None

        scale = float(register.get("scale", 1.0) or 1.0)
        offset = float(register.get("offset", 0.0) or 0.0)
        value: Any = raw * scale + offset

        precision = register.get("precision")
        if precision is not None:
            try:
                value = round(float(value), int(precision))
            except (TypeError, ValueError):
                pass
        return value

    # ----------------------------
    # Public API (matches ModbusTcpClient)
    # ----------------------------

    async def read_register_map(
        self, register_defs: list[dict[str, Any]]
    ) -> dict[str, Any]:
        """Read register definitions and return decoded values by key.

        The HTTP API is pre-addressed and has no FC03/FC04 distinction, so
        ``input_type`` is intentionally ignored. Registers missing from a
        response (or from a failed batch) are skipped instead of failing the
        whole poll, matching the Modbus TCP behaviour.
        """
        results: dict[str, Any] = {}
        if not register_defs:
            return results

        defs_sorted = sorted(register_defs, key=lambda d: int(d["address"]))

        # Batch by word count so a uint32 pair always stays in one request.
        batches: list[list[dict[str, Any]]] = []
        batch: list[dict[str, Any]] = []
        batch_words = 0
        for register in defs_sorted:
            width = self._reg_len(register.get("data_type", "int16"))
            if batch and batch_words + width > MAX_REGISTERS_PER_REQUEST:
                batches.append(batch)
                batch = []
                batch_words = 0
            batch.append(register)
            batch_words += width
        if batch:
            batches.append(batch)

        for register_batch in batches:
            addresses = sorted(
                {
                    int(register["address"]) + offset
                    for register in register_batch
                    for offset in range(
                        self._reg_len(register.get("data_type", "int16"))
                    )
                }
            )
            try:
                words = await self._read_words(addresses)
            except RuntimeError as err:
                _LOGGER.debug(
                    "Connect 2.0 read failed for registers %s..%s: %s",
                    addresses[0],
                    addresses[-1],
                    err,
                )
                continue

            for register in register_batch:
                key = register.get("key")
                if not key:
                    continue
                value = self._decode_register(register, words)
                if value is not None:
                    results[key] = value

        # A dead device answers every batch with nothing; make that visible
        # instead of returning a fake-success empty poll. Partial results are
        # still returned normally.
        if not results:
            raise RuntimeError("Systemair Connect 2.0 returned no register data")
        return results

    async def read_unit_version(self) -> dict:
        """Return the parsed JSON from ``/unit_version``.

        The device exposes its model name in ``MB Model`` (e.g.
        ``"SAVE VTR 250"``). Raises RuntimeError on a non-JSON response.
        """
        body = await self._request("/unit_version")
        try:
            payload = json.loads(body)
        except (TypeError, ValueError) as err:
            raise RuntimeError(
                f"Connect 2.0 returned a non-JSON /unit_version response: "
                f"{body[:80]!r}"
            ) from err
        if not isinstance(payload, dict):
            raise RuntimeError(
                f"Connect 2.0 returned an unexpected /unit_version response: "
                f"{body[:80]!r}"
            )
        return payload

    async def _read_model_text(self) -> str | None:
        """Return the model name from /unit_version, or None if unavailable."""
        try:
            version = await self.read_unit_version()
        except RuntimeError as err:
            _LOGGER.debug("Connect 2.0 /unit_version unavailable: %s", err)
            return None

        model = version.get("MB Model")
        if not isinstance(model, str):
            return None
        model = model.strip()
        if not model or not all(char.isprintable() for char in model):
            return None
        return model

    async def read_ascii_registers(self, address: int, count: int) -> str | None:
        """Read ASCII text encoded as one character per register.

        The SAVE model-text block (address 8020) is answered from
        ``/unit_version`` -> ``"MB Model"``; the register-based ASCII read is
        only a fallback. Returns None on a failed read or invalid character
        data. Strictly read-only.
        """
        if not 1 <= count <= 125:
            raise ValueError("count must be between 1 and 125")

        if address == SAVE_MODEL_TEXT_ADDRESS:
            model_text = await self._read_model_text()
            if model_text is not None:
                return model_text

        words: dict[int, int] = {}
        for start in range(0, count, MAX_REGISTERS_PER_REQUEST):
            size = min(MAX_REGISTERS_PER_REQUEST, count - start)
            chunk = [address + start + offset for offset in range(size)]
            try:
                words.update(await self._read_words(chunk))
            except RuntimeError as err:
                _LOGGER.debug(
                    "Connect 2.0 ASCII register read failed @%s len=%s: %s",
                    address + start,
                    size,
                    err,
                )
                return None

        try:
            values = [words[address + offset] for offset in range(count)]
        except KeyError:
            return None

        if any(value < 0 or value > 127 for value in values):
            return None
        text = "".join(chr(value) for value in values if value != 0).strip()
        if not text or any(not char.isprintable() for char in text):
            return None
        return text

    # ----------------------------
    # Writes
    # ----------------------------

    async def write_register(self, address: int, value: int) -> None:
        """Write one holding register; same write contract as TCP and RTU."""
        # Connect 2.0 is SAVE only.
        validate_write(SaveModel.model_id, address, value)

        # The device has no structured error responses: it can answer OK,
        # ERROR, WRITE TMO, RESPONSE TMO, EMPTY, or MB disconnected. Only an
        # exact "OK" means the write was accepted.
        body = await self._request(self._write_path(address, value))
        if body.strip() != "OK":
            raise RuntimeError(
                f"Connect 2.0 HTTP write failed @ {address} = {value}: "
                f"{body.strip()[:80]!r}"
            )

    async def write_coil(self, address: int, value: bool) -> None:
        """Coil writes are not possible: the Connect 2.0 HTTP API is register-only."""
        raise WriteRejected(
            f"Coil writes are not supported by the Connect 2.0 HTTP API (coil {address})"
        )

    async def write_0_1c(self, address: int, temp_c: float) -> None:
        """Write a temperature value in 0.1 °C units (e.g. 21.5 °C -> 215)."""
        await self.write_register(address, raw_0_1c(temp_c))

    # ----------------------------
    # Client lifecycle
    # ----------------------------

    async def async_close(self) -> None:
        """Close the private session, if any. A shared session is left open."""
        session, self._session = self._session, None
        if session is not None and not session.closed:
            await session.close()
