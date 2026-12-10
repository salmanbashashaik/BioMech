# MyoLink

**Real-time ML system for myoelectric prosthetic control**

**[▶ Live demo](https://salmanbashashaik.github.io/BioMech/)**: the full EMG → Hudgins features → LDA → actuator pipeline running in your browser (decoder weights exported from the same training code; ~93% live decoding accuracy). The Kubernetes/Redpanda version below is the full system.

MyoLink is a simulated digital twin for a myoelectric prosthetic hand. It closes an end-to-end **EMG → feature extraction → intent decoding → actuation** loop under a 200 ms latency budget, with streaming inference, fault injection, model retraining, and hot-swapping.

## System Architecture

```text
EMG Signal Twin
      ↓
   Redpanda
      ↓
Feature Service
      ↓
Decoder Service ─────→ MinIO Model Registry
      ↓                    ↑
 Hand Plant          Retraining Pipeline
      ↓
API Gateway / WebSocket
      ↓
   3D Web UI
```

## Engineering Highlights

- **Streaming inference:** Redpanda-backed event pipeline for live EMG samples and decoded control signals.
- **Feature service:** Online signal-processing and feature extraction separated from model inference.
- **Model lifecycle:** Training pipeline publishes decoder artifacts to MinIO; running decoder replicas detect and hot-swap newly trained models without a full service restart.
- **Scalable serving:** Kubernetes deployment with KEDA-based autoscaling for decoder replicas.
- **Fault injection:** Live controls simulate electrode shift, packet dropout, and fatigue to test robustness under distribution shift.
- **Observability:** Dedicated observability configuration for system-level monitoring.
- **Reproducibility:** Docker Compose for local development, Kubernetes manifests for deployment, CI, pre-commit checks, and a one-command Makefile workflow.

## Stack

| Layer | Technology |
| --- | --- |
| Streaming | Redpanda |
| Time-series storage | TimescaleDB |
| Model/artifact storage | MinIO |
| ML | Python, scikit-learn baseline decoder |
| Services | Python microservices, WebSocket API |
| Containers | Docker, Docker Compose |
| Orchestration | Kubernetes, KEDA |
| Frontend | Web-based 3D UI |
| Tooling | Make, GitHub Actions, pre-commit |

## Quick Start

```bash
cp .env.example .env
make up

docker compose run --rm training

docker compose up -d --build \
  signal-twin feature-service decoder-service hand-plant api-gateway
```

Start the web UI:

```bash
cd web-ui
npm install
npm run dev
```

Useful local endpoints:

- Web UI: `http://localhost:5173`
- API gateway health: `http://localhost:8080/healthz`
- Redpanda Console: `http://localhost:8090`
- MinIO Console: `http://localhost:9001`

## Kubernetes

A from-scratch local Kubernetes deployment is included:

```bash
make k8s-deploy
make k8s-ps
```

Deployment documentation, including autoscaling and fault-injection demos, is available in [`deploy/README.md`](./deploy/README.md).

## Repository Structure

```text
BioMech/
├── services/          # streaming, feature, decoder, plant, gateway services
├── training/          # model training and publication workflow
├── web-ui/            # interactive prosthetic-hand interface
├── deploy/            # Kubernetes deployment resources
├── observability/     # monitoring configuration
├── proto/             # shared service contracts
├── scripts/           # setup and utility scripts
├── docker-compose.yml
├── Makefile
└── pyproject.toml
```

## Reliability & Model Updates

The system is designed to test more than nominal inference. Runtime fault controls can introduce electrode shift, packet loss, and fatigue without restarting the stack. The retraining workflow can publish a new decoder artifact to MinIO, after which scaled decoder replicas detect and load the updated model.

This makes MyoLink an ML-systems project rather than a standalone prediction model: the focus is the full path from streaming sensor data to serving, model updates, resilience, and observable actuation.
