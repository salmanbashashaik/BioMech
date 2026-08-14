"""feature-service entrypoint: raw.emg -> sliding-window Hudgins features -> features + TimescaleDB."""

from __future__ import annotations

import logging
import signal
import sys
import time

from feature_service.config import Config
from feature_service.health import mark_ready, start_health_server
from feature_service.kafka_io import FeatureProducer, RawEmgConsumer
from feature_service.metrics import BATCHES_CONSUMED, WINDOWS_EMITTED
from feature_service.storage import TimescaleWriter
from feature_service.window_buffer import SlidingWindowBuffer

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("feature_service")

_STOP = False


def _handle_stop(signum, frame) -> None:
    global _STOP
    log.info("received signal %s, stopping", signum)
    _STOP = True


def run(cfg: Config) -> None:
    log.info(
        "starting feature-service: window=%dms (%d samples) hop=%dms (%d samples)",
        cfg.window_ms,
        cfg.window_samples,
        cfg.hop_ms,
        cfg.hop_samples,
    )

    consumer = RawEmgConsumer(
        bootstrap_servers=cfg.kafka_bootstrap_servers,
        group_id=cfg.consumer_group_id,
        topic=cfg.topic_raw_emg,
    )
    producer = FeatureProducer(
        bootstrap_servers=cfg.kafka_bootstrap_servers, topic=cfg.topic_features
    )
    dsn = (
        f"host={cfg.timescale_host} port={cfg.timescale_port} dbname={cfg.timescale_db} "
        f"user={cfg.timescale_user} password={cfg.timescale_password}"
    )
    storage = TimescaleWriter(dsn, flush_every=cfg.db_flush_every)

    start_health_server(cfg.health_port)
    mark_ready()

    buffers: dict[str, SlidingWindowBuffer] = {}
    sample_counters: dict[str, int] = {}

    windows_emitted = 0
    batches_consumed = 0
    last_log_t = time.monotonic()

    try:
        while not _STOP:
            result = consumer.poll_batch(timeout=1.0)
            if result is None:
                continue

            patient_id, samples = result
            batches_consumed += 1
            BATCHES_CONSUMED.inc()
            t_ns_now = time.time_ns()

            if patient_id not in buffers:
                buffers[patient_id] = SlidingWindowBuffer(
                    num_channels=cfg.num_channels,
                    window_samples=cfg.window_samples,
                    hop_samples=cfg.hop_samples,
                )
                sample_counters[patient_id] = 0
                log.info("new patient stream: %s", patient_id)

            buf = buffers[patient_id]
            emitted = buf.push(samples)
            for feats in emitted:
                producer.publish(
                    patient_id=patient_id,
                    window_id=buf.window_id,
                    t_ns=t_ns_now,
                    window_ms=cfg.window_ms,
                    hop_ms=cfg.hop_ms,
                    feats=feats,
                )
                storage.add_feature(
                    patient_id=patient_id,
                    window_id=buf.window_id,
                    t_ns=t_ns_now,
                    window_ms=cfg.window_ms,
                    hop_ms=cfg.hop_ms,
                    feats=feats,
                )
                windows_emitted += 1
                WINDOWS_EMITTED.inc()

            for i in range(0, samples.shape[0], cfg.downsample_factor):
                storage.add_downsampled(patient_id, t_ns_now, samples[i])

            counter = sample_counters[patient_id] + samples.shape[0]
            sample_counters[patient_id] = counter

            if time.monotonic() - last_log_t > 5.0:
                log.info(
                    "batches_consumed=%d windows_emitted=%d patients=%d",
                    batches_consumed,
                    windows_emitted,
                    len(buffers),
                )
                last_log_t = time.monotonic()
    finally:
        producer.flush()
        storage.close()
        consumer.close()
        log.info(
            "stopped. batches_consumed=%d windows_emitted=%d", batches_consumed, windows_emitted
        )


def main() -> None:
    signal.signal(signal.SIGINT, _handle_stop)
    signal.signal(signal.SIGTERM, _handle_stop)
    run(Config())


if __name__ == "__main__":
    sys.exit(main())
