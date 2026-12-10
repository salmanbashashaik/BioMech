"""Export the LDA decoder and simulation constants for the in-browser demo.

The hosted demo (web-ui, GitHub Pages) has no Kafka/MinIO/Kubernetes, so it
runs the pipeline client-side. To keep it faithful to the real system, this
script trains the decoder with the *same* dataset generator and `train_lda`
used by the production training job, and writes everything the browser needs
to a single JSON file:

- StandardScaler mean/scale and LDA coefficients/intercepts (inference is
  ``softmax(((x - mean) / scale) @ coef.T + intercept)``, which is exactly
  sklearn's ``LinearDiscriminantAnalysis.predict_proba`` for >2 classes),
- the signal-twin bandpass filter as second-order sections,
- channel templates, hand-plant postures, and window/hop/vote settings.

Usage:  python -m training.export_browser_model web-ui/public/demo-model.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy.signal import butter

from training.dataset import HOP_MS, SAMPLE_RATE_HZ, WINDOW_MS, generate_dataset
from training.train import train_lda

_REPO_ROOT = Path(__file__).resolve().parents[3]
for _path in [
    _REPO_ROOT / "services" / "signal-twin" / "src",
    _REPO_ROOT / "services" / "hand-plant" / "src",
]:
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from hand_plant.postures import GRASP_POSTURES, flatten  # noqa: E402
from signal_twin.emg_model import (  # noqa: E402
    BANDPASS_HIGH_HZ,
    BANDPASS_LOW_HZ,
    BASELINE_UV,
    MAX_ACTIVE_UV,
)
from signal_twin.grasp_templates import CHANNEL_WEIGHTS, GraspClass  # noqa: E402

MAJORITY_VOTE_WINDOW = 5  # decoder-service default (MAJORITY_VOTE_WINDOW)


def build_export(trials_per_class: int = 20, seed: int = 123) -> dict:
    X, y, meta = generate_dataset(trials_per_class=trials_per_class, seed=seed)
    pipeline, metrics = train_lda(X, y)
    scaler = pipeline.named_steps["scaler"]
    lda = pipeline.named_steps["lda"]

    sos = butter(
        4, [BANDPASS_LOW_HZ, BANDPASS_HIGH_HZ], btype="bandpass", fs=SAMPLE_RATE_HZ, output="sos"
    )

    return {
        "model": {
            "family": "lda",
            "version": f"lda-browser-seed{seed}",
            "test_accuracy": metrics["accuracy"],
            "n_train_windows": int(X.shape[0]),
            "classes": [GraspClass(int(c)).name for c in lda.classes_],
            "scaler_mean": scaler.mean_.tolist(),
            "scaler_scale": scaler.scale_.tolist(),
            "coef": lda.coef_.tolist(),
            "intercept": lda.intercept_.tolist(),
        },
        "signal": {
            "sample_rate_hz": SAMPLE_RATE_HZ,
            "window_ms": WINDOW_MS,
            "hop_ms": HOP_MS,
            "baseline_uv": BASELINE_UV,
            "max_active_uv": MAX_ACTIVE_UV,
            "bandpass_sos": sos.tolist(),
            "channel_weights": {g.name: list(w) for g, w in CHANNEL_WEIGHTS.items()},
        },
        "decoder": {"majority_vote_window": MAJORITY_VOTE_WINDOW},
        "postures": {
            g.name: {
                "target": flatten(p).tolist(),
                "force_n": p.force_n,
                "finger_force_weights": list(p.finger_force_weights),
            }
            for g, p in GRASP_POSTURES.items()
        },
    }


def main() -> None:
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "web-ui/public/demo-model.json")
    export = build_export()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(export, separators=(",", ":")))
    acc = export["model"]["test_accuracy"]
    print(f"wrote {out} ({out.stat().st_size / 1024:.1f} KiB), held-out accuracy {acc:.4f}")


if __name__ == "__main__":
    np.set_printoptions(precision=4)
    main()
