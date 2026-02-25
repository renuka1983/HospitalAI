"""AutoML-first orchestration with historical training, versioning, and monitoring."""

from __future__ import annotations

import hashlib
import json
import math
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from sklearn.ensemble import GradientBoostingClassifier, GradientBoostingRegressor, RandomForestClassifier, RandomForestRegressor
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import accuracy_score, mean_absolute_error, r2_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier, MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from src.services.database import in_memory_store


MODEL_OBJECTS: Dict[str, Any] = {}
TASKS = ["readmission_risk", "los_prediction", "vitals_deterioration", "medication_adherence", "bed_fall_prediction"]


@dataclass
class TaskSpec:
    name: str
    task_type: str  # classification | regression
    horizon: str


TASK_SPECS = {
    "readmission_risk": TaskSpec("readmission_risk", "classification", "30d_post_discharge"),
    "los_prediction": TaskSpec("los_prediction", "regression", "at_discharge"),
    "vitals_deterioration": TaskSpec("vitals_deterioration", "classification", "immediate_on_vitals_trigger"),
    "medication_adherence": TaskSpec("medication_adherence", "regression", "daily"),
    "bed_fall_prediction": TaskSpec("bed_fall_prediction", "classification", "daily_inpatient"),
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _parse_dt(value: Any) -> datetime:
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except Exception:
            pass
    return datetime.now(timezone.utc)


def _as_float(v: Any, default: float = 0.0) -> float:
    try:
        return float(v)
    except Exception:
        return default


def _finite(v: Any, default: float = 0.0) -> float:
    try:
        f = float(v)
    except Exception:
        return default
    return f if math.isfinite(f) else default


def _patient_rows() -> List[Dict[str, Any]]:
    return in_memory_store.find("patient_records")


def initialize_ml_metadata() -> None:
    if in_memory_store.count("ml_tasks") == 0:
        for name, spec in TASK_SPECS.items():
            in_memory_store.insert(
                "ml_tasks",
                {
                    "task_id": f"tsk_{name}",
                    "task_name": name,
                    "task_type": spec.task_type,
                    "horizon": spec.horizon,
                    "is_active": True,
                },
            )
    if in_memory_store.count("evaluation_policies") == 0:
        for name, spec in TASK_SPECS.items():
            horizon_days = 30 if name == "readmission_risk" else (1 if name == "medication_adherence" else 0)
            in_memory_store.insert(
                "evaluation_policies",
                {
                    "policy_id": f"pol_{name}",
                    "task_name": name,
                    "horizon_days": horizon_days,
                    "comparison_type": "classification" if spec.task_type == "classification" else "regression",
                    "is_default": True,
                },
            )


def _build_features(patient: Dict[str, Any], task: str) -> Dict[str, float]:
    mobility_map = {"ambulatory": 0.0, "limited": 0.6, "bedbound": 1.0}
    base = {
        "age": _as_float(patient.get("age")),
        "risk_score": _as_float(patient.get("risk_score")),
        "chronic_conditions": _as_float(patient.get("chronic_conditions")),
        "prior_admissions_12m": _as_float(patient.get("prior_admissions_12m")),
        "heart_rate": _as_float(patient.get("heart_rate")),
        "systolic_bp": _as_float(patient.get("systolic_bp")),
        "oxygen_saturation": _as_float(patient.get("oxygen_saturation")),
        "lactate": _as_float(patient.get("lactate")),
        "creatinine": _as_float(patient.get("creatinine")),
        "wbc": _as_float(patient.get("wbc")),
        "hba1c": _as_float(patient.get("hba1c")),
        "bmi": _as_float(patient.get("bmi")),
        "medication_adherence": _as_float(patient.get("medication_adherence")),
        "medication_fill_rate": _as_float(patient.get("medication_fill_rate")),
        "portal_logins_30d": _as_float(patient.get("portal_logins_30d")),
        "mobility_score": _as_float(mobility_map.get(str(patient.get("mobility_status", "ambulatory")).lower(), 0.0)),
    }
    if task == "readmission_risk":
        keys = ["age", "risk_score", "chronic_conditions", "prior_admissions_12m", "lactate", "creatinine", "wbc", "medication_adherence"]
    elif task == "los_prediction":
        keys = ["age", "risk_score", "chronic_conditions", "prior_admissions_12m", "lactate", "creatinine", "wbc", "hba1c", "bmi"]
    elif task == "vitals_deterioration":
        keys = ["heart_rate", "systolic_bp", "oxygen_saturation", "lactate", "creatinine", "wbc", "risk_score", "age"]
    elif task == "bed_fall_prediction":
        keys = ["age", "risk_score", "mobility_score", "prior_admissions_12m", "systolic_bp", "medication_adherence", "bmi"]
    else:
        keys = ["age", "risk_score", "chronic_conditions", "portal_logins_30d", "medication_fill_rate", "hba1c", "bmi"]
    return {k: base[k] for k in keys}


def _fallback_target(patient: Dict[str, Any], task: str) -> float:
    if task == "readmission_risk":
        return float(1 if (_as_float(patient.get("prior_admissions_12m")) >= 2 or _as_float(patient.get("risk_score")) >= 0.65) else 0)
    if task == "los_prediction":
        return max(1.0, _as_float(patient.get("los"), 4.0))
    if task == "vitals_deterioration":
        danger = (
            _as_float(patient.get("lactate")) > 2.2
            or _as_float(patient.get("oxygen_saturation")) < 92
            or _as_float(patient.get("heart_rate")) > 110
            or _as_float(patient.get("systolic_bp")) < 95
        )
        return float(1 if danger else 0)
    if task == "bed_fall_prediction":
        mobility = str(patient.get("mobility_status", "ambulatory")).lower()
        mobility_score = 1.0 if mobility == "bedbound" else (0.6 if mobility == "limited" else 0.0)
        risk = (
            0.3 * (1.0 if _as_float(patient.get("age")) >= 70 else 0.0)
            + 0.35 * mobility_score
            + 0.2 * (1.0 if _as_float(patient.get("systolic_bp"), 120) < 100 else 0.0)
            + 0.15 * (1.0 if _as_float(patient.get("risk_score")) >= 0.6 else 0.0)
        )
        return float(1 if risk >= 0.5 else 0)
    return max(0.0, min(1.0, _as_float(patient.get("medication_adherence"), 0.8)))


def _historical_targets(task: str) -> Dict[str, float]:
    targets: Dict[str, float] = {}
    if task == "los_prediction":
        for row in in_memory_store.find("discharges"):
            targets[row["patient_id"]] = _as_float(row.get("actual_los_days"), 0.0)
        return targets

    if task == "medication_adherence":
        grouped: Dict[str, Tuple[datetime, float]] = {}
        for row in in_memory_store.find("adherence_events"):
            pid = row["patient_id"]
            ts = _parse_dt(row.get("event_date"))
            val = _as_float(row.get("adherence_rate"), 0.0)
            if pid not in grouped or ts > grouped[pid][0]:
                grouped[pid] = (ts, val)
        return {pid: val for pid, (_, val) in grouped.items()}

    if task == "vitals_deterioration":
        grouped: Dict[str, List[Dict[str, Any]]] = {}
        for row in in_memory_store.find("vitals_events"):
            grouped.setdefault(row["patient_id"], []).append(row)
        for pid, rows in grouped.items():
            rows.sort(key=lambda r: _parse_dt(r.get("event_time")))
            window = rows[-8:]
            danger = any(
                _as_float(r.get("lactate")) > 2.2
                or _as_float(r.get("oxygen_saturation")) < 92
                or _as_float(r.get("heart_rate")) > 110
                or _as_float(r.get("systolic_bp")) < 95
                for r in window
            )
            targets[pid] = 1.0 if danger else 0.0
        return targets

    if task == "bed_fall_prediction":
        # Use historical encounter text when present, otherwise derive from mobility/risk profile.
        grouped: Dict[str, List[Dict[str, Any]]] = {}
        for row in in_memory_store.find("encounters"):
            grouped.setdefault(row["patient_id"], []).append(row)
        patients = {p["patient_id"]: p for p in _patient_rows()}
        for pid, patient in patients.items():
            encounters = grouped.get(pid, [])
            has_fall_event = any(
                "fall" in str(e.get("reason", "")).lower() or "fall" in str(e.get("outcome", "")).lower()
                for e in encounters
            )
            if has_fall_event:
                targets[pid] = 1.0
                continue
            targets[pid] = _fallback_target(patient, "bed_fall_prediction")
        return targets

    # readmission_risk: encounter within 30d after latest discharge
    discharges: Dict[str, datetime] = {}
    for row in in_memory_store.find("discharges"):
        pid = row["patient_id"]
        dt = _parse_dt(row.get("discharge_date"))
        if pid not in discharges or dt > discharges[pid]:
            discharges[pid] = dt
    encounters = in_memory_store.find("encounters")
    for pid, d_date in discharges.items():
        cutoff = d_date + timedelta(days=30)
        has_readmit = False
        for e in encounters:
            if e.get("patient_id") != pid:
                continue
            e_date = _parse_dt(e.get("encounter_date"))
            e_type = str(e.get("encounter_type", "")).lower()
            if d_date <= e_date <= cutoff and ("inpatient" in e_type or "ed" in e_type):
                has_readmit = True
                break
        targets[pid] = 1.0 if has_readmit else 0.0
    return targets


def _dataset_for_task(task: str) -> Tuple[np.ndarray, np.ndarray, List[str], List[datetime]]:
    rows = _patient_rows()
    if not rows:
        return np.empty((0, 0)), np.empty((0,)), [], []
    targets = _historical_targets(task)
    feature_rows: List[Dict[str, float]] = []
    labels: List[float] = []
    timestamps: List[datetime] = []

    for row in rows:
        pid = row["patient_id"]
        target = targets.get(pid, _fallback_target(row, task))
        feature_rows.append(_build_features(row, task))
        labels.append(target)
        ts = _parse_dt(row.get("record_date") or row.get("admission_date") or _now_iso())
        timestamps.append(ts)

    feature_names = list(feature_rows[0].keys())
    x = np.array([[fr[k] for k in feature_names] for fr in feature_rows], dtype=float)
    y = np.array(labels, dtype=float)
    return x, y, feature_names, timestamps


def _temporal_split(x: np.ndarray, y: np.ndarray, timestamps: List[datetime], task_type: str) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    idx = list(range(len(timestamps)))
    idx.sort(key=lambda i: timestamps[i])
    x_sorted = x[idx]
    y_sorted = y[idx]
    test_size = max(1, int(len(idx) * 0.25))
    if len(idx) - test_size < 1:
        return x_sorted, x_sorted, y_sorted, y_sorted
    x_train = x_sorted[:-test_size]
    y_train = y_sorted[:-test_size]
    x_test = x_sorted[-test_size:]
    y_test = y_sorted[-test_size:]
    if task_type == "classification" and len(np.unique(y_train)) < 2:
        # fallback to stratified split when temporal split is degenerate
        strat = y if len(np.unique(y)) > 1 else None
        return train_test_split(x, y, test_size=0.25, random_state=42, stratify=strat)
    return x_train, x_test, y_train, y_test


def _candidate_models(task_type: str) -> List[Tuple[str, Any]]:
    if task_type == "classification":
        return [
            ("DummyClassifier", DummyClassifier(strategy="most_frequent")),
            ("LogisticRegression", Pipeline([("scaler", StandardScaler()), ("model", LogisticRegression(max_iter=300))])),
            ("RandomForestClassifier", RandomForestClassifier(n_estimators=120, random_state=42)),
            ("GradientBoostingClassifier", GradientBoostingClassifier(random_state=42)),
            ("MLPClassifier", Pipeline([("scaler", StandardScaler()), ("model", MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=400, random_state=42))])),
        ]
    return [
        ("DummyRegressor", DummyRegressor(strategy="mean")),
        ("LinearRegression", Pipeline([("scaler", StandardScaler()), ("model", LinearRegression())])),
        ("RandomForestRegressor", RandomForestRegressor(n_estimators=120, random_state=42)),
        ("GradientBoostingRegressor", GradientBoostingRegressor(random_state=42)),
        ("MLPRegressor", Pipeline([("scaler", StandardScaler()), ("model", MLPRegressor(hidden_layer_sizes=(64, 32), max_iter=500, random_state=42))])),
    ]


