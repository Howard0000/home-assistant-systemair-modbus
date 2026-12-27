"""Sensor platform for Systemair Modbus."""
from __future__ import annotations

import re
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory

from .const import DOMAIN
from .entity import SystemairBaseEntity
from .models.cd4 import (
    CD3_ENTITY_ALARM_BITS,
    CD4_ALARM_BITS,
    CD4_ONLY_REGISTER_KEYS,
    LEGACY_GENERATION_CD3,
    legacy_controller_generation,
)
from .register_decoding import register_display_precision


# Prefixes we want to strip from internal keys to make nicer names/object_ids.
# Keep order from most specific to least specific.
_STRIP_PREFIXES: tuple[str, ...] = (
    "systemair_save_",
    "save_",
    "systemair_",
)


def _strip_prefixes(key: str) -> str:
    """Strip known prefixes from a key and return the remainder."""
    s = key.strip()
    for prefix in _STRIP_PREFIXES:
        if s.startswith(prefix):
            return s[len(prefix) :]
    return s


def _pretty_reg_name(key: str) -> str:
    """Make register keys human-friendly (English fallback labels)."""
    base = _strip_prefixes(key).lower().strip("_")

    direct = {
        "outdoor_temperature": "Outdoor temperature",
        "supply_temperature": "Supply air temperature",
        "extract_temperature": "Extract air temperature",
        "room_temperature": "Room temperature",
        "free_cooling_enable": "Free cooling active",
        "eco_mode_enable": "Eco mode active",
        "heat_recovery": "Heat exchanger output",
        "heat_recovery_efficiency": "Heat recovery efficiency",
        "filter_alarm": "Filter alarm",
        "filter_warning_alarm": "Filter warning",
        "calculated_moisture_extraction": "Calculated moisture extraction",
        "calculated_moisture_intake": "Calculated moisture intake",

        # Duration / timers
        "refresh_mode_duration": "Refresh mode – duration",
        "fireplace_mode_duration": "Fireplace mode – duration",
        "holiday_mode_duration": "Holiday mode – duration",
        "away_mode_duration": "Away mode – duration",
        "crowded_mode_duration": "Crowded mode – duration",

        # Free cooling (night cooling)
        "free_cooling_active": "Free cooling active",
        "free_cooling_function_active": "Free cooling function active",
        "free_cooling_state": "Free cooling state",
        "free_cooling_heater_block_counter": "Free cooling heater block counter",
        "free_cooling_reliable_temperatures": "Free cooling reliable temperatures",
        "free_cooling_daytime_min_temp": "Free cooling – daytime min temp",
        "free_cooling_night_high_limit": "Free cooling – night high limit",
        "free_cooling_night_low_limit": "Free cooling – night low limit",
        "free_cooling_room_cancel_temp": "Free cooling – room cancel temp",
        "free_cooling_start_time_h": "Free cooling – start (hour)",
        "free_cooling_start_time_m": "Free cooling – start (minute)",
        "free_cooling_end_time_h": "Free cooling – end (hour)",
        "free_cooling_end_time_m": "Free cooling – end (minute)",
        "free_cooling_min_speed_saf": "Free cooling – min SAF speed",
        "free_cooling_min_speed_eaf": "Free cooling – min EAF speed",

        # Filters
        "filter_replacement_alarm": "Filter replacement alarm",
        "filter_replacement_period": "Filter replacement interval",
        "filter_warning_alarm": "Filter warning",
        "filter_warning_alarm_delay_count": "Filter warning – delay",

        # Speeds (common)
        "saf_speed_rpm": "SAF fan speed (RPM)",
        "eaf_speed_rpm": "EAF fan speed (RPM)",

        # Season / operation
        "summer_winter_operation_1_0": "Summer/winter operation",
    }
    if base in direct:
        return direct[base]

    parts = [p for p in base.split("_") if p]

    fan = None
    if parts and parts[0] in ("saf", "eaf"):
        fan = "Supply air fan" if parts[0] == "saf" else "Extract air fan"
        parts = parts[1:]

    rpm = "rpm" in parts
    parts = [p for p in parts if p != "rpm"]

    trans = {
        "speed": "speed",
        "temperature": "temperature",
        "high": "high",
        "low": "low",
        "enable": "enabled",
        "enabled": "enabled",
        "status": "status",
        "alarm": "alarm",
        "pressure": "pressure",
        "humidity": "humidity",
        "timer": "timer",
        "time": "time",
        "remaining": "remaining",
    }

    words = [trans.get(p, p) for p in parts]

    if fan:
        phrase = " ".join(words).strip()
        if rpm:
            phrase = (phrase + " (RPM)").strip()
        return f"{fan} – {phrase}" if phrase else fan

    phrase = " ".join(words).strip()
    if rpm:
        phrase = (phrase + " (RPM)").strip()
    return phrase[:1].upper() + phrase[1:] if phrase else base


