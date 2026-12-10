"""Systemair CD4 / D24810 legacy model.

The model exposes documented CD4 fan controls, supply-air temperature
control and selected operating diagnostics while keeping the legacy
register map conservative.

Addresses below are Modbus client register offsets (0-based), i.e. Systemair
documentation address minus 1.
"""

from __future__ import annotations

from typing import Any

from .save import RegisterDef, WriteSpec


def r(modbus_offset: int) -> int:
    """Return an already converted 0-based Modbus register offset."""
    return modbus_offset


# A temperature input with no sensor connected reads -40.4 °C. Anything below
# -40.0 °C is treated as "no sensor" (a real -40.0 °C is still shown).
NO_SENSOR_BELOW_C = -40.0


# REG_ALARMS_ALL_DETAILED bit layout (D24810 A007 section 7.14).
# Ordered (bit, key) pairs; bit positions follow the documentation exactly.
CD4_ALARM_BITS: tuple[tuple[int, str], ...] = (
    (0, "filter"),
    (1, "fan"),
    (2, "rotor"),
    (3, "frost"),
    (4, "pcu_pb"),
    (5, "emergency_thermostat"),
    (6, "damper"),
    (7, "low_supply_temperature"),
    (8, "defrost"),
    (9, "rh_sensor"),
    (10, "supply_air_sensor"),
    (11, "extract_air_sensor"),
    (12, "exhaust_air_preheater_sensor"),
    (13, "over_temperature_frost_protection_sensor"),
    (14, "outdoor_air_sensor"),
)

# Short human-readable labels used by the combined active_alarms text sensor.
CD4_ALARM_LABELS: dict[str, str] = {
    "filter": "filter",
    "fan": "fan",
    "rotor": "rotor",
    "frost": "frost",
    "pcu_pb": "PCU-PB",
    "emergency_thermostat": "emergency thermostat",
    "damper": "damper",
    "low_supply_temperature": "low supply temperature",
    "defrost": "defrost",
    "rh_sensor": "RH sensor",
    "supply_air_sensor": "supply air sensor",
    "extract_air_sensor": "extract air sensor",
    "exhaust_air_preheater_sensor": "exhaust air/preheater sensor",
    "over_temperature_frost_protection_sensor": "over-temperature/frost protection sensor",
    "outdoor_air_sensor": "outdoor air sensor",
}


