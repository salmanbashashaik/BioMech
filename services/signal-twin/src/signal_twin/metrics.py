"""Prometheus metrics for signal-twin. Scraped via health.py's /metrics."""

from __future__ import annotations

from prometheus_client import Counter

BATCHES_PUBLISHED = Counter(
    "myolink_signal_twin_batches_published_total", "Raw EMG batches published to raw.emg"
)
BATCHES_DROPPED = Counter(
    "myolink_signal_twin_batches_dropped_total", "Batches dropped by the dropout realism injector"
)
