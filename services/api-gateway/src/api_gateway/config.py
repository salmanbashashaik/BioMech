"""Environment-driven configuration for api-gateway."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass
class Config:
    kafka_bootstrap_servers: str = None
    consumer_group_id: str = None
    topic_intent: str = None
    topic_joint_state: str = None
    http_port: int = None
    signal_twin_control_host_template: str = None
    decoder_control_host: str = None

    def __post_init__(self) -> None:
        self.kafka_bootstrap_servers = self.kafka_bootstrap_servers or os.environ.get(
            "KAFKA_BOOTSTRAP_SERVERS", "localhost:19092"
        )
        self.consumer_group_id = self.consumer_group_id or os.environ.get(
            "CONSUMER_GROUP_ID", "api-gateway"
        )
        self.topic_intent = self.topic_intent or os.environ.get("KAFKA_TOPIC_INTENT", "intent")
        self.topic_joint_state = self.topic_joint_state or os.environ.get(
            "KAFKA_TOPIC_JOINT_STATE", "joint.state"
        )
        self.http_port = self.http_port or int(os.environ.get("API_GATEWAY_PORT", "8080"))
        self.signal_twin_control_host_template = (
            self.signal_twin_control_host_template
            or os.environ.get("SIGNAL_TWIN_CONTROL_HOST_TEMPLATE", "signal-twin:8001")
        )
        self.decoder_control_host = self.decoder_control_host or os.environ.get(
            "DECODER_CONTROL_HOST", "decoder-service:8001"
        )
