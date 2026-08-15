import { GRASP_LABELS, type GraspClassName } from "../types/messages";
import { useMyoLinkState } from "../ws/useMyoLinkState";

const GRASP_COLORS: Partial<Record<GraspClassName, string>> = {
  GRASP_CLASS_REST: "#6b7f8f",
  GRASP_CLASS_POWER_GRIP: "#e0764a",
  GRASP_CLASS_TRIPOD_PINCH: "#c9a84c",
  GRASP_CLASS_POINT: "#4ca6c9",
  GRASP_CLASS_KEY_LATERAL: "#8f6bd6",
  GRASP_CLASS_OPEN: "#5ec98f",
  GRASP_CLASS_PRECISION_PINCH: "#d68fc9",
  GRASP_CLASS_HOOK: "#c96b6b",
  GRASP_CLASS_SPHERICAL: "#6bc9b8",
};

export function IntentPanel() {
  const { intent } = useMyoLinkState();
  const grasp = intent?.graspClass ?? "GRASP_CLASS_UNSPECIFIED";
  const confidence = intent?.confidence ?? 0;
  const color = GRASP_COLORS[grasp] ?? "#556577";

  return (
    <div className="panel">
      <h2>Decoded Intent</h2>
      <div className="grasp-readout" style={{ borderColor: color }}>
        <span className="grasp-dot" style={{ background: color }} />
        <span className="grasp-label">{GRASP_LABELS[grasp]}</span>
      </div>
      <div className="confidence-bar-track">
        <div
          className="confidence-bar-fill"
          style={{ width: `${Math.round(confidence * 100)}%`, background: color }}
        />
      </div>
      <div className="metric-row">
        <span>Confidence</span>
        <span>{(confidence * 100).toFixed(0)}%</span>
      </div>
      <div className="metric-row">
        <span>Model</span>
        <span className="mono">{intent?.modelVersion ?? "—"}</span>
      </div>
      <div className="metric-row">
        <span>Feature latency</span>
        <span className="mono">{intent?.featureLatencyMs?.toFixed(1) ?? "—"} ms</span>
      </div>
      <div className="metric-row">
        <span>Inference latency</span>
        <span className="mono">{intent?.inferenceLatencyMs?.toFixed(2) ?? "—"} ms</span>
      </div>
    </div>
  );
}
