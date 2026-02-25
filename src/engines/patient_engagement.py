"""
Module 10 – Patient Engagement & Experience
Education, reminders, satisfaction tracking, shared decision-making.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

EDUCATION_LIBRARY: Dict[str, Dict[str, Any]] = {
    "diabetes_basics": {
        "topic": "Understanding Diabetes", "reading_level": "6th grade",
        "format": "pdf", "conditions": ["E11", "E10"],
        "summary": "Covers blood sugar management, diet, exercise, and medication basics.",
    },
    "heart_failure_self_care": {
        "topic": "Living with Heart Failure", "reading_level": "8th grade",
        "format": "pdf", "conditions": ["I50"],
        "summary": "Daily weight monitoring, fluid restriction, medication adherence, when to call your doctor.",
    },
    "copd_action_plan": {
        "topic": "COPD Action Plan", "reading_level": "6th grade",
        "format": "pdf", "conditions": ["J44"],
        "summary": "Green/Yellow/Red zone management, inhaler technique, when to seek emergency care.",
    },
    "post_surgery_care": {
        "topic": "After Your Surgery", "reading_level": "5th grade",
        "format": "pdf", "conditions": [],
        "summary": "Wound care, activity restrictions, pain management, follow-up instructions.",
    },
    "fall_prevention": {
        "topic": "Preventing Falls at Home", "reading_level": "5th grade",
        "format": "pdf", "conditions": [],
        "summary": "Home safety tips, exercise recommendations, medication review importance.",
    },
}


@dataclass
class EngagementScore:
    patient_id: str
    overall_score: float
    portal_usage: float
    appointment_adherence: float
    medication_adherence: float
    education_completion: float

    @property
    def risk_of_disengagement(self) -> str:
        if self.overall_score < 30:
            return "VERY_HIGH"
        if self.overall_score < 50:
            return "HIGH"
        if self.overall_score < 70:
            return "MODERATE"
        return "LOW"


class PatientEngagementEngine:
    """Drives patient engagement through education, reminders, and satisfaction tracking."""

    def __init__(self):
        self._education_lib = EDUCATION_LIBRARY
        self._reminders: List[Dict[str, Any]] = []
        self._feedback: List[Dict[str, Any]] = []

    # ------------------------------------------------------------------
    # Education recommendations
    # ------------------------------------------------------------------

    def recommend_education(
        self,
        patient_id: str,
        diagnoses: List[str],
        reading_level: str = "6th grade",
        recent_surgery: bool = False,
        fall_risk: bool = False,
    ) -> List[Dict[str, Any]]:
        materials: List[Dict[str, Any]] = []
        for key, mat in self._education_lib.items():
            if any(dx[:3] in cond for dx in diagnoses for cond in mat["conditions"]):
                materials.append({"material_id": key, **mat})
            if recent_surgery and key == "post_surgery_care":
                materials.append({"material_id": key, **mat})
            if fall_risk and key == "fall_prevention":
                materials.append({"material_id": key, **mat})
        return materials

    # ------------------------------------------------------------------
    # Appointment reminders
    # ------------------------------------------------------------------

    def schedule_reminder(
        self,
        patient_id: str,
        appointment_type: str,
        scheduled_date: str,
        provider: str,
        channels: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        channels = channels or ["sms", "email"]
        created: List[Dict[str, Any]] = []
        for ch in channels:
            reminder = {
                "patient_id": patient_id,
                "appointment_type": appointment_type,
                "scheduled_date": scheduled_date,
                "provider": provider,
                "channel": ch,
                "message": (
                    f"Reminder: You have a {appointment_type} appointment "
                    f"with {provider} on {scheduled_date}. "
                    "Please arrive 15 minutes early."
                ),
                "created_at": datetime.now().isoformat(),
            }
            self._reminders.append(reminder)
            created.append(reminder)
        return created

    # ------------------------------------------------------------------
    # Engagement scoring
    # ------------------------------------------------------------------

    @staticmethod
    def calculate_engagement(
        patient_id: str,
        portal_logins_30d: int = 0,
        kept_appointments: int = 0,
        total_appointments: int = 1,
        medication_fill_rate: float = 1.0,
        education_modules_completed: int = 0,
        education_modules_assigned: int = 1,
    ) -> EngagementScore:
        portal = min(portal_logins_30d / 4.0 * 100, 100)
        appt = (kept_appointments / total_appointments * 100) if total_appointments else 0
        med = medication_fill_rate * 100
        edu = (education_modules_completed / education_modules_assigned * 100) if education_modules_assigned else 0
        overall = round((portal * 0.2 + appt * 0.3 + med * 0.3 + edu * 0.2), 1)

        return EngagementScore(
            patient_id=patient_id,
            overall_score=overall,
            portal_usage=round(portal, 1),
            appointment_adherence=round(appt, 1),
            medication_adherence=round(med, 1),
            education_completion=round(edu, 1),
        )

    # ------------------------------------------------------------------
    # Patient feedback / HCAHPS
    # ------------------------------------------------------------------

    def record_feedback(
        self,
        patient_id: str,
        survey_type: str,
        responses: Dict[str, int],
    ) -> Dict[str, Any]:
        avg_score = sum(responses.values()) / len(responses) if responses else 0
        record = {
            "patient_id": patient_id,
            "survey_type": survey_type,
            "responses": responses,
            "avg_score": round(avg_score, 2),
            "timestamp": datetime.now().isoformat(),
        }
        self._feedback.append(record)
        return record

    def satisfaction_summary(self) -> Dict[str, Any]:
        if not self._feedback:
            return {"total_responses": 0, "avg_score": 0}
        scores = [f["avg_score"] for f in self._feedback]
        return {
            "total_responses": len(self._feedback),
            "avg_score": round(sum(scores) / len(scores), 2),
            "top_box_rate": round(sum(1 for s in scores if s >= 4) / len(scores) * 100, 1),
        }
