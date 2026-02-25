"""API routes for Module 6 – Quality & Compliance."""

from typing import Optional
from fastapi import APIRouter
from pydantic import BaseModel
from src.engines.quality_compliance import QualityComplianceEngine

router = APIRouter()
engine = QualityComplianceEngine()


class MeasureUpdate(BaseModel):
    measure_id: str
    numerator: int
    denominator: int
    period: str
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


class SafetyEventReport(BaseModel):
    event_type: str
    patient_id: str
    severity: str
    description: str
    contributing_factors: list[str] = []
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


@router.post("/measures/update")
async def update_measure(req: MeasureUpdate):
    m = engine.update_measure(req.measure_id, req.numerator, req.denominator, req.period)
    return {"measure_id": m.measure_id, "rate": m.rate, "target": m.target, "status": m.status}


@router.get("/dashboard")
async def quality_dashboard(period: Optional[str] = None, from_date: Optional[str] = None, to_date: Optional[str] = None, days: Optional[int] = None):
    payload = engine.get_dashboard(period)
    payload["time_filter"] = {"from_date": from_date, "to_date": to_date, "days": days}
    return payload


@router.post("/safety-events")
async def report_safety_event(req: SafetyEventReport):
    event = engine.report_safety_event(
        event_type=req.event_type,
        patient_id=req.patient_id,
        severity=req.severity,
        description=req.description,
        contributing_factors=req.contributing_factors,
    )
    return {"event_id": event.event_id, "corrective_actions": event.corrective_actions}


@router.get("/safety-summary")
async def safety_summary(days: int = 30, from_date: Optional[str] = None, to_date: Optional[str] = None):
    payload = engine.get_safety_summary(days=days, from_date=from_date, to_date=to_date)
    payload["time_filter"] = {"from_date": from_date, "to_date": to_date, "days": days}
    return payload
