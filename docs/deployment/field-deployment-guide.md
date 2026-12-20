# Field Deployment Guide (conceptual)

> NO physical deployment was performed in this project. This is a professional
> commissioning checklist only. The working demonstration is the Wokwi virtual
> hardware plus the software stack.

## 1. Site survey

- Soil type, crop, root depth, slope, drainage.
- Water source: tank capacity, pump voltage and flow rate.
- Sun exposure for solar sizing.
- WiFi/MQTT coverage at the node location, or plan LoRa/ESP-NOW.
- Flood risk and livestock/equipment hazards.

## 2. Bill of materials (real deployment)

| Item | Notes |
| --- | --- |
| ESP32 DevKit V1 | Or a weatherproof enclosed equivalent |
| Capacitive soil moisture probe | 2-3 per zone |
| DHT22 in radiation shield | Temperature/humidity |
| LDR module + lux calibration | Light |
| 3-channel relay board + contactors | Pump/fan/light |
| Pump, tank, drip lines | Sized for the crop |
| 12 V power supply or solar system | See power management |
| IP65 enclosure, glands, conduit | See enclosure design |
| Fuses, terminals, earth | Safety |

## 3. Wiring

1. Power off everything.
2. Mount the enclosure off the ground, lid accessible.
3. Route sensor cables through drip loops into glands.
4. Connect sensors to the documented GPIOs (34/35 are input-only).
5. Connect relays; keep pump power on a separate fused circuit.
6. Install the emergency stop on the actuator power path.
7. Verify polarity and fuse ratings before applying power.

## 4. Firmware provisioning

1. Copy `firmware/include/secrets.h.example` to `secrets.h` and set WiFi,
   broker host and MQTT credentials.
2. Build: `pio run -e esp32dev`; upload: `pio run -e esp32dev -t upload`.
3. Open the serial monitor (115200 baud) and check the boot banner, WiFi and
   MQTT connection.
4. Calibrate the soil probe: dry air ADC and water ADC -> `SOIL_ADC_DRY/WET`.
5. Calibrate the LDR against a lux meter if light thresholds matter.

## 5. Platform commissioning

```powershell
Copy-Item .env.example .env    # edit credentials
docker compose up -d mosquitto postgres backend
docker compose --profile dashboards up -d nodered grafana
```

- Open http://localhost:8000/docs and check `/health`.
- Import `frontend/nodered/flows.json` into Node-RED and open
  http://localhost:1880/farm.
- Open Grafana at http://localhost:3000 (provisioned dashboards).
- Verify telemetry appears in all three views.

## 6. Acceptance tests

- [ ] Device online/offline shown correctly after unplugging.
- [ ] Pump turns on below 30 % soil and off above 65 %.
- [ ] Manual command rejected in auto mode, accepted in manual mode.
- [ ] Emergency stop turns everything off.
- [ ] Max runtime stops the pump.
- [ ] Invalid soil reading keeps the pump off.
- [ ] Alerts appear for sensor faults.
- [ ] Data persists after a backend restart.

## 7. Maintenance

| Period | Task |
| --- | --- |
| Weekly | Check dashboard, tank level, alerts |
| Monthly | Clean probe, inspect enclosure seal, desiccant |
| Quarterly | Recalibrate soil sensor, verify relay function |
| Yearly | Replace desiccant/battery, review logs |

## 8. Decommissioning

- Stop the pump, disconnect actuator power.
- Power off the controller and remove the battery.
- Dispose of Li-ion batteries at a proper facility.
- Export historical data from PostgreSQL before removing the installation.