def _start_training_run(task: str, triggered_by: str = "system") -> str:
    run_id = f"run_{task}_{uuid.uuid4().hex[:10]}"
    in_memory_store.insert(
        "training_runs",
        {
            "run_id": run_id,
            "task_name": task,
            "status": "running",
            "triggered_by": triggered_by,
            "started_at": _now_iso(),
            "ended_at": None,
            "error_message": None,
        },
    )
    return run_id


def _complete_training_run(run_id: str, updates: Dict[str, Any]) -> None:
    updates = {**updates, "status": "completed", "ended_at": _now_iso()}
    in_memory_store.update("training_runs", {"run_id": run_id}, updates)


def _fail_training_run(run_id: str, message: str) -> None:
    in_memory_store.update(
        "training_runs",
        {"run_id": run_id},
        {"status": "failed", "ended_at": _now_iso(), "error_message": message},
    )


def _create_version_records(
    task: str,
    model_id: str,
    model_name: str,
    model_family: str,
    feature_names: List[str],
    best_metrics: Dict[str, float],
    run_id: str,
) -> Dict[str, Any]:
    existing = sorted(in_memory_store.find("model_versions", {"task_name": task}), key=lambda r: r.get("created_at", ""))
    version = f"v{len(existing) + 1}"
    now = _now_iso()
    version_id = f"mv_{task}_{uuid.uuid4().hex[:10]}"
    for row in in_memory_store.find("model_versions", {"task_name": task}):
        if row.get("stage") == "champion":
            in_memory_store.update("model_versions", {"model_version_id": row["model_version_id"]}, {"stage": "archived"})
    in_memory_store.insert(
        "model_versions",
        {
            "model_version_id": version_id,
            "task_name": task,
            "model_id": model_id,
            "version": version,
            "model_name": model_name,
            "model_family": model_family,
            "stage": "champion",
            "is_active": True,
            "created_at": now,
            "promoted_at": now,
            "parent_version_id": existing[-1]["model_version_id"] if existing else None,
        },
    )
    schema = {"feature_names": feature_names, "task": task}
    schema_raw = json.dumps(schema, sort_keys=True)
    feature_hash = hashlib.sha256(schema_raw.encode("utf-8")).hexdigest()
    in_memory_store.insert(
        "model_artifacts",
        {
            "artifact_id": f"art_{uuid.uuid4().hex[:12]}",
            "model_version_id": version_id,
            "artifact_uri": f"in_memory://models/{model_id}",
            "feature_schema": schema,
            "feature_hash": feature_hash,
            "hyperparams": {"auto_selected": True},
            "code_version": "local-dev",
            "checksum": hashlib.sha256(f"{model_id}:{version}".encode("utf-8")).hexdigest(),
            "created_at": now,
        },
    )
    for metric_name, metric_val in (best_metrics or {}).items():
        if isinstance(metric_val, (int, float)):
            in_memory_store.insert(
                "training_metrics",
                {
                    "metric_id": f"mtc_{uuid.uuid4().hex[:12]}",
                    "run_id": run_id,
                    "task_name": task,
                    "split": "test",
                    "metric_name": metric_name,
                    "metric_value": float(metric_val),
                    "computed_at": now,
                },
            )
    return {"model_version_id": version_id, "version": version}


