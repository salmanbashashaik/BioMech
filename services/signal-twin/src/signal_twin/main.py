"""signal-twin entrypoint: streams simulated labeled sEMG to Kafka in real time."""

from __future__ import annotations

import logging
import signal
import sys
import threading
import time

from signal_twin.config import Config
from signal_twin.control import start_control_server
from signal_twin.emg_model import EmgChannelBank, TrialSchedule
from signal_twin.health import mark_ready, start_health_server
from signal_twin.metrics import BATCHES_DROPPED, BATCHES_PUBLISHED
from signal_twin.producer import EmgProducer, now_ns
from signal_twin.realism import RealismInjector

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("signal_twin")

_STOP = False


def _handle_stop(signum, frame) -> None:
    global _STOP
    log.info("received signal %s, stopping after current batch", signum)
    _STOP = True


def run(cfg: Config) -> None:
    log.info(
        "starting signal-twin: patient=%s channels=%d sample_rate=%dHz batch=%dms grasps=%s",
        cfg.patient_id,
        cfg.num_channels,
        cfg.sample_rate_hz,
        cfg.batch_ms,
        [g.name for g in cfg.grasp_sequence],
    )

    schedule = TrialSchedule(
        grasp_sequence=cfg.grasp_sequence,
        active_s=cfg.active_s,
        rest_s=cfg.rest_s,
        ramp_s=cfg.ramp_s,
    )
    bank = EmgChannelBank(
        num_channels=cfg.num_channels, sample_rate_hz=cfg.sample_rate_hz, seed=cfg.seed
    )
    injector = RealismInjector(
        num_channels=cfg.num_channels,
        sample_rate_hz=cfg.sample_rate_hz,
        config=cfg.realism,
        seed=cfg.seed + 1,
    )
    producer = EmgProducer(bootstrap_servers=cfg.kafka_bootstrap_servers, topic=cfg.kafka_topic)

    start_health_server(cfg.health_port)
    start_control_server(cfg.control_port, cfg.realism, threading.Lock())
    mark_ready()

    batch_period_s = cfg.batch_ms / 1000.0
    t = 0.0
    seq = 0
    published = 0
    dropped = 0
    last_log_t = time.monotonic()
    last_label = None

    while not _STOP:
        loop_start = time.monotonic()

        grasp, level = schedule.state_at(t)
        raw = bank.next_batch(cfg.batch_size, grasp, level)
        out = injector.apply(raw, t0=t, activation_level=level)

        if out is not None:
            producer.publish_batch(
                patient_id=cfg.patient_id,
                seq=seq,
                t_ns=now_ns(),
                sample_rate_hz=cfg.sample_rate_hz,
                samples=out,
            )
            published += 1
            BATCHES_PUBLISHED.inc()
        else:
            dropped += 1
            BATCHES_DROPPED.inc()

        seq += 1
        t += batch_period_s

        if grasp != last_label:
            log.info("t=%.2fs label=%s level=%.2f", t, grasp.name, level)
            last_label = grasp

        if time.monotonic() - last_log_t > 5.0:
            log.info("published=%d dropped=%d seq=%d session_t=%.1fs", published, dropped, seq, t)
            last_log_t = time.monotonic()

        elapsed = time.monotonic() - loop_start
        sleep_s = batch_period_s / cfg.speed_multiplier - elapsed
        if sleep_s > 0:
            time.sleep(sleep_s)

    producer.flush()
    log.info("stopped. published=%d dropped=%d", published, dropped)


def main() -> None:
    signal.signal(signal.SIGINT, _handle_stop)
    signal.signal(signal.SIGTERM, _handle_stop)
    run(Config())


if __name__ == "__main__":
    sys.exit(main())