def _suggested_object_id(key: str) -> str:
    """Generate a short, stable object_id (used for entity_id on first create)."""
    s = _strip_prefixes(key).lower()
    s = re.sub(r"[^a-z0-9_]+", "_", s).strip("_")
    if not s:
        s = "value"
    return f"save_{s}"


def _base_key(key: str) -> str:
    """Normalize a register key to its logical base (no device/model prefixes)."""
    return _strip_prefixes(key).lower().strip("_")


ENABLED_RAW_KEYS: set[str] = {
    # Temperatures
    "outdoor_temperature",
    "supply_temperature",
    "extract_temperature",
    "room_temperature",
    "supply_air_setpoint",
    # Fan speeds (RPM)
    "saf_speed_rpm",
    "eaf_speed_rpm",
    # Moisture (calculated)
    "calculated_moisture_extraction",
    "calculated_moisture_intake",
    "relative_moisture_extraction",
    # Heat recovery
    "heat_recovery",
    # SAVE issue #76 - user-facing reheater output
    "triac_after_manual_override",
    # SAVE issue #78:
    # The internal state/counter registers are available as diagnostics,
    # but are intentionally disabled by default after real-unit testing.
}


# CD4 raw registers that have proper translated Home Assistant names in 1B.
CD4_TRANSLATED_SENSOR_KEYS: set[str] = {
    "saf_speed_low_rpm",
    "eaf_speed_low_rpm",
    "saf_speed_normal",
    "eaf_speed_normal",
    "saf_speed_high",
    "eaf_speed_high",
    "saf_speed_rpm",
    "eaf_speed_rpm",
    "saf_pwm",
    "eaf_pwm",
    "fan_speed_level_cd",
    "heater_type",
    "temperature_level_command_register",
    "temperature_setpoint",
    "temperature_level_1",
    "temperature_level_2",
    "temperature_level_3",
    "temperature_level_4",
    "temperature_level_5",
    "temperature_regulation_setpoint",
    "temperature_setting_step",
    "temperature_sensor_1",
    "temperature_sensor_2",
    "temperature_sensor_3",
    "temperature_sensor_4",
    "temperature_sensor_5",
    "temperature_sensor_state",
    "rotor_state",
    "defrost_state",
    "system_type",
    "filter_replacement_period",
    "filter_days",
    "manual_mode_command_register",
}


# These registers remain in Cd4Model.REGISTERS so the coordinator reads them,
# but they are represented by binary_sensor entities instead of duplicate
# numeric sensor entities.
CD4_BINARY_SENSOR_SOURCE_KEYS: set[str] = {
    "fan_manual_stop_allowed_register",
    "rotor_relay_active",
    "alarm_relay_active",
}

