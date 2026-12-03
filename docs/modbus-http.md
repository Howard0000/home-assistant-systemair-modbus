# SAVE Connect 2.0 (HTTP API) – connection guide

**Systemair Modbus for Home Assistant · SAVE**

[← Back to README](../README.md)

This guide explains how to connect a **Systemair SAVE Connect 2.0** unit to Home Assistant through the unit's built-in HTTP API. Use this method when the unit does not expose Modbus TCP and you do not want to add a gateway or serial adapter.

> **Safety:** This is an unofficial community project. Verify every change on the ventilation unit's own control panel. If you are unsure about the unit's configuration, consult a qualified technician.

## 1. Connection overview

```text
Home Assistant ── HTTP on port 80 ── SAVE Connect 2.0 (IAM web server)
```

The SAVE Connect 2.0 controller runs the **SystemAir IAM** web interface on port 80. The same web server exposes the unit's Modbus registers through a small HTTP API:

```text
GET /mread?{"<register>":<wordCount>,...}
GET /mwrite?{"<register>":<value>,...}
```

The integration uses this API instead of Modbus TCP or RTU. No RS485 wiring, USB adapter or external gateway is involved.

> **Note:** This is the **HTTP API connection method**, not Modbus TCP. The unit's Modbus TCP port (502) is not used and is typically closed. Choose **Modbus TCP/IP** only for an external RS485-to-TCP gateway such as an Elfin EW11.

## 2. Requirements

- A Systemair **SAVE** unit with a **SAVE Connect 2.0** controller (IAM web interface). The tested unit reports IAM SW `1.4.0`.
- Home Assistant **2026.10** or newer, with **Systemair Modbus** installed.
- Network connectivity from Home Assistant to the unit on **port 80**.
- The unit's web interface password, if one has been configured. It is optional for this connection type.

> **Note:** SAVE and CD4 use different register maps. The HTTP API connection supports **SAVE** only. CD4 controllers are supported over Modbus TCP/IP or RTU.

## 3. Before you start

1. Open the unit's web interface in a browser, for example `http://192.168.10.65`.
2. Confirm the page loads and that you can log in. This verifies network access and the password.
3. Note the IP address. A DHCP reservation or static address is recommended so the integration keeps working after a reboot.

## 4. Add the integration in Home Assistant

### 4.1 Select the connection type

1. Install **Systemair Modbus** if it is not already installed, then restart Home Assistant if required.
2. Open **Settings → Devices & Services → Add integration**.
3. Search for and select **Systemair Modbus**.
4. Choose **Systemair SAVE Connect 2.0 (HTTP API)** and select **Submit**.

### 4.2 Enter the connection settings

| Field | Description |
|---|---|
| **IP address / hostname** | The unit's address on your network, for example `192.168.10.65`. IPv6 addresses are entered without brackets (`fd00::1`). |
| **Port** | `80`. The unit's web server listens on the standard HTTP port. |
| **Slave ID** | Keep `1`. The HTTP API is pre-addressed and does not use a Modbus slave ID; the value is stored for consistency with the other connection types. |
| **Password** | The web interface password, if one is set. It is stored in the config entry and sent as optional HTTP Basic authentication. The register API does not require it. |
| **Scan interval (seconds)** | Polling interval. The default is `30`. Each poll consists of a small number of HTTP requests. |

Select **Submit**. Before creating the entry, the config flow verifies the endpoint is a Systemair unit: it reads `/unit_version` and requires a non-empty `MB Model`, falling back to checking that the supply-air setpoint register (2000) holds a plausible 10.0-30.0 °C value. If the unit cannot be reached, Home Assistant shows **Failed to connect**.

## 5. Verify communication

After the entry is created, wait one polling interval and check the following.

### 5.1 Device name

The device should be named after the detected model, for example **Systemair SAVE VTR 250 (SAVE)**. The model name is read from the unit's `/unit_version` endpoint and should match the label on the unit.

### 5.2 Sensors and controls

- Temperature, fan speed, filter and status sensors should populate.
- No entity should remain `unknown` or `unavailable` after the first successful poll.

