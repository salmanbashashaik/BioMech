"""decoder-service entrypoint: features -> grasp intent classification -> intent."""

from __future__ import annotations

import logging
import signal
import sys
import time

import numpy as np

from decoder_service.config import Config
from decoder_service.control import start_control_server
from decoder_service.health import mark_ready, start_health_server
from decoder_service.inference import predict_with_scores
from decoder_service.kafka_io import FeatureConsumer, IntentProducer
from decoder_service.metrics import FEATURE_LATENCY_MS, INFERENCE_LATENCY_MS, INTENTS_PROCESSED
from decoder_service.model_holder import ModelHolder
from decoder_service.model_registry import ModelRegistry
from decoder_service.model_watcher import start_model_watcher
from decoder_service.smoothing import MajorityVoteSmoother

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("decoder_service")

_STOP = False


def _handle_stop(signum, frame) -> None:
    global _STOP
    log.info("received signal %s, stopping", signum)
    _STOP = True


def run(cfg: Config) -> None:
    registry = ModelRegistry(
        endpoint=cfg.minio_endpoint,
        access_key=cfg.minio_access_key,
        secret_key=cfg.minio_secret_key,
        bucket=cfg.minio_bucket_models,
        secure=cfg.minio_secure,
    )
    model_version = cfg.model_version
    if model_version == "latest":
        model_version = registry.resolve_latest(cfg.model_family)
    pipeline, metadata = registry.load(cfg.model_family, model_version)
    log.info(
        "active model: family=%s version=%s train_accuracy=%.4f",
        cfg.model_family,
        model_version,
        metadata["metrics"]["accuracy"],
    )
    holder = ModelHolder(pipeline, metadata, model_version)

    consumer = FeatureConsumer(
        bootstrap_servers=cfg.kafka_bootstrap_servers,
        group_id=cfg.consumer_group_id,
        topic=cfg.topic_features,
    )
    producer = IntentProducer(bootstrap_servers=cfg.kafka_bootstrap_servers, topic=cfg.topic_intent)

    start_health_server(cfg.health_port)
    start_model_watcher(registry, holder, cfg.model_family, cfg.model_watch_poll_interval_s)
    start_control_server(cfg.control_port, holder, cfg.model_family, cfg.retrain_trials_per_class)
    mark_ready()

    smoothers: dict[str, MajorityVoteSmoother] = {}

    processed = 0
    last_log_t = time.monotonic()

    try:
        while not _STOP:
            fv = consumer.poll(timeout=1.0)
            if fv is None:
                continue

            arrival_ns = time.time_ns()
            feature_latency_ms = max(0.0, (arrival_ns - fv.t_ns) / 1e6)
            FEATURE_LATENCY_MS.observe(feature_latency_ms)

            feats_flat = np.array(fv.feats, dtype=np.float64)

            pipeline, _, model_version = holder.current
            t_infer_start = time.monotonic()
            raw_class, class_scores = predict_with_scores(pipeline, feats_flat)
            inference_latency_ms = (time.monotonic() - t_infer_start) * 1000.0
            INFERENCE_LATENCY_MS.observe(inference_latency_ms)

            smoother = smoothers.setdefault(
                fv.patient_id, MajorityVoteSmoother(cfg.majority_vote_window)
            )
            smoothed_class, confidence = smoother.update(raw_class)

            producer.publish(
                patient_id=fv.patient_id,
                window_id=fv.window_id,
                t_ns=arrival_ns,
                grasp_class=smoothed_class,
                confidence=confidence,
                model_version=model_version,
                class_scores=class_scores,
                feature_latency_ms=feature_latency_ms,
                inference_latency_ms=inference_latency_ms,
            )
            processed += 1
            INTENTS_PROCESSED.inc()

            if time.monotonic() - last_log_t > 5.0:
                log.info("processed=%d patients=%d", processed, len(smoothers))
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
