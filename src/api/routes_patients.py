"""Patient registry and longitudinal patient 360 routes."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from src.api.routes_auth import get_current_user, require_role
from src.services.database import in_memory_store
from src.services.event_bus import prediction_event_bus

router = APIRouter()


class TriggerRequest(BaseModel):
    patient_id: str
    payload: Dict[str, Any] = {}


def _parse_dt(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    try:
        normalized = value.replace("Z", "+00:00")
        parsed = datetime.fromisoformat(normalized)
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed
    except Exception:
        return None


def _in_range(value: Optional[str], from_date: Optional[str], to_date: Optional[str], days: Optional[int]) -> bool:
    if not value:
        return True
    dt = _parse_dt(value)
    if not dt:
        return True
    end = _parse_dt(to_date)
    start = _parse_dt(from_date)
    if days and days > 0 and not start:
        ref = end or datetime.now(timezone.utc)
        start = ref - timedelta(days=days)
    if start and dt < start:
        return False
    if end and dt > end:
        return False
    return True


@router.get("/")
async def list_patients(
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    days: Optional[int] = None,
    current_user: dict = Depends(get_current_user),
):
    records = in_memory_store.find("patient_records")
    if from_date or to_date or days:
        records = [r for r in records if _in_range(r.get("record_date"), from_date, to_date, days)]
    return [
        {
            "patient_id": r["patient_id"],
            "label": f"{r['patient_id']} — {r['first_name']} {r['last_name']}",
            "first_name": r.get("first_name", ""),
            "last_name": r.get("last_name", ""),
            "dob": r.get("dob", ""),
            "gender": r.get("gender", ""),
            "age": r.get("age"),
            "risk_tier": r.get("risk_tier", ""),
            "record_date": r.get("record_date", ""),
        }
        for r in records
    ]


@router.get("/{patient_id}")
async def get_patient(
    patient_id: str,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    days: Optional[int] = None,
    current_user: dict = Depends(get_current_user),
):
    rows = in_memory_store.find("patient_records", {"patient_id": patient_id})
    if from_date or to_date or days:
        rows = [r for r in rows if _in_range(r.get("record_date"), from_date, to_date, days)]
    if not rows:
        raise HTTPException(status_code=404, detail="Patient not found")
    return rows[0]


def _latest(rows: List[Dict[str, Any]], key: str) -> Dict[str, Any] | None:
    if not rows:
        return None
    return sorted(rows, key=lambda r: r.get(key, ""), reverse=True)[0]


@router.get("/{patient_id}/quick-360")
async def get_patient_quick_360(
    patient_id: str,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    days: Optional[int] = None,
    current_user: dict = Depends(get_current_user),
):
    patient_rows = in_memory_store.find("patient_records", {"patient_id": patient_id})
    if not patient_rows:
        raise HTTPException(status_code=404, detail="Patient not found")
    patient = patient_rows[0]

    vitals = sorted(in_memory_store.find("vitals_events", {"patient_id": patient_id}), key=lambda r: r.get("event_time", ""))
    if from_date or to_date or days:
        vitals = [v for v in vitals if _in_range(v.get("event_time"), from_date, to_date, days)]
    vitals_trend = [
        {
            "date": v.get("event_time", "")[:10],
            "heart_rate": v.get("heart_rate"),
            "systolic_bp": v.get("systolic_bp"),
            "oxygen_saturation": v.get("oxygen_saturation"),
            "temperature": v.get("temperature"),
            "wbc": v.get("wbc"),
        }
        for v in vitals[-14:]
    ]

    meds = sorted(in_memory_store.find("medication_orders", {"patient_id": patient_id}), key=lambda r: r.get("prescribed_date", ""))
    refills = in_memory_store.find("medication_refills", {"patient_id": patient_id})
    if from_date or to_date or days:
        meds = [m for m in meds if _in_range(m.get("prescribed_date"), from_date, to_date, days)]
        refills = [r for r in refills if _in_range(r.get("refill_date"), from_date, to_date, days)]
    refill_by_med: Dict[str, List[Dict[str, Any]]] = {}
    for r in refills:
        refill_by_med.setdefault(r["medication_name"], []).append(r)
    medication_history = []
    for m in meds:
        med_refills = sorted(refill_by_med.get(m["medication_name"], []), key=lambda x: x.get("refill_date", ""))
        medication_history.append(
            {
                "name": m["medication_name"],
                "prescribed_date": m.get("prescribed_date", "")[:10],
                "last_refill_date": med_refills[-1]["refill_date"][:10] if med_refills else m.get("prescribed_date", "")[:10],
                "refill_count": len(med_refills),
                "active": m.get("active", True),
                "prescriber": m.get("prescriber", ""),
                "refill_history": [x["refill_date"][:10] for x in med_refills],
            }
        )

    adherence_events = sorted(in_memory_store.find("adherence_events", {"patient_id": patient_id}), key=lambda r: r.get("event_date", ""))
    if from_date or to_date or days:
        adherence_events = [a for a in adherence_events if _in_range(a.get("event_date"), from_date, to_date, days)]
    adherence_trend = [
        {
            "month": a.get("event_date", "")[:7],
            "adherence_rate": a.get("adherence_rate", 0.0),
            "refills_due": a.get("refills_due", 0),
            "refills_completed": a.get("refills_completed", 0),
        }
        for a in adherence_events[-6:]
    ]

    encounters_raw = sorted(in_memory_store.find("encounters", {"patient_id": patient_id}), key=lambda r: r.get("encounter_date", ""), reverse=True)
    if from_date or to_date or days:
        encounters_raw = [e for e in encounters_raw if _in_range(e.get("encounter_date"), from_date, to_date, days)]
    encounters = [
        {
            "encounter_id": e["encounter_id"],
            "date": e.get("encounter_date", "")[:10],
            "type": e.get("encounter_type"),
            "reason": e.get("reason"),
            "attending_doctor": e.get("attending_doctor"),
            "outcome": e.get("outcome"),
        }
        for e in encounters_raw[:20]
    ]

    allergies = in_memory_store.find("allergies", {"patient_id": patient_id})
    sdoh_latest = _latest(in_memory_store.find("sdoh_assessments", {"patient_id": patient_id}), "assessment_date") or {}
    mh_latest = _latest(in_memory_store.find("mental_health_screenings", {"patient_id": patient_id}), "screening_date") or {}
    campaigns = sorted(in_memory_store.find("campaign_events", {"patient_id": patient_id}), key=lambda r: r.get("sent_at", ""), reverse=True)
    alerts = sorted(in_memory_store.find("alert_events", {"patient_id": patient_id}), key=lambda r: r.get("sent_at", ""), reverse=True)
    if from_date or to_date or days:
        campaigns = [c for c in campaigns if _in_range(c.get("sent_at"), from_date, to_date, days)]
        alerts = [a for a in alerts if _in_range(a.get("sent_at"), from_date, to_date, days)]
    care_team = in_memory_store.find("care_team_assignments", {"patient_id": patient_id})

    pred_rows = sorted(in_memory_store.find("predictions", {"patient_id": patient_id}), key=lambda r: r.get("predicted_at", ""), reverse=True)
    if from_date or to_date or days:
        pred_rows = [p for p in pred_rows if _in_range(p.get("predicted_at"), from_date, to_date, days)]
    latest_by_task: Dict[str, Dict[str, Any]] = {}
    for p in pred_rows:
        if p["task_name"] not in latest_by_task:
            latest_by_task[p["task_name"]] = p

    predictions = {
        "readmission_risk": float(latest_by_task.get("readmission_risk", {}).get("prediction_value", 0.0)),
        "sepsis_risk": float(latest_by_task.get("vitals_deterioration", {}).get("prediction_value", 0.0)),
        "bed_fall_risk": float(latest_by_task.get("bed_fall_prediction", {}).get("prediction_value", 0.0)),
        "predicted_los_days": int(round(float(latest_by_task.get("los_prediction", {}).get("prediction_value", patient.get("los", 0) or 0)))),
        "adherence_risk": max(
            0.0,
            min(
                1.0,
                1.0 - float(latest_by_task.get("medication_adherence", {}).get("prediction_value", patient.get("medication_adherence", 0.8))),
            ),
        ),
    }
    outcomes = sorted(in_memory_store.find("actual_outcomes", {"patient_id": patient_id}), key=lambda r: r.get("observed_at", ""), reverse=True)
    if from_date or to_date or days:
        outcomes = [o for o in outcomes if _in_range(o.get("observed_at"), from_date, to_date, days)]
    outcome_by_task: Dict[str, Dict[str, Any]] = {}
    for o in outcomes:
        if o["task_name"] not in outcome_by_task:
            outcome_by_task[o["task_name"]] = o
    comparisons = in_memory_store.find("prediction_vs_actual")
    cmp_by_prediction = {c["prediction_id"]: c for c in comparisons}
    actual_vs_prediction = []
    for task_name, pred in latest_by_task.items():
        out = outcome_by_task.get(task_name)
        cmp_row = cmp_by_prediction.get(pred["prediction_id"], {})
        actual_vs_prediction.append(
            {
                "task_name": task_name,
                "predicted_value": pred.get("prediction_value"),
                "predicted_label": pred.get("prediction_label"),
                "predicted_at": pred.get("predicted_at"),
                "actual_value": out.get("actual_value") if out else None,
                "actual_label": out.get("actual_label") if out else None,
                "observed_at": out.get("observed_at") if out else None,
                "error_value": cmp_row.get("error_value"),
                "is_correct": cmp_row.get("is_correct"),
            }
        )

    latest_vitals = vitals[-1] if vitals else {}
    diagnosis_codes = [d.strip() for d in (patient.get("diagnoses") or "").split(",") if d.strip()]
    meds_current = [m.strip() for m in (patient.get("medications") or "").split(",") if m.strip()]

    return {
        "patient": {
            "patient_id": patient.get("patient_id"),
            "mrn": patient.get("mrn"),
            "first_name": patient.get("first_name"),
            "last_name": patient.get("last_name"),
            "dob": patient.get("dob"),
            "gender": patient.get("gender"),
            "age": patient.get("age"),
            "record_date": patient.get("record_date"),
        },
        "care_team": {
            "pcp": care_team[0]["pcp"] if care_team else "",
            "attending_doctors": sorted({c.get("attending_doctor", "") for c in care_team if c.get("attending_doctor")}),
        },
        "clinical_summary": {
            "diagnoses": diagnosis_codes,
            "current_medications": meds_current,
            "allergies": [
                {"allergen": a.get("allergen"), "reaction": a.get("reaction"), "severity": a.get("severity")}
                for a in allergies
            ],
            "latest_vitals": {
                "temperature": latest_vitals.get("temperature"),
                "heart_rate": latest_vitals.get("heart_rate"),
                "respiratory_rate": latest_vitals.get("respiratory_rate"),
                "oxygen_saturation": latest_vitals.get("oxygen_saturation"),
                "systolic_bp": latest_vitals.get("systolic_bp"),
                "wbc": latest_vitals.get("wbc"),
                "lactate": latest_vitals.get("lactate"),
                "creatinine": latest_vitals.get("creatinine"),
            },
        },
        "vitals_trend": vitals_trend,
        "medication_history": medication_history,
        "adherence_trend": adherence_trend,
        "encounter_history": encounters,
        "sdoh": {
            "housing_stable": sdoh_latest.get("housing_stable"),
            "food_secure": sdoh_latest.get("food_secure"),
            "transportation_access": sdoh_latest.get("transportation_access"),
            "social_isolation": sdoh_latest.get("social_isolation"),
            "health_literacy": sdoh_latest.get("health_literacy"),
        },
        "mental_health": {
            "screening_tool": mh_latest.get("tool_name", "PHQ-9"),
            "last_score": mh_latest.get("score"),
            "risk_level": mh_latest.get("risk_level"),
            "last_screened_date": mh_latest.get("screening_date", "")[:10],
        },
        "campaigns_sent": [
            {
                "date": c.get("sent_at", "")[:10],
                "campaign_name": c.get("campaign_name"),
                "channel": c.get("channel"),
                "status": c.get("status"),
            }
            for c in campaigns[:20]
        ],
        "alerts_sent": [
            {
                "date": a.get("sent_at", "")[:16].replace("T", " "),
                "channel": a.get("channel"),
                "severity": a.get("severity"),
                "message": a.get("message"),
            }
            for a in alerts[:20]
        ],
        "predictions": predictions,
        "actual_vs_prediction": actual_vs_prediction,
        "time_filter": {"from_date": from_date, "to_date": to_date, "days": days},
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


@router.post("/events/admission")
async def on_admission(req: TriggerRequest, _: dict = Depends(require_role("super_admin", "admin", "doctor", "nurse", "it_admin"))):
    event_id = await prediction_event_bus.publish("admission_created", req.patient_id, req.payload)
    return {"status": "queued", "event_id": event_id}


@router.post("/events/discharge")
async def on_discharge(req: TriggerRequest, _: dict = Depends(require_role("super_admin", "admin", "doctor", "nurse", "it_admin"))):
    event_id = await prediction_event_bus.publish("discharge_completed", req.patient_id, req.payload)
    return {"status": "queued", "event_id": event_id}


@router.post("/events/vitals-trigger")
async def on_vitals_trigger(req: TriggerRequest, _: dict = Depends(require_role("super_admin", "admin", "doctor", "nurse", "it_admin"))):
    event_id = await prediction_event_bus.publish("vitals_threshold_triggered", req.patient_id, req.payload)
    return {"status": "queued", "event_id": event_id}


@router.post("/events/daily-adherence")
async def on_daily_adherence(req: TriggerRequest, _: dict = Depends(require_role("super_admin", "admin", "doctor", "nurse", "it_admin"))):
    event_id = await prediction_event_bus.publish("daily_adherence_cycle", req.patient_id, req.payload)
    return {"status": "queued", "event_id": event_id}
