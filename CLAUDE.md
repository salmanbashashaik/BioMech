# MyoLink — Myoelectric Prosthetic Hand Digital Twin

> A fully simulated, software-based digital twin of a myoelectric upper-limb
> prosthesis. Simulated surface-EMG signals from a residual forearm are decoded
> into grasp intent and used to drive a 3D bionic hand in real time, closing a
> human-in-the-loop control loop under a hard sub-200 ms latency budget.
>
> **This is a capstone learning vehicle.** The biomedical use case is real and
> faithful, but the primary goal is to master advanced Software & Data
> Engineering: containerization, Kubernetes orchestration, microservices,
> low-latency streaming pipelines, and real-time visualization.

---

## 1. Executive Summary

### 1.1 The Product
MyoLink simulates a **pattern-recognition-controlled myoelectric prosthetic
hand** — the class of device made by Ottobock, Össur, and Open Bionics. In a
real device, surface electrodes on the skin over the forearm muscles pick up the
electrical activity of muscle contractions (electromyography, EMG). Firmware
decodes the *intended* movement and commands the hand's actuators.

MyoLink reproduces this end-to-end **in software only**:

- A **patient/signal twin** generates physiologically plausible multi-channel
  sEMG for different intended grasps.
- A **decoder** performs the real biosignal pipeline — filtering, feature
  extraction, and machine-learning intent classification.
- A **hand plant** simulates actuator dynamics (finger flexion, grip force,
  proprioceptive feedback).
- A **frontend** renders a 3D hand moving in real time and exposes clinician
  controls (electrode gain, classifier retraining, latency telemetry).

### 1.2 Why This Is a Strong Engineering Project
The device imposes a **hard real-time constraint**: the full loop
(EMG sample → features → intent → actuator command → render) must complete in
**≤ 150–200 ms**, or the hand feels laggy and clinically unusable. This is a
genuine prosthetics design constraint (the "controller delay" tolerated by
users). That single requirement forces you to confront the core of modern data
engineering: **low-latency streaming, backpressure, windowed stream processing,
online inference, and horizontal scaling** — all with a crisp, measurable
success metric.

### 1.3 Learning Outcomes
By the end of the 10-day sprint you will have hands-on mastery of:
- **Containerization** — multi-service Docker builds, slim images, local Compose.
- **Orchestration** — Kubernetes Deployments, Services, HPA, health probes,
  config/secrets, running the whole system on a local cluster (kind/minikube).
- **Microservices & APIs** — gRPC/REST/WebSocket service boundaries, protobuf
  contracts, service discovery.
- **Streaming data pipelines** — a message bus (Kafka/Redpanda) carrying
  waveform-rate telemetry, stateful windowing, and consumer-group scaling.
- **Real-time ML serving** — an online classifier with sliding-window features.
- **Real-time visualization** — a WebSocket-driven 3D UI and live metrics.

---

## 2. Biomedical Engineering Principles

### 2.1 Electromyography (EMG)
When a motor neuron fires, the muscle fibers it innervates depolarize, producing
a **motor unit action potential (MUAP)**. Surface electrodes record the
superposition of many MUAPs as an interference pattern — the raw sEMG signal.

Key physiological/signal properties MyoLink must honor:
- **Bandwidth:** useful surface-EMG energy is ~**20–450 Hz**; we sample at
  **1000 Hz** (≥ Nyquist with margin).
- **Amplitude:** microvolt-to-millivolt scale; roughly zero-mean, and its
  *envelope* (RMS/variance) scales with contraction intensity.
- **Noise/artifacts:** 50/60 Hz mains hum, baseline wander, motion artifact, and
  **electrode shift** (signal changes when the socket moves) — the main reason
  robust decoding is hard.
- **Non-stationarity:** signal statistics drift with fatigue, sweat, and limb
  position ("the limb-position effect").

### 2.2 Myoelectric Control Paradigms
1. **Conventional (amplitude/threshold) control** — legacy: one muscle site
   opens the hand, an antagonist closes it. Only one degree of freedom, on/off.
