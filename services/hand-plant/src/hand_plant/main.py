"""hand-plant entrypoint: intent -> first-order actuator dynamics -> joint.state."""

from __future__ import annotations

import logging
import signal
import sys
import time

from signal_twin.grasp_templates import GraspClass  # path set up by hand_plant/__init__.py

from hand_plant.actuator import HandActuator
from hand_plant.config import Config
from hand_plant.health import mark_ready, start_health_server
from hand_plant.kafka_io import IntentConsumer, JointStateProducer
from hand_plant.metrics import END_TO_END_LATENCY_MS, JOINT_STATES_PUBLISHED
from hand_plant.postures import (
    GRASP_POSTURES,
    GRASP_TARGET_FORCE_N,
    flatten,
    to_joint_state_kwargs,
)
from hand_plant.telemetry import ActuatorTelemetryModel

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("hand_plant")

_STOP = False
_DEFAULT_POSTURE = GRASP_POSTURES[GraspClass.REST]
_DEFAULT_TARGET_VECTOR = flatten(_DEFAULT_POSTURE)
_DEFAULT_FORCE = GRASP_TARGET_FORCE_N[GraspClass.REST]


def _handle_stop(signum, frame) -> None:
    global _STOP
    log.info("received signal %s, stopping", signum)
    _STOP = True


def run(cfg: Config) -> None:
    consumer = IntentConsumer(
        bootstrap_servers=cfg.kafka_bootstrap_servers,
        group_id=cfg.consumer_group_id,
        topic=cfg.topic_intent,
    )
    producer = JointStateProducer(
        bootstrap_servers=cfg.kafka_bootstrap_servers, topic=cfg.topic_joint_state
    )

    start_health_server(cfg.health_port)
    mark_ready()

    plants: dict[str, HandActuator] = {}
    telemetry_models: dict[str, ActuatorTelemetryModel] = {}
    last_update_s: dict[str, float] = {}

    processed = 0
    last_log_t = time.monotonic()

    try:
        while not _STOP:
            intent = consumer.poll(timeout=1.0)
            if intent is None:
                continue

            now_wall = time.monotonic()
            now_ns = time.time_ns()

            patient_id = intent.patient_id
            if patient_id not in plants:
                plants[patient_id] = HandActuator(
                    angle_tau_s=cfg.angle_tau_s,
                    max_deg_per_s=cfg.max_deg_per_s,
                    force_tau_s=cfg.force_tau_s,
                    max_force_per_s=cfg.max_force_per_s,
                )
                telemetry_models[patient_id] = ActuatorTelemetryModel()
                last_update_s[patient_id] = now_wall
                log.info("new patient: %s", patient_id)

            dt_s = now_wall - last_update_s[patient_id]
            last_update_s[patient_id] = now_wall

            try:
                grasp = GraspClass(intent.grasp_class)
            except ValueError:
                grasp = GraspClass.REST
            posture = GRASP_POSTURES.get(grasp, _DEFAULT_POSTURE)
            target_vector = flatten(posture) if grasp in GRASP_POSTURES else _DEFAULT_TARGET_VECTOR
            target_force = GRASP_TARGET_FORCE_N.get(grasp, _DEFAULT_FORCE)

            plant = plants[patient_id]
            plant.step(target_vector, target_force, dt_s)

            actuators, finger_forces_n = telemetry_models[patient_id].step(
                plant.angles_deg, dt_s, plant.grip_force_n, posture.finger_force_weights
            )

            hop3_latency_ms = max(0.0, (now_ns - intent.t_ns) / 1e6)
            end_to_end_latency_ms = (
                intent.feature_latency_ms + intent.inference_latency_ms + hop3_latency_ms
            )
            END_TO_END_LATENCY_MS.observe(end_to_end_latency_ms)

            producer.publish(
                patient_id=patient_id,
                window_id=intent.window_id,
                t_ns=now_ns,
                commanded_grasp=intent.grasp_class,
                joint_state_kwargs=to_joint_state_kwargs(plant.angles_deg),
                grip_force_n=plant.grip_force_n,
                finger_forces_n=finger_forces_n,
                actuators=actuators,
                end_to_end_latency_ms=end_to_end_latency_ms,
            )
            JOINT_STATES_PUBLISHED.inc()
            processed += 1

            if time.monotonic() - last_log_t > 5.0:
                log.info(
                    "processed=%d patients=%d last_e2e_latency_ms=%.1f",
                    processed,
                    len(plants),
                    end_to_end_latency_ms,
                )
                last_log_t = time.monotonic()
    finally:
        producer.flush()
        consumer.close()
        log.info("stopped. processed=%d", processed)


def main() -> None:
    signal.signal(signal.SIGINT, _handle_stop)
    signal.signal(signal.SIGTERM, _handle_stop)
    run(Config())


if __name__ == "__main__":
    sys.exit(main())
