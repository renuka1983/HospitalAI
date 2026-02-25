"""API routes for Module 3 – Clinical Recommendations."""

from typing import List
from fastapi import APIRouter
from src.models.schemas import RecommendationRequest, ClinicalRecommendationResponse
from src.engines.clinical_recommendations import ClinicalRecommendationEngine

router = APIRouter()
engine = ClinicalRecommendationEngine()


@router.post("/generate", response_model=List[ClinicalRecommendationResponse])
async def generate_recommendations(req: RecommendationRequest):
    recs = engine.generate_recommendations(
        patient_id=req.patient_id,
        diagnoses=req.diagnoses,
        vitals=req.vitals,
        labs=req.labs,
        medications=req.medications,
        last_visits=req.last_visits,
    )
    return [
        ClinicalRecommendationResponse(
            recommendation_id=r.recommendation_id,
            member_id=r.member_id,
            recommendation_type=r.recommendation_type,
            description=r.description,
            clinical_rationale=r.clinical_rationale,
            evidence_level=r.evidence_level,
            urgency=r.urgency,
            estimated_impact=r.estimated_impact,
            action_items=r.action_items,
        )
        for r in recs
    ]
