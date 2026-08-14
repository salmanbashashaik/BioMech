"""Environment-driven configuration for decoder-service."""

from __future__ import annotations

import os
from dataclasses import dataclass


def _env_int(name: str, default: int) -> int:
    return int(os.environ.get(name, default))


@dataclass
class Config:
    kafka_bootstrap_servers: str = None
    consumer_group_id: str = None
    topic_features: str = None
    topic_intent: str = None

    minio_endpoint: str = None
    minio_access_key: str = None
    minio_secret_key: str = None
    minio_bucket_models: str = None
    minio_secure: bool = None

    model_family: str = None
    model_version: str = None  # "latest" resolves via <family>/latest.json

    majority_vote_window: int = None
    health_port: int = None
    control_port: int = None
    model_watch_poll_interval_s: float = None
    retrain_trials_per_class: int = None

    def __post_init__(self) -> None:
        self.kafka_bootstrap_servers = self.kafka_bootstrap_servers or os.environ.get(
            "KAFKA_BOOTSTRAP_SERVERS", "localhost:19092"
        )
        self.consumer_group_id = self.consumer_group_id or os.environ.get(
            "CONSUMER_GROUP_ID", "decoder-service"
        )
        self.topic_features = self.topic_features or os.environ.get(
            "KAFKA_TOPIC_FEATURES", "features"
        )
        self.topic_intent = self.topic_intent or os.environ.get("KAFKA_TOPIC_INTENT", "intent")

        self.minio_endpoint = self.minio_endpoint or os.environ.get(
            "MINIO_ENDPOINT", "localhost:9000"
        )
        self.minio_access_key = self.minio_access_key or os.environ.get(
            "MINIO_ACCESS_KEY", "myolink"
        )
        self.minio_secret_key = self.minio_secret_key or os.environ.get(
            "MINIO_SECRET_KEY", "myolink_dev_password"
        )
        self.minio_bucket_models = self.minio_bucket_models or os.environ.get(
            "MINIO_BUCKET_MODELS", "myolink-models"
        )
        if self.minio_secure is None:
            self.minio_secure = os.environ.get("MINIO_SECURE", "false").lower() == "true"

        self.model_family = self.model_family or os.environ.get("MODEL_FAMILY", "lda")
        self.model_version = self.model_version or os.environ.get("MODEL_VERSION", "latest")

        self.majority_vote_window = self.majority_vote_window or _env_int("MAJORITY_VOTE_WINDOW", 5)
        self.health_port = self.health_port or _env_int("HEALTH_PORT", 8000)
        self.control_port = self.control_port or _env_int("CONTROL_PORT", 8001)
        self.model_watch_poll_interval_s = self.model_watch_poll_interval_s or float(
            os.environ.get("MODEL_WATCH_POLL_INTERVAL_S", "5")
        )
        self.retrain_trials_per_class = self.retrain_trials_per_class or _env_int(
            "RETRAIN_TRIALS_PER_CLASS", 8
        )
