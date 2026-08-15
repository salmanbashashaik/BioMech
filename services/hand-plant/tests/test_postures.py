from hand_plant.postures import (
    DIP_COUPLING_RATIO,
    FINGER_NAMES,
    GRASP_POSTURES,
    GRASP_TARGET_FORCE_N,
    NUM_JOINTS,
    flatten,
    to_joint_state_kwargs,
)
from signal_twin.grasp_templates import GraspClass


def test_every_non_unspecified_grasp_has_a_posture():
    expected = {g for g in GraspClass if g != GraspClass.UNSPECIFIED}
    assert set(GRASP_POSTURES) == expected
    assert set(GRASP_TARGET_FORCE_N) == expected


def test_flatten_produces_24_element_vector():
    vector = flatten(GRASP_POSTURES[GraspClass.POWER_GRIP])
    assert vector.shape == (NUM_JOINTS,)


def test_flatten_applies_dip_coupling_ratio():
    posture = GRASP_POSTURES[GraspClass.POWER_GRIP]
    vector = flatten(posture)
    # index finger occupies vector[8:12] = [mcp_flex, mcp_abd, pip_flex, dip_flex]
    assert vector[11] == vector[10] * DIP_COUPLING_RATIO
    assert vector[10] == posture.index.pip_flexion_deg


def test_flatten_unflatten_round_trip():
    posture = GRASP_POSTURES[GraspClass.SPHERICAL]
    vector = flatten(posture)
    kwargs = to_joint_state_kwargs(vector)

    assert kwargs["wrist"] == {
        "flexion_deg": posture.wrist[0],
        "gimbal_deg": posture.wrist[1],
        "pronation_deg": posture.wrist[2],
        "deviation_deg": posture.wrist[3],
    }
    assert kwargs["thumb"]["cmc_rotation_deg"] == posture.thumb[0]
    for name, finger in zip(
        FINGER_NAMES, (posture.index, posture.middle, posture.ring, posture.pinky), strict=True
    ):
        assert kwargs[name]["mcp_flexion_deg"] == finger.mcp_flexion_deg
        assert kwargs[name]["mcp_abduction_deg"] == finger.mcp_abduction_deg
        assert kwargs[name]["pip_flexion_deg"] == finger.pip_flexion_deg
        assert kwargs[name]["dip_flexion_deg"] == finger.pip_flexion_deg * DIP_COUPLING_RATIO


def test_hook_grip_extends_mcp_while_flexing_pip():
    """The Cutkosky-taxonomy feature that distinguishes a hook from a power
    grip: MCP stays near-extended while PIP flexes hard."""
    hook = GRASP_POSTURES[GraspClass.HOOK]
    power = GRASP_POSTURES[GraspClass.POWER_GRIP]
    assert hook.index.mcp_flexion_deg < power.index.mcp_flexion_deg
    assert hook.index.pip_flexion_deg > 80.0


def test_spherical_grasp_is_the_only_one_with_meaningful_abduction_spread():
    spherical = GRASP_POSTURES[GraspClass.SPHERICAL]
    others = [p for g, p in GRASP_POSTURES.items() if g != GraspClass.SPHERICAL]
    spherical_spread = abs(spherical.index.mcp_abduction_deg) + abs(
        spherical.pinky.mcp_abduction_deg
    )
    assert all(
        spherical_spread >= abs(p.index.mcp_abduction_deg) + abs(p.pinky.mcp_abduction_deg)
        for p in others
    )
