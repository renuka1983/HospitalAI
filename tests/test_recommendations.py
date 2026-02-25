"""Tests for Module 3 – Clinical Recommendations Engine."""

from src.engines.clinical_recommendations import ClinicalRecommendationEngine


def test_sepsis_recommendation():
    engine = ClinicalRecommendationEngine()
    recs = engine.generate_recommendations(
        patient_id="P010",
        diagnoses=["A41.9"],
        vitals={"temperature": 39.5, "heart_rate": 110, "respiratory_rate": 24},
        labs={"wbc": 18},
        medications=[],
        last_visits={},
    )
    sepsis_recs = [r for r in recs if r.urgency == "RED"]
    assert len(sepsis_recs) >= 1
    assert "sepsis" in sepsis_recs[0].recommendation_type.lower()


def test_diabetes_gaps():
    engine = ClinicalRecommendationEngine()
    recs = engine.generate_recommendations(
        patient_id="P011",
        diagnoses=["E11.65"],
        vitals={"temperature": 37},
        labs={"hba1c": 9.5},
        medications=["metformin"],
        last_visits={"last_hba1c_days": 200, "last_urine_albumin_days": 400},
    )
    types = [r.recommendation_type for r in recs]
    assert "lab_test" in types
    assert "medication" in types


def test_heart_failure_sglt2():
    engine = ClinicalRecommendationEngine()
    recs = engine.generate_recommendations(
        patient_id="P012",
        diagnoses=["I50.9"],
        vitals={},
        labs={},
        medications=["lisinopril", "metoprolol"],
        last_visits={},
    )
    sglt2 = [r for r in recs if "SGLT2" in r.description]
    assert len(sglt2) >= 1


def test_api_generate(client):
    resp = client.post("/api/v1/recommendations/generate", json={
        "patient_id": "P020",
        "diagnoses": ["E11.65"],
        "vitals": {},
        "labs": {},
        "medications": [],
        "last_visits": {"last_hba1c_days": 365},
    })
    assert resp.status_code == 200
    assert len(resp.json()) > 0
