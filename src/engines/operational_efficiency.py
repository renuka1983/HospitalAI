"""
Module 5 – Operational Efficiency Optimisation
Bed management, staffing, discharge prediction, supply chain.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class BedRecommendation:
    recommendation_id: str
    recommendation_type: str
    patient_id: str
    message: str
    urgency: str
    estimated_impact: str


class OperationalEfficiencyEngine:

    # ------------------------------------------------------------------
    # Discharge readiness
    # ------------------------------------------------------------------

    @staticmethod
    def predict_discharge_readiness(
        patient_id: str,
        admission_date: str,
        diagnosis: str,
        complications: Optional[List[str]] = None,
        mobility_status: str = "ambulatory",
        medication_adherence: float = 1.0,
        vital_stability: bool = True,
        pending_results: bool = False,
    ) -> Tuple[float, List[str]]:
        complications = complications or []
        score = 1.0
        barriers: List[str] = []

        if "sepsis" in complications or "unstable_arrhythmia" in complications:
            score -= 0.4
            barriers.append("Pending clinical stability")
        if not vital_stability:
            score -= 0.25
            barriers.append("Vital signs not at baseline")
        if pending_results:
            score -= 0.15
            barriers.append("Pending critical results")
        if medication_adherence < 0.8:
            score -= 0.2
            barriers.append("Medication adherence counselling needed")
        if mobility_status in ("immobile", "requiring_assistance"):
            score -= 0.2
            barriers.append("Mobility / PT assessment needed")

        days_admitted = (datetime.now() - datetime.fromisoformat(admission_date)).days
        if days_admitted < 1:
            score -= 0.3
            barriers.append("Observation period not met")

        return max(0.0, round(score, 2)), barriers

    # ------------------------------------------------------------------
    # Bed availability prediction
    # ------------------------------------------------------------------

    @staticmethod
    def predict_bed_availability(
        unit: str,
        total_beds: int,
        current_occupancy: int,
        avg_los_by_diagnosis: Dict[str, float],
        current_patient_diagnoses: List[str],
    ) -> Dict:
        expected_24h = 0.0
        expected_48h = 0.0
        for dx in current_patient_diagnoses:
            avg_los = avg_los_by_diagnosis.get(dx, 3.0)
            expected_24h += 1.0 / avg_los
            expected_48h += 2.0 / avg_los

        return {
            "unit": unit,
            "total_beds": total_beds,
            "current_occupancy": current_occupancy,
            "occupancy_pct": round(current_occupancy / total_beds * 100, 1),
            "expected_discharges_24h": int(expected_24h),
            "expected_discharges_48h": int(expected_48h),
            "projected_available_24h": max(0, total_beds - current_occupancy + int(expected_24h)),
            "projected_available_48h": max(0, total_beds - current_occupancy + int(expected_48h)),
        }

    # ------------------------------------------------------------------
    # Staffing optimisation
    # ------------------------------------------------------------------

    @staticmethod
    def optimise_staffing(
        patient_acuities: List[float],
        current_nurses: int,
        current_doctors: int,
    ) -> Dict[str, int]:
        if not patient_acuities:
            return {
                "recommended_nurses": 0, "recommended_doctors": 0,
                "current_nurses": current_nurses, "current_doctors": current_doctors,
                "nurse_gap": -current_nurses, "doctor_gap": -current_doctors,
            }

        avg_acuity = float(np.mean(patient_acuities))
        n_patients = len(patient_acuities)

        if avg_acuity > 0.7:
            nurse_ratio, doc_ratio = 1 / 2, 1 / 8
        elif avg_acuity > 0.4:
            nurse_ratio, doc_ratio = 1 / 4, 1 / 15
        else:
            nurse_ratio, doc_ratio = 1 / 6, 1 / 20

        rec_nurses = max(1, int(np.ceil(n_patients * nurse_ratio)))
        rec_docs = max(1, int(np.ceil(n_patients * doc_ratio)))

        return {
            "recommended_nurses": rec_nurses,
            "recommended_doctors": rec_docs,
            "current_nurses": current_nurses,
            "current_doctors": current_doctors,
            "nurse_gap": rec_nurses - current_nurses,
            "doctor_gap": rec_docs - current_doctors,
        }

    # ------------------------------------------------------------------
    # Supply chain optimisation
    # ------------------------------------------------------------------

    @staticmethod
    def optimise_supply_ordering(
        current_inventory: Dict[str, int],
        daily_consumption_rate: Dict[str, float],
        lead_time_days: Dict[str, int],
        reorder_point_days: int = 7,
    ) -> Dict[str, Dict]:
        results: Dict[str, Dict] = {}
        for item, qty in current_inventory.items():
            usage = daily_consumption_rate.get(item, 0)
            lead = lead_time_days.get(item, 3)
            safety_stock = usage * lead * 1.5
            reorder_pt = usage * (lead + reorder_point_days) + safety_stock
            eoq = int(usage * 30)

            if qty < safety_stock:
                action = "CRITICAL_REORDER"
            elif qty < reorder_pt:
                action = "REORDER"
            else:
                action = "ADEQUATE"

            results[item] = {
                "current_qty": qty,
                "daily_usage": usage,
                "safety_stock": int(safety_stock),
                "reorder_point": int(reorder_pt),
                "economic_order_qty": eoq,
                "action": action,
                "days_until_stockout": round(qty / usage, 1) if usage > 0 else float("inf"),
            }
        return results

    # ------------------------------------------------------------------
    # ED throughput
    # ------------------------------------------------------------------

    @staticmethod
    def estimate_ed_throughput(
        patients_waiting: int,
        avg_treatment_time_min: float,
        active_providers: int,
    ) -> Dict:
        capacity_per_hour = active_providers * (60 / avg_treatment_time_min)
        wait_hours = patients_waiting / capacity_per_hour if capacity_per_hour else float("inf")
        return {
            "patients_waiting": patients_waiting,
            "capacity_per_hour": round(capacity_per_hour, 1),
            "estimated_wait_hours": round(wait_hours, 2),
            "bottleneck": wait_hours > 2,
        }