2. **Pattern-recognition control** — the modern standard MyoLink implements:
   multiple electrodes feed features into a **classifier** that recognizes a
   *pattern* of activation corresponding to a discrete grasp (power grip, tripod
   pinch, point, key/lateral, rest/open). This unlocks many grasps from the same
   electrodes.

### 2.3 The Decoding Pipeline (the clinical core)
This is the exact sequence used in real prosthetic controllers:

1. **Windowing** — analyze overlapping windows (e.g., 200 ms window, 50 ms
   increment). Short enough for responsiveness, long enough for stable features.
2. **Conditioning** — bandpass filter (20–450 Hz), notch filter (50/60 Hz).
3. **Feature extraction** — classic **Hudgins time-domain feature set** per
   channel: Mean Absolute Value (MAV), Waveform Length (WL), Zero Crossings
   (ZC), Slope Sign Changes (SSC); optionally RMS and simple frequency features.
4. **Classification** — map the feature vector to one of N grasp classes.
   **Linear Discriminant Analysis (LDA)** is the field-standard baseline (fast,
   robust, cheap); a small 1D-CNN is the stretch goal.
5. **Post-processing** — majority-vote / velocity ramp smoothing to suppress
   spurious class flips before actuation.

### 2.4 The Control Loop & Latency Budget
MyoLink is a **closed loop with a human in it**. The user *intends* a grasp,
sees the hand respond, and corrects — so perceived latency directly governs
usability. Target end-to-end budget (**≤ 200 ms**):

| Stage | Budget |
|---|---|
| Window fill + acquisition jitter | ~100 ms (inherent to 200 ms window) |
| Bus transport + feature extraction | ≤ 25 ms |
| Inference | ≤ 15 ms |
| Post-processing + actuator command | ≤ 10 ms |
| Render to screen | ≤ 30 ms |

We instrument every stage and surface a live latency histogram — this
measurement discipline *is* the data-engineering lesson.

### 2.5 Actuator / Plant Model
The hand is modeled as a set of **first-order actuators** per digit: a commanded
grasp maps to target joint angles, and each joint slews toward its target with a
time constant and force limit (simulating motor dynamics and grip compliance).
A simple **proprioceptive feedback** channel (current joint angle + estimated
grip force) is streamed back, closing the loop and enabling future closed-loop
force control.

---

## 3. System Architecture

### 3.1 Service Topology
Six containerized services communicating over a message bus and typed APIs.

```mermaid
flowchart LR
    subgraph Edge["Simulated 'On-Body' Edge"]
        SIG[signal-twin\nsEMG generator]
    end

    subgraph Bus["Streaming Backbone"]
        K[(Kafka / Redpanda\ntopics)]
    end

    subgraph Core["Decode & Control Plane (K8s)"]
        FE[feature-service\nwindowing + Hudgins features]
        DEC[decoder-service\nLDA / CNN inference]
        PLANT[hand-plant\nactuator dynamics]
        GW[api-gateway\nWebSocket + REST]
    end

    subgraph Data["Storage & Analytics"]
        TS[(TimescaleDB\nsignals + events)]
        OBJ[(MinIO\nmodels + datasets)]
    end

    UI[web-ui\n3D hand + dashboards]

    SIG -->|raw.emg| K
    K --> FE
    FE -->|features| K
    K --> DEC
    DEC -->|intent| K
    K --> PLANT
    PLANT -->|joint.state| K
    K --> GW
    GW <-->|WebSocket| UI
    GW -->|REST: config, retrain| DEC
    FE --> TS
    DEC --> TS
    DEC <--> OBJ
    UI -->|control commands| GW
```

