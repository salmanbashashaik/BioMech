"""Environment-driven configuration for feature-service."""

from __future__ import annotations

import os
from dataclasses import dataclass


def _env_int(name: str, default: int) -> int:
    return int(os.environ.get(name, default))


@dataclass
class Config:
    num_channels: int = None
    sample_rate_hz: int = None
    window_ms: int = None
    hop_ms: int = None

    kafka_bootstrap_servers: str = None
    consumer_group_id: str = None
    topic_raw_emg: str = None
    topic_features: str = None

    timescale_host: str = None
    timescale_port: int = None
    timescale_db: str = None
    timescale_user: str = None
    timescale_password: str = None

    downsample_factor: int = None
    db_flush_every: int = None
    health_port: int = None

    def __post_init__(self) -> None:
        self.num_channels = self.num_channels or _env_int("NUM_CHANNELS", 8)
        self.sample_rate_hz = self.sample_rate_hz or _env_int("SAMPLE_RATE_HZ", 1000)
        self.window_ms = self.window_ms or _env_int("WINDOW_MS", 200)
        self.hop_ms = self.hop_ms or _env_int("HOP_MS", 50)

        self.kafka_bootstrap_servers = self.kafka_bootstrap_servers or os.environ.get(
            "KAFKA_BOOTSTRAP_SERVERS", "localhost:19092"
        )
        self.consumer_group_id = self.consumer_group_id or os.environ.get(
            "CONSUMER_GROUP_ID", "feature-service"
        )
        self.topic_raw_emg = self.topic_raw_emg or os.environ.get("KAFKA_TOPIC_RAW_EMG", "raw.emg")
        self.topic_features = self.topic_features or os.environ.get(
            "KAFKA_TOPIC_FEATURES", "features"
        )

        self.timescale_host = self.timescale_host or os.environ.get("TIMESCALE_HOST", "localhost")
        self.timescale_port = self.timescale_port or _env_int("TIMESCALE_PORT", 5432)
        self.timescale_db = self.timescale_db or os.environ.get("TIMESCALE_DB", "myolink")
        self.timescale_user = self.timescale_user or os.environ.get("TIMESCALE_USER", "myolink")
        self.timescale_password = self.timescale_password or os.environ.get(
            "TIMESCALE_PASSWORD", "myolink_dev_password"
        )

        self.downsample_factor = self.downsample_factor or _env_int("DOWNSAMPLE_FACTOR", 20)
        self.db_flush_every = self.db_flush_every or _env_int("DB_FLUSH_EVERY", 10)
        self.health_port = self.health_port or _env_int("HEALTH_PORT", 8000)

    @property
    def window_samples(self) -> int:
        return round(self.sample_rate_hz * self.window_ms / 1000)

    @property
    def hop_samples(self) -> int:
        return round(self.sample_rate_hz * self.hop_ms / 1000)
