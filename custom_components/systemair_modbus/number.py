"""Number platform for Systemair Modbus."""
from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.const import UnitOfTime

from .const import DOMAIN
from .entity import SystemairBaseEntity


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities) -> None:
    data = hass.data[DOMAIN][entry.entry_id]
    coordinator = data["coordinator"]
    client = data["client"]
    model = coordinator.model

    entities = [
            # Varigheter / offset
            IntNumber(entry, coordinator, client, "holiday_mode_duration", model.ADDR_HOLIDAY_DURATION_DAYS, *_limits(model, model.ADDR_HOLIDAY_DURATION_DAYS), 1, unit=UnitOfTime.DAYS),
            IntNumber(entry, coordinator, client, "away_mode_duration", model.ADDR_AWAY_DURATION_HOURS, *_limits(model, model.ADDR_AWAY_DURATION_HOURS), 1, unit=UnitOfTime.HOURS),
            IntNumber(entry, coordinator, client, "crowded_mode_duration", model.ADDR_CROWDED_DURATION_HOURS, *_limits(model, model.ADDR_CROWDED_DURATION_HOURS), 1, unit=UnitOfTime.HOURS),
            IntNumber(entry, coordinator, client, "refresh_mode_duration", model.ADDR_REFRESH_DURATION_MINUTES, *_limits(model, model.ADDR_REFRESH_DURATION_MINUTES), 1, unit=UnitOfTime.MINUTES),
            Temp01CNumber(entry, coordinator, client, "eco_heat_offset", model.ADDR_ECO_HEAT_OFFSET_0_1C, *_limits(model, model.ADDR_ECO_HEAT_OFFSET_0_1C), 0.5, unit="°C"),
            Temp01CNumber(entry, coordinator, client, "supply_air_setpoint", model.ADDR_SUPPLY_AIR_SETPOINT_0_1C, *_limits(model, model.ADDR_SUPPLY_AIR_SETPOINT_0_1C), 0.5, unit="°C"),
            IntNumber(entry, coordinator, client, "filter_replacement_period", model.ADDR_FILTER_REPLACEMENT_PERIOD, *_limits(model, model.ADDR_FILTER_REPLACEMENT_PERIOD), 1, unit=None),

            # Free cooling
            Temp01CNumber(entry, coordinator, client, "free_cooling_daytime_min_temp", model.ADDR_FREE_COOLING_DAY_MIN_0_1C, *_limits(model, model.ADDR_FREE_COOLING_DAY_MIN_0_1C), 0.5, unit="°C"),
            Temp01CNumber(entry, coordinator, client, "free_cooling_night_high_limit", model.ADDR_FREE_COOLING_NIGHT_HIGH_0_1C, *_limits(model, model.ADDR_FREE_COOLING_NIGHT_HIGH_0_1C), 0.5, unit="°C"),
            Temp01CNumber(entry, coordinator, client, "free_cooling_night_low_limit", model.ADDR_FREE_COOLING_NIGHT_LOW_0_1C, *_limits(model, model.ADDR_FREE_COOLING_NIGHT_LOW_0_1C), 0.5, unit="°C"),
            Temp01CNumber(entry, coordinator, client, "free_cooling_room_cancel_temp", model.ADDR_FREE_COOLING_ROOM_CANCEL_0_1C, *_limits(model, model.ADDR_FREE_COOLING_ROOM_CANCEL_0_1C), 0.5, unit="°C"),

            IntNumber(entry, coordinator, client, "free_cooling_start_time_h", model.ADDR_FREE_COOLING_START_H, *_limits(model, model.ADDR_FREE_COOLING_START_H), 1, unit=UnitOfTime.HOURS),
            IntNumber(entry, coordinator, client, "free_cooling_start_time_m", model.ADDR_FREE_COOLING_START_M, *_limits(model, model.ADDR_FREE_COOLING_START_M), 1, unit=UnitOfTime.MINUTES),
            IntNumber(entry, coordinator, client, "free_cooling_end_time_h", model.ADDR_FREE_COOLING_END_H, *_limits(model, model.ADDR_FREE_COOLING_END_H), 1, unit=UnitOfTime.HOURS),
            IntNumber(entry, coordinator, client, "free_cooling_end_time_m", model.ADDR_FREE_COOLING_END_M, *_limits(model, model.ADDR_FREE_COOLING_END_M), 1, unit=UnitOfTime.MINUTES),
    ]

    # Fireplace duration is available on SAVE controllers only.
    if getattr(model, "model_id", None) == "save":
        entities.append(
            IntNumber(entry, coordinator, client, "fireplace_mode_duration", model.ADDR_FIREPLACE_DURATION_MINUTES, *_limits(model, model.ADDR_FIREPLACE_DURATION_MINUTES), 1, unit=UnitOfTime.MINUTES)
        )

    async_add_entities(entities)



def _limits(model, address: int) -> tuple[float, float]:
    """Entity min/max from the model write contract (single source)."""
    spec = model.WRITE_SPECS[address]
    return spec.native_min, spec.native_max

class _BaseNumber(SystemairBaseEntity, NumberEntity):
    def __init__(self, entry: ConfigEntry, coordinator, client, key: str, address: int, unit: str | None) -> None:
        super().__init__(entry, coordinator)
        self._client = client
        self._key = key
        self._address = address

        self._attr_unique_id = f"{entry.entry_id}_{key}_number"
        self._attr_translation_key = key
        self._attr_entity_category = EntityCategory.CONFIG
        self._attr_mode = NumberMode.BOX
        if unit:
            self._attr_native_unit_of_measurement = unit

    @property
    def native_value(self):
        # Values are read from the coordinator register map
        return self.coordinator.data.get(self._key)


class IntNumber(_BaseNumber):
    def __init__(self, entry, coordinator, client, key: str, address: int, min_v: int, max_v: int, step: int, unit: str | None):
        super().__init__(entry, coordinator, client, key, address, unit)
        self._attr_native_min_value = float(min_v)
        self._attr_native_max_value = float(max_v)
        self._attr_native_step = float(step)

    async def async_set_native_value(self, value: float) -> None:
        await self._client.write_register(self._address, int(round(value)))
        await self.coordinator.async_request_refresh()


class Temp01CNumber(_BaseNumber):
    def __init__(self, entry, coordinator, client, key: str, address: int, min_v: float, max_v: float, step: float, unit: str | None):
        super().__init__(entry, coordinator, client, key, address, unit)
        self._attr_native_min_value = float(min_v)
        self._attr_native_max_value = float(max_v)
        self._attr_native_step = float(step)

    async def async_set_native_value(self, value: float) -> None:
        await self._client.write_0_1c(self._address, float(value))
        await self.coordinator.async_request_refresh()