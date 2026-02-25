"""API routes for Module 12 – Workforce."""

from typing import List, Optional
from fastapi import APIRouter
from pydantic import BaseModel
from src.engines.workforce import WorkforceEngine

router = APIRouter()
engine = WorkforceEngine()


class StaffInput(BaseModel):
    staff_id: str
    name: str
    role: str
    department: str
    certifications: List[str] = []
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


class TrainingAssign(BaseModel):
    staff_id: str
    course_name: str
    category: str
    due_date: str
    credits: float = 1.0
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


class PerformanceInput(BaseModel):
    staff_id: str
    period: str
    patient_satisfaction: float
    quality_score: float
    productivity: float
    peer_percentile: float
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


@router.post("/staff/register")
async def register_staff(req: StaffInput):
    s = engine.register_staff(req.staff_id, req.name, req.role, req.department, req.certifications)
    return {"staff_id": s.staff_id, "name": s.name}


@router.get("/staff/{staff_id}")
async def get_staff(staff_id: str):
    s = engine.get_staff(staff_id)
    if not s:
        return {"error": "Staff not found"}
    return {"staff_id": s.staff_id, "name": s.name, "role": s.role, "department": s.department}


@router.post("/training/assign")
async def assign_training(req: TrainingAssign):
    t = engine.assign_training(req.staff_id, req.course_name, req.category, req.due_date, req.credits)
    return {"record_id": t.record_id, "status": t.status}


@router.post("/training/complete/{record_id}")
async def complete_training(record_id: str):
    t = engine.complete_training(record_id)
    if not t:
        return {"error": "Training record not found"}
    return {"record_id": t.record_id, "status": t.status}


@router.get("/training/status/{staff_id}")
async def training_status(staff_id: str, from_date: Optional[str] = None, to_date: Optional[str] = None, days: Optional[int] = None):
    payload = engine.get_training_status(staff_id)
    payload["time_filter"] = {"from_date": from_date, "to_date": to_date, "days": days}
    return payload


@router.get("/training/overdue")
async def overdue_report(from_date: Optional[str] = None, to_date: Optional[str] = None, days: Optional[int] = None):
    payload = engine.overdue_training_report()
    if isinstance(payload, dict):
        payload["time_filter"] = {"from_date": from_date, "to_date": to_date, "days": days}
        return payload
    return {"items": payload, "time_filter": {"from_date": from_date, "to_date": to_date, "days": days}}


@router.post("/performance/record")
async def record_performance(req: PerformanceInput):
    engine.record_performance(
        req.staff_id, req.period, req.patient_satisfaction,
        req.quality_score, req.productivity, req.peer_percentile,
    )
    return {"status": "recorded"}


@router.get("/performance/{staff_id}")
async def get_performance(staff_id: str, from_date: Optional[str] = None, to_date: Optional[str] = None, days: Optional[int] = None):
    payload = engine.get_performance_summary(staff_id)
    payload["time_filter"] = {"from_date": from_date, "to_date": to_date, "days": days}
    return payload


@router.get("/department/{department}")
async def department_summary(department: str, from_date: Optional[str] = None, to_date: Optional[str] = None, days: Optional[int] = None):
    payload = engine.department_summary(department)
    payload["time_filter"] = {"from_date": from_date, "to_date": to_date, "days": days}
    return payload
