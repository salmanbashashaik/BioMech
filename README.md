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

Day 8 of the 10-day sprint: Prometheus + Grafana for the pipeline latency
budget, and KEDA autoscaling `feature-service`/`decoder-service` directly
on Kafka consumer-group lag — verified scaling 1 → 4 replicas under a
simulated 5-patient load, with Kafka's consumer-group protocol confirmed
to have genuinely rebalanced partitions across the new replicas. See
CLAUDE.md §6 for the day-by-day plan and checkpoints, and
[deploy/README.md](./deploy/README.md) for how to reproduce the
autoscaling demo.
