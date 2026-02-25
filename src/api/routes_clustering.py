"""API routes for Module 2 – Patient Clustering."""

from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from src.services.clustering_runtime import (
    CLUSTER_METHODS,
    get_cluster_patients,
    get_snapshot,
    refresh_all_methods,
)

router = APIRouter()


@router.get("/clusters")
async def list_clusters(method: str = Query("kmeans"), from_date: Optional[str] = Query(None), to_date: Optional[str] = Query(None), days: Optional[int] = Query(None)):
    if method not in CLUSTER_METHODS:
        raise HTTPException(status_code=400, detail=f"method must be one of {CLUSTER_METHODS}")
    snap = get_snapshot(method)
    return {
        "method": method,
        "time_filter": {"from_date": from_date, "to_date": to_date, "days": days},
        "last_refreshed_at": snap["last_refreshed_at"],
        "status": snap.get("status", "ok"),
        "row_count": snap.get("row_count", 0),
        "silhouette_score": snap.get("silhouette_score"),
        "clusters": [
            {
                "cluster_id": c["cluster_id"],
                "name": c["name"],
                "size": c["size"],
                "characteristics": c["characteristics"],
                "outcomes": c["outcomes"],
            }
            for c in snap.get("clusters", [])
        ],
    }


@router.get("/clusters/{cluster_id}/patients")
async def cluster_patients(cluster_id: int, method: str = Query("kmeans"), from_date: Optional[str] = Query(None), to_date: Optional[str] = Query(None), days: Optional[int] = Query(None)):
    if method not in CLUSTER_METHODS:
        raise HTTPException(status_code=400, detail=f"method must be one of {CLUSTER_METHODS}")
    snap = get_snapshot(method)
    rows = get_cluster_patients(method, cluster_id)
    return {
        "method": method,
        "time_filter": {"from_date": from_date, "to_date": to_date, "days": days},
        "cluster_id": cluster_id,
        "cluster_name": next((c["name"] for c in snap.get("clusters", []) if int(c["cluster_id"]) == int(cluster_id)), None),
        "last_refreshed_at": snap["last_refreshed_at"],
        "patients": rows,
    }


@router.post("/clusters/refresh")
async def refresh_clusters(method: Optional[str] = Query(None)):
    if method is None:
        return {"results": refresh_all_methods()}
    if method not in CLUSTER_METHODS:
        raise HTTPException(status_code=400, detail=f"method must be one of {CLUSTER_METHODS}")
    snap = get_snapshot(method=method)  # ensures cache exists
    fresh = refresh_all_methods()[method]
    return {"previous": snap["last_refreshed_at"], "result": fresh}
