"""REST proxy from the browser-facing gateway to the control ports on
signal-twin and decoder-service (CLAUDE.md sec 3.2: "GW -> REST: config,
retrain -> DEC"; Day 9 fault-injection extends the same pattern to
signal-twin). Kept as pure functions over an injected httpx.AsyncClient so
tests can swap in an httpx.MockTransport instead of hitting a live cluster.
"""

from __future__ import annotations

import httpx

from api_gateway.config import Config


class ControlProxyError(Exception):
    """Raised when the upstream control endpoint returns a non-2xx response."""

    def __init__(self, status_code: int, detail: object) -> None:
        super().__init__(f"upstream returned {status_code}: {detail}")
        self.status_code = status_code
        self.detail = detail


async def _post(client: httpx.AsyncClient, url: str, body: dict, timeout: float) -> dict:
    resp = await client.post(url, json=body, timeout=timeout)
    if resp.status_code >= 400:
        raise ControlProxyError(resp.status_code, resp.json())
    return resp.json()


async def proxy_fault_injection(
    client: httpx.AsyncClient, cfg: Config, patient_id: str, body: dict
) -> dict:
    host = cfg.signal_twin_control_host_template.format(patient_id=patient_id)
    return await _post(client, f"http://{host}/control/fault-injection", body, timeout=5.0)


async def proxy_retrain(client: httpx.AsyncClient, cfg: Config, body: dict) -> dict:
    # Longer timeout: retrain runs a real (if small) dataset-generation +
    # LDA fit synchronously on decoder-service before responding.
    return await _post(
        client, f"http://{cfg.decoder_control_host}/control/retrain", body, timeout=30.0
    )
