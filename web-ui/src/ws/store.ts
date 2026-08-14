// External store (React 18/19's useSyncExternalStore pattern) holding the
// latest live state from api-gateway's WebSocket. Avoids prop drilling and
// extra state-management dependencies -- react-three-fiber's Hand3D and the
// dashboard panels each subscribe to just the slice they need.

import type { IntentMessage, JointStateMessage, WsMessage } from "../types/messages";

export type ConnectionStatus = "connecting" | "open" | "closed";

export interface LatencyPoint {
  t: number; // ms since page load, for chart x-axis
  endToEndMs: number;
}

export interface MyoLinkState {
  status: ConnectionStatus;
  intent: IntentMessage | null;
  jointState: JointStateMessage | null;
  latencyHistory: LatencyPoint[];
  messageCount: number;
}

const MAX_LATENCY_POINTS = 150;

let state: MyoLinkState = {
  status: "connecting",
  intent: null,
  jointState: null,
  latencyHistory: [],
  messageCount: 0,
};

const listeners = new Set<() => void>();

function setState(patch: Partial<MyoLinkState>): void {
  state = { ...state, ...patch };
  for (const listener of listeners) listener();
}

export function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function getSnapshot(): MyoLinkState {
  return state;
}

export function setStatus(status: ConnectionStatus): void {
  setState({ status });
}

export function applyMessage(msg: WsMessage): void {
  if (msg.type === "intent") {
    setState({ intent: msg.data, messageCount: state.messageCount + 1 });
    return;
  }

  const nextHistory = state.latencyHistory;
  if (msg.data.endToEndLatencyMs !== undefined) {
    const point: LatencyPoint = { t: performance.now(), endToEndMs: msg.data.endToEndLatencyMs };
    const trimmed = [...nextHistory, point].slice(-MAX_LATENCY_POINTS);
    setState({ jointState: msg.data, latencyHistory: trimmed, messageCount: state.messageCount + 1 });
  } else {
    setState({ jointState: msg.data, messageCount: state.messageCount + 1 });
  }
}
