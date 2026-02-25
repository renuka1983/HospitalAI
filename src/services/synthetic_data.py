"""Deterministic synthetic longitudinal data generation for ML platform."""

from __future__ import annotations

from datetime import datetime, timezone, timedelta
from random import Random
from typing import Dict, List

from src.services.database import in_memory_store


def _risk_tier(score: float) -> str:
    if score >= 0.8:
        return "CRITICAL"
    if score >= 0.6:
        return "HIGH"
    if score >= 0.35:
        return "MODERATE"
    return "LOW"


def _str_bool(rng: Random, p_true: float) -> bool:
    return rng.random() < p_true


def seed_synthetic_platform_data(patient_count: int = 1000, seed: int = 20260224) -> Dict[str, int]:
    """
    Seed deterministic synthetic patient longitudinal data into in-memory store.

    Returns counts for key collections.
    """
    if in_memory_store.count("patient_records") >= patient_count:
        return {
            "patients": in_memory_store.count("patient_records"),
            "encounters": in_memory_store.count("encounters"),
            "vitals_events": in_memory_store.count("vitals_events"),
            "medication_orders": in_memory_store.count("medication_orders"),
            "medication_refills": in_memory_store.count("medication_refills"),
        }

    # Clear platform collections to keep deterministic reload behavior.
    for collection in [
        "patient_records",
        "encounters",
        "admissions",
        "discharges",
        "vitals_events",
        "medication_orders",
        "medication_refills",
        "adherence_events",
        "allergies",
        "sdoh_assessments",
        "mental_health_screenings",
        "care_team_assignments",
        "campaign_events",
        "alert_events",
        "predictions",
        "actual_outcomes",
        "prediction_vs_actual",
        "prediction_jobs",
        "feature_snapshots",
    ]:
        in_memory_store.clear(collection)

    rng = Random(seed)
    now = datetime.now(timezone.utc)

    first_names = ["John", "Jane", "Maria", "Robert", "David", "Emily", "Priya", "Michael", "Aisha", "Rahul"]
    last_names = ["Doe", "Smith", "Patel", "Johnson", "Garcia", "Brown", "Nguyen", "Miller", "Rao", "Wilson"]
    units = ["ICU-A", "ICU-B", "Med-Surg", "ED", "Cardiology", "Oncology", "Pediatrics", "Ortho"]
    med_pool = [
        "metformin",
        "insulin_glargine",
        "lisinopril",
        "amlodipine",
        "atorvastatin",
        "furosemide",
        "aspirin",
        "warfarin",
        "meropenem",
        "vancomycin",
    ]
    diagnoses_pool = ["I10", "E11.65", "I50.9", "N18.3", "A41.9", "J18.9", "N17.9", "E78.5", "Z79.4", "I25.10"]
    attending_pool = ["Dr. A. Mehta", "Dr. S. Rao", "Dr. L. Chen", "Dr. J. Williams", "Dr. P. Narayan"]
    pcp_pool = ["Dr. Emily Carter", "Dr. Helen Park", "Dr. Victor James", "Dr. Nina Lopez"]
    campaign_pool = [
        "Diabetes education outreach",
        "Medication adherence support",
        "Annual wellness reminder",
        "Heart failure self-care program",
    ]
    alert_msgs = [
        "Abnormal vitals trend detected",
        "Missed refill reminder",
        "Follow-up appointment due",
        "High readmission risk",
        "Care gap: overdue lab",
    ]

    for i in range(1, patient_count + 1):
        pid = f"P{i:04d}"
        mrn = f"MRN{i:05d}"
        fn = first_names[rng.randint(0, len(first_names) - 1)]
        ln = last_names[rng.randint(0, len(last_names) - 1)]
        age = rng.randint(18, 92)
        gender = "F" if _str_bool(rng, 0.52) else "M"
        risk_score = round(rng.random(), 2)
        tier = _risk_tier(risk_score)
        chronic_conditions = int(max(0, min(9, round(risk_score * 8 + rng.randint(-1, 2)))))
        prior_adm_12m = int(max(0, min(8, round(risk_score * 6 + rng.randint(-1, 1)))))
        los = int(max(1, min(20, round(2 + risk_score * 12 + rng.randint(-2, 2)))))
        temp = round(36.2 + risk_score * 2.4 + rng.uniform(-0.4, 0.5), 1)
        hr = int(max(48, min(140, round(62 + risk_score * 58 + rng.randint(-6, 8)))))
        rr = int(max(10, min(34, round(14 + risk_score * 10 + rng.randint(-2, 2)))))
        spo2 = int(max(84, min(100, round(98 - risk_score * 8 + rng.randint(-1, 1)))))
        sbp = int(max(85, min(190, round(110 + risk_score * 38 + rng.randint(-10, 10)))))
        wbc = round(max(3.0, min(25.0, 5.0 + risk_score * 14 + rng.uniform(-1.2, 1.2))), 1)
        lactate = round(max(0.4, min(8.0, 0.8 + risk_score * 3.5 + rng.uniform(-0.2, 0.3))), 1)
        troponin = round(max(0.0, min(4.0, risk_score * 0.35 + rng.uniform(0.0, 0.05))), 2)
        creatinine = round(max(0.5, min(5.5, 0.7 + risk_score * 2.2 + rng.uniform(-0.2, 0.2))), 1)
        potassium = round(max(3.0, min(6.0, 3.8 + risk_score * 0.9 + rng.uniform(-0.2, 0.2))), 1)
        baseline_creatinine = round(max(0.5, creatinine - rng.uniform(0.1, 0.8)), 1)
        hba1c = round(max(4.8, min(13.2, 5.2 + risk_score * 5.0 + rng.uniform(-0.5, 0.6))), 1)
        bmi = round(max(17.0, min(46.0, 22 + risk_score * 13 + rng.uniform(-2.0, 2.2))), 1)
        med_adherence = round(max(0.35, min(0.99, 0.96 - risk_score * 0.45 + rng.uniform(-0.05, 0.05))), 2)
        med_fill_rate = round(max(0.3, min(0.99, med_adherence + rng.uniform(-0.08, 0.06))), 2)
        med_count = rng.randint(2, 5)
        meds = rng.sample(med_pool, med_count)
        diag_count = rng.randint(2, 4)
        diagnoses = rng.sample(diagnoses_pool, diag_count)
        unit = units[rng.randint(0, len(units) - 1)]
        record_date = now - timedelta(minutes=rng.randint(1, 240))
        admission_date = now - timedelta(days=los)
        discharge_disposition = "home" if risk_score < 0.6 else ("snf" if risk_score < 0.85 else "rehab")

        patient_record = {
            "patient_id": pid,
            "mrn": mrn,
            "first_name": fn,
            "last_name": ln,
            "dob": f"{now.year - age:04d}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}",
            "gender": gender,
            "age": age,
            "temperature": temp,
            "heart_rate": hr,
            "respiratory_rate": rr,
            "oxygen_saturation": spo2,
            "systolic_bp": sbp,
            "wbc": wbc,
            "lactate": lactate,
            "troponin": troponin,
            "creatinine": creatinine,
            "potassium": potassium,
            "baseline_creatinine": baseline_creatinine,
            "hba1c": hba1c,
            "bmi": bmi,
            "diagnoses": ",".join(diagnoses),
            "symptoms": "fatigue,cough" if risk_score < 0.5 else "fever,dyspnea,fatigue",
            "medications": ",".join(meds),
            "chronic_conditions": chronic_conditions,
            "prior_admissions_12m": prior_adm_12m,
            "los": los,
            "drg": str(250 + rng.randint(0, 600)),
            "admission_date": admission_date.strftime("%Y-%m-%d"),
            "discharge_disposition": discharge_disposition,
            "has_follow_up": _str_bool(rng, 0.72),
            "mobility_status": "ambulatory" if risk_score < 0.45 else ("limited" if risk_score < 0.8 else "bedbound"),
            "medication_adherence": med_adherence,
            "complications": "" if risk_score < 0.65 else "AKI,sepsis",
            "unit": unit,
            "risk_score": risk_score,
            "risk_tier": tier,
            "housing_stable": _str_bool(rng, 0.85),
            "food_secure": _str_bool(rng, 0.82),
            "transportation_access": _str_bool(rng, 0.8),
            "social_isolation": _str_bool(rng, 0.24),
            "health_literacy": "limited" if _str_bool(rng, 0.22) else "adequate",
            "portal_logins_30d": rng.randint(0, 20),
            "kept_appointments": rng.randint(1, 10),
            "total_appointments": rng.randint(2, 12),
            "medication_fill_rate": med_fill_rate,
            "education_modules_completed": rng.randint(0, 6),
            "education_modules_assigned": rng.randint(1, 7),
            "record_date": record_date.isoformat(),
        }
        in_memory_store.insert("patient_records", patient_record)

        admission_id = f"ADM-{pid}"
        in_memory_store.insert("admissions", {
            "admission_id": admission_id,
            "patient_id": pid,
            "admission_date": admission_date.isoformat(),
            "discharge_date": record_date.isoformat(),
            "unit": unit,
            "diagnosis": diagnoses[0],
            "drg": patient_record["drg"],
            "status": "discharged",
        })
        in_memory_store.insert("discharges", {
            "discharge_id": f"DSC-{pid}",
            "patient_id": pid,
            "admission_id": admission_id,
            "discharge_date": record_date.isoformat(),
            "discharge_disposition": discharge_disposition,
            "actual_los_days": los,
        })

        # Historical encounters and vitals
        for e_idx in range(8):
            e_date = now - timedelta(days=e_idx * rng.randint(9, 26))
            in_memory_store.insert("encounters", {
                "encounter_id": f"ENC-{pid}-{e_idx+1}",
                "patient_id": pid,
                "encounter_type": ["Inpatient", "ED", "Outpatient", "Telehealth"][e_idx % 4],
                "reason": ["Chest pain", "Follow-up", "Medication review", "Dyspnea", "DM management"][e_idx % 5],
                "attending_doctor": attending_pool[e_idx % len(attending_pool)],
                "pcp": pcp_pool[e_idx % len(pcp_pool)],
                "encounter_date": e_date.isoformat(),
                "outcome": ["Discharged", "Admitted", "Improved", "Follow-up advised"][e_idx % 4],
            })

        for d_idx in range(30):
            d = now - timedelta(days=(29 - d_idx))
            in_memory_store.insert("vitals_events", {
                "event_id": f"VIT-{pid}-{d_idx+1}",
                "patient_id": pid,
                "event_time": d.isoformat(),
                "temperature": round(max(35.8, min(40.5, temp + rng.uniform(-0.7, 0.7))), 1),
                "heart_rate": int(max(45, min(150, hr + rng.randint(-10, 10)))),
                "respiratory_rate": int(max(10, min(36, rr + rng.randint(-3, 3)))),
                "oxygen_saturation": int(max(82, min(100, spo2 + rng.randint(-3, 2)))),
                "systolic_bp": int(max(80, min(200, sbp + rng.randint(-14, 14)))),
                "wbc": round(max(2.5, min(27.0, wbc + rng.uniform(-1.7, 1.8))), 1),
                "lactate": round(max(0.4, min(8.5, lactate + rng.uniform(-0.4, 0.5))), 1),
                "creatinine": round(max(0.4, min(6.0, creatinine + rng.uniform(-0.3, 0.3))), 1),
            })

        for m_idx, med in enumerate(meds):
            p_date = now - timedelta(days=120 - m_idx * 8)
            in_memory_store.insert("medication_orders", {
                "order_id": f"MORD-{pid}-{m_idx+1}",
                "patient_id": pid,
                "medication_name": med,
                "prescribed_date": p_date.isoformat(),
                "prescriber": attending_pool[m_idx % len(attending_pool)],
                "dose": "10 mg",
                "frequency": "daily",
                "active": True,
            })
            for r_idx in range(rng.randint(2, 5)):
                r_date = p_date + timedelta(days=30 * (r_idx + 1))
                if r_date > now:
                    break
                in_memory_store.insert("medication_refills", {
                    "refill_id": f"RFL-{pid}-{m_idx+1}-{r_idx+1}",
                    "patient_id": pid,
                    "medication_name": med,
                    "refill_date": r_date.isoformat(),
                    "days_supply": 30,
                })

        for a_idx in range(6):
            m = now - timedelta(days=(150 - a_idx * 30))
            rate = round(max(0.35, min(0.99, med_adherence + rng.uniform(-0.1, 0.08))), 2)
            due = rng.randint(1, 5)
            completed = max(0, min(due, due + rng.randint(-2, 1)))
            in_memory_store.insert("adherence_events", {
                "event_id": f"ADH-{pid}-{a_idx+1}",
                "patient_id": pid,
                "event_date": m.isoformat(),
                "adherence_rate": rate,
                "refills_due": due,
                "refills_completed": completed,
            })

        for al_idx, allergen in enumerate(["Penicillin", "Contrast dye"]):
            in_memory_store.insert("allergies", {
                "allergy_id": f"ALG-{pid}-{al_idx+1}",
                "patient_id": pid,
                "allergen": allergen,
                "reaction": "Rash" if al_idx == 0 else "Hives",
                "severity": "Moderate" if al_idx == 0 else "Mild",
            })

        in_memory_store.insert("sdoh_assessments", {
            "assessment_id": f"SDOH-{pid}",
            "patient_id": pid,
            "assessment_date": (now - timedelta(days=rng.randint(10, 70))).isoformat(),
            "housing_stable": patient_record["housing_stable"],
            "food_secure": patient_record["food_secure"],
            "transportation_access": patient_record["transportation_access"],
            "social_isolation": patient_record["social_isolation"],
            "health_literacy": patient_record["health_literacy"],
        })

        mh_score = rng.randint(2, 20)
        in_memory_store.insert("mental_health_screenings", {
            "screening_id": f"MHS-{pid}",
            "patient_id": pid,
            "screening_date": (now - timedelta(days=rng.randint(7, 60))).isoformat(),
            "tool_name": "PHQ-9",
            "score": mh_score,
            "risk_level": "HIGH" if mh_score >= 15 else ("MODERATE" if mh_score >= 8 else "LOW"),
        })

        for c_idx in range(2):
            in_memory_store.insert("care_team_assignments", {
                "assignment_id": f"CTA-{pid}-{c_idx+1}",
                "patient_id": pid,
                "pcp": pcp_pool[c_idx % len(pcp_pool)],
                "attending_doctor": attending_pool[(i + c_idx) % len(attending_pool)],
                "assigned_date": (now - timedelta(days=60 - c_idx * 25)).isoformat(),
            })

        for c_idx in range(4):
            in_memory_store.insert("campaign_events", {
                "campaign_event_id": f"CMP-{pid}-{c_idx+1}",
                "patient_id": pid,
                "campaign_name": campaign_pool[c_idx % len(campaign_pool)],
                "channel": ["SMS", "Email", "Portal", "Phone"][c_idx % 4],
                "status": ["Delivered", "Opened", "Completed", "Delivered"][c_idx % 4],
                "sent_at": (now - timedelta(days=15 * c_idx)).isoformat(),
            })

        for al_idx in range(5):
            in_memory_store.insert("alert_events", {
                "alert_event_id": f"ALE-{pid}-{al_idx+1}",
                "patient_id": pid,
                "severity": ["RED", "YELLOW", "GREEN"][al_idx % 3],
                "channel": ["EHR", "SMS", "Portal"][al_idx % 3],
                "message": alert_msgs[al_idx % len(alert_msgs)],
                "sent_at": (now - timedelta(days=6 * al_idx)).isoformat(),
            })

    return {
        "patients": in_memory_store.count("patient_records"),
        "encounters": in_memory_store.count("encounters"),
        "vitals_events": in_memory_store.count("vitals_events"),
        "medication_orders": in_memory_store.count("medication_orders"),
        "medication_refills": in_memory_store.count("medication_refills"),
    }
