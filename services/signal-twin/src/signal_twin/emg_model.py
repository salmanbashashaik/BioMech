"""Synthetic band-limited sEMG generation.

Produces a continuous, causally-filtered multi-channel stream: a scripted
sequence of grasp trials drives per-channel activation level, which
amplitude-modulates band-limited (20-450 Hz) noise -- the same interference-
pattern model used for simulated/teaching sEMG. See CLAUDE.md sec. 2.1, 4.1.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.signal import butter, sosfilt

from signal_twin.grasp_templates import CHANNEL_WEIGHTS, NUM_CHANNELS, GraspClass

SAMPLE_RATE_HZ = 1000
BANDPASS_LOW_HZ = 20.0
BANDPASS_HIGH_HZ = 450.0

BASELINE_UV = 8.0  # noise-floor RMS-ish scale, always present
MAX_ACTIVE_UV = 400.0  # amplitude scale at full activation (weight=1, level=1)


@dataclass
class TrialSchedule:
    """A repeating sequence of (active grasp, rest) trials.

    Activation level ramps 0->1->0 with a raised-cosine edge over
    `ramp_s`, holds at 1.0 for the remainder of `active_s`, then the
    label reports GraspClass.REST with level 0 for `rest_s`.
    """

    grasp_sequence: list[GraspClass]
    active_s: float = 3.0
    rest_s: float = 2.0
    ramp_s: float = 0.15

    @property
    def period_s(self) -> float:
        return self.active_s + self.rest_s

    def state_at(self, t: float) -> tuple[GraspClass, float]:
        """Return (label, activation_level in [0, 1]) for time t (s) since session start."""
        n = int(t // self.period_s)
        grasp = self.grasp_sequence[n % len(self.grasp_sequence)]
        local_t = t - n * self.period_s

        if local_t >= self.active_s:
            return GraspClass.REST, 0.0
        if local_t < self.ramp_s:
            level = 0.5 - 0.5 * math.cos(math.pi * local_t / self.ramp_s)
        elif local_t > self.active_s - self.ramp_s:
            level = 0.5 - 0.5 * math.cos(math.pi * (self.active_s - local_t) / self.ramp_s)
        else:
            level = 1.0
        return grasp, level


class EmgChannelBank:
    """Stateful per-channel bandpass-filtered sEMG generator.

    Filter state (`zi`) persists across `next_batch` calls so the output
    is one continuous causal stream, matching a real acquisition
    front-end rather than independently-filtered disjoint chunks.
    """

    def __init__(
        self,
        num_channels: int = NUM_CHANNELS,
        sample_rate_hz: int = SAMPLE_RATE_HZ,
        seed: int | None = None,
    ) -> None:
        self.num_channels = num_channels
        self.sample_rate_hz = sample_rate_hz
        self._rng = np.random.default_rng(seed)
        self._sos = butter(
            4,
            [BANDPASS_LOW_HZ, BANDPASS_HIGH_HZ],
            btype="bandpass",
            fs=sample_rate_hz,
            output="sos",
        )
        self._zi = np.zeros((self._sos.shape[0], 2, num_channels))

    def next_batch(self, batch_size: int, grasp: GraspClass, activation_level: float) -> np.ndarray:
        """Generate the next `batch_size` samples for all channels (shape: [batch_size, num_channels]), in microvolts.

        Pre-realism-injection: baseline noise floor + activation-scaled,
        channel-weighted, band-limited signal.
        """
        weights = np.array(CHANNEL_WEIGHTS[grasp])
        raw = self._rng.standard_normal((batch_size, self.num_channels))

        filtered = np.empty_like(raw)
        for ch in range(self.num_channels):
            filtered[:, ch], self._zi[:, :, ch] = sosfilt(
                self._sos, raw[:, ch], zi=self._zi[:, :, ch]
            )

        scale = BASELINE_UV + activation_level * MAX_ACTIVE_UV * weights
        return filtered * scale
