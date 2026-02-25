"""Quick demo - exercises key endpoints across all 14 modules."""

import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

import httpx

BASE = "http://127.0.0.1:9000/api/v1"


def section(title):
    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print("=" * 60)


def main():
    # Module 1 – Diagnosis Prediction
    section("Module 1: Diagnosis Prediction")
    r = httpx.post(f"{BASE}/diagnosis/predict", json={
        "patient_id": "DEMO-001",
        "symptoms": ["fever", "cough", "dyspnea", "chest_pain"],
        "vitals": {"temperature": 39.0, "respiratory_rate": 24, "oxygen_saturation": 92},
        "labs": {"wbc": 14, "procalcitonin": 0.8},
        "age": 68,
    }).json()
    for p in r["predictions"][:3]:
        print(f"  {p['icd10_code']} - {p['description']}  (conf: {p['confidence']})")
    print(f"  Risk level: {r['risk_level']}")
    tests = ", ".join(r["recommended_tests"][:5])
    print(f"  Recommended tests: {tests}")

    # Module 3 – Clinical Recommendations
    section("Module 3: Clinical Recommendations")
    recs = httpx.post(f"{BASE}/recommendations/generate", json={
        "patient_id": "DEMO-001",
        "diagnoses": ["E11.65", "I50.9"],
        "vitals": {"temperature": 37},
        "labs": {"hba1c": 9.5},
        "medications": ["metformin"],
        "last_visits": {"last_hba1c_days": 200},
    }).json()
    print(f"  {len(recs)} recommendation(s) generated:")
    for rec in recs[:4]:
        print(f"    [{rec['urgency']}] {rec['description']}")

    # Module 4 – Patient Monitoring
    section("Module 4: Patient Monitoring & Alerts")
    alerts = httpx.post(f"{BASE}/monitoring/check", json={
        "patient_id": "DEMO-002",
        "vitals": {
            "temperature": 39.2, "heart_rate": 115,
            "respiratory_rate": 26, "oxygen_saturation": 91, "systolic_bp": 88,
        },
        "labs": {"wbc": 16, "lactate": 4.5, "creatinine": 2.1},
        "clinical_context": {"baseline_creatinine": 1.0},
    }).json()
    print(f"  {len(alerts)} alert(s):")
    for a in alerts:
        print(f"    [{a['severity']}] {a['alert_type']}: {a['message']}")

    # Module 5 – Operations
    section("Module 5: Operational Efficiency")
    staffing = httpx.post(f"{BASE}/operations/staffing", json={
        "patient_acuities": [0.8, 0.9, 0.7, 0.85, 0.6, 0.75],
        "current_nurses": 2,
        "current_doctors": 1,
    }).json()
    print(f"  Recommended nurses: {staffing['recommended_nurses']} (gap: {staffing['nurse_gap']})")
    print(f"  Recommended doctors: {staffing['recommended_doctors']} (gap: {staffing['doctor_gap']})")

    # Module 6 – Quality
    section("Module 6: Quality & Compliance")
    httpx.post(f"{BASE}/quality/measures/update", json={
        "measure_id": "SEP-1", "numerator": 82, "denominator": 100, "period": "2026-Q1",
    })
    httpx.post(f"{BASE}/quality/measures/update", json={
        "measure_id": "VTE-1", "numerator": 86, "denominator": 100, "period": "2026-Q1",
    })
    dash = httpx.get(f"{BASE}/quality/dashboard", params={"period": "2026-Q1"}).json()
    print(f"  Overall compliance: {dash['overall_compliance']}%")
    for m in dash["measures"]:
        print(f"    [{m['status']}] {m['measure_id']}: {m['rate']}% (target {m['target']}%)")

    # Module 7 – Revenue Cycle
    section("Module 7: Revenue Cycle")
    coding = httpx.post(f"{BASE}/financial/coding-analysis", json={
        "patient_id": "DEMO-003",
        "diagnoses": ["E11.65", "I50.9", "N18.3"],
        "current_drg": "291",
    }).json()
    print(f"  Current DRG: {coding['current_drg']}")
    print(f"  Missed HCC codes: {len(coding['missed_hcc_codes'])}")
    for h in coding["missed_hcc_codes"]:
        print(f"    - {h}")

    # Module 8 – Infection Control
    section("Module 8: Infection Control")
    httpx.post(f"{BASE}/infection-control/report", json={
        "infection_type": "CLABSI", "patient_id": "DEMO-004",
        "unit": "ICU-A", "organism": "Staph aureus",
    })
    surv = httpx.get(f"{BASE}/infection-control/surveillance").json()
    print(f"  Total infections (30d): {surv['total_infections']}")
    print(f"  By type: {surv['by_type']}")

    # Module 9 – Advanced Analytics
    section("Module 9: Advanced Analytics")
    readm = httpx.post(f"{BASE}/analytics/predict-readmission", json={
        "patient_id": "DEMO-005", "age": 72,
        "chronic_conditions": 5, "prior_admissions_12m": 3,
        "los": 8, "discharge_disposition": "SNF", "has_follow_up": False,
    }).json()
    print(f"  Readmission probability: {readm['probability']}")
    print(f"  Risk factors: {', '.join(readm['risk_factors'])}")

    # Module 10 – Patient Engagement
    section("Module 10: Patient Engagement")
    eng = httpx.post(f"{BASE}/engagement/engagement-score", json={
        "patient_id": "DEMO-006",
        "portal_logins_30d": 1,
        "kept_appointments": 2,
        "total_appointments": 5,
        "medication_fill_rate": 0.6,
        "education_modules_completed": 1,
        "education_modules_assigned": 4,
    }).json()
    print(f"  Overall score: {eng['overall_score']}")
    print(f"  Risk of disengagement: {eng['risk_of_disengagement']}")

    # Module 11 – Telehealth
    section("Module 11: Telehealth & RPM")
    reading = httpx.post(f"{BASE}/telehealth/rpm/reading", json={
        "patient_id": "DEMO-007", "device_type": "bp_cuff",
        "reading_type": "blood_pressure_systolic", "value": 185, "unit": "mmHg",
    }).json()
    print(f"  BP reading: {reading['value']} {reading.get('unit', 'mmHg')}")
    print(f"  Alert triggered: {reading['alert_triggered']} ({reading['alert_severity']})")

    # Module 12 – Workforce
    section("Module 12: Workforce Management")
    httpx.post(f"{BASE}/workforce/staff/register", json={
        "staff_id": "RN-001", "name": "Jane Smith",
        "role": "RN", "department": "ICU",
        "certifications": ["BLS", "ACLS", "CCRN"],
    })
    staff = httpx.get(f"{BASE}/workforce/staff/RN-001").json()
    print(f"  Registered: {staff['name']} ({staff['role']}, {staff['department']})")

    # Module 13 – Population Health
    section("Module 13: Population Health")
    sdoh = httpx.post(f"{BASE}/population-health/sdoh/assess", json={
        "patient_id": "DEMO-008",
        "housing_stable": False,
        "food_secure": False,
        "transportation_access": True,
        "social_isolation": True,
        "health_literacy": "low",
    }).json()
    print(f"  SDOH risk factors: {sdoh['sdoh_risk_count']}")
    print(f"  Referrals: {', '.join(sdoh['referrals'])}")

    # Module 14 – Data Integration
    section("Module 14: Data Integration (HL7 Parse)")
    hl7 = httpx.post(f"{BASE}/integration/hl7/parse", json={
        "raw_message": (
            "MSH|^~\\&|ADT|HOSPITAL|ANALYTICS|HQ|20260223||ADT^A01|MSG001|P|2.5\n"
            "PID|1||P12345^^^MRN||Doe^John||19500115|M\n"
            "DG1|1||J18.9^Pneumonia^ICD10"
        ),
    }).json()
    print(f"  Message: {hl7['message_type']}^{hl7['event_type']}")
    print(f"  Patient: {hl7['patient_id']}")
    patient = hl7["parsed_data"].get("patient", {})
    print(f"  Name: {patient.get('first_name')} {patient.get('last_name')}")

    # Health check
    section("System Health")
    h = httpx.get("http://127.0.0.1:9000/health").json()
    print(f"  Status: {h['status']}")
    print(f"  Version: {h['version']}")
    print(f"  Modules loaded: {h['modules_loaded']}")
    print(f"\n  Swagger UI: http://127.0.0.1:9000/docs")


if __name__ == "__main__":
    main()
