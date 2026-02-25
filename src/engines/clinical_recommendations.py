"""
Module 3 – Clinical Decision Support & Recommendations
Evidence-based next-best-action system for healthcare teams.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List

logger = logging.getLogger(__name__)


@dataclass
class ClinicalRecommendation:
    recommendation_id: str
    member_id: str
    recommendation_type: str
    description: str
    clinical_rationale: str
    evidence_level: str       # A, B, C
    urgency: str              # RED, YELLOW, GREEN
    estimated_impact: str
    action_items: List[str] = field(default_factory=list)
    generated_timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


class ClinicalRecommendationEngine:
    """Generates personalised clinical recommendations driven by evidence-based rules."""

    def __init__(self):
        self.clinical_rules = self._build_rules()
        self.evidence_base = self._build_evidence()

    # ------------------------------------------------------------------
    # Rule / evidence catalogues
    # ------------------------------------------------------------------

    @staticmethod
    def _build_rules() -> Dict:
        return {
            "sepsis": {
                "triggers": {"temp_gt": 38.0, "hr_gt": 90, "rr_gt": 20, "wbc_gt": 12},
                "bundle": [
                    "Blood cultures before antibiotics",
                    "Broad-spectrum antibiotics within 1 hour",
                    "IV crystalloid bolus 30 mL/kg",
                    "Lactate measurement",
                    "Vasopressor if MAP < 65 after fluids",
                ],
                "urgency": "RED",
            },
            "heart_failure": {
                "medications": ["ACE-I / ARB", "Beta-blocker", "Aldosterone antagonist", "SGLT2i"],
                "urgency": "YELLOW",
            },
            "diabetes": {
                "gap_thresholds": {
                    "hba1c_days": 180,
                    "urine_albumin_days": 365,
                    "lipid_panel_days": 365,
                    "retinal_exam_days": 730,
                    "foot_exam_days": 365,
                },
                "targets": {"hba1c": "< 7%", "sbp": "< 130 mmHg", "ldl": "< 70 mg/dL"},
                "urgency": "GREEN",
            },
            "vte_prophylaxis": {
                "indications": ["immobility", "surgery", "cancer", "obesity"],
                "urgency": "YELLOW",
            },
            "stroke": {
                "time_window_minutes": 270,
                "bundle": [
                    "CT head stat",
                    "Activate stroke team",
                    "Assess tPA eligibility",
                    "Monitor BP",
                    "Neurology consult",
                ],
                "urgency": "RED",
            },
        }

    @staticmethod
    def _build_evidence() -> Dict:
        return {
            "sepsis": {"source": "Surviving Sepsis Campaign 2021", "level": "A"},
            "heart_failure": {"source": "ACC/AHA HF Guidelines 2022", "level": "A"},
            "diabetes": {"source": "ADA Standards of Care 2024", "level": "A"},
            "vte_prophylaxis": {"source": "ASH VTE Guidelines 2023", "level": "A"},
            "stroke": {"source": "AHA/ASA Stroke Guidelines 2019", "level": "A"},
        }

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def generate_recommendations(
        self,
        patient_id: str,
        diagnoses: List[str],
        vitals: Dict[str, float],
        labs: Dict[str, float],
        medications: List[str],
        last_visits: Dict,
    ) -> List[ClinicalRecommendation]:
        recs: List[ClinicalRecommendation] = []

        if self._meets_sepsis_criteria(vitals, labs):
            recs.append(self._sepsis_rec(patient_id, vitals, labs))

        if any(d.startswith("E1") for d in diagnoses):
            recs.extend(self._diabetes_recs(patient_id, labs, medications, last_visits))

        if any(d.startswith("I50") for d in diagnoses):
            recs.extend(self._hf_recs(patient_id, medications))

        if any(d.startswith("I63") or d.startswith("I61") for d in diagnoses):
            recs.append(self._stroke_rec(patient_id))

        recs.extend(self._preventive_recs(patient_id, last_visits))

        return recs

    # ------------------------------------------------------------------
    # Condition-specific checkers
    # ------------------------------------------------------------------

    @staticmethod
    def _meets_sepsis_criteria(vitals: Dict, labs: Dict) -> bool:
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

    def _sepsis_rec(self, pid: str, vitals: Dict, labs: Dict) -> ClinicalRecommendation:
        return ClinicalRecommendation(
            recommendation_id=f"SEP-{pid}-{int(datetime.now().timestamp())}",
            member_id=pid,
            recommendation_type="sepsis_protocol",
            description="Patient meets SIRS criteria – initiate sepsis workup",
            clinical_rationale=(
                f"Temp {vitals.get('temperature')}°C, HR {vitals.get('heart_rate')}, "
                f"RR {vitals.get('respiratory_rate')}, WBC {labs.get('wbc')}"
            ),
            evidence_level="A",
            urgency="RED",
            estimated_impact="20-30 % mortality reduction with early recognition",
            action_items=self.clinical_rules["sepsis"]["bundle"],
        )

    def _diabetes_recs(self, pid: str, labs: Dict, medications: List[str], last_visits: Dict) -> List[ClinicalRecommendation]:
        recs: List[ClinicalRecommendation] = []
        thresholds = self.clinical_rules["diabetes"]["gap_thresholds"]

        if last_visits.get("last_hba1c_days", 365) > thresholds["hba1c_days"]:
            recs.append(ClinicalRecommendation(
                recommendation_id=f"DM-A1C-{pid}",
                member_id=pid,
                recommendation_type="lab_test",
                description="Order HbA1c – overdue",
                clinical_rationale="HbA1c not measured in past 6 months",
                evidence_level="A", urgency="GREEN",
                estimated_impact="Improved glycemic monitoring",
                action_items=["Order HbA1c", "Target < 7 % for most adults", "Intensify therapy if > 8 %"],
            ))

        if last_visits.get("last_urine_albumin_days", 366) > thresholds["urine_albumin_days"]:
            recs.append(ClinicalRecommendation(
                recommendation_id=f"DM-KIDNEY-{pid}",
                member_id=pid,
                recommendation_type="lab_test",
                description="Order urine albumin-to-creatinine ratio",
                clinical_rationale="Albuminuria screening overdue",
                evidence_level="A", urgency="GREEN",
                estimated_impact="Early detection of diabetic nephropathy",
                action_items=["Order UACR", "Optimise ACE-I / ARB if abnormal"],
            ))

        hba1c = labs.get("hba1c", 7.0)
        if hba1c > 9.0 and not any("insulin" in m.lower() for m in medications):
            recs.append(ClinicalRecommendation(
                recommendation_id=f"DM-INSULIN-{pid}",
                member_id=pid,
                recommendation_type="medication",
                description="Consider insulin initiation – HbA1c significantly elevated",
                clinical_rationale=f"HbA1c {hba1c} % despite oral agents",
                evidence_level="A", urgency="YELLOW",
                estimated_impact="1-2 % HbA1c reduction",
                action_items=["Endocrinology referral", "Start basal insulin", "Diabetes education"],
            ))

        return recs

    def _hf_recs(self, pid: str, medications: List[str]) -> List[ClinicalRecommendation]:
        recs: List[ClinicalRecommendation] = []
        med_lower = [m.lower() for m in medications]
        guideline_meds = self.clinical_rules["heart_failure"]["medications"]

        if not any("ace" in m or "arb" in m or "entresto" in m or "sacubitril" in m for m in med_lower):
            recs.append(ClinicalRecommendation(
                recommendation_id=f"HF-RAAS-{pid}",
                member_id=pid,
                recommendation_type="medication",
                description="Start ACE-I / ARB / ARNI for HFrEF",
                clinical_rationale="Guideline-directed medical therapy reduces mortality by 20 %",
                evidence_level="A", urgency="YELLOW",
                estimated_impact="Reduce hospitalisation by 20-30 %",
                action_items=["Initiate at low dose", "Monitor K+ and creatinine", "Uptitrate to target"],
            ))

        if not any("sglt2" in m or "empagliflozin" in m or "dapagliflozin" in m for m in med_lower):
            recs.append(ClinicalRecommendation(
                recommendation_id=f"HF-SGLT2-{pid}",
                member_id=pid,
                recommendation_type="medication",
                description="Add SGLT2 inhibitor for heart failure",
                clinical_rationale="SGLT2i reduce HF hospitalisation regardless of EF",
                evidence_level="A", urgency="YELLOW",
                estimated_impact="26 % reduction in HF hospitalisation",
                action_items=["Start empagliflozin 10 mg or dapagliflozin 10 mg", "Monitor renal function"],
            ))

        return recs

    def _stroke_rec(self, pid: str) -> ClinicalRecommendation:
        return ClinicalRecommendation(
            recommendation_id=f"STROKE-{pid}-{int(datetime.now().timestamp())}",
            member_id=pid,
            recommendation_type="stroke_protocol",
            description="Activate stroke protocol",
            clinical_rationale="Acute ischaemic stroke diagnosis – time-sensitive treatment window",
            evidence_level="A", urgency="RED",
            estimated_impact="Improved functional outcome with early thrombolysis",
            action_items=self.clinical_rules["stroke"]["bundle"],
        )

    @staticmethod
    def _preventive_recs(pid: str, last_visits: Dict) -> List[ClinicalRecommendation]:
        recs: List[ClinicalRecommendation] = []
        if last_visits.get("last_colonoscopy_days", 3651) > 3650:
            recs.append(ClinicalRecommendation(
                recommendation_id=f"PREV-CRC-{pid}",
                member_id=pid,
                recommendation_type="screening",
                description="Schedule colorectal cancer screening",
                clinical_rationale="Screening colonoscopy overdue (> 10 years)",
                evidence_level="A", urgency="GREEN",
                estimated_impact="Early cancer detection",
                action_items=["Schedule colonoscopy", "Provide bowel prep instructions"],
            ))
        return recs
