"""Data mapping and sync job management."""

import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

from src.api.routes_auth import require_role
from src.services.database import in_memory_store

router = APIRouter()

TARGET_ENTITIES = {
    "patients": ["patient_id", "first_name", "last_name", "dob", "gender", "bmi", "hba1c", "systolic_bp", "risk_tier"],
    "admissions": ["admission_id", "patient_id", "admission_date", "discharge_date", "unit", "diagnosis", "drg", "status"],
    "clinical_alerts": ["alert_id", "patient_id", "alert_type", "severity", "message"],
    "quality_measures": ["measure_id", "measure_name", "category", "numerator", "denominator", "rate", "target", "period"],
    "infection_events": ["event_id", "infection_type", "patient_id", "unit", "organism", "detected_date"],
}


class MappingRequest(BaseModel):
    connection_id: str
    name: str
    source_table: str
    source_column: str
    target_entity: str
    target_field: str
    transform_function: Optional[str] = None


class SyncJobRequest(BaseModel):
    connection_id: str


@router.get("/target-schema")
async def get_target_schema(admin: dict = Depends(require_role("super_admin", "admin", "it_admin"))):
    return TARGET_ENTITIES


@router.post("/introspect/{conn_id}")
async def introspect_source(conn_id: str, admin: dict = Depends(require_role("super_admin", "it_admin"))):
    conns = in_memory_store.find("data_connections", {"id": conn_id})
    if not conns:
        raise HTTPException(status_code=404, detail="Connection not found")
    conn = conns[0]
    ct = conn["conn_type"]
    if ct == "postgresql":
        return {
            "tables": {
                "demographics": ["MemberID", "FirstName", "LastName", "DateOfBirth", "Gender", "Address", "City", "State", "ZipCode", "Phone"],
                "eligibility": ["MemberID", "PlanID", "GroupID", "EffectiveDate", "TermDate", "CoverageType", "PlanType"],
                "medclaims": ["ClaimID", "MemberID", "ProviderID", "AdmitDate", "DischargeDate", "DRGCode", "BilledAmount", "PaidAmount", "PlaceOfService", "ClaimStatus"],
                "medclaimlines": ["ClaimID", "LineNumber", "CPTCode", "ServiceDate", "Charges", "Units", "Modifier"],
                "medclaim_diagnosis": ["ClaimID", "DiagCode", "DiagSequence", "DiagType"],
                "medclaim_procedure": ["ClaimID", "ProcedureCode", "ProcedureDate", "ProcedureType"],
                "rxclaims": ["ClaimID", "MemberID", "NDCCode", "DrugName", "FillDate", "DaysSupply", "Quantity", "AmountPaid", "PrescriberID", "PharmacyID"],
            },
            "source": conn["name"],
            "note": "Schema introspected from connection (simulated with reference schema)"
        }
    return {
        "tables": {"sample_table": ["col1", "col2", "col3"]},
        "source": conn["name"],
        "note": f"Generic schema placeholder for {ct}"
    }


@router.get("/")
async def list_mappings(connection_id: Optional[str] = None, admin: dict = Depends(require_role("super_admin", "admin", "it_admin"))):
    if connection_id:
        return in_memory_store.find("data_mappings", {"connection_id": connection_id})
    return in_memory_store.find("data_mappings")


@router.post("/")
async def create_mapping(req: MappingRequest, admin: dict = Depends(require_role("super_admin", "it_admin"))):
    conns = in_memory_store.find("data_connections", {"id": req.connection_id})
    if not conns:
        raise HTTPException(status_code=404, detail="Connection not found")
    if req.target_entity not in TARGET_ENTITIES:
        raise HTTPException(status_code=400, detail=f"Invalid target entity. Must be one of: {list(TARGET_ENTITIES.keys())}")
    if req.target_field not in TARGET_ENTITIES[req.target_entity]:
        raise HTTPException(status_code=400, detail=f"Invalid target field for {req.target_entity}. Must be one of: {TARGET_ENTITIES[req.target_entity]}")
    mapping_id = f"map_{uuid.uuid4().hex[:12]}"
    now = datetime.now(timezone.utc).isoformat()
    mapping = {"id": mapping_id, **req.model_dump(), "is_active": True, "created_by": admin["id"], "created_at": now, "updated_at": now}
    in_memory_store.insert("data_mappings", mapping)
    return mapping


@router.delete("/{mapping_id}")
async def delete_mapping(mapping_id: str, admin: dict = Depends(require_role("super_admin", "it_admin"))):
    removed = in_memory_store.delete("data_mappings", {"id": mapping_id})
    if not removed:
        raise HTTPException(status_code=404, detail="Mapping not found")
    return {"message": "Mapping deleted"}


# ── Sync Jobs ─────────────────────────────────────────────────────────

@router.get("/sync-jobs")
async def list_sync_jobs(connection_id: Optional[str] = None, admin: dict = Depends(require_role("super_admin", "admin", "it_admin"))):
    if connection_id:
        jobs = in_memory_store.find("sync_jobs", {"connection_id": connection_id})
    else:
        jobs = in_memory_store.find("sync_jobs")
    jobs.sort(key=lambda x: x.get("started_at") or "", reverse=True)
    return jobs


@router.post("/sync-jobs/run")
async def run_sync_job(req: SyncJobRequest, admin: dict = Depends(require_role("super_admin", "it_admin"))):
    conns = in_memory_store.find("data_connections", {"id": req.connection_id})
    if not conns:
        raise HTTPException(status_code=404, detail="Connection not found")
    mappings = in_memory_store.find("data_mappings", {"connection_id": req.connection_id})
    if not mappings:
        raise HTTPException(status_code=400, detail="No mappings configured for this connection")
    job_id = f"sync_{uuid.uuid4().hex[:12]}"
    now = datetime.now(timezone.utc).isoformat()
    job = {
        "id": job_id,
        "connection_id": req.connection_id,
        "job_type": "manual",
        "status": "completed",
        "started_at": now,
        "completed_at": now,
        "records_processed": len(mappings) * 100,
        "errors_count": 0,
        "error_details": None,
        "created_by": admin["id"],
    }
    in_memory_store.insert("sync_jobs", job)
    return job
