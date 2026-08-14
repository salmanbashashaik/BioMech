"""Live fault-injection control surface (CLAUDE.md sec 9, Day 9 robustness
demo). Runs on a dedicated port, independent of health.py's probe/scrape
surface, so control-plane traffic can't affect liveness/readiness.

Mutates the RealismInjector's RealismConfig dataclass *in place* under a
lock -- the main loop reads injector.config.<field> fresh every batch
(see realism.py), so an update here takes effect on the next batch with no
restart or signaling required.
"""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from signal_twin.realism import RealismConfig

# FaultInjectionConfig fields (proto/control.proto) this endpoint accepts,
# mapped to their RealismConfig attribute of the same meaning.
_FAULT_FIELDS = {
    "electrodeShiftEnabled": "electrode_shift_enabled",
    "electrodeShiftMagnitude": "electrode_shift_magnitude",
    "dropoutEnabled": "dropout_enabled",
    "dropoutProbability": "dropout_probability",
    "fatigueEnabled": "fatigue_enabled",
}


def apply_fault_injection_update(config: RealismConfig, body: dict, lock: threading.Lock) -> None:
    """Merges only the FaultInjectionConfig fields present in `body` into `config`."""
    with lock:
        for json_key, attr in _FAULT_FIELDS.items():
            if json_key in body:
                setattr(config, attr, body[json_key])


def fault_injection_snapshot(config: RealismConfig, lock: threading.Lock) -> dict:
    with lock:
        return {json_key: getattr(config, attr) for json_key, attr in _FAULT_FIELDS.items()}


def _make_handler(config: RealismConfig, lock: threading.Lock) -> type[BaseHTTPRequestHandler]:
    class _Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args) -> None:  # noqa: A002 -- stdlib signature
            pass

        def _write_json(self, status: int, payload: dict) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            if self.path == "/control/fault-injection":
                self._write_json(200, fault_injection_snapshot(config, lock))
            else:
                self.send_response(404)
                self.end_headers()

        def do_POST(self) -> None:
            if self.path != "/control/fault-injection":
                self.send_response(404)
                self.end_headers()
                return

            length = int(self.headers.get("Content-Length", 0))
            raw = self.rfile.read(length) if length else b"{}"
            try:
                body = json.loads(raw)
            except json.JSONDecodeError:
                self._write_json(400, {"error": "invalid JSON body"})
                return

            apply_fault_injection_update(config, body, lock)
            self._write_json(200, fault_injection_snapshot(config, lock))

    return _Handler


def start_control_server(port: int, config: RealismConfig, lock: threading.Lock) -> None:
    server = HTTPServer(("0.0.0.0", port), _make_handler(config, lock))  # noqa: S104
    threading.Thread(target=server.serve_forever, daemon=True, name="control-server").start()
