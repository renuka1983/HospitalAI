"""API routes for Module 10 – Patient Engagement."""

from typing import Dict, List, Optional
from fastapi import APIRouter
from pydantic import BaseModel
from src.engines.patient_engagement import PatientEngagementEngine

router = APIRouter()
engine = PatientEngagementEngine()


class EducationRequest(BaseModel):
    patient_id: str
    diagnoses: List[str]
    reading_level: str = "6th grade"
    recent_surgery: bool = False
    fall_risk: bool = False
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


class ReminderRequest(BaseModel):
    patient_id: str
    appointment_type: str
    scheduled_date: str
    provider: str
    channels: Optional[List[str]] = None
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


class EngagementInput(BaseModel):
    patient_id: str
    portal_logins_30d: int = 0
    kept_appointments: int = 0
    total_appointments: int = 1
    medication_fill_rate: float = 1.0
    education_modules_completed: int = 0
    education_modules_assigned: int = 1
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


class FeedbackInput(BaseModel):
    patient_id: str
    survey_type: str
    responses: Dict[str, int]
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


@router.post("/education")
async def recommend_education(req: EducationRequest):
    return engine.recommend_education(
        req.patient_id, req.diagnoses, req.reading_level, req.recent_surgery, req.fall_risk,
    )


@router.post("/reminders")
async def schedule_reminder(req: ReminderRequest):
    return engine.schedule_reminder(
        req.patient_id, req.appointment_type, req.scheduled_date, req.provider, req.channels,
    )


@router.post("/engagement-score")
async def engagement_score(req: EngagementInput):
    result = engine.calculate_engagement(
        req.patient_id, req.portal_logins_30d, req.kept_appointments,
        req.total_appointments, req.medication_fill_rate,
        req.education_modules_completed, req.education_modules_assigned,
    )
    return {
        "patient_id": result.patient_id,
        "overall_score": result.overall_score,
        "portal_usage": result.portal_usage,
        "appointment_adherence": result.appointment_adherence,
        "medication_adherence": result.medication_adherence,
        "education_completion": result.education_completion,
        "risk_of_disengagement": result.risk_of_disengagement,
    }


@router.post("/feedback")
async def record_feedback(req: FeedbackInput):
    return engine.record_feedback(req.patient_id, req.survey_type, req.responses)


@router.get("/satisfaction")
async def satisfaction_summary(from_date: Optional[str] = None, to_date: Optional[str] = None, days: Optional[int] = None):
    payload = engine.satisfaction_summary()
    payload["time_filter"] = {"from_date": from_date, "to_date": to_date, "days": days}
    return payload
