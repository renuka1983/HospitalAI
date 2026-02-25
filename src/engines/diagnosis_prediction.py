"""
Module 1 – Diagnosis Prediction
Predicts patient diagnoses from symptoms, vitals, labs, and history
using a rules+ML hybrid approach.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Tuple

import numpy as np

logger = logging.getLogger(__name__)

# ICD-10 knowledge base (representative subset)
ICD10_DB: Dict[str, Dict] = {
    "J18.9": {"description": "Pneumonia, unspecified organism", "category": "respiratory",
              "symptoms": ["cough", "fever", "dyspnea", "chest_pain"],
              "labs": {"wbc": (">", 11), "procalcitonin": (">", 0.25)},
              "vitals": {"temperature": (">", 38.0), "respiratory_rate": (">", 20), "oxygen_saturation": ("<", 94)}},
    "A41.9": {"description": "Sepsis, unspecified organism", "category": "infectious",
              "symptoms": ["fever", "chills", "altered_mental_status", "hypotension"],
              "labs": {"wbc": (">", 12), "lactate": (">", 2.0), "procalcitonin": (">", 0.5)},
              "vitals": {"temperature": (">", 38.3), "heart_rate": (">", 90), "respiratory_rate": (">", 20)}},
    "I50.9": {"description": "Heart failure, unspecified", "category": "cardiovascular",
              "symptoms": ["dyspnea", "edema", "orthopnea", "fatigue", "weight_gain"],
              "labs": {"bnp": (">", 400), "troponin": (">", 0.04)},
              "vitals": {"heart_rate": (">", 100), "oxygen_saturation": ("<", 93)}},
    "I21.9": {"description": "Acute myocardial infarction, unspecified", "category": "cardiovascular",
              "symptoms": ["chest_pain", "diaphoresis", "nausea", "jaw_pain", "arm_pain"],
              "labs": {"troponin": (">", 0.04), "ck_mb": (">", 5)},
              "vitals": {"heart_rate": (">", 100), "systolic_bp": ("<", 90)}},
    "I63.9": {"description": "Cerebral infarction, unspecified", "category": "neurological",
              "symptoms": ["weakness", "speech_difficulty", "facial_droop", "vision_change", "headache"],
              "labs": {},
              "vitals": {"systolic_bp": (">", 180)}},
    "N17.9": {"description": "Acute kidney failure, unspecified", "category": "renal",
              "symptoms": ["oliguria", "edema", "nausea", "fatigue"],
              "labs": {"creatinine": (">", 1.5), "bun": (">", 20), "potassium": (">", 5.5)},
              "vitals": {"systolic_bp": (">", 160)}},
    "E11.65": {"description": "Type 2 diabetes with hyperglycaemia", "category": "endocrine",
               "symptoms": ["polyuria", "polydipsia", "fatigue", "blurred_vision"],
               "labs": {"glucose": (">", 250), "hba1c": (">", 9.0)},
               "vitals": {}},
    "J44.1": {"description": "COPD with acute exacerbation", "category": "respiratory",
              "symptoms": ["dyspnea", "wheezing", "cough", "sputum"],
              "labs": {"wbc": (">", 10)},
              "vitals": {"respiratory_rate": (">", 22), "oxygen_saturation": ("<", 90)}},
    "K85.9": {"description": "Acute pancreatitis, unspecified", "category": "gastrointestinal",
              "symptoms": ["abdominal_pain", "nausea", "vomiting"],
              "labs": {"lipase": (">", 180), "amylase": (">", 100)},
              "vitals": {"heart_rate": (">", 100)}},
    "N39.0": {"description": "Urinary tract infection", "category": "infectious",
              "symptoms": ["dysuria", "frequency", "urgency", "suprapubic_pain", "fever"],
              "labs": {"wbc": (">", 10)},
              "vitals": {"temperature": (">", 38.0)}},
}

RECOMMENDED_TESTS: Dict[str, List[str]] = {
    "respiratory": ["Chest X-ray", "CBC", "BMP", "Procalcitonin", "Sputum culture", "ABG"],
    "cardiovascular": ["Troponin serial", "BNP/NT-proBNP", "ECG", "Echocardiogram", "Chest X-ray"],
    "infectious": ["Blood cultures x2", "CBC with diff", "Lactate", "Procalcitonin", "Urinalysis"],
    "neurological": ["CT head without contrast", "CT angiography", "MRI brain", "Coagulation panel"],
    "renal": ["BMP", "Urinalysis", "Renal ultrasound", "Urine electrolytes"],
    "endocrine": ["BMP", "HbA1c", "Lipid panel", "Urine microalbumin"],
    "gastrointestinal": ["Lipase", "Amylase", "LFTs", "CT abdomen/pelvis", "Ultrasound RUQ"],
}


@dataclass
class PredictedDiagnosis:
    icd10_code: str
    description: str
    confidence: float
    supporting_evidence: List[str] = field(default_factory=list)


@dataclass
class DiagnosisPredictionResult:
    patient_id: str
    predictions: List[PredictedDiagnosis]
    recommended_tests: List[str]
    risk_level: str
    generated_at: str = field(default_factory=lambda: datetime.now().isoformat())


class DiagnosisPredictionEngine:
    """
    Hybrid rules+scoring engine that ranks possible diagnoses based on
    symptom overlap, vital sign criteria, and lab value criteria.
    """

    def __init__(self):
        self.icd10_db = ICD10_DB
        self.test_recommendations = RECOMMENDED_TESTS

    def predict(
        self,
        patient_id: str,
        symptoms: List[str],
        vitals: Dict[str, float],
        labs: Dict[str, float],
        age: Optional[int] = None,
        gender: Optional[str] = None,
        medical_history: Optional[List[str]] = None,
    ) -> DiagnosisPredictionResult:
        medical_history = medical_history or []
        scored: List[Tuple[str, float, List[str]]] = []

        for code, info in self.icd10_db.items():
            score, evidence = self._score_diagnosis(code, info, symptoms, vitals, labs, age, medical_history)
            if score > 0:
                scored.append((code, score, evidence))

        scored.sort(key=lambda x: x[1], reverse=True)
        top = scored[:5]

        if not top:
            return DiagnosisPredictionResult(
                patient_id=patient_id,
                predictions=[],
                recommended_tests=["CBC", "BMP", "Urinalysis", "Chest X-ray"],
                risk_level="LOW",
            )

        max_score = top[0][1]
        predictions = [
            PredictedDiagnosis(
                icd10_code=code,
                description=self.icd10_db[code]["description"],
                confidence=round(min(score / max_score, 1.0), 3),
                supporting_evidence=evidence,
            )
            for code, score, evidence in top
        ]

        categories = list({self.icd10_db[p.icd10_code]["category"] for p in predictions[:3]})
        tests: List[str] = []
        for cat in categories:
            tests.extend(self.test_recommendations.get(cat, []))
        tests = list(dict.fromkeys(tests))

        risk = self._assess_risk(predictions[0].confidence, vitals, labs)

        return DiagnosisPredictionResult(
            patient_id=patient_id,
            predictions=predictions,
            recommended_tests=tests,
            risk_level=risk,
        )

    # ------------------------------------------------------------------
    # Scoring
    # ------------------------------------------------------------------

    @staticmethod
    def _score_diagnosis(
        code: str,
        info: Dict,
        symptoms: List[str],
        vitals: Dict[str, float],
        labs: Dict[str, float],
        age: Optional[int],
        history: List[str],
    ) -> Tuple[float, List[str]]:
        score = 0.0
        evidence: List[str] = []

        expected_symptoms = info.get("symptoms", [])
        matched = [s for s in symptoms if s in expected_symptoms]
        if matched:
            symptom_pct = len(matched) / len(expected_symptoms)
            score += symptom_pct * 40
            evidence.append(f"Symptoms: {', '.join(matched)}")

        for vital_name, (op, threshold) in info.get("vitals", {}).items():
            val = vitals.get(vital_name)
            if val is None:
                continue
            if (op == ">" and val > threshold) or (op == "<" and val < threshold):
                score += 10
                evidence.append(f"{vital_name} = {val} ({op} {threshold})")

        for lab_name, (op, threshold) in info.get("labs", {}).items():
            val = labs.get(lab_name)
            if val is None:
                continue
            if (op == ">" and val > threshold) or (op == "<" and val < threshold):
                score += 15
                evidence.append(f"{lab_name} = {val} ({op} {threshold})")

        if any(code[:3] in h for h in history):
            score += 5
            evidence.append("Relevant medical history")

        if age is not None:
            cat = info.get("category")
            if cat == "cardiovascular" and age > 55:
                score += 3
            elif cat == "respiratory" and age > 65:
                score += 3

        return score, evidence

    @staticmethod
    def _assess_risk(top_confidence: float, vitals: Dict, labs: Dict) -> str:
        danger_signs = 0
        if vitals.get("oxygen_saturation", 99) < 90:
            danger_signs += 1
        if vitals.get("systolic_bp", 120) < 90:
            danger_signs += 1
        if labs.get("lactate", 0) > 4:
            danger_signs += 1
        if vitals.get("heart_rate", 70) > 130:
            danger_signs += 1

        if danger_signs >= 2:
            return "VERY_HIGH"
        if danger_signs == 1 or top_confidence > 0.85:
            return "HIGH"
        if top_confidence > 0.5:
            return "MODERATE"
        return "LOW"
