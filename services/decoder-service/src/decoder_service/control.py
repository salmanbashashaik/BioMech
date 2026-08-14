"""REST control surface for decoder-service: current model info + on-demand
retrain (CLAUDE.md sec 4.4, Day 9). Runs on a dedicated port, independent
of health.py's probe/scrape surface.

/control/retrain runs synchronously (a few seconds) in the HTTP handler's
own thread -- it does not touch the Kafka consumer loop, which runs on the
main thread and keeps reading from `holder` throughout."""

from __future__ import annotations

import json
import logging
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from decoder_service.model_holder import ModelHolder
from decoder_service.retrain import run_retrain

log = logging.getLogger(__name__)


def _make_handler(
    holder: ModelHolder, model_family: str, default_trials_per_class: int
) -> type[BaseHTTPRequestHandler]:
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
            if self.path == "/control/model":
                _, metadata, model_version = holder.current
                self._write_json(
                    200,
                    {
                        "modelVersion": model_version,
                        "modelFamily": model_family,
                        "accuracy": metadata.get("metrics", {}).get("accuracy"),
                    },
                )
            else:
                self.send_response(404)
                self.end_headers()

        def do_POST(self) -> None:
            if self.path != "/control/retrain":
                self.send_response(404)
                self.end_headers()
                return

            length = int(self.headers.get("Content-Length", 0))
            raw = self.rfile.read(length) if length else b"{}"
            try:
                body = json.loads(raw)
            except json.JSONDecodeError:
                self._write_json(400, {"status": "failed", "error": "invalid JSON body"})
                return

            family = body.get("modelFamily", model_family)
            trials_per_class = body.get("trialsPerClass", default_trials_per_class)

            try:
                pipeline, metadata, model_version = run_retrain(family, trials_per_class)
            except Exception as exc:  # noqa: BLE001 -- demo-triggered job boundary, must not crash the server
                log.exception("retrain failed")
                self._write_json(500, {"status": "failed", "error": str(exc)})
                return

            holder.swap(pipeline, metadata, model_version)
            self._write_json(
                200,
                {
                    "status": "done",
                    "modelVersion": model_version,
                    "accuracy": metadata["metrics"]["accuracy"],
                },
            )

    return _Handler


def start_control_server(
    port: int, holder: ModelHolder, model_family: str, default_trials_per_class: int
) -> None:
    server = HTTPServer(  # noqa: S104 -- container-internal
        ("0.0.0.0", port), _make_handler(holder, model_family, default_trials_per_class)
    )
    threading.Thread(target=server.serve_forever, daemon=True, name="control-server").start()
