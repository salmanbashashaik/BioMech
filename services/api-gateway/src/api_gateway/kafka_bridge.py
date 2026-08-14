"""Bridges the Kafka bus (intent, joint.state -- both sync/blocking
confluent_kafka consumers) into an asyncio queue that the FastAPI
WebSocket layer can broadcast from.

confluent_kafka's Consumer.poll is blocking, so it runs in a dedicated
background thread; decoded messages cross into the event loop via
call_soon_threadsafe, the standard bridge pattern for sync producers
feeding an asyncio consumer (CLAUDE.md sec 3.2).
"""

from __future__ import annotations

import asyncio
import logging
import threading

from confluent_kafka import Consumer

from api_gateway.decode import decode_message

log = logging.getLogger(__name__)


class KafkaBridge:
    def __init__(self, bootstrap_servers: str, group_id: str, topics: list[str]) -> None:
        self._consumer = Consumer(
            {
                "bootstrap.servers": bootstrap_servers,
                "group.id": group_id,
                "auto.offset.reset": "latest",  # live tail, not the historical backlog
                "enable.auto.commit": True,
            }
        )
        self._consumer.subscribe(topics)
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()

    def start(self, loop: asyncio.AbstractEventLoop, queue: asyncio.Queue) -> None:
        self._thread = threading.Thread(
            target=self._run, args=(loop, queue), daemon=True, name="kafka-bridge"
        )
        self._thread.start()

    def _run(self, loop: asyncio.AbstractEventLoop, queue: asyncio.Queue) -> None:
        while not self._stop.is_set():
            msg = self._consumer.poll(1.0)
            if msg is None:
                continue
            if msg.error():
                log.error("consumer error: %s", msg.error())
                continue
            try:
                item = decode_message(msg.topic(), msg.value())
            except Exception:
                log.exception("failed to decode message from topic %s", msg.topic())
                continue
            loop.call_soon_threadsafe(queue.put_nowait, item)

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=5.0)
        self._consumer.close()