class Cd4Model:
    model_id = "legacy_cd4"
    model_name = "Systemair CD4 (legacy)"
    manufacturer = "Systemair"

    # CD4 REG_SYSTEM_TYPE: documentation register 501, Modbus offset 500.
    # Unknown/unread values must never prevent the integration from loading.
    SYSTEM_TYPE_MODELS: dict[int, str] = {
        0: "VR 400",
        1: "VR 700",
        2: "VR 700DK",
        3: "VR 400DE",
        4: "VTC 300",
        5: "VTC 700",
        12: "VTR 150K",
        13: "VTR 200B",
        14: "VSR 300",
        15: "VSR 500",
        16: "VSR 150",
        17: "VTR 300",
        18: "VTR 500",
        19: "VSR 300DE",
        20: "VTC 200",
        21: "VTC 100",
    }

    @classmethod
    def device_model_name(cls, raw_value: Any) -> str:
        """Resolve a documented CD4 system type, with a safe fallback."""
        try:
            code = int(raw_value)
            if raw_value is None or float(raw_value) != code:
                return cls.model_name
        except (TypeError, ValueError, OverflowError):
            return cls.model_name
        name = cls.SYSTEM_TYPE_MODELS.get(code)
        return f"Systemair {name} (CD4)" if name else cls.model_name

    # --- Manual fan speed control (CD4) ---
    # CD4 uses the same register for status and command.
    ADDR_MANUAL_SPEED_COMMAND = r(100)

    MANUAL_SPEED_OPTIONS: dict[str, int] = {
        "stop": 0,
        "low": 1,
        "normal": 2,
        "high": 3,
    }
    MANUAL_SPEED_OPTIONS_INV: dict[int, str] = {
        v: k for k, v in MANUAL_SPEED_OPTIONS.items()
    }

    # Ordered manual speeds exposed through Home Assistant's fan percentage API.
    # "Stop" is deliberately excluded: percentage 0 is handled as off.
    MANUAL_SPEED_ORDER: tuple[str, ...] = ("low", "normal", "high")
    MANUAL_SPEED_STOP_OPTION = "stop"

    # --- Supply-air temperature control (CD4) ---
    # D24810 A007 documents REG_HC_TEMP_LVL as the R/W temperature
    # set-point level (0 = manual summer mode, 1..5 legacy levels,
    # 6..29 extended levels). Real VSR500/CD4 testing confirms two
    # user-facing profiles selected by REG_HC_HEATER_TYPE:
    #   heater configured:    12..22 °C as levels 1..11
    #   no heater configured: 15..19 °C as levels 1..5
    #
    # Register list:
    #   REG_HC_TEMP_LVL   PDF 207 -> Modbus offset 206, R/W command
    #   REG_HC_TEMP_SP    PDF 208 -> Modbus offset 207, actual setpoint * 10
    #   REG_HC_TEMP_LVL1..5 PDF 209..213 -> offsets 208..212, legacy levels
    #   REG_HC_TEMP_SP_DEG PDF 222 -> offset 221, regulation setpoint * 10
    #   REG_HC_TEMP_SP_DEG_STEP PDF 236 -> offset 235, step size * 10
    ADDR_TEMPERATURE_LEVEL_COMMAND = r(206)

    # --- Digital inputs (D24810 A007 section 7.12) ---
    # REG_DI_ALL PDF 701 -> Modbus offset 700.
    # Writing activates the function connected to each input; reading returns
    # the physical input states on the PCU-EC4 card.
    ADDR_DI_ALL = r(700)

    # REG_DI_FUNCTIONS PDF 710 -> Modbus offset 709.
    # Functions active due to activated digital inputs, from any source
    # (physical, Modbus or wireless). This is the effective user-facing state.
    ADDR_DI_FUNCTIONS = r(709)

    # REG_DI_MODBUS PDF 711 -> Modbus offset 710.
    # "Latest value written to register REG_DI_ALL": bit-per-input readback of
    # the software activation state written over Modbus (register or coil).
    # Does not reflect activation from physical or wireless inputs.
    ADDR_DI_MODBUS = r(710)

    # Bit N of REG_DI_ALL is mirrored as doc coil 11201+N. The coil offsets
    # below are 0-based client offsets (doc coil - 1), consistent with the
    # register convention in this file.
    # DI6 (bit 5, rotor/damper) is documented read-only and is excluded.
    # Bit 7 is documented as unused and has no coil.
    DIGITAL_INPUT_COILS: dict[int, int] = {
        1: 11200,  # DI1, doc coil 11201
        2: 11201,  # DI2, doc coil 11202
        3: 11202,  # DI3, doc coil 11203
        4: 11203,  # DI4 heater on/off, doc coil 11204
        5: 11204,  # DI5 extended running/boost, doc coil 11205
        7: 11206,  # DI7 home leave/away, doc coil 11207
    }

    # Coil write contract (single source), parallel to WRITE_SPECS.
    # Coils are boolean, so the contract is the set of writable coil offsets.
    # DI4 (heater on/off) has no switch and is deliberately not writable:
    # least privilege for the write contract.
    WRITABLE_COILS: frozenset[int] = frozenset(
        coil for di, coil in DIGITAL_INPUT_COILS.items() if di != 4
    )

    # Inputs exposed as switch entities. DI4 (heater on/off) is deliberately
    # not exposed: switching the heater is a sensitive operation best left to
    # deliberate manual setup. Its coil remains in the write contract above.
    EXPOSED_DIGITAL_INPUTS: tuple[int, ...] = (1, 2, 3, 5, 7)

    # Write contract (single source), see SaveModel.WRITE_SPECS.
    WRITE_SPECS: dict[int, WriteSpec] = {
        ADDR_MANUAL_SPEED_COMMAND: WriteSpec(0, 3, command=True, source="CD4 fan speed 101"),
        ADDR_TEMPERATURE_LEVEL_COMMAND: WriteSpec(0, 29, command=True, source="REG_HC_TEMP_LVL 207"),
    }

    # Raw registers enabled by default in Home Assistant.
    # Existing keys are intentionally preserved.
    DEFAULT_ENABLED_RAW_KEYS = {
        # Existing fan/control values
        "saf_speed_rpm",
        "eaf_speed_rpm",

        # Temperature-control registers are read for the Climate entity and
        # remain available as disabled diagnostic sensors. They are not enabled
        # by default because the Climate entity is the user-facing control.

        # Phase 1 temperature inputs.
        # Mapping is documented by Systemair:
        # TEMP_IN1=SS (supply), TEMP_IN2=ETS (extract),
        # TEMP_IN3=EHS (exhaust), TEMP_IN4=OT/FPS, TEMP_IN5=outdoor.
        "temperature_sensor_1",
        "temperature_sensor_2",
        "temperature_sensor_3",
        "temperature_sensor_4",
        "temperature_sensor_5",

        # Phase 1 operating diagnostics.
        # rotor_state and temperature_sensor_state are still read, but kept
        # disabled by default until their bit/state mappings are verified.
        # The relay/capability values are exposed as binary_sensor entities.
        "defrost_state",

        # Existing system/filter values
        "filter_replacement_period",
        "filter_days",
    }

    def __init__(self, *, qv_max: int | None = None) -> None:
        self._qv_max = qv_max

    REGISTERS: list[RegisterDef] = [
        # ---------------------------------------------------------------------
        # Fan
        # Systemair docs 101..114 -> Modbus offsets 100..113
        # ---------------------------------------------------------------------
        RegisterDef(
            key="manual_mode_command_register",
            address=r(100),
            input_type="holding",
            data_type="uint16",
        ),
        RegisterDef(
            key="saf_speed_low_rpm",
            address=r(101),
            input_type="holding",
            data_type="uint16",
            unit="rpm",
        ),
        RegisterDef(
            key="eaf_speed_low_rpm",
            address=r(102),
            input_type="holding",
            data_type="uint16",
            unit="rpm",
        ),
        RegisterDef(
            key="saf_speed_normal",
            address=r(103),
            input_type="holding",
            data_type="uint16",
            unit="rpm",
        ),
        RegisterDef(
            key="eaf_speed_normal",
            address=r(104),
            input_type="holding",
            data_type="uint16",
            unit="rpm",
        ),
        RegisterDef(
            key="saf_speed_high",
            address=r(105),
            input_type="holding",
            data_type="uint16",
            unit="rpm",
        ),
        RegisterDef(
            key="eaf_speed_high",
            address=r(106),
            input_type="holding",
            data_type="uint16",
            unit="rpm",
        ),

        # New in CD4 phase 1
        # REG_FAN_SF_PWM / docs 109
        RegisterDef(
            key="saf_pwm",
            address=r(108),
            input_type="holding",
            data_type="uint16",
            unit="%",
            state_class="measurement",
        ),
        # REG_FAN_EF_PWM / docs 110
        RegisterDef(
            key="eaf_pwm",
            address=r(109),
            input_type="holding",
            data_type="uint16",
            unit="%",
            state_class="measurement",
        ),

        RegisterDef(
            key="saf_speed_rpm",
            address=r(110),
            input_type="holding",
            data_type="uint16",
            unit="rpm",
            state_class="measurement",
        ),
        RegisterDef(
            key="eaf_speed_rpm",
            address=r(111),
            input_type="holding",
            data_type="uint16",
            unit="rpm",
            state_class="measurement",
        ),

        # REG_FAN_SPEED_LVL_CD / docs 113
        RegisterDef(
            key="fan_speed_level_cd",
            address=r(112),
            input_type="holding",
            data_type="uint16",
        ),
        RegisterDef(
            key="fan_manual_stop_allowed_register",
            address=r(113),
            input_type="holding",
            data_type="uint16",
        ),

        # ---------------------------------------------------------------------
        # Heater configuration
        # Systemair docs register 201 -> Modbus offset 200
        # 0 = no heater, 1 = water heater, 2 = electrical heater, 3 = other.
        # Used by the CD4 Climate entity to choose the correct temperature map.
        # ---------------------------------------------------------------------
        RegisterDef(
            key="heater_type",
            address=r(200),
            input_type="holding",
            data_type="uint16",
        ),

        # ---------------------------------------------------------------------
        # Supply-air temperature setting
        # Systemair docs 207..213 -> Modbus offsets 206..212
        # ---------------------------------------------------------------------
        RegisterDef(
            key="temperature_level_command_register",
            address=r(206),
            input_type="holding",
            data_type="uint16",
        ),
        RegisterDef(
            key="temperature_setpoint",
            address=r(207),
            input_type="holding",
            data_type="int16",
            scale=0.1,
            precision=1,
            unit="°C",
            device_class="temperature",
            state_class="measurement",
        ),
        RegisterDef(
            key="temperature_level_1",
            address=r(208),
            input_type="holding",
            data_type="int16",
            scale=0.1,
            precision=1,
            unit="°C",
            device_class="temperature",
            state_class="measurement",
        ),
        RegisterDef(
            key="temperature_level_2",
            address=r(209),
            input_type="holding",
            data_type="int16",
            scale=0.1,
            precision=1,
            unit="°C",
            device_class="temperature",
            state_class="measurement",
        ),
        RegisterDef(
            key="temperature_level_3",
            address=r(210),
            input_type="holding",
            data_type="int16",
            scale=0.1,
            precision=1,
            unit="°C",
            device_class="temperature",
            state_class="measurement",
        ),
        RegisterDef(
            key="temperature_level_4",
            address=r(211),
            input_type="holding",
            data_type="int16",
            scale=0.1,
            precision=1,
            unit="°C",
            device_class="temperature",
            state_class="measurement",
        ),
        RegisterDef(
            key="temperature_level_5",
            address=r(212),
            input_type="holding",
            data_type="int16",
            scale=0.1,
            precision=1,
            unit="°C",
            device_class="temperature",
            state_class="measurement",
        ),

        # D24810 A007 extended temperature regulation diagnostics.
        RegisterDef(
            key="temperature_regulation_setpoint",
            address=r(221),
            input_type="holding",
            data_type="int16",
            scale=0.1,
            precision=1,
            unit="°C",
            device_class="temperature",
            state_class="measurement",
        ),
        RegisterDef(
            key="temperature_setting_step",
            address=r(235),
            input_type="holding",
            data_type="int16",
            scale=0.1,
            precision=1,
            unit="°C",
            device_class="temperature",
            state_class="measurement",
        ),

        # ---------------------------------------------------------------------
        # Heating/cooling temperature inputs
        # Systemair docs 214..219 -> Modbus offsets 213..218
        #
        # Systemair documents the physical mapping as:
        # TEMP_IN1=SS (supply), TEMP_IN2=ETS (extract),
        # TEMP_IN3=EHS (exhaust), TEMP_IN4=OT/FPS,
        # TEMP_IN5=OS (outdoor air).
        # ---------------------------------------------------------------------
        RegisterDef(
            key="temperature_sensor_1",
            address=r(213),
            input_type="holding",
            data_type="int16",
            scale=0.1,
            precision=1,
            unit="°C",
            device_class="temperature",
            state_class="measurement",
        ),
        RegisterDef(
            key="temperature_sensor_2",
            address=r(214),
            input_type="holding",
            data_type="int16",
            scale=0.1,
            precision=1,
            unit="°C",
            device_class="temperature",
            state_class="measurement",
        ),
        RegisterDef(
            key="temperature_sensor_3",
            address=r(215),
            input_type="holding",
            data_type="int16",
            scale=0.1,
            precision=1,
            unit="°C",
            device_class="temperature",
            state_class="measurement",
        ),
        RegisterDef(
            key="temperature_sensor_4",
            address=r(216),
            input_type="holding",
            data_type="int16",
            scale=0.1,
            precision=1,
            unit="°C",
            device_class="temperature",
            state_class="measurement",
        ),
        RegisterDef(
            key="temperature_sensor_5",
            address=r(217),
            input_type="holding",
            data_type="int16",
            scale=0.1,
            precision=1,
            unit="°C",
            device_class="temperature",
            state_class="measurement",
        ),
        # REG_HC_TEMP_STATE / docs 219
        # Bitfield for TEMP_IN1..5 sensor-fault states. Kept raw in phase 1.
        RegisterDef(
            key="temperature_sensor_state",
            address=r(218),
            input_type="holding",
            data_type="uint16",
        ),

        # ---------------------------------------------------------------------
        # Rotor / heat recovery
        # Systemair docs 351..352 -> Modbus offsets 350..351
        # ---------------------------------------------------------------------
        RegisterDef(
            key="rotor_state",
            address=r(350),
            input_type="holding",
            data_type="uint16",
        ),
        RegisterDef(
            key="rotor_relay_active",
            address=r(351),
            input_type="holding",
            data_type="uint16",
        ),

        # ---------------------------------------------------------------------
        # System info
        # ---------------------------------------------------------------------
        RegisterDef(
            key="system_type",
            address=r(500),
            input_type="holding",
            data_type="uint16",
        ),

        # ---------------------------------------------------------------------
        # Filter
        # ---------------------------------------------------------------------
        RegisterDef(
            key="filter_replacement_period",
            address=r(600),
            input_type="holding",
            data_type="uint16",
        ),
        RegisterDef(
            key="filter_days",
            address=r(601),
            input_type="holding",
            data_type="uint16",
        ),

        # ---------------------------------------------------------------------
        # Digital inputs
        # Systemair docs 701/710/711 -> Modbus offsets 700/709/710
        # di_physical_inputs: physical input states on the PCU-EC4 card.
        # di_functions_active: effective function state from any source
        #   (physical, Modbus or wireless); the user-facing switch state.
        # di_modbus_activation: readback of the software activation state
        #   written over Modbus.
        # Consumed by the CD4 digital input switches; not exposed as numeric
        # sensors (see CD4_INTERNAL_SENSOR_KEYS in sensor.py).
        # ---------------------------------------------------------------------
        RegisterDef(
            key="di_physical_inputs",
            address=r(700),
            input_type="holding",
            data_type="uint16",
        ),
        RegisterDef(
            key="di_functions_active",
            address=r(709),
            input_type="holding",
            data_type="uint16",
        ),
        RegisterDef(
            key="di_modbus_activation",
            address=r(710),
            input_type="holding",
            data_type="uint16",
        ),

        # ---------------------------------------------------------------------
        # Defrost diagnostics
        # Systemair docs 651 -> Modbus offset 650
        # 0 = no defrost
        # 1 = reduced flow defrost
        # 2 = bypass defrost
        # 3 = stop defrost
        # ---------------------------------------------------------------------
        RegisterDef(
            key="defrost_state",
            address=r(650),
            input_type="holding",
            data_type="uint16",
        ),

        # ---------------------------------------------------------------------
        # Power-board relay status
        # Systemair docs 751 -> Modbus offset 750
        #
        # Packed relay states corresponding to:
        #   Coil 12001 -> bit 0: preheater relay
        #   Coil 12002 -> bit 1: reheater relay
        #   Coil 12003 -> bit 2: common heater/preheater relay
        # ---------------------------------------------------------------------
        RegisterDef(
            key="pcu_pb_relays",
            address=r(750),
            input_type="holding",
            data_type="uint16",
        ),

        # ---------------------------------------------------------------------
        # Alarm diagnostics
        # Systemair docs 802 -> Modbus offset 801: alarm relay state.
        # Systemair docs 803 -> Modbus offset 802: REG_ALARMS_ALL_DETAILED,
        # bit-per-alarm-cause bitfield decoded into binary sensors and the
        # combined active_alarms text sensor (see CD4_ALARM_BITS).
        # ---------------------------------------------------------------------
        RegisterDef(
            key="alarm_relay_active",
            address=r(801),
            input_type="holding",
            data_type="uint16",
        ),
        RegisterDef(
            key="alarms_detailed",
            address=r(802),
            input_type="holding",
            data_type="uint16",
        ),
    ]

    def compute_derived(self, data: dict[str, Any]) -> dict[str, Any]:
        out: dict[str, Any] = {}

        # Temperature inputs without a sensor connected read -40.4 °C
        # (seen on VTR200/B with EC 4.02.00 and 5.09.00, where the panel shows
        # "---" for the unused input; issues #96 and #97). Report such
        # readings as unknown instead of a real temperature. The coordinators
        # apply derived values on top of the raw values, so None here wins.
        for key in (
            "temperature_sensor_1",
            "temperature_sensor_2",
            "temperature_sensor_3",
            "temperature_sensor_4",
            "temperature_sensor_5",
        ):
            raw = data.get(key)
            try:
                if raw is not None and float(raw) < NO_SENSOR_BELOW_C:
                    out[key] = None
            except (TypeError, ValueError):
                pass

        lvl_raw = data.get("manual_mode_command_register")
        try:
            lvl = int(float(lvl_raw))
        except (TypeError, ValueError):
            lvl = None

        out["mode_status_text"] = {
            0: "manual_stop",
            1: "manual_low",
            2: "manual_normal",
            3: "manual_high",
        }.get(lvl, "unknown")

        out["mode_status_register"] = lvl

        # SAVE-oriented derived values: kept for compatibility for now.
        # CD4 sensor.py currently does not expose derived SAVE sensors.
        out["active_season"] = "unknown"
        out["iaq_level_text"] = "unknown"
        out["regulation_mode_text"] = "unknown"
        out["exhaust_air_flow_rate"] = None
        out["supply_air_flow_rate"] = None

        # next_filter_change: rough estimate from months/days
        months_raw = data.get("filter_replacement_period")
        days_raw = data.get("filter_days")

        try:
            months = int(float(months_raw)) if months_raw is not None else None
            days = int(float(days_raw)) if days_raw is not None else None
        except (TypeError, ValueError):
            months = None
            days = None

        if months is None or days is None:
            out["next_filter_change"] = "Ukjent"
        else:
            remaining = max((months * 30) - days, 0)
            out["next_filter_change"] = (
                f"{int(remaining / 30)} mnd"
                if remaining >= 31
                else f"{remaining} dager"
            )

        # active_alarms: translatable enum state decoded from the
        # REG_ALARMS_ALL_DETAILED bitfield. "none" when no alarm is active,
        # the alarm key when exactly one is active, "multiple" otherwise.
        # active_alarms_detail always carries the comma-separated labels for
        # display as an entity attribute.
        alarms_raw = data.get("alarms_detailed")
        try:
            alarms_value = int(float(alarms_raw)) if alarms_raw is not None else None
        except (TypeError, ValueError):
            alarms_value = None

        if alarms_value is None:
            out["active_alarms"] = None
            out["active_alarms_detail"] = None
        else:
            keys = [
                key
                for bit, key in CD4_ALARM_BITS
                if alarms_value & (1 << bit)
            ]
            out["active_alarms_detail"] = (
                ", ".join(CD4_ALARM_LABELS[key] for key in keys) if keys else ""
            )
            if not keys:
                out["active_alarms"] = "none"
            elif len(keys) == 1:
                out["active_alarms"] = keys[0]
            else:
                out["active_alarms"] = "multiple"

        return out