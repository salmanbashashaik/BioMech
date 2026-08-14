import type { WsMessage } from "../types/messages";
import { applyMessage, setStatus } from "./store";

const RECONNECT_DELAY_MS = 1500;

function wsUrl(): string {
  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  return `${proto}//${window.location.host}/ws`;
}

/** Opens the WebSocket and reconnects on close/error. Call once (e.g. from App's top-level effect). */
export function connectMyoLinkSocket(): () => void {
  let socket: WebSocket | null = null;
  let reconnectTimer: ReturnType<typeof setTimeout> | null = null;
  let stopped = false;

  function open(): void {
    if (stopped) return;
    setStatus("connecting");
    socket = new WebSocket(wsUrl());

    socket.onopen = () => setStatus("open");

    socket.onmessage = (event: MessageEvent<string>) => {
      try {
        const msg = JSON.parse(event.data) as WsMessage;
        applyMessage(msg);
      } catch {
        // Malformed frame -- drop it, the stream will self-correct on the next message.
      }
    };

    socket.onclose = () => {
      setStatus("closed");
      if (!stopped) reconnectTimer = setTimeout(open, RECONNECT_DELAY_MS);
    };

    socket.onerror = () => socket?.close();
  }

  open();

  return () => {
    stopped = true;
    if (reconnectTimer) clearTimeout(reconnectTimer);
    socket?.close();
  };
}
