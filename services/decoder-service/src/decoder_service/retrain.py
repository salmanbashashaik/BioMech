"""Synchronous retrain pipeline for the /control/retrain endpoint
(CLAUDE.md sec 4.4, Day 9). Reuses training/'s dataset generation + LDA
fit + MinIO upload verbatim -- there is no separate "retrain-time" model
code to drift out of sync with the offline training job.

Dependencies are injected (not imported at call time) so tests can stub
out dataset generation and the MinIO upload without a live cluster.
"""

from __future__ import annotations

import logging

from training.dataset import generate_dataset as _generate_dataset
from training.train import save_artifacts as _save_artifacts
from training.train import train_lda as _train_lda

log = logging.getLogger(__name__)


def run_retrain(
    model_family: str,
    trials_per_class: int,
    generate_dataset=_generate_dataset,
    train_lda=_train_lda,
    save_artifacts=_save_artifacts,
) -> tuple[object, dict, str]:
    """Generates a fresh labeled dataset, fits LDA, uploads to MinIO.

    Returns (pipeline, metadata, model_version) -- metadata is the same
    dict shape ModelRegistry.load returns, so callers can feed it straight
    into ModelHolder.swap.
    """
    log.info("retrain: generating dataset (trials_per_class=%d)...", trials_per_class)
    X, y, meta = generate_dataset(trials_per_class=trials_per_class)
    log.info("retrain: dataset ready, %d windows, %d features", *X.shape)

    pipeline, metrics = train_lda(X, y)
    log.info("retrain: trained, test accuracy=%.4f", metrics["accuracy"])

    model_version = save_artifacts(pipeline, meta, metrics, model_family=model_family)

    metadata = {
        "model_version": model_version,
        "model_family": model_family,
        "metrics": {"accuracy": metrics["accuracy"], "report": metrics["report"]},
    }
    log.info("retrain: uploaded model_version=%s", model_version)
    return pipeline, metadata, model_version
