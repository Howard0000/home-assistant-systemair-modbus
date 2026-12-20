# 🌬️ Systemair Modbus v2.1.0 — One integration. Three ways to connect. 🚀

**English** · [Les på norsk](README.no.md)

[![HACS](https://img.shields.io/badge/HACS-Default-green.svg)](https://hacs.xyz/) ![Version](https://img.shields.io/badge/Version-2.1.0-blue) ![Modbus TCP](https://img.shields.io/badge/Modbus-TCP%2FIP-0A7EA4) ![Modbus RTU](https://img.shields.io/badge/Modbus-RTU-0A7EA4)

### 🎉 A major milestone for Systemair Modbus

**Modbus TCP/IP + Modbus RTU — together in one Home Assistant integration.**

Version **2.1.0** adds a third connection type, the local **SAVE Connect 2.0 HTTP API**, and support for older **CD3** controllers, alongside Modbus TCP/IP and Modbus RTU. **Systemair SAVE** and **legacy CD4/CD3 (experimental)** controllers are supported.

- 🌐 **Modbus TCP/IP:** Connect through an Ethernet/Wi-Fi gateway such as Elfin EW11 or a compatible Systemair gateway.
- 🔌 **Modbus RTU:** Connect through an ESPHome serial interface, including Home Assistant Connect AUX-2 with a USB–RS485 adapter and ESP32-based RS485 devices with a compatible ESPHome serial proxy.
- 📡 **SAVE Connect 2.0 (HTTP API):** Connect directly to a SAVE Connect 2.0 unit on your network, without a gateway or wiring.
- 🏠 **One integration:** Familiar Home Assistant entities and controls, regardless of connection method, where supported by the controller.
- 🛠️ **Better documentation:** Dedicated [TCP/IP](docs/modbus-tcp.md), [RTU](docs/modbus-rtu.md) and [HTTP API](docs/modbus-http.md) setup guides.

The integration provides monitoring and control of Systemair ventilation units, with an emphasis on reliable communication, energy-efficient operation and stable entities. Features vary by model and configuration; see the compatibility table below for physically verified connections.

⚠️ **Notice:**\
This is an **unofficial community project** and is **not developed,
supported, or maintained by Systemair**.

⚠️ **Disclaimer:**\
This integration is provided **as-is**, without any warranty of any
kind.\
You use it **at your own risk**. The author is not responsible for any
damage, data loss, or malfunction of your ventilation system, equipment,
or property.

Always verify changes directly on the unit and ensure your system is
correctly configured.\
If in doubt, consult a qualified technician.

------------------------------------------------------------------------

## ✨ Features

### Ventilation and operation

-   Display of actual operation based on the unit's configuration
-   Temperatures (outdoor, supply air, extract air, reheater, etc.)
-   Fan speeds and operating status
-   Heat recovery
-   Filter status, remaining time and alarms
-   Proper filter reset (writes timestamp to the unit)
-   Configurable filter replacement period

### Energy efficiency

-   **Eco mode**
-   Demand-controlled ventilation (where supported by the unit)
-   Away and Holiday modes
-   Energy-efficient operation based on load and unit configuration

### Comfort

-   **Free cooling** when conditions are met
-   Party and Boost modes
-   Manual fan speed control (Low / Normal / High)
-   Writable supply air temperature setpoint
-   Calculated exhaust air temperature (derived from system values)

-   Adjustable Fireplace mode duration (SAVE, 1–60 minutes)

### User experience

-   Norwegian and English language support (follows Home Assistant
    language)
-   Consistent and stable entities
-   Built-in **buttons** for common actions
-   Robust handling of temporary Modbus connection loss

------------------------------------------------------------------------

## New in v2.1.0

- **SAVE Connect 2.0 (HTTP API):** connect through the unit's local HTTP API, without Modbus TCP. Reading and writing verified on real hardware.
- **CD3:** older units with EC controller version below 5 (for example 4.02.00) are detected automatically and use the registers they have.
- **CD4/CD3:** digital inputs (for example a fireplace function) can be controlled from Home Assistant.
- **CD4:** detailed alarms, with one sensor per alarm and a sensor showing the active alarms.
- **SAVE:** new heat recovery efficiency sensor, and corrected heat exchanger and calculated exhaust temperature sensors.
- **SAVE:** estimated airflow now also works on units that report the model as, for example, `SAVE VSR 500`.
- **Filter replaced** now restarts the filter timer.
- Adjustable settings follow Systemair's documented limits; values the unit would ignore are rejected with an error message. Supply-air setpoint 12–30 °C.
- Correct filter alarm status when an alarm is acknowledged but still active.
- Stability fixes: entities become unavailable when the unit does not answer, missing values are shown as unknown instead of invented numbers, and the polling interval is at least 10 seconds.
- **Modbus RTU:** a unit that does not answer is detected in about 20 seconds instead of several minutes.
- Requires Home Assistant **2026.10** or newer.

See [CHANGELOG.md](CHANGELOG.md) for details.

## New in v2.0.0

- Automatic model identification for SAVE and CD4, with model names in device information when available.
- Human-readable heater type for CD4.
- Adjustable Fireplace mode duration (SAVE, 1–60 minutes).
- Eco heating offset (SAVE): 0–10 °C where the register is supported.
- Slave ID 1–247 for TCP and RTU; default 1.

## 🚀 Previous improvements (v1.3.0)

v1.3.0 includes major improvements for both SAVE and legacy CD4 systems:

-   Improved SAVE heater / after-heating status and output entities
-   Improved ECO enabled / active presentation and diagnostics
-   Expanded Free Cooling controls and diagnostics
-   Added Auto / Demand Control diagnostic entities
-   Reduced the default polling interval from 10 to 30 seconds to reduce
    Modbus load and potentially improve physical touch-display stability
-   Significantly expanded legacy CD4 support
-   Native CD4 Fan entity with safe handling of manual fan stop
-   Updated CD4 Climate entity with automatic temperature range based on heater configuration
    -   12--22 °C with a configured heater
    -   15--19 °C without a configured heater
-   CD4 Manual summer / temperature OFF support
-   Expanded CD4 diagnostic register coverage

The integration is under active development with a strong focus on
correctness, stability and transparent entity behavior.

## 📋 Supported models and test status

See the compatibility table below for SAVE, CD4 and CD3 models, TCP/IP, RTU and airflow estimation.

### 🧪 CD4 (legacy) -- experimental support

Support for older Systemair units using the **CD4 controller** is
included in the integration and has been significantly expanded in
v1.3.0.

⚠️ **Important:**

-   CD4 uses a different Modbus register map than SAVE
-   Support remains **experimental** while testing on real units
    continues
-   Available features may vary between legacy unit models and
    configurations

**CD3 (from v2.1.0):** Older units with EC controller version below 5
(CD3 panel, for example EC 4.02.00) are detected automatically from the
controller version. Registers that only exist on 5.x controllers are not
read, so a few CD4 sensors are unavailable on CD3. The device shows
*(CD3)* or *(CD4)* in the model name and the EC version as firmware.
Verified on a VTR200/B and a VTR300/B with EC 4.02.00.

### What currently works

-   Native Home Assistant **Fan entity** for fan control
    -   Off / Low / Medium / High
    -   Off is only available when manual fan stop is supported by the unit
-   Native Home Assistant **Climate entity**
    -   Supply-air temperature control with an automatically selected range:
        -   12--22 °C with a configured heater
        -   15--19 °C without a configured heater
    -   Off / Manual summer mode
    -   Current supply-air temperature
    -   Fan mode control directly from the Climate entity
    -   Heating state based on actual reheater status
-   Supply, extract, exhaust, outdoor and overheat/frost-protection
    temperatures
-   Actual SF / EF RPM values
-   Rotor, reheater, defrost and alarm status
-   Filter status and basic system values
-   Technical and raw CD4 values are available as diagnostic entities
    where appropriate

**Climate Off and Fan Off are separate functions.**

Climate Off sets the CD4 temperature regulation to Manual summer /
temperature OFF. It does **not** stop the ventilation fans.

Fan Off is only available when the unit reports that manual fan stop is
supported.

### 🔌 CD4/CD3 digital inputs (from v2.1.0)

The CD4 control board has seven **digital inputs (DI1–DI7)**. These are terminals where a switch or contact can be connected, for example a button on the wall. When the contact closes, the unit does whatever that input is configured to do.

The integration can **activate these inputs from Home Assistant**, exactly as if the contact were closed physically:

| Switch | What the input does |
|---|---|
| **DI 1, DI 2, DI 3** | Freely configurable fan combination. Each input is set up in the CD panel service menu (**Config DI 1–3**) with the supply fan (SF) and extract fan (EF) at off, low, nom or high. Example: "SF high EF nom" creates overpressure, which is used as a **fireplace function**. |
| **DI 5 extended running/boost** | Extended/forced running. Overrides the selected fan speed. |
| **DI 7 away/home** | The home/leave function. |

DI4 (heater on/off) is deliberately not exposed, and DI6 (damper test) is read-only.

**How to use it:**

1. Find out which input is configured for the function you want to control. Check **Config DI 1–3** in the CD panel service menu, or the installation documentation.
2. The switches are **disabled by default**. Open the CD4 device in Home Assistant, enable only the input you use, and consider renaming it, for example "Fireplace" for DI 3.
3. Turn the switch on to activate the function and off to end it.

**Good to know:**

- The switch shows whether the **function is actually active**, whether it was triggered from Home Assistant, a physical switch or wirelessly.
- If the physical contact is closed, the function **cannot** be turned off from Home Assistant. The switch then returns to on at the next update.
- Activating an input that is not configured most likely does nothing. If it is configured for something other than you expect, *that* happens. Only enable inputs you know the purpose of.
- Tested on a VTR300 (CD4) over Modbus TCP, and on a VTR300/B with CD3 (EC 4.02.00). Not available through SAVE Connect 2.0.

### Testing and feedback

Legacy CD4 support has been tested extensively on physical VSR 500/CD4
hardware for v1.3.0.

The following behaviour has been verified on real hardware:

-   Bidirectional temperature control between Home Assistant and the CD4 controller
-   Climate Off / Manual summer mode and return to temperature control
-   Automatic temperature range based on heater configuration:
    -   12--22 °C with the electrical heater enabled/configured
    -   15--19 °C without the electrical heater enabled/configured
-   Heat-recovery status reflecting physical operation of the unit
-   Electrical reheater status reflecting physical operation
-   Fan control and relevant sensor values

CD4 remains marked as experimental because legacy units and configurations
may differ. Additional reports from other CD4-based systems are therefore
still very welcome.

Please report both successful tests and unexpected behaviour via GitHub
Issues.

----------------------------------------------------------------------
 ## ✅ Tested units / compatibility

**✅ = physically tested connection. — = no confirmed physical test (does not mean unsupported).** The HTTP API is only available on SAVE units with SAVE Connect 2.0.

**Airflow estimation** indicates a model-specific calculation is available in the integration, not that it has been independently verified against measured airflow. In particular, the maximum airflow value for VTR 300 SAVE has not been independently verified. This calculation is not available for CD4.

| Series | Model / type | Controller | TCP/IP tested | RTU tested | HTTP API tested | Airflow estimation (m³/h) |
|---|---|---|:---:|:---:|:---:|:---:|
| VSR | VSR 150 | CD4 | — | — | — | ❌ |
| VSR | VSR 150/B | SAVE | — | — | — | ✅ |
| VSR | VSR 200/B | SAVE | — | — | — | ✅ |
| VSR | VSR 300 | SAVE | ✅ | — | — | ✅ |
| VSR | VSR 300 | CD4 | — | — | — | ❌ |
| VSR | VSR 300DE | CD4 | — | — | — | ❌ |
| VSR | VSR 400 | SAVE | — | — | — | ✅ |
| VSR | VSR 500 | SAVE | — | — | ✅ | ✅ |
| VSR | VSR 500 | CD4 | ✅ | — | — | ❌ |
| VSR | VSR 700 | SAVE | — | — | — | ✅ |
| VTR | VTR 100/B | SAVE | — | — | — | ✅ |
| VTR | VTR 150K | SAVE | — | — | — | ✅ |
| VTR | VTR 150K | CD4 | ✅ | — | — | ❌ |
| VTR | VTR 150/B | SAVE | — | — | — | ✅ |
| VTR | VTR 200B | CD4 | ✅ | — | — | ❌ |
| VTR | VTR 200B | CD3 | — | ✅ | — | ❌ |
| VTR | VTR 250/B | SAVE | ✅ | — | ✅ | ✅ |
| VTR | VTR 275/B | SAVE | — | — | — | ✅ |
| VTR | VTR 300 | SAVE | ✅ | — | — | ✅ |
| VTR | VTR 300 | CD4 | ✅ | — | — | ❌ |
| VTR | VTR 300 | CD3 | — | — | — | ❌ |
| VTR | VTR 350/B | SAVE | ✅ | — | — | ✅ |
| VTR | VTR 500 | SAVE | ✅ | ✅ | — | ✅ |
| VTR | VTR 500 | CD4 | — | — | — | ❌ |
| VTR | VTR 700 | SAVE | — | — | — | ✅ |
| VTC | VTC 100 | CD4 | — | — | — | ❌ |
| VTC | VTC 200 | CD4 | — | — | — | ❌ |
| VTC | VTC 200-1 | SAVE | — | — | — | ✅ |
| VTC | VTC 300 | SAVE | — | — | — | ✅ |
| VTC | VTC 300 | CD4 | — | — | — | ❌ |
| VTC | VTC 500 | SAVE | — | — | — | ✅ |
| VTC | VTC 700 | SAVE | — | — | — | ✅ |
| VTC | VTC 700 | CD4 | — | — | — | ❌ |
| VSC | VSC 100 | SAVE | — | — | — | ✅ |
| VSC | VSC 200 | SAVE | — | — | — | ✅ |
| VSC | VSC 300 | SAVE | — | — | — | ✅ |
| VR | VR 400 | CD4 | — | — | — | ❌ |
| VR | VR 700 | CD4 | ✅ | — | — | ❌ |
| VR | VR 700DK | CD4 | — | — | — | ❌ |
| VR | VR 400DE | CD4 | — | — | — | ❌ |

**Previously documented testing:** VSR 300, VTR 250/B, VTR 300 and VTR 500 (SAVE) over TCP/IP, plus VSR 500 (CD4) and VTR 150K (CD4) over TCP/IP. VTR 350/B has been reported working but not fully tested across all features. VTR 500 SAVE has been tested for reads and writes over RTU with both AUX-2 and ESP32-C6. VTR 200B with CD4 (EC 5.09.00) has been tested over TCP/IP, and VTR 300 with CD4 over TCP/IP. VTR 200B with CD3 (EC 4.02.00) has been tested over RTU. VTR 300 with CD3 (EC 4.02.00) has been reported working (CD3 detection, temperature and digital inputs), but the connection type was not reported.

**SAVE Connect 2.0 (HTTP API):** reading and all writable entities verified on a SAVE VSR 500 (IAM SW 1.4.0, MB SW 1.23.0/1.24.0); reading verified on a SAVE VTR 250 (IAM SW 1.4.0).

---

## 🏗️ Prerequisites -- unit selection and airflow

This integration assumes that the ventilation system is **properly
designed and correctly dimensioned**.

-   The air handling unit must be selected based on actual airflow
    requirements (m³/h)
-   Airflows per zone must be correctly balanced and commissioned
-   Home Assistant does **not** replace professional ventilation design

The integration builds on the unit's existing configuration and
provides: - monitoring - control - automation

Incorrect unit selection or airflow configuration cannot be compensated
for by software.

------------------------------------------------------------------------

## 🖥️ Example Lovelace card

The image below shows an example Lovelace card built manually in Home
Assistant using entities provided by this integration.

> The card itself is **not included** and can be freely customized to
> suit your setup.

![Ventilation Card](image/Ventilasjon%20kort.png)

------------------------------------------------------------------------

## 📦 Installation (HACS)

### Requirements

- Home Assistant **2026.10** or newer
- A Systemair SAVE or CD4 unit with compatible Modbus access
- HACS for the recommended installation method
- A compatible TCP/IP gateway, an RTU serial connection, or a SAVE Connect 2.0 unit reachable over the network

### Install the integration

1. Open **HACS → Integrations**.
2. Search for **Systemair Modbus** and select **Download**. If not available in the HACS search, add the repository as a **Custom repository** of type **Integration**.
3. Restart Home Assistant.
4. Navigate to **Settings → Devices & Services → Add integration → Systemair Modbus**.
5. Select **Modbus TCP/IP (network)**, **Modbus RTU (serial)**, or **Systemair SAVE Connect 2.0 (HTTP API)**.
6. Follow the corresponding connection guide below.

### 🔌 Connection guides

| Connection | Guide | Example hardware |
|---|---|---|
| Modbus TCP/IP | **[TCP/IP – English](docs/modbus-tcp.md)** · [Norsk](docs/modbus-tcp.no.md) | Elfin EW11, Systemair SAVE Connect |
| Modbus RTU | **[RTU – English](docs/modbus-rtu.md)** · [Norsk](docs/modbus-rtu.no.md) | Home Assistant Connect AUX-2 with USB-to-RS485 adapter |
| SAVE Connect 2.0 (HTTP API) | **[HTTP API – English](docs/modbus-http.md)** | Systemair SAVE Connect 2.0 with IAM firmware 1.4.x |

The TCP/IP and RTU guides cover physical wiring, Home Assistant configuration and troubleshooting. **AUX-2 requires an external USB-to-RS485 adapter connected to its USB port** to connect to the ventilation unit's RS485 A/B terminals.

### 🌐 Systemair SAVE Connect 2.0 (HTTP API)

> **Requires v2.1.0 or newer.**
>
> Reading and all writable entities are verified on a SAVE VSR 500 with IAM SW 1.4.0 (MB SW 1.23.0 and 1.24.0), and reading on a SAVE VTR 250 with IAM SW 1.4.0. Feedback from other models is welcome in the issues.

Some **SAVE Connect 2.0** units do not expose Modbus TCP. Instead, the unit runs a small web server on **port 80** (the "SystemAir IAM" web interface) that exposes the same registers through a compact HTTP API. This connection type uses that API; no gateway, adapter or wiring is required.

```text
Home Assistant ── HTTP on port 80 ── Systemair SAVE Connect 2.0 (IAM web server)
```

**Setup**

1. Open **Settings → Devices & Services → Add integration** and select **Systemair Modbus**.
2. Choose **Systemair SAVE Connect 2.0 (HTTP API)**.
3. Enter the connection settings:

| Field | Description |
|---|---|
| **IP address / hostname** | The unit's address on your network, for example `192.168.10.65`. IPv6 addresses are entered without brackets (`fd00::1`). |
| **Port** | `80` (the unit's built-in web server). |
| **Scan interval (seconds)** | Polling interval. `30` is a sensible default; each poll is a small number of HTTP requests. |

**Model support:** SAVE only. The unit model is read from the unit's `/unit_version` endpoint (for example `SAVE VTR 250`), so the device name is filled in automatically.

**Requirements:** Home Assistant **2026.10** or newer, and network access from Home Assistant to the unit on port 80.

**Security note:** on the tested firmware (IAM SW 1.4.0), the register API (`/mread` and `/mwrite`) is **unauthenticated**. The web interface password is a client-side gate only — it issues no cookie and no token, and the API answers regardless of credentials. Anyone who can reach port 80 can read and write registers. Keep the unit on a **trusted VLAN**, do not expose port 80 to the internet, and treat the web password as a convenience rather than a security control. The integration therefore asks for no password, and only writes registers and values listed in its write contract.

See the **[HTTP API connection guide](docs/modbus-http.md)** for verification steps and troubleshooting.

---

## 🔄 Upgrading from earlier versions

### Restore legacy SAVE entity IDs

Under **Settings → Devices & Services → Systemair Modbus → Configure (Options)**, you can find the option **“Restore legacy SAVE entity IDs (one-time operation, backup required)”**.

This one-time option is intended for users who need to restore previous SAVE entity IDs after changes to the integration. It is normally **not required** for installation or upgrades.

**Create a Home Assistant backup before using this option.** Do not enable it if your existing entities already work as expected.

When restoring earlier IDs, Recorder may report warnings if history already exists. History from temporary IDs may not be merged into the original history. This does not affect Modbus communication or control. Verify entities after upgrading.

---

## ℹ️ Limitations and technical notes

-   **Pressure Guard** is an internal safety function of the unit\
    → exposed as status only (read-only)
-   Not all SAVE models support full stop via Modbus\
    → where full stop is unavailable, the lowest possible fan speed is
    used
-   Available features depend on unit model and configuration
-   Adjustable settings follow Systemair's documented limits; the free
    cooling start/end hour accepts 0–8 and 21–23 only
-   Temperature writes assume the control panel is set to °C

## 🙏 Acknowledgements

The Elfin EW11 (Modbus RTU → TCP) installation guide is based on work
published on [domotics.no](https://www.domotics.no/), written by **Mads
Nedrehagen**.

Special thanks to [**Ztaeyn**](https://github.com/Ztaeyn) for
contributing improvements to climate state handling (`hvac_action`)
based on the TRIAC register.

Special thanks to [**larstobi**](https://github.com/larstobi) for
contributions and testing of the CD4 support, including register
information and work on fan control that helped shape the further
development of the new CD4 implementation.

Special thanks to [**stboee**](https://github.com/stboee) for extensive
SAVE register research, feature proposals and testing related to heater
output, ECO, Free Cooling and Auto / Demand Control support.

Special thanks to [**gljo**](https://github.com/gljo) (Glen Tore Johansen)
for extensive and highly valuable testing on physical VSR 500/CD4 hardware.
His testing was a major contribution to the v1.3.0 CD4 implementation and
verified bidirectional temperature control, Manual summer / Off behaviour,
heater-dependent 12--22 °C and 15--19 °C temperature ranges, heat-recovery
status, electrical reheater status, fan control and general CD4 behaviour.

Special thanks to [**technot80**](https://github.com/technot80) for
safer Modbus TCP writes, the SAVE Connect 2.0 HTTP API connection and
the corrected heat recovery sensors.

Special thanks to [**ChristopherSkarsethstuen**](https://github.com/ChristopherSkarsethstuen)
for CD4 digital input control, detailed alarms and CD3 support, and to [**egilje**](https://github.com/egilje)
for the fireplace request and finding the coil address.

Special thanks to [**anbugge**](https://github.com/anbugge), [**egilje**](https://github.com/egilje),
[**eireit**](https://github.com/eireit) and [**markopill**](https://github.com/markopill) for
testing on real hardware in v2.1.0: CD3, Modbus RTU and SAVE Connect 2.0.

Special thanks to [**francisrath**](https://github.com/francisrath) for
register findings that corrected the filter reset, alarm states and
setpoint limits.

An AI assistant has been used to support troubleshooting, refactoring,
and documentation improvements during development.

This integration is **independently developed** as a modern Home
Assistant integration.

------------------------------------------------------------------------

## 📝 License

MIT -- see `LICENSE`
