"""Environment-driven configuration for the signal-twin service."""

from __future__ import annotations

import os
from dataclasses import dataclass, field

from signal_twin.grasp_templates import MOVEMENT_CLASSES
from signal_twin.realism import RealismConfig


def _env_bool(name: str, default: bool) -> bool:
    return os.environ.get(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


def _env_float(name: str, default: float) -> float:
    return float(os.environ.get(name, default))


def _env_int(name: str, default: int) -> int:
    return int(os.environ.get(name, default))


def _pod_ordinal() -> int | None:
    """StatefulSet pod names end in '-<ordinal>' (e.g. 'signal-twin-2'), set via
    the Downward API into POD_NAME -- used to give each replica a distinct
    patient identity and seed without per-replica config."""
    pod_name = os.environ.get("POD_NAME", "")
    suffix = pod_name.rsplit("-", 1)[-1] if "-" in pod_name else ""
    return int(suffix) if suffix.isdigit() else None


def _default_patient_id() -> str:
    ordinal = _pod_ordinal()
    return os.environ.get("POD_NAME") if ordinal is not None else "patient-001"


def _default_seed(base: int) -> int:
    ordinal = _pod_ordinal()
    return base + ordinal if ordinal is not None else base


@dataclass
class Config:
    patient_id: str = field(
        default_factory=lambda: os.environ.get("PATIENT_ID") or _default_patient_id()
    )
    num_channels: int = field(default_factory=lambda: _env_int("NUM_CHANNELS", 8))
    sample_rate_hz: int = field(default_factory=lambda: _env_int("SAMPLE_RATE_HZ", 1000))
    batch_ms: int = field(default_factory=lambda: _env_int("BATCH_MS", 20))

    active_s: float = field(default_factory=lambda: _env_float("TRIAL_ACTIVE_S", 3.0))
    rest_s: float = field(default_factory=lambda: _env_float("TRIAL_REST_S", 2.0))
    ramp_s: float = field(default_factory=lambda: _env_float("TRIAL_RAMP_S", 0.15))
    speed_multiplier: float = field(default_factory=lambda: _env_float("SPEED_MULTIPLIER", 1.0))
    seed: int = field(default_factory=lambda: _default_seed(_env_int("SEED", 42)))

    kafka_bootstrap_servers: str = field(
        default_factory=lambda: os.environ.get("KAFKA_BOOTSTRAP_SERVERS", "localhost:19092")
    )
    kafka_topic: str = field(
        default_factory=lambda: os.environ.get("KAFKA_TOPIC_RAW_EMG", "raw.emg")
    )
    health_port: int = field(default_factory=lambda: _env_int("HEALTH_PORT", 8000))
    control_port: int = field(default_factory=lambda: _env_int("CONTROL_PORT", 8001))

    realism: RealismConfig = field(
        default_factory=lambda: RealismConfig(
            mains_hum_enabled=_env_bool("MAINS_HUM_ENABLED", True),
            baseline_wander_enabled=_env_bool("BASELINE_WANDER_ENABLED", True),
            electrode_shift_enabled=_env_bool("ELECTRODE_SHIFT_ENABLED", False),
            electrode_shift_magnitude=_env_float("ELECTRODE_SHIFT_MAGNITUDE", 0.2),
            dropout_enabled=_env_bool("DROPOUT_ENABLED", False),
            dropout_probability=_env_float("DROPOUT_PROBABILITY", 0.0),
            fatigue_enabled=_env_bool("FATIGUE_ENABLED", False),
            fatigue_rate_per_s=_env_float("FATIGUE_RATE_PER_S", 0.01),
        )
    )

    @property
    def batch_size(self) -> int:
        return max(1, round(self.sample_rate_hz * self.batch_ms / 1000))

    @property
    def grasp_sequence(self) -> list:
        """Default scripted sequence: cycle through every non-rest grasp class."""
        return list(MOVEMENT_CLASSES)
