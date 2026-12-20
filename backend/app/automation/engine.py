"""Pure automation rule engine (mirrors the ESP32 local failsafe logic).

The ESP32 is the real-time controller and always enforces safety interlocks.
The backend evaluates the same rules to log recommended actions, raise alerts
and keep the device thresholds in sync. See docs/automation/automation-rules.md.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Thresholds:
    soil_on: float = 30.0
    soil_off: float = 65.0
    temperature_on: float = 32.0
    temperature_off: float = 28.0
    light_on: float = 300.0
    light_off: float = 500.0


@dataclass(frozen=True)
class Readings:
    soil_moisture: float | None
    temperature: float | None
    light_intensity: float | None


@dataclass(frozen=True)
class ActuatorSnapshot:
    pump: bool = False
    fan: bool = False
    grow_light: bool = False


@dataclass(frozen=True)
class Decision:
    actuator: str
    action: str  # "on" | "off"
    rule: str
    reason: str


def hysteresis(
    value: float | None,
    current: bool,
    activate: float,
    deactivate: float,
    activate_when_low: bool,
) -> bool:
    """Dead-band decision. Invalid values always deactivate."""
    if value is None:
        return False
    if activate_when_low:
        if value <= activate:
            return True
        if value >= deactivate:
            return False
    else:
        if value >= activate:
            return True
        if value <= deactivate:
            return False
    return current


def evaluate(
    readings: Readings, thresholds: Thresholds, current: ActuatorSnapshot
) -> list[Decision]:
    """Return only the actuator changes recommended by the rules."""
    decisions: list[Decision] = []

    pump = hysteresis(
        readings.soil_moisture, current.pump, thresholds.soil_on, thresholds.soil_off, True
    )
    if pump != current.pump:
        rule = "soil_moisture" if readings.soil_moisture is not None else "soil_sensor_invalid"
        reason = (
            f"soil {readings.soil_moisture:.1f}% outside hysteresis band "
            f"({thresholds.soil_on:.0f}-{thresholds.soil_off:.0f}%)"
            if readings.soil_moisture is not None
            else "soil reading invalid: irrigation fails safe (pump off)"
        )
        decisions.append(Decision("pump", "on" if pump else "off", rule, reason))

    fan = hysteresis(
        readings.temperature,
        current.fan,
        thresholds.temperature_on,
        thresholds.temperature_off,
        False,
    )
    if fan != current.fan:
        decisions.append(
            Decision(
                "fan",
                "on" if fan else "off",
                "temperature",
                f"temperature {readings.temperature} C outside hysteresis band "
                f"({thresholds.temperature_off:.0f}-{thresholds.temperature_on:.0f} C)"
                if readings.temperature is not None
                else "temperature reading invalid: fan off",
            )
        )

    light = hysteresis(
        readings.light_intensity,
        current.grow_light,
        thresholds.light_on,
        thresholds.light_off,
        True,
    )
    if light != current.grow_light:
        decisions.append(
            Decision(
                "grow_light",
                "on" if light else "off",
                "light_intensity",
                f"light {readings.light_intensity} lux outside hysteresis band "
                f"({thresholds.light_on:.0f}-{thresholds.light_off:.0f} lux)"
                if readings.light_intensity is not None
                else "light reading invalid: grow light off",
            )
        )

    return decisions
