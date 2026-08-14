"""FastAPI app: bridges intent + joint.state from Kafka to browser WebSocket
clients. Day 5 scope is a minimal passthrough; REST config/retrain land
later (CLAUDE.md sec 3.2, Day 5-6, Day 9)."""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect

from api_gateway.config import Config
from api_gateway.kafka_bridge import KafkaBridge

log = logging.getLogger("api_gateway")

_clients: set[WebSocket] = set()


async def _broadcaster(queue: asyncio.Queue) -> None:
    while True:
        item = await queue.get()
        dead = []
        for ws in _clients:
            try:
                await ws.send_json(item)
            except Exception:
                dead.append(ws)
        for ws in dead:
            _clients.discard(ws)


def create_app(cfg: Config | None = None) -> FastAPI:
    cfg = cfg or Config()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        loop = asyncio.get_running_loop()
        queue: asyncio.Queue = asyncio.Queue()

        bridge = KafkaBridge(
            bootstrap_servers=cfg.kafka_bootstrap_servers,
            group_id=cfg.consumer_group_id,
            topics=[cfg.topic_intent, cfg.topic_joint_state],
        )
        bridge.start(loop, queue)
        broadcaster_task = asyncio.create_task(_broadcaster(queue))

        log.info(
            "api-gateway started, bridging topics=%s,%s", cfg.topic_intent, cfg.topic_joint_state
        )
        yield

        broadcaster_task.cancel()
        bridge.stop()

    app = FastAPI(title="MyoLink api-gateway", lifespan=lifespan)

    @app.get("/healthz")
    async def healthz() -> dict:
        return {"status": "ok", "connected_clients": len(_clients)}

    @app.websocket("/ws")
    async def ws_endpoint(websocket: WebSocket) -> None:
        await websocket.accept()
        _clients.add(websocket)
        log.info("client connected, total=%d", len(_clients))
        try:
            while True:
                # Clients don't need to send anything; this just detects disconnects.
                await websocket.receive_text()
        except WebSocketDisconnect:
            pass
        finally:
            _clients.discard(websocket)
            log.info("client disconnected, total=%d", len(_clients))

    return app


app = create_app()
