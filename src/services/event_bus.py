"""Simple in-process event bus for near-real-time prediction triggers."""

from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from src.services.database import in_memory_store
from src.services.ml_platform import run_triggered_predictions


class PredictionEventBus:
    def __init__(self):
        self._queue: asyncio.Queue[Dict[str, Any]] = asyncio.Queue()
        self._worker_task: Optional[asyncio.Task] = None
        self._running = False

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    async def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._worker_task = asyncio.create_task(self._worker_loop(), name="prediction-event-worker")

    async def stop(self) -> None:
        self._running = False
        if self._worker_task:
            self._worker_task.cancel()
            try:
                await self._worker_task
            except asyncio.CancelledError:
                pass
            self._worker_task = None

    async def publish(self, event_type: str, patient_id: str, payload: Optional[Dict[str, Any]] = None, event_id: Optional[str] = None) -> str:
        eid = event_id or f"evt_{uuid.uuid4().hex[:12]}"
        await self._queue.put({
            "event_id": eid,
            "event_type": event_type,
            "patient_id": patient_id,
            "payload": payload or {},
            "occurred_at": self._now(),
        })
        return eid

    async def _worker_loop(self) -> None:
        while self._running:
            event = await self._queue.get()
            try:
                job_id = f"job_{uuid.uuid4().hex[:12]}"
                in_memory_store.insert("prediction_jobs", {
                    "job_id": job_id,
                    "task_name": "trigger_dispatch",
                    "trigger_event": event["event_type"],
                    "patient_id": event["patient_id"],
                    "status": "processing",
                    "retries": 0,
                    "error_message": None,
                    "model_version_id": None,
                    "result_count": 0,
                    "latency_ms": None,
                    "queued_at": event["occurred_at"],
                    "processed_at": None,
                })
                retries = 0
                last_error = None
                while retries <= 2:
                    try:
                        started = datetime.now(timezone.utc)
                        results = run_triggered_predictions(
                            trigger_event=event["event_type"],
                            patient_id=event["patient_id"],
                            event_id=event["event_id"],
                        )
                        elapsed_ms = int((datetime.now(timezone.utc) - started).total_seconds() * 1000)
                        top_version = results[0].get("model_version_id") if results else None
                        in_memory_store.update(
                            "prediction_jobs",
                            {"job_id": job_id},
                            {
                                "status": "completed",
                                "processed_at": self._now(),
                                "retries": retries,
                                "result_count": len(results),
                                "model_version_id": top_version,
                                "latency_ms": elapsed_ms,
                            },
                        )
                        last_error = None
                        break
                    except Exception as exc:
                        last_error = str(exc)
                        retries += 1
                if last_error is not None:
                    in_memory_store.update(
                        "prediction_jobs",
                        {"job_id": job_id},
                        {"status": "failed", "processed_at": self._now(), "error_message": last_error, "retries": retries},
                    )
            finally:
                self._queue.task_done()


prediction_event_bus = PredictionEventBus()
