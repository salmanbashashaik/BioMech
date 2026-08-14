"""Train the LDA baseline grasp classifier and publish it to MinIO.

CLAUDE.md sec 4.4: offline training -> evaluate -> serialize to MinIO with
a version tag -> decoder-service loads the tagged model at startup or via
/retrain.
"""

from __future__ import annotations

import io
import json
import logging
import os
import sys
import time
from dataclasses import asdict

import joblib
import numpy as np
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from training.dataset import DatasetMeta, generate_dataset

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("training")


def train_lda(X: np.ndarray, y: np.ndarray, test_size: float = 0.2, seed: int = 0):
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=seed, stratify=y
    )
    pipeline = Pipeline(
        [
            ("scaler", StandardScaler()),
            ("lda", LinearDiscriminantAnalysis()),
        ]
    )
    pipeline.fit(X_train, y_train)

    y_pred = pipeline.predict(X_test)
    report = classification_report(y_test, y_pred, output_dict=True, zero_division=0)
    cm = confusion_matrix(y_test, y_pred).tolist()
    accuracy = report["accuracy"]

    return pipeline, {"accuracy": accuracy, "report": report, "confusion_matrix": cm}


def save_artifacts(pipeline, meta: DatasetMeta, metrics: dict, model_family: str = "lda") -> str:
    """Serialize the pipeline + metadata and upload to MinIO. Returns the model_version tag."""
    from minio import Minio

    model_version = f"{model_family}-{time.strftime('%Y%m%d%H%M%S')}"

    buf = io.BytesIO()
    joblib.dump(pipeline, buf)
    buf.seek(0)
    model_bytes = buf.getvalue()

    metadata = {
        "model_version": model_version,
        "model_family": model_family,
        "dataset_meta": asdict(meta),
        "metrics": {"accuracy": metrics["accuracy"], "report": metrics["report"]},
        "confusion_matrix": metrics["confusion_matrix"],
        "trained_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    metadata_bytes = json.dumps(metadata, indent=2).encode("utf-8")

    endpoint = os.environ.get("MINIO_ENDPOINT", "localhost:9000")
    access_key = os.environ.get("MINIO_ACCESS_KEY", "myolink")
    secret_key = os.environ.get("MINIO_SECRET_KEY", "myolink_dev_password")
    bucket = os.environ.get("MINIO_BUCKET_MODELS", "myolink-models")
    secure = os.environ.get("MINIO_SECURE", "false").lower() == "true"

    client = Minio(endpoint, access_key=access_key, secret_key=secret_key, secure=secure)
    if not client.bucket_exists(bucket):
        client.make_bucket(bucket)

    prefix = f"{model_family}/{model_version}"
    client.put_object(bucket, f"{prefix}/model.joblib", io.BytesIO(model_bytes), len(model_bytes))
    client.put_object(
        bucket, f"{prefix}/metadata.json", io.BytesIO(metadata_bytes), len(metadata_bytes)
    )
    # "latest" pointer: small json naming the current active version for this family.
    latest_bytes = json.dumps({"model_version": model_version}).encode("utf-8")
    client.put_object(
        bucket, f"{model_family}/latest.json", io.BytesIO(latest_bytes), len(latest_bytes)
    )

    log.info("uploaded model to s3://%s/%s/", bucket, prefix)
    return model_version


def main() -> None:
    trials_per_class = int(os.environ.get("TRIALS_PER_CLASS", "20"))
    seed = int(os.environ.get("DATASET_SEED", "123"))

    log.info("generating dataset (trials_per_class=%d, seed=%d)...", trials_per_class, seed)
    X, y, meta = generate_dataset(trials_per_class=trials_per_class, seed=seed)
    log.info("dataset: %d windows, %d features, classes=%s", *X.shape, meta.class_names)

    log.info("training LDA...")
    pipeline, metrics = train_lda(X, y)
    log.info("test accuracy: %.4f", metrics["accuracy"])
    for cls, stats in metrics["report"].items():
        if isinstance(stats, dict) and "f1-score" in stats:
            log.info("  class=%s f1=%.3f support=%d", cls, stats["f1-score"], stats["support"])

    model_version = save_artifacts(pipeline, meta, metrics)
    log.info("done. model_version=%s", model_version)


if __name__ == "__main__":
    sys.exit(main())
