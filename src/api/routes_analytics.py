"""API routes for Module 9 – Advanced Analytics."""

from typing import Dict, List, Optional
from fastapi import APIRouter
from pydantic import BaseModel
from src.engines.advanced_analytics import AdvancedAnalyticsEngine

router = APIRouter()
engine = AdvancedAnalyticsEngine()


class ReadmissionInput(BaseModel):
    patient_id: str
    age: int
    chronic_conditions: int
    prior_admissions_12m: int
    los: float
    discharge_disposition: str = "home"
    has_follow_up: bool = True
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


class SepsisInput(BaseModel):
    patient_id: str
    vitals_trend: Dict[str, List[float]]
    labs: Dict[str, float]
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


class LOSInput(BaseModel):
    patient_id: str
    drg: str
    age: int
    comorbidity_count: int
    admission_source: str = "ED"
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


class TreatmentComparisonInput(BaseModel):
    treatment_a: str
    treatment_b: str
    outcome_metric: str
    outcomes_a: List[float]
    outcomes_b: List[float]
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


class NLPInput(BaseModel):
    text: str
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


@router.post("/predict-readmission")
async def predict_readmission(req: ReadmissionInput):
    result = engine.predict_readmission(
        req.patient_id, req.age, req.chronic_conditions,
        req.prior_admissions_12m, req.los,
        req.discharge_disposition, req.has_follow_up,
    )
    return {
        "patient_id": result.patient_id,
        "probability": result.probability,
        "risk_factors": result.risk_factors,
        "confidence_interval": result.confidence_interval,
    }


@router.post("/predict-sepsis")
async def predict_sepsis(req: SepsisInput):
    result = engine.predict_sepsis_onset(req.patient_id, req.vitals_trend, req.labs)
    return {
        "patient_id": result.patient_id,
        "probability": result.probability,
        "risk_factors": result.risk_factors,
    }


@router.post("/predict-los")
async def predict_los(req: LOSInput):
    return engine.predict_length_of_stay(
        req.patient_id, req.drg, req.age, req.comorbidity_count, req.admission_source,
    )


@router.post("/compare-treatments")
async def compare_treatments(req: TreatmentComparisonInput):
    result = engine.compare_treatments(
        req.treatment_a, req.treatment_b, req.outcome_metric,
        req.outcomes_a, req.outcomes_b,
    )
    return {
        "treatment_a": result.treatment_a,
        "treatment_b": result.treatment_b,
        "outcome_metric": result.outcome_metric,
        "a_outcome": result.treatment_a_outcome,
        "b_outcome": result.treatment_b_outcome,
        "p_value": result.p_value,
        "effect_size": result.effect_size,
        "recommendation": result.recommendation,
    }


@router.post("/extract-entities")
async def extract_entities(req: NLPInput):
    return engine.extract_clinical_entities(req.text)