def train_task(task: str, triggered_by: str = "manual") -> Dict[str, Any]:
    if task not in TASKS:
        raise ValueError(f"Unknown task: {task}")
    run_id = _start_training_run(task, triggered_by=triggered_by)
    try:
        spec = TASK_SPECS[task]
        x, y, feature_names, timestamps = _dataset_for_task(task)
        if x.shape[0] < 50:
            raise ValueError(f"Insufficient training rows for {task}: {x.shape[0]}")

        x_train, x_test, y_train, y_test = _temporal_split(x, y, timestamps, spec.task_type)
        best_name = None
        best_model = None
        best_score = -10_000.0
        best_metrics: Dict[str, float] = {}
        candidate_results = []

        for name, model in _candidate_models(spec.task_type):
            try:
                model.fit(x_train, y_train)
                if spec.task_type == "classification":
                    y_pred = model.predict(x_test)
                    try:
                        y_prob = model.predict_proba(x_test)[:, 1]
                        auc = roc_auc_score(y_test, y_prob)
                    except Exception:
                        auc = 0.0
                    acc = accuracy_score(y_test, y_pred)
                    score = 0.7 * auc + 0.3 * acc
                    metrics = {
                        "auc": round(_finite(auc, 0.0), 4),
                        "accuracy": round(_finite(acc, 0.0), 4),
                        "selection_score": round(_finite(score, -9999.0), 4),
                    }
                else:
                    y_pred = model.predict(x_test)
                    r2 = r2_score(y_test, y_pred)
                    mae = mean_absolute_error(y_test, y_pred)
                    score = r2 - 0.05 * mae
                    metrics = {
                        "r2": round(_finite(r2, -1.0), 4),
                        "mae": round(_finite(mae, 0.0), 4),
                        "selection_score": round(_finite(score, -9999.0), 4),
                    }
                candidate_results.append({"model_name": name, **metrics})
                if score > best_score:
                    best_score = score
                    best_name = name
                    best_model = model
                    best_metrics = metrics
            except Exception:
                continue

        if best_model is None:
            raise ValueError(f"No model could be trained successfully for {task}")

        for row in in_memory_store.find("model_registry", {"task_name": task}):
            if row.get("is_champion"):
                in_memory_store.update("model_registry", {"model_id": row["model_id"]}, {"is_champion": False})

        model_id = f"mdl_{task}_{uuid.uuid4().hex[:10]}"
        model_family = "deep_learning" if "MLP" in str(best_name) else "automl_tabular"
        reg_version = f"v{len(in_memory_store.find('model_registry', {'task_name': task})) + 1}"
        in_memory_store.insert(
            "model_registry",
            {
                "model_id": model_id,
                "task_name": task,
                "model_name": best_name,
                "model_family": model_family,
                "version": reg_version,
                "metrics": {
                    "best": best_metrics,
                    "candidates": candidate_results,
                    "feature_names": feature_names,
                    "train_rows": int(x_train.shape[0]),
                    "test_rows": int(x_test.shape[0]),
                },
                "is_champion": True,
                "trained_at": _now_iso(),
            },
        )
        MODEL_OBJECTS[model_id] = {"model": best_model, "feature_names": feature_names, "task_type": spec.task_type}
        version_info = _create_version_records(task, model_id, str(best_name), model_family, feature_names, best_metrics, run_id)
        _complete_training_run(
            run_id,
            {
                "train_rows": int(x_train.shape[0]),
                "test_rows": int(x_test.shape[0]),
                "train_window_start": min(timestamps).isoformat() if timestamps else None,
                "train_window_end": max(timestamps).isoformat() if timestamps else None,
            },
        )
        return {
            "task": task,
            "run_id": run_id,
            "model_id": model_id,
            "model_version_id": version_info["model_version_id"],
            "version": version_info["version"],
            "model_name": best_name,
            "model_family": model_family,
            "metrics": best_metrics,
            "candidates": candidate_results,
            "training_mode": "historical_with_fallback",
        }
    except Exception as exc:
        _fail_training_run(run_id, str(exc))
        raise


