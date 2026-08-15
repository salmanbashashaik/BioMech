import type { FingerJointState } from "../types/messages";
import { useMyoLinkState } from "../ws/useMyoLinkState";

function fmt(v: number | undefined): string {
  return v !== undefined ? v.toFixed(1) : "—";
}

function FingerRow({ label, joints }: { label: string; joints?: FingerJointState }) {
  return (
    <div className="angle-row">
      <span className="angle-row-label">{label}</span>
      <span className="mono">MCP {fmt(joints?.mcpFlexionDeg)}°</span>
      <span className="mono">ABD {fmt(joints?.mcpAbductionDeg)}°</span>
      <span className="mono">PIP {fmt(joints?.pipFlexionDeg)}°</span>
      <span className="mono">DIP {fmt(joints?.dipFlexionDeg)}°</span>
    </div>
  );
}

/** Live 24-DoF joint angle matrix -- wrist + thumb + 4 fingers, each row
 * showing that digit's own joint set (fingers and thumb have different
 * DoF, so this isn't a uniform grid, just a compact per-digit readout). */
export function JointAnglesPanel() {
  const { jointState } = useMyoLinkState();
  const wrist = jointState?.wrist;
  const thumb = jointState?.thumb;

  return (
    <div className="panel">
      <h2>Joint Angles</h2>
      <div className="angle-row">
        <span className="angle-row-label">Wrist</span>
        <span className="mono">FLEX {fmt(wrist?.flexionDeg)}°</span>
        <span className="mono">GIMB {fmt(wrist?.gimbalDeg)}°</span>
        <span className="mono">PRO {fmt(wrist?.pronationDeg)}°</span>
        <span className="mono">DEV {fmt(wrist?.deviationDeg)}°</span>
      </div>
      <div className="angle-row">
        <span className="angle-row-label">Thumb</span>
        <span className="mono">CMC-R {fmt(thumb?.cmcRotationDeg)}°</span>
        <span className="mono">CMC-F {fmt(thumb?.cmcFlexionDeg)}°</span>
        <span className="mono">MCP {fmt(thumb?.mcpFlexionDeg)}°</span>
        <span className="mono">IP {fmt(thumb?.ipFlexionDeg)}°</span>
      </div>
      <FingerRow label="Index" joints={jointState?.index} />
      <FingerRow label="Middle" joints={jointState?.middle} />
      <FingerRow label="Ring" joints={jointState?.ring} />
      <FingerRow label="Pinky" joints={jointState?.pinky} />
    </div>
  );
}