### 3.2 Services
| Service | Responsibility | Interfaces | Scaling |
|---|---|---|---|
| **signal-twin** | Generate N-channel sEMG for a scripted or user-selected intent; inject noise, electrode shift, fatigue | Produces `raw.emg` | 1 per virtual patient |
| **feature-service** | Consume raw EMG, maintain per-channel sliding windows, emit Hudgins feature vectors | Consumes `raw.emg`, produces `features` | HPA on lag |
| **decoder-service** | Load model from object store, classify feature vectors, post-process, expose retrain API | Consumes `features`, produces `intent`; REST for config/retrain | HPA on lag |
| **hand-plant** | Integrate actuator dynamics, produce joint state + grip force | Consumes `intent`, produces `joint.state` | 1 per hand |
| **api-gateway** | Bridge bus ↔ browser via WebSocket; serve REST config; auth | WebSocket + REST | HPA on connections |
| **web-ui** | 3D hand render, live EMG scope, latency dashboard, clinician controls | Talks to gateway | static/CDN |

### 3.3 Message Contracts (protobuf/Avro)
- `raw.emg`: `{ patient_id, seq, t_ns, channels: float[8], sample_rate }`
- `features`: `{ patient_id, window_id, t_ns, feats: float[32] }`
- `intent`: `{ patient_id, window_id, t_ns, grasp_class, confidence }`
- `joint.state`: `{ patient_id, t_ns, joint_angles: float[N], grip_force }`

Schemas are versioned in a **schema registry** so services evolve independently.

### 3.4 Kubernetes Layout
- **Namespace:** `myolink`.
- **Deployments** for every stateless service; **StatefulSets** for Kafka,
  TimescaleDB, MinIO (or use their operators/Helm charts).
- **Services**: ClusterIP internally; the gateway exposed via Ingress/port-forward.
- **HorizontalPodAutoscaler** on `feature-service` and `decoder-service`, keyed
  on **consumer-group lag** (custom metric) rather than CPU — the real streaming
  scaling lesson.
- **Probes**: liveness + readiness on every service (readiness gates on bus
  connectivity and model load).
- **Config/Secrets**: ConfigMaps for topic names, window params; Secrets for DB
  creds. **Local cluster:** `kind` or `minikube`; deploys via Helm or Kustomize.

### 3.5 Backpressure & Reliability
- Kafka absorbs waveform-rate bursts and decouples producer/consumer speeds.
- Consumers commit offsets after processing → at-least-once; window IDs make
  downstream steps idempotent.
- Bounded in-memory windows in feature-service prevent unbounded growth.
- A synthetic **fault-injection** switch (sensor dropout, electrode shift spike)
  demonstrates graceful degradation and drives the "robustness" dashboard.

---

## 4. Data Engineering Workflow

### 4.1 Generation — the Simulated Biological Data
The signal-twin is the source of truth. For each grasp class it synthesizes
sEMG that is statistically faithful without any real patient data:

1. **Activation template per class** — each grasp defines an expected activation
   level per channel (e.g., power grip → high flexor-group channels; point →
   selective extensor activation). Stored as a class × channel matrix.
2. **Signal model** — per channel, generate band-limited Gaussian noise shaped
   to the 20–450 Hz EMG spectrum, amplitude-modulated by the class activation
   plus a contraction envelope (ramp up / plateau / relax).
3. **Realism injectors** (toggleable): 50/60 Hz mains hum, baseline wander,
   motion-artifact transients, **electrode shift** (per-channel gain drift),
   and **fatigue** (spectral shift + amplitude change over time).
4. **Labeling** — every sample carries its ground-truth class → free, perfectly
   labeled training data. A "session generator" script produces balanced
   labeled datasets for offline model training.

> Optional stretch: seed templates from the public **Ninapro** sEMG dataset for
> added realism; the architecture is identical.

### 4.2 Ingestion
- signal-twin publishes to `raw.emg` at 1000 Hz/channel (batched, e.g., 10 ms
  packets to amortize overhead).
- Kafka/Redpanda is the ingestion buffer; partitioning by `patient_id` allows
  multiple virtual patients and parallel consumers.

### 4.3 Stream Processing
- **feature-service** maintains an overlapping window (200 ms / 50 ms hop) per
  channel, computes Hudgins features (MAV, WL, ZC, SSC + RMS), emits one feature
  vector per window to `features`. Stateful, keyed by patient.
- **decoder-service** consumes `features`, runs inference, applies majority-vote
  smoothing, emits `intent`.