# Registers represented by dedicated higher-level entities and therefore not
# exposed as duplicate numeric sensors.
CD4_INTERNAL_SENSOR_KEYS: set[str] = {
    "pcu_pb_relays",
    # Alarm source registers; decoded into logical alarm states consumed by
    # the legacy alarm binary sensors and active_alarms enum sensor.
    "alarms_all",
    "alarms_detailed",
    # Digital-input source registers; decoded into generation-neutral state
    # consumed by the legacy digital input switches instead of numeric sensors.
    "di_all",
    "di_functions_active",
    "di_modbus_activation",
    # Internal version words represented by the formatted controller_version
    # diagnostic sensor instead of three numeric sensors.
    "controller_version_high",
    "controller_version_mid",
    "controller_version_low",
}


# Language-neutral enum state keys. Translation is handled by en/nb JSON.
CD4_ENUM_VALUE_MAPS: dict[str, dict[int, str]] = {
    "system_type": {
        0: "vr400",
        1: "vr700",
        2: "vr700dk",
        3: "vr400de",
        4: "vtc300",
        5: "vtc700",
        12: "vtr150k",
        13: "vtr200b",
        14: "vsr300",
        15: "vsr500",
        16: "vsr150",
        17: "vtr300",
        18: "vtr500",
        19: "vsr300de",
        20: "vtc200",
        21: "vtc100",
    },
    "heater_type": {
        0: "no_heater",
        1: "water_heater",
        2: "electrical_heater",
        3: "contactor",
    },
    "fan_speed_level_cd": {
        0: "stop",
        1: "low",
        2: "normal",
        3: "high",
    },
    "defrost_state": {
        0: "inactive",
        1: "reduced_flow",
        2: "bypass",
        3: "stop",
    },
}


SAVE_BINARY_SENSOR_SOURCE_KEYS: set[str] = {
    "heating_active",
    "eco_mode_active",
    "eco_function_active",
    "free_cooling_active",
    "free_cooling_function_active",
    "free_cooling_reliable_temperatures",
    "demand_control_enabled",
}

# SAVE diagnostics that should use translations even when disabled by default.
SAVE_TRANSLATED_SENSOR_KEYS: set[str] = {
    "auto_mode_source",
    "demand_active_controller",
    "demand_supply_fan_speed",
    "demand_extract_fan_speed",
}

SAVE_ENUM_VALUE_MAPS: dict[str, dict[int, str]] = {
    "free_cooling_state": {
        0: "disabled",
        1: "enabled",
        2: "daytime",
        3: "temperatures_not_reliable",
    },
    "auto_mode_source": {
        0: "external_control",
        1: "demand_control",
        2: "week_schedule",
        3: "configuration_fault",
    },
    "demand_active_controller": {
        0: "co2",
        1: "rh",
    },
}


