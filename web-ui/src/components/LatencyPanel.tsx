import { Area, AreaChart, ReferenceLine, ResponsiveContainer, YAxis } from "recharts";

import { IS_DEMO } from "../demo/connectDemo";
import { useMyoLinkState } from "../ws/useMyoLinkState";

const BUDGET_MS = 200;

export function LatencyPanel() {
  const { latencyHistory, jointState } = useMyoLinkState();
  const latest = latencyHistory.at(-1)?.endToEndMs;

  return (
    <div className="panel">
      <h2>Pipeline Latency</h2>
      <div className="metric-row">
        <span>{IS_DEMO ? "Decode compute (in-browser)" : "End-to-end (measured)"}</span>
        <span className="mono">{latest !== undefined ? `${latest.toFixed(1)} ms` : "—"}</span>
      </div>
      <div className="metric-row">
        <span>Budget</span>
        <span className="mono">{BUDGET_MS} ms</span>
      </div>
      <div style={{ width: "100%", height: 90, marginTop: 8 }}>
        <ResponsiveContainer>
          <AreaChart data={latencyHistory} margin={{ top: 4, right: 4, bottom: 0, left: 4 }}>
            <YAxis domain={[0, BUDGET_MS]} hide />
            <ReferenceLine y={BUDGET_MS} stroke="#e0764a" strokeDasharray="4 4" />
            <Area
              type="monotone"
              dataKey="endToEndMs"
              stroke="#4ca6c9"
              fill="#4ca6c9"
              fillOpacity={0.25}
              isAnimationActive={false}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
      <div className="metric-row" style={{ marginTop: 8 }}>
        <span>Grip force</span>
        <span className="mono">{(jointState?.gripForceN ?? 0).toFixed(1)} N</span>
      </div>
    </div>
  );
}
