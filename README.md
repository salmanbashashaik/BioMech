# MyoLink

Simulated myoelectric prosthetic hand — a digital twin closing an EMG →
intent-decoding → actuation loop under a 200 ms latency budget. See
[CLAUDE.md](./CLAUDE.md) for the full architecture, data engineering
workflow, and 10-day sprint plan.

## Quickstart

```bash
cp .env.example .env                       # local dev secrets, not committed
make up                                    # Redpanda + TimescaleDB + MinIO, topics + buckets created
docker compose run --rm training           # train the LDA baseline, publish it to MinIO
docker compose up -d --build \
  signal-twin feature-service decoder-service hand-plant api-gateway
```

Then, for the live 3D UI:

```bash
cd web-ui && npm install && npm run dev    # -> http://localhost:5173 (proxies /ws, /api to :8080)
```

Redpanda Console: http://localhost:8090
MinIO Console: http://localhost:9001 (login: values from `.env`)
api-gateway: http://localhost:8080/healthz

Or run the whole thing on Kubernetes instead — see [deploy/README.md](./deploy/README.md):

```bash
make k8s-deploy && make k8s-ps
```

## Repository layout

See CLAUDE.md §5.4. Each `services/*` directory has its own README
describing its role and current implementation status.

## Status

Day 7 of the 10-day sprint: the full stack (8 Deployments, 3 init Jobs)
runs on a local `kind` cluster with liveness/readiness probes, alongside
the Compose-based dev workflow. See CLAUDE.md §6 for the day-by-day plan
and checkpoints.
