import { applyMessage, setStatus } from "../ws/store";
import { DemoPipeline, type DemoFaults, type DemoModel } from "./simulator";

/** True when built for the static hosted demo (VITE_DEMO=1), which has no backend. */
export const IS_DEMO = import.meta.env.VITE_DEMO === "1";

let pipeline: DemoPipeline | null = null;
let modelAccuracy: number | null = null;

export function setDemoFaults(faults: DemoFaults): void {
  if (pipeline) pipeline.faults = { ...faults };
}

export function demoModelAccuracy(): number | null {
  return modelAccuracy;
}

/** Runs the in-browser pipeline in real time and feeds the same store the WebSocket would. */
export function connectDemoPipeline(): () => void {
  let timer: ReturnType<typeof setInterval> | null = null;
  let stopped = false;
  setStatus("connecting");

  fetch(`${import.meta.env.BASE_URL}demo-model.json`)
    .then((r) => r.json() as Promise<DemoModel>)
    .then((model) => {
      if (stopped) return;
      modelAccuracy = model.model.test_accuracy;
      pipeline = new DemoPipeline(model);
      setStatus("open");
      // Catch up on wall-clock time so the simulation stays real-time even when
      // the tab throttles timers (busy WebGL, background tab); cap the backlog
      // so a long-hidden tab doesn't replay minutes of signal at once.
      let simulatedMs = 0;
      const startMs = performance.now();
      timer = setInterval(() => {
        if (!pipeline) return;
        const dueMs = performance.now() - startMs;
        if (dueMs - simulatedMs > 1000) simulatedMs = dueMs - 1000;
        while (simulatedMs + pipeline.batchMs <= dueMs) {
          for (const msg of pipeline.step()) applyMessage(msg);
          simulatedMs += pipeline.batchMs;
        }
      }, pipeline.batchMs);
    })
    .catch(() => setStatus("closed"));

  return () => {
    stopped = true;
    if (timer) clearInterval(timer);
  };
}
