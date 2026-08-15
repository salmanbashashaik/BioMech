from api_gateway.decode import decode_message
from myolink_pb import hand_state_pb2, intent_pb2


def test_decode_intent_maps_enum_to_string_name():
    msg = intent_pb2.Intent(
        patient_id="p1",
        window_id=42,
        t_ns=123,
        grasp_class=intent_pb2.GRASP_CLASS_POWER_GRIP,
        confidence=0.9,
        model_version="lda-1",
        class_scores=[0.0, 0.1, 0.9],
    )
    out = decode_message("intent", msg.SerializeToString())

    assert out["type"] == "intent"
    assert out["data"]["patientId"] == "p1"
    assert out["data"]["windowId"] == "42"  # int64 -> string in proto3 JSON mapping
    assert out["data"]["graspClass"] == "GRASP_CLASS_POWER_GRIP"
    assert out["data"]["confidence"] == 0.9


def test_decode_joint_state():
    msg = hand_state_pb2.JointState(
        patient_id="p1",
        t_ns=456,
        commanded_grasp=intent_pb2.GRASP_CLASS_OPEN,
        wrist=hand_state_pb2.WristState(
            flexion_deg=1.0, gimbal_deg=1.5, pronation_deg=2.0, deviation_deg=3.0
        ),
        thumb=hand_state_pb2.ThumbState(
            cmc_rotation_deg=4.0, cmc_flexion_deg=5.0, mcp_flexion_deg=6.0, ip_flexion_deg=7.0
        ),
        index=hand_state_pb2.FingerState(
            mcp_flexion_deg=8.0, mcp_abduction_deg=1.0, pip_flexion_deg=9.0, dip_flexion_deg=6.0
        ),
        middle=hand_state_pb2.FingerState(mcp_flexion_deg=10.0),
        ring=hand_state_pb2.FingerState(mcp_flexion_deg=11.0),
        pinky=hand_state_pb2.FingerState(mcp_flexion_deg=12.0),
        grip_force_n=5.0,
        finger_forces_n=[1.0, 2.0, 3.0, 4.0, 5.0],
        actuators=[
            hand_state_pb2.ActuatorTelemetry(
                name="index", current_ma=120.0, temperature_c=32.0, torque_nm=0.2
            ),
        ],
        end_to_end_latency_ms=12.3,
        window_id=7,
    )
    out = decode_message("joint.state", msg.SerializeToString())

    assert out["type"] == "joint_state"
    assert out["data"]["commandedGrasp"] == "GRASP_CLASS_OPEN"
    assert out["data"]["gripForceN"] == 5.0
    assert out["data"]["wrist"] == {
        "flexionDeg": 1.0,
        "gimbalDeg": 1.5,
        "pronationDeg": 2.0,
        "deviationDeg": 3.0,
    }
    assert out["data"]["thumb"]["cmcRotationDeg"] == 4.0
    assert out["data"]["index"]["dipFlexionDeg"] == 6.0
    assert out["data"]["fingerForcesN"] == [1.0, 2.0, 3.0, 4.0, 5.0]
    assert out["data"]["actuators"][0]["name"] == "index"
    assert out["data"]["actuators"][0]["currentMa"] == 120.0
