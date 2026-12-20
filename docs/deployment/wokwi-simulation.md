# Wokwi Virtual Hardware Simulation

## 1. What is simulated

Wokwi runs the real ESP32 firmware against virtual peripherals in the browser
or the VS Code extension. No physical ESP32, sensors, relays, pump or battery
are required.

| Firmware signal | Wokwi part | Pin |
| --- | --- | --- |
| Soil moisture (analog) | `wokwi-potentiometer` | GPIO34 (input-only) |
| DHT22 temperature/humidity | `wokwi-dht22` | GPIO4 |
| LDR light sensor | `wokwi-photoresistor-sensor` | GPIO35 (input-only) |
| Pump relay indicator | LED + 1k resistor | GPIO25 |
| Fan relay indicator | LED + 1k resistor | GPIO26 |
| Grow light relay indicator | LED + 1k resistor | GPIO27 |
| Emergency stop | push button | GPIO32 (INPUT_PULLUP) |

Files:

- `firmware/diagram.json` - virtual circuit
- `firmware/wokwi.toml` - firmware binary/ELF paths for the Wokwi VS Code extension or CLI
- `firmware/platformio.ini` - ESP32 build

## 2. How to run (Wokwi for VS Code)

Requirements: VS Code, the PlatformIO IDE extension, the Wokwi simulator
extension and a Wokwi account license (free tier available).

```powershell
cd firmware
..\.venv\Scripts\pio.exe run -e esp32dev
```

Then open `firmware/diagram.json` in VS Code and press the Wokwi start button.
The firmware connects to `Wokwi-GUEST` WiFi; set `MQTT_HOST` in
`firmware/include/secrets.h` before building.

The Wokwi web editor can also be used, but the PlatformIO project must then be
supplied as compiled firmware plus `diagram.json`.

## 3. Required virtual scenarios

| Scenario | How to reproduce |
| --- | --- |
| Dry soil | Turn the soil potentiometer toward ~3100 (ADC high = 0-20 %) or serial `sim soil 18` |
| Moderate soil | Potentiometer mid-range / `sim soil 45` |
| Wet soil | Potentiometer low / `sim soil 78` |
| High temperature | DHT22 panel slider to 35 °C / `sim temp 36` |
| Low temperature | DHT22 slider to 15 °C / `sim temp 16` |
| Low light | Photoresistor dark slider / `sim light 80` |
| Normal light | Photoresistor mid slider / `sim light 700` |
| Sensor disconnection | Delete a wire in the running simulation / `sim soil fault` |

The firmware serial console also supports full presets:

```
sim scenario dry
sim scenario hot
sim scenario dark
sim scenario sensor-fault
sim clear
```

Injected values are printed with a `[SIM]` prefix and are only compiled in when
`SIMULATION_INJECTION_ENABLED` is set (default in this demo). They are never
presented as hardware measurements.

## 4. Networking limitation (important)

Wokwi's public simulator gives the virtual ESP32 internet access through the
`Wokwi-GUEST` WiFi. That does **not** make `localhost` or `127.0.0.1` of the
developer machine reachable: from the simulated device those addresses are the
simulator itself.

Supported options:

1. **Wokwi IoT Gateway** - runs locally and bridges the simulated device to the
   local network, allowing it to reach a Mosquitto broker on the developer PC.
2. **Public broker** - point `MQTT_HOST` to a public test broker (e.g.
   `test.mosquitto.org`) for a connectivity demo. Do not send real farm data.
3. **Simulator bridge** (`scripts/simulator_bridge.py`) - a clearly labelled
   Python process that emulates the ESP32 contract against the local broker.
   This exercises MQTT -> FastAPI -> PostgreSQL -> dashboards without Wokwi.
   It is **not** hardware and its values are synthetic.

The architecture chosen for local demos in this repository is option 3 when
the Wokwi IoT Gateway is not available, while the ESP32 firmware and Wokwi
project remain the primary hardware demonstration. The bridge never pretends
to be the ESP32.

## 5. Verification status in this environment

- Wokwi project files created: **yes**.
- Static readiness validated (`scripts/validate_wokwi_readiness.py`):
  `diagram.json` has the required integer `version: 1`, `editor: "wokwi"`,
  11 uniquely identified parts, no dangling connections, the serial monitor is
  wired, and every firmware pin in `config.h` matches the expected part pin.
  `wokwi.toml` points at the existing `firmware.bin`/`firmware.elf`.
- Firmware compiled for ESP32: **yes** - `pio run -e esp32dev` succeeded
  (RAM 14.5 %, Flash 61.7 %).
- Wokwi CLI installed: **no** (`wokwi-cli` not on PATH).
- Wokwi token available: **no** (`WOKWI_CLI_TOKEN` not set).
- Wokwi simulation actually executed: **no** - no account/token or VS Code
  Wokwi extension. No Wokwi screenshots are claimed.

To run it on a machine with Wokwi access: build the firmware, install the
Wokwi extension (or `wokwi-cli`), provide `WOKWI_CLI_TOKEN`, open
`firmware/diagram.json` and start the simulation.
