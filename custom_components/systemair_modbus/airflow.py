"""Resolve nominal SAVE airflow from the detected model, not the transport."""
from __future__ import annotations
import re
from .const import UNIT_MODEL_QV_MAX


def _normalize_model(name: str) -> str:
    """Return a comparable model key.

    Units report the model in different ways, for example ``VTR 500``,
    ``SAVE VSR 500`` or ``SAVE VTR 250`` (table key ``VTR 250/B``). Ignore
    case, spaces and punctuation, a leading ``SAVE`` and a trailing ``/B``.
    """
    normalized = re.sub(r"[^A-Z0-9]", "", name.upper())
    if normalized.startswith("SAVE"):
        normalized = normalized[len("SAVE"):]
    if len(normalized) >= 2 and normalized.endswith("B") and normalized[-2].isdigit():
        normalized = normalized[:-1]
    return normalized


def resolve_qv_max(model_text: str | None, override: str | None = None) -> int | None:
    if override and override in UNIT_MODEL_QV_MAX:
        return UNIT_MODEL_QV_MAX[override]
    if not isinstance(model_text, str):
        return None
    normalized = _normalize_model(model_text)
    if not normalized:
        return None
    matches = [(name, value) for name, value in UNIT_MODEL_QV_MAX.items()
               if value is not None and _normalize_model(name) == normalized]
    return matches[0][1] if len(matches) == 1 else None


def update_save_airflow(model, model_text: str | None, override: str | None = None) -> None:
    if getattr(model, "model_id", None) == "save":
        model._qv_max = resolve_qv_max(model_text, override)
