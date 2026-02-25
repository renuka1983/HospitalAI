"""Runtime clustering service with daily refresh and drill-down support."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import numpy as np
from sklearn.cluster import AgglomerativeClustering, DBSCAN, KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from src.services.database import in_memory_store

CLUSTER_METHODS = ["kmeans", "hierarchical", "dbscan"]
_CACHE: Dict[str, Dict[str, Any]] = {}
_SCHEDULER_TASK: Optional[asyncio.Task] = None
_RUNNING = False


def _now() -> datetime:
    return datetime.now()


def _risk_tier(score: float) -> str:
    if score >= 0.8:
        return "CRITICAL"
    if score >= 0.6:
        return "HIGH"
    if score >= 0.35:
        return "MODERATE"
    return "LOW"


def _build_features(records: List[Dict[str, Any]]) -> tuple[np.ndarray, List[str], List[str]]:
    feature_keys = [
        "age",
        "bmi",
        "hba1c",
        "systolic_bp",
        "risk_score",
        "chronic_conditions",
        "prior_admissions_12m",
        "los",
        "medication_adherence",
    ]
    rows = []
    ids = []
    for r in records:
        rows.append([float(r.get(k, 0) or 0) for k in feature_keys])
        ids.append(r["patient_id"])
    return np.array(rows, dtype=float), feature_keys, ids


def _fit_labels(x_scaled: np.ndarray, method: str) -> np.ndarray:
    n = x_scaled.shape[0]
    if n < 2:
        return np.zeros((n,), dtype=int)
    if method == "kmeans":
        k = min(5, max(2, int(np.sqrt(n / 2))))
        model = KMeans(n_clusters=k, random_state=42, n_init=10)
        return model.fit_predict(x_scaled)
    if method == "hierarchical":
        k = min(5, max(2, int(np.sqrt(n / 2))))
        model = AgglomerativeClustering(n_clusters=k)
        return model.fit_predict(x_scaled)
    # dbscan
    model = DBSCAN(eps=1.1, min_samples=max(5, int(n * 0.01)))
    labels = model.fit_predict(x_scaled)
    # if everything is noise, fallback to single cluster
    if np.all(labels == -1):
        labels = np.zeros((n,), dtype=int)
    return labels


def _cluster_name(cluster_id: int, members: List[Dict[str, Any]]) -> str:
    if cluster_id == -1:
        return "Noise / Outliers"
    avg_age = np.mean([float(m.get("age", 0) or 0) for m in members]) if members else 0
    avg_risk = np.mean([float(m.get("risk_score", 0) or 0) for m in members]) if members else 0
    if avg_risk >= 0.75:
        return "High Risk Complex"
    if avg_age >= 75:
        return "Elderly Multi-Chronic"
    if avg_age < 40 and avg_risk < 0.4:
        return "Young Stable"
    if avg_risk < 0.45:
        return "Moderate Stable"
    return "Chronic Managed"


def _latest_vitals_score(patient: Dict[str, Any]) -> float:
    hr = float(patient.get("heart_rate", 75) or 75)
    sbp = float(patient.get("systolic_bp", 120) or 120)
    spo2 = float(patient.get("oxygen_saturation", 97) or 97)
    lact = float(patient.get("lactate", 1.2) or 1.2)
    score = 0.35 * min(1.0, max(0.0, (hr - 50) / 100.0))
    score += 0.25 * min(1.0, max(0.0, (130 - sbp) / 60.0))
    score += 0.2 * min(1.0, max(0.0, (98 - spo2) / 10.0))
    score += 0.2 * min(1.0, max(0.0, lact / 4.0))
    return round(max(0.0, min(1.0, score)), 3)


def build_snapshot(method: str) -> Dict[str, Any]:
    if method not in CLUSTER_METHODS:
        raise ValueError(f"Unsupported method: {method}")
    records = in_memory_store.find("patient_records")
    if not records:
        return {
            "method": method,
            "last_refreshed_at": _now().isoformat(),
            "clusters": [],
            "silhouette_score": None,
            "row_count": 0,
            "status": "empty",
        }
    x, feature_keys, patient_ids = _build_features(records)
    scaler = StandardScaler()
    x_scaled = scaler.fit_transform(x)
    labels = _fit_labels(x_scaled, method)

    # silhouette where valid
    unique_labels = set(labels.tolist())
    sil = None
    valid_labels = [l for l in unique_labels if l != -1]
    if len(valid_labels) >= 2 and len(records) >= 5:
        try:
            sil = float(silhouette_score(x_scaled, labels))
        except Exception:
            sil = None

    by_id = {r["patient_id"]: r for r in records}
    clusters = []
    patient_cluster_map: Dict[str, int] = {}
    for cid in sorted(unique_labels):
        member_ids = [pid for pid, lbl in zip(patient_ids, labels) if int(lbl) == int(cid)]
        members = [by_id[mid] for mid in member_ids]
        for mid in member_ids:
            patient_cluster_map[mid] = int(cid)
        if not members:
            continue
        characteristics = {
            "avg_age": round(float(np.mean([m.get("age", 0) or 0 for m in members])), 2),
            "avg_risk_score": round(float(np.mean([m.get("risk_score", 0) or 0 for m in members])), 3),
            "avg_hba1c": round(float(np.mean([m.get("hba1c", 0) or 0 for m in members])), 2),
            "avg_los": round(float(np.mean([m.get("los", 0) or 0 for m in members])), 2),
        }
        outcomes = {
            "avg_readmission_proxy": round(float(np.mean([1.0 if (m.get("prior_admissions_12m", 0) or 0) >= 2 else 0.0 for m in members])), 3),
            "avg_adherence": round(float(np.mean([m.get("medication_adherence", 0.8) or 0.8 for m in members])), 3),
        }
        clusters.append({
            "cluster_id": int(cid),
            "name": _cluster_name(int(cid), members),
            "size": len(members),
            "characteristics": characteristics,
            "outcomes": outcomes,
            "member_ids": member_ids,
        })

    snapshot = {
        "method": method,
        "last_refreshed_at": _now().isoformat(),
        "clusters": clusters,
        "silhouette_score": sil,
        "row_count": len(records),
        "status": "ok",
        "patient_cluster_map": patient_cluster_map,
    }
    _CACHE[method] = snapshot
    return snapshot


def get_snapshot(method: str) -> Dict[str, Any]:
    snap = _CACHE.get(method)
    if not snap:
        return build_snapshot(method)
    # lazy daily freshness check
    last = datetime.fromisoformat(snap["last_refreshed_at"])
    if last.date() < _now().date():
        return build_snapshot(method)
    return snap


def get_cluster_patients(method: str, cluster_id: int) -> List[Dict[str, Any]]:
    snap = get_snapshot(method)
    cluster = next((c for c in snap["clusters"] if int(c["cluster_id"]) == int(cluster_id)), None)
    if not cluster:
        return []
    by_id = {r["patient_id"]: r for r in in_memory_store.find("patient_records")}
    rows = []
    for pid in cluster["member_ids"]:
        p = by_id.get(pid)
        if not p:
            continue
        rows.append({
            "patient_id": p["patient_id"],
            "name": f"{p.get('first_name','')} {p.get('last_name','')}".strip(),
            "age": p.get("age"),
            "gender": p.get("gender"),
            "risk_tier": p.get("risk_tier") or _risk_tier(float(p.get("risk_score", 0.4) or 0.4)),
            "chronic_conditions": p.get("chronic_conditions"),
            "last_admission": p.get("admission_date"),
            "los": p.get("los"),
            "latest_vitals_score": _latest_vitals_score(p),
        })
    rows.sort(key=lambda x: (x["latest_vitals_score"], x["age"] or 0), reverse=True)
    return rows


def refresh_all_methods() -> Dict[str, Any]:
    out = {}
    for m in CLUSTER_METHODS:
        try:
            out[m] = build_snapshot(m)
        except Exception as exc:
            out[m] = {"method": m, "status": "error", "error": str(exc), "last_refreshed_at": _now().isoformat()}
    return out


def _seconds_until_next_0005(now: datetime) -> float:
    target = now.replace(hour=0, minute=5, second=0, microsecond=0)
    if now >= target:
        target = target + timedelta(days=1)
    return max(1.0, (target - now).total_seconds())


async def _scheduler_loop() -> None:
    global _RUNNING
    while _RUNNING:
        await asyncio.sleep(_seconds_until_next_0005(_now()))
        if not _RUNNING:
            break
        refresh_all_methods()


async def start_clustering_scheduler() -> None:
    global _RUNNING, _SCHEDULER_TASK
    if _RUNNING:
        return
    # Initial refresh on startup.
    refresh_all_methods()
    _RUNNING = True
    _SCHEDULER_TASK = asyncio.create_task(_scheduler_loop(), name="clustering-daily-refresh")


async def stop_clustering_scheduler() -> None:
    global _RUNNING, _SCHEDULER_TASK
    _RUNNING = False
    if _SCHEDULER_TASK:
        _SCHEDULER_TASK.cancel()
        try:
            await _SCHEDULER_TASK
        except asyncio.CancelledError:
            pass
        _SCHEDULER_TASK = None
