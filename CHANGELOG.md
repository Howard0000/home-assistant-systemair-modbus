# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- **CD4:** Extract air relative humidity sensor (`extract_air_humidity`, documentation register 381, Modbus offset 380) from the unit's built-in RH sensor, enabled by default. Not read on CD3 units, where the register is not confirmed. Verified on a VTC 200 (CD4, EC 5.09.00) over Modbus TCP: the value follows shower events (about 45–49 % rising to 70–77 % within minutes) and is independent of fan speed.

## [2.1.0] – 2026-12-20

First stable release of the 2.1.0 series. It contains everything from 2.1.0-beta.1 to beta.6 (details in the sections below), plus the changes listed here.

### Highlights

- **SAVE Connect 2.0 (HTTP API):** new connection type for SAVE Connect 2.0 units without Modbus TCP (#106, @technot80). No longer marked as experimental: reading and all writable entities are verified on a SAVE VSR 500, and reading on a SAVE VTR 250.
- **CD3:** older units with EC controller version below 5 are detected automatically (#116, @ChristopherSkarsethstuen).
- **CD4/CD3:** digital inputs and detailed alarms (CD4).
- **SAVE:** heat recovery efficiency sensor and corrected heat exchanger and exhaust temperature sensors.
- **Stability:** no invented values, unavailable entities when the unit does not answer, minimum polling interval 10 seconds, faster detection of a silent Modbus RTU bus.
- **Limits:** adjustable settings follow Systemair's documented limits.

### Fixed

- **SAVE:** Estimated airflow was always *unknown* on units that report the model with a `SAVE` prefix (for example `SAVE VSR 500`) or without `/B` (for example `SAVE VTR 250`). The model name is now matched while ignoring a leading `SAVE` and a trailing `/B`, and still only a single unambiguous match is accepted. Units that matched before get the same value as before. Reported and tested by @markopill (#121).

### Changed

- **SAVE Connect 2.0:** "experimental" removed from the setup dialog and the documentation.
- **Documentation:** README (English and Norwegian) updated for 2.1.0: new section *New in v2.1.0*, CD3 described in the CD4 section, and the compatibility table updated: new *HTTP API tested* column (SAVE VSR 500 and VTR 250/B), VTR 200B and VTR 300 with CD4 marked as tested over TCP/IP, and new rows for VTR 200B (CD3, RTU) and VTR 300 (CD3).

### Compatibility

- Entity unique IDs and entity IDs are unchanged.
- Requires Home Assistant 2026.10 or newer.
- Upgrading from 2.0.0 needs no reconfiguration.

### Tested

- SAVE VSR 500 over SAVE Connect 2.0 (IAM SW 1.4.0, MB SW 1.23.0/1.24.0) by @markopill: reading, mode buttons, climate presets, Eco, supply-air setpoint, free cooling and manual fan speed, checked on the unit; estimated airflow with the #121 fix.
- SAVE VTR 500 over Modbus TCP: estimated airflow unchanged with the #121 fix.
- VTR200/B (CD3, EC 4.02.00) over Modbus RTU by @anbugge, and VTR300/B (CD3, EC 4.02.00) by @egilje: CD3 detection, temperature, fan speed and DI3.

### Thanks

- @technot80, @ChristopherSkarsethstuen, @francisrath, @anbugge, @egilje, @eireit and @markopill.

## [2.1.0-beta.6] – unreleased

### Added

- **CD3:** Support for older units with an EC controller version below 5 (CD3 panel, for example EC 4.02.00). The integration reads the controller version from the unit and selects the right register set by itself; no new setup is needed. On CD3, registers that only exist on 5.x controllers are not read: the active alarms come from the alarm register and the temperature sensor status, and the digital inputs from the DI register. The device shows *(CD3)* or *(CD4)* in the model name, the controller version as firmware, and a new *EC version* sensor. If the version cannot be read, the CD4 behaviour is kept. Contributed by @ChristopherSkarsethstuen (#116).

### Fixed

- **Modbus RTU:** When the unit does not answer at all, a poll now stops after two blocks in a row without a reply, and the entities become unavailable after about 20 seconds. Before, every register was retried one by one, and a poll could take about 9 minutes. A unit that rejects a single register still gets the one-by-one fallback. A write that gets no reply now gives the error *Modbus RTU: no response from the unit* instead of a long traceback. Reported and tested by @anbugge (#118).

### Changed

- **SAVE Connect 2.0:** The documentation now says that reading and writing are verified on a SAVE VSR 500 with IAM SW 1.4.0 (MB SW 1.23.0), and reading on a SAVE VTR 250. Reported by @markopill (#119). The connection type is still experimental.

### Tested

- CD4 simulator over Modbus TCP in CD3 mode (version 4.02.00) and CD4 mode (5.09.00): model name, firmware, DI3 on/off and the filter alarm in *Active alarms*, *Filter alarm* and the alarm relay. CD4 mode unchanged.
- VTR200/B with EC 4.02.00 over Modbus RTU by @anbugge: detected as CD3; temperature and fan speed set from Home Assistant are shown on the panel. With the unit not answering: the poll stopped after about 20 seconds and recovered when the unit answered again; a write gave one short error line.
- SAVE VSR 500 over SAVE Connect 2.0 by @markopill: reading, and manual fan speed Low → Normal → Low checked on the unit.
- Local tests: CD3 and CD4 decoding, RTU with no reply, a single unsupported register and no serial port.
- Not tested on hardware yet: CD3 over Modbus TCP, and the CD3 digital inputs and alarms on a real unit.

## [2.1.0-beta.5] – unreleased

This beta contains bug fixes only, no new functions.

### Fixed

- **All transports:** When the unit does not answer at all (for example the gateway or the RS485 connection is down), the entities now become unavailable. Before, the poll counted as successful and some values were calculated from missing data. If only some registers answer, those values are still used.
- **SAVE:** Missing register values are no longer shown as invented numbers. Air flow showed 0 m³/h and the climate entity showed 20.0 °C when the value was missing; they now show as unknown.
- **CD4:** A temperature input with no sensor connected showed −40.4 °C (for example the exhaust air sensor on VTR200/B, where the panel shows `---`). Readings below −40.0 °C are now shown as unknown. Reported by @eireit (#96) and @anbugge (#97).
- **SAVE:** The *Stop* button set the fans to *Low* without telling the user when manual stop is not allowed by the unit. It now shows an error and writes nothing, like the fan, select and climate entities.
- **Fan stop:** The rule for whether manual stop is allowed now only accepts exactly `1`. A value like `1.5` was counted as allowed.
- **Options:** Changed options, such as the polling interval, now take effect immediately. Before, Home Assistant had to be restarted.
- **SAVE Connect gateway profile:** Unloading or reloading the integration while a request was in progress stopped before the connection was closed, and requests still in the queue waited forever. The connection is now always closed, and unfinished requests end with an error.
- **SAVE Connect 2.0:** Values that are not valid 16-bit register values (outside the range, decimals or true/false) are treated as missing. Before, they were turned into a wrong number (65536 became 0, 1.9 became 1).

### Changed

- **All transports:** The polling interval must be at least 10 seconds (Modbus RTU already had this limit). Existing entries with a shorter interval use 10 seconds. The default is still 30 seconds.
- **SAVE:** The heat recovery efficiency sensor is now named *Heat recovery efficiency (calculated)*. The supply air sensor measures after the reheater, so while the reheater is running the value is an upper estimate. A result outside 0–100 % is shown as unknown instead of being cut to 0 % or 100 %. The sensor and *Calculated exhaust air temperature* have two new attributes, `reheater_active` and `reheater_output_percent`. Entity IDs are unchanged. Follow-up to #113.

### Tested

- CD4 simulator over Modbus TCP: entities become unavailable when the simulator is stopped and recover when it is started again; the SAVE entry is unaffected.
- SAVE VTR 500 over Modbus TCP: *Stop* button shows the error when stop is not allowed; renamed efficiency sensor keeps its entity ID and shows the reheater attributes; polling interval below 10 seconds is rejected; options take effect without restart.
- Local tests: no-answer handling for TCP and RTU, missing SAVE values, temperature inputs without a sensor, stop rule, connection close with an active and a waiting request in the queue, and invalid values from SAVE Connect 2.0.
- Not tested on hardware: SAVE Connect gateway profile, SAVE Connect 2.0 and Modbus RTU with a real communication loss.

## [2.1.0-beta.4] – unreleased

### Added

- **SAVE:** *Heat recovery efficiency* sensor (%), calculated from the outdoor, supply and extract air temperatures. Contributed by @technot80 (#113).
- **CD4:** Detailed alarms from the unit's alarm register. One binary sensor per alarm; *Filter alarm* is enabled by default, the others are disabled diagnostic sensors. A new *Active alarms* sensor shows the active alarm, or *Multiple active* when more than one is active. Contributed by @ChristopherSkarsethstuen (#112).

### Fixed

- **SAVE:** The *Heat recovery* sensor read the heat exchanger analog output (the rotor drive signal), not the recovery rate. It is now named *Heat exchanger output*. Contributed by @technot80 (#113).
- **SAVE:** *Calculated exhaust air temperature* treated the heat exchanger output as an efficiency. It now uses an energy balance on the measured temperatures. Contributed by @technot80 (#113).
- **Modbus TCP:** If the unit rejects a block read because one register in it is not supported, the registers are now read one by one. Unsupported registers are logged once and skipped, and the rest of the block is still read. Before, one unsupported register made the whole block unavailable. Busy replies and connection errors do not mark any register as unsupported.

### Changed

- **CD4:** The DI4 coil (heater on/off) is no longer accepted by the shared write contract. It has no switch in Home Assistant, so it should not be writable.

### Tested

- SAVE with Modbus TCP: *Heat recovery efficiency* checked against the measured temperatures.
- CD4 simulator: detailed alarms with no alarm, rotor alarm only, and filter and rotor alarms together; existing entities unchanged.
- Rotor alarm on a real CD4 VTR300 over Modbus TCP by @ChristopherSkarsethstuen.
- Local tests: block read fallback with an unsupported register, a busy reply and a timeout.

## [2.1.0-beta.3] – unreleased

### Added

- **CD4:** Digital inputs DI1, DI2, DI3, DI5 (extended running/boost) and DI7 (away/home) can be activated from Home Assistant as switches. This makes it possible to use functions connected to the inputs, such as a fireplace function on DI3 (#104). The switches are disabled by default; enable the inputs that are used on your unit. The state shows whether the function is active from any source (physical input, wireless or Modbus). DI4 (heater on/off) is not exposed, and DI6 is read-only. Contributed by @ChristopherSkarsethstuen (#110), based on the request and findings from @egilje (#104).
- **All transports:** Coil writes (FC05) in the shared write contract. Only the CD4 digital input coils are writable. SAVE Connect 2.0 does not support coils.

### Changed

- **SAVE:** The Eco and free cooling switches are only created for SAVE units (the switch platform is now also loaded for CD4).

### Tested

- CD4 VTR300 over Modbus TCP by @ChristopherSkarsethstuen.

## [2.1.0-beta.2] – unreleased

### Fixed

- **Fan stop:** All entities now use one shared rule for whether manual fan stop is allowed (register 1352 on SAVE, 113 on CD4). A missing, unreadable or unexpected value now always means *not allowed*. Before, the SAVE climate entity treated a missing value as *allowed* while the other entities did not.
- **Fan stop:** *Off* in the SAVE climate entity, *Stop* in the manual fan speed select and *off* in the CD4 fan modes now follow the unit's current setting. Before, they were decided once at startup and could stay wrong until the integration was reloaded.
- **SAVE and CD4:** Choosing *Off* when manual stop is not allowed (the SAVE climate entity, or *Off* in the CD4 fan speed buttons) now shows an error instead of doing nothing.
- **SAVE Connect 2.0:** A reply that arrives in several network packets is now read completely. Before, only the first part was read, which could cause sporadic read errors even though the unit answered correctly.

### Tested

- Local tests: stop rule for allowed, not allowed, missing and invalid values, including a change after startup; HTTP replies split into several parts and the 64 KiB limit.

## [2.1.0-beta.1] – unreleased

### Added

- **SAVE Connect 2.0 (experimental):** New connection type using the unit's local HTTP API (`/mread`, `/mwrite`) for SAVE Connect 2.0 units without Modbus TCP. Reading is verified on a SAVE VTR 250 (IAM SW 1.4.0); writing is not yet verified on hardware. Contributed by @technot80 (#106), adapted to the shared write contract.
- **All transports:** One shared write contract (`write_guard.py` and `WRITE_SPECS` per model) used by Modbus TCP, Modbus RTU and the HTTP API. It defines which registers may be written, the allowed values, and which registers are commands.

### Fixed

- **SAVE:** *Filter replaced* now restarts the filter timer. It writes the filter period (register 7000) back unchanged, as the control panel does. Registers 7001/7002 are read-only in practice (#107).
- **SAVE:** Filter alarm and filter warning are now shown as active for alarm state 3 (acknowledged but still active), not only state 1 (#107).
- **SAVE:** Supply-air setpoint minimum corrected from 10.0 °C to 12.0 °C (REG_TC_SP 120–300) in the climate entity, the number entity and all transports. Lower values were silently ignored by the unit (#107).
- **SAVE:** Fan stop capability (register 1352) was read with the wrong key, so *Off* was always offered. Fixed (#105, @technot80).
- **Modbus TCP:** Writes are now validated like Modbus RTU; unknown registers and out-of-range values are rejected before anything is sent (#105, @technot80).
- **SAVE:** Unit model name is read from 20 registers (8020–8039) instead of 10, so longer model names are not cut off (#107).
- **Device information:** Removed use of the deprecated `DeviceInfo` dict copy that would stop working in Home Assistant 2027.12.
- **Installation:** Minimum Home Assistant version corrected to 2026.10 in `hacs.json` (was 2024.6, which could not load the integration).

### Changed

- **SAVE:** Adjustable settings now follow Systemair's documented limits. Values the unit would ignore are rejected with an error message instead of appearing to be saved:

  | Setting | Before | Now |
  |---|---|---|
  | Holiday duration | 0–365 d | 1–365 d |
  | Away duration | 0–720 h | 1–72 h |
  | Refresh duration | 0–120 min | 1–240 min |
  | Crowded (party) duration | 0–72 h | 1–8 h |
  | Filter period | 1–36 months | 3–15 months |
  | Free cooling day min. / room cancel temperature | 5–30 °C | 12–30 °C |
  | Free cooling night high / low limit | 5–30 °C | 7–30 °C |
  | Free cooling start / end hour | 0–23 | 0–8 and 21–23 |
  | Supply-air setpoint | 10–30 °C | 12–30 °C |

- **SAVE:** When manual fan stop is not allowed on the unit (register 1352 = 0), *Off* is no longer offered in the climate entity and *Stop* is no longer offered in the manual fan speed select. Automations that call `climate.set_hvac_mode: off` on such units no longer have an effect; they also had no effect before.
- **Configuration:** Connection type and communication profile are shown in the user's language again.
- **Polling errors:** Communication errors during polling are logged as one clear message instead of a full traceback (#106).

### Compatibility

- Entity unique IDs and entity IDs are unchanged.
- Requires Home Assistant 2026.10 or newer.
- Existing Modbus TCP/IP and Modbus RTU configurations are unchanged.

### Tested

- SAVE VTR500 – Modbus TCP/IP via EW11: setup, all adjustable limits, valid and invalid writes, filter replaced, mode, manual speed, Eco.
- SAVE VTR500 – unit model name over 20 registers (Modbus TCP).
- Configuration flow in Norwegian, including SAVE Connect 2.0.
- SAVE Connect 2.0: reading on SAVE VTR 250 (IAM SW 1.4.0) by @technot80.

### Known limitations

- SAVE Connect 2.0 writing is not yet verified on hardware.
- Free cooling start/end hour is shown as 0–23; hours 9–20 are rejected with an error.
- Units with the control panel set to °F are not supported for temperature writes.

### Thanks

- @technot80 for #105 and #106.
- @francisrath for the register findings in #107.

## [2.0.0] – 2026-11-25

### Added

- **Modbus RTU:** Added serial Modbus communication through ESPHome Serial Proxy.
- **Modbus RTU:** Support for Home Assistant Connect AUX-2 with USB–RS485 adapters.
- **Modbus RTU:** Support for ESP32-based RS485 solutions.
- **Modbus RTU:** Shared transport implementation for SAVE and CD4, supporting both reading and writing.
- **Modbus RTU:** Coordinated serial communication to prevent concurrent register operations.
- **Modbus RTU:** Individual register read fallback when block reads fail.
- **Modbus RTU:** Diagnostic sensors for polling duration, registers with values, and failed registers.
- **SAVE:** Automatic unit model identification using ASCII model information from Holding Registers 8020–8029.
- **SAVE:** Human-readable system type sensor.
- **SAVE:** Adjustable Fireplace mode duration (1–60 minutes).
- **SAVE:** Migration support for restoring legacy entity IDs.
- **CD4:** Automatic model identification using `REG_SYSTEM_TYPE` (register 501).
- **CD4:** Human-readable system type sensor with support for documented model codes, including VTC100.
- **CD4:** Human-readable heater type sensor with Norwegian and English translations.
- **Documentation:** Dedicated Norwegian and English installation guides for Modbus TCP/IP and Modbus RTU.

### Fixed

- **SAVE:** Corrected low supply and extract fan speed units from RPM to %.
- **SAVE:** Corrected the Eco heating offset adjustment range to 0–10 °C.
- **SAVE:** Improved legacy entity ID migration, including entity IDs with additional prefixes.
- **SAVE:** Corrected migration of the Eco heating offset entity.
- **SAVE:** Added collision protection when restoring legacy entity IDs.
- **CD4:** Improved fan speed percentage handling for three-speed units.
- **Climate:** Updated deprecated temperature properties for compatibility with future Home Assistant versions.
- **Modbus RTU:** Corrected polling interval handling to respect the configured scan interval, with a minimum of 10 seconds.
- **Modbus RTU:** Corrected slave ID handling to respect updated integration options.
- **Configuration:** Standardized the supported slave ID range to 1–247 across TCP and RTU.
- **Translations:** Corrected Norwegian and English translations for the configuration flow.

### Changed

- **SAVE and CD4:** Automatically identified model names are now displayed in Home Assistant device information.
- **Airflow calculation:** Automatically selects model-specific airflow calculation parameters based on the detected unit model, eliminating the need for manual unit model selection during setup.
- **SAVE:** Added caching and fallback handling for automatic unit model identification.
- **CD4:** Unknown system and heater type values are handled gracefully.
- **Configuration:** Simplified setup by requiring only the selection of the unit family (SAVE or CD4), rather than the specific unit model.
- **Configuration:** Introduced hardware-independent connection labels for Modbus TCP/IP and Modbus RTU.
- **Configuration:** Communication profile selection is now only displayed for Modbus TCP/IP.
- **Configuration:** Replaced the slave ID slider with a numeric input field.
- **Documentation:** Updated Norwegian and English README files, installation guides, and screenshots.
- **Documentation:** Added upgrade instructions and information about potential Home Assistant Recorder warnings during entity ID migration.

### Compatibility

- Existing Modbus TCP/IP functionality is retained.
- Existing entity unique ID formats are preserved.
- Legacy SAVE entity ID restoration is supported.
- Existing dashboards and automations are intended to remain compatible when upgrading from v1.3.0.
- Modbus TCP/IP and Modbus RTU are supported within the same integration.

### Tested

- SAVE VTR500 – Modbus TCP/IP via EW11.
- SAVE VTR500 – Modbus RTU via Home Assistant Connect AUX-2.
- SAVE VTR500 – Modbus RTU via ESP32-C6.
- Modbus TCP/IP and RTU read and write operations.
- Switching between TCP/IP and RTU.
- Automatic unit model identification.
- Legacy SAVE entity ID migration.
- Existing dashboards and automations following migration.
- Norwegian and English configuration flows.
- CD4 functionality using a simulator and physical units through community contributors.

CD4 test coverage remains more limited than SAVE test coverage.

### Upgrade Notes

- Creating a Home Assistant backup before upgrading is recommended.
- Existing users can upgrade without reinstalling the integration.
- Home Assistant Recorder may report warnings when restoring legacy entity IDs that already have historical data. Historical data from temporary entity IDs may not be merged with the original history.
- These Recorder warnings do not affect Modbus communication or unit control.

---

## [1.3.0] – 2026-09-12

### Added

* Added SAVE heater / Y1 output support:
  * Heater analog output percentage
  * Heater active status
* Added SAVE ECO controls and diagnostics:
  * ECO mode enabled
  * ECO mode active
  * ECO function active
  * ECO heat offset
* Expanded SAVE Free Cooling support and diagnostics:
  * Clear distinction between enabled and active states
  * Free Cooling state
  * Reliable temperature status
  * Heater block counter
* Added SAVE Auto / Demand Control diagnostics:
  * Auto mode source
  * Demand control enabled
  * Active demand controller
  * Supply and extract fan demand values
* Major expansion of legacy CD4 support:
  * Native Home Assistant Fan entity
  * Native Home Assistant Climate entity
  * Bidirectional supply-air temperature control
  * Climate Off / Manual summer support
  * Return from Off to temperature control
  * Automatic temperature range based on heater configuration:
    * 12–22 °C with a configured electrical heater
    * 15–19 °C without a configured electrical heater
  * Expanded temperature, fan and operating-status sensors
  * Heat-recovery, reheater, defrost and alarm status
  * Expanded diagnostic register coverage

### Changed

* Changed the default Modbus polling interval from 10 to 30 seconds to
  reduce Modbus traffic and potentially improve physical touch-display stability
* Improved SAVE entity naming and presentation for ECO, Free Cooling,
  heater output and Demand Control diagnostics
* Reworked CD4 entity organization for a cleaner Home Assistant device page
* Moved technical/raw CD4 values to Diagnostics where appropriate
* Improved Norwegian and English translations for SAVE and CD4 entities
* CD4 Climate now follows the complete verified temperature mapping instead
  of the earlier five-step presentation
* CD4 Climate automatically selects the correct temperature range from the
  heater configuration reported by the unit

### Fixed

* Fixed duplicate / ambiguous Free Cooling entity naming by clearly
  separating enabled and active states
* Improved CD4 Climate handling around Off / Manual summer and return from Off
* Improved CD4 status decoding and presentation
* Removed obsolete and duplicate CD4 entity handling
* Fixed CD4 translation state keys to comply with Home Assistant translation requirements

### Hardware verification

The expanded CD4 implementation has been extensively tested on physical
Systemair VSR 500/CD4 hardware.

Verified behaviour includes:

* Fan control and relevant fan/sensor values
* Bidirectional temperature control between Home Assistant and the CD4 controller
* Climate Off / Manual summer and return to temperature control
* Heater-dependent temperature ranges:
  * 12–22 °C with the electrical heater enabled/configured
  * 15–19 °C without the electrical heater enabled/configured
* Heat-recovery status reflecting physical operation
* Electrical reheater status reflecting physical operation

CD4 support remains marked as experimental because legacy units and
configurations may differ.

### Notes

* The polling interval remains configurable in the integration options;
  30 seconds is the new default
* No breaking changes to existing SAVE configurations are intended
* Feedback from users with other legacy CD4-based units remains very welcome

### Contributors

Special thanks to:

* **@stboee** for extensive SAVE register research, feature proposals and
  testing across #76, #77, #78 and #79
* **@gljo (Glen Tore Johansen)** for extensive and highly valuable testing on
  physical VSR 500/CD4 hardware. His testing was a major contribution to the
  v1.3.0 CD4 implementation, including verification of bidirectional
  temperature control, Off / Manual summer, heater-dependent temperature
  ranges, heat-recovery status, electrical reheater status and fan control
* **@larstobi** for the original extended CD4 register work in PR #73 and
  register information that provided an important foundation for the expanded
  CD4 implementation
* **@Ztaeyn** for reporting and helping investigate the physical
  touch-display stability issue in #87

---

## [1.3.0-beta.3] – 2026-09-05

### Added

* Added SAVE heater / Y1 output support:
  * Heater analog output percentage
  * Heater active status
* Added SAVE ECO controls and diagnostics:
  * ECO mode enabled
  * ECO mode active
  * ECO function active
  * ECO heat offset
* Expanded SAVE Free Cooling support and diagnostics:
  * Clear distinction between enabled and active states
  * Free Cooling state
  * Reliable temperature status
  * Heater block counter
* Added SAVE Auto / Demand Control diagnostics:
  * Auto mode source
  * Demand control enabled
  * Active demand controller
  * Supply and extract fan demand values
* Expanded CD4 Climate control:
  * Supply-air temperature control from 12–22 °C in 1 °C steps
  * Climate Off / Manual summer support
  * Return from Off to the previous temperature
* Expanded CD4 diagnostic register coverage

### Changed

* Changed the default Modbus polling interval from 10 to 30 seconds to
  reduce Modbus traffic and potentially improve physical touch-display stability
* Improved SAVE entity naming and presentation for ECO, Free Cooling,
  heater output and Demand Control diagnostics
* CD4 Climate temperature handling now follows the complete documented
  OFF / 12–22 °C mapping instead of the previous five-step presentation
* Updated English and Norwegian documentation for the expanded SAVE and CD4 support

### Fixed

* Fixed duplicate / ambiguous Free Cooling entity naming by clearly
  separating enabled and active states
* Improved CD4 Climate handling around temperature Off / Manual summer
* Improved presentation and decoding of several SAVE diagnostic states

### Notes

* CD4 support remains experimental while testing continues on physical legacy units
* The complete CD4 OFF / 12–22 °C register mapping has been verified on
  physical VSR 500/CD4 hardware
* Additional testing of Home Assistant Climate writes to physical CD4
  controllers is especially welcome
* The polling interval remains configurable in the integration options;
  30 seconds is the new default

### Testing wanted

Feedback is especially welcome for:

* SAVE heater / Y1 output
* SAVE ECO enabled / active behaviour
* SAVE Free Cooling states and diagnostics
* SAVE Auto / Demand Control diagnostics
* CD4 Climate control at 12 °C, 17 °C, 20 °C and 22 °C
* CD4 Climate Off / Manual summer and return from Off
* CD4 Fan control
* Long-term Modbus and physical touch-display stability

### Contributors

Special thanks to:

* **@stboee** for extensive SAVE register research, feature proposals and
  testing across #76, #77, #78 and #79
* **@gljo** for hardware testing and verification of the complete CD4
  OFF / 12–22 °C temperature mapping
* **@Ztaeyn** for reporting and helping investigate the physical
  touch-display stability issue in #87
* **@larstobi** for the original CD4 implementation and contributions
  that the expanded CD4 support continues to build on

---

## [1.3.0-beta.2] – 2026-08-13

### Added

* Major expansion of Systemair CD4 / legacy support
* Native Home Assistant Fan entity for CD4 ventilation control
  * Off / Low / Medium / High
  * Stop/Off is only available when supported by the unit
* Native Home Assistant Climate entity for CD4
  * Five-step supply air temperature control
  * Current supply air temperature
  * Heating state indication
  * Fan mode control directly from the Climate entity
* Improved CD4 temperature sensor mapping:
  * Supply air temperature
  * Extract air temperature
  * Exhaust air temperature
  * Outdoor temperature
  * Overheat/frost protection temperature
* Additional CD4 operating status:
  * Alarm relay
  * Defrost status
  * Rotor status
  * Heater status

### Changed

* Reworked CD4 entity organization for a cleaner Home Assistant device page
* Moved technical/raw CD4 values to Diagnostics where appropriate
* Improved Norwegian and English translations for CD4 entities
* Manual fan speed handling now follows Home Assistant conventions
* CD4 fan speed uses Low / Medium / High in the Home Assistant Fan and Climate interfaces
* Improved handling of units where manual fan stop is not allowed
* Climate heating state now reflects actual heater activity instead of only comparing current and target temperature

### Fixed

* Fixed CD4 translation state keys to comply with Home Assistant translation requirements
* Improved CD4 status decoding and presentation
* Removed obsolete and duplicate CD4 entity handling

### Notes

* CD4 support remains in beta while testing continues on real Systemair legacy units
* SAVE functionality is unchanged in this beta
* No additional SAVE register changes are included in this release

### Testing wanted

Feedback from users with real CD4-based units is especially welcome:

* Fan control: Off / Low / Medium / High
* Supply air temperature adjustment across all five available steps
* Climate current and target temperatures
* Heating state indication
* Temperature sensor mapping
* Alarm, rotor, defrost and heater states
* General stability and Modbus communication

## [1.3.0-beta.1] – 2026-04-27

### Added

* Experimental support for Systemair CD4 / legacy units

### Changed

* Unified SAVE and CD4 into a single integration
* Model-based platform loading (CD4 uses a limited feature set)
* Clarified EW11 setup in README: packet counters may remain at 0 until a Modbus client begins polling the unit (suggested in #66)

### Fixed

* Fixed Norwegian translation inconsistency for Boost mode (button vs duration entities)

### Notes

* CD4 support is experimental and under active development
* SAVE functionality is unchanged from previous versions

### Testing wanted

* Verify that existing SAVE setups behave as in v1.2.0
* Test CD4 on real hardware:

  * Fan speed level (Stop / Low / Normal / High)
  * SF / EF RPM values
  * General stability and missing sensors


## [1.2.0] – 2026-02-28

### Added
- Writable **Supply air setpoint** (TC_SP / HR 2001 → 0-based 2000).  
  The setpoint can now be adjusted directly from Home Assistant via both the Climate entity and a Number entity.

- Proper **Filter replaced** functionality.  
  The integration now resets the filter timer by writing the current timestamp to HR 7002/7003 (Systemair addressing), instead of only clearing alarms.

- Writable **Filter replacement period** (HR 7001 → 0-based 7000) exposed as a Number entity.

- Calculated **Exhaust air temperature** sensor.  
  Since no native Modbus register for true exhaust temperature is documented, this value is derived from extract temperature, outdoor temperature and heat recovery efficiency.

### Changed
- Auto mode is now represented as a single demand-controlled mode instead of exposing Auto Low / Auto Normal / Auto High variants in Home Assistant.

- Improved filter timer handling and presentation logic.

- Time-based Number entities now use Home Assistant standard time units where applicable.

- Removed remaining hardcoded Norwegian UI strings from backend code. All user-facing labels are now handled via translation files.

### Notes
- The exhaust air temperature sensor is calculated and not read from a native Modbus register.
- No breaking changes to existing entity IDs.
- Fully backwards compatible with existing configurations.
## [1.1.3] – 2026-02-25

### Added
- Exposed "Relative moisture extraction" as a standard sensor (enabled by default) for easier tuning of RH control.
- Exposed "Supply air temperature setpoint" as a standard sensor (enabled by default) to show what the unit is targeting.

### Changed
- These two values are no longer hidden as diagnostic-only entities.
- Replaced Modbus communication layer with a more robust implementation.
- Added internal request queue, pacing and retry/backoff logic for improved stability on sensitive gateways (e.g. SAVE Connect).
- Improved handling of Modbus read/write collisions between polling and user actions.
- Added fallback logic for input registers (FC04 → FC03) where gateways do not support FC04 correctly.
- Config Flow now performs a fast TCP preflight check before Modbus validation to better distinguish network issues from Modbus handshake problems.
- Modbus connection validation now uses the selected Gateway profile (Generic vs SAVE Connect) to match runtime behavior.
- Connection initialization delay is now profile-based:
  - Generic gateway profile no longer applies the 10s post-connect delay.
  - SAVE Connect profile keeps the conservative delay for safe-mode stability.
- Improved robustness of Modbus client shutdown to ensure sockets are properly closed across different pymodbus variants.

### Notes
- No functional changes to existing entities or services beyond the new sensors listed above.
- For the Generic gateway profile, runtime polling behavior should remain identical; changes mainly improve setup reliability and edge-case stability.
- SAVE Connect safe mode remains conservative and unchanged in behavior, aside from internal robustness improvements.

---

## [1.1.2] – 2026-02-22
### Added
- Added selectable **Gateway profile** option to tune Modbus read strategy:
  - **SAVE Connect (safe mode)**: small batches (uint32-safe), no hole bridging, forces FC03 for logical input registers
  - **Generic gateway** (EW11 etc.): normal/aggressive batching for faster polling
- Gateway profile can be changed from the integration **Options** without reinstalling.

### Changed
- Modbus client now supports profile-based read strategies (defensive vs. aggressive batching).

### Fixed
- Fixed decoding of 32-bit registers (uint32) using correct Systemair L/H word order:
  - Reads 2 registers for uint32 values
  - Decoder now uses `(high << 16) | low`
  - Fixes incorrect values such as `countdown_mode_time` (registers 1110/1111), which are now decoded directly as seconds without any division workaround.


---

## [1.1.1] – 2026-02-19
### 🐛 Bugfix release

### Fixed
- Fixed 500 error in Options / settings dialog (Config Flow options now open correctly)
- Removed duplicate entries in the Modbus register list
- Minor internal cleanup related to options handling

### Notes
- This is a maintenance release with no functional changes to entities or services
- Recommended update for all users (restores ability to change scan interval from UI)

---

## [1.1.0] – 2026-02-18
### 🧹 Register cleanup and fixes (SAVE)

### Changed
- Cleaned up and corrected the SAVE register map
- Fixed several incorrect or inconsistent register definitions (address/type/scale)
- Improved internal consistency in register handling

### Added
- Added `hvac_action` (Heating / Fan / Off) based on TRIAC register (heating element) — community contribution

### Fixed
- Climate heating state handling (removed invalid heating MODE)
- UI/HA semantics for climate state now reflect actual device state

### Notes
- No CD4 legacy support in this release (still under testing)
- This release focuses on correctness and stability of the SAVE register map

---

## [1.0.0] – 2026-02-13
### 🚀 First stable HACS release

### Added
- First stable release of **Systemair Modbus** available via HACS
- UI-based setup via Home Assistant Config Flow
- Support for Systemair SAVE ventilation units using Modbus TCP
- Sensors for temperatures, operational status, and calculated values
- Binary sensors for alarms and unit states
- Number entities for setpoints and adjustable parameters
- Select entities for operation modes (Auto, Manual, Boost, Away, etc.)
- Full support for the Home Assistant device and entity model
- English and Norwegian translations (`en`, `nb`)
- Local polling (`iot_class: local_polling`)

### Notes
- This is an unofficial community integration and is not affiliated with Systemair
