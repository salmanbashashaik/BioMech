// In-browser MyoLink pipeline for the hosted demo (no Kafka/K8s backend).
//
// A TypeScript port of the real services, driven by `demo-model.json`, which
// training/src/training/export_browser_model.py writes from the *same*
// dataset generator, bandpass filter, LDA training code and hand postures the
// production stack uses:
//   signal-twin   -> EmgBank + Realism (band-limited sEMG, hum, wander, faults)
//   feature-service -> sliding 200/50 ms window + Hudgins features
//   decoder-service -> StandardScaler + LDA (softmax of decision function) + majority vote
//   hand-plant    -> first-order rate-limited actuators + telemetry model
// It emits the same WsMessage objects the api-gateway would, into the same
// store, so every panel and the 3D hand run unmodified.

import type {
  ActuatorTelemetry,
  FingerJointState,
  GraspClassName,
  JointStateMessage,
  WsMessage,
} from "../types/messages";

export interface DemoModel {
  model: {
    version: string;
    test_accuracy: number;
    classes: string[];
    scaler_mean: number[];
    scaler_scale: number[];
    coef: number[][];
    intercept: number[];
  };
  signal: {
    sample_rate_hz: number;
    window_ms: number;
    hop_ms: number;
    baseline_uv: number;
    max_active_uv: number;
    bandpass_sos: number[][];
    channel_weights: Record<string, number[]>;
  };
  decoder: { majority_vote_window: number };
  postures: Record<string, { target: number[]; force_n: number; finger_force_weights: number[] }>;
}

export interface DemoFaults {
  electrodeShiftEnabled: boolean;
  dropoutEnabled: boolean;
  fatigueEnabled: boolean;
}

const NUM_CHANNELS = 8;
const BATCH_MS = 20;
const ACTIVE_S = 3.0;
const REST_S = 2.0;
const RAMP_S = 0.15;
const GRASP_SEQUENCE = [
  "POWER_GRIP",
  "TRIPOD_PINCH",
  "POINT",
  "KEY_LATERAL",
  "OPEN",
  "PRECISION_PINCH",
  "HOOK",
  "SPHERICAL",
];

// signal-twin realism.py defaults, plus the fault magnitudes the UI's
// RobustnessPanel sends to the real signal-twin.
const HUM_HZ = 60;
const HUM_UV = 15;
const WANDER_UV = 20;
const WANDER_HZ = 0.3;
const SHIFT_MAGNITUDE = 0.3;
const SHIFT_PERIOD_S = 30;
const DROPOUT_PROBABILITY = 0.15;
const FATIGUE_RATE_PER_S = 0.01;

// hand-plant actuator.py / telemetry.py constants.
const ANGLE_TAU_S = 0.15;
const MAX_DEG_PER_S = 400;
const FORCE_TAU_S = 0.2;
const MAX_FORCE_PER_S = 150;
const FINGER_KT = 0.7;
const WRIST_KT = 4.0;
const IDLE_CURRENT_MA = 40;
const MOTOR_RESISTANCE_OHM = 2.2;
const FINGER_LEVER_ARM_M = 0.03;
const WRIST_LEVER_ARM_M = 0.08;
const DYNAMIC_TORQUE_GAIN = 0.002;
const AMBIENT_TEMP_C = 25;
const MAX_TEMP_C = 55;
const HEAT_TO_TEMP_SCALE = 8;
const COOLING_RATE_PER_S = 0.15;
const ACTUATORS: { name: NonNullable<ActuatorTelemetry["name"]>; start: number; force: number | null }[] = [
  { name: "wrist", start: 0, force: null },
  { name: "thumb", start: 4, force: 0 },
  { name: "index", start: 8, force: 1 },
  { name: "middle", start: 12, force: 2 },
  { name: "ring", start: 16, force: 3 },
  { name: "pinky", start: 20, force: 4 },
];

function gaussian(): number {
  // Box-Muller; 1 - random() avoids log(0).
  return Math.sqrt(-2 * Math.log(1 - Math.random())) * Math.cos(2 * Math.PI * Math.random());
}