DERIVED = [
    {"key": "mode_status_text", "icon": "mdi:fan"},
    {"key": "active_season", "icon": "mdi:weather-sunny-snowflake"},
    {"key": "next_filter_change", "icon": "mdi:air-filter"},
    {"key": "iaq_level_text", "icon": "mdi:air-filter"},
    {"key": "regulation_mode_text", "icon": "mdi:tune-vertical"},
    {"key": "exhaust_air_flow_rate", "icon": "mdi:weather-windy", "unit": "m³/h"},
    {"key": "supply_air_flow_rate", "icon": "mdi:weather-windy", "unit": "m³/h"},
]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities,
) -> None:
    data = hass.data[DOMAIN][entry.entry_id]
    coordinator = data["coordinator"]
    model = coordinator.model
    is_cd4 = getattr(model, "model_id", None) == "legacy_cd4"

    entities: list[SensorEntity] = []
    is_legacy_cd3 = (
        is_cd4
        and legacy_controller_generation(coordinator.data) == LEGACY_GENERATION_CD3
    )

    if data.get("transport") == "aux2":
        # Retain the three existing unique IDs so upgrades preserve HA history.
        # Internal data keys are now transport-neutral.
        entities.extend(SerialDiagnosticSensor(coordinator, entry, key, name, unit, data_key)
                        for key, name, unit, data_key in (
                            ("aux2_registers_ok", "Modbus RTU – registre med verdier", None, "serial_registers_ok"),
                            ("aux2_registers_failed", "Modbus RTU – registre feilet", None, "serial_registers_failed"),
                            ("aux2_sweep_seconds", "Modbus RTU – gjennomgangstid", "s", "serial_sweep_seconds"),
                        ))
        # Remove only the four diagnostics intentionally retired in this release.
        from homeassistant.helpers import entity_registry as er
        registry = er.async_get(hass)
        for obsolete_key in (
            "aux2_registers_total", "aux2_registers_attempted",
            "aux2_sweep_percent", "aux2_requests_per_sweep",
        ):
            entity_id = registry.async_get_entity_id(
                "sensor", DOMAIN, f"{entry.entry_id}_{obsolete_key}"
            )
            if entity_id:
                registry.async_remove(entity_id)

    # Raw register-backed sensors (from model.REGISTERS).
    for reg in model.REGISTERS:
        # Do not expose CD4-only diagnostic registers when CD3 was already
        # detected during the initial coordinator refresh.
        if is_legacy_cd3 and _base_key(reg.key) in CD4_ONLY_REGISTER_KEYS:
            continue
        # CD4: do not create duplicate numeric sensors for values represented
        # as binary_sensor entities in phase 1B.
        if is_cd4 and _base_key(reg.key) in CD4_BINARY_SENSOR_SOURCE_KEYS:
            continue
        if is_cd4 and _base_key(reg.key) in CD4_INTERNAL_SENSOR_KEYS:
            continue
        if not is_cd4 and _base_key(reg.key) in SAVE_BINARY_SENSOR_SOURCE_KEYS:
            continue

        entities.append(SystemairRegisterSensor(coordinator, entry, reg))

    if is_cd4:
        # CD4 phase 1B:
        # Do not expose SAVE-style "mode_status_text" as a separate Mode sensor.
        # REG_FAN_SPEED_LEVEL only represents Stop/Low/Normal/High, while
        # fan_speed_level_cd already exposes the actual active fan level.
        entities.append(SystemairLegacyControllerVersionSensor(coordinator, entry))
        entities.append(SystemairLegacyActiveAlarmsSensor(coordinator, entry))
        async_add_entities(entities)
        return

    # Derived sensors (SAVE-oriented)
    for d in DERIVED:
        entities.append(
            SystemairDerivedSensor(
                coordinator,
                entry,
                d["key"],
                d.get("icon"),
                d.get("unit"),
            )
        )

    # SAVE model identification is available for TCP and AUX-2.
    entities.append(SystemairSaveSystemTypeSensor(coordinator, entry))

    entities.append(SystemairCalculatedExhaustTemperature(coordinator, entry))
    entities.append(SystemairHeatRecoveryEfficiency(coordinator, entry))
    async_add_entities(entities)


