"""Kafka consumer (intent) and producer (joint.state) wrappers."""

from __future__ import annotations

import logging

from confluent_kafka import Consumer, Producer
from myolink_pb import hand_state_pb2, intent_pb2

log = logging.getLogger(__name__)


class IntentConsumer:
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
        msg = self._consumer.poll(timeout)
        if msg is None:
            return None
        if msg.error():
            log.error("consumer error: %s", msg.error())
            return None
        intent = intent_pb2.Intent()
        intent.ParseFromString(msg.value())
        return intent

    def close(self) -> None:
        self._consumer.close()


class JointStateProducer:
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
        commanded_grasp: int,
        joint_state_kwargs: dict,
        grip_force_n: float,
        finger_forces_n: list[float],
        actuators: list,
        end_to_end_latency_ms: float,
    ) -> None:
        """`joint_state_kwargs` is postures.to_joint_state_kwargs()'s output
        (wrist/thumb/index/middle/ring/pinky dicts); `actuators` is a list
        of hand_plant.telemetry.ActuatorReading."""
        msg = hand_state_pb2.JointState(
            patient_id=patient_id,
            t_ns=t_ns,
            commanded_grasp=commanded_grasp,
            grip_force_n=grip_force_n,
            finger_forces_n=finger_forces_n,
            actuators=[
                hand_state_pb2.ActuatorTelemetry(
                    name=a.name,
                    current_ma=a.current_ma,
                    temperature_c=a.temperature_c,
                    torque_nm=a.torque_nm,
                )
                for a in actuators
            ],
            end_to_end_latency_ms=end_to_end_latency_ms,
            window_id=window_id,
            **joint_state_kwargs,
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
