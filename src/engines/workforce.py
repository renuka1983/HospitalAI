"""
Module 12 – Workforce & Education
Competency tracking, continuing education, performance management.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class StaffMember:
    staff_id: str
    name: str
    role: str
    department: str
    certifications: List[str] = field(default_factory=list)
    hire_date: Optional[str] = None


@dataclass
class TrainingRecord:
    record_id: str
    staff_id: str
    course_name: str
    category: str
    due_date: str
    completed_date: Optional[str] = None
    credits: float = 0.0

    @property
    def status(self) -> str:
        if self.completed_date:
            return "completed"
        if datetime.fromisoformat(self.due_date) < datetime.now():
            return "overdue"
        return "pending"


@dataclass
class PerformanceMetric:
    staff_id: str
    period: str
    patient_satisfaction: float
    quality_score: float
    productivity: float
    peer_percentile: float


class WorkforceEngine:
    """Tracks staff competency, training, and performance."""

    def __init__(self):
        self._staff: Dict[str, StaffMember] = {}
        self._training: List[TrainingRecord] = []
        self._performance: List[PerformanceMetric] = []

    # ------------------------------------------------------------------
    # Staff registry
    # ------------------------------------------------------------------

    def register_staff(self, staff_id: str, name: str, role: str, department: str,
                       certifications: Optional[List[str]] = None) -> StaffMember:
        member = StaffMember(
            staff_id=staff_id, name=name, role=role,
            department=department, certifications=certifications or [],
            hire_date=datetime.now().isoformat(),
        )
        self._staff[staff_id] = member
        return member

    def get_staff(self, staff_id: str) -> Optional[StaffMember]:
        return self._staff.get(staff_id)

    # ------------------------------------------------------------------
    # Training management
    # ------------------------------------------------------------------

    def assign_training(self, staff_id: str, course_name: str, category: str,
                        due_date: str, credits: float = 1.0) -> TrainingRecord:
        rec = TrainingRecord(
            record_id=f"TR-{int(datetime.now().timestamp())}-{staff_id[:4]}",
            staff_id=staff_id,
            course_name=course_name,
            category=category,
            due_date=due_date,
            credits=credits,
        )
        self._training.append(rec)
        return rec

    def complete_training(self, record_id: str) -> Optional[TrainingRecord]:
        for rec in self._training:
            if rec.record_id == record_id:
                rec.completed_date = datetime.now().isoformat()
                return rec
        return None

    def get_training_status(self, staff_id: str) -> Dict[str, Any]:
        records = [t for t in self._training if t.staff_id == staff_id]
        return {
            "staff_id": staff_id,
            "total_assigned": len(records),
            "completed": sum(1 for t in records if t.status == "completed"),
            "overdue": sum(1 for t in records if t.status == "overdue"),
            "pending": sum(1 for t in records if t.status == "pending"),
            "total_credits_earned": sum(t.credits for t in records if t.status == "completed"),
            "records": [
                {"course": t.course_name, "status": t.status, "due": t.due_date}
                for t in records
            ],
        }

    def overdue_training_report(self) -> List[Dict[str, Any]]:
        overdue = [t for t in self._training if t.status == "overdue"]
        results = []
        for t in overdue:
            staff = self._staff.get(t.staff_id)
            results.append({
                "staff_id": t.staff_id,
                "staff_name": staff.name if staff else "Unknown",
                "department": staff.department if staff else "Unknown",
                "course": t.course_name,
                "due_date": t.due_date,
                "days_overdue": (datetime.now() - datetime.fromisoformat(t.due_date)).days,
            })
        return sorted(results, key=lambda x: x["days_overdue"], reverse=True)

    # ------------------------------------------------------------------
    # Performance management
    # ------------------------------------------------------------------

    def record_performance(self, staff_id: str, period: str,
                           patient_satisfaction: float, quality_score: float,
                           productivity: float, peer_percentile: float) -> PerformanceMetric:
        metric = PerformanceMetric(
            staff_id=staff_id, period=period,
            patient_satisfaction=patient_satisfaction,
            quality_score=quality_score,
            productivity=productivity,
            peer_percentile=peer_percentile,
        )
        self._performance.append(metric)
        return metric

    def get_performance_summary(self, staff_id: str) -> Dict[str, Any]:
        records = [p for p in self._performance if p.staff_id == staff_id]
        if not records:
            return {"staff_id": staff_id, "records": 0}

        latest = records[-1]
        return {
            "staff_id": staff_id,
            "periods_tracked": len(records),
            "latest": {
                "period": latest.period,
                "patient_satisfaction": latest.patient_satisfaction,
                "quality_score": latest.quality_score,
                "productivity": latest.productivity,
                "peer_percentile": latest.peer_percentile,
            },
            "trend": "improving" if len(records) > 1 and records[-1].quality_score > records[-2].quality_score else "stable",
        }

    # ------------------------------------------------------------------
    # Department analytics
    # ------------------------------------------------------------------

    def department_summary(self, department: str) -> Dict[str, Any]:
        staff = [s for s in self._staff.values() if s.department == department]
        staff_ids = {s.staff_id for s in staff}
        training = [t for t in self._training if t.staff_id in staff_ids]

        return {
            "department": department,
            "total_staff": len(staff),
            "by_role": self._count_by(staff, "role"),
            "training_completion_rate": round(
                sum(1 for t in training if t.status == "completed") / len(training) * 100, 1
            ) if training else 0,
            "overdue_trainings": sum(1 for t in training if t.status == "overdue"),
        }

    @staticmethod
    def _count_by(items: list, attr: str) -> Dict[str, int]:
        counts: Dict[str, int] = {}
        for item in items:
            key = getattr(item, attr, "unknown")
            counts[key] = counts.get(key, 0) + 1
        return counts
