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
        joint_angles_deg=[1.0] * 10,
        grip_force_n=5.0,
        end_to_end_latency_ms=12.3,
        window_id=7,
    )
    out = decode_message("joint.state", msg.SerializeToString())

    assert out["type"] == "joint_state"
    assert out["data"]["commandedGrasp"] == "GRASP_CLASS_OPEN"
    assert len(out["data"]["jointAnglesDeg"]) == 10
    assert out["data"]["gripForceN"] == 5.0