### 4.4 Model Lifecycle
- **Offline training** (a Jupyter/CLI job): pull a labeled session dataset →
  extract features → train **LDA** (baseline) → evaluate (confusion matrix,
  per-class F1, decision latency) → serialize to **MinIO** with a version tag.
- **Online serving**: decoder-service loads the tagged model at startup;
  a `/retrain` REST call triggers a job and hot-swaps the model version.
- **Stretch**: 1D-CNN in PyTorch served via TorchServe/ONNX Runtime, compared
  head-to-head with LDA on accuracy vs. latency.

### 4.5 Storage & Analytics
- **TimescaleDB** (Postgres + time-series): downsampled EMG, feature vectors,
  intent events, and per-stage latency spans → powers dashboards and offline
  analysis.
- **MinIO** (S3-compatible): model artifacts and generated datasets.
- **Metrics**: Prometheus scrapes per-service latency/lag; Grafana (or the
  in-app dashboard) visualizes the end-to-end latency budget live.

### 4.6 Egress to the UI
- **api-gateway** subscribes to `intent` and `joint.state`, forwards over a
  **WebSocket** to the browser at render cadence (~30–60 Hz), decimating
  waveform data for the on-screen EMG scope.

---

## 5. Tech Stack & Libraries

### 5.1 Languages
- **Python 3.11** — signal-twin, feature-service, decoder-service, hand-plant,
  training jobs (best biosignal/ML ecosystem).
- **TypeScript** — web-ui.
- **(Optional) Go** — api-gateway if you want to learn a high-throughput
  WebSocket fan-out service; Python (FastAPI) is the simpler default.

### 5.2 Core Libraries
| Domain | Choice |
|---|---|
| DSP / features | `numpy`, `scipy.signal` |
| ML (baseline) | `scikit-learn` (LDA) |
| ML (stretch) | `pytorch`, `onnxruntime` |
| Kafka client | `confluent-kafka` (Python) |
| APIs | `FastAPI` + `uvicorn` (REST), `websockets`/FastAPI WS |
| Schemas | `protobuf` or Avro + a schema registry |
| DB access | `psycopg`/`asyncpg`, `sqlalchemy` |
| Frontend | `React` + `Vite`, `three.js` / `react-three-fiber` (3D hand), `uPlot`/`recharts` (EMG scope & latency) |
| Object store | `minio` client |

### 5.3 Infrastructure
| Concern | Tooling |
|---|---|
| Containers | Docker (multi-stage, slim base images) |
| Local multi-service | Docker Compose |
| Orchestration | Kubernetes via **kind** (or minikube) |
| Packaging/deploy | Helm **or** Kustomize |
| Message bus | **Redpanda** (Kafka API, lighter for local) or Kafka |
| Time-series DB | TimescaleDB |
| Object store | MinIO |
| Observability | Prometheus + Grafana |
| CI | GitHub Actions (lint, test, build images) |

### 5.4 Repository Layout
```
myolink/
├── CLAUDE.md
├── docker-compose.yml
├── proto/                    # message + API schemas
├── services/
│   ├── signal-twin/
│   ├── feature-service/
│   ├── decoder-service/
│   ├── hand-plant/
│   └── api-gateway/
├── web-ui/
├── training/                 # offline dataset gen + model training
├── deploy/
│   ├── helm/                 # or kustomize/
│   └── k8s/
├── observability/            # prometheus + grafana configs
└── scripts/                  # dev, load-test, fault-injection
```

---

## 6. 10-Day Sprint Schedule

Each day ends with a **runnable checkpoint**. Front-load the vertical slice so
you always have a working system to deepen, not a big-bang integration at the end.

### Day 1 — Foundations & Contracts
- Repo scaffold, monorepo layout, tooling (formatters, pre-commit, CI skeleton).
- Define all message/API schemas in `proto/`.
- Stand up Redpanda + TimescaleDB + MinIO via Docker Compose.
- **Checkpoint:** infra up; topics created; schemas compile.

