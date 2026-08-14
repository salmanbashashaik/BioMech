"""Majority-vote post-processing to suppress spurious single-window class
flips before a command reaches the actuator (CLAUDE.md sec 2.3, 2.4)."""

from __future__ import annotations

from collections import Counter, deque


class MajorityVoteSmoother:
    def __init__(self, window: int) -> None:
        if window < 1:
            raise ValueError("window must be >= 1")
        self._history: deque[int] = deque(maxlen=window)

    def update(self, predicted_class: int) -> tuple[int, float]:
        """Push the latest raw prediction; return (smoothed_class, vote_fraction)."""
        self._history.append(predicted_class)
        smoothed_class, count = Counter(self._history).most_common(1)[0]
        return smoothed_class, count / len(self._history)
