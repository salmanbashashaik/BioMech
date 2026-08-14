"""Per-patient circular sample buffer that triggers Hudgins feature extraction
every hop, independent of the raw-batch size the samples arrive in.

signal-twin publishes 20ms batches while the analysis hop is 50ms, so hop
boundaries don't align with batch boundaries -- this buffer tracks
individual samples, not batches, so windowing is correct regardless of the
producer's batch size (CLAUDE.md sec 2.3, 4.3).
"""

from __future__ import annotations

import numpy as np

from feature_service.hudgins import extract_features


class SlidingWindowBuffer:
    def __init__(self, num_channels: int, window_samples: int, hop_samples: int) -> None:
        if hop_samples > window_samples:
            raise ValueError("hop_samples must not exceed window_samples")
        self.num_channels = num_channels
        self.window_samples = window_samples
        self.hop_samples = hop_samples

        self._buf = np.zeros((window_samples, num_channels))
        self._write_idx = 0
        self._filled = 0
        self._since_last_hop = 0
        self.window_id = 0

    def push(self, samples: np.ndarray) -> list[np.ndarray]:
        """Append `samples` (shape: [n, num_channels]) and return feature
        matrices (shape: [num_channels, 5]) for every hop boundary crossed.

        Each internal write is bounded so it never overshoots a buffer
        wraparound, the point the window first becomes full, or the next
        hop boundary -- so every emission reflects a distinct, correctly
        shifted window even when a single `push` spans several hops.
        """
        n = samples.shape[0]
        emitted: list[np.ndarray] = []
        offset = 0

        while offset < n:
            space_until_wrap = self.window_samples - self._write_idx
            if self._filled < self.window_samples:
                bound = self.window_samples - self._filled
            else:
                bound = self.hop_samples - self._since_last_hop
            take = min(n - offset, space_until_wrap, bound)

            self._buf[self._write_idx : self._write_idx + take] = samples[offset : offset + take]
            self._write_idx = (self._write_idx + take) % self.window_samples
            offset += take

            if self._filled < self.window_samples:
                self._filled += take
                if self._filled == self.window_samples:
                    emitted.append(extract_features(self._ordered_window()))
                    self._since_last_hop = 0
                    self.window_id += 1
            else:
                self._since_last_hop += take
                if self._since_last_hop == self.hop_samples:
                    emitted.append(extract_features(self._ordered_window()))
                    self._since_last_hop = 0
                    self.window_id += 1

        return emitted

    def _ordered_window(self) -> np.ndarray:
        """Return the current window's samples in chronological order."""
        if self._write_idx == 0:
            return self._buf.copy()
        return np.concatenate([self._buf[self._write_idx :], self._buf[: self._write_idx]], axis=0)