### Day 2 — The Signal Twin (data generation)
- Implement per-class activation templates + EMG signal model.
- Add realism injectors (mains hum, baseline wander) behind flags.
- Publish `raw.emg` to Kafka; verify with a console consumer.
- **Checkpoint:** live, labeled 8-channel sEMG streaming to the bus.

### Day 3 — Feature Service (stream processing)
- Sliding-window (200/50 ms) stateful consumer; Hudgins features (MAV/WL/ZC/SSC).
- Emit `features`; persist a downsampled copy to TimescaleDB.
- **Checkpoint:** feature vectors flowing; verified against a Jupyter reference.

### Day 4 — Offline Training + Decoder (inference)
- `training/`: generate a labeled session, train **LDA**, evaluate (confusion
  matrix, F1), serialize to MinIO with a version tag.
- decoder-service loads the model, classifies `features` → `intent`, majority-vote smoothing.
- **Checkpoint:** end-to-end intent classification on the bus; report accuracy.

### Day 5 — Hand Plant + First Vertical Slice
- Actuator dynamics: intent → target joint angles → slewing integrator + grip force.
- Emit `joint.state`; wire a minimal api-gateway WebSocket passthrough.
- **Checkpoint:** **full pipeline works headless** (EMG → intent → joint state).

### Day 6 — Frontend: 3D Hand + Live Scopes
- React + react-three-fiber hand that animates from `joint.state`.
- Live EMG scope + intent/confidence readout via WebSocket.
- **Checkpoint:** **visible demo** — simulated flex drives the 3D hand in real time.

### Day 7 — Containerize & Local K8s
- Multi-stage Dockerfiles for all services; push to a local registry.
- Kubernetes manifests/Helm; deploy full stack to **kind**; probes + ConfigMaps/Secrets.
- **Checkpoint:** entire system running on Kubernetes, not just Compose.

### Day 8 — Observability, Latency Budget & Scaling
- Prometheus metrics: per-stage latency spans + consumer lag; Grafana dashboards.
- End-to-end latency histogram surfaced in the UI; verify ≤ 200 ms budget.
- **HPA on consumer lag** for feature/decoder services; load-test to trigger scale-out.
- **Checkpoint:** measured latency budget + autoscaling demonstrated.

### Day 9 — Robustness, Safety & Stretch
- Fault-injection: electrode shift, sensor dropout, fatigue drift → show graceful
  degradation and a robustness panel in the UI.
- `/retrain` endpoint with hot model-swap; (stretch) 1D-CNN vs. LDA comparison.
- **Checkpoint:** system degrades gracefully; retrain-on-the-fly works.

### Day 10 — Hardening, Docs & Demo
- CI green (lint/test/build); README + architecture diagram; one-command
  `kind` bring-up script.
- Record the demo GIF/video; write up results (accuracy, latency, scaling).
- **Checkpoint:** reproducible, documented, demo-ready capstone.

### Suggested cut lines (if behind)
- Drop the CNN (LDA is sufficient and field-standard).
- Use Kustomize/raw manifests instead of Helm.
- In-app latency panel instead of full Grafana.
- Single virtual patient instead of multi-patient partitioning.

---

## 7. Success Criteria
- [ ] Full loop runs on **Kubernetes** with all six services.
- [ ] Simulated EMG → 3D hand responds in real time in the browser.
- [ ] Measured **end-to-end latency ≤ 200 ms**, shown live.
- [ ] **≥ 90%** offline grasp-classification accuracy on generated data.
- [ ] **Autoscaling** on consumer lag demonstrably triggers under load.
- [ ] Graceful degradation under injected electrode shift / dropout.
- [ ] One-command reproducible bring-up + recorded demo.

---

## 8. Notes for Claude (working conventions)
- This is a **simulation**: no real patient data, no real medical device claims;
  all physiology is synthetic and clearly labeled as such.
- Keep services **independently deployable**; respect the schema contracts in
  `proto/` as the source of truth — change the schema before changing producers/consumers.
- Optimize for the **latency budget** as the north-star metric; instrument first,
  optimize second.
- Prefer the documented **cut lines** over skipping checkpoints — always keep a
  runnable system.
