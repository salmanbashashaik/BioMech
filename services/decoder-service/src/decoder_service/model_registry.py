"""Loads a trained grasp classifier + metadata from MinIO.

Mirrors training.train.save_artifacts' layout: <bucket>/<family>/<version>/
{model.joblib, metadata.json}, with <family>/latest.json pointing at the
current version (CLAUDE.md sec 4.4).
"""

from __future__ import annotations

import io
import json
import logging

import joblib
from minio import Minio

log = logging.getLogger(__name__)


class ModelRegistry:
    def __init__(
        self,
        endpoint: str,
        access_key: str,
        secret_key: str,
        bucket: str,
        secure: bool = False,
    ) -> None:
        self._client = Minio(endpoint, access_key=access_key, secret_key=secret_key, secure=secure)
        self._bucket = bucket

    def resolve_latest(self, model_family: str) -> str:
        obj = self._client.get_object(self._bucket, f"{model_family}/latest.json")
        try:
            data = json.loads(obj.read())
        finally:
            obj.close()
            obj.release_conn()
        return data["model_version"]

    def load(self, model_family: str, model_version: str) -> tuple[object, dict]:
        prefix = f"{model_family}/{model_version}"

        model_obj = self._client.get_object(self._bucket, f"{prefix}/model.joblib")
        try:
            pipeline = joblib.load(io.BytesIO(model_obj.read()))
        finally:
            model_obj.close()
            model_obj.release_conn()

        meta_obj = self._client.get_object(self._bucket, f"{prefix}/metadata.json")
        try:
            metadata = json.loads(meta_obj.read())
        finally:
            meta_obj.close()
            meta_obj.release_conn()

        log.info("loaded model %s (accuracy=%.4f)", model_version, metadata["metrics"]["accuracy"])
        return pipeline, metadata
