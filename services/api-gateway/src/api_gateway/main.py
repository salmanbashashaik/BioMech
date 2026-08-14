"""api-gateway entrypoint: runs the FastAPI app under uvicorn."""

from __future__ import annotations

import logging
import sys

import uvicorn

from api_gateway.app import create_app
from api_gateway.config import Config

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def main() -> None:
    cfg = Config()
    app = create_app(cfg)
    uvicorn.run(app, host="0.0.0.0", port=cfg.http_port, log_level="info")  # noqa: S104 -- container-internal bind, exposed via compose/K8s Service


if __name__ == "__main__":
    sys.exit(main())
