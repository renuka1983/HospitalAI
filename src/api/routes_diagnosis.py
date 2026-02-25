"""API routes for Module 1 – Diagnosis Prediction."""

from fastapi import APIRouter
from src.models.schemas import DiagnosisPredictionRequest, DiagnosisPredictionResponse, PredictedDiagnosis
from src.engines.diagnosis_prediction import DiagnosisPredictionEngine

router = APIRouter()
engine = DiagnosisPredictionEngine()


@router.post("/predict", response_model=DiagnosisPredictionResponse)
async def predict_diagnosis(req: DiagnosisPredictionRequest):
    result = engine.predict(
        patient_id=req.patient_id,
        symptoms=req.symptoms,
        vitals=req.vitals,
        labs=req.labs,
        age=req.age,
        gender=req.gender,
        medical_history=req.medical_history,
    )
    return DiagnosisPredictionResponse(
        patient_id=result.patient_id,
        predictions=[
            PredictedDiagnosis(
                icd10_code=p.icd10_code,
                description=p.description,
                confidence=p.confidence,
                supporting_evidence=p.supporting_evidence,
            )
            for p in result.predictions
        ],
        recommended_tests=result.recommended_tests,
        risk_level=result.risk_level,
    )
