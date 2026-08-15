import { useEffect } from "react";

import { ActuatorTelemetryPanel } from "./components/ActuatorTelemetryPanel";
import { ConnectionStatus } from "./components/ConnectionStatus";
import { Hand3D } from "./components/Hand3D";
import { IntentPanel } from "./components/IntentPanel";
import { JointAnglesPanel } from "./components/JointAnglesPanel";
import { LatencyPanel } from "./components/LatencyPanel";
import { RobustnessPanel } from "./components/RobustnessPanel";
import { connectMyoLinkSocket } from "./ws/connect";

export function App() {
  useEffect(() => connectMyoLinkSocket(), []);

  return (
    <main className="app">
      <header className="app-header">
        <h1>MyoLink</h1>
        <ConnectionStatus />
      </header>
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
