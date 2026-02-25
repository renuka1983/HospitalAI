"""API routes for Module 8 – Infection Control."""

from typing import List, Optional
from fastapi import APIRouter
from pydantic import BaseModel
from src.engines.infection_control import InfectionControlEngine

router = APIRouter()
engine = InfectionControlEngine()


class InfectionReport(BaseModel):
    infection_type: str
    patient_id: str
    unit: str
    organism: Optional[str] = None
    risk_factors: List[str] = []
    antibiotic: Optional[str] = None
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


class AntimicrobialInput(BaseModel):
    patient_id: str
    current_antibiotics: List[str]
    days_on_therapy: int
    culture_result: Optional[str] = None
    is_empiric: bool = True
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


@router.post("/report")
async def report_infection(req: InfectionReport):
    event = engine.report_infection(
        infection_type=req.infection_type,
        patient_id=req.patient_id,
        unit=req.unit,
        organism=req.organism,
        risk_factors=req.risk_factors,
        antibiotic=req.antibiotic,
    )
    return {"event_id": event.event_id, "infection_type": event.infection_type}


@router.get("/surveillance")
async def surveillance(days: int = 30, from_date: Optional[str] = None, to_date: Optional[str] = None):
    payload = engine.surveillance_summary(days=days, from_date=from_date, to_date=to_date)
    payload["time_filter"] = {"from_date": from_date, "to_date": to_date, "days": days}
    return payload


@router.get("/outbreaks")
async def detect_outbreaks(window_days: int = 14, from_date: Optional[str] = None, to_date: Optional[str] = None):
    alerts = engine.detect_outbreaks(window_days=window_days, from_date=from_date, to_date=to_date)
    return [
        {
            "alert_id": a.alert_id,
            "infection_type": a.infection_type,
            "unit": a.affected_unit,
            "case_count": a.case_count,
            "severity": a.severity,
            "actions": a.recommended_actions,
        }
        for a in alerts
    ]


@router.post("/antimicrobial-review")
async def antimicrobial_review(req: AntimicrobialInput):
    return engine.antimicrobial_review(
        patient_id=req.patient_id,
        current_antibiotics=req.current_antibiotics,
        days_on_therapy=req.days_on_therapy,
        culture_result=req.culture_result,
        is_empiric=req.is_empiric,
    )


@router.get("/contacts/{patient_id}")
async def trace_contacts(patient_id: str, days: Optional[int] = None, from_date: Optional[str] = None, to_date: Optional[str] = None):
    return engine.trace_contacts(
        patient_id=patient_id,
        days=days or 30,
        from_date=from_date,
        to_date=to_date,
    )
