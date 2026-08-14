"""Hudgins time-domain feature set (Hudgins et al. 1993) for myoelectric control.

Each function takes a window of shape (window_samples, num_channels) and
returns one value per channel, shape (num_channels,). See CLAUDE.md sec 2.3.
"""

from __future__ import annotations

import numpy as np

# Zero-crossing / slope-sign-change amplitude thresholds (microvolts and
# microvolts^2 respectively), filtering trivial noise-driven crossings that
# don't reflect a real change in the underlying contraction.
ZC_THRESHOLD_UV = 1.0
SSC_THRESHOLD_UV2 = 1.0

FEATURE_NAMES = ("mav", "wl", "zc", "ssc", "rms")


def mav(window: np.ndarray) -> np.ndarray:
    """Mean Absolute Value: average rectified amplitude, tracks contraction intensity."""
    return np.mean(np.abs(window), axis=0)


def rms(window: np.ndarray) -> np.ndarray:
    """Root Mean Square amplitude."""
    return np.sqrt(np.mean(window**2, axis=0))


def wl(window: np.ndarray) -> np.ndarray:
    """Waveform Length: cumulative sample-to-sample amplitude change, a proxy for signal complexity/power."""
    return np.sum(np.abs(np.diff(window, axis=0)), axis=0)


def zc(window: np.ndarray, threshold: float = ZC_THRESHOLD_UV) -> np.ndarray:
    """Zero Crossings: count of sign changes between consecutive samples exceeding `threshold`."""
    x1, x2 = window[:-1], window[1:]
    sign_change = (x1 * x2) < 0
    magnitude_ok = np.abs(x1 - x2) >= threshold
    return np.sum(sign_change & magnitude_ok, axis=0)


def ssc(window: np.ndarray, threshold: float = SSC_THRESHOLD_UV2) -> np.ndarray:
    """Slope Sign Changes: count of local extrema (direction reversals) exceeding `threshold`."""
    d1 = window[1:-1] - window[:-2]
    d2 = window[1:-1] - window[2:]
    return np.sum((d1 * d2) >= threshold, axis=0)


def extract_features(window: np.ndarray) -> np.ndarray:
    """Compute all Hudgins features for a window.

    Returns shape (num_channels, len(FEATURE_NAMES)) -- row per channel,
    columns in FEATURE_NAMES order. Flatten (row-major / C order) to match
    the channel-major layout documented in proto/features.proto.
    """
    return np.stack([mav(window), wl(window), zc(window), ssc(window), rms(window)], axis=1)
