"""API routes for Module 7 – Revenue Cycle."""

from typing import List, Optional
from fastapi import APIRouter
from pydantic import BaseModel
from src.engines.revenue_cycle import RevenueCycleEngine

router = APIRouter()
engine = RevenueCycleEngine()


class CodingRequest(BaseModel):
    patient_id: str
    diagnoses: List[str]
    procedures: List[str] = []
    current_drg: str
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


class DenialInput(BaseModel):
    claim_id: str
    payer: str
    denial_code: str
    denial_reason: str
    billed_amount: float
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


class CaseCostInput(BaseModel):
    drg: str
    actual_los: float
    supply_cost: float
    pharmacy_cost: float
    labour_cost: float
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


@router.post("/coding-analysis")
async def analyse_coding(req: CodingRequest):
    result = engine.analyse_coding(req.patient_id, req.diagnoses, req.procedures, req.current_drg)
    return {
        "patient_id": result.patient_id,
        "current_drg": result.current_drg,
        "suggested_drg": result.suggested_drg,
        "missed_hcc_codes": result.missed_hcc_codes,
        "estimated_revenue_impact": result.estimated_revenue_impact,
        "recommendations": result.recommendations,
    }


@router.post("/denials/record")
async def record_denial(req: DenialInput):
    engine.record_denial(req.claim_id, req.payer, req.denial_code, req.denial_reason, req.billed_amount)
    return {"status": "recorded"}


@router.get("/denials/analysis")
async def denial_analysis(from_date: Optional[str] = None, to_date: Optional[str] = None, days: Optional[int] = None):
    payload = engine.denial_analysis()
    payload["time_filter"] = {"from_date": from_date, "to_date": to_date, "days": days}
    return payload


@router.post("/case-cost")
async def case_cost(req: CaseCostInput):
    return engine.case_cost_analysis(req.drg, req.actual_los, req.supply_cost, req.pharmacy_cost, req.labour_cost)


@router.get("/readmission-cost")
async def readmission_cost(count: int = 15, avg_cost: float = 15000, penalty_pct: float = 0.03, from_date: Optional[str] = None, to_date: Optional[str] = None, days: Optional[int] = None):
    payload = engine.readmission_cost_estimate(count, avg_cost, penalty_pct)
    payload["time_filter"] = {"from_date": from_date, "to_date": to_date, "days": days}
    return payload
