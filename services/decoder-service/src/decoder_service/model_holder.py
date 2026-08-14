"""Thread-safe holder for the active model, so the Kafka consumer loop
(main thread) and the retrain/watcher threads can safely hand off a newly
trained pipeline without a restart (CLAUDE.md sec 4.4, Day 9 hot-swap)."""

from __future__ import annotations

import threading


class ModelHolder:
    def __init__(self, pipeline: object, metadata: dict, model_version: str) -> None:
        self._lock = threading.Lock()
        self._pipeline = pipeline
        self._metadata = metadata
        self._model_version = model_version

    @property
    def current(self) -> tuple[object, dict, str]:
        with self._lock:
            return self._pipeline, self._metadata, self._model_version

    def swap(self, pipeline: object, metadata: dict, model_version: str) -> None:
        with self._lock:
            self._pipeline = pipeline
            self._metadata = metadata
            self._model_version = model_version
