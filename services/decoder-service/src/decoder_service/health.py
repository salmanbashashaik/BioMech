"""Minimal readiness/liveness endpoint for services with no other HTTP
surface. Returns 200 once `mark_ready()` has been called (Kafka
producer/consumer constructed), 503 before that -- used for both probes
since this is a single-purpose worker, not a request-serving service."""

from __future__ import annotations

import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

_ready = threading.Event()


def mark_ready() -> None:
    _ready.set()


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:  # noqa: A002 -- stdlib signature
        pass  # silence per-request access logs

    def do_GET(self) -> None:
        if self.path != "/healthz":
            self.send_response(404)
            self.end_headers()
            return
        status = 200 if _ready.is_set() else 503
        body = b'{"ready": %s}' % (b"true" if _ready.is_set() else b"false")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def start_health_server(port: int = 8000) -> None:
    server = HTTPServer(("0.0.0.0", port), _Handler)  # noqa: S104 -- container-internal
    threading.Thread(target=server.serve_forever, daemon=True, name="health-server").start()
