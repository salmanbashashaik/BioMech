"""Kafka consumer (raw.emg) and producer (features) wrappers."""

from __future__ import annotations

import logging

import numpy as np
from confluent_kafka import Consumer, Producer
from myolink_pb import emg_pb2, features_pb2

log = logging.getLogger(__name__)


class RawEmgConsumer:
    def __init__(self, bootstrap_servers: str, group_id: str, topic: str) -> None:
        self._consumer = Consumer(
            {
                "bootstrap.servers": bootstrap_servers,
                "group.id": group_id,
                "auto.offset.reset": "earliest",
                "enable.auto.commit": True,
            }
        )
        self._consumer.subscribe([topic])

    def poll_batch(self, timeout: float = 1.0) -> tuple[str, np.ndarray] | None:
        """Poll one message; returns (patient_id, samples[batch_size, num_channels]) or None."""
        msg = self._consumer.poll(timeout)
        if msg is None:
            return None
        if msg.error():
            log.error("consumer error: %s", msg.error())
            return None

        batch = emg_pb2.RawEmgBatch()
        batch.ParseFromString(msg.value())
        samples = np.array(batch.samples, dtype=np.float64).reshape(
            batch.batch_size, batch.num_channels
        )
        return batch.patient_id, samples

    def close(self) -> None:
        self._consumer.close()


class FeatureProducer:
    def __init__(self, bootstrap_servers: str, topic: str) -> None:
        self._topic = topic
        self._producer = Producer({"bootstrap.servers": bootstrap_servers})

    def _on_delivery(self, err, msg) -> None:
        if err is not None:
            log.error("delivery failed: %s", err)

    def publish(
        self,
        patient_id: str,
        window_id: int,
        t_ns: int,
        window_ms: int,
        hop_ms: int,
        feats: np.ndarray,
    ) -> None:
        """`feats` has shape (num_channels, feats_per_channel); flattened channel-major."""
        num_channels, feats_per_channel = feats.shape
        msg = features_pb2.FeatureVector(
            patient_id=patient_id,
            window_id=window_id,
            t_ns=t_ns,
            window_ms=window_ms,
            hop_ms=hop_ms,
            feats=feats.astype(np.float32).flatten().tolist(),
            num_channels=num_channels,
            feats_per_channel=feats_per_channel,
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
