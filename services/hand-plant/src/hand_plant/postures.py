"""Per-grasp target hand posture: joint flexion/abduction angles (degrees,
0 = fully extended/neutral) and grip force (N). Illustrative postures
grounded in the Cutkosky grasp taxonomy's distinguishing features for each
grasp type, not fitted to a real hand's kinematics.

24-DoF layout (flat vector order used by HandActuator's generic slew --
actuator.py itself is agnostic to this layout, see NUM_JOINTS):

  [wrist_flex, wrist_gimbal, wrist_pron, wrist_dev,                  0:4
   thumb_cmc_rot, thumb_cmc_flex, thumb_mcp_flex, thumb_ip_flex,     4:8
   index_mcp_flex,  index_mcp_abd,  index_pip_flex,  index_dip_flex, 8:12
   middle_mcp_flex, middle_mcp_abd, middle_pip_flex, middle_dip_flex,12:16
   ring_mcp_flex,   ring_mcp_abd,   ring_pip_flex,   ring_dip_flex,  16:20
   pinky_mcp_flex,  pinky_mcp_abd,  pinky_pip_flex,  pinky_dip_flex] 20:24

`wrist_gimbal` is a second rotational DoF on the flexion complex -- it
rotates about an axis offset 45 degrees from the primary flexion axis (a
two-ring gimbal/universal-joint arrangement), not a redundant repeat of
flexion. Real human/prosthetic wrists top out at 3 anatomical DoF
(flexion, pronation/supination, deviation); this is a deliberately
beyond-anatomy fourth axis for extended reach/wrap on a few grasps -- see
hand_plant.telemetry and web-ui's WristRig for how it's rendered/actuated.

DIP is not independently authored in a Posture -- flatten() derives it as
DIP_COUPLING_RATIO * PIP, a real synergistic joint coupling (tendon-driven
multi-articulating hands commonly couple DIP to PIP this way) rather than
two hand-tuned numbers that happen to look coupled. It's still transmitted
explicitly on the wire (proto/hand_state.proto's FingerState.dip_flexion_deg)
so consumers don't need to know the coupling ratio.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from signal_twin.grasp_templates import (
    GraspClass,  # noqa: E402  (path set up by hand_plant/__init__.py)
)

NUM_JOINTS = 24
DIP_COUPLING_RATIO = 0.66

FINGER_NAMES = ("index", "middle", "ring", "pinky")
ACTUATOR_NAMES = ("wrist", "thumb", "index", "middle", "ring", "pinky")


@dataclass(frozen=True)
class FingerTarget:
    mcp_flexion_deg: float
    mcp_abduction_deg: float
    pip_flexion_deg: float


@dataclass(frozen=True)
class Posture:
    wrist: tuple[float, float, float, float]  # flexion, gimbal, pronation, deviation
    thumb: tuple[float, float, float, float]  # cmc_rot, cmc_flex, mcp_flex, ip_flex
    index: FingerTarget
    middle: FingerTarget
    ring: FingerTarget
    pinky: FingerTarget
    force_n: float
    # Relative contact-force distribution across [thumb, index, middle, ring,
    # pinky] -- which digits actually bear load in this grasp. Need not sum
    # to 1; normalized in telemetry.py.
    finger_force_weights: tuple[float, float, float, float, float]


GRASP_POSTURES: dict[GraspClass, Posture] = {
    GraspClass.REST: Posture(
        wrist=(0.0, 0.0, 0.0, 0.0),
        thumb=(10.0, 15.0, 10.0, 5.0),
        index=FingerTarget(15.0, 0.0, 10.0),
        middle=FingerTarget(15.0, 0.0, 10.0),
        ring=FingerTarget(15.0, 0.0, 10.0),
        pinky=FingerTarget(15.0, 0.0, 10.0),
        force_n=0.0,
        finger_force_weights=(0.0, 0.0, 0.0, 0.0, 0.0),
    ),
    GraspClass.OPEN: Posture(
        wrist=(0.0, 0.0, 0.0, 0.0),
        thumb=(0.0, 0.0, 0.0, 0.0),
        index=FingerTarget(0.0, 5.0, 0.0),
        middle=FingerTarget(0.0, 2.0, 0.0),
        ring=FingerTarget(0.0, -2.0, 0.0),
        pinky=FingerTarget(0.0, -5.0, 0.0),
        force_n=0.0,
        finger_force_weights=(0.0, 0.0, 0.0, 0.0, 0.0),
    ),
    # Power cylinder grasp: full closure, thumb wraps over the fingers.
    # Uses the extra gimbal DoF for a bit of additional wrap-around reach.
    GraspClass.POWER_GRIP: Posture(
        wrist=(10.0, 8.0, 0.0, 0.0),
        thumb=(45.0, 40.0, 60.0, 55.0),
        index=FingerTarget(90.0, 0.0, 100.0),
        middle=FingerTarget(95.0, 0.0, 105.0),
        ring=FingerTarget(90.0, 0.0, 100.0),
        pinky=FingerTarget(85.0, -3.0, 95.0),
        force_n=40.0,
        finger_force_weights=(0.8, 1.0, 1.0, 0.9, 0.7),
    ),
    # 3-point pinch: thumb + index + middle, ring/pinky curled clear.
    GraspClass.TRIPOD_PINCH: Posture(
        wrist=(5.0, 0.0, 0.0, 0.0),
        thumb=(40.0, 45.0, 45.0, 30.0),
        index=FingerTarget(55.0, 3.0, 60.0),
        middle=FingerTarget(55.0, -3.0, 60.0),
        ring=FingerTarget(25.0, 0.0, 30.0),
        pinky=FingerTarget(20.0, 0.0, 25.0),
        force_n=15.0,
        finger_force_weights=(1.0, 1.0, 1.0, 0.0, 0.0),
    ),
    # Tip-to-tip pinch: higher thumb CMC rotation than tripod (deeper
    # opposition) and only index engages -- the feature that distinguishes
    # this from tripod/key-lateral.
    GraspClass.PRECISION_PINCH: Posture(
        wrist=(0.0, 0.0, 0.0, 0.0),
        thumb=(55.0, 50.0, 40.0, 35.0),
        index=FingerTarget(50.0, 0.0, 70.0),
        middle=FingerTarget(15.0, -5.0, 20.0),
        ring=FingerTarget(15.0, 0.0, 20.0),
        pinky=FingerTarget(15.0, 0.0, 20.0),
        force_n=8.0,
        finger_force_weights=(1.0, 1.0, 0.0, 0.0, 0.0),
    ),
    # Thumb adducts against the side of the index (minimal CMC rotation,
    # unlike the opposition-heavy pinches above) -- lateral/key grip.
    GraspClass.KEY_LATERAL: Posture(
        wrist=(0.0, 0.0, 0.0, -5.0),
        thumb=(5.0, 35.0, 30.0, 20.0),
        index=FingerTarget(25.0, -8.0, 30.0),
        middle=FingerTarget(70.0, 0.0, 80.0),
        ring=FingerTarget(70.0, 0.0, 80.0),
        pinky=FingerTarget(65.0, 0.0, 75.0),
        force_n=12.0,
        finger_force_weights=(1.0, 0.6, 0.0, 0.0, 0.0),
    ),
    # Hook: MCP stays near-extended while PIP flexes hard -- the shape that
    # distinguishes a hook from a power grip -- thumb uninvolved. A negative
    # gimbal tilt angles the hook slightly for a better carrying purchase.
    GraspClass.HOOK: Posture(
        wrist=(15.0, -10.0, 0.0, 0.0),
        thumb=(0.0, 0.0, 0.0, 0.0),
        index=FingerTarget(12.0, 0.0, 95.0),
        middle=FingerTarget(12.0, 0.0, 95.0),
        ring=FingerTarget(12.0, 0.0, 95.0),
        pinky=FingerTarget(12.0, 0.0, 90.0),
        force_n=20.0,
        finger_force_weights=(0.0, 1.0, 1.0, 1.0, 0.9),
    ),
    GraspClass.POINT: Posture(
        wrist=(0.0, 0.0, 0.0, 0.0),
        thumb=(45.0, 50.0, 45.0, 30.0),
        index=FingerTarget(5.0, 0.0, 5.0),
        middle=FingerTarget(85.0, 0.0, 95.0),
        ring=FingerTarget(85.0, 0.0, 95.0),
        pinky=FingerTarget(80.0, 0.0, 90.0),
        force_n=1.0,
        finger_force_weights=(0.0, 0.3, 0.0, 0.0, 0.0),
    ),
    # Spherical grasp: the one posture where MCP abduction is the visually
    # defining feature -- fingers spread to conform to a ball. A small
    # gimbal tilt helps the palm cup around the object.
    GraspClass.SPHERICAL: Posture(
        wrist=(5.0, 5.0, 0.0, 0.0),
        thumb=(35.0, 35.0, 40.0, 30.0),
        index=FingerTarget(45.0, 15.0, 40.0),
        middle=FingerTarget(48.0, 5.0, 42.0),
        ring=FingerTarget(45.0, -6.0, 40.0),
        pinky=FingerTarget(40.0, -16.0, 35.0),
        force_n=18.0,
        finger_force_weights=(0.8, 0.9, 1.0, 0.9, 0.7),
    ),
}

GRASP_TARGET_FORCE_N: dict[GraspClass, float] = {
    grasp: posture.force_n for grasp, posture in GRASP_POSTURES.items()
}


def flatten(posture: Posture) -> np.ndarray:
    """Posture -> the 24-element target vector HandActuator slews toward."""
    values: list[float] = list(posture.wrist) + list(posture.thumb)
    for finger in (posture.index, posture.middle, posture.ring, posture.pinky):
        dip = finger.pip_flexion_deg * DIP_COUPLING_RATIO
        values.extend(
            [finger.mcp_flexion_deg, finger.mcp_abduction_deg, finger.pip_flexion_deg, dip]
        )
    return np.array(values, dtype=np.float64)


def to_joint_state_kwargs(vector: np.ndarray) -> dict:
    """Inverse of flatten(): a 24-element actuator vector -> structured
    kwargs for hand_state_pb2.JointState's nested message fields."""
    v = vector.tolist()
    kwargs: dict = {
        "wrist": {
            "flexion_deg": v[0],
            "gimbal_deg": v[1],
            "pronation_deg": v[2],
            "deviation_deg": v[3],
        },
        "thumb": {
            "cmc_rotation_deg": v[4],
            "cmc_flexion_deg": v[5],
            "mcp_flexion_deg": v[6],
            "ip_flexion_deg": v[7],
        },
    }
    for i, name in enumerate(FINGER_NAMES):
        base = 8 + i * 4
        kwargs[name] = {
            "mcp_flexion_deg": v[base],
            "mcp_abduction_deg": v[base + 1],
            "pip_flexion_deg": v[base + 2],
            "dip_flexion_deg": v[base + 3],
        }
    return kwargs
