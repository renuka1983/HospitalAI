"""ML platform routes: training, versioning, triggers, and monitoring."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import math
from numbers import Real
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from src.api.routes_auth import require_role
from src.services.database import in_memory_store
from src.services.event_bus import prediction_event_bus
from src.services.ml_platform import (
    TASKS,
    build_actuals_and_compare,
    list_training_runs,
    promote_model_version,
    refresh_monitoring_snapshots,
    run_prediction,
    train_all_tasks,
    train_task,
)

router = APIRouter()


def _json_safe(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, Real):
        f = float(value)
        return f if math.isfinite(f) else None
    if isinstance(value, dict):
        return {k: _json_safe(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_json_safe(v) for v in value]
    return value


def _parse_ts(value):
    if not value:
        return None
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed
    except Exception:
        return None


def _in_window(value, days: Optional[int] = None, from_date: Optional[str] = None, to_date: Optional[str] = None) -> bool:
    ts = _parse_ts(value)
    if not ts:
        return False
    end = _parse_ts(to_date)
    start = _parse_ts(from_date)

    def _epoch(dt: datetime) -> float:
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.timestamp()

    if not start and days and days > 0:
        start = (end or datetime.now(timezone.utc)) - timedelta(days=days)
    ts_epoch = _epoch(ts)
    if start and ts_epoch < _epoch(start):
        return False
    if end and ts_epoch > _epoch(end):
        return False
    return True


def _filter_window(rows, key: str, days: Optional[int], from_date: Optional[str], to_date: Optional[str]):
    if not (days or from_date or to_date):
        return rows
    return [r for r in rows if _in_window(r.get(key), days=days, from_date=from_date, to_date=to_date)]


class EventTriggerRequest(BaseModel):
    event_type: str
    patient_id: str
    payload: dict = {}


class PromoteModelRequest(BaseModel):
    task_name: str
    model_version_id: str
    reason: Optional[str] = ""


class PredictTaskRequest(BaseModel):
    patient_id: str
    trigger_event: Optional[str] = "manual_trigger"
    event_id: Optional[str] = None


@router.post("/train/all")
async def train_all(_: dict = Depends(require_role("super_admin", "admin", "it_admin"))):
    return train_all_tasks(triggered_by="api_train_all")


@router.post("/train/{task_name}")
async def train_one(task_name: str, _: dict = Depends(require_role("super_admin", "admin", "it_admin"))):
    if task_name not in TASKS:
        raise HTTPException(status_code=400, detail=f"Unknown task: {task_name}")
    return train_task(task_name, triggered_by="api_train_one")


@router.post("/predict/{task_name}")
async def predict_one(task_name: str, req: PredictTaskRequest, _: dict = Depends(require_role("super_admin", "admin", "it_admin", "doctor", "nurse"))):
    if task_name not in TASKS:
        raise HTTPException(status_code=400, detail=f"Unknown task: {task_name}")
    try:
        return run_prediction(
            task=task_name,
            patient_id=req.patient_id,
            trigger_event=req.trigger_event or "manual_trigger",
            event_id=req.event_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/training/runs")
async def get_training_runs(task_name: Optional[str] = None, limit: int = 100, _: dict = Depends(require_role("super_admin", "admin", "it_admin"))):
    return list_training_runs(task_name=task_name, limit=limit)


@router.get("/training/runs/{run_id}")
async def get_training_run(run_id: str, _: dict = Depends(require_role("super_admin", "admin", "it_admin"))):
    rows = in_memory_store.find("training_runs", {"run_id": run_id})
    if not rows:
        raise HTTPException(status_code=404, detail=f"Run not found: {run_id}")
    return rows[0]


@router.get("/models")
async def list_models(_: dict = Depends(require_role("super_admin", "admin", "it_admin"))):
    rows = in_memory_store.find("model_registry")
    rows.sort(key=lambda r: r.get("trained_at", ""), reverse=True)
    return rows


@router.get("/models/versions")
async def list_model_versions(task_name: Optional[str] = None, limit: int = 200, _: dict = Depends(require_role("super_admin", "admin", "it_admin"))):
    rows = in_memory_store.find("model_versions")
    if task_name:
        rows = [r for r in rows if r.get("task_name") == task_name]
    rows.sort(key=lambda r: r.get("created_at", ""), reverse=True)
    return rows[:limit]


@router.post("/models/promote")
async def promote_model(req: PromoteModelRequest, user: dict = Depends(require_role("super_admin", "admin", "it_admin"))):
    if req.task_name not in TASKS:
        raise HTTPException(status_code=400, detail=f"Unknown task: {req.task_name}")
    try:
        return promote_model_version(
            task_name=req.task_name,
            model_version_id=req.model_version_id,
            approved_by=user.get("email", "admin"),
            reason=req.reason or "manual promotion",
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/predictions")
async def list_predictions(task_name: Optional[str] = None, limit: int = 200, _: dict = Depends(require_role("super_admin", "admin", "it_admin"))):
    rows = in_memory_store.find("predictions")
    if task_name:
        rows = [r for r in rows if r.get("task_name") == task_name]
    rows.sort(key=lambda r: r.get("predicted_at", ""), reverse=True)
    return rows[:limit]


@router.get("/jobs")
async def list_jobs(limit: int = 200, _: dict = Depends(require_role("super_admin", "admin", "it_admin"))):
    rows = in_memory_store.find("prediction_jobs")
    rows.sort(key=lambda r: r.get("queued_at", ""), reverse=True)
    return rows[:limit]


@router.post("/events/emit")
async def emit_event(req: EventTriggerRequest, _: dict = Depends(require_role("super_admin", "admin", "it_admin"))):
    event_id = await prediction_event_bus.publish(
        event_type=req.event_type,
        patient_id=req.patient_id,
        payload=req.payload or {},
    )
    return {"status": "queued", "event_id": event_id}


@router.post("/evaluation/run")
async def run_evaluation(_: dict = Depends(require_role("super_admin", "admin", "it_admin"))):
    return build_actuals_and_compare()


@router.get("/evaluation/scorecards")
async def get_scorecards(_: dict = Depends(require_role("super_admin", "admin", "it_admin"))):
    return refresh_monitoring_snapshots()


@router.get("/comparison/{task_name}")
async def model_comparison(task_name: str, _: dict = Depends(require_role("super_admin", "admin", "it_admin"))):
    if task_name not in TASKS:
        raise HTTPException(status_code=400, detail=f"Unknown task: {task_name}")
    rows = [m for m in in_memory_store.find("model_registry", {"task_name": task_name})]
    if not rows:
        raise HTTPException(status_code=404, detail=f"No models found for {task_name}")
    rows.sort(key=lambda r: r.get("trained_at", ""), reverse=True)
    latest = rows[0]
    candidates = (latest.get("metrics") or {}).get("candidates", [])
    deep = [c for c in candidates if "MLP" in c.get("model_name", "")]
    tabular = [c for c in candidates if "MLP" not in c.get("model_name", "")]
    return {
        "task_name": task_name,
        "champion_model_id": latest.get("model_id"),
        "champion_model_name": latest.get("model_name"),
        "champion_family": latest.get("model_family"),
        "deep_learning_candidates": deep,
        "automl_tabular_candidates": tabular,
    }


@router.get("/monitoring/summary")
async def monitoring_summary(_: dict = Depends(require_role("super_admin", "admin", "it_admin"))):
    return refresh_monitoring_snapshots()


@router.get("/monitoring/drift")
async def monitoring_drift(status: Optional[str] = None, limit: int = 200, _: dict = Depends(require_role("super_admin", "admin", "it_admin"))):
    rows = in_memory_store.find("drift_alerts")
    if status:
        rows = [r for r in rows if str(r.get("status", "")).lower() == status.lower()]
    rows.sort(key=lambda r: r.get("triggered_at", ""), reverse=True)
    return rows[:limit]


@router.get("/ops/summary")
async def ops_summary(
    limit: int = 20,
    days: Optional[int] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    _: dict = Depends(require_role("super_admin", "admin", "it_admin")),
):
    models = in_memory_store.find("model_registry")
    versions = in_memory_store.find("model_versions")
    runs = in_memory_store.find("training_runs")
    monitoring = in_memory_store.find("prediction_monitoring")
    drifts = in_memory_store.find("drift_alerts")
    predictions = in_memory_store.find("predictions")
    jobs = in_memory_store.find("prediction_jobs")

    runs = _filter_window(runs, "started_at", days, from_date, to_date)
    predictions = _filter_window(predictions, "predicted_at", days, from_date, to_date)
    jobs = _filter_window(jobs, "queued_at", days, from_date, to_date)
    versions = _filter_window(versions, "created_at", days, from_date, to_date)
    drifts = _filter_window(drifts, "triggered_at", days, from_date, to_date)

    task_summaries = []
    for task in TASKS:
        task_models = [m for m in models if m.get("task_name") == task]
        task_models.sort(key=lambda r: r.get("trained_at", ""), reverse=True)
        champion = next((m for m in task_models if m.get("is_champion")), task_models[0] if task_models else None)
        task_versions = [v for v in versions if v.get("task_name") == task]
        task_versions.sort(key=lambda r: r.get("created_at", ""), reverse=True)
        champion_version = next((v for v in task_versions if v.get("stage") == "champion"), task_versions[0] if task_versions else None)
        task_runs = [r for r in runs if r.get("task_name") == task]
        task_runs.sort(key=lambda r: r.get("started_at", ""), reverse=True)
        latest_run = task_runs[0] if task_runs else None
        task_monitor = [m for m in monitoring if m.get("task_name") == task]
        task_monitor.sort(key=lambda r: r.get("created_at", ""), reverse=True)
        monitor = task_monitor[0] if task_monitor else None

        task_preds = [p for p in predictions if p.get("task_name") == task]
        task_preds.sort(key=lambda r: r.get("predicted_at", ""), reverse=True)
        last_pred = task_preds[0] if task_preds else None
        candidates = ((champion or {}).get("metrics") or {}).get("candidates", [])
        best_metrics = ((champion or {}).get("metrics") or {}).get("best", {})
        open_drifts = [d for d in drifts if d.get("task_name") == task and d.get("status") == "open"]

        task_summaries.append(
            {
                "task_name": task,
                "champion_model_id": (champion or {}).get("model_id"),
                "champion_model_name": (champion or {}).get("model_name"),
                "champion_model_family": (champion or {}).get("model_family"),
                "champion_model_version_id": (champion_version or {}).get("model_version_id"),
                "champion_model_version": (champion_version or {}).get("version"),
                "best_metrics": best_metrics,
                "candidates": candidates,
                "last_trained_at": (champion or {}).get("trained_at"),
                "last_prediction_at": (last_pred or {}).get("predicted_at"),
                "prediction_count": len(task_preds),
                "training_run_count": len(task_runs),
                "latest_run_status": (latest_run or {}).get("status"),
                "avg_error": (monitor or {}).get("avg_error"),
                "classification_accuracy": (monitor or {}).get("classification_accuracy"),
                "open_drift_alerts": len(open_drifts),
            }
        )

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "time_filter": {"from_date": from_date, "to_date": to_date, "days": days},
        "tasks": task_summaries,
        "logs": {
            "training_runs": sorted(runs, key=lambda r: r.get("started_at", ""), reverse=True)[:limit],
            "prediction_runs": sorted(predictions, key=lambda r: r.get("predicted_at", ""), reverse=True)[:limit],
            "prediction_jobs": sorted(jobs, key=lambda r: r.get("queued_at", ""), reverse=True)[:limit],
            "model_versions": sorted(versions, key=lambda r: r.get("created_at", ""), reverse=True)[:limit],
            "drift_alerts": sorted(drifts, key=lambda r: r.get("triggered_at", ""), reverse=True)[:limit],
        },
    }
    return _json_safe(payload)
