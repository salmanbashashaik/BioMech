// Mirrors proto/intent.proto and proto/hand_state.proto as decoded by
// api-gateway's decode.py (protobuf MessageToDict, camelCase, proto3 JSON
// semantics). proto3 omits scalar fields at their zero value entirely, so
// every numeric/enum field here is optional -- callers must default them
// (e.g. gripForceN ?? 0), not assume presence.

export type GraspClassName =
  | "GRASP_CLASS_UNSPECIFIED"
  | "GRASP_CLASS_REST"
  | "GRASP_CLASS_POWER_GRIP"
  | "GRASP_CLASS_TRIPOD_PINCH"
  | "GRASP_CLASS_POINT"
  | "GRASP_CLASS_KEY_LATERAL"
  | "GRASP_CLASS_OPEN";

export interface IntentMessage {
  patientId: string;
  windowId?: string; // int64 -> string in proto3 JSON
  tNs?: string;
  graspClass?: GraspClassName;
  confidence?: number;
  modelVersion?: string;
  classScores?: number[];
  featureLatencyMs?: number;
  inferenceLatencyMs?: number;
}

export interface JointStateMessage {
  patientId: string;
  tNs?: string;
  commandedGrasp?: GraspClassName;
  jointAnglesDeg?: number[]; // 10: thumb_mcp, thumb_ip, index_mcp, index_pip, middle_mcp, middle_pip, ring_mcp, ring_pip, pinky_mcp, pinky_pip
  gripForceN?: number;
  endToEndLatencyMs?: number;
  windowId?: string;
}

export type WsMessage =
  | { type: "intent"; data: IntentMessage }
  | { type: "joint_state"; data: JointStateMessage };

export const GRASP_LABELS: Record<GraspClassName, string> = {
  GRASP_CLASS_UNSPECIFIED: "—",
  GRASP_CLASS_REST: "Rest",
  GRASP_CLASS_POWER_GRIP: "Power Grip",
  GRASP_CLASS_TRIPOD_PINCH: "Tripod Pinch",
  GRASP_CLASS_POINT: "Point",
  GRASP_CLASS_KEY_LATERAL: "Key / Lateral",
  GRASP_CLASS_OPEN: "Open",
};
