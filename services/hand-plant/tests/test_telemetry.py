import numpy as np
from hand_plant.telemetry import AMBIENT_TEMP_C, ActuatorTelemetryModel


def _reading(readings, name):
    return next(r for r in readings if r.name == name)


def test_finger_forces_distribute_grip_force_by_weight():
    model = ActuatorTelemetryModel()
    _, forces = model.step(
        np.zeros(24), dt_s=0.02, grip_force_n=40.0, finger_force_weights=(1.0, 1.0, 0.0, 0.0, 0.0)
    )
    thumb_n, index_n, middle_n, ring_n, pinky_n = forces
    assert thumb_n == index_n == 20.0
    assert middle_n == ring_n == pinky_n == 0.0


def test_zero_grip_force_yields_zero_finger_forces():
    model = ActuatorTelemetryModel()
    _, forces = model.step(
        np.zeros(24), dt_s=0.02, grip_force_n=0.0, finger_force_weights=(0.0,) * 5
    )
    assert forces == [0.0] * 5


def test_higher_grip_force_increases_torque_and_current():
    weights = (0.8, 1.0, 1.0, 0.9, 0.7)
    low = ActuatorTelemetryModel().step(np.zeros(24), 0.02, 10.0, weights)[0]
    high = ActuatorTelemetryModel().step(np.zeros(24), 0.02, 40.0, weights)[0]

    assert _reading(high, "index").torque_nm > _reading(low, "index").torque_nm
    assert _reading(high, "index").current_ma > _reading(low, "index").current_ma


def test_temperature_rises_under_sustained_load():
    model = ActuatorTelemetryModel()
    angles = np.zeros(24)
    for _ in range(200):
        readings, _ = model.step(
            angles, dt_s=0.02, grip_force_n=40.0, finger_force_weights=(0.8, 1.0, 1.0, 0.9, 0.7)
        )
    assert _reading(readings, "index").temperature_c > AMBIENT_TEMP_C


def test_temperature_cools_toward_ambient_when_idle():
    model = ActuatorTelemetryModel()
    angles = np.zeros(24)
    for _ in range(200):
        readings, _ = model.step(
            angles, dt_s=0.02, grip_force_n=40.0, finger_force_weights=(0.8, 1.0, 1.0, 0.9, 0.7)
        )
    hot_temp = _reading(readings, "index").temperature_c

    for _ in range(1000):
        readings, _ = model.step(
            angles, dt_s=0.02, grip_force_n=0.0, finger_force_weights=(0.0,) * 5
        )
    cooled_temp = _reading(readings, "index").temperature_c

    assert cooled_temp < hot_temp
    assert cooled_temp == AMBIENT_TEMP_C or cooled_temp > AMBIENT_TEMP_C - 1e-6


def test_zero_dt_is_a_noop_for_thermal_state():
    model = ActuatorTelemetryModel()
    readings, _ = model.step(
        np.zeros(24), dt_s=0.0, grip_force_n=40.0, finger_force_weights=(1.0,) * 5
    )
    assert _reading(readings, "index").temperature_c == AMBIENT_TEMP_C
