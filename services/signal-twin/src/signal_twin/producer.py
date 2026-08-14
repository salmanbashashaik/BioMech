"""Kafka producer wrapper: serializes and publishes RawEmgBatch messages."""

from __future__ import annotations

import logging
import time

import numpy as np
from confluent_kafka import Producer
from myolink_pb import emg_pb2

log = logging.getLogger(__name__)


class EmgProducer:
    def __init__(self, bootstrap_servers: str, topic: str) -> None:
        self._topic = topic
        self._producer = Producer({"bootstrap.servers": bootstrap_servers})

    def _on_delivery(self, err, msg) -> None:
        if err is not None:
            log.error("delivery failed: %s", err)

    def publish_batch(
        self,
        patient_id: str,
        seq: int,
        t_ns: int,
        sample_rate_hz: int,
        samples: np.ndarray,
    ) -> None:
        """`samples` has shape (batch_size, num_channels), row-major flatten to match proto layout."""
        batch_size, num_channels = samples.shape
        msg = emg_pb2.RawEmgBatch(
            patient_id=patient_id,
            seq=seq,
            t_ns=t_ns,
            sample_rate_hz=sample_rate_hz,
            num_channels=num_channels,
            samples=samples.astype(np.float32).flatten().tolist(),
            batch_size=batch_size,
        )
        self._producer.produce(
            self._topic,
            key=patient_id.encode("utf-8"),
            value=msg.SerializeToString(),
            on_delivery=self._on_delivery,
        )
        self._producer.poll(0)

    def flush(self, timeout: float = 5.0) -> None:
        self._producer.flush(timeout)


def now_ns() -> int:
    return time.time_ns()
