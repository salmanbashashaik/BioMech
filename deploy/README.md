# deploy

Kubernetes manifests for running the full MyoLink stack on a local `kind`
cluster. Went with plain Kustomize (`k8s/base/`) over Helm — one of
CLAUDE.md §6's documented cut lines, and there's no templating need at this
scale (one environment, no value overlays yet).

## Quickstart

```bash
make k8s-deploy   # kind create cluster, build 6 images, load them, kubectl apply -k
make k8s-ps       # kubectl -n myolink get pods,jobs
```

Then reach the UI:

```bash
kubectl -n myolink port-forward svc/api-gateway 8080:8080
cd web-ui && npm run dev   # proxies /ws, /api to :8080
```

Tear down: `make k8s-down` (deletes the kind cluster).

## What's here

- `k8s/base/namespace.yaml`, `configmap.yaml`, `secret.yaml` — shared config/creds (dev-only values, see the comment in `secret.yaml`)
- `k8s/base/redpanda.yaml`, `timescaledb.yaml`, `minio.yaml` — infra, each a single-replica Deployment + Service with `emptyDir` storage (not a StatefulSet + PVC — data doesn't survive a pod restart, an accepted simplification for a local demo cluster)
- `k8s/base/topic-init-job.yaml`, `minio-init-job.yaml`, `training-job.yaml` — one-shot Jobs (topics, buckets, the LDA model) that retry via `backoffLimit` until their dependency is up
- `k8s/base/signal-twin.yaml` ... `api-gateway.yaml` — the five app Deployments, each with liveness/readiness probes against `/healthz` (a minimal stdlib HTTP server added to each Kafka-only service specifically for this; api-gateway already had one via FastAPI)

## Known rough edges

- **Startup ordering isn't fully declarative.** Unlike Compose's
  `depends_on: condition: service_completed_successfully`, plain Kustomize
  manifests have no "wait for this Job to finish" primitive. The app
  Deployments start immediately alongside the init Jobs and simply
  crash-loop until their dependency (a topic, a bucket, a trained model)
  exists — Kubernetes' restart-with-backoff is doing the waiting. This
  worked, but bit once during Day 7: signal-twin auto-created `raw.emg`
  with Redpanda's default partition count before `topic-init` could set 6,
  because nothing blocked signal-twin from starting first. Fixed by
  scaling the producers to 0, deleting the topics, and letting
  `topic-init` recreate them cleanly. A real fix would use an initContainer
  that polls the Kubernetes API for the Job's completion status.
- `timescaledb-init.sql` in this directory is a **generated copy** of
  `scripts/sql/init_timescale.sql` (kustomize's file sandbox forbids
  referencing paths outside the kustomization root) — `make k8s-apply`
  regenerates it; it's gitignored.
