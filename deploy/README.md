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
