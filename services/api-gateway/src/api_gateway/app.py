"""FastAPI app: bridges intent + joint.state from Kafka to browser WebSocket
clients. Day 5 scope is a minimal passthrough; REST config/retrain land
later (CLAUDE.md sec 3.2, Day 5-6, Day 9)."""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect

from api_gateway.config import Config
from api_gateway.control_proxy import ControlProxyError, proxy_fault_injection, proxy_retrain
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


def create_app(cfg: Config | None = None, http_client: httpx.AsyncClient | None = None) -> FastAPI:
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

        app.state.http_client = http_client or httpx.AsyncClient()

        log.info(
            "api-gateway started, bridging topics=%s,%s", cfg.topic_intent, cfg.topic_joint_state
        )
        yield

        broadcaster_task.cancel()
        bridge.stop()
        if http_client is None:
            await app.state.http_client.aclose()

    app = FastAPI(title="MyoLink api-gateway", lifespan=lifespan)

    @app.get("/healthz")
    async def healthz() -> dict:
        return {"status": "ok", "connected_clients": len(_clients)}

    @app.post("/api/control/fault-injection")
    async def fault_injection(body: dict) -> dict:
        patient_id = body.get("patientId")
        if not patient_id:
            raise HTTPException(400, "patientId is required")
        try:
            return await proxy_fault_injection(app.state.http_client, cfg, patient_id, body)
        except ControlProxyError as exc:
            raise HTTPException(exc.status_code, exc.detail) from exc
        except httpx.HTTPError as exc:
            raise HTTPException(502, f"signal-twin control endpoint unreachable: {exc}") from exc

    @app.post("/api/control/retrain")
    async def retrain(body: dict | None = None) -> dict:
        try:
            return await proxy_retrain(app.state.http_client, cfg, body or {})
        except ControlProxyError as exc:
            raise HTTPException(exc.status_code, exc.detail) from exc
        except httpx.HTTPError as exc:
            raise HTTPException(
                502, f"decoder-service control endpoint unreachable: {exc}"
            ) from exc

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