/** Raised-cosine trial schedule, as in signal_twin.emg_model.TrialSchedule. */
function stateAt(t: number): { grasp: string; level: number } {
  const period = ACTIVE_S + REST_S;
  const n = Math.floor(t / period);
  const grasp = GRASP_SEQUENCE[n % GRASP_SEQUENCE.length];
  const local = t - n * period;
  if (local >= ACTIVE_S) return { grasp: "REST", level: 0 };
  if (local < RAMP_S) return { grasp, level: 0.5 - 0.5 * Math.cos((Math.PI * local) / RAMP_S) };
  if (local > ACTIVE_S - RAMP_S)
    return { grasp, level: 0.5 - 0.5 * Math.cos((Math.PI * (ACTIVE_S - local)) / RAMP_S) };
  return { grasp, level: 1 };
}

/** Hudgins features for one channel: [MAV, WL, ZC, SSC, RMS] (feature_service.hudgins). */
function hudgins(x: Float64Array): number[] {
  let mav = 0;
  let sq = 0;
  let wl = 0;
  let zc = 0;
  let ssc = 0;
  for (let i = 0; i < x.length; i++) {
    mav += Math.abs(x[i]);
    sq += x[i] * x[i];
    if (i > 0) {
      wl += Math.abs(x[i] - x[i - 1]);
      if (x[i - 1] * x[i] < 0 && Math.abs(x[i - 1] - x[i]) >= 1) zc++;
    }
    if (i > 0 && i < x.length - 1 && (x[i] - x[i - 1]) * (x[i] - x[i + 1]) >= 1) ssc++;
  }
  return [mav / x.length, wl, zc, ssc, Math.sqrt(sq / x.length)];
}

export class DemoPipeline {
  private readonly m: DemoModel;
  private readonly windowSamples: number;
  private readonly hopSamples: number;
  private readonly batchSamples: number;
  private readonly dt: number;

  private t = 0;
  private windowId = 0;
  faults: DemoFaults = { electrodeShiftEnabled: false, dropoutEnabled: false, fatigueEnabled: false };

  // signal-twin state
  private zi: Float64Array[]; // per channel: sections * 2
  private wander = new Float64Array(NUM_CHANNELS);
  private shiftGain = new Float64Array(NUM_CHANNELS).fill(1);
  private activeSeconds = 0;
  private humPhase = Array.from({ length: NUM_CHANNELS }, () => Math.random() * 2 * Math.PI);

  // feature-service state: ring buffer per channel
  private ring: Float64Array[];
  private writeIdx = 0;
  private filled = 0;
  private sinceHop = 0;

  // decoder-service state
  private votes: string[] = [];

  // hand-plant state
  private angles = new Float64Array(24);
  private prevAngles = new Float64Array(24);
  private gripForce = 0;
  private temps = ACTUATORS.map(() => AMBIENT_TEMP_C);
  private commanded = "REST";

  constructor(model: DemoModel) {
    this.m = model;
    const fs = model.signal.sample_rate_hz;
    this.dt = 1 / fs;
    this.windowSamples = Math.round((fs * model.signal.window_ms) / 1000);
    this.hopSamples = Math.round((fs * model.signal.hop_ms) / 1000);
    this.batchSamples = Math.round((fs * BATCH_MS) / 1000);
    this.zi = Array.from({ length: NUM_CHANNELS }, () => new Float64Array(model.signal.bandpass_sos.length * 2));
    this.ring = Array.from({ length: NUM_CHANNELS }, () => new Float64Array(this.windowSamples));
    this.angles.set(model.postures.REST.target);
    this.prevAngles.set(model.postures.REST.target);
  }

  get batchMs(): number {
    return BATCH_MS;
  }

  /** Advance one 20 ms acquisition batch; returns the messages the gateway would push. */
  step(): WsMessage[] {
    const { grasp, level } = stateAt(this.t);
    const t0 = this.t;
    this.t += this.batchSamples * this.dt;
    if (this.faults.fatigueEnabled && level > 0.1) this.activeSeconds += this.batchSamples * this.dt;

    const batch = this.generate(grasp, level, t0);
    // Packet dropout: the whole batch is lost before reaching feature-service.
    if (this.faults.dropoutEnabled && Math.random() < DROPOUT_PROBABILITY) return [];

    const out: WsMessage[] = [];
    for (let i = 0; i < this.batchSamples; i++) {
      for (let ch = 0; ch < NUM_CHANNELS; ch++) this.ring[ch][this.writeIdx] = batch[ch][i];
      this.writeIdx = (this.writeIdx + 1) % this.windowSamples;
      let emit = false;
      if (this.filled < this.windowSamples) {
        this.filled++;
        emit = this.filled === this.windowSamples;
      } else if (++this.sinceHop === this.hopSamples) {
        emit = true;
      }
      if (emit) {
        this.sinceHop = 0;
        out.push(...this.decodeWindow());
      }
    }
    return out;
  }

