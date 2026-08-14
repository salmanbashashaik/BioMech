"""Prometheus metrics for decoder-service. Scraped via health.py's /metrics."""

from __future__ import annotations

from prometheus_client import Counter, Histogram

INTENTS_PROCESSED = Counter(
    "myolink_decoder_intents_processed_total", "Feature vectors classified and published to intent"
)
FEATURE_LATENCY_MS = Histogram(
    "myolink_decoder_feature_latency_ms",
    "Transport latency: feature-service publish -> decoder-service arrival",
    buckets=(1, 2, 5, 10, 20, 50, 100, 200, 500),
)
INFERENCE_LATENCY_MS = Histogram(
    "myolink_decoder_inference_latency_ms",
    "Model inference wall time",
    buckets=(0.1, 0.25, 0.5, 1, 2, 5, 10, 20, 50),
)
