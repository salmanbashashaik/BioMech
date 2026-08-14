import pytest
from signal_twin.config import Config


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    for key in ("PATIENT_ID", "POD_NAME", "SEED"):
        monkeypatch.delenv(key, raising=False)


def test_defaults_to_patient_001_outside_k8s():
    cfg = Config()
    assert cfg.patient_id == "patient-001"
    assert cfg.seed == 42


def test_derives_patient_id_and_seed_offset_from_statefulset_pod_name(monkeypatch):
    monkeypatch.setenv("POD_NAME", "signal-twin-2")
    cfg = Config()
    assert cfg.patient_id == "signal-twin-2"
    assert cfg.seed == 44  # base 42 + ordinal 2


def test_explicit_patient_id_overrides_pod_name(monkeypatch):
    monkeypatch.setenv("POD_NAME", "signal-twin-0")
    monkeypatch.setenv("PATIENT_ID", "custom-patient")
    cfg = Config()
    assert cfg.patient_id == "custom-patient"


def test_non_statefulset_pod_name_falls_back_to_default(monkeypatch):
    monkeypatch.setenv("POD_NAME", "signal-twin-abc123")  # Deployment-style hash suffix
    cfg = Config()
    assert cfg.patient_id == "patient-001"
    assert cfg.seed == 42