### 5.3 Compare a value with the web interface

The web interface has a **Modbus Registers** pane that reads and writes a single register.

> **Register numbers.** The web interface's Modbus Registers pane takes the **same number the integration uses internally** (the API key). That number is the register number in the Systemair documentation (PDF) **minus one**: if you are reading a datasheet, subtract one before typing it into the pane or comparing it with the integration. The table below lists the PDF number, so it can be matched directly against the datasheet.

Example values observed on a SAVE VTR 250 (IAM SW 1.4.0). Values change with operating conditions; use them as a format check, not as fixed references.

| Register (PDF) | Meaning | Example raw value | Home Assistant shows |
|---|---|---|---|
| 2001 | Supply air temperature setpoint | `170` | 17.0 °C |
| 1161 | Active user mode | `0` | Auto |
| 1101 | Holiday mode duration | `10` | 10 days |
| 2505 | ECO mode enabled | `1` | On |

If the values match, the connection is working.

## 6. Security

On the tested firmware (IAM SW 1.4.0), the register API is **unauthenticated**:

- `GET /mread?...` returns register values without any credentials.
- HTTP Basic authentication is accepted but **ignored** — a request with an incorrect password still returns data.
- The web interface login is a client-side gate only. It issues no cookie and no token; later requests carry no credential.
- `POST /auth/login` answers `{"authenticated":true}` or `401 Invalid credentials`, but this only affects the browser UI.

Consequences:

- Anyone who can reach port 80 can **read and write** the unit's registers.
- Keep the unit on a **trusted VLAN**.
- Do not expose port 80 to the internet or to guest networks.
- Treat the web interface password as a convenience, not a security control.

The integration restricts its own write operations to a fixed allowlist of known-safe registers, but this protects only against mistakes in the integration, not against other clients on the network.

## 7. Troubleshooting

### "Failed to connect"

- Verify the IP address and that `http://<ip>/` loads in a browser from another device on the same network.
- Check VLAN and firewall rules for port 80.
- Confirm the unit is a **SAVE Connect 2.0** with the IAM web interface, not a unit that only offers Modbus TCP.

### HTTP 200 with an empty body `{}`

The unit answers `200 OK` with `{}` when the request is malformed or contains no valid register pairs. In a browser this usually means the braces or quotes were not encoded correctly.

- Use `%22` for quotes, for example `http://192.168.10.65/mread?{%222000%22:1}` (API key 2000 = PDF register 2001).
- `GET /mread` without a payload also returns `{}`; this is not an error.

### Unknown registers read `0` silently

The API does not report invalid registers. An address that does not exist returns `0`, exactly like a real register whose value is zero. A malformed pair is skipped, and the rest of the request is still answered.

- Verify the register number against the Systemair documentation.
- Remember the **− 1** offset: the API key is the PDF register number minus one.
- Numbers above 65535 wrap around silently (for example `99999` becomes `34463`). Use only the documented range.

### `MB DISCONNECTED`

The web server answered, but its internal RS485 link to the controller board is down. Home Assistant retries once, then reports the update as failed.

- Check that the unit is powered and that the display/panel is working.
- This is an internal fault in the unit, not a network problem. Power-cycle the unit if the condition persists.
- Polling resumes automatically once the internal link recovers.

### Sensors do not update

- Check the scan interval; each poll is a handful of HTTP requests.
- Confirm another client is not polling the web interface aggressively at the same time.
- Look for `systemair_modbus` warnings in **Settings → System → Logs**.

### Values look wrong

- Check the decimal scaling. Temperatures are transmitted in tenths of a degree (`170` = 17.0 °C).
- Signed values are transmitted as unsigned 16-bit words; negative temperatures appear as values above 32767.
- 32-bit counters use two registers: the low word at the API register address and the high word at the next address. Both must be read (the integration requests them with a word count of `2`).

## 8. Related documentation

- [Main README](../README.md)
- [Modbus TCP/IP guide](modbus-tcp.md)
- [Modbus RTU guide](modbus-rtu.md)
- Use the repository's **Issues** tab for reports and feedback.
