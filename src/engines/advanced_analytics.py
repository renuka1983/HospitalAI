"""
Module 9 – Advanced Analytics & Research
Predictive models, comparative effectiveness, NLP utilities.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class PredictionResult:
    patient_id: str
    prediction_type: str
    probability: float
    risk_factors: List[str] = field(default_factory=list)
    confidence_interval: Optional[Dict[str, float]] = None


@dataclass
class TreatmentComparison:
    treatment_a: str
    treatment_b: str
    outcome_metric: str
    treatment_a_outcome: float
    treatment_b_outcome: float
    p_value: float
    effect_size: float
    recommendation: str


class AdvancedAnalyticsEngine:
    """Predictive models, treatment comparison, and text analytics."""

    # ------------------------------------------------------------------
    # Readmission prediction (logistic-style scoring)
    # ------------------------------------------------------------------

    @staticmethod
    def predict_readmission(
        patient_id: str,
        age: int,
        chronic_conditions: int,
        prior_admissions_12m: int,
        los: float,
        discharge_disposition: str = "home",
        has_follow_up: bool = True,
    ) -> PredictionResult:
        score = 0.0
        factors: List[str] = []

        if age > 75:
            score += 0.15
            factors.append(f"Age {age} (>75)")
        elif age > 65:
            score += 0.08
            factors.append(f"Age {age} (>65)")

        if chronic_conditions >= 5:
            score += 0.20
            factors.append(f"{chronic_conditions} chronic conditions")
        elif chronic_conditions >= 3:
            score += 0.10
            factors.append(f"{chronic_conditions} chronic conditions")

        if prior_admissions_12m >= 3:
            score += 0.25
            factors.append(f"{prior_admissions_12m} admissions in past year")
        elif prior_admissions_12m >= 1:
            score += 0.10

        if los > 7:
            score += 0.10
            factors.append(f"LOS {los} days (extended)")

        if discharge_disposition != "home":
            score += 0.08
            factors.append(f"Discharge to {discharge_disposition}")

        if not has_follow_up:
            score += 0.12
            factors.append("No follow-up scheduled")

        prob = min(score, 0.95)
        se = 0.05
        return PredictionResult(
            patient_id=patient_id,
            prediction_type="30_day_readmission",
            probability=round(prob, 3),
            risk_factors=factors,
            confidence_interval={"lower": round(max(0, prob - 1.96 * se), 3),
                                 "upper": round(min(1, prob + 1.96 * se), 3)},
        )

    # ------------------------------------------------------------------
    # Sepsis onset prediction
    # ------------------------------------------------------------------

    @staticmethod
    def predict_sepsis_onset(
        patient_id: str,
        vitals_trend: Dict[str, List[float]],
        labs: Dict[str, float],
    ) -> PredictionResult:
        score = 0.0
        factors: List[str] = []

        temp_vals = vitals_trend.get("temperature", [])
        if temp_vals:
            latest = temp_vals[-1]
            if latest > 38.3 or latest < 36.0:
                score += 0.20
                factors.append(f"Temperature {latest}°C")
            if len(temp_vals) > 1 and temp_vals[-1] > temp_vals[-2] + 0.5:
                score += 0.10
                factors.append("Rising temperature trend")

        hr_vals = vitals_trend.get("heart_rate", [])
        if hr_vals and hr_vals[-1] > 100:
            score += 0.15
            factors.append(f"Tachycardia HR {hr_vals[-1]}")

        if labs.get("wbc", 7) > 12 or labs.get("wbc", 7) < 4:
            score += 0.15
            factors.append(f"Abnormal WBC {labs.get('wbc')}")
        if labs.get("lactate", 1) > 2.0:
            score += 0.20
            factors.append(f"Elevated lactate {labs.get('lactate')}")
        if labs.get("procalcitonin", 0) > 0.5:
            score += 0.15
            factors.append(f"Elevated procalcitonin {labs.get('procalcitonin')}")

        return PredictionResult(
            patient_id=patient_id,
            prediction_type="sepsis_onset_6h",
            probability=round(min(score, 0.99), 3),
            risk_factors=factors,
        )

    # ------------------------------------------------------------------
    # LOS prediction
    # ------------------------------------------------------------------

    @staticmethod
    def predict_length_of_stay(
        patient_id: str,
        drg: str,
        age: int,
        comorbidity_count: int,
        admission_source: str = "ED",
    ) -> Dict[str, Any]:
        base_los = {"871": 5.4, "291": 5.2, "193": 4.8, "470": 2.9, "689": 4.3}.get(drg, 4.0)

        adjustment = 0.0
        if age > 75:
            adjustment += 1.2
        elif age > 65:
            adjustment += 0.6
        if comorbidity_count > 5:
            adjustment += 1.5
        elif comorbidity_count > 3:
            adjustment += 0.8
        if admission_source == "transfer":
            adjustment += 0.5

        predicted = round(base_los + adjustment, 1)
        return {
            "patient_id": patient_id,
            "drg": drg,
            "base_los": base_los,
            "predicted_los": predicted,
            "confidence_range": (round(predicted * 0.7, 1), round(predicted * 1.3, 1)),
        }

    # ------------------------------------------------------------------
    # Comparative effectiveness
    # ------------------------------------------------------------------

    @staticmethod
    def compare_treatments(
        treatment_a: str,
        treatment_b: str,
        outcome_metric: str,
        outcomes_a: List[float],
        outcomes_b: List[float],
    ) -> TreatmentComparison:
        mean_a = float(np.mean(outcomes_a))
        mean_b = float(np.mean(outcomes_b))
        pooled_std = float(np.sqrt((np.var(outcomes_a) + np.var(outcomes_b)) / 2))
        effect = (mean_a - mean_b) / pooled_std if pooled_std else 0.0

        n_a, n_b = len(outcomes_a), len(outcomes_b)
        se = pooled_std * np.sqrt(1 / n_a + 1 / n_b) if pooled_std else 1
        t_stat = (mean_a - mean_b) / se if se else 0
        from scipy import stats as sp_stats
        p_val = float(2 * (1 - sp_stats.t.cdf(abs(t_stat), df=n_a + n_b - 2)))

        if p_val < 0.05:
            better = treatment_a if mean_a < mean_b else treatment_b
            rec = f"{better} shows statistically significant improvement (p={p_val:.4f})"
        else:
            rec = f"No statistically significant difference (p={p_val:.4f})"

        return TreatmentComparison(
            treatment_a=treatment_a, treatment_b=treatment_b,
            outcome_metric=outcome_metric,
            treatment_a_outcome=round(mean_a, 3), treatment_b_outcome=round(mean_b, 3),
            p_value=round(p_val, 4), effect_size=round(effect, 3),
            recommendation=rec,
        )

    # ------------------------------------------------------------------
    # Simple clinical NLP utilities
    # ------------------------------------------------------------------

    @staticmethod
    def extract_clinical_entities(text: str) -> Dict[str, List[str]]:
        """Keyword-based entity extraction from clinical notes."""
        text_lower = text.lower()

        symptom_keywords = [
            "fever", "cough", "dyspnea", "chest pain", "headache",
            "nausea", "vomiting", "diarrhea", "fatigue", "dizziness",
            "edema", "weight loss", "weight gain", "abdominal pain",
        ]
        medication_keywords = [
            "metformin", "lisinopril", "aspirin", "atorvastatin",
            "metoprolol", "amlodipine", "omeprazole", "insulin",
            "warfarin", "heparin", "furosemide", "prednisone",
        ]
        condition_keywords = [
            "diabetes", "hypertension", "copd", "chf", "heart failure",
            "pneumonia", "sepsis", "ckd", "asthma", "atrial fibrillation",
            "stroke", "cancer", "depression", "anxiety",
        ]

        return {
            "symptoms": [s for s in symptom_keywords if s in text_lower],
            "medications": [m for m in medication_keywords if m in text_lower],
            "conditions": [c for c in condition_keywords if c in text_lower],
        }
