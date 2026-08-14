# deploy

Kubernetes manifests for running the full MyoLink stack on a local `kind`
cluster. Went with plain Kustomize (`k8s/base/`) over Helm — one of
CLAUDE.md §6's documented cut lines, and there's no templating need at this
scale (one environment, no value overlays yet).

## Quickstart

```bash
make k8s-deploy   # kind create cluster, install KEDA, build 6 images, load them, kubectl apply -k
make k8s-ps       # kubectl -n myolink get pods,jobs
```

This is genuinely one command from nothing: `k8s-cluster` (the first step of
`k8s-deploy`) also installs the KEDA operator's CRDs/RBAC that
`keda-scaledobjects.yaml` depends on and waits for it to be ready before
`k8s-apply` runs. KEDA isn't a kind/kubeadm addon -- it's a separate
operator -- so without this, `kubectl apply -k` on a genuinely fresh
cluster fails with `no matches for kind "ScaledObject"` (found the hard
way: KEDA had been installed manually in an earlier session and was never
captured anywhere, so `make k8s-deploy` silently depended on that
leftover state until the cluster was rebuilt from scratch to verify it).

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
- `k8s/base/signal-twin.yaml` — a **StatefulSet**, not a Deployment: each replica's pod ordinal is injected as `POD_NAME` via the Downward API, and `signal_twin.config` derives a distinct `patient_id` and RNG seed from it. Scaling replicas therefore simulates genuinely distinct patients (distinct Kafka partition keys), not duplicate copies of the same one — needed for the autoscaling demo below to mean anything.
- `k8s/base/feature-service.yaml` ... `api-gateway.yaml` — the app Deployments, each with liveness/readiness probes against `/healthz` (a minimal stdlib HTTP server added to each Kafka-only service specifically for this; api-gateway already had one via FastAPI) and `/metrics` (Prometheus)
- `k8s/base/prometheus.yaml`, `grafana.yaml` — see `observability/README.md`
- `k8s/base/keda-scaledobjects.yaml` — KEDA `ScaledObject`s for `feature-service` and `decoder-service`, scaling directly on Kafka consumer-group lag (not CPU/memory, and not routed through Prometheus — KEDA's kafka scaler queries the broker directly)

## Autoscaling demo

```bash
kubectl -n myolink scale statefulset signal-twin --replicas=5   # simulate 5 patients
kubectl -n myolink get hpa -w                                    # watch TARGETS climb and REPLICAS scale 1 -> 4
kubectl -n myolink scale statefulset signal-twin --replicas=1   # back to baseline; scale-down follows after the 60s cooldown
```

Verified during Day 8: both `feature-service` and `decoder-service` scaled 1 → 4 replicas within ~30s of 5 simulated patients coming online, and `kubectl exec ... rpk group describe feature-service` confirmed Kafka's consumer-group protocol had genuinely rebalanced partitions across the new replicas (4 distinct member IDs, each owning different `raw.emg` partitions) — not just cosmetic pod count growth.

## Fault-injection & retrain demo (Day 9)

`signal-twin` and `decoder-service` each run a second REST server on
port 8001 (independent of the `/healthz`/`/metrics` probe port), and
`api-gateway` proxies to it under `/api/control/*` — the UI's Robustness
panel drives this, or hit it directly:

```bash
kubectl -n myolink port-forward svc/api-gateway 8080:8080

# toggle electrode shift + dropout on for the running patient
curl -s -X POST localhost:8080/api/control/fault-injection \
  -H 'Content-Type: application/json' \
  -d '{"patientId":"signal-twin-0","electrodeShiftEnabled":true,"electrodeShiftMagnitude":0.3,"dropoutEnabled":true,"dropoutProbability":0.15}'

# retrain the LDA baseline and hot-swap it -- no restart, ~1s
curl -s -X POST localhost:8080/api/control/retrain
```

`signal-twin` is a headless StatefulSet, so `api-gateway` resolves
`{patientId}.signal-twin.myolink.svc.cluster.local:8001` per request
(`SIGNAL_TWIN_CONTROL_HOST_TEMPLATE` in `configmap.yaml`) — the fault
lands on the correct patient's pod even with multiple replicas.
`decoder-service` didn't have a Service at all before this (Kafka was its
only interface); `decoder-service.yaml` now also defines one exposing
port 8001, since `/retrain` needs to be reachable. Because
`decoder-service` is KEDA-scaled, retrain runs on whichever replica
`decoder-service:8001` happens to route to; every replica independently
polls MinIO's `latest.json` (`model_watcher.py`) and hot-swaps itself
within a few seconds, so scaling doesn't break the hot-swap.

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
- `timescaledb-init.sql`, `prometheus.yml`, `datasource.yml`,
  `dashboards.yml`, `latency.json` in this directory are all **generated
  copies** of their real source (`scripts/sql/`, `observability/`) —
  kustomize's file sandbox forbids referencing paths outside the
  kustomization root, so `make k8s-apply` copies each in first. All
  gitignored.
- **KEDA's ScaledObject needs the fully-qualified Kafka DNS name.**
  `bootstrapServers: redpanda:9092` resolves fine from inside the
  `myolink` namespace but not from KEDA's own `keda` namespace, where the
  operator that actually evaluates the trigger runs — it needs
  `redpanda.myolink.svc.cluster.local:9092`. Cost a few minutes of
  `KEDAScalerFailed` events (`dial tcp: lookup redpanda ... no such host`)
  before the fix was obvious.
