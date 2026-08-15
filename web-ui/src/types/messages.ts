// Mirrors proto/intent.proto and proto/hand_state.proto as decoded by
// api-gateway's decode.py (protobuf MessageToDict, camelCase, proto3 JSON
// semantics). proto3 omits scalar fields at their zero value entirely, so
// every numeric/enum field here is optional -- callers must default them
// (e.g. gripForceN ?? 0), not assume presence. This applies within nested
// message fields too (e.g. WristState.pronationDeg can be omitted even
// though `wrist` itself is always present -- hand-plant always sets the
// submessage explicitly, but proto3 still drops its own zero-valued
// scalars).

export type GraspClassName =
  | "GRASP_CLASS_UNSPECIFIED"
  | "GRASP_CLASS_REST"
  | "GRASP_CLASS_POWER_GRIP"
  | "GRASP_CLASS_TRIPOD_PINCH"
  | "GRASP_CLASS_POINT"
  | "GRASP_CLASS_KEY_LATERAL"
  | "GRASP_CLASS_OPEN"
  | "GRASP_CLASS_PRECISION_PINCH"
  | "GRASP_CLASS_HOOK"
  | "GRASP_CLASS_SPHERICAL";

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

// 4-DoF finger: MCP flexion + abduction, PIP flexion, DIP flexion. DIP is
// synergistically coupled to PIP by hand-plant (not independently
// commanded) but transmitted explicitly -- see hand_plant/postures.py.
export interface FingerJointState {
  mcpFlexionDeg?: number;
  mcpAbductionDeg?: number;
  pipFlexionDeg?: number;
  dipFlexionDeg?: number;
}

// 4-DoF thumb subsystem: CMC rotation (circumduction, enables true
// opposition), CMC flexion, MCP flexion, IP flexion.
export interface ThumbJointState {
  cmcRotationDeg?: number;
  cmcFlexionDeg?: number;
  mcpFlexionDeg?: number;
  ipFlexionDeg?: number;
}

// 4-DoF wrist: flexion/extension, a second gimbal-tilt axis on the flexion
// complex (rotates about an axis offset 45deg from the primary flexion
// axis -- a real second DoF, not a redundant repeat of flexion; exceeds a
// human wrist's 3 anatomical DoF), pronation/supination, radial/ulnar
// deviation.
export interface WristJointState {
  flexionDeg?: number;
  gimbalDeg?: number;
  pronationDeg?: number;
  deviationDeg?: number;
}

// Simulated per-actuator telemetry (one per digit + wrist -- tendon-coupled
// multi-joint actuation per digit, not one motor per individual joint).
// Illustrative formula model, not fitted to real hardware -- see
// hand_plant/telemetry.py.
export interface ActuatorTelemetry {
  name?: "wrist" | "thumb" | "index" | "middle" | "ring" | "pinky";
  currentMa?: number;
  temperatureC?: number;
  torqueNm?: number;
}

export interface JointStateMessage {
  patientId: string;
  tNs?: string;
  commandedGrasp?: GraspClassName;
  wrist?: WristJointState;
  thumb?: ThumbJointState;
  index?: FingerJointState;
  middle?: FingerJointState;
  ring?: FingerJointState;
  pinky?: FingerJointState;
  gripForceN?: number;
  fingerForcesN?: number[]; // [thumb, index, middle, ring, pinky]
  actuators?: ActuatorTelemetry[]; // 6 entries: wrist + 5 digits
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
  GRASP_CLASS_PRECISION_PINCH: "Precision Pinch",
  GRASP_CLASS_HOOK: "Hook",
  GRASP_CLASS_SPHERICAL: "Spherical",
};
