"""
Module 13 – Population Health Management
Risk stratification, SDOH assessment, outreach campaigns.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class PopulationSegment:
    segment_name: str
    risk_tier: str
    member_count: int
    avg_risk_score: float
    top_conditions: List[str]
    recommended_programs: List[str]


@dataclass
class SocialDeterminant:
    patient_id: str
    housing_stable: bool = True
    food_secure: bool = True
    transportation_access: bool = True
    social_isolation: bool = False
    health_literacy: str = "adequate"
    referrals: List[str] = field(default_factory=list)

    @property
    def sdoh_risk_count(self) -> int:
        risks = 0
        if not self.housing_stable:
            risks += 1
        if not self.food_secure:
            risks += 1
        if not self.transportation_access:
            risks += 1
        if self.social_isolation:
            risks += 1
        if self.health_literacy == "low":
            risks += 1
        return risks


@dataclass
class OutreachCampaign:
    campaign_id: str
    target_population: str
    campaign_type: str
    channel: str
    message: str
    target_count: int
    reached_count: int = 0
    conversion_rate: float = 0.0


class PopulationHealthEngine:
    """Stratifies populations, assesses SDOH, and drives outreach campaigns."""

    def __init__(self):
        self._patients: Dict[str, Dict[str, Any]] = {}
        self._sdoh: Dict[str, SocialDeterminant] = {}
        self._campaigns: List[OutreachCampaign] = []

    # ------------------------------------------------------------------
    # Risk stratification
    # ------------------------------------------------------------------

    def stratify_population(self, patients: List[Dict[str, Any]]) -> List[PopulationSegment]:
        tiers: Dict[str, List[Dict]] = {"LOW": [], "MODERATE": [], "HIGH": [], "VERY_HIGH": []}
        for p in patients:
            score = p.get("risk_score", 0)
            if score >= 0.8:
                tiers["VERY_HIGH"].append(p)
            elif score >= 0.5:
                tiers["HIGH"].append(p)
            elif score >= 0.3:
                tiers["MODERATE"].append(p)
            else:
                tiers["LOW"].append(p)

        segments: List[PopulationSegment] = []
        programs_map = {
            "VERY_HIGH": ["Intensive care management", "Frequent touchpoints", "Specialist engagement"],
            "HIGH": ["Disease management programme", "Care coordination", "Transitional care"],
            "MODERATE": ["Chronic disease education", "Medication management", "Annual wellness"],
            "LOW": ["Preventive care reminders", "Wellness programmes"],
        }
        for tier, members in tiers.items():
            if not members:
                continue
            conditions: Dict[str, int] = {}
            for m in members:
                for c in m.get("conditions", []):
                    conditions[c] = conditions.get(c, 0) + 1
            top_conds = sorted(conditions, key=conditions.get, reverse=True)[:5]
            scores = [m.get("risk_score", 0) for m in members]

            segments.append(PopulationSegment(
                segment_name=f"{tier} Risk",
                risk_tier=tier,
                member_count=len(members),
                avg_risk_score=round(sum(scores) / len(scores), 3),
                top_conditions=top_conds,
                recommended_programs=programs_map.get(tier, []),
            ))
        return segments

    # ------------------------------------------------------------------
    # Social determinants of health
    # ------------------------------------------------------------------

    def assess_sdoh(
        self,
        patient_id: str,
        housing_stable: bool = True,
        food_secure: bool = True,
        transportation_access: bool = True,
        social_isolation: bool = False,
        health_literacy: str = "adequate",
    ) -> SocialDeterminant:
        sd = SocialDeterminant(
            patient_id=patient_id,
            housing_stable=housing_stable,
            food_secure=food_secure,
            transportation_access=transportation_access,
            social_isolation=social_isolation,
            health_literacy=health_literacy,
        )
        sd.referrals = self._generate_referrals(sd)
        self._sdoh[patient_id] = sd
        return sd

    def get_sdoh_summary(self) -> Dict[str, Any]:
        if not self._sdoh:
            return {"total_assessed": 0}
        total = len(self._sdoh)
        return {
            "total_assessed": total,
            "housing_unstable": sum(1 for s in self._sdoh.values() if not s.housing_stable),
            "food_insecure": sum(1 for s in self._sdoh.values() if not s.food_secure),
            "transportation_barrier": sum(1 for s in self._sdoh.values() if not s.transportation_access),
            "socially_isolated": sum(1 for s in self._sdoh.values() if s.social_isolation),
            "low_health_literacy": sum(1 for s in self._sdoh.values() if s.health_literacy == "low"),
            "high_sdoh_risk": sum(1 for s in self._sdoh.values() if s.sdoh_risk_count >= 3),
        }

    @staticmethod
    def _generate_referrals(sd: SocialDeterminant) -> List[str]:
        refs: List[str] = []
        if not sd.housing_stable:
            refs.append("Housing assistance programme")
        if not sd.food_secure:
            refs.append("Food bank / nutrition assistance")
        if not sd.transportation_access:
            refs.append("Medical transportation service")
        if sd.social_isolation:
            refs.append("Community support group")
        if sd.health_literacy == "low":
            refs.append("Health literacy programme")
        return refs

    # ------------------------------------------------------------------
    # Outreach campaigns
    # ------------------------------------------------------------------

    def create_campaign(
        self,
        target_population: str,
        campaign_type: str,
        channel: str,
        message: str,
        target_count: int,
    ) -> OutreachCampaign:
        campaign = OutreachCampaign(
            campaign_id=f"OC-{int(datetime.now().timestamp())}",
            target_population=target_population,
            campaign_type=campaign_type,
            channel=channel,
            message=message,
            target_count=target_count,
        )
        self._campaigns.append(campaign)
        return campaign

    def update_campaign_metrics(self, campaign_id: str, reached: int, conversions: int) -> Optional[OutreachCampaign]:
        for c in self._campaigns:
            if c.campaign_id == campaign_id:
                c.reached_count = reached
                c.conversion_rate = round(conversions / reached * 100, 1) if reached else 0
                return c
        return None

    def campaign_summary(self) -> Dict[str, Any]:
        if not self._campaigns:
            return {"total_campaigns": 0}
        return {
            "total_campaigns": len(self._campaigns),
            "total_targeted": sum(c.target_count for c in self._campaigns),
            "total_reached": sum(c.reached_count for c in self._campaigns),
            "avg_conversion_rate": round(
                sum(c.conversion_rate for c in self._campaigns) / len(self._campaigns), 1
            ),
        }

    # ------------------------------------------------------------------
    # Health equity analysis
    # ------------------------------------------------------------------

    @staticmethod
    def health_equity_analysis(
        population_data: List[Dict[str, Any]],
        group_by: str = "race",
    ) -> Dict[str, Any]:
        groups: Dict[str, List[Dict]] = {}
        for p in population_data:
            key = p.get(group_by, "unknown")
            groups.setdefault(key, []).append(p)

        analysis: Dict[str, Any] = {}
        for group, members in groups.items():
            scores = [m.get("risk_score", 0) for m in members]
            readmissions = [m.get("readmission_rate", 0) for m in members]
            analysis[group] = {
                "count": len(members),
                "avg_risk_score": round(sum(scores) / len(scores), 3) if scores else 0,
                "avg_readmission_rate": round(sum(readmissions) / len(readmissions), 3) if readmissions else 0,
            }

        return {"group_by": group_by, "groups": analysis}