  private generate(grasp: string, level: number, t0: number): Float64Array[] {
    const sos = this.m.signal.bandpass_sos;
    const weights = this.m.signal.channel_weights[grasp];
    const n = this.batchSamples;
    const wanderStep = WANDER_UV * Math.sqrt(this.dt * WANDER_HZ);
    const fatigue = this.faults.fatigueEnabled ? Math.max(0.5, 1 - FATIGUE_RATE_PER_S * this.activeSeconds) : 1;

    return Array.from({ length: NUM_CHANNELS }, (_, ch) => {
      if (this.faults.electrodeShiftEnabled) {
        const drift = gaussian() * ((SHIFT_MAGNITUDE * this.dt) / SHIFT_PERIOD_S);
        this.shiftGain[ch] = Math.min(1 + SHIFT_MAGNITUDE, Math.max(1 - SHIFT_MAGNITUDE, this.shiftGain[ch] + drift));
      }
      const gain = this.faults.electrodeShiftEnabled ? this.shiftGain[ch] : 1;
      const scale = this.m.signal.baseline_uv + level * this.m.signal.max_active_uv * weights[ch];
      const zi = this.zi[ch];
      const y = new Float64Array(n);
      for (let i = 0; i < n; i++) {
        // Cascaded biquads, direct form II transposed (scipy.signal.sosfilt).
        let x = gaussian();
        for (let s = 0; s < sos.length; s++) {
          const [b0, b1, b2, , a1, a2] = sos[s];
          const out = b0 * x + zi[2 * s];
          zi[2 * s] = b1 * x - a1 * out + zi[2 * s + 1];
          zi[2 * s + 1] = b2 * x - a2 * out;
          x = out;
        }
        const t = t0 + i * this.dt;
        this.wander[ch] += gaussian() * wanderStep;
        const hum = HUM_UV * Math.sin(2 * Math.PI * HUM_HZ * t + this.humPhase[ch]);
        y[i] = (x * scale + hum + this.wander[ch]) * gain * fatigue;
      }
      return y;
    });
  }

  private decodeWindow(): WsMessage[] {
    const tStart = performance.now();
    const { model } = this.m;

    // feature-service: chronological window -> channel-major [mav, wl, zc, ssc, rms]
    const feats: number[] = [];
    for (let ch = 0; ch < NUM_CHANNELS; ch++) {
      const w = new Float64Array(this.windowSamples);
      for (let i = 0; i < this.windowSamples; i++) w[i] = this.ring[ch][(this.writeIdx + i) % this.windowSamples];
      feats.push(...hudgins(w));
    }
    const tFeat = performance.now();

    // decoder-service: standardize -> LDA decision function -> softmax == predict_proba
    const z = feats.map((v, j) => (v - model.scaler_mean[j]) / model.scaler_scale[j]);
    const logits = model.coef.map((row, k) => row.reduce((acc, c, j) => acc + c * z[j], model.intercept[k]));
    const maxLogit = Math.max(...logits);
    const exps = logits.map((l) => Math.exp(l - maxLogit));
    const sum = exps.reduce((a, b) => a + b, 0);
    const proba = exps.map((e) => e / sum);
    const raw = model.classes[proba.indexOf(Math.max(...proba))];

    this.votes.push(raw);
    if (this.votes.length > this.m.decoder.majority_vote_window) this.votes.shift();
    const counts = new Map<string, number>();
    for (const v of this.votes) counts.set(v, (counts.get(v) ?? 0) + 1);
    let smoothed = raw;
    let best = 0;
    for (const [cls, c] of counts) if (c > best) [smoothed, best] = [cls, c];
    const confidence = best / this.votes.length;
    const tInfer = performance.now();

    // 10-slot score vector indexed by GraspClass enum (slot 0 = UNSPECIFIED).
    const order = ["UNSPECIFIED", "REST", ...GRASP_SEQUENCE.slice(0, 4), "OPEN", "PRECISION_PINCH", "HOOK", "SPHERICAL"];
    const classScores = order.map((name) => {
      const k = model.classes.indexOf(name);
      return k < 0 ? 0 : proba[k];
    });

    this.windowId++;
    const featureLatencyMs = tFeat - tStart;
    const inferenceLatencyMs = tInfer - tFeat;
    const joint = this.plantStep(smoothed, this.hopSamples * this.dt, tStart);

    return [
      {
        type: "intent",
        data: {
          patientId: "demo-patient",
          windowId: String(this.windowId),
          graspClass: `GRASP_CLASS_${smoothed}` as GraspClassName,
          confidence,
          modelVersion: model.version,
          classScores,
          featureLatencyMs,
          inferenceLatencyMs,
        },
      },
      { type: "joint_state", data: joint },
    ];
  }

