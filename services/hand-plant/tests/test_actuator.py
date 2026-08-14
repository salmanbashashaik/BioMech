import numpy as np
import pytest
from hand_plant.actuator import HandActuator
from hand_plant.postures import NUM_JOINTS


def test_converges_to_target_over_many_steps():
    actuator = HandActuator(angle_tau_s=0.1, max_deg_per_s=1000.0)
    target = np.full(NUM_JOINTS, 90.0)

    for _ in range(200):
        actuator.step(target, target_force_n=0.0, dt_s=0.01)

    np.testing.assert_allclose(actuator.angles_deg, target, atol=0.5)


def test_rate_limit_caps_single_step_change():
    actuator = HandActuator(
        angle_tau_s=0.001, max_deg_per_s=50.0
    )  # tiny tau -> would jump instantly without the cap
    target = np.full(NUM_JOINTS, 1000.0)

    actuator.step(target, target_force_n=0.0, dt_s=1.0)

    # Rate limit: 50 deg/s * 1.0s = 50 degrees max, regardless of how far the target is.
    assert np.all(actuator.angles_deg <= 50.0 + 1e-6)
    np.testing.assert_allclose(actuator.angles_deg, 50.0, atol=1e-6)


def test_zero_dt_is_a_noop():
    actuator = HandActuator()
    actuator.step(np.full(NUM_JOINTS, 90.0), target_force_n=10.0, dt_s=0.0)
    np.testing.assert_array_equal(actuator.angles_deg, np.zeros(NUM_JOINTS))
    assert actuator.grip_force_n == 0.0


def test_grip_force_slews_independently_of_angles():
    actuator = HandActuator(force_tau_s=0.1, max_force_per_s=1000.0)
    for _ in range(200):
        actuator.step(np.zeros(NUM_JOINTS), target_force_n=40.0, dt_s=0.01)
    assert actuator.grip_force_n == pytest.approx(40.0, abs=0.5)


def test_monotonic_approach_no_overshoot():
    actuator = HandActuator(angle_tau_s=0.15, max_deg_per_s=1000.0)
    target = np.full(NUM_JOINTS, 90.0)
    prev = actuator.angles_deg.copy()
    for _ in range(50):
        actuator.step(target, target_force_n=0.0, dt_s=0.01)
        assert np.all(actuator.angles_deg >= prev - 1e-9)
        assert np.all(actuator.angles_deg <= target + 1e-9)
        prev = actuator.angles_deg.copy()
