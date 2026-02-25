"""
Module 7 – Financial & Revenue Cycle Management
Coding optimisation, denial management, cost analysis.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

DRG_WEIGHTS: Dict[str, Dict] = {
    "871": {"description": "Septicemia without MV >96 hours with MCC", "weight": 1.8782, "gmlos": 5.4},
    "470": {"description": "Major Hip/Knee Joint Replacement", "weight": 1.7638, "gmlos": 2.9},
    "291": {"description": "Heart Failure & Shock with MCC", "weight": 1.3520, "gmlos": 5.2},
    "193": {"description": "Pneumonia with MCC", "weight": 1.2044, "gmlos": 4.8},
    "689": {"description": "Kidney & UTI with MCC", "weight": 1.0515, "gmlos": 4.3},
    "392": {"description": "Oesophagitis & GI with MCC", "weight": 1.0000, "gmlos": 3.8},
}

HCC_CODE_MAP: Dict[str, str] = {
    "E11.65": "HCC 18 – Diabetes with Complications",
    "I50.9":  "HCC 85 – Heart Failure",
    "J44.1":  "HCC 111 – COPD",
    "N18.3":  "HCC 138 – CKD Stage 3",
    "N18.4":  "HCC 137 – CKD Stage 4",
    "I25.10": "HCC 88 – Coronary Artery Disease",
    "F32.1":  "HCC 59 – Major Depression",
    "C34.90": "HCC 9 – Lung Cancer",
}


@dataclass
class CodingOpportunity:
    patient_id: str
    current_drg: str
    suggested_drg: Optional[str]
    missed_hcc_codes: List[str] = field(default_factory=list)
    estimated_revenue_impact: float = 0.0
    recommendations: List[str] = field(default_factory=list)


@dataclass
class DenialRecord:
    claim_id: str
    payer: str
    denial_code: str
    denial_reason: str
    billed_amount: float
    appeal_status: str = "pending"


class RevenueCycleEngine:
    """Identifies coding gaps, denial patterns, and cost-reduction opportunities."""

    def __init__(self, base_rate: float = 6_500.0):
        self.base_rate = base_rate
        self._denials: List[DenialRecord] = []

    # ------------------------------------------------------------------
    # Coding optimisation
    # ------------------------------------------------------------------

    def analyse_coding(
        self,
        patient_id: str,
        diagnoses: List[str],
        procedures: List[str],
        current_drg: str,
    ) -> CodingOpportunity:
        missed_hccs = [
            f"{code} -> {HCC_CODE_MAP[code]}"
            for code in diagnoses
            if code in HCC_CODE_MAP
        ]

        suggested_drg: Optional[str] = None
        impact = 0.0
        recs: List[str] = []

        if current_drg in DRG_WEIGHTS:
            current_weight = DRG_WEIGHTS[current_drg]["weight"]
            for drg_code, info in DRG_WEIGHTS.items():
                if info["weight"] > current_weight and drg_code != current_drg:
                    suggested_drg = drg_code
                    impact = (info["weight"] - current_weight) * self.base_rate
                    recs.append(
                        f"Review for DRG {drg_code} ({info['description']}) – "
                        f"estimated +${impact:,.0f}"
                    )
                    break

        if missed_hccs:
            recs.append(f"Capture {len(missed_hccs)} missed HCC code(s) for RAF improvement")

        return CodingOpportunity(
            patient_id=patient_id,
            current_drg=current_drg,
            suggested_drg=suggested_drg,
            missed_hcc_codes=missed_hccs,
            estimated_revenue_impact=round(impact, 2),
            recommendations=recs,
        )

    # ------------------------------------------------------------------
    # Denial management
    # ------------------------------------------------------------------

    def record_denial(self, claim_id: str, payer: str, code: str, reason: str, amount: float):
        self._denials.append(DenialRecord(
            claim_id=claim_id, payer=payer,
            denial_code=code, denial_reason=reason,
            billed_amount=amount,
        ))

    def denial_analysis(self) -> Dict[str, Any]:
        if not self._denials:
            return {"total_denials": 0, "by_payer": {}, "top_reasons": [], "total_at_risk": 0}

        by_payer: Dict[str, Dict[str, Any]] = {}
        reason_count: Dict[str, int] = {}

        for d in self._denials:
            p = by_payer.setdefault(d.payer, {"count": 0, "amount": 0.0})
            p["count"] += 1
            p["amount"] += d.billed_amount
            reason_count[d.denial_reason] = reason_count.get(d.denial_reason, 0) + 1

        top_reasons = sorted(reason_count.items(), key=lambda x: x[1], reverse=True)[:5]

        return {
            "total_denials": len(self._denials),
            "by_payer": by_payer,
            "top_reasons": [{"reason": r, "count": c} for r, c in top_reasons],
            "total_at_risk": sum(d.billed_amount for d in self._denials),
        }

    # ------------------------------------------------------------------
    # Cost analysis
    # ------------------------------------------------------------------

    @staticmethod
    def case_cost_analysis(
        drg: str,
        actual_los: float,
        supply_cost: float,
        pharmacy_cost: float,
        labour_cost: float,
    ) -> Dict[str, Any]:
        info = DRG_WEIGHTS.get(drg, {"gmlos": 4.0, "weight": 1.0})
        expected_los = info["gmlos"]
        excess_days = max(0, actual_los - expected_los)
        cost_per_day = (supply_cost + pharmacy_cost + labour_cost) / actual_los if actual_los else 0
        excess_cost = excess_days * cost_per_day

        return {
            "drg": drg,
            "expected_los": expected_los,
            "actual_los": actual_los,
            "excess_days": round(excess_days, 1),
            "total_cost": round(supply_cost + pharmacy_cost + labour_cost, 2),
            "cost_per_day": round(cost_per_day, 2),
            "excess_cost": round(excess_cost, 2),
            "cost_breakdown": {
                "supply": supply_cost,
                "pharmacy": pharmacy_cost,
                "labour": labour_cost,
            },
        }

    @staticmethod
    def readmission_cost_estimate(
        readmission_count: int,
        avg_cost_per_readmission: float = 15_000.0,
        cms_penalty_pct: float = 0.03,
        total_medicare_revenue: float = 50_000_000.0,
    ) -> Dict[str, float]:
        direct_cost = readmission_count * avg_cost_per_readmission
        penalty = total_medicare_revenue * cms_penalty_pct
        return {
            "readmission_count": readmission_count,
            "direct_cost": direct_cost,
            "cms_penalty_estimate": round(penalty, 2),
            "total_financial_impact": round(direct_cost + penalty, 2),
        }