class SystemairRegisterSensor(SystemairBaseEntity, SensorEntity):
    def __init__(self, coordinator, entry: ConfigEntry, reg) -> None:
        super().__init__(entry, coordinator)
        self._key = reg.key
        self._base_key = _base_key(reg.key)
        self._is_cd4 = (
            getattr(self.coordinator.model, "model_id", None) == "legacy_cd4"
        )

        self._attr_unique_id = f"{entry.entry_id}_reg_{reg.key}"
        self._attr_suggested_object_id = _suggested_object_id(reg.key)

        translated_keys = set(ENABLED_RAW_KEYS)
        if self._is_cd4:
            translated_keys |= CD4_TRANSLATED_SENSOR_KEYS
        else:
            translated_keys |= SAVE_TRANSLATED_SENSOR_KEYS

        if self._base_key in translated_keys:
            self._attr_translation_key = self._base_key
        else:
            self._attr_name = _pretty_reg_name(reg.key)

        enabled_keys = getattr(
            self.coordinator.model,
            "DEFAULT_ENABLED_RAW_KEYS",
            ENABLED_RAW_KEYS,
        )

        if self._base_key not in enabled_keys:
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
            self._attr_entity_registry_enabled_default = False

        if reg.unit:
            self._attr_native_unit_of_measurement = reg.unit
        if reg.device_class:
            self._attr_device_class = reg.device_class
        if reg.state_class:
            self._attr_state_class = reg.state_class

        if self._is_cd4:
            enum_map = CD4_ENUM_VALUE_MAPS.get(self._base_key)
        else:
            enum_map = SAVE_ENUM_VALUE_MAPS.get(self._base_key)
        if enum_map is not None:
            self._enum_map = enum_map
            self._attr_device_class = SensorDeviceClass.ENUM
            self._attr_options = list(enum_map.values()) + ["unknown"]
            # Enum sensors cannot have numeric measurement metadata.
            self._attr_native_unit_of_measurement = None
            self._attr_state_class = None
        else:
            self._enum_map = None
            display_precision = register_display_precision(
                reg.scale,
                reg.offset,
                reg.precision,
            )
            if display_precision is not None:
                self._attr_suggested_display_precision = display_precision

    @property
    def native_value(self):
        raw = self.coordinator.data.get(self._key)

        if self._enum_map is None:
            return raw

        try:
            value = int(float(raw))
        except (TypeError, ValueError):
            return "unknown"

        return self._enum_map.get(value, "unknown")


class SystemairDerivedSensor(SystemairBaseEntity, SensorEntity):
    def __init__(
        self,
        coordinator,
        entry: ConfigEntry,
        key: str,
        icon: str | None,
        unit: str | None = None,
    ) -> None:
        super().__init__(entry, coordinator)
        self._key = key
        self._attr_unique_id = f"{entry.entry_id}_derived_{key}"
        self._attr_suggested_object_id = _suggested_object_id(key)
        self._attr_translation_key = key
        if icon:
            self._attr_icon = icon
        if unit:
            self._attr_native_unit_of_measurement = unit

    @property
    def native_value(self):
        return self.coordinator.data.get(self._key)


class SystemairLegacyControllerVersionSensor(SystemairBaseEntity, SensorEntity):
    """Formatted EC program version for legacy CD3/CD4 controllers."""

    _attr_translation_key = "controller_version"
    _attr_icon = "mdi:chip"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_entity_registry_enabled_default = False

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        super().__init__(entry, coordinator)
        self._attr_unique_id = f"{entry.entry_id}_controller_version"
        self._attr_suggested_object_id = "controller_version"

    @property
    def native_value(self):
        return self.coordinator.data.get("controller_version")


class SystemairLegacyActiveAlarmsSensor(SystemairBaseEntity, SensorEntity):
    """Legacy CD3/CD4 combined alarm sensor.

    State is a translatable enum key: "none", a single alarm key, or
    "multiple". The comma-separated detail text is exposed as an attribute.
    """

    _attr_translation_key = "active_alarms"
    _attr_icon = "mdi:alert-circle-outline"
    _attr_device_class = SensorDeviceClass.ENUM

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        super().__init__(entry, coordinator)
        alarm_bits = (
            CD3_ENTITY_ALARM_BITS
            if legacy_controller_generation(coordinator.data) == LEGACY_GENERATION_CD3
            else CD4_ALARM_BITS
        )
        self._attr_options = ["none", "multiple"] + [key for _bit, key in alarm_bits]
        self._attr_unique_id = f"{entry.entry_id}_derived_active_alarms"
        self._attr_suggested_object_id = "save_active_alarms"

    @property
    def native_value(self):
        return self.coordinator.data.get("active_alarms")

    @property
    def extra_state_attributes(self):
        detail = self.coordinator.data.get("active_alarms_detail")
        return {"alarms": detail} if detail else {}


