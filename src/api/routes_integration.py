"""API routes for Module 14 – Data Integration."""

from typing import Any, Dict, List, Optional
from fastapi import APIRouter
from pydantic import BaseModel
from src.engines.data_integration import DataIntegrationEngine, PatientIdentity

router = APIRouter()
engine = DataIntegrationEngine()


class HL7Input(BaseModel):
    raw_message: str
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


class MPIInput(BaseModel):
    patient_id: str
    mrn: str
    first_name: str
    last_name: str
    dob: str
    gender: str
    ssn_last4: Optional[str] = None
    source_system: str = "EHR"
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


class DataQualityInput(BaseModel):
    source: str
    records: List[Dict[str, Any]]
    required_fields: List[str]
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


@router.post("/hl7/parse")
async def parse_hl7(req: HL7Input):
    msg = engine.parse_hl7_message(req.raw_message)
    return {
        "message_type": msg.message_type,
        "event_type": msg.event_type,
        "patient_id": msg.patient_id,
        "parsed_data": msg.parsed_data,
    }


@router.post("/mpi/register")
async def register_patient(req: MPIInput):
    identity = PatientIdentity(
        patient_id=req.patient_id, mrn=req.mrn,
        first_name=req.first_name, last_name=req.last_name,
        dob=req.dob, gender=req.gender,
        ssn_last4=req.ssn_last4, source_system=req.source_system,
    )
    matched_id, is_dup = engine.add_to_mpi(identity)
    return {"patient_id": matched_id, "is_duplicate": is_dup}


@router.get("/mpi/search")
async def search_mpi(last_name: str, dob: str, from_date: Optional[str] = None, to_date: Optional[str] = None, days: Optional[int] = None):
    results = engine.search_mpi(last_name, dob)
    return [
        {"patient_id": p.patient_id, "name": f"{p.first_name} {p.last_name}", "dob": p.dob}
        for p in results
    ]


@router.post("/data-quality/check")
async def data_quality_check(req: DataQualityInput):
    report = engine.run_quality_check(req.source, req.records, req.required_fields)
    return {
        "source": report.source,
        "total_records": report.total_records,
        "valid_records": report.valid_records,
        "completeness": report.completeness,
        "accuracy": report.accuracy,
        "issue_count": len(report.issues),
    }


@router.get("/data-quality/summary")
async def data_quality_summary(from_date: Optional[str] = None, to_date: Optional[str] = None, days: Optional[int] = None):
    payload = engine.quality_summary()
    payload["time_filter"] = {"from_date": from_date, "to_date": to_date, "days": days}
    return payload
