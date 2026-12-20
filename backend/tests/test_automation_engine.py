from app.automation.engine import (
    ActuatorSnapshot,
    Readings,
    Thresholds,
    evaluate,
    hysteresis,
)


def test_hysteresis_deadband():
    assert hysteresis(20, False, 30, 65, True) is True
    assert hysteresis(45, True, 30, 65, True) is True
    assert hysteresis(70, True, 30, 65, True) is False
    assert hysteresis(None, True, 30, 65, True) is False


def test_temperature_hysteresis_direction():
    assert hysteresis(33, False, 32, 28, False) is True
    assert hysteresis(30, True, 32, 28, False) is True
    assert hysteresis(27, True, 32, 28, False) is False


def test_evaluate_only_reports_changes():
    decisions = evaluate(
        Readings(soil_moisture=20, temperature=25, light_intensity=600),
        Thresholds(),
        ActuatorSnapshot(),
    )
    assert [d.actuator for d in decisions] == ["pump"]
    assert decisions[0].action == "on"


def test_evaluate_keeps_running_pump_in_deadband():
    decisions = evaluate(
        Readings(soil_moisture=50, temperature=25, light_intensity=600),
        Thresholds(),
        ActuatorSnapshot(pump=True),
    )
    assert decisions == []


def test_evaluate_invalid_soil_recommends_pump_off():
    decisions = evaluate(
        Readings(soil_moisture=None, temperature=25, light_intensity=600),
        Thresholds(),
        ActuatorSnapshot(pump=True),
    )
    assert len(decisions) == 1
    assert decisions[0].rule == "soil_sensor_invalid"
    assert decisions[0].action == "off"


def test_evaluate_fan_and_grow_light():
    decisions = evaluate(
        Readings(soil_moisture=50, temperature=35, light_intensity=100),
        Thresholds(),
        ActuatorSnapshot(),
    )
    by_actuator = {d.actuator: d.action for d in decisions}
    assert by_actuator == {"fan": "on", "grow_light": "on"}
