"""API routes for Module 4 – Patient Monitoring."""

from typing import List
from fastapi import APIRouter
from src.models.schemas import MonitoringRequest, ClinicalAlertResponse
from src.engines.patient_monitoring import PatientMonitoringEngine

router = APIRouter()
engine = PatientMonitoringEngine()


@router.post("/check", response_model=List[ClinicalAlertResponse])
async def monitor_patient(req: MonitoringRequest):
    alerts = engine.monitor_patient(
        patient_id=req.patient_id,
        vitals=req.vitals,
        labs=req.labs,
        clinical_context=req.clinical_context,
    )
    return [
        ClinicalAlertResponse(
            alert_id=a.alert_id,
            patient_id=a.patient_id,
            alert_type=a.alert_type,
            severity=a.severity,
            message=a.message,
            clinical_values=a.clinical_values,
            recommended_actions=a.recommended_actions,
        )
        for a in alerts
    ]


@router.post("/news-score")
async def calculate_news(vitals: dict):
    score = engine.calculate_news(vitals)
    return {"news_score": score, "risk_level": "RED" if score >= 7 else ("YELLOW" if score >= 4 else "GREEN")}
