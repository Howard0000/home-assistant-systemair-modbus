"""Single write contract shared by all transports (Modbus TCP, RTU, HTTP).

All addresses are 0-based (PDF number - 1), like the rest of the integration.
The contract itself lives in each model's WRITE_SPECS.
"""
from __future__ import annotations

from homeassistant.exceptions import ServiceValidationError

from .models.cd4 import Cd4Model
from .models.save import SaveModel, WriteSpec

_SPECS: dict[str, dict[int, WriteSpec]] = {
    SaveModel.model_id: SaveModel.WRITE_SPECS,
    Cd4Model.model_id: Cd4Model.WRITE_SPECS,
}

# Coil write contract per model: the set of writable 0-based coil offsets.
# SAVE exposes no writable coils through this integration.
_COIL_SPECS: dict[str, frozenset[int]] = {
    SaveModel.model_id: frozenset(),
    Cd4Model.model_id: Cd4Model.WRITABLE_COILS,
}


class WriteRejected(ServiceValidationError, ValueError):
    """A write that the unit would not accept; nothing was sent."""


def write_specs(model_id: str) -> dict[int, WriteSpec]:
    try:
        return _SPECS[model_id]
    except KeyError:
        raise WriteRejected(f"Unknown model for writes: {model_id!r}") from None


def writable_addresses(model_id: str) -> frozenset[int]:
    return frozenset(write_specs(model_id))


def is_command(model_id: str, address: int) -> bool:
    spec = write_specs(model_id).get(address)
    return bool(spec and spec.command)


def writable_coils(model_id: str) -> frozenset[int]:
    try:
        return _COIL_SPECS[model_id]
    except KeyError:
        raise WriteRejected(f"Unknown model for coil writes: {model_id!r}") from None


def validate_coil_write(model_id: str, address: int) -> None:
    """Raise WriteRejected unless the coil is writable for this model."""
    if type(address) is not int:
        raise WriteRejected(f"Modbus coil write address not permitted: {address!r}")
    if address not in writable_coils(model_id):
        raise WriteRejected(f"Modbus coil write address not permitted: {address!r}")


def validate_write(model_id: str, address: int, value: int) -> WriteSpec:
    """Raise WriteRejected unless (address, raw value) is within the contract."""
    if type(address) is not int:
        raise WriteRejected(f"Modbus write address not permitted: {address!r}")
    spec = write_specs(model_id).get(address)
    if spec is None:
        raise WriteRejected(f"Modbus write address not permitted: {address!r}")
    if type(value) is not int or not 0 <= value <= 65535:
        raise WriteRejected(f"Invalid FC06 unsigned word: {value!r}")
    if not spec.accepts(value):
        if spec.scale != 1.0:
            shown = f"{value * spec.scale:g} (allowed {spec.native_min:g}–{spec.native_max:g})"
        elif spec.allowed is not None:
            shown = f"{value} (allowed {sorted(spec.allowed)})"
        else:
            shown = f"{value} (allowed {spec.raw_min}–{spec.raw_max})"
        raise WriteRejected(f"Value not accepted by the unit for register {address}: {shown}")
    return spec


def raw_0_1c(temp_c: float) -> int:
    """Convert °C to 0.1 °C raw; reject values that are not whole tenths."""
    value = float(temp_c)
    raw = round(value * 10.0)
    if abs(raw / 10.0 - value) > 0.001:
        raise WriteRejected("Temperature must use 0.1 °C increments")
    return raw
