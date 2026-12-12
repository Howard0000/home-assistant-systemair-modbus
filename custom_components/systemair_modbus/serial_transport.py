"""Modbus RTU serial Modbus transport with validated FC06 writes."""
from __future__ import annotations
import asyncio
from modbus_connection import ModbusSerialParams
from homeassistant.components.modbus import async_get_unit
from homeassistant.exceptions import HomeAssistantError

from .write_guard import is_command, raw_0_1c, validate_coil_write, validate_write

def _no_response_error(exc: Exception) -> HomeAssistantError | None:
    """Turn a timeout / lost link into a clear user-facing error."""
    name = type(exc).__name__.lower()
    message = str(exc).lower()
    if isinstance(exc, TimeoutError) or "timeout" in name or "timeout" in message or "connection lost" in message:
        return HomeAssistantError(f"Modbus RTU: no response from the unit ({exc})")
    return None


class SerialModbusTransport:
    """Serialize RTU reads and validated, allowlisted writes."""
    def __init__(self, hass, entry):
        data = entry.data
        params = ModbusSerialParams(
            device=data["serial_device"], baudrate=int(data["baudrate"]),
            parity=data["parity"], stopbits=int(data["stopbits"]),
            bytesize=8, framer="rtu",
        )
        self._unit = async_get_unit(hass, entry, params, int(entry.options.get("slave", data["slave"])))
        self._io_lock = asyncio.Lock()
        self._model_id = entry.data.get("model", "save")

    async def write_register(self, address: int, value: int) -> None:
        """FC06, serialized with reads; only writes allowed by the model write contract."""
        validate_write(self._model_id, address, value)
        try:
            await self._write_register_locked(address, value)
        except HomeAssistantError:
            raise
        except Exception as exc:
            friendly = _no_response_error(exc)
            if friendly is not None:
                raise friendly from exc
            raise

    async def _write_register_locked(self, address: int, value: int) -> None:
        async with self._io_lock:
            response = await self._unit.write_register(address, value)
            if response is False or (hasattr(response, "isError") and response.isError()):
                raise RuntimeError(f"Modbus RTU FC06 failed at {address}: {response!r}")
            # Command registers may change asynchronously and are not expected to echo.
            if not is_command(self._model_id, address):
                verify = await self._unit.read_holding_registers(address, 1)
                if (not isinstance(verify, (list, tuple)) or len(verify) != 1
                        or int(verify[0]) != value):
                    raise RuntimeError(f"Modbus RTU readback mismatch at {address}: expected {value}, got {verify!r}")

    async def write_coil(self, address: int, value: bool) -> None:
        """FC05, serialized with reads; only coils allowed by the model write contract."""
        validate_coil_write(self._model_id, address)
        try:
            async with self._io_lock:
                response = await self._unit.write_coil(address, bool(value))
        except Exception as exc:
            friendly = _no_response_error(exc)
            if friendly is not None:
                raise friendly from exc
            raise
        if response is False or (hasattr(response, "isError") and response.isError()):
            raise RuntimeError(f"Modbus RTU FC05 failed at {address}: {response!r}")
        # No readback: coil activation state is not readable
        # (CD4 REG_DI_ALL reads back physical inputs, not activations).

    async def write_0_1c(self, address: int, value: float) -> None:
        await self.write_register(address, raw_0_1c(value))

    async def read_ascii_registers(self, address: int, count: int) -> str | None:
        """Read SAVE model text using the same decoding rules as TCP.

        Read contiguous chunks of at most 12 words; never write registers.
        """
        if not 1 <= count <= 125:
            raise ValueError("count must be between 1 and 125")
        words = []
        async with self._io_lock:
            for start in range(address, address + count, 12):
                size = min(12, address + count - start)
                part = await self._unit.read_holding_registers(start, size)
                if not isinstance(part, (list, tuple)) or len(part) != size:
                    return None
                words.extend(int(value) for value in part)
        if any(value < 0 or value > 127 for value in words):
            return None
        result = "".join(chr(value) for value in words if value != 0).strip()
        if not result or any(not char.isprintable() for char in result):
            return None
        return result

    async def read_register(self, reg):
        """One bounded read; never writes and never retries at this layer."""
        count = 2 if reg.data_type == "uint32" else 1
        async with self._io_lock:
            if reg.input_type == "input":
                words = await self._unit.read_input_registers(reg.address, count)
            else:
                words = await self._unit.read_holding_registers(reg.address, count)
        if not isinstance(words, (list, tuple)) or len(words) != count:
            raise ValueError(f"Unexpected response at {reg.address}: {words!r}")
        if reg.data_type == "uint32":
            raw = ((int(words[1]) & 0xffff) << 16) | (int(words[0]) & 0xffff)
        else:
            raw = int(words[0]) & 0xffff
            if reg.data_type == "int16" and raw >= 0x8000:
                raw -= 0x10000
        value = raw * reg.scale + reg.offset
        return round(value, reg.precision) if reg.precision is not None else value

    async def read_block(self, regs):
        """Read one contiguous, same-function block and decode each register."""
        if not regs:
            return {}
        start = regs[0].address
        count = sum(2 if r.data_type == "uint32" else 1 for r in regs)
        async with self._io_lock:
            if regs[0].input_type == "input":
                words = await self._unit.read_input_registers(start, count)
            else:
                words = await self._unit.read_holding_registers(start, count)
        if not isinstance(words, (list, tuple)) or len(words) != count:
            raise ValueError(f"Unexpected Modbus RTU block response at {start}: {words!r}")
        result = {}
        index = 0
        for reg in regs:
            width = 2 if reg.data_type == "uint32" else 1
            if reg.data_type == "uint32":
                raw = ((int(words[index + 1]) & 0xffff) << 16) | (int(words[index]) & 0xffff)
            else:
                raw = int(words[index]) & 0xffff
                if reg.data_type == "int16" and raw >= 0x8000:
                    raw -= 0x10000
            value = raw * reg.scale + reg.offset
            result[reg.key] = round(value, reg.precision) if reg.precision is not None else value
            index += width
        return result
