import httpx
from api_gateway.app import create_app
from api_gateway.config import Config
from fastapi.testclient import TestClient


def _cfg() -> Config:
    return Config(
        kafka_bootstrap_servers="unused:9092",
        signal_twin_control_host_template="{patient_id}.signal-twin.test:8001",
        decoder_control_host="decoder-service.test:8001",
    )


def _client_app(handler):
    transport = httpx.MockTransport(handler)
    http_client = httpx.AsyncClient(transport=transport)
    return create_app(cfg=_cfg(), http_client=http_client)


def test_fault_injection_proxies_to_patient_specific_signal_twin_host():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["body"] = request.read()
        return httpx.Response(200, json={"electrodeShiftEnabled": True})

    app = _client_app(handler)
    with TestClient(app) as client:
        resp = client.post(
            "/api/control/fault-injection",
            json={"patientId": "signal-twin-0", "electrodeShiftEnabled": True},
        )

    assert resp.status_code == 200
    assert resp.json() == {"electrodeShiftEnabled": True}
    assert seen["url"] == "http://signal-twin-0.signal-twin.test:8001/control/fault-injection"


def test_fault_injection_requires_patient_id():
    app = _client_app(lambda request: httpx.Response(200, json={}))
    with TestClient(app) as client:
        resp = client.post("/api/control/fault-injection", json={"electrodeShiftEnabled": True})

    assert resp.status_code == 400


def test_fault_injection_propagates_upstream_error_status():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"error": "boom"})

    app = _client_app(handler)
    with TestClient(app) as client:
        resp = client.post("/api/control/fault-injection", json={"patientId": "signal-twin-0"})

    assert resp.status_code == 500


def test_retrain_proxies_to_decoder_control_host():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        return httpx.Response(200, json={"status": "done", "modelVersion": "lda-2"})

    app = _client_app(handler)
    with TestClient(app) as client:
        resp = client.post("/api/control/retrain", json={})

    assert resp.status_code == 200
    assert resp.json()["modelVersion"] == "lda-2"
    assert seen["url"] == "http://decoder-service.test:8001/control/retrain"
