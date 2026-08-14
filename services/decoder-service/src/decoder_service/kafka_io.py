"""Kafka consumer (features) and producer (intent) wrappers."""

from __future__ import annotations

import logging

import numpy as np
from confluent_kafka import Consumer, Producer
from myolink_pb import features_pb2, intent_pb2

log = logging.getLogger(__name__)


class FeatureConsumer:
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

    def poll(self, timeout: float = 1.0):
        """Returns a parsed FeatureVector, or None."""
        msg = self._consumer.poll(timeout)
        if msg is None:
            return None
        if msg.error():
            log.error("consumer error: %s", msg.error())
            return None
        fv = features_pb2.FeatureVector()
        fv.ParseFromString(msg.value())
        return fv

    def close(self) -> None:
        self._consumer.close()


class IntentProducer:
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
        grasp_class: int,
        confidence: float,
        model_version: str,
        class_scores: np.ndarray,
        feature_latency_ms: float,
        inference_latency_ms: float,
    ) -> None:
        msg = intent_pb2.Intent(
            patient_id=patient_id,
            window_id=window_id,
            t_ns=t_ns,
            grasp_class=grasp_class,
            confidence=confidence,
            model_version=model_version,
            class_scores=class_scores.tolist(),
            feature_latency_ms=feature_latency_ms,
            inference_latency_ms=inference_latency_ms,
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
