import { IS_DEMO } from "../demo/connectDemo";
import { useMyoLinkState } from "../ws/useMyoLinkState";

const STATUS_COLOR: Record<string, string> = {
  connecting: "#c9a84c",
  open: "#5ec98f",
  closed: "#d9534f",
};

const STATUS_TEXT: Record<string, string> = {
  connecting: "Connecting…",
  open: "Live",
  closed: "Disconnected — retrying",
};

export function ConnectionStatus() {
  const { status, messageCount } = useMyoLinkState();

  return (
    <div className="connection-status">
      <span className="status-dot" style={{ background: STATUS_COLOR[status] }} />
      <span>{IS_DEMO && status === "open" ? "Live (in-browser simulation)" : STATUS_TEXT[status]}</span>
      <span className="mono muted">· {messageCount} msgs</span>
    </div>
  );
}
