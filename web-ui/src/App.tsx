import { useEffect } from "react";

import { ActuatorTelemetryPanel } from "./components/ActuatorTelemetryPanel";
import { ConnectionStatus } from "./components/ConnectionStatus";
import { Hand3D } from "./components/Hand3D";
import { IntentPanel } from "./components/IntentPanel";
import { JointAnglesPanel } from "./components/JointAnglesPanel";
import { LatencyPanel } from "./components/LatencyPanel";
import { RobustnessPanel } from "./components/RobustnessPanel";
import { connectDemoPipeline, IS_DEMO } from "./demo/connectDemo";
import { connectMyoLinkSocket } from "./ws/connect";

export function App() {
  useEffect(() => (IS_DEMO ? connectDemoPipeline() : connectMyoLinkSocket()), []);

  return (
    <main className="app">
      <header className="app-header">
        <h1>MyoLink</h1>
        <ConnectionStatus />
      </header>
      {IS_DEMO && (
        <div className="demo-banner">
          Live demo: the full pipeline (synthetic sEMG, Hudgins features, LDA decoder, actuator model)
          runs in your browser. Every signal is simulated; nothing here is patient data or a medical device.{" "}
          <a href="https://github.com/salmanbashashaik/BioMech">Source and the Kubernetes version</a>
        </div>
      )}
      <div className="app-body">
        <div className="hand-viewport">
          <Hand3D />
        </div>
        <aside className="sidebar">
          <IntentPanel />
          <LatencyPanel />
          <JointAnglesPanel />
          <ActuatorTelemetryPanel />
          <RobustnessPanel />
        </aside>
      </div>
    </main>
  );
}
