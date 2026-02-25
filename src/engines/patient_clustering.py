"""
Module 2 – Patient Clustering & Phenotyping
Groups similar patients for cohort analysis and targeted interventions.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.cluster import AgglomerativeClustering, DBSCAN, KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

logger = logging.getLogger(__name__)

CONDITION_LABELS = {
    "E11": "diabetes",
    "I10": "hypertension",
    "J44": "copd",
    "F41": "anxiety",
    "I50": "heart_failure",
    "N18": "ckd",
}


@dataclass
class PatientCluster:
    cluster_id: int
    name: str
    size: int
    characteristics: Dict[str, dict]
    outcomes: Dict[str, float] = field(default_factory=dict)
    member_ids: List[str] = field(default_factory=list)


class PatientClusteringEngine:
    """Multi-method patient clustering with automatic phenotype labelling."""

    def __init__(self, n_clusters: int = 5):
        self.n_clusters = n_clusters
        self.scaler = StandardScaler()
        self.kmeans_model: Optional[KMeans] = None
        self.clusters: Dict[int, PatientCluster] = {}
        self._last_silhouette: Optional[float] = None

    # ------------------------------------------------------------------
    # Feature engineering
    # ------------------------------------------------------------------

    def extract_features(
        self,
        patient_df: pd.DataFrame,
        demographic_df: pd.DataFrame,
        diagnosis_df: pd.DataFrame,
    ) -> pd.DataFrame:
        features = patient_df[["MemberID"]].copy()

        features["age"] = (
            (datetime.now() - pd.to_datetime(demographic_df["DOB"])).dt.days // 365
        )
        features["gender_encoded"] = (
            demographic_df["Gender"].map({"M": 1, "F": 0}).fillna(0)
        )

        comorbidity_count = diagnosis_df.groupby("MemberID").size()
        features["chronic_condition_count"] = (
            features["MemberID"].map(comorbidity_count).fillna(0)
        )

        for code, label in CONDITION_LABELS.items():
            has = (
                diagnosis_df[diagnosis_df["DiagCode"].str.startswith(code)]
                .groupby("MemberID").size() > 0
            )
            features[f"has_{label}"] = (
                features["MemberID"].isin(has[has].index).astype(int)
            )

        features["bmi"] = demographic_df["BMI"].fillna(demographic_df["BMI"].median())
        features["hba1c"] = demographic_df.get("HbA1c", pd.Series(dtype=float)).fillna(7.0)
        features["systolic_bp"] = demographic_df.get("SystolicBP", pd.Series(dtype=float)).fillna(130)

        if "TotalCost" in patient_df.columns:
            features["total_cost"] = patient_df["TotalCost"].fillna(0)
        if "AdmissionCount" in patient_df.columns:
            features["admission_count"] = patient_df["AdmissionCount"].fillna(0)

        return features

    # ------------------------------------------------------------------
    # Clustering
    # ------------------------------------------------------------------

    def fit_predict(
        self,
        features: pd.DataFrame,
        method: str = "kmeans",
        feature_columns: Optional[List[str]] = None,
    ) -> Tuple[np.ndarray, float]:
        if feature_columns is None:
            feature_columns = [
                c for c in features.columns
                if c not in ("MemberID", "cluster")
            ]

        X = features[feature_columns].fillna(0).values
        if len(X) < 2:
            labels = np.zeros((len(X),), dtype=int)
            self._last_silhouette = 0.0
            return labels, self._last_silhouette

        X_scaled = self.scaler.fit_transform(X)
        method = method.lower()

        if method == "kmeans":
            k = min(self.n_clusters, len(X_scaled))
            self.kmeans_model = KMeans(
                n_clusters=max(2, k), random_state=42, n_init=10
            )
            labels = self.kmeans_model.fit_predict(X_scaled)
        elif method == "hierarchical":
            k = min(self.n_clusters, len(X_scaled))
            model = AgglomerativeClustering(n_clusters=max(2, k))
            labels = model.fit_predict(X_scaled)
        elif method == "dbscan":
            min_samples = max(5, int(len(X_scaled) * 0.01))
            model = DBSCAN(eps=1.1, min_samples=min_samples)
            labels = model.fit_predict(X_scaled)
            if np.all(labels == -1):
                labels = np.zeros((len(X_scaled),), dtype=int)
        else:
            raise ValueError("method must be one of: kmeans, hierarchical, dbscan")

        # Silhouette is only valid when there are at least 2 non-noise clusters.
        unique = set(labels.tolist())
        valid = [u for u in unique if u != -1]
        if len(valid) >= 2 and len(X_scaled) >= 5:
            self._last_silhouette = float(silhouette_score(X_scaled, labels))
        else:
            self._last_silhouette = 0.0
        features = features.copy()
        features["cluster"] = labels
        return labels, self._last_silhouette

    def analyze_clusters(
        self,
        clustered_df: pd.DataFrame,
        feature_columns: List[str],
    ) -> Dict[int, PatientCluster]:
        self.clusters = {}
        for cid in range(self.n_clusters):
            sub = clustered_df[clustered_df["cluster"] == cid]
            chars = {
                col: {"mean": float(sub[col].mean()), "std": float(sub[col].std())}
                for col in feature_columns if col in sub.columns
            }
            self.clusters[cid] = PatientCluster(
                cluster_id=cid,
                name=self._label_cluster(sub),
                size=len(sub),
                characteristics=chars,
                member_ids=sub["MemberID"].tolist() if "MemberID" in sub.columns else [],
            )
        return self.clusters

    def compare_outcomes(
        self,
        clustered_df: pd.DataFrame,
        outcomes_df: pd.DataFrame,
    ) -> Dict[int, Dict[str, float]]:
        results: Dict[int, Dict[str, float]] = {}
        for cid in clustered_df["cluster"].unique():
            members = clustered_df.loc[clustered_df["cluster"] == cid, "MemberID"].values
            sub = outcomes_df[outcomes_df["MemberID"].isin(members)]
            results[int(cid)] = {
                "readmission_rate": float(sub.get("readmitted_30d", pd.Series([0])).mean() * 100),
                "avg_los": float(sub.get("length_of_stay", pd.Series([0])).mean()),
                "cost_per_case": float(sub.get("total_cost", pd.Series([0])).mean()),
                "complication_rate": float(sub.get("had_complication", pd.Series([0])).mean() * 100),
                "member_count": len(members),
            }
        return results

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _label_cluster(sub: pd.DataFrame) -> str:
        avg_age = sub["age"].mean() if "age" in sub.columns else 50
        chronic = sub["chronic_condition_count"].mean() if "chronic_condition_count" in sub.columns else 0
        admissions = sub["admission_count"].mean() if "admission_count" in sub.columns else 0

        if avg_age < 40 and chronic < 2:
            return "Young, Healthy"
        if avg_age < 65 and chronic < 3:
            return "Middle-aged, Controlled"
        if chronic > 4 and admissions > 2:
            return "Complex, High-utilizer"
        if avg_age >= 75:
            return "Elderly, Multi-chronic"
        return "Pre-elderly, Stable"
