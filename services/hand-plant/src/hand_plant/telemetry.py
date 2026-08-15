"""Simulated per-actuator telemetry: torque, motor current, thermal
dissipation, and per-finger contact force. Illustrative formula model
(simple DC-motor + RC-thermal approximations), not fitted to real
hardware -- same spirit as postures.py's grasp shapes and signal-twin's
realism.py injectors elsewhere in this repo.

Six actuators mirror how real multi-articulating hands (Hero Arm,
Michelangelo) drive many joints from fewer motors via tendon coupling:
one per digit plus one for the wrist, not one per individual joint.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from hand_plant.postures import ACTUATOR_NAMES

# Motor model constants (illustrative; Kt is an "effective" geared-joint
# torque constant, not a bare motor's -- these are small geared actuators,
# not direct-drive, so joint torque is much higher per amp than the motor's
# own winding constant would suggest). The wrist rotator is a physically
# larger, more heavily geared actuator than a finger's, so it gets its own
# (higher) constant rather than drawing implausible current at wrist-scale
# torque.
FINGER_TORQUE_CONSTANT_NM_PER_A = 0.7  # Kt
WRIST_TORQUE_CONSTANT_NM_PER_A = 4.0  # Kt
IDLE_CURRENT_MA = 40.0
MOTOR_RESISTANCE_OHM = 2.2
FINGER_LEVER_ARM_M = 0.03
WRIST_LEVER_ARM_M = 0.08
DYNAMIC_TORQUE_GAIN = 0.002  # Nm per (deg/s) of summed joint velocity

AMBIENT_TEMP_C = 25.0
MAX_TEMP_C = 55.0
HEAT_TO_TEMP_SCALE = 8.0  # deg C per Joule-ish unit of I^2*R*dt
COOLING_RATE_PER_S = 0.15  # fraction of (T - ambient) dissipated per second

# Slice of the 24-element joint vector each actuator drives (matches
# postures.py's flatten() layout).
_ACTUATOR_SLICES: dict[str, slice] = {
    "wrist": slice(0, 4),
    "thumb": slice(4, 8),
    "index": slice(8, 12),
    "middle": slice(12, 16),
    "ring": slice(16, 20),
    "pinky": slice(20, 24),
}

# finger_forces_n index (thumb, index, middle, ring, pinky) each actuator
# draws its static holding torque from; None for the wrist, which bears the
# hand's total reaction force rather than one finger's contact force.
_ACTUATOR_FORCE_INDEX: dict[str, int | None] = {
    "wrist": None,
    "thumb": 0,
    "index": 1,
    "middle": 2,
    "ring": 3,
    "pinky": 4,
}


@dataclass
class ActuatorReading:
    name: str
    torque_nm: float
    current_ma: float
    temperature_c: float


class ActuatorTelemetryModel:
    """Tracks per-actuator temperature across steps (persistent state, like
    HandActuator's angles_deg) for one patient's hand."""

    def __init__(self) -> None:
        self._prev_angles = np.zeros(24)
        self._temps_c: dict[str, float] = dict.fromkeys(ACTUATOR_NAMES, AMBIENT_TEMP_C)

    def step(
        self,
        current_angles_deg: np.ndarray,
        dt_s: float,
        grip_force_n: float,
        finger_force_weights: tuple[float, float, float, float, float],
    ) -> tuple[list[ActuatorReading], list[float]]:
        """Returns (per-actuator telemetry, finger_forces_n[thumb..pinky])."""
        weight_sum = sum(finger_force_weights) or 1.0
        finger_forces_n = [grip_force_n * w / weight_sum for w in finger_force_weights]

        velocity = (
            (current_angles_deg - self._prev_angles) / dt_s
            if dt_s > 0
            else np.zeros_like(current_angles_deg)
        )
        self._prev_angles = current_angles_deg.copy()

        readings: list[ActuatorReading] = []
        for name in ACTUATOR_NAMES:
            sl = _ACTUATOR_SLICES[name]
            dynamic_torque = DYNAMIC_TORQUE_GAIN * float(np.sum(np.abs(velocity[sl])))

            force_idx = _ACTUATOR_FORCE_INDEX[name]
            static_torque = (
                grip_force_n * WRIST_LEVER_ARM_M
                if force_idx is None
                else finger_forces_n[force_idx] * FINGER_LEVER_ARM_M
            )

            torque_nm = static_torque + dynamic_torque
            kt = (
                WRIST_TORQUE_CONSTANT_NM_PER_A
                if name == "wrist"
                else FINGER_TORQUE_CONSTANT_NM_PER_A
            )
            current_a = torque_nm / kt
            current_ma = current_a * 1000.0 + IDLE_CURRENT_MA

            if dt_s > 0:
                heat_gain = (current_a**2) * MOTOR_RESISTANCE_OHM * dt_s * HEAT_TO_TEMP_SCALE
                cooling = COOLING_RATE_PER_S * (self._temps_c[name] - AMBIENT_TEMP_C) * dt_s
                self._temps_c[name] = min(
                    MAX_TEMP_C, max(AMBIENT_TEMP_C, self._temps_c[name] + heat_gain - cooling)
                )

            readings.append(
                ActuatorReading(
                    name=name,
                    torque_nm=torque_nm,
                    current_ma=current_ma,
                    temperature_c=self._temps_c[name],
                )
            )

        return readings, finger_forces_n
