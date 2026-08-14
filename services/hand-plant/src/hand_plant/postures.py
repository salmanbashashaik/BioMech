"""Per-grasp target hand posture: joint flexion angles (degrees, 0 = fully
extended) and grip force (N). Illustrative postures shaped to be directionally
correct for each grasp, not fitted to a real hand's kinematics.

Joint order (10): thumb_mcp, thumb_ip, index_mcp, index_pip, middle_mcp,
middle_pip, ring_mcp, ring_pip, pinky_mcp, pinky_pip -- matches
proto/hand_state.proto's JointState.joint_angles_deg.
"""

from __future__ import annotations

from signal_twin.grasp_templates import (
    GraspClass,  # noqa: E402  (path set up by hand_plant/__init__.py)
)

NUM_JOINTS = 10

GRASP_POSTURES_DEG: dict[GraspClass, tuple[float, ...]] = {
    GraspClass.REST: (15, 10, 15, 10, 15, 10, 15, 10, 15, 10),
    GraspClass.OPEN: (5, 0, 5, 0, 5, 0, 5, 0, 5, 0),
    GraspClass.POWER_GRIP: (55, 60, 85, 100, 90, 105, 90, 105, 85, 100),
    GraspClass.TRIPOD_PINCH: (40, 45, 55, 60, 55, 60, 25, 30, 20, 25),
    GraspClass.POINT: (45, 50, 5, 5, 85, 95, 85, 95, 80, 90),
    GraspClass.KEY_LATERAL: (35, 40, 25, 30, 70, 80, 70, 80, 65, 75),
}

GRASP_TARGET_FORCE_N: dict[GraspClass, float] = {
    GraspClass.REST: 0.0,
    GraspClass.OPEN: 0.0,
    GraspClass.POWER_GRIP: 40.0,
    GraspClass.TRIPOD_PINCH: 15.0,
    GraspClass.POINT: 1.0,
    GraspClass.KEY_LATERAL: 12.0,
}
