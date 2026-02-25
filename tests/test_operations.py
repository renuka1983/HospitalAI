"""Tests for Module 5 – Operational Efficiency Engine."""

from src.engines.operational_efficiency import OperationalEfficiencyEngine


def test_discharge_readiness_healthy():
    engine = OperationalEfficiencyEngine()
    score, barriers = engine.predict_discharge_readiness(
        patient_id="P200",
        admission_date="2026-02-20T10:00:00",
        diagnosis="J18.9",
        complications=[],
        mobility_status="ambulatory",
        medication_adherence=1.0,
        vital_stability=True,
    )
    assert score > 0.5
    assert len(barriers) == 0


def test_discharge_readiness_complex():
    engine = OperationalEfficiencyEngine()
    score, barriers = engine.predict_discharge_readiness(
        patient_id="P201",
        admission_date="2026-02-22T10:00:00",
        diagnosis="A41.9",
        complications=["sepsis"],
        mobility_status="immobile",
        medication_adherence=0.5,
        vital_stability=False,
    )
    assert score < 0.5
    assert len(barriers) >= 3


def test_staffing_icu():
    engine = OperationalEfficiencyEngine()
    result = engine.optimise_staffing(
        patient_acuities=[0.8, 0.9, 0.7, 0.85],
        current_nurses=1,
        current_doctors=0,
    )
    assert result["recommended_nurses"] >= 2
    assert result["nurse_gap"] > 0


def test_supply_ordering():
    engine = OperationalEfficiencyEngine()
    result = engine.optimise_supply_ordering(
        current_inventory={"gloves": 100, "masks": 10},
        daily_consumption_rate={"gloves": 50, "masks": 20},
        lead_time_days={"gloves": 2, "masks": 3},
    )
    assert result["masks"]["action"] == "CRITICAL_REORDER"
    assert result["gloves"]["days_until_stockout"] == 2.0


def test_api_discharge(client):
    resp = client.post("/api/v1/operations/discharge-readiness", json={
        "patient_id": "P210",
        "admission_date": "2026-02-20T10:00:00",
        "diagnosis": "J18.9",
    })
    assert resp.status_code == 200
    assert "readiness_score" in resp.json()
