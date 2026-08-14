#!/usr/bin/env python
"""Day 3 checkpoint verification: replay raw.emg through an independent
SlidingWindowBuffer instance and diff against what feature-service actually
published to the `features` topic. Requires the stack to be up with
signal-twin + feature-service having produced a healthy backlog.

Usage: .venv/bin/python scripts/verify_day3_features.py
"""

from __future__ import annotations

import sys
import time
import uuid

import numpy as np
from confluent_kafka import Consumer

sys.path.insert(0, "services/feature-service/src")
sys.path.insert(0, "services/feature-service")

from feature_service.window_buffer import SlidingWindowBuffer  # noqa: E402
from myolink_pb import emg_pb2, features_pb2  # noqa: E402

BOOTSTRAP = "localhost:19092"
NUM_CHANNELS = 8
WINDOW_SAMPLES = 200
HOP_SAMPLES = 50
MAX_MESSAGES = 400


def consume_all(topic: str, max_messages: int):
    c = Consumer(
        {
            "bootstrap.servers": BOOTSTRAP,
            "group.id": f"verify-{uuid.uuid4()}",
            "auto.offset.reset": "earliest",
        }
    )
    c.subscribe([topic])
    out = []
    misses = 0
    while len(out) < max_messages and misses < 20:
        msg = c.poll(1.0)
        if msg is None or msg.error():
            misses += 1
            continue
        out.append(msg.value())
        misses = 0
    c.close()
    return out


def main() -> None:
    print("Consuming raw.emg ...")
    raw_msgs = consume_all("raw.emg", MAX_MESSAGES)
    print(f"  got {len(raw_msgs)} raw batches")

    print("Consuming features ...")
    feat_msgs = consume_all("features", MAX_MESSAGES)
    print(f"  got {len(feat_msgs)} published feature vectors")

    # Independently replay the same raw samples through a fresh buffer.
    buf = SlidingWindowBuffer(
        num_channels=NUM_CHANNELS, window_samples=WINDOW_SAMPLES, hop_samples=HOP_SAMPLES
    )
    reference = []
    for raw in raw_msgs:
        batch = emg_pb2.RawEmgBatch()
        batch.ParseFromString(raw)
        samples = np.array(batch.samples, dtype=np.float64).reshape(
            batch.batch_size, batch.num_channels
        )
        reference.extend(buf.push(samples))

    published = []
    for raw in feat_msgs:
        fv = features_pb2.FeatureVector()
        fv.ParseFromString(raw)
        arr = np.array(fv.feats, dtype=np.float64).reshape(fv.num_channels, fv.feats_per_channel)
        published.append(arr)

    n = min(len(reference), len(published))
    print(f"\nComparing first {n} windows (reference computed independently vs. published to Kafka)...")

    # Published values were serialized as float32; allow for that precision loss.
    max_abs_diff = 0.0
    max_rel_diff = 0.0
    for i in range(n):
        diff = np.abs(reference[i] - published[i])
        rel = diff / (np.abs(reference[i]) + 1e-6)
        max_abs_diff = max(max_abs_diff, diff.max())
        max_rel_diff = max(max_rel_diff, rel.max())

    print(f"  max absolute diff: {max_abs_diff:.6f}")
    print(f"  max relative diff: {max_rel_diff:.6f}")

    ok = max_abs_diff < 0.05 and max_rel_diff < 0.01
    print("\nPASS" if ok else "\nFAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    t0 = time.time()
    main()
    print(f"(took {time.time() - t0:.1f}s)")
