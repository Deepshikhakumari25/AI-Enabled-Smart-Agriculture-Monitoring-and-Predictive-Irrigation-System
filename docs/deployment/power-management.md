# Power Management (conceptual)

> No battery, solar panel or converter was built or measured in this project.
> The Wokwi simulation is powered by the simulator. All runtime numbers below
> are calculations with stated assumptions, not measurements.

## 1. Demo power

- ESP32 DevKit V1 via USB (5 V) from the development PC.
- Wokwi: no power hardware at all.
- Relay LEDs in the simulation represent relay channels; a real relay board
  draws far more current and needs its own 5 V supply.

## 2. Conceptual solar architecture

```
Solar panel (12 V nominal)
   -> Solar charge controller with MPPT or PWM (NOT a bare TP4056)
      -> LiFePO4 / lead-acid battery with BMS/protection
         -> Fuse
            -> DC-DC buck (12 V -> 5 V for ESP32 + relay board)
               -> ESP32 + sensors
               -> Pump via relay/contactor (separate fused circuit)
```

## 3. Why TP4056 alone is not enough

The TP4056 is a **linear Li-ion charger**, not a solar power manager:

- No MPPT: a solar panel's operating point is not tracked, wasting power.
- No input protection against reverse current or overvoltage from a panel.
- Many modules have no load-sharing: charging and load at the same time can
  confuse the termination logic.
- No battery protection unless the board includes a DW01/FS312 style circuit.
- Thermal limits when the panel voltage is high or the battery is large.

Use a proper solar charge controller (or a dedicated solar/battery power-path
IC) plus a protected battery pack.

## 4. Runtime estimation (estimate, not measurement)

```
average_current_mA = ESP32_active + sensors + relay_board + converter_losses
runtime_h = battery_capacity_mAh * depth_of_discharge / average_current_mA
```

Example with assumed values:

| Load | Assumed current |
| --- | --- |
| ESP32 with WiFi active | 120 mA |
| DHT22 + LDR + soil probe | 10 mA |
| Relay board (2 channels energized) | 140 mA |
| DC-DC losses (15 %) | ~40 mA |
| **Total** | **~310 mA** |

With a 10 000 mAh battery and 80 % usable capacity:
`10000 * 0.8 / 310 ≈ 25.8 hours` - one day without sun. These numbers are
assumptions for sizing, not measurements; measure with a USB power meter and
log actual current before trusting them.

## 5. Sizing guidance

- Size the panel for the worst month: daily consumption (Wh) / peak sun hours
  / system efficiency.
- Add margin for cloudy days (2-3 days autonomy).
- Keep the pump on a separate, larger battery/controller when its power draw
  exceeds a few watts.
- Fuse every branch; use a BMS for lithium packs; never charge below 0 °C.

## 6. Wiring safety

- Correct polarity before connecting.
- Fuse at the battery positive terminal.
- Use a common ground only where the converter topology allows it.
- Keep water away from the battery compartment.
- The emergency stop should disconnect actuator power, not just the ESP32.
