import threading

from signal_twin.control import apply_fault_injection_update, fault_injection_snapshot
from signal_twin.realism import RealismConfig


def test_apply_update_merges_only_present_fields():
    cfg = RealismConfig(electrode_shift_enabled=False, dropout_probability=0.0)
    lock = threading.Lock()

    apply_fault_injection_update(
        cfg, {"electrodeShiftEnabled": True, "electrodeShiftMagnitude": 0.3}, lock
    )

    assert cfg.electrode_shift_enabled is True
    assert cfg.electrode_shift_magnitude == 0.3
    assert cfg.dropout_probability == 0.0  # untouched -- not present in body


def test_apply_update_ignores_unknown_fields():
    cfg = RealismConfig()
    lock = threading.Lock()

    apply_fault_injection_update(cfg, {"patientId": "p1", "bogusField": 123}, lock)

    assert cfg.electrode_shift_enabled is False  # default, untouched


def test_snapshot_reflects_current_config():
    cfg = RealismConfig(dropout_enabled=True, dropout_probability=0.15, fatigue_enabled=True)
    lock = threading.Lock()

    snap = fault_injection_snapshot(cfg, lock)

    assert snap == {
        "electrodeShiftEnabled": False,
        "electrodeShiftMagnitude": cfg.electrode_shift_magnitude,
        "dropoutEnabled": True,
        "dropoutProbability": 0.15,
        "fatigueEnabled": True,
    }
