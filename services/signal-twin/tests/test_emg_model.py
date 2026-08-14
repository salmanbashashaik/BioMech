import numpy as np
import pytest
from signal_twin.emg_model import EmgChannelBank, TrialSchedule
from signal_twin.grasp_templates import GraspClass


def test_trial_schedule_labels_and_ramps():
    schedule = TrialSchedule(
        grasp_sequence=[GraspClass.POWER_GRIP, GraspClass.OPEN],
        active_s=2.0,
        rest_s=1.0,
        ramp_s=0.2,
    )

    # Onset of first active trial: level starts near 0.
    label, level = schedule.state_at(0.0)
    assert label == GraspClass.POWER_GRIP
    assert level == pytest.approx(0.0, abs=1e-6)

    # Mid-hold: full activation.
    label, level = schedule.state_at(1.0)
    assert label == GraspClass.POWER_GRIP
    assert level == pytest.approx(1.0, abs=1e-6)

    # Rest phase: zero activation, and cycles to the next grasp on the next period.
    label, level = schedule.state_at(2.5)
    assert label == GraspClass.REST
    assert level == 0.0

    label, _ = schedule.state_at(3.0)
    assert label == GraspClass.OPEN


def test_channel_bank_active_rms_exceeds_rest():
    bank = EmgChannelBank(seed=42)

    # Warm up the filter state before measuring.
    bank.next_batch(1000, GraspClass.REST, 0.0)

    rest = bank.next_batch(2000, GraspClass.REST, 0.0)
    active = bank.next_batch(2000, GraspClass.POWER_GRIP, 1.0)

    rest_rms = np.sqrt(np.mean(rest**2, axis=0))
    active_rms = np.sqrt(np.mean(active**2, axis=0))

    # Power grip drives flexor channels (0-3) hardest.
    assert np.all(active_rms[:4] > rest_rms[:4] * 2)


def test_channel_bank_shape_and_determinism():
    bank_a = EmgChannelBank(seed=7)
    bank_b = EmgChannelBank(seed=7)

    batch_a = bank_a.next_batch(50, GraspClass.TRIPOD_PINCH, 0.5)
    batch_b = bank_b.next_batch(50, GraspClass.TRIPOD_PINCH, 0.5)

    assert batch_a.shape == (50, 8)
    np.testing.assert_allclose(batch_a, batch_b)
