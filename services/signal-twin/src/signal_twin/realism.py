"""Realism injectors: mains hum, baseline wander, electrode shift, fatigue.

Each injector is independently toggleable (mirrors proto/control.proto
FaultInjectionConfig) so the Day 9 robustness demo can show graceful
degradation of the downstream classifier under each fault in isolation.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


@dataclass
class RealismConfig:
    mains_hum_enabled: bool = True
    mains_hum_hz: float = 60.0
    mains_hum_uv: float = 15.0

    baseline_wander_enabled: bool = True
    baseline_wander_uv: float = 20.0
    baseline_wander_hz: float = 0.3  # approximate corner frequency of the drift

    electrode_shift_enabled: bool = False
    electrode_shift_magnitude: float = 0.2  # max fractional gain deviation from 1.0
    electrode_shift_period_s: float = 30.0  # rough timescale of the drift

    dropout_enabled: bool = False
    dropout_probability: float = 0.0  # per-batch packet loss probability

    fatigue_enabled: bool = False
    fatigue_rate_per_s: float = 0.01  # fractional amplitude loss per second of active use


class RealismInjector:
    """Applies RealismConfig's enabled effects to raw EmgChannelBank output, in place of a real front-end's imperfections."""

    def __init__(
        self,
        num_channels: int,
        sample_rate_hz: int,
        config: RealismConfig,
        seed: int | None = None,
    ) -> None:
        self.num_channels = num_channels
        self.sample_rate_hz = sample_rate_hz
        self.config = config
        self._rng = np.random.default_rng(seed)
        self._wander_state = np.zeros(num_channels)
        self._shift_gain = np.ones(num_channels)
        self._active_seconds = 0.0
        self._hum_phase = self._rng.uniform(0, 2 * math.pi, size=num_channels)

    def apply(self, batch: np.ndarray, t0: float, activation_level: float) -> np.ndarray | None:
        """Apply enabled injectors to `batch` (shape: [batch_size, num_channels]).

        Returns None if the batch is dropped (simulated packet loss).
        """
        cfg = self.config
        batch_size = batch.shape[0]
        dt = 1.0 / self.sample_rate_hz
        t = t0 + np.arange(batch_size) * dt

        out = batch.copy()

        if cfg.mains_hum_enabled:
            hum = cfg.mains_hum_uv * np.sin(
                2 * math.pi * cfg.mains_hum_hz * t[:, None] + self._hum_phase[None, :]
            )
            out += hum

        if cfg.baseline_wander_enabled:
            step_std = cfg.baseline_wander_uv * math.sqrt(dt * cfg.baseline_wander_hz)
            increments = self._rng.normal(0, step_std, size=(batch_size, self.num_channels))
            wander = np.cumsum(increments, axis=0) + self._wander_state
            self._wander_state = wander[-1]
            out += wander

        if cfg.electrode_shift_enabled:
            drift_std = cfg.electrode_shift_magnitude * dt / cfg.electrode_shift_period_s
            drift = self._rng.normal(0, drift_std, size=self.num_channels)
            self._shift_gain = np.clip(
                self._shift_gain + drift,
                1 - cfg.electrode_shift_magnitude,
                1 + cfg.electrode_shift_magnitude,
            )
            out *= self._shift_gain[None, :]

        if cfg.fatigue_enabled:
            if activation_level > 0.1:
                self._active_seconds += batch_size * dt
            fatigue_factor = max(0.5, 1.0 - cfg.fatigue_rate_per_s * self._active_seconds)
            out *= fatigue_factor

        if cfg.dropout_enabled and self._rng.random() < cfg.dropout_probability:
            return None

        return out
