import numpy as np
from training.dataset import generate_dataset
from training.export_browser_model import build_export
from training.train import train_lda


def test_browser_inference_matches_sklearn_predict_proba():
    """The web demo computes softmax(standardized x @ coef.T + intercept); it
    must reproduce the trained pipeline's predict_proba exactly."""
    export = build_export(trials_per_class=3, seed=5)
    m = export["model"]

    X, y, _ = generate_dataset(trials_per_class=3, seed=5)
    pipeline, _ = train_lda(X, y)

    z = (X - np.array(m["scaler_mean"])) / np.array(m["scaler_scale"])
    logits = z @ np.array(m["coef"]).T + np.array(m["intercept"])
    proba = np.exp(logits - logits.max(axis=1, keepdims=True))
    proba /= proba.sum(axis=1, keepdims=True)

    np.testing.assert_allclose(proba, pipeline.predict_proba(X), atol=1e-9)


def test_export_contains_everything_the_demo_reads():
    export = build_export(trials_per_class=2, seed=1)
    assert set(export) == {"model", "signal", "decoder", "postures"}
    assert len(export["signal"]["bandpass_sos"]) == 4  # 4th-order bandpass -> 4 sections
    assert all(len(p["target"]) == 24 for p in export["postures"].values())
