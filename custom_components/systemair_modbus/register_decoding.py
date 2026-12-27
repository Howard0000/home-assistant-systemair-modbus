"""Shared value decoding helpers for Systemair register transports."""

from __future__ import annotations

from typing import Any


def scaled_register_value(
    raw: int,
    scale: Any = 1.0,
    offset: Any = 0.0,
    precision: Any = None,
) -> int | float:
    """Apply register scaling without needlessly turning integers into floats."""
    scale_value = float(1.0 if scale is None else scale)
    offset_value = float(0.0 if offset is None else offset)

    value: int | float
    if scale_value.is_integer() and offset_value.is_integer():
        value = raw * int(scale_value) + int(offset_value)
    else:
        value = raw * scale_value + offset_value

    if precision is not None:
        try:
            precision_value = int(precision)
            value = round(float(value), precision_value)
            if precision_value == 0:
                value = int(value)
        except (TypeError, ValueError, OverflowError):
            pass
    return value


def register_display_precision(
    scale: Any = 1.0,
    offset: Any = 0.0,
    precision: Any = None,
) -> int | None:
    """Return the precision a numeric register sensor should suggest in HA."""
    if precision is not None:
        try:
            return int(precision)
        except (TypeError, ValueError):
            return None

    try:
        scale_value = float(1.0 if scale is None else scale)
        offset_value = float(0.0 if offset is None else offset)
    except (TypeError, ValueError):
        return None

    if scale_value.is_integer() and offset_value.is_integer():
        return 0
    return None
