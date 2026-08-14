"""Prometheus metrics for hand-plant. Scraped via health.py's /metrics."""

from __future__ import annotations

from prometheus_client import Counter, Histogram

JOINT_STATES_PUBLISHED = Counter(
    "myolink_hand_plant_joint_states_published_total", "JointState messages published"
)

# The headline metric for CLAUDE.md sec 2.4's <=200ms latency budget: measured
# pipeline latency from window-ready through actuation (see hand_state.proto's
# JointState.end_to_end_latency_ms doc comment for exactly what's included).
END_TO_END_LATENCY_MS = Histogram(
    "myolink_hand_plant_end_to_end_latency_ms",
    "Measured pipeline latency: window-ready -> actuation",
    buckets=(5, 10, 20, 30, 50, 75, 100, 150, 200, 300, 500),
)
