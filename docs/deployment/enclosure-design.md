# Enclosure Design (conceptual)

> This document is a design reference. No enclosure has been built or tested in
> this project. All illustrations are conceptual.

## 1. Requirements

- IP65 (dust tight, water jets) minimum for outdoor use; IP67 preferred.
- UV-stable material (ABS is not UV stable; use ASA/polycarbonate or a shaded
  installation).
- Space for ESP32, relay board, DC-DC converter, terminals, and the battery
  (keep battery in its own ventilated compartment if possible).
- Cable entries with strain relief.

## 2. Conceptual layout

```
+--------------------------------------------------+
|  IP65 enclosure                                   |
|                                                   |
|  [ESP32 DevKit]   [3-channel relay board]          |
|                                                   |
|  [DC-DC converter]       [fuse + terminals]       |
|                                                   |
|  [desiccant bag]                                  |
+------|-----------------|------------------|-------+
       |                 |                  |
  cable gland       cable gland        cable gland
  (sensors)         (pump/valve)       (power)
       |
  sensor conduit
```

All entry points on the underside so water cannot run in along the cables.

## 3. Sealing and hardware

| Item | Recommendation |
| --- | --- |
| Cable glands | M12/M16 nylon, matching cable diameter, with gasket |
| Sealing | Silicone gasket in the lid groove; silicone sealant around glands if needed |
| Screws | Stainless steel (A2) to avoid rust |
| Desiccant | Rechargeable silica gel, checked monthly |
| Conduit | UV-rated PVC for sensor and power cables |
| Relay isolation | Keep mains/12 V switching wires separated from sensor wires |
| Ventilation | Pressure-equalization membrane if temperature swings are large |

## 4. Sensor placement around the enclosure

- Temperature/humidity sensor must be **outside** the sealed box in a
  radiation shield (see [sensor placement](sensor-placement.md)).
- Soil probe cable enters through a gland and runs in conduit.
- LDR should face the crop canopy, not be shaded by the box.
- Antenna (if LoRa/WiFi remote) must not be inside a metal enclosure.

## 5. Maintenance

- Monthly: inspect gasket, desiccant colour, cable glands, corrosion.
- Quarterly: recalibrate the soil sensor, clean the radiation shield.
- After storms: check for water ingress and loose connections.
- Keep the enclosure lid fastened: IP65 only holds when closed correctly.

## 6. Environmental protection

- Radiation shield for temperature/humidity.
- Conformal coating on exposed electronics is optional, but do not coat
  connectors or the DHT22 sensing element.
- Add a fuse and reverse-polarity protection on the power input.
- Use an earth/ground point for the pump or solenoid circuit.
