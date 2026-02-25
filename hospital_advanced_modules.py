"""
Advanced Hospital Analytics Modules
Implementation of clinical intelligence for healthcare providers
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
import logging

logger = logging.getLogger(__name__)

# ============================================================================
# MODULE 2: ADVANCED PATIENT CLUSTERING & PHENOTYPING
# ============================================================================

@dataclass
class PatientCluster:
    """Represents a patient cluster"""
    cluster_id: int
    size: int
    characteristics: Dict[str, any]
    outcomes: Dict[str, float]
    member_ids: List[str]
    name: str  # Human-readable name


class PatientClusteringEngine:
    """
    Advanced patient clustering and phenotyping
    Groups similar patients for cohort analysis and targeted interventions
    """

    def __init__(self, n_clusters: int = 5):
        self.n_clusters = n_clusters
        self.scaler = StandardScaler()
        self.clusters = {}
        self.kmeans_model = None

    def extract_clustering_features(
        self,
        patient_data: pd.DataFrame,
        demographic_data: pd.DataFrame,
        diagnosis_data: pd.DataFrame,
    ) -> pd.DataFrame:
        """
        Extract comprehensive features for clustering
        
        Features include:
        - Demographics (age, gender)
        - Clinical complexity (comorbidity burden)
        - Utilization patterns (admissions, ER visits)
        - Clinical measurements (vitals, labs)
        """
        features = patient_data.copy()

        # Demographics
        features["age"] = (
            (datetime.now() - pd.to_datetime(demographic_data["DOB"])).dt.days // 365
        )
        features["gender_encoded"] = (
            demographic_data["Gender"].map({"M": 1, "F": 0}).fillna(0)
        )

        # Comorbidity burden
        comorbidity_count = diagnosis_data.groupby("MemberID").size()
        features["chronic_condition_count"] = features["MemberID"].map(comorbidity_count)

        # Specific condition flags
        for condition_pattern in ["E11", "I10", "J44", "F41"]:  # Diabetes, HTN, COPD, Anxiety
            has_condition = (
                diagnosis_data[diagnosis_data["DiagCode"].str.startswith(condition_pattern)]
                .groupby("MemberID")
                .size() > 0
            )
            features[f"has_{condition_pattern}"] = (
                features["MemberID"].isin(has_condition[has_condition].index).astype(int)
            )

        # Utilization features
        # (would come from claims data in real implementation)
        features["annual_admissions"] = np.random.rand(len(features)) * 5  # Mock
        features["annual_er_visits"] = np.random.rand(len(features)) * 10  # Mock
        features["annual_hospital_days"] = features["annual_admissions"] * 5  # Mock

        # Clinical measurements (from demographics table)
        features["bmi"] = demographic_data["BMI"].fillna(demographic_data["BMI"].mean())
        features["hba1c"] = demographic_data["HbA1c"].fillna(7.0)
        features["systolic_bp"] = demographic_data["SystolicBP"].fillna(140)

        # Risk indicators
        features["recent_admission"] = (
            (datetime.now() - pd.to_datetime(diagnosis_data["SvcFromDate"]))
            .dt.days.groupby(diagnosis_data["MemberID"]).min()
            < 90
        ).astype(int)

        return features

    def perform_kmeans_clustering(
        self,
        features: pd.DataFrame,
        feature_columns: List[str],
    ) -> Tuple[np.ndarray, pd.DataFrame]:
        """
        Perform K-means clustering on feature set
        
        Returns:
            Tuple of (cluster labels, feature matrix)
        """
        # Select and normalize features
        X = features[feature_columns].fillna(0).values
        X_scaled = self.scaler.fit_transform(X)

        # Fit K-means
        self.kmeans_model = KMeans(n_clusters=self.n_clusters, random_state=42, n_init=10)
        labels = self.kmeans_model.fit_predict(X_scaled)

        features["cluster"] = labels
        return labels, features

    def analyze_cluster_characteristics(
        self,
        clustered_patients: pd.DataFrame,
        feature_columns: List[str],
    ) -> Dict[int, PatientCluster]:
        """
        Analyze characteristics of each cluster
        """
        clusters = {}

        for cluster_id in range(self.n_clusters):
            cluster_data = clustered_patients[clustered_patients["cluster"] == cluster_id]

            characteristics = {
                col: {
                    "mean": cluster_data[col].mean(),
                    "std": cluster_data[col].std(),
                }
                for col in feature_columns
            }

            # Generate cluster name based on characteristics
            cluster_name = self._generate_cluster_name(cluster_data)

            clusters[cluster_id] = PatientCluster(
                cluster_id=cluster_id,
                size=len(cluster_data),
                characteristics=characteristics,
                outcomes={},
                member_ids=cluster_data["MemberID"].tolist(),
                name=cluster_name,
            )

        return clusters

    def _generate_cluster_name(self, cluster_data: pd.DataFrame) -> str:
        """
        Generate human-readable cluster name based on characteristics
        
        Examples:
        - "Young, Healthy"
        - "Middle-aged, Multi-chronic"
        - "Elderly, High-risk"
        """
        avg_age = cluster_data["age"].mean()
        chronic_count = cluster_data["chronic_condition_count"].mean()
        admission_count = cluster_data["annual_admissions"].mean()

        if avg_age < 40 and chronic_count < 2:
            return "Young, Healthy"
        elif avg_age < 65 and chronic_count < 3:
            return "Middle-aged, Controlled"
        elif avg_age < 75 and chronic_count < 4:
            return "Pre-elderly, Stable"
        elif chronic_count > 4 and admission_count > 2:
            return "Complex, High-utilizer"
        else:
            return "Elderly, Multi-chronic"

    def compare_cluster_outcomes(
        self,
        clustered_patients: pd.DataFrame,
        outcomes_data: pd.DataFrame,
    ) -> Dict[int, Dict[str, float]]:
        """
        Compare clinical outcomes between clusters
        
        Outcomes:
        - Readmission rate
        - Average LOS
        - Cost per case
        - Mortality rate (if available)
        """
        outcomes_by_cluster = {}

        for cluster_id in clustered_patients["cluster"].unique():
            cluster_members = clustered_patients[clustered_patients["cluster"] == cluster_id][
                "MemberID"
            ].values
            cluster_outcomes = outcomes_data[outcomes_data["MemberID"].isin(cluster_members)]

            outcomes_by_cluster[cluster_id] = {
                "readmission_rate": (
                    cluster_outcomes.get("readmitted_30d", [0]).mean() * 100
                ),  # %
                "avg_los": cluster_outcomes.get("length_of_stay", [0]).mean(),  # days
                "cost_per_case": cluster_outcomes.get("total_cost", [0]).mean(),  # $
                "complication_rate": (
                    cluster_outcomes.get("had_complication", [0]).mean() * 100
                ),  # %
                "member_count": len(cluster_members),
            }

        return outcomes_by_cluster


# ============================================================================
# MODULE 3: CLINICAL DECISION SUPPORT & RECOMMENDATIONS
# ============================================================================

@dataclass
class ClinicalRecommendation:
    """Represents a clinical recommendation"""
    recommendation_id: str
    member_id: str
    recommendation_type: str  # medication, test, referral, pathway
    description: str
    clinical_rationale: str
    evidence_level: str  # A (high), B (moderate), C (low)
    urgency: str  # RED (immediate), YELLOW (scheduled), GREEN (preventive)
    estimated_impact: str  # e.g., "Reduce readmission risk by 15%"
    action_items: List[str]
    generated_timestamp: str


class ClinicalRecommendationEngine:
    """
    Evidence-based clinical recommendation system
    Provides next-best-action recommendations for healthcare teams
    """

    def __init__(self):
        self.clinical_rules = self._initialize_clinical_rules()
        self.evidence_base = self._initialize_evidence_base()

    def _initialize_clinical_rules(self) -> Dict:
        """Initialize evidence-based clinical decision rules"""
        return {
            "sepsis": {
                "triggers": {
                    "fever": {"temp_gt": 38.0},
                    "tachycardia": {"hr_gt": 90},
                    "tachypnea": {"rr_gt": 20},
                    "elevated_wbc": {"wbc_gt": 12000},
                },
                "bundle": [
                    "Blood cultures",
                    "Broad-spectrum antibiotics",
                    "IV fluid bolus",
                    "Lactate measurement",
                    "Vasopressor if needed",
                ],
                "urgency": "RED",
            },
            "heart_failure": {
                "triggers": {
                    "elevated_bnp": {"bnp_gt": 400},
                    "shortness_of_breath": {"present": True},
                    "orthopnea": {"present": True},
                },
                "interventions": [
                    "Diuretics",
                    "ACE inhibitors",
                    "Beta blockers",
                    "Aldosterone antagonists",
                    "Referral to cardiology if new diagnosis",
                ],
                "urgency": "YELLOW",
            },
            "diabetes": {
                "gaps": [
                    "HbA1c not measured in past 6 months",
                    "Urine albumin/creatinine not measured in past year",
                    "Lipid panel not measured in past year",
                    "Retinal examination not done in past 2 years",
                    "Foot examination not done in past year",
                ],
                "targets": {"hba1c": "< 7%", "sbp": "< 130 mmHg", "ldl": "< 70"},
                "urgency": "GREEN",
            },
        }

    def _initialize_evidence_base(self) -> Dict:
        """Initialize evidence references"""
        return {
            "sepsis": {
                "source": "Surviving Sepsis Campaign Guidelines 2021",
                "evidence_level": "A",
            },
            "heart_failure": {
                "source": "ACC/AHA Heart Failure Guidelines 2022",
                "evidence_level": "A",
            },
            "diabetes": {
                "source": "ADA Standards of Medical Care 2023",
                "evidence_level": "A",
            },
        }

    def generate_recommendations(
        self,
        patient_id: str,
        diagnoses: List[str],
        vitals: Dict[str, float],
        labs: Dict[str, float],
        medications: List[str],
        last_visits: Dict,
    ) -> List[ClinicalRecommendation]:
        """
        Generate personalized clinical recommendations
        
        Args:
            patient_id: Unique patient identifier
            diagnoses: List of ICD-10 codes
            vitals: Patient vital signs
            labs: Recent lab values
            medications: Current medications
            last_visits: History of visits/procedures
        
        Returns:
            List of clinical recommendations
        """
        recommendations = []

        # Check sepsis triggers
        if self._check_sepsis_criteria(vitals, labs):
            recommendations.append(
                self._create_sepsis_recommendation(patient_id, vitals, labs)
            )

        # Check diabetes care gaps
        if any("E11" in d or "E10" in d for d in diagnoses):
            diabetes_recs = self._check_diabetes_gaps(patient_id, labs, last_visits)
            recommendations.extend(diabetes_recs)

        # Check heart failure management
        if "I50" in diagnoses:
            hf_recs = self._check_heart_failure_optimization(patient_id, vitals, labs)
            recommendations.extend(hf_recs)

        # Check preventive care gaps
        preventive_recs = self._check_preventive_care_gaps(patient_id, last_visits)
        recommendations.extend(preventive_recs)

        return recommendations

    def _check_sepsis_criteria(self, vitals: Dict, labs: Dict) -> bool:
        """Check if patient meets SIRS criteria"""
        criteria_met = 0

        if vitals.get("temperature", 37) > 38.0 or vitals.get("temperature", 37) < 36.0:
            criteria_met += 1
        if vitals.get("heart_rate", 70) > 90:
            criteria_met += 1
        if vitals.get("respiratory_rate", 16) > 20:
            criteria_met += 1
        if labs.get("wbc", 7) > 12 or labs.get("wbc", 7) < 4:
            criteria_met += 1

        return criteria_met >= 2

    def _create_sepsis_recommendation(
        self,
        patient_id: str,
        vitals: Dict,
        labs: Dict,
    ) -> ClinicalRecommendation:
        """Create urgent sepsis workup recommendation"""
        return ClinicalRecommendation(
            recommendation_id=f"SEP-{patient_id}-{datetime.now().timestamp()}",
            member_id=patient_id,
            recommendation_type="sepsis_protocol",
            description="Patient meets SIRS criteria - initiate sepsis workup",
            clinical_rationale=f"Temperature: {vitals.get('temperature')}°C, "
            f"HR: {vitals.get('heart_rate')}, RR: {vitals.get('respiratory_rate')}, "
            f"WBC: {labs.get('wbc')}",
            evidence_level="A",
            urgency="RED",
            estimated_impact="Reduce sepsis mortality by 20-30% with early recognition",
            action_items=[
                "Obtain blood cultures",
                "Start broad-spectrum antibiotics",
                "IV fluid bolus (30 mL/kg)",
                "Measure lactate level",
                "Repeat lactate in 3 hours if elevated",
            ],
            generated_timestamp=datetime.now().isoformat(),
        )

    def _check_diabetes_gaps(
        self,
        patient_id: str,
        labs: Dict,
        last_visits: Dict,
    ) -> List[ClinicalRecommendation]:
        """Check for diabetes care gaps"""
        recommendations = []

        # Check HbA1c
        last_hba1c_days = last_visits.get("last_hba1c_days", 365)
        if last_hba1c_days > 180:
            recommendations.append(
                ClinicalRecommendation(
                    recommendation_id=f"DM-A1C-{patient_id}",
                    member_id=patient_id,
                    recommendation_type="lab_test",
                    description="Order HbA1c test",
                    clinical_rationale="HbA1c not measured in past 6 months. "
                    "Quarterly testing recommended for uncontrolled diabetes.",
                    evidence_level="A",
                    urgency="GREEN",
                    estimated_impact="Improve glycemic control and reduce complications",
                    action_items=[
                        "Order HbA1c (fasting not required)",
                        "Target: < 7% for most adults",
                        "If >8%, consider intensifying therapy",
                    ],
                    generated_timestamp=datetime.now().isoformat(),
                )
            )

        # Check kidney function
        if last_visits.get("last_urine_albumin_days", 366) > 365:
            recommendations.append(
                ClinicalRecommendation(
                    recommendation_id=f"DM-KIDNEY-{patient_id}",
                    member_id=patient_id,
                    recommendation_type="lab_test",
                    description="Order urine albumin-to-creatinine ratio",
                    clinical_rationale="Albuminuria screening overdue for diabetic patient",
                    evidence_level="A",
                    urgency="GREEN",
                    estimated_impact="Early detection of diabetic nephropathy",
                    action_items=[
                        "Order UACR",
                        "If abnormal, optimize ACE-I/ARB therapy",
                    ],
                    generated_timestamp=datetime.now().isoformat(),
                )
            )

        return recommendations

    def _check_heart_failure_optimization(
        self,
        patient_id: str,
        vitals: Dict,
        labs: Dict,
    ) -> List[ClinicalRecommendation]:
        """Optimize heart failure management"""
        recommendations = []

        # Check ACE inhibitor use
        # (would check medication list in real implementation)
        recommendations.append(
            ClinicalRecommendation(
                recommendation_id=f"HF-ACE-{patient_id}",
                member_id=patient_id,
                recommendation_type="medication",
                description="Optimize ACE inhibitor dose",
                clinical_rationale="ACE inhibitors reduce mortality in HFrEF by 20%",
                evidence_level="A",
                urgency="YELLOW",
                estimated_impact="Reduce hospitalization by 20-30%",
                action_items=[
                    "Uptitrate ACE-I to target dose",
                    "Monitor potassium and creatinine",
                    "Target systolic BP 90-110 mmHg",
                ],
                generated_timestamp=datetime.now().isoformat(),
            )
        )

        return recommendations

    def _check_preventive_care_gaps(
        self,
        patient_id: str,
        last_visits: Dict,
    ) -> List[ClinicalRecommendation]:
        """Check for preventive care gaps"""
        recommendations = []

        # Age-appropriate screening (would check actual age in real implementation)
        recommendations.append(
            ClinicalRecommendation(
                recommendation_id=f"PREV-SCREEN-{patient_id}",
                member_id=patient_id,
                recommendation_type="screening",
                description="Schedule age-appropriate cancer screening",
                clinical_rationale="Regular screening reduces cancer mortality",
                evidence_level="A",
                urgency="GREEN",
                estimated_impact="Early cancer detection",
                action_items=[
                    "Arrange colorectal cancer screening if age >50",
                    "Arrange breast cancer screening if female age >40",
                ],
                generated_timestamp=datetime.now().isoformat(),
            )
        )

        return recommendations


# ============================================================================
# MODULE 4: REAL-TIME PATIENT MONITORING
# ============================================================================

@dataclass
class ClinicalAlert:
    """Clinical alert for patient deterioration"""
    alert_id: str
    patient_id: str
    alert_type: str  # sepsis, arrhythmia, hypoxemia, aki, deterioration
    severity: str  # RED, YELLOW, GREEN
    message: str
    clinical_values: Dict[str, float]
    recommended_actions: List[str]
    timestamp: str


class PatientMonitoringEngine:
    """
    Real-time patient monitoring with clinical alerts
    Detects deterioration and generates actionable alerts
    """

    def __init__(self):
        self.alert_thresholds = self._initialize_thresholds()

    def _initialize_thresholds(self) -> Dict:
        """Initialize alert thresholds for various conditions"""
        return {
            "oxygen_saturation": {"red": 85, "yellow": 90},
            "heart_rate": {"red": (120, 40), "yellow": (110, 50)},
            "systolic_bp": {"red": (180, 80), "yellow": (160, 100)},
            "respiratory_rate": {"red": (30, 8), "yellow": (25, 12)},
            "lactate": {"red": 5.0, "yellow": 2.0},
            "creatinine_increase": {"red": 0.5, "yellow": 0.3},  # mg/dL
            "news_score": {"red": 7, "yellow": 4},  # National Early Warning Score
        }

    def monitor_patient(
        self,
        patient_id: str,
        vitals: Dict[str, float],
        labs: Dict[str, float],
        clinical_context: Dict,
    ) -> List[ClinicalAlert]:
        """
        Monitor patient and generate alerts
        
        Args:
            patient_id: Patient ID
            vitals: Current vital signs
            labs: Recent lab results
            clinical_context: Patient history, diagnoses, medications
        
        Returns:
            List of clinical alerts
        """
        alerts = []

        # Check vital signs
        vital_alerts = self._check_vital_signs(patient_id, vitals)
        alerts.extend(vital_alerts)

        # Check lab values
        lab_alerts = self._check_lab_values(patient_id, labs)
        alerts.extend(lab_alerts)

        # Check for sepsis
        if self._detect_sepsis(vitals, labs):
            alerts.append(self._create_sepsis_alert(patient_id, vitals, labs))

        # Check for acute kidney injury
        if clinical_context.get("baseline_creatinine"):
            aki_alert = self._detect_aki(
                patient_id,
                labs.get("creatinine", 0),
                clinical_context["baseline_creatinine"],
            )
            if aki_alert:
                alerts.append(aki_alert)

        # Calculate deterioration score
        deterioration_score = self._calculate_deterioration_score(vitals, labs)
        if deterioration_score > 4:
            alerts.append(
                self._create_deterioration_alert(patient_id, vitals, deterioration_score)
            )

        return alerts

    def _check_vital_signs(self, patient_id: str, vitals: Dict) -> List[ClinicalAlert]:
        """Check vital signs against thresholds"""
        alerts = []

        # Check oxygen saturation
        o2_sat = vitals.get("oxygen_saturation", 98)
        if o2_sat < self.alert_thresholds["oxygen_saturation"]["red"]:
            alerts.append(
                ClinicalAlert(
                    alert_id=f"O2-RED-{patient_id}",
                    patient_id=patient_id,
                    alert_type="hypoxemia",
                    severity="RED",
                    message=f"Severe hypoxemia: O2 sat {o2_sat}%",
                    clinical_values={"oxygen_saturation": o2_sat},
                    recommended_actions=[
                        "Increase FiO2",
                        "Consider non-invasive ventilation",
                        "Notify physician immediately",
                    ],
                    timestamp=datetime.now().isoformat(),
                )
            )

        # Check heart rate
        hr = vitals.get("heart_rate", 70)
        if hr > self.alert_thresholds["heart_rate"]["red"][0]:
            alerts.append(
                ClinicalAlert(
                    alert_id=f"TACHY-{patient_id}",
                    patient_id=patient_id,
                    alert_type="tachycardia",
                    severity="YELLOW",
                    message=f"Tachycardia: HR {hr}",
                    clinical_values={"heart_rate": hr},
                    recommended_actions=[
                        "Check for infection, pain, anxiety",
                        "Monitor ECG",
                    ],
                    timestamp=datetime.now().isoformat(),
                )
            )

        return alerts

    def _check_lab_values(self, patient_id: str, labs: Dict) -> List[ClinicalAlert]:
        """Check lab values for critical abnormalities"""
        alerts = []

        # Check lactate
        lactate = labs.get("lactate", 1)
        if lactate > self.alert_thresholds["lactate"]["red"]:
            alerts.append(
                ClinicalAlert(
                    alert_id=f"LACTATE-RED-{patient_id}",
                    patient_id=patient_id,
                    alert_type="tissue_hypoxia",
                    severity="RED",
                    message=f"Elevated lactate: {lactate} mmol/L (normal <2)",
                    clinical_values={"lactate": lactate},
                    recommended_actions=[
                        "Evaluate for sepsis",
                        "Optimize tissue perfusion",
                        "Repeat lactate in 1-2 hours",
                    ],
                    timestamp=datetime.now().isoformat(),
                )
            )

        return alerts

    def _detect_sepsis(self, vitals: Dict, labs: Dict) -> bool:
        """Detect sepsis using SIRS criteria"""
        criteria_met = 0

        if vitals.get("temperature", 37) > 38 or vitals.get("temperature", 37) < 36:
            criteria_met += 1
        if vitals.get("heart_rate", 70) > 90:
            criteria_met += 1
        if vitals.get("respiratory_rate", 16) > 20:
            criteria_met += 1
        if labs.get("wbc", 7) > 12 or labs.get("wbc", 7) < 4:
            criteria_met += 1

        return criteria_met >= 2

    def _create_sepsis_alert(
        self,
        patient_id: str,
        vitals: Dict,
        labs: Dict,
    ) -> ClinicalAlert:
        """Create sepsis alert"""
        return ClinicalAlert(
            alert_id=f"SEPSIS-{patient_id}",
            patient_id=patient_id,
            alert_type="sepsis",
            severity="RED",
            message="Patient meets SIRS criteria - rule out sepsis",
            clinical_values={
                "temperature": vitals.get("temperature"),
                "heart_rate": vitals.get("heart_rate"),
                "respiratory_rate": vitals.get("respiratory_rate"),
                "wbc": labs.get("wbc"),
            },
            recommended_actions=[
                "Obtain blood cultures",
                "Start broad-spectrum antibiotics",
                "IV fluid bolus 30 mL/kg",
                "Measure lactate",
            ],
            timestamp=datetime.now().isoformat(),
        )

    def _detect_aki(
        self,
        patient_id: str,
        current_creatinine: float,
        baseline_creatinine: float,
    ) -> Optional[ClinicalAlert]:
        """Detect acute kidney injury"""
        creatinine_increase = current_creatinine - baseline_creatinine

        if creatinine_increase > self.alert_thresholds["creatinine_increase"]["red"]:
            return ClinicalAlert(
                alert_id=f"AKI-RED-{patient_id}",
                patient_id=patient_id,
                alert_type="acute_kidney_injury",
                severity="RED",
                message=f"Significant creatinine rise: {baseline_creatinine} → {current_creatinine}",
                clinical_values={"creatinine": current_creatinine},
                recommended_actions=[
                    "Check urine output",
                    "Review medications (nephrotoxics)",
                    "Obtain urinalysis",
                    "Notify nephrologist",
                ],
                timestamp=datetime.now().isoformat(),
            )

        return None

    def _calculate_deterioration_score(
        self,
        vitals: Dict,
        labs: Dict,
    ) -> int:
        """
        Calculate NEWS (National Early Warning Score)
        Higher score = greater risk of deterioration
        """
        score = 0

        # Respiration rate (16-20 = 0, >20 = 1, <9 = 3, etc.)
        rr = vitals.get("respiratory_rate", 16)
        if 9 <= rr <= 15:
            score += 1
        elif 21 <= rr <= 24:
            score += 2
        elif rr >= 25 or rr <= 8:
            score += 3

        # Oxygen saturation
        o2 = vitals.get("oxygen_saturation", 98)
        if o2 < 92:
            score += 3
        elif 92 <= o2 <= 93:
            score += 2

        # Systolic blood pressure
        sbp = vitals.get("systolic_bp", 120)
        if sbp <= 90 or sbp >= 220:
            score += 3
        elif sbp <= 100 or sbp >= 200:
            score += 2

        # Heart rate
        hr = vitals.get("heart_rate", 70)
        if hr <= 40 or hr >= 131:
            score += 3
        elif hr <= 50 or hr >= 111:
            score += 2

        # Temperature
        temp = vitals.get("temperature", 37)
        if temp <= 35.1 or temp >= 39.1:
            score += 2

        # Alert/Consciousness
        if vitals.get("altered_mental_status", False):
            score += 3

        return score

    def _create_deterioration_alert(
        self,
        patient_id: str,
        vitals: Dict,
        score: int,
    ) -> ClinicalAlert:
        """Create alert for patient deterioration"""
        severity = "RED" if score >= 7 else "YELLOW"

        return ClinicalAlert(
            alert_id=f"DETERIOX-{patient_id}",
            patient_id=patient_id,
            alert_type="deterioration",
            severity=severity,
            message=f"Patient deterioration detected (NEWS score: {score})",
            clinical_values=vitals,
            recommended_actions=[
                "Physician evaluation",
                "Repeat vital signs",
                "Consider ICU transfer",
            ],
            timestamp=datetime.now().isoformat(),
        )


# ============================================================================
# MODULE 5: OPERATIONAL EFFICIENCY OPTIMIZATION
# ============================================================================

@dataclass
class BedOptimizationRecommendation:
    """Recommendation for bed management"""
    recommendation_id: str
    recommendation_type: str  # discharge_readiness, bed_assignment, admission_planning
    patient_id: str
    message: str
    urgency: str
    estimated_impact: str


class OperationalEfficiencyEngine:
    """
    Optimizes hospital operations
    Bed management, staffing, supply chain
    """

    def predict_discharge_readiness(
        self,
        patient_id: str,
        admission_date: str,
        diagnosis: str,
        complications: List[str],
        mobility_status: str,
        medication_adherence: float,
    ) -> Tuple[float, List[str]]:
        """
        Predict when patient will be ready for discharge
        
        Returns:
            Tuple of (readiness_score 0-1, remaining_barriers)
        """
        readiness_score = 1.0
        barriers = []

        # Check clinical stability
        if "sepsis" in complications or "unstable_arrhythmia" in complications:
            readiness_score -= 0.4
            barriers.append("Pending clinical stability")

        # Check medication adherence
        if medication_adherence < 0.8:
            readiness_score -= 0.2
            barriers.append("Medication adherence counseling needed")

        # Check mobility
        if mobility_status in ["immobile", "requiring_assistance"]:
            readiness_score -= 0.2
            barriers.append("Mobility/PT assessment needed")

        # Check discharge plan
        # (would validate in real implementation)
        readiness_score = max(0, readiness_score)

        return readiness_score, barriers

    def predict_bed_availability(
        self,
        unit: str,
        current_occupancy: int,
        avg_los_by_diagnosis: Dict,
        patient_diagnoses: List[str],
    ) -> Tuple[int, int]:
        """
        Predict when beds will be available for new admissions
        
        Returns:
            Tuple of (expected_discharge_count_next_24h, expected_discharge_count_next_48h)
        """
        # Calculate weighted average LOS for current patients
        expected_discharge_24h = 0
        expected_discharge_48h = 0

        for diagnosis in patient_diagnoses:
            avg_los = avg_los_by_diagnosis.get(diagnosis, 3)
            discharge_probability_24h = 1.0 / avg_los
            discharge_probability_48h = 2.0 / avg_los

            expected_discharge_24h += discharge_probability_24h
            expected_discharge_48h += discharge_probability_48h

        return int(expected_discharge_24h), int(expected_discharge_48h)

    def optimize_staffing_levels(
        self,
        patient_acuities: List[float],  # 0-1 scale
        current_nurses: int,
        current_doctors: int,
    ) -> Dict[str, int]:
        """
        Calculate optimal staffing levels based on patient acuity
        
        Returns:
            Recommended staffing by role
        """
        avg_acuity = np.mean(patient_acuities)

        # Staffing ratios by unit type
        if avg_acuity > 0.7:  # ICU level
            recommended_nurse_ratio = 1 / 2  # 1 nurse per 2 patients
            recommended_doctor_ratio = 1 / 8
        elif avg_acuity > 0.4:  # Step-down
            recommended_nurse_ratio = 1 / 4
            recommended_doctor_ratio = 1 / 15
        else:  # Regular med/surg
            recommended_nurse_ratio = 1 / 6
            recommended_doctor_ratio = 1 / 20

        patient_count = len(patient_acuities)
        recommended_nurses = max(1, int(patient_count * recommended_nurse_ratio))
        recommended_doctors = max(1, int(patient_count * recommended_doctor_ratio))

        return {
            "recommended_nurses": recommended_nurses,
            "recommended_doctors": recommended_doctors,
            "current_nurses": current_nurses,
            "current_doctors": current_doctors,
            "nurse_gap": recommended_nurses - current_nurses,
            "doctor_gap": recommended_doctors - current_doctors,
        }

    def optimize_supply_ordering(
        self,
        current_inventory: Dict[str, int],
        daily_consumption_rate: Dict[str, float],
        lead_time_days: Dict[str, int],
        reorder_point_days: int = 7,
    ) -> Dict[str, Dict]:
        """
        Calculate optimal reorder points and quantities
        
        Returns:
            Recommendations for each supply item
        """
        recommendations = {}

        for item, current_qty in current_inventory.items():
            daily_usage = daily_consumption_rate.get(item, 0)
            lead_time = lead_time_days.get(item, 3)

            # Calculate safety stock
            safety_stock = daily_usage * lead_time * 1.5  # 1.5x lead time

            # Calculate reorder point
            reorder_point = (daily_usage * (lead_time + reorder_point_days)) + safety_stock

            # Calculate economic order quantity (simplified)
            eoq = int(daily_usage * 30)  # 30-day supply

            action = "NORMAL"
            if current_qty < reorder_point:
                action = "URGENT_REORDER"
            elif current_qty < safety_stock:
                action = "EXPEDITED_ORDER"

            recommendations[item] = {
                "current_qty": current_qty,
                "daily_usage": daily_usage,
                "reorder_point": int(reorder_point),
                "economic_order_qty": eoq,
                "action": action,
                "days_until_stockout": current_qty / daily_usage if daily_usage > 0 else 999,
            }

        return recommendations


if __name__ == "__main__":
    # Example usage
    logger.info("Hospital Analytics Modules initialized successfully")

    # Initialize engines
    clustering_engine = PatientClusteringEngine(n_clusters=5)
    recommendation_engine = ClinicalRecommendationEngine()
    monitoring_engine = PatientMonitoringEngine()
    efficiency_engine = OperationalEfficiencyEngine()

    logger.info("✓ Patient Clustering Engine")
    logger.info("✓ Clinical Recommendation Engine")
    logger.info("✓ Patient Monitoring Engine")
    logger.info("✓ Operational Efficiency Engine")
