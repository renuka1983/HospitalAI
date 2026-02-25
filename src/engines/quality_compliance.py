"""
Module 6 – Quality & Compliance Tracking
Core measures, HAC monitoring, patient safety, regulatory compliance.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class QualityMeasure:
    measure_id: str
    measure_name: str
    category: str
    numerator: int
    denominator: int
    target: float
    period: str

    @property
    def rate(self) -> float:
        return round(self.numerator / self.denominator * 100, 1) if self.denominator else 0.0

    @property
    def gap(self) -> float:
        return round(self.rate - self.target, 1)

    @property
    def status(self) -> str:
        if self.rate >= self.target:
            return "GREEN"
        if self.rate >= self.target - 5:
            return "YELLOW"
        return "RED"


@dataclass
class SafetyEvent:
    event_id: str
    event_type: str
    patient_id: str
    severity: str
    description: str
    contributing_factors: List[str] = field(default_factory=list)
    corrective_actions: List[str] = field(default_factory=list)
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


CORE_MEASURE_DEFINITIONS = {
    "SEP-1": {"name": "Severe Sepsis / Septic Shock Bundle", "category": "sepsis", "target": 95.0},
    "SEP-3HR": {"name": "3-Hour Sepsis Bundle Compliance", "category": "sepsis", "target": 90.0},
    "STK-4": {"name": "Thrombolytic Therapy for Stroke", "category": "stroke", "target": 85.0},
    "VTE-1": {"name": "VTE Prophylaxis", "category": "vte", "target": 95.0},
    "VTE-2": {"name": "ICU VTE Prophylaxis", "category": "vte", "target": 100.0},
    "PN-6": {"name": "Initial Antibiotic Selection for Pneumonia", "category": "pneumonia", "target": 95.0},
    "AMI-7a": {"name": "Fibrinolytic Therapy within 30 min", "category": "cardiac", "target": 95.0},
    "PC-01": {"name": "Elective Delivery < 39 Weeks", "category": "obstetric", "target": 5.0},
    "READM-30": {"name": "30-Day All-Cause Readmission", "category": "readmission", "target": 9.5},
    "MORT-30": {"name": "30-Day Mortality Rate", "category": "mortality", "target": 3.0},
    "CLABSI": {"name": "Central Line Bloodstream Infection Rate", "category": "infection", "target": 0.0},
    "CAUTI": {"name": "Catheter-Associated UTI Rate", "category": "infection", "target": 0.0},
    "SSI": {"name": "Surgical Site Infection Rate", "category": "infection", "target": 0.0},
    "FALLS": {"name": "Patient Falls per 1000 Patient Days", "category": "safety", "target": 3.0},
    "HCAHPS": {"name": "HCAHPS Overall Rating (Top Box)", "category": "experience", "target": 75.0},
}


class QualityComplianceEngine:
    """Tracks clinical quality measures and generates compliance reports."""

    def __init__(self):
        self.measure_definitions = CORE_MEASURE_DEFINITIONS
        self._measures: Dict[str, QualityMeasure] = {}
        self._safety_events: List[SafetyEvent] = []

    # ------------------------------------------------------------------
    # Measure management
    # ------------------------------------------------------------------

    def update_measure(self, measure_id: str, numerator: int, denominator: int, period: str) -> QualityMeasure:
        defn = self.measure_definitions.get(measure_id)
        if not defn:
            raise ValueError(f"Unknown measure: {measure_id}")
        m = QualityMeasure(
            measure_id=measure_id,
            measure_name=defn["name"],
            category=defn["category"],
            numerator=numerator,
            denominator=denominator,
            target=defn["target"],
            period=period,
        )
        self._measures[measure_id] = m
        return m

    def get_dashboard(self, period: Optional[str] = None) -> Dict[str, Any]:
        measures = list(self._measures.values())
        if period:
            measures = [m for m in measures if m.period == period]

        compliant = sum(1 for m in measures if m.status == "GREEN")
        return {
            "period": period or "all",
            "measures": [
                {
                    "measure_id": m.measure_id,
                    "name": m.measure_name,
                    "category": m.category,
                    "rate": m.rate,
                    "target": m.target,
                    "gap": m.gap,
                    "status": m.status,
                }
                for m in measures
            ],
            "overall_compliance": round(compliant / len(measures) * 100, 1) if measures else 0,
            "priority_actions": self._identify_priorities(measures),
        }

    # ------------------------------------------------------------------
    # Safety events
    # ------------------------------------------------------------------

    def report_safety_event(
        self,
        event_type: str,
        patient_id: str,
        severity: str,
        description: str,
        contributing_factors: Optional[List[str]] = None,
    ) -> SafetyEvent:
        event = SafetyEvent(
            event_id=f"SE-{int(datetime.now().timestamp())}",
            event_type=event_type,
            patient_id=patient_id,
            severity=severity,
            description=description,
            contributing_factors=contributing_factors or [],
            corrective_actions=self._suggest_corrections(event_type),
        )
        self._safety_events.append(event)
        return event

    def get_safety_summary(
        self,
        days: int = 30,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        def _parse(value: Optional[str]) -> Optional[datetime]:
            if not value:
                return None
            try:
                return datetime.fromisoformat(value.replace("Z", "+00:00"))
            except Exception:
                return None

        start = _parse(from_date)
        end = _parse(to_date)
        if not start:
            ref = end or datetime.now()
            start = ref - timedelta(days=max(1, days))
        recent = []
        for e in self._safety_events:
            try:
                ts = datetime.fromisoformat(e.timestamp.replace("Z", "+00:00"))
            except Exception:
                continue
            if start and ts < start:
                continue
            if end and ts > end:
                continue
            recent.append(e)
        by_type: Dict[str, int] = {}
        for e in recent:
            by_type[e.event_type] = by_type.get(e.event_type, 0) + 1
        return {
            "period_days": days,
            "total_events": len(recent),
            "by_type": by_type,
            "red_events": sum(1 for e in recent if e.severity == "RED"),
        }

    # ------------------------------------------------------------------
    # Regulatory check-list
    # ------------------------------------------------------------------

    @staticmethod
    def check_cms_compliance(measures: List[QualityMeasure]) -> Dict[str, Any]:
        cms_ids = {"SEP-1", "VTE-1", "READM-30", "CLABSI", "CAUTI", "HCAHPS"}
        relevant = [m for m in measures if m.measure_id in cms_ids]
        failures = [m.measure_id for m in relevant if m.status == "RED"]
        return {
            "compliant": len(failures) == 0,
            "failures": failures,
            "risk_level": "HIGH" if len(failures) > 2 else ("MODERATE" if failures else "LOW"),
        }

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _identify_priorities(measures: List[QualityMeasure]) -> List[str]:
        actions: List[str] = []
        red = sorted([m for m in measures if m.status == "RED"], key=lambda m: m.gap)
        for m in red[:3]:
            actions.append(f"[{m.measure_id}] {m.measure_name}: {m.rate}% vs {m.target}% target (gap {m.gap}%)")
        return actions

    @staticmethod
    def _suggest_corrections(event_type: str) -> List[str]:
        suggestions = {
            "fall": ["Review fall-risk assessment", "Implement bed alarm", "PT evaluation"],
            "medication_error": ["Pharmacy review", "Double-check protocol", "Staff re-education"],
            "pressure_injury": ["Skin assessment every shift", "Reposition schedule", "Wound care consult"],
            "hac_infection": ["Review line days", "Assess removal criteria", "Infection control audit"],
        }
        return suggestions.get(event_type, ["Root cause analysis", "Department review"])
