from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .models.cd4 import legacy_controller_generation


STOP_ALLOWED_KEY = "fan_manual_stop_allowed_register"


def manual_stop_allowed(data: dict | None) -> bool:
    """One rule for every entity: stop only when the unit reports exactly 1.

    SAVE REG_FAN_MANUAL_STOP_ALLOWED (code 1352) / CD4 (code 113).
    Missing, unreadable or any other value means *not allowed*.
    """
    raw = (data or {}).get(STOP_ALLOWED_KEY)
    try:
        # Exactly 1: a value like 1.5 must not count as "allowed".
        return float(raw) == 1.0
    except (TypeError, ValueError):
        return False


class SystemairBaseEntity(CoordinatorEntity):
    """Base entity for Systemair Modbus."""

    _attr_has_entity_name = True

    def __init__(self, entry: ConfigEntry, coordinator) -> None:
        super().__init__(coordinator)
        self._entry = entry

        # Device name is fixed at setup (unchanged behaviour); the model is
        # refreshed from live data in device_info below.
        self._device_name = self._device_model_name(coordinator.data or {})
        self._attr_device_info = self._build_device_info(model=None)

    def _device_model_name(self, data: dict) -> str:
        model = self.coordinator.model
        if getattr(model, "model_id", None) == "legacy_cd4":
            return model.device_model_name(
                data.get("system_type"),
                controller_generation=legacy_controller_generation(data),
            )
        return model.device_model_name(data.get("system_type"))

    def _controller_version(self, data: dict) -> str | None:
        model = self.coordinator.model
        if getattr(model, "model_id", None) != "legacy_cd4":
            return None
        return data.get("controller_version")

    def _stop_allowed(self) -> bool:
        """Whether the unit currently allows manual fan stop (live value)."""
        return manual_stop_allowed(self.coordinator.data)

    def _build_device_info(self, model: str | None, sw_version: str | None = None) -> DeviceInfo:
        """Build DeviceInfo from scratch.

        DeviceInfo is a dataclass in newer Home Assistant versions; copying it
        with dict() or unpacking it is deprecated (stops working in 2027.12).
        Building a new instance works on all supported versions.
        """
        kwargs = {
            "identifiers": {(DOMAIN, self._entry.entry_id)},
            "manufacturer": "Systemair",
            "name": self._device_name,
        }
        if model is not None:
            kwargs["model"] = model
        if sw_version is not None:
            kwargs["sw_version"] = sw_version
        return DeviceInfo(**kwargs)

    @property
    def device_info(self) -> DeviceInfo:
        """Expose the detected legacy or SAVE system type as device model."""
        model = self.coordinator.model
        if getattr(model, "model_id", None) in ("legacy_cd4", "save"):
            data = self.coordinator.data or {}
            return self._build_device_info(
                self._device_model_name(data),
                sw_version=self._controller_version(data),
            )
        return self._attr_device_info