def train_all_tasks(triggered_by: str = "manual") -> Dict[str, Any]:
    initialize_ml_metadata()
    outputs = {}
    for task in TASKS:
        outputs[task] = train_task(task, triggered_by=triggered_by)
    return outputs


def list_training_runs(task_name: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
    rows = in_memory_store.find("training_runs")
    if task_name:
        rows = [r for r in rows if r.get("task_name") == task_name]
    rows.sort(key=lambda r: r.get("started_at", ""), reverse=True)
    return rows[:limit]


def promote_model_version(task_name: str, model_version_id: str, approved_by: str = "admin", reason: str = "") -> Dict[str, Any]:
    rows = in_memory_store.find("model_versions", {"task_name": task_name})
    target = next((r for r in rows if r.get("model_version_id") == model_version_id), None)
    if not target:
        raise ValueError(f"Model version not found: {model_version_id}")
    for r in rows:
        if r.get("stage") == "champion":
            in_memory_store.update("model_versions", {"model_version_id": r["model_version_id"]}, {"stage": "archived"})
    now = _now_iso()
    in_memory_store.update("model_versions", {"model_version_id": model_version_id}, {"stage": "champion", "promoted_at": now})
    in_memory_store.insert(
        "model_promotions",
        {
            "promotion_id": f"prm_{uuid.uuid4().hex[:12]}",
            "task_name": task_name,
            "from_version": None,
            "to_version": target.get("version"),
            "action": "promote",
            "approved_by": approved_by,
            "approved_at": now,
            "reason": reason or "manual promotion",
        },
    )
    return {"task_name": task_name, "model_version_id": model_version_id, "status": "promoted"}


def _champion_model(task: str) -> Dict[str, Any]:
    versions = [m for m in in_memory_store.find("model_versions", {"task_name": task}) if m.get("stage") == "champion"]
    if versions:
        version = versions[0]
        reg = in_memory_store.find("model_registry", {"model_id": version["model_id"]})
        if reg:
            row = dict(reg[0])
            row["model_version_id"] = version["model_version_id"]
            return row
    models = [m for m in in_memory_store.find("model_registry", {"task_name": task}) if m.get("is_champion")]
    if not models:
        train_task(task, triggered_by="auto_missing_champion")
        models = [m for m in in_memory_store.find("model_registry", {"task_name": task}) if m.get("is_champion")]
    row = dict(models[0])
    fallback_version = next((v for v in in_memory_store.find("model_versions", {"task_name": task}) if v.get("model_id") == row["model_id"]), None)
    row["model_version_id"] = fallback_version.get("model_version_id") if fallback_version else None
    return row


def _predict_value(task: str, patient: Dict[str, Any]) -> Tuple[str, Optional[str], float, Dict[str, float], str]:
    champ = _champion_model(task)
    model_id = champ["model_id"]
    model_version_id = champ.get("model_version_id")
    model_obj = MODEL_OBJECTS.get(model_id)
    if model_obj is None:
        train_task(task, triggered_by="auto_rehydrate")
        champ = _champion_model(task)
        model_id = champ["model_id"]
        model_version_id = champ.get("model_version_id")
        model_obj = MODEL_OBJECTS[model_id]
    feature_map = _build_features(patient, task)
    x = np.array([[feature_map[k] for k in model_obj["feature_names"]]], dtype=float)
    task_type = TASK_SPECS[task].task_type
    if task_type == "classification":
        try:
            prob = float(model_obj["model"].predict_proba(x)[0][1])
        except Exception:
            prob = float(model_obj["model"].predict(x)[0])
        label = "HIGH" if prob >= 0.7 else ("MODERATE" if prob >= 0.4 else "LOW")
        return model_id, model_version_id, max(0.0, min(1.0, prob)), feature_map, label
    pred = float(model_obj["model"].predict(x)[0])
    pred = max(0.0, min(1.0, pred)) if task == "medication_adherence" else max(0.0, pred)
    return model_id, model_version_id, pred, feature_map, str(round(pred, 2))


def run_prediction(task: str, patient_id: str, trigger_event: str, event_id: str | None = None) -> Dict[str, Any]:
    if event_id:
        existing = [
            p
            for p in in_memory_store.find("predictions")
            if p.get("task_name") == task and p.get("patient_id") == patient_id and p.get("event_id") == event_id
        ]
        if existing:
            ex = existing[0]
            return {
                "prediction_id": ex["prediction_id"],
                "task": task,
                "value": ex["prediction_value"],
                "label": ex.get("prediction_label"),
                "model_id": ex.get("model_id"),
                "model_version_id": ex.get("model_version_id"),
                "idempotent": True,
            }

    rows = in_memory_store.find("patient_records", {"patient_id": patient_id})
    if not rows:
        raise ValueError(f"Patient not found: {patient_id}")
    patient = rows[0]
    model_id, model_version_id, value, feat_map, label = _predict_value(task, patient)

    snapshot_id = f"fst_{uuid.uuid4().hex[:10]}"
    pred_id = f"prd_{uuid.uuid4().hex[:12]}"
    now = _now_iso()
    in_memory_store.insert(
        "feature_snapshots",
        {
            "snapshot_id": snapshot_id,
            "patient_id": patient_id,
            "task_name": task,
            "feature_values": feat_map,
            "created_at": now,
        },
    )
    in_memory_store.insert(
        "predictions",
        {
            "prediction_id": pred_id,
            "patient_id": patient_id,
            "task_name": task,
            "trigger_event": trigger_event,
            "event_id": event_id,
            "model_id": model_id,
            "model_version_id": model_version_id,
            "prediction_value": value,
            "prediction_label": label,
            "feature_snapshot_id": snapshot_id,
            "predicted_at": now,
        },
    )
    return {
        "prediction_id": pred_id,
        "task": task,
        "value": value,
        "label": label,
        "model_id": model_id,
        "model_version_id": model_version_id,
    }


def run_triggered_predictions(trigger_event: str, patient_id: str, event_id: str | None = None) -> List[Dict[str, Any]]:
    mapping = {
        "admission_created": ["los_prediction"],
        "discharge_completed": ["readmission_risk"],
        "vitals_threshold_triggered": ["vitals_deterioration", "bed_fall_prediction"],
        "daily_adherence_cycle": ["medication_adherence", "bed_fall_prediction"],
    }
    results = []
    for task in mapping.get(trigger_event, []):
        results.append(run_prediction(task, patient_id, trigger_event, event_id=event_id))
    return results


def build_actuals_and_compare() -> Dict[str, Any]:
    comparisons_created = 0
    for pred in in_memory_store.find("predictions"):
        pred_id = pred["prediction_id"]
        if in_memory_store.find("prediction_vs_actual", {"prediction_id": pred_id}):
            continue
        task = pred["task_name"]
        patient_id = pred["patient_id"]
        patient = in_memory_store.find("patient_records", {"patient_id": patient_id})[0]
        if task == "readmission_risk":
            actual_val = _historical_targets("readmission_risk").get(patient_id, _fallback_target(patient, task))
        elif task == "los_prediction":
            actual_val = _historical_targets("los_prediction").get(patient_id, _fallback_target(patient, task))
        elif task == "vitals_deterioration":
            actual_val = _historical_targets("vitals_deterioration").get(patient_id, _fallback_target(patient, task))
        else:
            actual_val = _historical_targets("medication_adherence").get(patient_id, _fallback_target(patient, task))
        actual_label = "HIGH" if actual_val >= 0.5 else "LOW" if TASK_SPECS[task].task_type == "classification" else str(round(actual_val, 2))
        outcome_id = f"out_{uuid.uuid4().hex[:12]}"
        now = _now_iso()
        in_memory_store.insert(
            "actual_outcomes",
            {
                "outcome_id": outcome_id,
                "patient_id": patient_id,
                "task_name": task,
                "event_id": pred.get("event_id"),
                "actual_value": actual_val,
                "actual_label": actual_label,
                "observed_at": now,
            },
        )
        pred_val = _as_float(pred.get("prediction_value"))
        if TASK_SPECS[task].task_type == "classification":
            error_value = abs(pred_val - actual_val)
            is_correct = (1 if pred_val >= 0.5 else 0) == (1 if actual_val >= 0.5 else 0)
        else:
            error_value = abs(pred_val - actual_val)
            is_correct = None
        in_memory_store.insert(
            "prediction_vs_actual",
            {
                "comparison_id": f"cmp_{uuid.uuid4().hex[:12]}",
                "prediction_id": pred_id,
                "outcome_id": outcome_id,
                "error_value": round(error_value, 4),
                "is_correct": is_correct,
                "evaluated_at": now,
            },
        )
        comparisons_created += 1
    scorecards = refresh_monitoring_snapshots()
    return {"comparisons_created": comparisons_created, "scorecards": scorecards}


def refresh_monitoring_snapshots() -> Dict[str, Dict[str, Any]]:
    scorecards: Dict[str, Dict[str, Any]] = {}
    for task in TASKS:
        preds = [p for p in in_memory_store.find("predictions") if p["task_name"] == task]
        cmp_rows: List[Dict[str, Any]] = []
        for p in preds:
            cmp_rows.extend(in_memory_store.find("prediction_vs_actual", {"prediction_id": p["prediction_id"]}))
        errors = [_finite(c["error_value"], 0.0) for c in cmp_rows if c.get("error_value") is not None]
        avg_error = round(sum(errors) / len(errors), 4) if errors else None
        correct_rows = [c for c in cmp_rows if c.get("is_correct") is not None]
        accuracy = round(sum(1 for c in correct_rows if c["is_correct"]) / len(correct_rows), 4) if correct_rows else None
        last_pred = max([p.get("predicted_at") for p in preds], default=None)
        champ = _champion_model(task) if preds else None
        model_version_id = champ.get("model_version_id") if champ else None
        monitor_row = {
            "monitor_id": f"mon_{task}_{uuid.uuid4().hex[:8]}",
            "task_name": task,
            "model_version_id": model_version_id,
            "window_start": None,
            "window_end": _now_iso(),
            "prediction_count": len(preds),
            "avg_latency_ms": None,
            "avg_error": avg_error,
            "classification_accuracy": accuracy,
            "created_at": _now_iso(),
            "last_prediction_at": last_pred,
        }
        in_memory_store.insert("prediction_monitoring", monitor_row)
        if avg_error is not None and avg_error > 0.35:
            in_memory_store.insert(
                "drift_alerts",
                {
                    "alert_id": f"drf_{uuid.uuid4().hex[:12]}",
                    "task_name": task,
                    "model_version_id": model_version_id,
                    "drift_type": "performance_degradation",
                    "feature_name": None,
                    "drift_score": avg_error,
                    "threshold": 0.35,
                    "status": "open",
                    "triggered_at": _now_iso(),
                    "resolved_at": None,
                },
            )
            in_memory_store.insert(
                "retraining_events",
                {
                    "event_id": f"rte_{uuid.uuid4().hex[:12]}",
                    "task_name": task,
                    "reason": "avg_error_threshold_breach",
                    "threshold_breach": f"{avg_error}>0.35",
                    "triggered_at": _now_iso(),
                    "status": "queued",
                    "linked_run_id": None,
                },
            )
        scorecards[task] = {
            "predictions": len(preds),
            "comparisons": len(cmp_rows),
            "avg_error": avg_error or 0.0,
            "classification_accuracy": accuracy,
            "last_prediction_at": last_pred,
            "model_version_id": model_version_id,
        }
    return scorecards


def bootstrap_prediction_cycles(max_patients: int | None = None) -> Dict[str, int]:
    rows = in_memory_store.find("patient_records")
    if max_patients is not None:
        rows = rows[:max_patients]
    total_predictions = 0
    for p in rows:
        pid = p["patient_id"]
        for evt in ("admission_created", "discharge_completed", "vitals_threshold_triggered", "daily_adherence_cycle"):
            preds = run_triggered_predictions(evt, pid, event_id=f"boot_{evt}_{pid}")
            total_predictions += len(preds)
    return {"patients_processed": len(rows), "predictions_created": total_predictions}