  private plantStep(grasp: string, dtS: number, tStart: number): JointStateMessage {
    const posture = this.m.postures[grasp] ?? this.m.postures.REST;
    this.commanded = grasp;
    const slew = (cur: number, target: number, tau: number, maxRate: number) => {
      const exp = (target - cur) * (1 - Math.exp(-dtS / tau));
      const lim = maxRate * dtS;
      return cur + Math.min(lim, Math.max(-lim, exp));
    };
    for (let j = 0; j < 24; j++) this.angles[j] = slew(this.angles[j], posture.target[j], ANGLE_TAU_S, MAX_DEG_PER_S);
    this.gripForce = slew(this.gripForce, posture.force_n, FORCE_TAU_S, MAX_FORCE_PER_S);

    const w = posture.finger_force_weights;
    const wSum = w.reduce((a, b) => a + b, 0) || 1;
    const fingerForces = w.map((x) => (this.gripForce * x) / wSum);
    const actuators: ActuatorTelemetry[] = ACTUATORS.map((a, idx) => {
      let dyn = 0;
      for (let j = a.start; j < a.start + 4; j++) dyn += Math.abs(this.angles[j] - this.prevAngles[j]) / dtS;
      const torque = (a.force === null ? this.gripForce * WRIST_LEVER_ARM_M : fingerForces[a.force] * FINGER_LEVER_ARM_M) + DYNAMIC_TORQUE_GAIN * dyn;
      const currentA = torque / (a.name === "wrist" ? WRIST_KT : FINGER_KT);
      const heat = currentA ** 2 * MOTOR_RESISTANCE_OHM * dtS * HEAT_TO_TEMP_SCALE;
      const cool = COOLING_RATE_PER_S * (this.temps[idx] - AMBIENT_TEMP_C) * dtS;
      this.temps[idx] = Math.min(MAX_TEMP_C, Math.max(AMBIENT_TEMP_C, this.temps[idx] + heat - cool));
      return { name: a.name, torqueNm: torque, currentMa: currentA * 1000 + IDLE_CURRENT_MA, temperatureC: this.temps[idx] };
    });
    this.prevAngles.set(this.angles);

    const v = this.angles;
    const finger = (b: number): FingerJointState => ({
      mcpFlexionDeg: v[b],
      mcpAbductionDeg: v[b + 1],
      pipFlexionDeg: v[b + 2],
      dipFlexionDeg: v[b + 3],
    });
    return {
      patientId: "demo-patient",
      commandedGrasp: `GRASP_CLASS_${this.commanded}` as GraspClassName,
      wrist: { flexionDeg: v[0], gimbalDeg: v[1], pronationDeg: v[2], deviationDeg: v[3] },
      thumb: { cmcRotationDeg: v[4], cmcFlexionDeg: v[5], mcpFlexionDeg: v[6], ipFlexionDeg: v[7] },
      index: finger(8),
      middle: finger(12),
      ring: finger(16),
      pinky: finger(20),
      gripForceN: this.gripForce,
      fingerForcesN: fingerForces,
      actuators,
      // Measured compute time of features + inference + plant update in this
      // tab (no network hops in the demo; the UI labels it accordingly).
      endToEndLatencyMs: performance.now() - tStart,
      windowId: String(this.windowId),
    };
  }
}
