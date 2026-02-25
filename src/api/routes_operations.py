"""API routes for Module 5 – Operational Efficiency."""

from typing import Dict
from fastapi import APIRouter
from src.models.schemas import (
    DischargeReadinessRequest, DischargeReadinessResponse,
    StaffingRequest, StaffingResponse,
    SupplyOptimizationRequest,
)
from src.engines.operational_efficiency import OperationalEfficiencyEngine

router = APIRouter()
engine = OperationalEfficiencyEngine()


@router.post("/discharge-readiness", response_model=DischargeReadinessResponse)
async def check_discharge_readiness(req: DischargeReadinessRequest):
    score, barriers = engine.predict_discharge_readiness(
        patient_id=req.patient_id,
        admission_date=req.admission_date,
        diagnosis=req.diagnosis,
        complications=req.complications,
        mobility_status=req.mobility_status,
        medication_adherence=req.medication_adherence,
    )
    return DischargeReadinessResponse(
        patient_id=req.patient_id,
        readiness_score=score,
        barriers=barriers,
    )


@router.post("/staffing", response_model=StaffingResponse)
async def optimise_staffing(req: StaffingRequest):
    result = engine.optimise_staffing(
        patient_acuities=req.patient_acuities,
        current_nurses=req.current_nurses,
        current_doctors=req.current_doctors,
    )
    return StaffingResponse(**result)


@router.post("/supply-optimisation")
async def optimise_supplies(req: SupplyOptimizationRequest):
    return engine.optimise_supply_ordering(
        current_inventory=req.current_inventory,
        daily_consumption_rate=req.daily_consumption_rate,
        lead_time_days=req.lead_time_days,
        reorder_point_days=req.reorder_point_days,
    )


@router.post("/ed-throughput")
async def ed_throughput(patients_waiting: int = 10, avg_treatment_time_min: float = 30, active_providers: int = 3):
    return engine.estimate_ed_throughput(patients_waiting, avg_treatment_time_min, active_providers)
