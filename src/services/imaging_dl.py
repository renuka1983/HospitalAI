"""DL-style imaging diagnosis service using an MLP classifier."""

from __future__ import annotations

import base64
from dataclasses import dataclass
from random import Random
from typing import Dict, List

import numpy as np
from sklearn.neural_network import MLPClassifier


LABELS = ["normal", "pneumonia", "asthma", "malignant_cells", "bone_fracture"]
MODALITIES = ["xray", "mri", "ecg", "echo", "ct", "ultrasound", "other"]


def _safe_float(value, default: float = 0.0) -> float:
    try:
        return float(value)
    except Exception:
        return default


def _modality_vector(modality: str) -> List[float]:
    m = (modality or "other").strip().lower()
    return [1.0 if m == x else 0.0 for x in MODALITIES]


def _keyword_features(text: str) -> List[float]:
    t = (text or "").lower()
    keys = [
        "infiltrate",
        "consolidation",
        "wheeze",
        "hyperinflation",
        "lesion",
        "mass",
        "malignant",
        "fracture",
        "break",
        "effusion",
    ]
    return [1.0 if k in t else 0.0 for k in keys]


def _image_signature(image_base64: str) -> List[float]:
    raw = b""
    if image_base64:
        try:
            raw = base64.b64decode(image_base64, validate=False)
        except Exception:
            raw = image_base64.encode("utf-8", errors="ignore")
    if not raw:
        return [0.0, 0.0, 0.0]
    arr = np.frombuffer(raw, dtype=np.uint8)
    length_score = min(1.0, len(arr) / 250000.0)
    mean_score = float(np.mean(arr)) / 255.0
    std_score = float(np.std(arr)) / 128.0
    return [length_score, mean_score, min(1.0, max(0.0, std_score))]


def build_features(modality: str, findings_text: str, image_base64: str) -> np.ndarray:
    vec: List[float] = []
    vec.extend(_modality_vector(modality))
    vec.extend(_keyword_features(findings_text))
    vec.extend(_image_signature(image_base64))
    return np.array(vec, dtype=float)


@dataclass
class ImagingPrediction:
    diagnosis: str
    confidence: float
    probabilities: Dict[str, float]
    model_name: str
    model_family: str


class ImagingDLService:
    def __init__(self):
        self._model = self._train_bootstrap_model()

    def _train_bootstrap_model(self) -> MLPClassifier:
        rng = Random(20260223)
        samples: List[np.ndarray] = []
        labels: List[int] = []
        label_to_idx = {name: idx for idx, name in enumerate(LABELS)}

        def add_example(modality: str, text: str, image_len: int, label: str):
            pseudo_bytes = bytes((rng.randint(0, 255) for _ in range(max(32, image_len))))
            encoded = base64.b64encode(pseudo_bytes).decode("ascii")
            x = build_features(modality, text, encoded)
            samples.append(x)
            labels.append(label_to_idx[label])

        for _ in range(180):
            add_example("xray", "bilateral infiltrate and consolidation with pleural effusion", rng.randint(8000, 16000), "pneumonia")
            add_example("xray", "hyperinflation with wheeze likely asthma exacerbation", rng.randint(7000, 15000), "asthma")
            add_example("mri", "malignant lesion with irregular mass suspicious malignant", rng.randint(12000, 22000), "malignant_cells")
            add_example("ct", "displaced cortical break and acute fracture", rng.randint(9000, 18000), "bone_fracture")
            add_example("echo", "normal study no focal abnormality", rng.randint(5000, 10000), "normal")

        X = np.vstack(samples)
        y = np.array(labels)
        model = MLPClassifier(hidden_layer_sizes=(64, 32), activation="relu", random_state=20260223, max_iter=400)
        model.fit(X, y)
        return model

    def predict(self, modality: str, findings_text: str = "", image_base64: str = "") -> ImagingPrediction:
        x = build_features(modality, findings_text, image_base64).reshape(1, -1)
        probs = self._model.predict_proba(x)[0]
        best_idx = int(np.argmax(probs))
        confidence = float(max(0.0, min(1.0, _safe_float(probs[best_idx], 0.0))))
        probability_map = {LABELS[i]: float(max(0.0, min(1.0, _safe_float(p, 0.0)))) for i, p in enumerate(probs)}
        return ImagingPrediction(
            diagnosis=LABELS[best_idx],
            confidence=confidence,
            probabilities=probability_map,
            model_name="MLPClassifier",
            model_family="deep_learning",
        )


imaging_dl_service = ImagingDLService()

