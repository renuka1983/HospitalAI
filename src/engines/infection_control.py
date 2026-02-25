"""
Module 8 – Infection Control & Epidemiology
HAI surveillance, outbreak detection, antimicrobial stewardship.
"""

from __future__ import annotations

import logging
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

INFECTION_BASELINES: Dict[str, float] = {
    "CLABSI": 0.8,   # per 1000 central-line days
    "CAUTI": 1.2,     # per 1000 catheter days
    "SSI": 1.5,       # per 100 procedures
    "VAP": 0.9,       # per 1000 ventilator days
    "MRSA": 0.05,     # per 1000 patient days
    "CDI": 0.6,       # per 1000 patient days
}


@dataclass
class InfectionEvent:
    event_id: str
    infection_type: str
    patient_id: str
    unit: str
    organism: Optional[str] = None
    detected_date: str = field(default_factory=lambda: datetime.now().isoformat())
    risk_factors: List[str] = field(default_factory=list)
    antibiotic: Optional[str] = None
    resolved: bool = False


@dataclass
class OutbreakAlert:
    alert_id: str
    infection_type: str
    affected_unit: str
    case_count: int
    expected_baseline: float
    severity: str
    recommended_actions: List[str]
    detected_at: str = field(default_factory=lambda: datetime.now().isoformat())


