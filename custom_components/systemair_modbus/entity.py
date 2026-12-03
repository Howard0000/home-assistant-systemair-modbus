from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN


class SystemairBaseEntity(CoordinatorEntity):
    """Base entity for Systemair Modbus."""

    _attr_has_entity_name = True

    def __init__(self, entry: ConfigEntry, coordinator) -> None:
        super().__init__(coordinator)
        self._entry = entry

        # Device name is fixed at setup (unchanged behaviour); the model is
        # refreshed from live data in device_info below.
        self._device_name = coordinator.model.device_model_name(
            (coordinator.data or {}).get("system_type")
        )
        self._attr_device_info = self._build_device_info(model=None)

    def _build_device_info(self, model: str | None) -> DeviceInfo:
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
        return DeviceInfo(**kwargs)

    @property
    def device_info(self) -> DeviceInfo:
        """Expose the detected CD4 or SAVE system type as device model."""
        model = self.coordinator.model
        if getattr(model, "model_id", None) in ("legacy_cd4", "save"):
            data = self.coordinator.data or {}
            return self._build_device_info(model.device_model_name(data.get("system_type")))
        return self._attr_device_info
