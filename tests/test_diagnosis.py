"""Tests for Module 1 – Diagnosis Prediction Engine."""

from src.engines.diagnosis_prediction import DiagnosisPredictionEngine


def test_predict_pneumonia():
    engine = DiagnosisPredictionEngine()
    result = engine.predict(
        patient_id="P001",
        symptoms=["cough", "fever", "dyspnea"],
        vitals={"temperature": 39.0, "respiratory_rate": 24, "oxygen_saturation": 92},
        labs={"wbc": 14},
        age=70,
    )
    assert len(result.predictions) > 0
    codes = [p.icd10_code for p in result.predictions]
    assert "J18.9" in codes, "Expected pneumonia in top predictions"


def test_predict_sepsis():
    engine = DiagnosisPredictionEngine()
    result = engine.predict(
        patient_id="P002",
        symptoms=["fever", "chills", "altered_mental_status", "hypotension"],
        vitals={"temperature": 39.5, "heart_rate": 110, "respiratory_rate": 24, "systolic_bp": 85},
        labs={"wbc": 18, "lactate": 4.5},
    )
    assert result.risk_level in ("HIGH", "VERY_HIGH")
    codes = [p.icd10_code for p in result.predictions]
    assert "A41.9" in codes


def test_empty_symptoms():
    engine = DiagnosisPredictionEngine()
    result = engine.predict(patient_id="P003", symptoms=[], vitals={}, labs={})
    assert result.risk_level == "LOW"
    assert len(result.recommended_tests) > 0


def test_api_predict(client):
    response = client.post("/api/v1/diagnosis/predict", json={
        "patient_id": "P004",
        "symptoms": ["chest_pain", "diaphoresis"],
        "vitals": {"heart_rate": 110},
        "labs": {"troponin": 0.12},
    })
    assert response.status_code == 200
    data = response.json()
    assert data["patient_id"] == "P004"
    assert len(data["predictions"]) > 0
