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

Day 10 — all 7 success criteria in CLAUDE.md §7 checked off. On top of
Day 9's fault-injection control plane (electrode shift, packet dropout,
fatigue — toggled from the UI's Robustness panel, applied live with no
restart) and `/retrain` hot-swap (every decoder-service replica picks up
a newly trained model within seconds via a MinIO-poll watcher, verified
under KEDA-scaled replicas): `make k8s-deploy` is now a genuinely
from-scratch one-command bring-up (it was quietly depending on a manually
installed KEDA operator until this was caught by tearing the cluster down
and rebuilding it), CI is green end-to-end (verified with the exact
per-service `requirements.txt` + Python 3.11 CI uses, not just the shared
dev environment — which caught one pre-existing float32-precision test
bug along the way), and the demo has been recorded live against the real
kind cluster. See CLAUDE.md §6 for the day-by-day plan and checkpoints,
§7 for the success-criteria checklist, and
[deploy/README.md](./deploy/README.md) for how to reproduce the
autoscaling and fault-injection demos.