class InfectionControlEngine:
    @staticmethod
    def _window_bounds(days: int = 30, from_date: Optional[str] = None, to_date: Optional[str] = None) -> tuple[datetime, Optional[datetime]]:
        def _parse(value: Optional[str]) -> Optional[datetime]:
            if not value:
                return None
            try:
                return datetime.fromisoformat(value.replace("Z", "+00:00"))
            except Exception:
                return None

        end = _parse(to_date)
        start = _parse(from_date)
        if not start:
            ref = end or datetime.now()
            start = ref - timedelta(days=max(1, days))
        return start, end

    @classmethod
    def _is_in_window(cls, value: str, days: int = 30, from_date: Optional[str] = None, to_date: Optional[str] = None) -> bool:
        try:
            ts = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except Exception:
            return False
        start, end = cls._window_bounds(days=days, from_date=from_date, to_date=to_date)
        if ts < start:
            return False
        if end and ts > end:
            return False
        return True

    """Surveillance, outbreak detection, and antimicrobial stewardship."""

    def __init__(self):
        self._events: List[InfectionEvent] = []
        self.baselines = INFECTION_BASELINES

    # ------------------------------------------------------------------
    # Surveillance
    # ------------------------------------------------------------------

    def report_infection(
        self,
        infection_type: str,
        patient_id: str,
        unit: str,
        organism: Optional[str] = None,
        risk_factors: Optional[List[str]] = None,
        antibiotic: Optional[str] = None,
    ) -> InfectionEvent:
        event = InfectionEvent(
            event_id=f"INF-{int(datetime.now().timestamp())}-{patient_id[:4]}",
            infection_type=infection_type,
            patient_id=patient_id,
            unit=unit,
            organism=organism,
            risk_factors=risk_factors or [],
            antibiotic=antibiotic,
        )
        self._events.append(event)
        logger.info("Infection reported: %s in %s for patient %s", infection_type, unit, patient_id)
        return event

    def surveillance_summary(
        self,
        days: int = 30,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        recent = [
            e for e in self._events
            if self._is_in_window(e.detected_date, days=days, from_date=from_date, to_date=to_date)
        ]
        by_type: Dict[str, int] = defaultdict(int)
        by_unit: Dict[str, int] = defaultdict(int)
        by_organism: Dict[str, int] = defaultdict(int)
        for e in recent:
            by_type[e.infection_type] += 1
            by_unit[e.unit] += 1
            if e.organism:
                by_organism[e.organism] += 1

        return {
            "period_days": days,
            "total_infections": len(recent),
            "by_type": dict(by_type),
            "by_unit": dict(by_unit),
            "by_organism": dict(by_organism),
            "active_count": sum(1 for e in recent if not e.resolved),
        }

    # ------------------------------------------------------------------
    # Outbreak detection
    # ------------------------------------------------------------------

    def detect_outbreaks(
        self,
        window_days: int = 14,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
    ) -> List[OutbreakAlert]:
        recent = [
            e for e in self._events
            if self._is_in_window(e.detected_date, days=window_days, from_date=from_date, to_date=to_date)
        ]

        unit_type_counts: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
        for e in recent:
            unit_type_counts[e.unit][e.infection_type] += 1

        alerts: List[OutbreakAlert] = []
        for unit, types in unit_type_counts.items():
            for inf_type, count in types.items():
                baseline = self.baselines.get(inf_type, 1.0)
                threshold = max(3, baseline * window_days / 30 * 2)
                if count >= threshold:
                    severity = "RED" if count >= threshold * 1.5 else "YELLOW"
                    alerts.append(OutbreakAlert(
                        alert_id=f"OUTBREAK-{unit}-{inf_type}-{int(datetime.now().timestamp())}",
                        infection_type=inf_type,
                        affected_unit=unit,
                        case_count=count,
                        expected_baseline=round(baseline * window_days / 30, 1),
                        severity=severity,
                        recommended_actions=self._outbreak_actions(inf_type),
                    ))
        return alerts

    # ------------------------------------------------------------------
    # Antimicrobial stewardship
    # ------------------------------------------------------------------

    @staticmethod
    def antimicrobial_review(
        patient_id: str,
        current_antibiotics: List[str],
        days_on_therapy: int,
        culture_result: Optional[str] = None,
        is_empiric: bool = True,
    ) -> Dict[str, Any]:
        recommendation = "Continue current therapy"
        de_escalation = False

        if culture_result and is_empiric:
            recommendation = f"De-escalate to targeted therapy based on culture: {culture_result}"
            de_escalation = True
        elif days_on_therapy > 7 and not culture_result:
            recommendation = "Re-evaluate antibiotic necessity – consider stopping or narrowing"
            de_escalation = True
        elif days_on_therapy > 14:
            recommendation = "Prolonged therapy – infectious disease consult recommended"

        broad_spectrum = {"meropenem", "vancomycin", "piperacillin-tazobactam", "linezolid"}
        using_broad = [a for a in current_antibiotics if a.lower() in broad_spectrum]

        return {
            "patient_id": patient_id,
            "current_antibiotics": current_antibiotics,
            "days_on_therapy": days_on_therapy,
            "culture_result": culture_result,
            "recommendation": recommendation,
            "de_escalation_possible": de_escalation,
            "broad_spectrum_in_use": using_broad,
            "alert": len(using_broad) > 0 and days_on_therapy > 3,
        }

    # ------------------------------------------------------------------
    # Contact tracing
    # ------------------------------------------------------------------

    def trace_contacts(
        self,
        patient_id: str,
        days: int = 30,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        patient_events = [
            e for e in self._events
            if e.patient_id == patient_id
            and not e.resolved
            and self._is_in_window(e.detected_date, days=days, from_date=from_date, to_date=to_date)
        ]
        if not patient_events:
            return {"patient_id": patient_id, "active_infections": 0, "contacts": []}

        same_unit = set()
        for e in patient_events:
            unit_patients = [
                ev.patient_id for ev in self._events
                if ev.unit == e.unit
                and ev.patient_id != patient_id
                and self._is_in_window(ev.detected_date, days=days, from_date=from_date, to_date=to_date)
            ]
            same_unit.update(unit_patients)

        return {
            "patient_id": patient_id,
            "active_infections": len(patient_events),
            "infection_types": list({e.infection_type for e in patient_events}),
            "contacts": list(same_unit),
            "recommended_actions": [
                "Screen contacts for colonisation",
                "Implement contact precautions",
                "Notify infection prevention team",
            ],
        }

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _outbreak_actions(inf_type: str) -> List[str]:
        common = ["Notify infection prevention team", "Investigate common source", "Enhanced hand-hygiene audit"]
        specific = {
            "CLABSI": ["Review line insertion practices", "Daily line-necessity review"],
            "CAUTI": ["Review catheter necessity daily", "Assess for early removal"],
            "CDI": ["Enhance environmental cleaning", "Review antibiotic prescribing"],
            "MRSA": ["Contact precautions for all cases", "Decolonisation protocol"],
        }
        return common + specific.get(inf_type, [])
