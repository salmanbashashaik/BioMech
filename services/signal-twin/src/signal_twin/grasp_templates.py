"""Per-grasp channel activation templates.

8 simulated electrodes over two functional muscle groups on the residual
forearm: channels 0-3 sit over flexor-group sites (deep/superficial finger
& wrist flexors), channels 4-7 over extensor-group sites (finger/wrist
extensors, brachioradialis). Each template gives the relative drive
(0-1, roughly a fraction of MVC) each channel receives for a given grasp.

These weights are illustrative -- shaped to be directionally correct
(flexor-dominant grips vs. extensor-dominant opening) rather than fitted
to real EMG recordings.
"""

from __future__ import annotations

from enum import IntEnum

NUM_CHANNELS = 8


class GraspClass(IntEnum):
    """Mirrors GraspClass in proto/intent.proto."""

    UNSPECIFIED = 0
    REST = 1
    POWER_GRIP = 2
    TRIPOD_PINCH = 3
    POINT = 4
    KEY_LATERAL = 5
    OPEN = 6
    PRECISION_PINCH = 7
    HOOK = 8
    SPHERICAL = 9


# channel order: [flex_deep, flex_superf, flex_ulnar, flex_radial,
#                 ext_ulnar, ext_digitorum, ext_radial, brachioradialis]
CHANNEL_WEIGHTS: dict[GraspClass, tuple[float, ...]] = {
    GraspClass.REST: (0.0,) * NUM_CHANNELS,
    GraspClass.POWER_GRIP: (0.95, 0.90, 0.80, 0.85, 0.30, 0.25, 0.20, 0.20),
    GraspClass.TRIPOD_PINCH: (0.60, 0.75, 0.50, 0.55, 0.35, 0.30, 0.25, 0.20),
    GraspClass.POINT: (0.20, 0.30, 0.15, 0.20, 0.70, 0.85, 0.40, 0.30),
    GraspClass.KEY_LATERAL: (0.80, 0.50, 0.70, 0.40, 0.40, 0.30, 0.35, 0.25),
    GraspClass.OPEN: (0.15, 0.10, 0.10, 0.10, 0.75, 0.80, 0.70, 0.60),
    # Finer motor control than tripod: lower overall amplitude, more
    # radial/deep-flexor selective (index+thumb precision, not a broad grip).
    GraspClass.PRECISION_PINCH: (0.55, 0.55, 0.35, 0.65, 0.30, 0.25, 0.20, 0.15),
    # Finger-flexor dominant like power grip, but thumb uninvolved -- less
    # radial engagement, more ulnar (ring/pinky-heavy hook shape).
    GraspClass.HOOK: (0.85, 0.90, 0.85, 0.40, 0.25, 0.20, 0.15, 0.15),
    # Broad, moderate multi-channel activation -- fingers spread and curl
    # in multiple directions rather than one dominant flexor/extensor axis.
    GraspClass.SPHERICAL: (0.55, 0.60, 0.55, 0.55, 0.40, 0.35, 0.35, 0.30),
}

MOVEMENT_CLASSES = tuple(
    c for c in GraspClass if c not in (GraspClass.UNSPECIFIED, GraspClass.REST)
)
