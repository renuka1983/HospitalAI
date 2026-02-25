"""
Pydantic models for API request/response validation across all 14 modules.
"""

from __future__ import annotations
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Shared enums
# ---------------------------------------------------------------------------

class Severity(str, Enum):
    RED = "RED"
    YELLOW = "YELLOW"
    GREEN = "GREEN"


class EvidenceLevel(str, Enum):
    A = "A"
    B = "B"
    C = "C"


class RiskTier(str, Enum):
    LOW = "LOW"
    MODERATE = "MODERATE"
    HIGH = "HIGH"
    VERY_HIGH = "VERY_HIGH"


# ---------------------------------------------------------------------------
# Module 1 – Diagnosis Prediction
# ---------------------------------------------------------------------------

class DiagnosisPredictionRequest(BaseModel):
    patient_id: str
    symptoms: List[str]
    vitals: Dict[str, float] = Field(default_factory=dict)
    labs: Dict[str, float] = Field(default_factory=dict)
    age: Optional[int] = None
    gender: Optional[str] = None
    medical_history: List[str] = Field(default_factory=list)
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


class PredictedDiagnosis(BaseModel):
    icd10_code: str
    description: str
    confidence: float = Field(ge=0, le=1)
    supporting_evidence: List[str] = Field(default_factory=list)


class DiagnosisPredictionResponse(BaseModel):
    patient_id: str
    predictions: List[PredictedDiagnosis]
    recommended_tests: List[str]
    risk_level: RiskTier
    generated_at: datetime = Field(default_factory=datetime.now)


# ---------------------------------------------------------------------------
# Module 2 – Patient Clustering
# ---------------------------------------------------------------------------

class ClusterInfo(BaseModel):
    cluster_id: int
    name: str
    size: int
    characteristics: Dict[str, Any]
    outcomes: Dict[str, float] = Field(default_factory=dict)


class ClusteringRequest(BaseModel):
    n_clusters: int = 5
    feature_columns: List[str] = Field(default_factory=list)


class ClusteringResponse(BaseModel):
    clusters: List[ClusterInfo]
    total_patients: int
    silhouette_score: Optional[float] = None


# ---------------------------------------------------------------------------
# Module 3 – Clinical Recommendations
# ---------------------------------------------------------------------------

class RecommendationRequest(BaseModel):
    patient_id: str
    diagnoses: List[str]
    vitals: Dict[str, float] = Field(default_factory=dict)
    labs: Dict[str, float] = Field(default_factory=dict)
    medications: List[str] = Field(default_factory=list)
    last_visits: Dict[str, Any] = Field(default_factory=dict)
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


class ClinicalRecommendationResponse(BaseModel):
    recommendation_id: str
    member_id: str
    recommendation_type: str
    description: str
    clinical_rationale: str
    evidence_level: EvidenceLevel
    urgency: Severity
    estimated_impact: str
    action_items: List[str]
    generated_at: datetime = Field(default_factory=datetime.now)


# ---------------------------------------------------------------------------
# Module 4 – Patient Monitoring
# ---------------------------------------------------------------------------

class MonitoringRequest(BaseModel):
    patient_id: str
    vitals: Dict[str, float]
    labs: Dict[str, float] = Field(default_factory=dict)
    clinical_context: Dict[str, Any] = Field(default_factory=dict)
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


class ClinicalAlertResponse(BaseModel):
    alert_id: str
    patient_id: str
    alert_type: str
    severity: Severity
    message: str
    clinical_values: Dict[str, Any]
    recommended_actions: List[str]
    timestamp: datetime = Field(default_factory=datetime.now)


# ---------------------------------------------------------------------------
# Module 5 – Operational Efficiency
# ---------------------------------------------------------------------------

class DischargeReadinessRequest(BaseModel):
    patient_id: str
    admission_date: str
    diagnosis: str
    complications: List[str] = Field(default_factory=list)
    mobility_status: str = "ambulatory"
    medication_adherence: float = 1.0
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


class DischargeReadinessResponse(BaseModel):
    patient_id: str
    readiness_score: float = Field(ge=0, le=1)
    barriers: List[str]


class StaffingRequest(BaseModel):
    patient_acuities: List[float]
    current_nurses: int
    current_doctors: int
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


class StaffingResponse(BaseModel):
    recommended_nurses: int
    recommended_doctors: int
    current_nurses: int
    current_doctors: int
    nurse_gap: int
    doctor_gap: int


class SupplyOptimizationRequest(BaseModel):
    current_inventory: Dict[str, int]
    daily_consumption_rate: Dict[str, float]
    lead_time_days: Dict[str, int]
    reorder_point_days: int = 7
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    days: Optional[int] = None


class SupplyItem(BaseModel):
    current_qty: int
    daily_usage: float
    reorder_point: int
    economic_order_qty: int
    action: str
    days_until_stockout: float


# ---------------------------------------------------------------------------
# Module 6 – Quality & Compliance
# ---------------------------------------------------------------------------

class QualityMeasure(BaseModel):
    measure_id: str
    measure_name: str
    category: str
    numerator: int
    denominator: int
    rate: float
    target: float
    gap: float
    status: Severity


class QualityDashboardResponse(BaseModel):
    period: str
    measures: List[QualityMeasure]
    overall_compliance: float
    priority_actions: List[str]


class PatientSafetyEvent(BaseModel):
    event_id: str
    event_type: str
    patient_id: str
    severity: Severity
    description: str
    contributing_factors: List[str]
    corrective_actions: List[str]
    timestamp: datetime = Field(default_factory=datetime.now)


# ---------------------------------------------------------------------------
# Module 7 – Revenue Cycle
# ---------------------------------------------------------------------------

