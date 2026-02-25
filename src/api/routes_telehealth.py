"""API routes for Module 11 – Telehealth."""

from typing import Optional
from fastapi import APIRouter
from pydantic import BaseModel
from src.engines.telehealth import TelehealthEngine

router = APIRouter()
engine = TelehealthEngine()


class SessionSchedule(BaseModel):
    patient_id: str
    provider_id: str
    session_type: str
    scheduled_time: str
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


class SessionComplete(BaseModel):
    session_id: str
    duration: int
    notes: str
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


class RPMInput(BaseModel):
    patient_id: str
    device_type: str
    reading_type: str
    value: float
    unit: str
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


@router.post("/sessions/schedule")
async def schedule_session(req: SessionSchedule):
    s = engine.schedule_session(req.patient_id, req.provider_id, req.session_type, req.scheduled_time)
    return {"session_id": s.session_id, "status": s.status}


@router.post("/sessions/complete")
async def complete_session(req: SessionComplete):
    s = engine.complete_session(req.session_id, req.duration, req.notes)
    if not s:
        return {"error": "Session not found"}
    return {"session_id": s.session_id, "status": s.status, "duration": s.duration_minutes}


@router.get("/sessions/upcoming")
async def upcoming_sessions(provider_id: Optional[str] = None, from_date: Optional[str] = None, to_date: Optional[str] = None, days: Optional[int] = None):
    sessions = engine.get_upcoming_sessions(provider_id)
    return [
        {"session_id": s.session_id, "patient_id": s.patient_id, "time": s.scheduled_time, "type": s.session_type}
        for s in sessions
    ]


@router.post("/rpm/reading")
async def record_rpm(req: RPMInput):
    r = engine.record_reading(req.patient_id, req.device_type, req.reading_type, req.value, req.unit)
    return {
        "patient_id": r.patient_id,
        "reading_type": r.reading_type,
        "value": r.value,
        "alert_triggered": r.alert_triggered,
        "alert_severity": r.alert_severity,
    }


@router.get("/rpm/summary/{patient_id}")
async def rpm_summary(patient_id: str, days: int = 7, from_date: Optional[str] = None, to_date: Optional[str] = None):
    payload = engine.patient_rpm_summary(patient_id, days=days, from_date=from_date, to_date=to_date)
    payload["time_filter"] = {"from_date": from_date, "to_date": to_date, "days": days}
    return payload


@router.get("/utilisation")
async def utilisation(days: Optional[int] = None, from_date: Optional[str] = None, to_date: Optional[str] = None):
    payload = engine.utilisation_report(days=days or 30, from_date=from_date, to_date=to_date)
    payload["time_filter"] = {"from_date": from_date, "to_date": to_date, "days": days}
    return payload
