"""Prometheus metrics for feature-service. Scraped via health.py's /metrics."""

from __future__ import annotations

from prometheus_client import Counter

BATCHES_CONSUMED = Counter(
    "myolink_feature_service_batches_consumed_total", "Raw EMG batches consumed from raw.emg"
)
WINDOWS_EMITTED = Counter(
    "myolink_feature_service_windows_emitted_total", "Feature vectors published to features"
)
