"""
Database service – provides async SQLAlchemy engine/session and a lightweight
in-memory store for running without external databases.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Dict, List, Any, Optional

from sqlalchemy import MetaData, Table, Column, String, Float, Integer, DateTime, JSON, Text, Boolean
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from config.settings import settings

logger = logging.getLogger(__name__)

metadata = MetaData()

# ---------------------------------------------------------------------------
# Table definitions
# ---------------------------------------------------------------------------

patients = Table(
    "patients", metadata,
    Column("patient_id", String, primary_key=True),
    Column("first_name", String),
    Column("last_name", String),
    Column("dob", String),
    Column("gender", String(1)),
    Column("bmi", Float, nullable=True),
    Column("hba1c", Float, nullable=True),
    Column("systolic_bp", Float, nullable=True),
    Column("risk_tier", String, nullable=True),
    Column("cluster_id", Integer, nullable=True),
    Column("created_at", DateTime),
    Column("updated_at", DateTime),
)

admissions = Table(
    "admissions", metadata,
    Column("admission_id", String, primary_key=True),
    Column("patient_id", String),
    Column("admission_date", DateTime),
    Column("discharge_date", DateTime, nullable=True),
    Column("unit", String),
    Column("diagnosis", String),
    Column("drg", String, nullable=True),
    Column("status", String, default="admitted"),
)

clinical_alerts = Table(
    "clinical_alerts", metadata,
    Column("alert_id", String, primary_key=True),
    Column("patient_id", String),
    Column("alert_type", String),
    Column("severity", String),
    Column("message", Text),
    Column("clinical_values", JSON),
    Column("recommended_actions", JSON),
    Column("acknowledged", Boolean, default=False),
    Column("created_at", DateTime),
)

quality_measures = Table(
    "quality_measures", metadata,
    Column("measure_id", String, primary_key=True),
    Column("measure_name", String),
    Column("category", String),
    Column("numerator", Integer),
    Column("denominator", Integer),
    Column("rate", Float),
    Column("target", Float),
    Column("period", String),
    Column("updated_at", DateTime),
)

infection_events = Table(
    "infection_events", metadata,
    Column("event_id", String, primary_key=True),
    Column("infection_type", String),
    Column("patient_id", String),
    Column("unit", String),
    Column("organism", String, nullable=True),
    Column("detected_date", DateTime),
    Column("risk_factors", JSON),
)

users = Table(
    "users", metadata,
    Column("id", String, primary_key=True),
    Column("email", String, unique=True, nullable=False),
    Column("password_hash", String, nullable=False),
    Column("full_name", String, nullable=False),
    Column("role", String, nullable=False, default="doctor"),
    Column("is_active", Boolean, default=True),
    Column("created_at", DateTime),
    Column("updated_at", DateTime),
)

doctor_profiles = Table(
    "doctor_profiles", metadata,
    Column("id", String, primary_key=True),
    Column("user_id", String, nullable=False),
    Column("specialty", String),
    Column("license_number", String),
    Column("npi", String),
    Column("department", String),
    Column("phone", String, nullable=True),
    Column("created_at", DateTime),
    Column("updated_at", DateTime),
)

audit_log = Table(
    "audit_log", metadata,
    Column("id", String, primary_key=True),
    Column("user_id", String),
    Column("action", String, nullable=False),
    Column("entity_type", String),
    Column("entity_id", String, nullable=True),
    Column("details", JSON, nullable=True),
    Column("ip_address", String, nullable=True),
    Column("timestamp", DateTime),
)

data_connections = Table(
    "data_connections", metadata,
    Column("id", String, primary_key=True),
    Column("name", String, nullable=False),
    Column("conn_type", String, nullable=False),
    Column("host", String, nullable=True),
    Column("port", Integer, nullable=True),
    Column("database_name", String, nullable=True),
    Column("username", String, nullable=True),
    Column("encrypted_password", String, nullable=True),
    Column("extra_options", JSON, nullable=True),
    Column("is_active", Boolean, default=True),
    Column("last_tested_at", DateTime, nullable=True),
    Column("last_status", String, nullable=True),
    Column("created_by", String, nullable=True),
    Column("created_at", DateTime),
    Column("updated_at", DateTime),
)

data_mappings = Table(
    "data_mappings", metadata,
    Column("id", String, primary_key=True),
    Column("connection_id", String, nullable=False),
    Column("name", String, nullable=False),
    Column("source_table", String, nullable=False),
    Column("source_column", String, nullable=False),
    Column("target_entity", String, nullable=False),
    Column("target_field", String, nullable=False),
    Column("transform_function", String, nullable=True),
    Column("is_active", Boolean, default=True),
    Column("created_by", String, nullable=True),
    Column("created_at", DateTime),
    Column("updated_at", DateTime),
)

sync_jobs = Table(
    "sync_jobs", metadata,
    Column("id", String, primary_key=True),
    Column("connection_id", String, nullable=False),
    Column("job_type", String, default="manual"),
    Column("status", String, default="pending"),
    Column("started_at", DateTime, nullable=True),
    Column("completed_at", DateTime, nullable=True),
    Column("records_processed", Integer, default=0),
    Column("errors_count", Integer, default=0),
    Column("error_details", JSON, nullable=True),
    Column("created_by", String, nullable=True),
)

# Longitudinal clinical and ML platform tables
encounters = Table(
    "encounters", metadata,
    Column("encounter_id", String, primary_key=True),
    Column("patient_id", String, nullable=False),
    Column("encounter_type", String, nullable=False),
    Column("reason", String, nullable=True),
    Column("attending_doctor", String, nullable=True),
    Column("pcp", String, nullable=True),
    Column("encounter_date", DateTime, nullable=False),
    Column("outcome", String, nullable=True),
)

discharges = Table(
    "discharges", metadata,
    Column("discharge_id", String, primary_key=True),
    Column("patient_id", String, nullable=False),
    Column("admission_id", String, nullable=True),
    Column("discharge_date", DateTime, nullable=False),
    Column("discharge_disposition", String, nullable=True),
    Column("actual_los_days", Float, nullable=True),
)

vitals_events = Table(
    "vitals_events", metadata,
    Column("event_id", String, primary_key=True),
    Column("patient_id", String, nullable=False),
    Column("event_time", DateTime, nullable=False),
    Column("temperature", Float, nullable=True),
    Column("heart_rate", Float, nullable=True),
    Column("respiratory_rate", Float, nullable=True),
    Column("oxygen_saturation", Float, nullable=True),
    Column("systolic_bp", Float, nullable=True),
    Column("wbc", Float, nullable=True),
    Column("lactate", Float, nullable=True),
    Column("creatinine", Float, nullable=True),
)

medication_orders = Table(
    "medication_orders", metadata,
    Column("order_id", String, primary_key=True),
    Column("patient_id", String, nullable=False),
    Column("medication_name", String, nullable=False),
    Column("prescribed_date", DateTime, nullable=False),
    Column("prescriber", String, nullable=True),
    Column("dose", String, nullable=True),
    Column("frequency", String, nullable=True),
    Column("active", Boolean, default=True),
)

medication_refills = Table(
    "medication_refills", metadata,
    Column("refill_id", String, primary_key=True),
    Column("patient_id", String, nullable=False),
    Column("medication_name", String, nullable=False),
    Column("refill_date", DateTime, nullable=False),
    Column("days_supply", Integer, nullable=True),
)

adherence_events = Table(
    "adherence_events", metadata,
    Column("event_id", String, primary_key=True),
    Column("patient_id", String, nullable=False),
    Column("event_date", DateTime, nullable=False),
    Column("adherence_rate", Float, nullable=False),
    Column("refills_due", Integer, nullable=True),
    Column("refills_completed", Integer, nullable=True),
)

allergies = Table(
    "allergies", metadata,
    Column("allergy_id", String, primary_key=True),
    Column("patient_id", String, nullable=False),
    Column("allergen", String, nullable=False),
    Column("reaction", String, nullable=True),
    Column("severity", String, nullable=True),
)

sdoh_assessments = Table(
    "sdoh_assessments", metadata,
    Column("assessment_id", String, primary_key=True),
    Column("patient_id", String, nullable=False),
    Column("assessment_date", DateTime, nullable=False),
    Column("housing_stable", Boolean, nullable=True),
    Column("food_secure", Boolean, nullable=True),
    Column("transportation_access", Boolean, nullable=True),
    Column("social_isolation", Boolean, nullable=True),
    Column("health_literacy", String, nullable=True),
)

mental_health_screenings = Table(
    "mental_health_screenings", metadata,
    Column("screening_id", String, primary_key=True),
    Column("patient_id", String, nullable=False),
    Column("screening_date", DateTime, nullable=False),
    Column("tool_name", String, nullable=False),
    Column("score", Integer, nullable=False),
    Column("risk_level", String, nullable=False),
)

care_team_assignments = Table(
    "care_team_assignments", metadata,
    Column("assignment_id", String, primary_key=True),
    Column("patient_id", String, nullable=False),
    Column("pcp", String, nullable=True),
    Column("attending_doctor", String, nullable=True),
    Column("assigned_date", DateTime, nullable=False),
)

campaign_events = Table(
    "campaign_events", metadata,
    Column("campaign_event_id", String, primary_key=True),
    Column("patient_id", String, nullable=False),
    Column("campaign_name", String, nullable=False),
    Column("channel", String, nullable=True),
    Column("status", String, nullable=True),
    Column("sent_at", DateTime, nullable=False),
)

alert_events = Table(
    "alert_events", metadata,
    Column("alert_event_id", String, primary_key=True),
    Column("patient_id", String, nullable=False),
    Column("severity", String, nullable=False),
    Column("channel", String, nullable=True),
    Column("message", Text, nullable=False),
    Column("sent_at", DateTime, nullable=False),
)

patient_intake_events = Table(
    "patient_intake_events", metadata,
    Column("event_id", String, primary_key=True),
    Column("patient_id", String, nullable=False),
    Column("source_type", String, nullable=False),  # form | hl7
    Column("source_payload", JSON, nullable=True),
    Column("created_at", DateTime, nullable=False),
)

lab_results = Table(
    "lab_results", metadata,
    Column("lab_result_id", String, primary_key=True),
    Column("patient_id", String, nullable=False),
    Column("test_name", String, nullable=False),
    Column("value", String, nullable=False),
    Column("unit", String, nullable=True),
    Column("reference_range", String, nullable=True),
    Column("abnormal_flag", String, nullable=True),
    Column("status", String, nullable=True),
    Column("collected_at", DateTime, nullable=True),
    Column("source_system", String, nullable=True),
    Column("created_at", DateTime, nullable=False),
)

imaging_results = Table(
    "imaging_results", metadata,
    Column("imaging_result_id", String, primary_key=True),
    Column("patient_id", String, nullable=False),
    Column("modality", String, nullable=False),
    Column("findings_text", Text, nullable=True),
    Column("image_base64", Text, nullable=True),
    Column("image_filename", String, nullable=True),
    Column("image_content_type", String, nullable=True),
    Column("performed_at", DateTime, nullable=True),
    Column("source_system", String, nullable=True),
    Column("run_dl_diagnosis", Boolean, default=True),
    Column("predicted_diagnosis", String, nullable=True),
    Column("prediction_confidence", Float, nullable=True),
    Column("prediction_probabilities", JSON, nullable=True),
    Column("model_name", String, nullable=True),
    Column("model_family", String, nullable=True),
    Column("workflow_status", String, nullable=True),
    Column("radiologist_reviewer", String, nullable=True),
    Column("override_diagnosis", String, nullable=True),
    Column("review_note", Text, nullable=True),
    Column("reviewed_at", DateTime, nullable=True),
    Column("final_sign_off", Boolean, default=False),
    Column("final_diagnosis", String, nullable=True),
    Column("signoff_by", String, nullable=True),
    Column("signoff_note", Text, nullable=True),
    Column("signed_off_at", DateTime, nullable=True),
    Column("created_at", DateTime, nullable=False),
)

imaging_audit_events = Table(
    "imaging_audit_events", metadata,
    Column("audit_event_id", String, primary_key=True),
    Column("imaging_result_id", String, nullable=False),
    Column("patient_id", String, nullable=False),
    Column("event_type", String, nullable=False),
    Column("actor_id", String, nullable=True),
    Column("actor_name", String, nullable=True),
    Column("details", JSON, nullable=True),
    Column("created_at", DateTime, nullable=False),
)

ml_tasks = Table(
    "ml_tasks", metadata,
    Column("task_id", String, primary_key=True),
    Column("task_name", String, nullable=False),
    Column("task_type", String, nullable=False),
    Column("horizon", String, nullable=True),
    Column("is_active", Boolean, default=True),
)

model_registry = Table(
    "model_registry", metadata,
    Column("model_id", String, primary_key=True),
    Column("task_name", String, nullable=False),
    Column("model_name", String, nullable=False),
    Column("model_family", String, nullable=False),
    Column("version", String, nullable=False),
    Column("metrics", JSON, nullable=True),
    Column("is_champion", Boolean, default=False),
    Column("trained_at", DateTime, nullable=False),
)

feature_snapshots = Table(
    "feature_snapshots", metadata,
    Column("snapshot_id", String, primary_key=True),
    Column("patient_id", String, nullable=False),
    Column("task_name", String, nullable=False),
    Column("feature_values", JSON, nullable=False),
    Column("created_at", DateTime, nullable=False),
)

predictions = Table(
    "predictions", metadata,
    Column("prediction_id", String, primary_key=True),
    Column("patient_id", String, nullable=False),
    Column("task_name", String, nullable=False),
    Column("trigger_event", String, nullable=False),
    Column("event_id", String, nullable=True),
    Column("model_id", String, nullable=True),
    Column("model_version_id", String, nullable=True),
    Column("prediction_value", Float, nullable=False),
    Column("prediction_label", String, nullable=True),
    Column("feature_snapshot_id", String, nullable=True),
    Column("predicted_at", DateTime, nullable=False),
)

actual_outcomes = Table(
    "actual_outcomes", metadata,
    Column("outcome_id", String, primary_key=True),
    Column("patient_id", String, nullable=False),
    Column("task_name", String, nullable=False),
    Column("event_id", String, nullable=True),
    Column("actual_value", Float, nullable=False),
    Column("actual_label", String, nullable=True),
    Column("observed_at", DateTime, nullable=False),
)

prediction_vs_actual = Table(
    "prediction_vs_actual", metadata,
    Column("comparison_id", String, primary_key=True),
    Column("prediction_id", String, nullable=False),
    Column("outcome_id", String, nullable=False),
    Column("error_value", Float, nullable=True),
    Column("is_correct", Boolean, nullable=True),
    Column("evaluated_at", DateTime, nullable=False),
)

prediction_jobs = Table(
    "prediction_jobs", metadata,
    Column("job_id", String, primary_key=True),
    Column("task_name", String, nullable=False),
    Column("trigger_event", String, nullable=False),
    Column("patient_id", String, nullable=False),
    Column("status", String, nullable=False, default="queued"),
    Column("retries", Integer, nullable=False, default=0),
    Column("error_message", Text, nullable=True),
    Column("model_version_id", String, nullable=True),
    Column("result_count", Integer, nullable=True),
    Column("latency_ms", Integer, nullable=True),
    Column("queued_at", DateTime, nullable=False),
    Column("processed_at", DateTime, nullable=True),
)

evaluation_policies = Table(
    "evaluation_policies", metadata,
    Column("policy_id", String, primary_key=True),
    Column("task_name", String, nullable=False),
    Column("horizon_days", Integer, nullable=True),
    Column("comparison_type", String, nullable=False),
    Column("is_default", Boolean, default=True),
)

training_runs = Table(
    "training_runs", metadata,
    Column("run_id", String, primary_key=True),
    Column("task_name", String, nullable=False),
    Column("status", String, nullable=False, default="queued"),
    Column("triggered_by", String, nullable=True),
    Column("started_at", DateTime, nullable=False),
    Column("ended_at", DateTime, nullable=True),
    Column("train_window_start", String, nullable=True),
    Column("train_window_end", String, nullable=True),
    Column("train_rows", Integer, nullable=True),
    Column("val_rows", Integer, nullable=True),
    Column("test_rows", Integer, nullable=True),
    Column("error_message", Text, nullable=True),
)

model_versions = Table(
    "model_versions", metadata,
    Column("model_version_id", String, primary_key=True),
    Column("task_name", String, nullable=False),
    Column("model_id", String, nullable=False),
    Column("version", String, nullable=False),
    Column("model_name", String, nullable=False),
    Column("model_family", String, nullable=False),
    Column("stage", String, nullable=False, default="candidate"),
    Column("is_active", Boolean, default=True),
    Column("created_at", DateTime, nullable=False),
    Column("promoted_at", DateTime, nullable=True),
    Column("parent_version_id", String, nullable=True),
)

model_artifacts = Table(
    "model_artifacts", metadata,
    Column("artifact_id", String, primary_key=True),
    Column("model_version_id", String, nullable=False),
    Column("artifact_uri", String, nullable=True),
    Column("feature_schema", JSON, nullable=True),
    Column("feature_hash", String, nullable=True),
    Column("hyperparams", JSON, nullable=True),
    Column("code_version", String, nullable=True),
    Column("checksum", String, nullable=True),
    Column("created_at", DateTime, nullable=False),
)

training_metrics = Table(
    "training_metrics", metadata,
    Column("metric_id", String, primary_key=True),
    Column("run_id", String, nullable=False),
    Column("task_name", String, nullable=False),
    Column("split", String, nullable=True),
    Column("metric_name", String, nullable=False),
    Column("metric_value", Float, nullable=True),
    Column("computed_at", DateTime, nullable=False),
)

prediction_monitoring = Table(
    "prediction_monitoring", metadata,
    Column("monitor_id", String, primary_key=True),
    Column("task_name", String, nullable=False),
    Column("model_version_id", String, nullable=True),
    Column("window_start", DateTime, nullable=True),
    Column("window_end", DateTime, nullable=True),
    Column("prediction_count", Integer, nullable=False, default=0),
    Column("avg_latency_ms", Float, nullable=True),
    Column("avg_error", Float, nullable=True),
    Column("classification_accuracy", Float, nullable=True),
    Column("created_at", DateTime, nullable=False),
)

drift_alerts = Table(
    "drift_alerts", metadata,
    Column("alert_id", String, primary_key=True),
    Column("task_name", String, nullable=False),
    Column("model_version_id", String, nullable=True),
    Column("drift_type", String, nullable=False),
    Column("feature_name", String, nullable=True),
    Column("drift_score", Float, nullable=True),
    Column("threshold", Float, nullable=True),
    Column("status", String, nullable=False, default="open"),
    Column("triggered_at", DateTime, nullable=False),
    Column("resolved_at", DateTime, nullable=True),
)

retraining_events = Table(
    "retraining_events", metadata,
    Column("event_id", String, primary_key=True),
    Column("task_name", String, nullable=False),
    Column("reason", String, nullable=False),
    Column("threshold_breach", String, nullable=True),
    Column("triggered_at", DateTime, nullable=False),
    Column("status", String, nullable=False, default="queued"),
    Column("linked_run_id", String, nullable=True),
)

model_promotions = Table(
    "model_promotions", metadata,
    Column("promotion_id", String, primary_key=True),
    Column("task_name", String, nullable=False),
    Column("from_version", String, nullable=True),
    Column("to_version", String, nullable=False),
    Column("action", String, nullable=False),
    Column("approved_by", String, nullable=True),
    Column("approved_at", DateTime, nullable=False),
    Column("reason", Text, nullable=True),
)


# ---------------------------------------------------------------------------
# Async engine / session factory
# ---------------------------------------------------------------------------

_engine = None
_session_factory = None


def get_engine():
    global _engine
    if _engine is None:
        try:
            _engine = create_async_engine(
                settings.database_url,
                echo=settings.debug,
                pool_size=10,
                max_overflow=20,
            )
        except Exception:
            logger.warning("Could not create async DB engine – falling back to in-memory store")
            _engine = None
    return _engine


def get_session_factory():
    global _session_factory
    engine = get_engine()
    if engine and _session_factory is None:
        _session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    return _session_factory


@asynccontextmanager
async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    factory = get_session_factory()
    if factory is None:
        raise RuntimeError("Database is not configured. Set DATABASE_URL in .env")
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def init_db():
    engine = get_engine()
    if engine:
        async with engine.begin() as conn:
            await conn.run_sync(metadata.create_all)
        logger.info("Database tables created")


async def close_db():
    global _engine, _session_factory
    if _engine:
        await _engine.dispose()
        _engine = None
        _session_factory = None
        logger.info("Database connections closed")


# ---------------------------------------------------------------------------
# In-memory fallback store (for running without Postgres)
# ---------------------------------------------------------------------------

class InMemoryStore:
    """Simple dict-based store for development / demo without external DB."""

    def __init__(self):
        self._data: Dict[str, List[Dict[str, Any]]] = {
            "patients": [],
            "admissions": [],
            "clinical_alerts": [],
            "quality_measures": [],
            "infection_events": [],
            "users": [],
            "doctor_profiles": [],
            "audit_log": [],
            "data_connections": [],
            "data_mappings": [],
            "sync_jobs": [],
            "patient_records": [],
            "encounters": [],
            "discharges": [],
            "vitals_events": [],
            "medication_orders": [],
            "medication_refills": [],
            "adherence_events": [],
            "allergies": [],
            "sdoh_assessments": [],
            "mental_health_screenings": [],
            "care_team_assignments": [],
            "campaign_events": [],
            "alert_events": [],
            "patient_intake_events": [],
            "lab_results": [],
            "imaging_results": [],
            "imaging_audit_events": [],
            "ml_tasks": [],
            "model_registry": [],
            "feature_snapshots": [],
            "predictions": [],
            "actual_outcomes": [],
            "prediction_vs_actual": [],
            "prediction_jobs": [],
            "evaluation_policies": [],
            "cluster_snapshots": [],
            "training_runs": [],
            "model_versions": [],
            "model_artifacts": [],
            "training_metrics": [],
            "prediction_monitoring": [],
            "drift_alerts": [],
            "retraining_events": [],
            "model_promotions": [],
        }

    def insert(self, collection: str, record: Dict[str, Any]):
        self._data.setdefault(collection, []).append(record)

    def find(self, collection: str, filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        records = self._data.get(collection, [])
        if not filters:
            return records
        return [
            r for r in records
            if all(r.get(k) == v for k, v in filters.items())
        ]

    def count(self, collection: str) -> int:
        return len(self._data.get(collection, []))

    def update(self, collection: str, filters: Dict[str, Any], updates: Dict[str, Any]) -> int:
        count = 0
        for r in self._data.get(collection, []):
            if all(r.get(k) == v for k, v in filters.items()):
                r.update(updates)
                count += 1
        return count

    def delete(self, collection: str, filters: Dict[str, Any]) -> int:
        original = self._data.get(collection, [])
        remaining = [r for r in original if not all(r.get(k) == v for k, v in filters.items())]
        removed = len(original) - len(remaining)
        self._data[collection] = remaining
        return removed

    def clear(self, collection: Optional[str] = None):
        if collection:
            self._data[collection] = []
        else:
            for key in self._data:
                self._data[key] = []


in_memory_store = InMemoryStore()
