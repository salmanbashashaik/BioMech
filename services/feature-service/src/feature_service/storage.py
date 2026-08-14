"""Batched TimescaleDB persistence for feature vectors and downsampled EMG.

Buffers rows in memory and flushes with executemany on a count threshold,
trading a small durability window for far fewer round trips than a
per-window INSERT would cost at hop rate (CLAUDE.md sec 4.5).
"""

from __future__ import annotations

import datetime as dt
import logging

import numpy as np
import psycopg

log = logging.getLogger(__name__)

_INSERT_FEATURES = """
    INSERT INTO feature_vectors
        (t, patient_id, window_id, window_ms, hop_ms, num_channels, feats_per_channel, feats)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
"""

_INSERT_DOWNSAMPLED = """
    INSERT INTO emg_downsampled (t, patient_id, channel, value)
    VALUES (%s, %s, %s, %s)
"""


def _ns_to_dt(t_ns: int) -> dt.datetime:
    return dt.datetime.fromtimestamp(t_ns / 1e9, tz=dt.UTC)


class TimescaleWriter:
    def __init__(self, dsn: str, flush_every: int = 10) -> None:
        self._conn = psycopg.connect(dsn, autocommit=True)
        self._flush_every = flush_every
        self._feature_rows: list[tuple] = []
        self._downsample_rows: list[tuple] = []

    def add_feature(
        self,
        patient_id: str,
        window_id: int,
        t_ns: int,
        window_ms: int,
        hop_ms: int,
        feats: np.ndarray,
    ) -> None:
        num_channels, feats_per_channel = feats.shape
        self._feature_rows.append(
            (
                _ns_to_dt(t_ns),
                patient_id,
                window_id,
                window_ms,
                hop_ms,
                num_channels,
                feats_per_channel,
                feats.flatten().tolist(),
            )
        )
        if len(self._feature_rows) >= self._flush_every:
            self.flush_features()

    def add_downsampled(self, patient_id: str, t_ns: int, values: np.ndarray) -> None:
        """`values` is one sample across all channels, shape (num_channels,)."""
        ts = _ns_to_dt(t_ns)
        for ch, v in enumerate(values):
            self._downsample_rows.append((ts, patient_id, ch, float(v)))
        if len(self._downsample_rows) >= self._flush_every * 8:
            self.flush_downsampled()

    def flush_features(self) -> None:
        if not self._feature_rows:
            return
        with self._conn.cursor() as cur:
            cur.executemany(_INSERT_FEATURES, self._feature_rows)
        log.debug("flushed %d feature rows", len(self._feature_rows))
        self._feature_rows.clear()

    def flush_downsampled(self) -> None:
        if not self._downsample_rows:
            return
        with self._conn.cursor() as cur:
            cur.executemany(_INSERT_DOWNSAMPLED, self._downsample_rows)
        log.debug("flushed %d downsample rows", len(self._downsample_rows))
        self._downsample_rows.clear()

    def flush(self) -> None:
        self.flush_features()
        self.flush_downsampled()

    def close(self) -> None:
        self.flush()
        self._conn.close()
