"""
Module 11 – Telemedicine & Remote Patient Monitoring
Virtual visits, RPM device integration, chronic disease tracking.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

RPM_ALERT_RULES: Dict[str, Dict[str, Any]] = {
    "blood_pressure_systolic": {"red_high": 180, "red_low": 80, "yellow_high": 160, "yellow_low": 90},
    "blood_glucose": {"red_high": 400, "red_low": 54, "yellow_high": 250, "yellow_low": 70},
    "weight_change_lbs": {"red": 4.0, "yellow": 2.0},
    "heart_rate": {"red_high": 130, "red_low": 40, "yellow_high": 110, "yellow_low": 50},
    "oxygen_saturation": {"red": 88, "yellow": 92},
}


@dataclass
class TelehealthSession:
    session_id: str
    patient_id: str
    provider_id: str
    session_type: str        # video, phone, async_message
    scheduled_time: str
    duration_minutes: Optional[int] = None
    status: str = "scheduled"
    notes: Optional[str] = None


@dataclass
class RPMReading:
    patient_id: str
    device_type: str
    reading_type: str
    value: float
    unit: str
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    alert_triggered: bool = False
    alert_severity: Optional[str] = None


class TelehealthEngine:
    @staticmethod
    def _parse_dt(value: Optional[str]) -> Optional[datetime]:
        if not value:
            return None
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except Exception:
            return None

    @classmethod
    def _in_window(cls, value: Optional[str], days: int = 30, from_date: Optional[str] = None, to_date: Optional[str] = None) -> bool:
        dt = cls._parse_dt(value)
        if not dt:
            return False
        end = cls._parse_dt(to_date)
        start = cls._parse_dt(from_date)
        if not start:
            ref = end or datetime.now()
            start = ref - timedelta(days=max(1, days))
        if dt < start:
            return False
        if end and dt > end:
            return False
        return True

    """Manages virtual visits and remote patient monitoring."""

    def __init__(self):
        self._sessions: List[TelehealthSession] = []
        self._readings: List[RPMReading] = []

    # ------------------------------------------------------------------
    # Virtual visit management
    # ------------------------------------------------------------------

    def schedule_session(
        self,
        patient_id: str,
        provider_id: str,
        session_type: str,
        scheduled_time: str,
    ) -> TelehealthSession:
        session = TelehealthSession(
            session_id=f"TH-{int(datetime.now().timestamp())}-{patient_id[:4]}",
            patient_id=patient_id,
            provider_id=provider_id,
            session_type=session_type,
            scheduled_time=scheduled_time,
        )
        self._sessions.append(session)
        return session

    def complete_session(self, session_id: str, duration: int, notes: str) -> Optional[TelehealthSession]:
        for s in self._sessions:
            if s.session_id == session_id:
                s.status = "completed"
                s.duration_minutes = duration
                s.notes = notes
                return s
        return None

    def get_upcoming_sessions(self, provider_id: Optional[str] = None) -> List[TelehealthSession]:
        now = datetime.now().isoformat()
        upcoming = [s for s in self._sessions if s.status == "scheduled" and s.scheduled_time >= now]
        if provider_id:
            upcoming = [s for s in upcoming if s.provider_id == provider_id]
        return sorted(upcoming, key=lambda s: s.scheduled_time)

    # ------------------------------------------------------------------
    # Remote patient monitoring
    # ------------------------------------------------------------------

    def record_reading(
        self,
        patient_id: str,
        device_type: str,
        reading_type: str,
        value: float,
        unit: str,
    ) -> RPMReading:
        alert, severity = self._check_rpm_alert(reading_type, value)
        reading = RPMReading(
            patient_id=patient_id,
            device_type=device_type,
            reading_type=reading_type,
            value=value,
            unit=unit,
            alert_triggered=alert,
            alert_severity=severity,
        )
        self._readings.append(reading)
        if alert:
            logger.warning("RPM alert for %s: %s = %s %s (%s)", patient_id, reading_type, value, unit, severity)
        return reading

    def patient_rpm_summary(
        self,
        patient_id: str,
        days: int = 7,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        patient_readings = [
            r for r in self._readings
            if r.patient_id == patient_id and self._in_window(r.timestamp, days=days, from_date=from_date, to_date=to_date)
        ]
        if not patient_readings:
            return {"patient_id": patient_id, "readings": 0}

        by_type: Dict[str, List[float]] = {}
        alerts = 0
        for r in patient_readings:
            by_type.setdefault(r.reading_type, []).append(r.value)
            if r.alert_triggered:
                alerts += 1

        summary: Dict[str, Any] = {"patient_id": patient_id, "total_readings": len(patient_readings), "alerts": alerts}
        for rtype, values in by_type.items():
            import numpy as np
            summary[rtype] = {
                "latest": values[-1],
                "min": float(min(values)),
                "max": float(max(values)),
                "mean": round(float(np.mean(values)), 1),
                "readings": len(values),
            }
        return summary

    @staticmethod
    def _check_rpm_alert(reading_type: str, value: float) -> tuple:
        rules = RPM_ALERT_RULES.get(reading_type)
        if not rules:
            return False, None

        if "red_high" in rules:
            if value >= rules["red_high"] or value <= rules.get("red_low", -float("inf")):
                return True, "RED"
            if value >= rules.get("yellow_high", float("inf")) or value <= rules.get("yellow_low", -float("inf")):
                return True, "YELLOW"
        elif "red" in rules:
            if isinstance(rules["red"], (int, float)):
                if value <= rules["red"]:
                    return True, "RED"
                if value <= rules.get("yellow", rules["red"]):
                    return True, "YELLOW"
            elif abs(value) >= rules["red"]:
                return True, "RED"
            elif abs(value) >= rules.get("yellow", rules["red"]):
                return True, "YELLOW"

        return False, None

    # ------------------------------------------------------------------
    # Utilisation summary
    # ------------------------------------------------------------------

    def utilisation_report(
        self,
        days: int = 30,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        filtered = [
            s for s in self._sessions
            if self._in_window(s.scheduled_time, days=days, from_date=from_date, to_date=to_date)
        ]
        total = len(filtered)
        completed = [s for s in filtered if s.status == "completed"]
        by_type: Dict[str, int] = {}
        for s in filtered:
            by_type[s.session_type] = by_type.get(s.session_type, 0) + 1

        return {
            "total_sessions": total,
            "completed": len(completed),
            "completion_rate": round(len(completed) / total * 100, 1) if total else 0,
            "by_type": by_type,
            "avg_duration": round(
                sum(s.duration_minutes for s in completed if s.duration_minutes) / len(completed), 1
            ) if completed else 0,
        }
