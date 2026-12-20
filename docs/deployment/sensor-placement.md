# Sensor Placement (conceptual)

> Design guidance only. No sensors were installed in real soil in this project.

## 1. Soil moisture probe

- Insert at the crop **root zone** (typically 10-20 cm, depending on crop).
- Place at least 10 cm from the drip emitter/irrigation point so the reading is
  representative rather than saturated near the source.
- Use 2-3 probes per zone and average them to reduce local variability.
- Avoid stones, air gaps, and the surface crust: poor contact produces false
  dry readings.
- Keep the electronics above the water line; only the probe goes into soil.
- Install vertically or at a slight angle for easier removal.

## 2. Temperature and humidity (DHT22)

- Place inside a **radiation shield** (white louvered plate) at 1.5-2 m,
  away from the enclosure, soil, and direct sunlight.
- Never place the DHT22 inside a sealed enclosure: it would measure the box.
- Keep it away from the pump motor and power converter heat.

## 3. Light sensor (LDR)

- Face the canopy at the same angle as the leaves.
- Shield from the grow-light enclosure if measuring daylight.
- The estimate is approximate: the LDR model needs calibration against a
  lux meter.

## 4. Water tank (future extension)

- Ultrasonic sensor mounted square to the water surface, above max level.
- Account for foam and condensation; use median filtering.

## 5. Cable routing

- Separate power and sensor cables; use shielded cable for long runs.
- Drip loop before every cable gland.
- Label both ends; keep a wiring diagram in the enclosure.

## 6. Placement checklist

- [ ] Probe in root zone, good soil contact
- [ ] DHT22 shaded and ventilated
- [ ] LDR oriented like the canopy
- [ ] Enclosure off the ground, lid sealed
- [ ] Cables strain-relieved and drip-looped
- [ ] Emergency stop reachable
