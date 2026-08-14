"""Background poller that keeps every decoder-service replica's ModelHolder
in sync with MinIO's <family>/latest.json pointer (CLAUDE.md sec 4.4).

Needed because decoder-service is horizontally scaled by KEDA on consumer
lag (CLAUDE.md sec 3.4): a /control/retrain call is handled by exactly one
replica, but the new model must reach all of them. Rather than fan out a
push from the retrain handler (which would need to know about every live
replica), each replica independently polls for the version pointer to
change and hot-swaps itself.
"""

from __future__ import annotations

import logging
import threading

from decoder_service.model_holder import ModelHolder
from decoder_service.model_registry import ModelRegistry

log = logging.getLogger(__name__)


def _watch_loop(
    registry: ModelRegistry,
    holder: ModelHolder,
    model_family: str,
    poll_interval_s: float,
    stop_event: threading.Event,
) -> None:
    while not stop_event.wait(poll_interval_s):
        try:
            latest_version = registry.resolve_latest(model_family)
        except Exception:
            log.exception("model watcher: failed to resolve latest version, will retry")
            continue

        _, _, current_version = holder.current
        if latest_version == current_version:
            continue

        try:
            pipeline, metadata = registry.load(model_family, latest_version)
        except Exception:
            log.exception("model watcher: failed to load %s, will retry", latest_version)
            continue

        holder.swap(pipeline, metadata, latest_version)
        log.info("model watcher: hot-swapped to model_version=%s", latest_version)


def start_model_watcher(
    registry: ModelRegistry,
    holder: ModelHolder,
    model_family: str,
    poll_interval_s: float,
) -> threading.Event:
    """Starts the watcher thread; returns its stop Event for shutdown."""
    stop_event = threading.Event()
    threading.Thread(
        target=_watch_loop,
        args=(registry, holder, model_family, poll_interval_s, stop_event),
        daemon=True,
        name="model-watcher",
    ).start()
    return stop_event
