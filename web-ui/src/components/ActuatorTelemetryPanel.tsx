import { useMyoLinkState } from "../ws/useMyoLinkState";

const ACTUATOR_LABELS: Record<string, string> = {
  wrist: "Wrist",
  thumb: "Thumb",
  index: "Index",
  middle: "Middle",
  ring: "Ring",
  pinky: "Pinky",
};

const FINGER_FORCE_LABELS = ["Thumb", "Index", "Middle", "Ring", "Pinky"];

/** Simulated actuator diagnostics -- per-actuator motor current/temperature
 * and per-finger contact force, from hand_plant/telemetry.py's illustrative
 * formula model (not real hardware telemetry). */
export function ActuatorTelemetryPanel() {
  const { jointState } = useMyoLinkState();
  const actuators = jointState?.actuators ?? [];
  const fingerForces = jointState?.fingerForcesN ?? [];

  return (
    <div className="panel">
      <h2>Actuator Telemetry</h2>
      {actuators.length === 0 && <div className="metric-row muted-note">No telemetry yet…</div>}
      {actuators.map((a) => (
        <div className="metric-row" key={a.name}>
          <span>{ACTUATOR_LABELS[a.name ?? ""] ?? a.name ?? "—"}</span>
          <span className="mono">
            {(a.currentMa ?? 0).toFixed(0)} mA · {(a.temperatureC ?? 25).toFixed(1)}°C
          </span>
        </div>
      ))}
      <div className="panel-divider" />
      {FINGER_FORCE_LABELS.map((label, i) => (
        <div className="metric-row" key={label}>
          <span>{label} force</span>
          <span className="mono">{(fingerForces[i] ?? 0).toFixed(1)} N</span>
        </div>
      ))}
    </div>
  );
}
