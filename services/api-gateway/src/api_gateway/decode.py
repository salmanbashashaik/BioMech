"""Pure decode helpers: Kafka message bytes -> JSON-serializable dict.

Kept separate from the Kafka/websocket plumbing so the mapping is testable
without a live broker.
"""

from __future__ import annotations

from google.protobuf.json_format import MessageToDict
from myolink_pb import hand_state_pb2, intent_pb2

_DECODERS = {
    "intent": ("intent", intent_pb2.Intent),
    "joint.state": ("joint_state", hand_state_pb2.JointState),
}


def decode_message(topic: str, value: bytes) -> dict:
    """Returns {"type": <ws message type>, "data": {...}} for a raw Kafka message value."""
    ws_type, message_cls = _DECODERS[topic]
    msg = message_cls()
    msg.ParseFromString(value)
    data = MessageToDict(msg)  # default camelCase field names, natural for the JS/TS frontend
    return {"type": ws_type, "data": data}
