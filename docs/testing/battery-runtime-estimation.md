# Battery Runtime Estimation

> ESTIMATION ONLY. No battery was measured in this project.

## Formula

```
runtime_h = capacity_mAh x usable_fraction / average_load_mA
energy_Wh = capacity_mAh / 1000 x nominal_voltage_V
solar_panel_W = daily_energy_Wh / (peak_sun_hours x system_efficiency)
```

## Example (assumptions, not measurements)

| Load | Assumed current |
| --- | --- |
| ESP32, WiFi active | 120 mA |
| DHT22 + soil + LDR | 10 mA |
| Relay board, 2 channels | 140 mA |
| DC-DC losses (~15 %) | 40 mA |
| Total | **310 mA** |

- 10 000 mAh pack, 80 % usable: `10000 x 0.8 / 310 ≈ 25.8 h`
- Energy: `10 Ah x 3.7 V = 37 Wh`
- Daily consumption at 310 mA for 24 h: `0.31 A x 24 h x 5 V ≈ 37 Wh`
- Panel for 4 peak-sun hours at 70 % efficiency: `37 / (4 x 0.7) ≈ 13 W`

These numbers are for sizing discussion. Real consumption must be measured
with a USB power meter and logged over days; pump loads dominate and must be
sized separately.

## Why this matters

Claiming "X days of battery life" without measurement would be fabrication.
The project therefore reports only estimated ranges with explicit assumptions.
