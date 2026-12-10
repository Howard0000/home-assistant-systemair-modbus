"""Systemair SAVE model (register map + derived values).

All addresses in this file are Modbus client offsets (PDF address - 1)
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

# SAVE alarm status registers (e.g. REG_ALARM_FILTER_ALARM, PDF 15142 / code 15141):
# 0 = inactive, 1 = active, 2 = delay counter running, 3 = acknowledged but still active.
ALARM_ACTIVE_STATES = frozenset({1, 3})


# Free cooling start/end hour: the controller only accepts the night window
# 21..23 and 0..8 (REG_FREE_COOLING_START_TIME_H documents 21..8; issue #107
# confirms the same for start and end).
FREE_COOLING_HOURS = frozenset({*range(0, 9), *range(21, 24)})


@dataclass(frozen=True)
class WriteSpec:
    """Write contract for one holding register, in raw (on-the-wire) units.

    This is the single source for:
    - which addresses a transport may write (TCP, RTU and later HTTP),
    - the allowed raw range and optional discrete values,
    - whether the register is a command (changes by itself, no readback),
    - the min/max shown by the Home Assistant entities (raw * scale).

    Addresses are 0-based (PDF number - 1), like the rest of the integration.
    """

    raw_min: int
    raw_max: int
    scale: float = 1.0
    allowed: frozenset[int] | None = None
    command: bool = False
    source: str = ""

    def accepts(self, raw: int) -> bool:
        if not self.raw_min <= raw <= self.raw_max:
            return False
        return self.allowed is None or raw in self.allowed

    @property
    def native_min(self) -> float:
        return round(self.raw_min * self.scale, 3)

    @property
    def native_max(self) -> float:
        return round(self.raw_max * self.scale, 3)


@dataclass(frozen=True)
class RegisterDef:
    key: str
    address: int
    input_type: str = "holding"  # "holding" | "input"
    data_type: str = "int16"     # "int16" | "uint16" | "uint32"
    scale: float = 1.0
    offset: float = 0.0
    precision: int | None = None
    unit: str | None = None
    device_class: str | None = None
    state_class: str | None = None


class SaveModel:
    model_id = "save"
    model_name = "Systemair SAVE"
    manufacturer = "Systemair"

    # Verified on SAVE VTR500 using FC03: one ASCII character per register.
    # Read separately at startup, not through the numeric REGISTERS map.
    ADDR_SYSTEM_MODEL_TEXT = 8020
    SYSTEM_MODEL_TEXT_REGISTER_COUNT = 20

    @classmethod
    def device_model_name(cls, raw_value: Any) -> str:
        """Return the SAVE device model, or a safe generic fallback."""
        if not isinstance(raw_value, str):
            return cls.model_name
        name = " ".join(raw_value.strip().split())
        if not name or len(name) > 32 or not all(32 <= ord(c) <= 126 for c in name):
            return cls.model_name
        return f"Systemair {name} (SAVE)"

    def __init__(self, *, qv_max: int | None = None) -> None:
        """Create a model instance.

        qv_max is the nominal maximum air flow (m³/h) for the selected unit model.
        Without a known model, estimated airflow is unavailable.
        """
        self._qv_max = qv_max

    @property
    def flow_factor(self) -> float:
        """m³/h per % (estimated)."""
        return (self._qv_max / 100.0) if self._qv_max is not None else None

    ADDR_MODE_STATUS = 1160
    ADDR_MODE_COMMAND = 1161
    ADDR_MANUAL_SPEED_COMMAND = 1130

    ADDR_ECO_MODE = 2504
    ADDR_HOLIDAY_DURATION_DAYS = 1100
    ADDR_AWAY_DURATION_HOURS = 1101
    ADDR_FIREPLACE_DURATION_MINUTES = 1102
    ADDR_REFRESH_DURATION_MINUTES = 1103
    ADDR_CROWDED_DURATION_HOURS = 1104

    ADDR_ECO_HEAT_OFFSET_0_1C = 2503
    ADDR_SUPPLY_AIR_SETPOINT_0_1C = 2000

    ADDR_FREE_COOLING_ENABLE = 4100
    ADDR_FREE_COOLING_DAY_MIN_0_1C = 4101
    ADDR_FREE_COOLING_NIGHT_HIGH_0_1C = 4102
    ADDR_FREE_COOLING_NIGHT_LOW_0_1C = 4103
    ADDR_FREE_COOLING_ROOM_CANCEL_0_1C = 4104
    ADDR_FREE_COOLING_START_H = 4105
    ADDR_FREE_COOLING_START_M = 4106
    ADDR_FREE_COOLING_END_H = 4107
    ADDR_FREE_COOLING_END_M = 4108
    ADDR_FREE_COOLING_MIN_SAF = 4111
    ADDR_FREE_COOLING_MIN_EAF = 4112
    ADDR_FILTER_REPLACEMENT_PERIOD = 7000

    # ------------------------------------------------------------------
    # Write contract (single source). Ranges from Systemair
    # SAVE_MODBUS_VARIABLE_LIST REV36 and QUICK-GUIDE 2025-09 (PDF number in
    # `source`; key = 0-based code address). Writes outside these are
    # silently ignored by the controller, so they are rejected up front.
    # ------------------------------------------------------------------
    WRITE_SPECS: dict[int, WriteSpec] = {
        ADDR_HOLIDAY_DURATION_DAYS: WriteSpec(1, 365, source="REG_USERMODE_HOLIDAY_TIME 1101, days"),
        ADDR_AWAY_DURATION_HOURS: WriteSpec(1, 72, source="REG_USERMODE_AWAY_TIME 1102, hours"),
        ADDR_FIREPLACE_DURATION_MINUTES: WriteSpec(1, 60, source="REG_USERMODE_FIREPLACE_TIME 1103, minutes"),
        ADDR_REFRESH_DURATION_MINUTES: WriteSpec(1, 240, source="REG_USERMODE_REFRESH_TIME 1104, minutes"),
        ADDR_CROWDED_DURATION_HOURS: WriteSpec(1, 8, source="REG_USERMODE_CROWDED_TIME 1105, hours"),
        ADDR_MANUAL_SPEED_COMMAND: WriteSpec(
            0, 4, allowed=frozenset({0, 2, 3, 4}), command=True,
            source="REG_USERMODE_MANUAL_AIRFLOW_LEVEL_SAF 1131; 1 not accepted (#107)",
        ),
        ADDR_MODE_COMMAND: WriteSpec(1, 7, command=True, source="REG_USERMODE_HMI_CHANGE_REQUEST 1162"),
        ADDR_SUPPLY_AIR_SETPOINT_0_1C: WriteSpec(120, 300, scale=0.1, source="REG_TC_SP 2001"),
        ADDR_ECO_HEAT_OFFSET_0_1C: WriteSpec(0, 100, scale=0.1, source="REG_ECO_T_Y1_OFFSET 2504"),
        ADDR_ECO_MODE: WriteSpec(0, 1, source="REG_ECO_MODE_ON_OFF 2505"),
        ADDR_FREE_COOLING_ENABLE: WriteSpec(0, 1, source="REG_FREE_COOLING_ON_OFF 4101"),
        ADDR_FREE_COOLING_DAY_MIN_0_1C: WriteSpec(120, 300, scale=0.1, source="REG_FREE_COOLING_OUTDOOR_DAYTIME_T 4102"),
        ADDR_FREE_COOLING_NIGHT_HIGH_0_1C: WriteSpec(70, 300, scale=0.1, source="REG_FREE_COOLING_OUTDOOR_NIGHTTIME_DEACTIVATION_HIGH_T_LIMIT 4103"),
        ADDR_FREE_COOLING_NIGHT_LOW_0_1C: WriteSpec(70, 300, scale=0.1, source="REG_FREE_COOLING_OUTDOOR_NIGHTTIME_DEACTIVATION_LOW_T_LIMIT 4104"),
        ADDR_FREE_COOLING_ROOM_CANCEL_0_1C: WriteSpec(120, 300, scale=0.1, source="REG_FREE_COOLING_ROOM_CANCEL_T 4105"),
        ADDR_FREE_COOLING_START_H: WriteSpec(0, 23, allowed=FREE_COOLING_HOURS, source="REG_FREE_COOLING_START_TIME_H 4106"),
        ADDR_FREE_COOLING_START_M: WriteSpec(0, 59, source="REG_FREE_COOLING_START_TIME_M 4107"),
        ADDR_FREE_COOLING_END_H: WriteSpec(0, 23, allowed=FREE_COOLING_HOURS, source="REG_FREE_COOLING_END_TIME_H 4108"),
        ADDR_FREE_COOLING_END_M: WriteSpec(0, 59, source="REG_FREE_COOLING_END_TIME_M 4109"),
        ADDR_FREE_COOLING_MIN_SAF: WriteSpec(3, 5, source="REG_FREE_COOLING_MIN_SPEED_LEVEL_SAF 4112"),
        ADDR_FREE_COOLING_MIN_EAF: WriteSpec(3, 5, source="REG_FREE_COOLING_MIN_SPEED_LEVEL_EAF 4113"),
        # Writing the period (also unchanged) restarts the filter timer (#107).
        ADDR_FILTER_REPLACEMENT_PERIOD: WriteSpec(3, 15, source="REG_FILTER_PERIOD 7001, months"),
    }

    # NOTE: Keep all user-facing labels in English in code.
    # The HA frontend can translate *states* (for derived sensors) via translations,
    # but things like climate preset labels are not auto-translated.
    COMMAND_MODE_OPTIONS: dict[str, int] = {
        "Auto": 1,
        "Manual": 2,
        "Party": 3,
        "Boost": 4,
        "Fireplace": 5,
        "Away": 6,
        "Holiday": 7,
    }

    STATUS_MODE_TO_LABEL: dict[int, str] = {
        0: "Auto",
        1: "Manual",
        2: "Party",
        3: "Boost",
        4: "Fireplace",
        5: "Away",
        6: "Holiday",
        7: "Cooker Hood",
        8: "Vacuum cleaner",
        9: "CDI1",
        10: "CDI2",
        11: "CDI3",
        12: "Pressure guard",
    }

    # Language-neutral keys for derived sensors (translated in UI)
    STATUS_MODE_TO_KEY: dict[int, str] = {
        0: "auto",
        1: "manual",
        2: "party",
        3: "boost",
        4: "fireplace",
        5: "away",
        6: "holiday",
        7: "cooker_hood",
        8: "vacuum_cleaner",
        9: "cdi1",
        10: "cdi2",
        11: "cdi3",
        12: "pressure_guard",
    }

    MANUAL_SPEED_OPTIONS: dict[str, int] = {
        "Stop": 0,
        "Low": 2,
        "Normal": 3,
        "High": 4,
    }
    MANUAL_SPEED_OPTIONS_INV: dict[int, str] = {v: k for k, v in MANUAL_SPEED_OPTIONS.items()}
    MANUAL_SPEED_STOP_OPTION = "Stop"

    # Free cooling minimum fan speed uses the same discrete speed steps as manual speed.
    # Free cooling uses its own speed scale in the SAVE Modbus map:
    # 3 = Normal, 4 = High, 5 = Maximum.
    FREE_COOLING_MIN_SPEED_OPTIONS: dict[str, int] = {
        "normal": 3,
        "high": 4,
        "maximum": 5,
    }
    FREE_COOLING_MIN_SPEED_OPTIONS_INV: dict[int, str] = {
        v: k for k, v in FREE_COOLING_MIN_SPEED_OPTIONS.items()
    }

    # Backwards-compatible aliases (older code used these names).
    MODE_COMMAND_OPTIONS = COMMAND_MODE_OPTIONS
    MODE_STATUS_TO_LABEL = STATUS_MODE_TO_LABEL

    REGISTERS: list[RegisterDef] = [
        # --- Auto / demand-control diagnostics (issue #79) ---
        # Systemair PDF IR 1003 / 1004 / 1007 / 1061 / 1062.
        # Addresses below are PDF register number - 1.
        RegisterDef(key='demand_supply_fan_speed', address=1002, input_type='input', data_type='uint16'),
        RegisterDef(key='demand_active_controller', address=1003, input_type='input', data_type='uint16'),
        RegisterDef(key='demand_extract_fan_speed', address=1006, input_type='input', data_type='uint16'),
        RegisterDef(key='demand_control_enabled', address=1060, input_type='input', data_type='uint16'),
        RegisterDef(key='auto_mode_source', address=1061, input_type='input', data_type='uint16'),

        # --- Modes and time settings ---
        RegisterDef(key='summer_winter_operation_1_0', address=1038, input_type='input', data_type='uint16'),
        RegisterDef(key='holiday_mode_duration', address=1100, input_type='holding', data_type='uint16', unit='days'),
        RegisterDef(key='away_mode_duration', address=1101, input_type='holding', data_type='uint16', unit='h'),
        RegisterDef(key='fireplace_mode_duration', address=1102, input_type='holding', data_type='uint16', unit='min'),
        RegisterDef(key='refresh_mode_duration', address=1103, input_type='holding', data_type='uint16', unit='min'),
        RegisterDef(key='crowded_mode_duration', address=1104, input_type='holding', data_type='uint16', unit='h'),
        RegisterDef(key='countdown_mode_time', address=1110, input_type='input', data_type='uint32', unit='s'),

        # --- System status ---
        RegisterDef(key='iaq_level', address=1122, input_type='input', data_type='uint16'),
        RegisterDef(key='manual_mode_command_register', address=1130, input_type='holding', data_type='uint16'),
        RegisterDef(key='mode_status_register', address=1160, input_type='input', data_type='uint16'),
        RegisterDef(key='mode_command_register', address=1161, input_type='holding', data_type='uint16'),

        # --- CDI speeds (IR = input) ---
        RegisterDef(key='saf_speed_holiday', address=1220, input_type='input', data_type='uint16', unit='rpm'),
        RegisterDef(key='eaf_speed_holiday', address=1221, input_type='input', data_type='uint16', unit='rpm'),
        RegisterDef(key='saf_speed_cooker_hood', address=1222, input_type='input', data_type='uint16', unit='rpm'),
        RegisterDef(key='eaf_speed_cooker_hood', address=1223, input_type='input', data_type='uint16', unit='rpm'),
        RegisterDef(key='saf_speed_vacuumcleaner', address=1224, input_type='input', data_type='uint16', unit='rpm'),
        RegisterDef(key='eaf_speed_vacuumcleaner', address=1225, input_type='input', data_type='uint16', unit='rpm'),

        # --- Outdoor compensation ---
        RegisterDef(key='fan_speed_comp_winter', address=1251, input_type='holding', data_type='uint16', unit='%'),
        RegisterDef(key='fan_speed_comp_checked', address=1252, input_type='holding', data_type='int16', scale=0.1, precision=1, unit='°C', device_class='temperature'),
        RegisterDef(key='fan_speed_comp_winter_max_temp', address=1253, input_type='holding', data_type='int16', scale=0.1, precision=1, unit='°C', device_class='temperature'),
        RegisterDef(key='fan_speed_comp_read', address=1254, input_type='input', data_type='uint16', unit='%'),
        RegisterDef(key='fan_speed_comp_winter_start_temp', address=1255, input_type='holding', data_type='int16', scale=0.1, precision=1, unit='°C', device_class='temperature'),
        RegisterDef(key='fan_speed_comp_summer_start_temp', address=1256, input_type='holding', data_type='int16', scale=0.1, precision=1, unit='°C', device_class='temperature'),
        RegisterDef(key='fan_speed_comp_max_temp', address=1257, input_type='holding', data_type='int16', scale=0.1, precision=1, unit='°C', device_class='temperature'),
        RegisterDef(key='fan_speed_comp_summer', address=1258, input_type='holding', data_type='uint16', unit='%'),

        # --- Fan level status ---
        RegisterDef(key='saf_speed_low', address=1302, input_type='input', data_type='uint16', unit='%'),
        RegisterDef(key='eaf_speed_low', address=1303, input_type='input', data_type='uint16', unit='%'),

        # --- System status / permissions ---
        RegisterDef(key='fan_manual_stop_allowed_register', address=1352, input_type='holding', data_type='uint16'),

        # --- Fan limits (RPM) ---
        RegisterDef(key='saf_speed_minimum_rpm', address=1410, input_type='holding', data_type='uint16', unit='rpm'),
        RegisterDef(key='eaf_speed_minimum_rpm', address=1411, input_type='holding', data_type='uint16', unit='rpm'),
        RegisterDef(key='saf_speed_low_rpm', address=1412, input_type='holding', data_type='uint16', unit='rpm'),
        RegisterDef(key='eaf_speed_low_rpm', address=1413, input_type='holding', data_type='uint16', unit='rpm'),
        RegisterDef(key='saf_speed_normal', address=1414, input_type='holding', data_type='uint16', unit='rpm'),
        RegisterDef(key='eaf_speed_normal', address=1415, input_type='holding', data_type='uint16', unit='rpm'),
        RegisterDef(key='saf_speed_high', address=1416, input_type='holding', data_type='uint16', unit='rpm'),
        RegisterDef(key='eaf_speed_high', address=1417, input_type='holding', data_type='uint16', unit='rpm'),
        RegisterDef(key='saf_speed_maximum', address=1418, input_type='holding', data_type='uint16', unit='rpm'),
        RegisterDef(key='eaf_speed_maximum', address=1419, input_type='holding', data_type='uint16', unit='rpm'),

        # --- Temperature settings ---
        RegisterDef(key='supply_air_setpoint', address=2000, input_type='holding', data_type='uint16', scale=0.1, precision=1, unit='°C', device_class='temperature'),
        RegisterDef(key='exhaust_air_sp', address=2012, input_type='holding', data_type='uint16', scale=0.1, precision=1, unit='°C', device_class='temperature'),
        RegisterDef(key='exhaust_air_min_sp', address=2020, input_type='holding', data_type='uint16', scale=0.1, precision=1, unit='°C', device_class='temperature'),
        RegisterDef(key='exhaust_air_max_sp', address=2021, input_type='holding', data_type='uint16', scale=0.1, precision=1, unit='°C', device_class='temperature'),
        RegisterDef(key='supply_air_room_exhaust_reg', address=2030, input_type='holding', data_type='uint16'),

        # --- Heating and humidity ---
        RegisterDef(key='heater_from_satc', address=2113, input_type='input', data_type='uint16', unit='%'),
        RegisterDef(key='triac_after_manual_override', address=2148, input_type='input', data_type='uint16', unit='%'),
        RegisterDef(key='heating_active', address=3102, input_type='input', data_type='uint16'),
        RegisterDef(key='moisture_extraction_sp', address=2202, input_type='holding', data_type='uint16', unit='%', device_class='humidity'),
        RegisterDef(key='calculated_moisture_extraction', address=2210, input_type='holding', data_type='uint16', unit='%', device_class='humidity'),
        RegisterDef(key='calculated_moisture_intake', address=2211, input_type='holding', data_type='uint16', unit='%', device_class='humidity'),

        # --- Eco ---
        RegisterDef(key='eco_heat_offset', address=2503, input_type='holding', data_type='uint16', scale=0.1, precision=1, unit='°C', device_class='temperature'),
        RegisterDef(key='eco_mode', address=2504, input_type='holding', data_type='uint16'),
        RegisterDef(key='eco_function_active', address=2505, input_type='input', data_type='uint16'),
        RegisterDef(key='eco_mode_active', address=2520, input_type='input', data_type='uint16'),

        # --- Free Cooling ---
        RegisterDef(key='free_cooling_enable', address=4100, input_type='holding', data_type='uint16'),
        RegisterDef(key='free_cooling_daytime_min_temp', address=4101, input_type='holding', data_type='int16', scale=0.1, precision=1, unit='°C', device_class='temperature'),
        RegisterDef(key='free_cooling_night_high_limit', address=4102, input_type='holding', data_type='int16', scale=0.1, precision=1, unit='°C', device_class='temperature'),
        RegisterDef(key='free_cooling_night_low_limit', address=4103, input_type='holding', data_type='int16', scale=0.1, precision=1, unit='°C', device_class='temperature'),
        RegisterDef(key='free_cooling_room_cancel_temp', address=4104, input_type='holding', data_type='int16', scale=0.1, precision=1, unit='°C', device_class='temperature'),
        RegisterDef(key='free_cooling_start_time_h', address=4105, input_type='holding', data_type='uint16'),
        RegisterDef(key='free_cooling_start_time_m', address=4106, input_type='holding', data_type='uint16'),
        RegisterDef(key='free_cooling_end_time_h', address=4107, input_type='holding', data_type='uint16'),
        RegisterDef(key='free_cooling_end_time_m', address=4108, input_type='holding', data_type='uint16'),
        RegisterDef(key='free_cooling_function_active', address=3101, input_type='input', data_type='uint16'),
        RegisterDef(key='free_cooling_active', address=4110, input_type='input', data_type='uint16'),
        RegisterDef(key='free_cooling_min_speed_saf', address=4111, input_type='holding', data_type='uint16'),
        RegisterDef(key='free_cooling_min_speed_eaf', address=4112, input_type='holding', data_type='uint16'),
        RegisterDef(key='free_cooling_state', address=4113, input_type='input', data_type='uint16'),
        RegisterDef(key='free_cooling_heater_block_counter', address=4118, input_type='input', data_type='uint16', unit='s'),
        RegisterDef(key='free_cooling_reliable_temperatures', address=4119, input_type='input', data_type='uint16'),

        # --- Filter ---
        RegisterDef(key='filter_replacement_period', address=7000, input_type='holding', data_type='uint16', unit='months'),
        # Remaining filter time: 32-bit (low=7004, high=7005) per PDF (-1 offset applied)
        RegisterDef(key='time_to_filter_replacement', address=7004, input_type='input', data_type='uint32', unit='s'),
        # Timestamp of last filter replacement: 32-bit (low=7001, high=7002) per PDF (-1 offset applied)
        RegisterDef(key='filter_replacement_time', address=7001, input_type='input', data_type='uint32', unit='s'),

        # --- Sensors ---
        RegisterDef(key='digital_ui_1', address=12020, input_type='input', data_type='uint16'),
        RegisterDef(key='outdoor_temperature', address=12101, input_type='input', data_type='int16', scale=0.1, precision=1, unit='°C', device_class='temperature'),
        RegisterDef(key='supply_temperature', address=12102, input_type='input', data_type='int16', scale=0.1, precision=1, unit='°C', device_class='temperature'),
        RegisterDef(key='efficiency_temperature', address=12106, input_type='input', data_type='int16', scale=0.1, precision=1, unit='°C', device_class='temperature'),
        RegisterDef(key='overheat_temperature', address=12107, input_type='input', data_type='int16', scale=0.1, precision=1, unit='°C', device_class='temperature'),
        RegisterDef(key='relative_moisture_extraction', address=12135, input_type='input', data_type='uint16', unit='%', device_class='humidity'),
        RegisterDef(key='saf_speed_rpm', address=12400, input_type='input', data_type='uint16', unit='rpm'),
        RegisterDef(key='eaf_speed_rpm', address=12401, input_type='input', data_type='uint16', unit='rpm'),
        RegisterDef(key='extract_temperature', address=12543, input_type='input', data_type='int16', scale=0.1, precision=1, unit='°C', device_class='temperature'),

        # --- Outputs and alarms ---
        RegisterDef(key='supply_air_fan_pwr_fact', address=14000, input_type='input', data_type='uint16', unit='%'),
        RegisterDef(key='extractor_fan_pwr_fact', address=14001, input_type='input', data_type='uint16', unit='%'),
        RegisterDef(key='heater_y1_analog_output', address=14100, input_type='input', data_type='uint16', unit='%'),
        RegisterDef(key='heat_recovery', address=14102, input_type='input', data_type='uint16', unit='%'),
        RegisterDef(key='triac_control_signal', address=14380, input_type='input', data_type='uint16'),
        RegisterDef(key='filter_alarm', address=15141, input_type='input', data_type='uint16'),
        RegisterDef(key='supply_air_temp_low_alarm', address=15176, input_type='input', data_type='uint16'),
        RegisterDef(key='filter_warning_alarm', address=15543, input_type='input', data_type='uint16'),
        RegisterDef(key='filter_warning_alarm_delay_counter', address=15548, input_type='input', data_type='uint16'),
        RegisterDef(key='a_alarm', address=15900, input_type='input', data_type='uint16'),
        RegisterDef(key='b_alarm', address=15901, input_type='input', data_type='uint16'),
        RegisterDef(key='c_alarm', address=15902, input_type='input', data_type='uint16'),
    ]


    def compute_derived(self, data: dict[str, Any]) -> dict[str, Any]:
        """Compute derived values from raw register data.

        Notes:
        - Keep user-facing text OUT of the model.
        - For UI, prefer language-neutral keys + numeric values.
        """

        def _to_int(value: Any, default: int = 0) -> int:
            try:
                return int(float(value))
            except (TypeError, ValueError):
                return default

        out: dict[str, Any] = {}

        # ------------------------------------------------------------
        # Filter status / remaining time
        # ------------------------------------------------------------
        seconds = _to_int(data.get("time_to_filter_replacement"), 0)
        alarm = _to_int(data.get("filter_alarm"), 0)
        warning = _to_int(data.get("filter_warning_alarm"), 0)

        # ALWAYS define these to avoid UnboundLocalError
        days = 0
        months = 0
        if seconds > 0:
            days = seconds // 86400
            months = days // 30

        # Missing register -> unknown (None), not an invented 0 s / 0 days.
        seconds_known = data.get("time_to_filter_replacement") is not None
        out["filter_time_remaining_s"] = seconds if seconds_known else None
        out["filter_time_remaining_days"] = int(days) if seconds_known else None
        out["filter_time_remaining_months"] = int(months) if seconds_known else None

        if alarm in ALARM_ACTIVE_STATES:
            out["next_filter_change_status"] = "replace_filter"
        elif warning in ALARM_ACTIVE_STATES:
            out["next_filter_change_status"] = "warning"
        elif seconds <= 0:
            out["next_filter_change_status"] = "unknown"
        else:
            out["next_filter_change_status"] = "ok"

        if seconds <= 0:
            out["next_filter_change_bucket"] = "unknown"
        else:
            if days > 548:
                out["next_filter_change_bucket"] = "more_than_18_months"
            elif days >= 31:
                out["next_filter_change_bucket"] = "months"
            else:
                out["next_filter_change_bucket"] = "days"

        # Backwards-compatible legacy text for existing sensor "next_filter_change".
        # Keep in English to avoid hardcoded Norwegian in code.
        if alarm in ALARM_ACTIVE_STATES:
            out["next_filter_change"] = "Replace filter!"
        elif warning in ALARM_ACTIVE_STATES:
            out["next_filter_change"] = "Filter warning"
        elif seconds <= 0:
            out["next_filter_change"] = "Unknown"
        else:
            if days > 548:
                out["next_filter_change"] = "More than 18 months"
            elif days >= 31:
                out["next_filter_change"] = f"{months} months"
            else:
                out["next_filter_change"] = f"{days} days"

        # ------------------------------------------------------------
        # Season
        # ------------------------------------------------------------
        season = _to_int(data.get("summer_winter_operation_1_0"), -1)
        out["active_season"] = "summer" if season == 0 else "winter" if season == 1 else "unknown"

        # ------------------------------------------------------------
        # IAQ level text
        # ------------------------------------------------------------
        v = _to_int(data.get("iaq_level"), -1)
        out["iaq_level_text"] = {0: "economy", 1: "good", 2: "improve"}.get(v, "unknown")

        # ------------------------------------------------------------
        # Regulation mode text
        # ------------------------------------------------------------
        reg_mode = _to_int(data.get("supply_air_room_exhaust_reg"), -1)
        if reg_mode == 0:
            out["regulation_mode_text"] = "supply_air"
        elif reg_mode == 1:
            out["regulation_mode_text"] = "room"
        elif reg_mode == 2:
            out["regulation_mode_text"] = "exhaust"
        else:
            out["regulation_mode_text"] = "unknown"

        # ------------------------------------------------------------
        # Mode status text (language-neutral keys)
        # ------------------------------------------------------------
        mode = _to_int(data.get("mode_status_register"), -1)
        man = _to_int(data.get("manual_mode_command_register"), -1)

        if mode == 0:
            out["mode_status_text"] = "auto"
        elif mode == 1:
            out["mode_status_text"] = {
                0: "manual_stop",
                2: "manual_low",
                3: "manual_normal",
                4: "manual_high",
            }.get(man, "manual_unknown")
        else:
            out["mode_status_text"] = SaveModel.STATUS_MODE_TO_KEY.get(mode, "unknown")

        # ------------------------------------------------------------
        # Estimated flow rates (m³/h)
        # ------------------------------------------------------------
        p_e = _to_int(data.get("extractor_fan_pwr_fact"), 0)
        p_s = _to_int(data.get("supply_air_fan_pwr_fact"), 0)

        factor = self.flow_factor
        # Missing fan power register -> unknown (None), not an invented 0 m³/h.
        e_known = data.get("extractor_fan_pwr_fact") is not None
        s_known = data.get("supply_air_fan_pwr_fact") is not None
        out["exhaust_air_flow_rate"] = round(p_e * factor) if factor is not None and e_known else None
        out["supply_air_flow_rate"] = round(p_s * factor) if factor is not None and s_known else None

        # ------------------------------------------------------------
        # Heat recovery efficiency (temperature based)
        # ------------------------------------------------------------
        # The heat_recovery register (14102) is the heat exchanger AO state,
        # i.e. the rotor drive signal, not the recovery rate. The real
        # efficiency is the temperature rise across the exchanger divided by
        # the extract/outdoor temperature difference. The supply air sensor
        # sits after the re-heater (Systemair installation manual: the heater
        # is controlled by the supply air temperature), so while the heater
        # is running this is an upper-bound estimate. The heater runs in
        # normal winter operation. A result outside 0-100 % is not meaningful and
        # is reported as unknown instead of being clipped (#113).
        def _to_float(value: Any) -> float | None:
            try:
                return float(value)
            except (TypeError, ValueError):
                return None

        oat = _to_float(data.get("outdoor_temperature"))
        sat = _to_float(data.get("supply_temperature"))
        eat = _to_float(data.get("extract_temperature"))

        if None in (oat, sat, eat) or (eat - oat) <= 0.5:
            out["heat_recovery_efficiency"] = None
        else:
            efficiency = (sat - oat) / (eat - oat) * 100.0
            # Outside 0-100 % the calculation is not meaningful: unknown.
            out["heat_recovery_efficiency"] = (
                round(efficiency, 1) if 0.0 <= efficiency <= 100.0 else None
            )

        return out