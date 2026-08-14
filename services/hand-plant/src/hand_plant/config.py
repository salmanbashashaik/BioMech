"""Environment-driven configuration for hand-plant."""

from __future__ import annotations

import os
from dataclasses import dataclass


def _env_float(name: str, default: float) -> float:
    return float(os.environ.get(name, default))


@dataclass
class Config:
    kafka_bootstrap_servers: str = None
    consumer_group_id: str = None
    topic_intent: str = None
    topic_joint_state: str = None

    angle_tau_s: float = None
    max_deg_per_s: float = None
    force_tau_s: float = None
    max_force_per_s: float = None
    health_port: int = None

    def __post_init__(self) -> None:
        self.kafka_bootstrap_servers = self.kafka_bootstrap_servers or os.environ.get(
            "KAFKA_BOOTSTRAP_SERVERS", "localhost:19092"
        )
        self.consumer_group_id = self.consumer_group_id or os.environ.get(
            "CONSUMER_GROUP_ID", "hand-plant"
        )
        self.topic_intent = self.topic_intent or os.environ.get("KAFKA_TOPIC_INTENT", "intent")
        self.topic_joint_state = self.topic_joint_state or os.environ.get(
            "KAFKA_TOPIC_JOINT_STATE", "joint.state"
        )

        self.angle_tau_s = self.angle_tau_s or _env_float("ANGLE_TAU_S", 0.15)
        self.max_deg_per_s = self.max_deg_per_s or _env_float("MAX_DEG_PER_S", 400.0)
        self.force_tau_s = self.force_tau_s or _env_float("FORCE_TAU_S", 0.20)
        self.max_force_per_s = self.max_force_per_s or _env_float("MAX_FORCE_PER_S", 150.0)
        self.health_port = self.health_port or int(os.environ.get("HEALTH_PORT", "8000"))
