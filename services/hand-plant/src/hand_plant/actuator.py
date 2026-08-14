"""First-order actuator dynamics: joint angles and grip force slew toward
a commanded target with a time constant, rate-limited to simulate a motor's
maximum speed/force (CLAUDE.md sec 2.5)."""

from __future__ import annotations

import math

import numpy as np

from hand_plant.postures import NUM_JOINTS


class HandActuator:
    def __init__(
        self,
        angle_tau_s: float = 0.15,
        max_deg_per_s: float = 400.0,
        force_tau_s: float = 0.20,
        max_force_per_s: float = 150.0,
    ) -> None:
        self.angle_tau_s = angle_tau_s
        self.max_deg_per_s = max_deg_per_s
        self.force_tau_s = force_tau_s
        self.max_force_per_s = max_force_per_s

        self.angles_deg = np.zeros(NUM_JOINTS)
        self.grip_force_n = 0.0

    def step(self, target_angles_deg: np.ndarray, target_force_n: float, dt_s: float) -> None:
        """Advance the plant by `dt_s` seconds toward the given targets."""
        if dt_s <= 0:
            return

        self.angles_deg = _slew(
            self.angles_deg, target_angles_deg, dt_s, self.angle_tau_s, self.max_deg_per_s
        )
        new_force = _slew(
            np.array([self.grip_force_n]),
            np.array([target_force_n]),
            dt_s,
            self.force_tau_s,
            self.max_force_per_s,
        )
        self.grip_force_n = float(new_force[0])


def _slew(
    current: np.ndarray, target: np.ndarray, dt_s: float, tau_s: float, max_rate: float
) -> np.ndarray:
    """Exponential approach toward `target`, rate-limited to `max_rate` units/s."""
    delta = target - current
    exp_step = delta * (1.0 - math.exp(-dt_s / tau_s))
    max_step = max_rate * dt_s
    clamped_step = np.clip(exp_step, -max_step, max_step)
    return current + clamped_step
