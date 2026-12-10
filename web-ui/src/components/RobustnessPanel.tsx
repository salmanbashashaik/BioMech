import { useState } from "react";

import { IS_DEMO, demoModelAccuracy, setDemoFaults } from "../demo/connectDemo";
import { useMyoLinkState } from "../ws/useMyoLinkState";

// Demo-visible magnitudes -- fixed here rather than exposed as sliders so
// toggling a fault always produces an obvious, repeatable effect on
// decoded confidence (CLAUDE.md Day 9 robustness demo).
const ELECTRODE_SHIFT_MAGNITUDE = 0.3;
const DROPOUT_PROBABILITY = 0.15;

interface FaultState {
  electrodeShiftEnabled: boolean;
  dropoutEnabled: boolean;
  fatigueEnabled: boolean;
}

const FAULT_LABELS: Record<keyof FaultState, string> = {
  electrodeShiftEnabled: "Electrode Shift",
  dropoutEnabled: "Packet Dropout",
  fatigueEnabled: "Fatigue Drift",
};

type RetrainStatus =
  | { kind: "idle" }
  | { kind: "running" }
  | { kind: "done"; modelVersion: string; accuracy: number }
  | { kind: "error"; message: string };

export function RobustnessPanel() {
  const { intent } = useMyoLinkState();
  const patientId = intent?.patientId;

  const [faults, setFaults] = useState<FaultState>({
    electrodeShiftEnabled: false,
    dropoutEnabled: false,
    fatigueEnabled: false,
  });
  const [applyError, setApplyError] = useState<string | null>(null);
  const [retrain, setRetrain] = useState<RetrainStatus>({ kind: "idle" });

  async function toggleFault(key: keyof FaultState) {
    if (!patientId) return;
    const next = { ...faults, [key]: !faults[key] };
    setFaults(next);
    setApplyError(null);

    if (IS_DEMO) {
      setDemoFaults(next);
      return;
    }

    try {
      const resp = await fetch("/api/control/fault-injection", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          patientId,
          electrodeShiftEnabled: next.electrodeShiftEnabled,
          electrodeShiftMagnitude: ELECTRODE_SHIFT_MAGNITUDE,
          dropoutEnabled: next.dropoutEnabled,
          dropoutProbability: DROPOUT_PROBABILITY,
          fatigueEnabled: next.fatigueEnabled,
        }),
      });
      if (!resp.ok) {
        setApplyError(`apply failed (${resp.status})`);
        setFaults(faults); // revert optimistic toggle
      }
    } catch {
      setApplyError("signal-twin unreachable");
      setFaults(faults);
    }
  }

  async function retrainNow() {
    if (IS_DEMO) {
      setRetrain({ kind: "error", message: "retraining runs in the full stack (MinIO + decoder-service)" });
      return;
    }
    setRetrain({ kind: "running" });
    try {
      const resp = await fetch("/api/control/retrain", { method: "POST" });
      const data = await resp.json();
      if (!resp.ok) {
        setRetrain({ kind: "error", message: data.error ?? `failed (${resp.status})` });
        return;
      }
      setRetrain({ kind: "done", modelVersion: data.modelVersion, accuracy: data.accuracy });
    } catch {
      setRetrain({ kind: "error", message: "decoder-service unreachable" });
    }
  }

  return (
    <div className="panel">
      <h2>Robustness</h2>

      {(Object.keys(FAULT_LABELS) as (keyof FaultState)[]).map((key) => (
        <button
          key={key}
          className={`toggle-row ${faults[key] ? "toggle-row-on" : ""}`}
          disabled={!patientId}
          onClick={() => toggleFault(key)}
        >
          <span>{FAULT_LABELS[key]}</span>
          <span className={`toggle-pill ${faults[key] ? "toggle-pill-on" : ""}`}>
            {faults[key] ? "ON" : "OFF"}
          </span>
        </button>
      ))}
      {!patientId && <div className="metric-row muted-note">Waiting for live patient…</div>}
      {applyError && <div className="metric-row status-error">{applyError}</div>}

      <div className="panel-divider" />

      {IS_DEMO && demoModelAccuracy() !== null && (
        <div className="metric-row">
          <span>Held-out accuracy</span>
          <span className="mono">{((demoModelAccuracy() ?? 0) * 100).toFixed(1)}%</span>
        </div>
      )}
      <div className="metric-row">
        <span>Active model</span>
        <span className="mono">{intent?.modelVersion ?? "—"}</span>
      </div>
      <button className="btn" onClick={retrainNow} disabled={retrain.kind === "running"}>
        {retrain.kind === "running" ? "Retraining…" : "Retrain now"}
      </button>
      {retrain.kind === "done" && (
        <div className="metric-row status-success">
          new: {retrain.modelVersion} ({(retrain.accuracy * 100).toFixed(1)}%)
        </div>
      )}
      {retrain.kind === "error" && <div className="metric-row status-error">{retrain.message}</div>}
    </div>
  );
}
