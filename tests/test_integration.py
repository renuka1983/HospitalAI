"""Tests for Module 14 – Data Integration Engine."""

from src.engines.data_integration import DataIntegrationEngine, PatientIdentity


HL7_SAMPLE = """MSH|^~\\&|ADT|HOSPITAL|ANALYTICS|HQ|20260223120000||ADT^A01|12345|P|2.5
PID|1||P12345^^^MRN||Doe^John||19500115|M
PV1|1|I||||||1234^Smith^Jane|||MED||||||||V001
DG1|1||J18.9^Pneumonia^ICD10"""


def test_parse_hl7():
    engine = DataIntegrationEngine()
    msg = engine.parse_hl7_message(HL7_SAMPLE)
    assert msg.message_type == "ADT"
    assert msg.event_type == "A01"
    assert msg.patient_id == "P12345"
    assert msg.parsed_data["patient"]["last_name"] == "Doe"


def test_mpi_register_and_duplicate():
    engine = DataIntegrationEngine()
    identity = PatientIdentity(
        patient_id="P001", mrn="MRN001",
        first_name="John", last_name="Doe",
        dob="1950-01-15", gender="M",
    )
    pid, is_dup = engine.add_to_mpi(identity)
    assert pid == "P001"
    assert is_dup is False

    duplicate = PatientIdentity(
        patient_id="P999", mrn="MRN999",
        first_name="John", last_name="Doe",
        dob="1950-01-15", gender="M",
    )
    pid2, is_dup2 = engine.add_to_mpi(duplicate)
    assert pid2 == "P001"
    assert is_dup2 is True


def test_data_quality():
    engine = DataIntegrationEngine()
    records = [
        {"name": "John", "dob": "1950-01-15", "gender": "M"},
        {"name": "Jane", "dob": "", "gender": "F"},
        {"name": "", "dob": "1980-05-20"},
    ]
    report = engine.assess_data_quality("test_source", records, ["name", "dob", "gender"])
    assert report.total_records == 3
    assert report.valid_records == 1
    assert report.completeness < 100


def test_api_hl7_parse(client):
    resp = client.post("/api/v1/integration/hl7/parse", json={
        "raw_message": HL7_SAMPLE,
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["message_type"] == "ADT"
    assert data["patient_id"] == "P12345"