class CodingOptimizationResult(BaseModel):
    patient_id: str
    current_drg: str
    suggested_drg: Optional[str] = None
    missed_hcc_codes: List[str] = Field(default_factory=list)
    estimated_revenue_impact: float = 0.0
    recommendations: List[str] = Field(default_factory=list)


class DenialAnalysis(BaseModel):
    payer: str
    total_claims: int
    denied_claims: int
    denial_rate: float
    top_denial_reasons: List[Dict[str, Any]]
    appeal_success_rate: float
    revenue_at_risk: float


class RevenueSummary(BaseModel):
    period: str
    total_revenue: float
    total_denials: float
    net_collection_rate: float
    coding_opportunities: List[CodingOptimizationResult]
    denial_analysis: List[DenialAnalysis]


# ---------------------------------------------------------------------------
# Module 8 – Infection Control
# ---------------------------------------------------------------------------

class InfectionEvent(BaseModel):
    event_id: str
    infection_type: str
    patient_id: str
    unit: str
    organism: Optional[str] = None
    detected_date: datetime
    risk_factors: List[str] = Field(default_factory=list)


class OutbreakAlert(BaseModel):
    alert_id: str
    infection_type: str
    affected_unit: str
    case_count: int
    expected_baseline: float
    severity: Severity
    recommended_actions: List[str]
    detected_at: datetime = Field(default_factory=datetime.now)


class AntimicrobialReview(BaseModel):
    patient_id: str
    current_antibiotics: List[str]
    days_on_therapy: int
    culture_results: Optional[str] = None
    recommendation: str
    de_escalation_possible: bool


# ---------------------------------------------------------------------------
# Module 9 – Advanced Analytics
# ---------------------------------------------------------------------------

class PredictionResult(BaseModel):
    patient_id: str
    prediction_type: str
    probability: float
    risk_factors: List[str]
    confidence_interval: Optional[Dict[str, float]] = None


class TreatmentComparison(BaseModel):
    treatment_a: str
    treatment_b: str
    outcome_metric: str
    treatment_a_outcome: float
    treatment_b_outcome: float
    p_value: float
    effect_size: float
    recommendation: str


# ---------------------------------------------------------------------------
# Module 10 – Patient Engagement
# ---------------------------------------------------------------------------

class PatientEducationMaterial(BaseModel):
    material_id: str
    topic: str
    content_summary: str
    reading_level: str
    format: str
    conditions: List[str]


class AppointmentReminder(BaseModel):
    patient_id: str
    appointment_type: str
    scheduled_date: datetime
    provider: str
    channel: str
    message: str


class EngagementScore(BaseModel):
    patient_id: str
    overall_score: float = Field(ge=0, le=100)
    portal_usage: float
    appointment_adherence: float
    medication_adherence: float
    education_completion: float
    risk_of_disengagement: RiskTier


# ---------------------------------------------------------------------------
# Module 11 – Telehealth
# ---------------------------------------------------------------------------

class TelehealthSession(BaseModel):
    session_id: str
    patient_id: str
    provider_id: str
    session_type: str
    scheduled_time: datetime
    duration_minutes: Optional[int] = None
    status: str
    notes: Optional[str] = None


class RemoteMonitoringReading(BaseModel):
    patient_id: str
    device_type: str
    reading_type: str
    value: float
    unit: str
    timestamp: datetime
    alert_triggered: bool = False


# ---------------------------------------------------------------------------
# Module 12 – Workforce
# ---------------------------------------------------------------------------

class StaffMember(BaseModel):
    staff_id: str
    name: str
    role: str
    department: str
    certifications: List[str] = Field(default_factory=list)
    competency_score: float = Field(ge=0, le=100)


class TrainingRecord(BaseModel):
    staff_id: str
    course_name: str
    category: str
    completed_date: Optional[datetime] = None
    due_date: datetime
    status: str
    credits: float = 0.0


class PerformanceMetric(BaseModel):
    staff_id: str
    period: str
    patient_satisfaction: float
    quality_score: float
    productivity: float
    peer_percentile: float


# ---------------------------------------------------------------------------
# Module 13 – Population Health
# ---------------------------------------------------------------------------

class PopulationSegment(BaseModel):
    segment_name: str
    risk_tier: RiskTier
    member_count: int
    avg_risk_score: float
    top_conditions: List[str]
    recommended_programs: List[str]


class SocialDeterminant(BaseModel):
    patient_id: str
    housing_stable: bool = True
    food_secure: bool = True
    transportation_access: bool = True
    social_isolation: bool = False
    health_literacy: str = "adequate"
    referrals: List[str] = Field(default_factory=list)


class OutreachCampaign(BaseModel):
    campaign_id: str
    target_population: str
    campaign_type: str
    channel: str
    message: str
    target_count: int
    reached_count: int = 0
    conversion_rate: float = 0.0


# ---------------------------------------------------------------------------
# Module 14 – Data Integration
# ---------------------------------------------------------------------------

class DataQualityReport(BaseModel):
    source: str
    total_records: int
    valid_records: int
    completeness: float
    accuracy: float
    timeliness_hours: float
    issues: List[Dict[str, Any]] = Field(default_factory=list)


class HL7Message(BaseModel):
    message_type: str
    patient_id: str
    event_type: str
    raw_segments: List[str] = Field(default_factory=list)
    parsed_data: Dict[str, Any] = Field(default_factory=dict)
    received_at: datetime = Field(default_factory=datetime.now)


# ---------------------------------------------------------------------------
# Generic response wrappers
# ---------------------------------------------------------------------------

class HealthCheckResponse(BaseModel):
    status: str
    version: str
    modules_loaded: int
    timestamp: datetime = Field(default_factory=datetime.now)


class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)
