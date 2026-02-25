"""
Module 4 – Real-Time Patient Monitoring & Clinical Alerts
Detects deterioration and generates actionable alerts.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class ClinicalAlert:
    alert_id: str
    patient_id: str
    alert_type: str
    severity: str         # RED, YELLOW, GREEN
    message: str
    clinical_values: Dict[str, float] = field(default_factory=dict)
    recommended_actions: List[str] = field(default_factory=list)
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


class PatientMonitoringEngine:
    """Continuous patient monitoring with NEWS-based deterioration scoring."""

    THRESHOLDS = {
        "oxygen_saturation": {"red": 85, "yellow": 90},
        "heart_rate": {"red_high": 130, "red_low": 40, "yellow_high": 110, "yellow_low": 50},
        "systolic_bp": {"red_high": 220, "red_low": 80, "yellow_high": 180, "yellow_low": 100},
        "respiratory_rate": {"red_high": 30, "red_low": 8, "yellow_high": 25, "yellow_low": 12},
        "temperature": {"red_high": 39.1, "red_low": 35.1},
        "lactate": {"red": 5.0, "yellow": 2.0},
        "creatinine_increase": {"red": 0.5, "yellow": 0.3},
        "news_score": {"red": 7, "yellow": 4},
    }

    # ------------------------------------------------------------------
    # Public
    # ------------------------------------------------------------------

    def monitor_patient(
        self,
        patient_id: str,
        vitals: Dict[str, float],
        labs: Dict[str, float],
        clinical_context: Optional[Dict] = None,
    ) -> List[ClinicalAlert]:
        clinical_context = clinical_context or {}
        alerts: List[ClinicalAlert] = []

        alerts.extend(self._check_vitals(patient_id, vitals))
        alerts.extend(self._check_labs(patient_id, labs))

        if self._sepsis_screen(vitals, labs):
            alerts.append(self._sepsis_alert(patient_id, vitals, labs))

        baseline_cr = clinical_context.get("baseline_creatinine")
        if baseline_cr is not None:
            aki = self._aki_check(patient_id, labs.get("creatinine", 0), baseline_cr)
            if aki:
                alerts.append(aki)

        news = self.calculate_news(vitals)
        if news >= self.THRESHOLDS["news_score"]["yellow"]:
            alerts.append(self._deterioration_alert(patient_id, vitals, news))

        return alerts

    # ------------------------------------------------------------------
    # NEWS (National Early Warning Score)
    # ------------------------------------------------------------------

    @staticmethod
    def calculate_news(vitals: Dict[str, float]) -> int:
        score = 0

        rr = vitals.get("respiratory_rate", 16)
        if rr <= 8 or rr >= 25:
            score += 3
        elif 21 <= rr <= 24:
            score += 2
        elif 9 <= rr <= 11:
            score += 1

        o2 = vitals.get("oxygen_saturation", 98)
        if o2 < 92:
            score += 3
        elif 92 <= o2 <= 93:
            score += 2
        elif 94 <= o2 <= 95:
            score += 1

        sbp = vitals.get("systolic_bp", 120)
        if sbp <= 90 or sbp >= 220:
            score += 3
        elif 91 <= sbp <= 100:
            score += 2
        elif 101 <= sbp <= 110:
            score += 1

        hr = vitals.get("heart_rate", 70)
        if hr <= 40 or hr >= 131:
            score += 3
        elif (41 <= hr <= 50) or (111 <= hr <= 130):
            score += 2
        elif 91 <= hr <= 110:
            score += 1

        temp = vitals.get("temperature", 37.0)
        if temp <= 35.0:
            score += 3
        elif temp >= 39.1:
            score += 2
        elif 35.1 <= temp <= 36.0 or 38.1 <= temp <= 39.0:
            score += 1

        if vitals.get("altered_mental_status"):
            score += 3

        if vitals.get("supplemental_oxygen"):
            score += 2

        return score

    # ------------------------------------------------------------------
    # Internal checks
    # ------------------------------------------------------------------

    def _check_vitals(self, pid: str, vitals: Dict) -> List[ClinicalAlert]:
        alerts: List[ClinicalAlert] = []
        t = self.THRESHOLDS

        o2 = vitals.get("oxygen_saturation")
        if o2 is not None:
            if o2 < t["oxygen_saturation"]["red"]:
                alerts.append(ClinicalAlert(
                    alert_id=f"O2-RED-{pid}", patient_id=pid, alert_type="hypoxemia",
                    severity="RED", message=f"Severe hypoxemia: SpO2 {o2} %",
                    clinical_values={"oxygen_saturation": o2},
                    recommended_actions=["Increase FiO2", "Consider NIV / intubation", "Notify physician"],
                ))
            elif o2 < t["oxygen_saturation"]["yellow"]:
                alerts.append(ClinicalAlert(
                    alert_id=f"O2-YEL-{pid}", patient_id=pid, alert_type="hypoxemia",
                    severity="YELLOW", message=f"Mild hypoxemia: SpO2 {o2} %",
                    clinical_values={"oxygen_saturation": o2},
                    recommended_actions=["Apply supplemental O2", "Recheck in 30 min"],
                ))

        hr = vitals.get("heart_rate")
        if hr is not None:
            if hr > t["heart_rate"]["red_high"] or hr < t["heart_rate"]["red_low"]:
                alerts.append(ClinicalAlert(
                    alert_id=f"HR-RED-{pid}", patient_id=pid, alert_type="arrhythmia",
                    severity="RED", message=f"Critical heart rate: {hr} bpm",
                    clinical_values={"heart_rate": hr},
                    recommended_actions=["Stat ECG", "Cardiology consult", "Prepare ACLS if needed"],
                ))
            elif hr > t["heart_rate"]["yellow_high"] or hr < t["heart_rate"]["yellow_low"]:
                alerts.append(ClinicalAlert(
                    alert_id=f"HR-YEL-{pid}", patient_id=pid, alert_type="heart_rate_abnormal",
                    severity="YELLOW", message=f"Abnormal heart rate: {hr} bpm",
                    clinical_values={"heart_rate": hr},
                    recommended_actions=["Check for infection/pain/anxiety", "Monitor ECG"],
                ))

        sbp = vitals.get("systolic_bp")
        if sbp is not None:
            if sbp > t["systolic_bp"]["red_high"] or sbp < t["systolic_bp"]["red_low"]:
                alerts.append(ClinicalAlert(
                    alert_id=f"BP-RED-{pid}", patient_id=pid, alert_type="blood_pressure",
                    severity="RED",
                    message=f"Critical BP: {sbp} mmHg",
                    clinical_values={"systolic_bp": sbp},
                    recommended_actions=["IV access", "Fluid bolus if hypotensive", "Antihypertensive if hypertensive"],
                ))

        return alerts

    def _check_labs(self, pid: str, labs: Dict) -> List[ClinicalAlert]:
        alerts: List[ClinicalAlert] = []
        t = self.THRESHOLDS

        lactate = labs.get("lactate")
        if lactate is not None:
            if lactate > t["lactate"]["red"]:
                alerts.append(ClinicalAlert(
                    alert_id=f"LAC-RED-{pid}", patient_id=pid, alert_type="tissue_hypoxia",
                    severity="RED", message=f"Elevated lactate: {lactate} mmol/L",
                    clinical_values={"lactate": lactate},
                    recommended_actions=["Evaluate for sepsis", "Optimise perfusion", "Repeat in 1-2 h"],
                ))
            elif lactate > t["lactate"]["yellow"]:
                alerts.append(ClinicalAlert(
                    alert_id=f"LAC-YEL-{pid}", patient_id=pid, alert_type="elevated_lactate",
                    severity="YELLOW", message=f"Mildly elevated lactate: {lactate} mmol/L",
                    clinical_values={"lactate": lactate},
                    recommended_actions=["Monitor trend", "Check perfusion status"],
                ))

        potassium = labs.get("potassium")
        if potassium is not None:
            if potassium > 6.0 or potassium < 2.5:
                alerts.append(ClinicalAlert(
                    alert_id=f"K-RED-{pid}", patient_id=pid, alert_type="electrolyte",
                    severity="RED", message=f"Critical potassium: {potassium} mEq/L",
                    clinical_values={"potassium": potassium},
                    recommended_actions=["Stat ECG", "Treat urgently", "Recheck in 1 h"],
                ))

        return alerts

    @staticmethod
    def _sepsis_screen(vitals: Dict, labs: Dict) -> bool:
        met = 0
        temp = vitals.get("temperature", 37.0)
        if temp > 38.0 or temp < 36.0:
            met += 1
        if vitals.get("heart_rate", 70) > 90:
            met += 1
        if vitals.get("respiratory_rate", 16) > 20:
            met += 1
        wbc = labs.get("wbc", 7.0)
        if wbc > 12 or wbc < 4:
            met += 1
        return met >= 2

    @staticmethod
    def _sepsis_alert(pid: str, vitals: Dict, labs: Dict) -> ClinicalAlert:
        return ClinicalAlert(
            alert_id=f"SEPSIS-{pid}", patient_id=pid, alert_type="sepsis",
            severity="RED", message="SIRS criteria met – rule out sepsis",
            clinical_values={
                "temperature": vitals.get("temperature"),
                "heart_rate": vitals.get("heart_rate"),
                "respiratory_rate": vitals.get("respiratory_rate"),
                "wbc": labs.get("wbc"),
            },
            recommended_actions=[
                "Blood cultures", "Broad-spectrum antibiotics",
                "IV fluid bolus 30 mL/kg", "Measure lactate",
            ],
        )

    def _aki_check(self, pid: str, current_cr: float, baseline_cr: float) -> Optional[ClinicalAlert]:
        increase = current_cr - baseline_cr
        if increase >= self.THRESHOLDS["creatinine_increase"]["red"]:
            return ClinicalAlert(
                alert_id=f"AKI-RED-{pid}", patient_id=pid, alert_type="acute_kidney_injury",
                severity="RED",
                message=f"Creatinine rise: {baseline_cr} -> {current_cr} mg/dL",
                clinical_values={"creatinine": current_cr, "baseline": baseline_cr},
                recommended_actions=["Check urine output", "Review nephrotoxics", "Urinalysis", "Nephrology consult"],
            )
        if increase >= self.THRESHOLDS["creatinine_increase"]["yellow"]:
            return ClinicalAlert(
                alert_id=f"AKI-YEL-{pid}", patient_id=pid, alert_type="acute_kidney_injury",
                severity="YELLOW",
                message=f"Creatinine trending up: {baseline_cr} -> {current_cr} mg/dL",
                clinical_values={"creatinine": current_cr, "baseline": baseline_cr},
                recommended_actions=["Monitor trend", "Review fluid balance"],
            )
        return None

    def _deterioration_alert(self, pid: str, vitals: Dict, score: int) -> ClinicalAlert:
        severity = "RED" if score >= self.THRESHOLDS["news_score"]["red"] else "YELLOW"
        return ClinicalAlert(
            alert_id=f"NEWS-{pid}", patient_id=pid, alert_type="deterioration",
            severity=severity,
            message=f"Deterioration detected – NEWS score {score}",
            clinical_values=vitals,
            recommended_actions=["Physician evaluation", "Increase monitoring frequency", "Consider ICU transfer"] if severity == "RED"
            else ["Increase observation frequency", "Repeat vitals in 1 h"],
        )
