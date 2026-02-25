"""Shared test fixtures for the Hospital Analytics Platform."""

import pytest
from fastapi.testclient import TestClient
from src.main import app


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def sample_vitals():
    return {
        "temperature": 39.2,
        "heart_rate": 105,
        "respiratory_rate": 22,
        "systolic_bp": 95,
        "oxygen_saturation": 94,
    }


@pytest.fixture
def sample_labs():
    return {
        "wbc": 13.2,
        "lactate": 3.2,
        "creatinine": 1.8,
        "potassium": 5.2,
    }


@pytest.fixture
def sample_patient_context():
    return {
        "baseline_creatinine": 1.0,
    }