class SystemairSaveSystemTypeSensor(SystemairBaseEntity, SensorEntity):
    """Diagnostic sensor for the SAVE model text read at startup."""

    _attr_name = "Systemtype"
    _attr_icon = "mdi:information-outline"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_entity_registry_enabled_default = True

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        super().__init__(entry, coordinator)
        self._attr_unique_id = f"{entry.entry_id}_derived_system_type"
        self._attr_suggested_object_id = "system_type"

    @property
    def native_value(self):
        return (self.coordinator.data or {}).get("system_type")


def _reheater_attributes(data: dict | None) -> dict[str, Any]:
    """Re-heater state for the calculated sensors (#113).

    The supply air sensor measures after the re-heater, so the calculated
    values are affected while it runs. Exposed so users can see it.
    REG_FUNCTION_ACTIVE_HEATING (PDF 3103) and REG_PWM_TRIAC_OUTPUT (PDF 2149).
    """
    data = data or {}
    active_raw = data.get("heating_active")
    output_raw = data.get("triac_after_manual_override")
    try:
        active = bool(int(float(active_raw))) if active_raw is not None else None
    except (TypeError, ValueError):
        active = None
    try:
        output = float(output_raw) if output_raw is not None else None
    except (TypeError, ValueError):
        output = None
    return {"reheater_active": active, "reheater_output_percent": output}


class SystemairCalculatedExhaustTemperature(SystemairBaseEntity, SensorEntity):
    """Calculated exhaust/avkast air temperature (estimated).

    This is NOT a real Modbus value. It is estimated from the measured
    temperatures by an energy balance across the heat exchanger:
      - outdoor_temperature
      - extract_temperature
      - supply_temperature

    The balance assumes equal supply and extract air mass flow, which is
    the normal case for this balanced ventilation unit. A re-heater adds
    heat after the exchanger, so when the heater is active the estimate is
    slightly low.
    """

    _attr_translation_key = "calculated_exhaust_temperature"
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_entity_category = None
    _attr_entity_registry_enabled_default = True

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        super().__init__(entry, coordinator)
        self._attr_unique_id = f"{entry.entry_id}_calculated_exhaust_temperature"
        self._attr_suggested_object_id = "save_calculated_exhaust_temperature"

    @property
    def native_value(self):
        data = self.coordinator.data

        try:
            outdoor = float(data.get("outdoor_temperature"))
            extract = float(data.get("extract_temperature"))
            supply = float(data.get("supply_temperature"))

            # Heat given up by the extract air equals the heat taken up by
            # the supply air: extract - exhaust = supply - outdoor.
            value = extract + outdoor - supply
            return round(value, 1)
        except (TypeError, ValueError):
            return None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return _reheater_attributes(self.coordinator.data)


class SystemairHeatRecoveryEfficiency(SystemairBaseEntity, SensorEntity):
    """Temperature-based heat recovery efficiency (estimated).

    This is NOT a real Modbus value. The heat_recovery register is the heat
    exchanger AO state (rotor drive signal), not the recovery rate.
    """

    _attr_translation_key = "heat_recovery_efficiency"
    _attr_native_unit_of_measurement = "%"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:heat-wave"
    _attr_entity_registry_enabled_default = True

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        super().__init__(entry, coordinator)
        self._attr_unique_id = f"{entry.entry_id}_heat_recovery_efficiency"
        self._attr_suggested_object_id = "save_heat_recovery_efficiency"

    @property
    def native_value(self):
        return (self.coordinator.data or {}).get("heat_recovery_efficiency")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return _reheater_attributes(self.coordinator.data)


class SerialDiagnosticSensor(SystemairBaseEntity, SensorEntity):
    """Expose selected Modbus RTU diagnostics."""
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:progress-check"

    def __init__(self, coordinator, entry, key, name, unit, data_key):
        super().__init__(entry, coordinator)
        self._key = data_key
        self._attr_name = name
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        if unit:
            self._attr_native_unit_of_measurement = unit

    @property
    def native_value(self):
        return (self.coordinator.data or {}).get(self._key)
