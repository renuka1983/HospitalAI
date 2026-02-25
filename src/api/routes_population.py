"""API routes for Module 13 – Population Health."""

from typing import Any, Dict, List, Optional
from fastapi import APIRouter
from pydantic import BaseModel
from src.engines.population_health import PopulationHealthEngine

router = APIRouter()
engine = PopulationHealthEngine()


class SDOHInput(BaseModel):
    patient_id: str
    housing_stable: bool = True
    food_secure: bool = True
    transportation_access: bool = True
    social_isolation: bool = False
    health_literacy: str = "adequate"
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


class CampaignCreate(BaseModel):
    target_population: str
    campaign_type: str
    channel: str
    message: str
    target_count: int
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


class CampaignUpdate(BaseModel):
    campaign_id: str
    reached: int
    conversions: int
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


class EquityInput(BaseModel):
    population_data: List[Dict[str, Any]]
    group_by: str = "race"
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


@router.post("/stratify")
async def stratify(payload: Any, from_date: Optional[str] = None, to_date: Optional[str] = None, days: Optional[int] = None):
    patients = payload.get("patients") if isinstance(payload, dict) else payload
    if not isinstance(patients, list):
        patients = []
    segments = engine.stratify_population(patients)
    return [
        {
            "segment": s.segment_name, "risk_tier": s.risk_tier,
            "count": s.member_count, "avg_score": s.avg_risk_score,
            "top_conditions": s.top_conditions, "programs": s.recommended_programs,
        }
        for s in segments
    ]


@router.post("/sdoh/assess")
async def assess_sdoh(req: SDOHInput):
    sd = engine.assess_sdoh(
        req.patient_id, req.housing_stable, req.food_secure,
        req.transportation_access, req.social_isolation, req.health_literacy,
    )
    return {
        "patient_id": sd.patient_id,
        "sdoh_risk_count": sd.sdoh_risk_count,
        "referrals": sd.referrals,
    }


@router.get("/sdoh/summary")
async def sdoh_summary(from_date: Optional[str] = None, to_date: Optional[str] = None, days: Optional[int] = None):
    payload = engine.get_sdoh_summary()
    payload["time_filter"] = {"from_date": from_date, "to_date": to_date, "days": days}
    return payload


@router.post("/campaigns/create")
async def create_campaign(req: CampaignCreate):
    c = engine.create_campaign(req.target_population, req.campaign_type, req.channel, req.message, req.target_count)
    return {"campaign_id": c.campaign_id}


@router.post("/campaigns/update")
async def update_campaign(req: CampaignUpdate):
    c = engine.update_campaign_metrics(req.campaign_id, req.reached, req.conversions)
    if not c:
        return {"error": "Campaign not found"}
    return {"campaign_id": c.campaign_id, "conversion_rate": c.conversion_rate}


@router.get("/campaigns/summary")
async def campaign_summary(from_date: Optional[str] = None, to_date: Optional[str] = None, days: Optional[int] = None):
    payload = engine.campaign_summary()
    payload["time_filter"] = {"from_date": from_date, "to_date": to_date, "days": days}
    return payload


@router.post("/equity-analysis")
async def equity_analysis(req: EquityInput):
    return engine.health_equity_analysis(req.population_data, req.group_by)
