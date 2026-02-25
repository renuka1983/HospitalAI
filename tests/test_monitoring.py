"""Tests for Module 4 – Patient Monitoring Engine."""

from src.engines.patient_monitoring import PatientMonitoringEngine


def test_sepsis_detection(sample_vitals, sample_labs):
    engine = PatientMonitoringEngine()
    alerts = engine.monitor_patient("P100", sample_vitals, sample_labs)
    types = [a.alert_type for a in alerts]
    assert "sepsis" in types


def test_aki_detection():
    engine = PatientMonitoringEngine()
    alerts = engine.monitor_patient(
        patient_id="P101",
        vitals={"heart_rate": 80, "respiratory_rate": 16},
        labs={"creatinine": 2.5},
        clinical_context={"baseline_creatinine": 1.0},
    )
    types = [a.alert_type for a in alerts]
    assert "acute_kidney_injury" in types


def test_news_score_low():
    engine = PatientMonitoringEngine()
    score = engine.calculate_news({
        "respiratory_rate": 16,
        "oxygen_saturation": 98,
        "systolic_bp": 120,
        "heart_rate": 72,
        "temperature": 37.0,
    })
    assert score == 0


def test_news_score_high():
    engine = PatientMonitoringEngine()
    score = engine.calculate_news({
        "respiratory_rate": 28,
        "oxygen_saturation": 88,
        "systolic_bp": 85,
        "heart_rate": 135,
        "temperature": 39.5,
    })
    assert score >= 7


def test_api_monitor(client, sample_vitals, sample_labs):
    resp = client.post("/api/v1/monitoring/check", json={
        "patient_id": "P102",
        "vitals": sample_vitals,
        "labs": sample_labs,
    })
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)


def test_api_news(client):
    resp = client.post("/api/v1/monitoring/news-score", json={
        "respiratory_rate": 16, "oxygen_saturation": 98,
        "systolic_bp": 120, "heart_rate": 72, "temperature": 37.0,
    })
    assert resp.status_code == 200
    assert resp.json()["news_score"] == 0
