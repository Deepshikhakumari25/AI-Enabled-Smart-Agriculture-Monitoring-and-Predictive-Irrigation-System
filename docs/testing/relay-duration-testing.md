# Relay Duration Testing

## 1. Duration logic

Relay timing is enforced in software:

- **Maximum runtime**: pump is forced off after 300 s (configurable).
- **Cooldown**: 120 s (configurable) before the pump may start again.
- **Hysteresis**: prevents short cycling between 30 % and 65 % soil moisture.
- **Wrap-around safety**: comparisons use unsigned `millis()` differences.

These rules are covered by native unit tests:

```
test_pump_max_runtime_overrun
test_cooldown_does_not_interrupt_running_pump
test_pump_blocked_by_cooldown
test_pump_millis_wrap_around
```

and by the backend pump-safety integration tests.

## 2. Simulated relay observation

In Wokwi the relay indicators are LEDs. Their ON/OFF duration can be watched in
the simulation and matched against the pump events shown in the dashboard and
in `actuator_events`. This validates logic timing, not relay endurance.

## 3. Real relay endurance (future)

A physical relay/contactor would need:

- Cycle test: N ON/OFF cycles with a load.
- Measurement of contact resistance and temperature.
- Verification of snubber/flyback protection for inductive pump loads.
- Checking contact welding after many cycles.

None of this has been performed: no physical relay or pump exists in this
project. Do not claim relay endurance from a virtual LED.

## 4. Safety note

A real pump must be switched by a relay/contactor rated for its inrush current,
with a fuse, flyback/snubber protection and a physical emergency stop that
disconnects actuator power.
