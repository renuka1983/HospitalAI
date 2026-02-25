"""Patient creation, lab results, and imaging diagnostics routes."""

from __future__ import annotations

import base64
from datetime import date, datetime, time, timedelta, timezone
import uuid
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field

from src.api.routes_auth import require_role
from src.engines.data_integration import DataIntegrationEngine
from src.services.database import in_memory_store
from src.services.imaging_dl import imaging_dl_service

router = APIRouter()
integration_engine = DataIntegrationEngine()

MAX_IMAGING_UPLOAD_MB = 15
MAX_IMAGING_UPLOAD_BYTES = MAX_IMAGING_UPLOAD_MB * 1024 * 1024
ALLOWED_IMAGE_MIME_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
    "image/gif",
    "application/dicom",
    "application/dicom+json",
    "application/octet-stream",  # allowed only with .dcm extension
}
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".dcm"}


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _parse_dt(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed
    except Exception:
        return None


def _parse_bound(value: Optional[str], *, is_end: bool) -> Optional[datetime]:
    """Parse date/datetime bounds and normalize date-only end bounds to end-of-day."""
    if not value:
        return None
    raw = str(value).strip()
    # For date-only filters, include the full end day.
    if len(raw) == 10 and raw.count("-") == 2:
        try:
            d = datetime.strptime(raw, "%Y-%m-%d").date()
            bound_time = time.max if is_end else time.min
            return datetime.combine(d, bound_time, tzinfo=timezone.utc)
        except Exception:
            return _parse_dt(value)
    return _parse_dt(value)


def _is_in_window(value: Optional[str], days: Optional[int] = None, from_date: Optional[str] = None, to_date: Optional[str] = None) -> bool:
    ts = _parse_dt(value)
    if not ts:
        return False
    end = _parse_bound(to_date, is_end=True)
    start = _parse_bound(from_date, is_end=False)

    def _epoch(dt: datetime) -> float:
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.timestamp()

    if not start and days and days > 0:
        start = (end or datetime.now(timezone.utc)) - timedelta(days=days)
    ts_epoch = _epoch(ts)
    if start and ts_epoch < _epoch(start):
        return False
    if end and ts_epoch > _epoch(end):
        return False
    return True


def _calc_age(dob_value: str) -> int:
    try:
        dob = datetime.strptime(dob_value, "%Y-%m-%d").date()
    except Exception:
        return 0
    today = date.today()
    return max(0, today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day)))


def _normalize_dob(raw: str) -> str:
    s = (raw or "").strip()
    if not s:
        return ""
    if len(s) == 8 and s.isdigit():
        return f"{s[0:4]}-{s[4:6]}-{s[6:8]}"
    return s


def _risk_tier(score: float) -> str:
    if score < 0.33:
        return "low"
    if score < 0.66:
        return "medium"
    return "high"


def _default_patient_record(payload: Dict[str, Any]) -> Dict[str, Any]:
    risk = float(payload.get("risk_score", 0.25) or 0.25)
    dob = _normalize_dob(str(payload.get("dob", "")))
    created_at = _utc_now()
    return {
        "patient_id": payload["patient_id"],
        "mrn": payload.get("mrn", f"MRN-{payload['patient_id']}"),
        "first_name": payload.get("first_name", ""),
        "last_name": payload.get("last_name", ""),
        "dob": dob,
        "gender": payload.get("gender", "U"),
        "age": int(payload.get("age") or _calc_age(dob)),
        "record_date": created_at[:10],
        "risk_score": risk,
        "risk_tier": payload.get("risk_tier") or _risk_tier(risk),
        "chronic_conditions": int(payload.get("chronic_conditions", 1)),
        "prior_admissions_12m": int(payload.get("prior_admissions_12m", 0)),
        "los": int(payload.get("los", 3)),
        "discharge_disposition": payload.get("discharge_disposition", "home"),
        "has_follow_up": bool(payload.get("has_follow_up", True)),
        "mobility_status": payload.get("mobility_status", "ambulatory"),
        "diagnoses": payload.get("diagnoses", ""),
        "medications": payload.get("medications", ""),
        "drg": payload.get("drg", "MED"),
        "temperature": float(payload.get("temperature", 37.0)),
        "heart_rate": float(payload.get("heart_rate", 82)),
        "respiratory_rate": float(payload.get("respiratory_rate", 18)),
        "oxygen_saturation": float(payload.get("oxygen_saturation", 97)),
        "systolic_bp": float(payload.get("systolic_bp", 122)),
        "wbc": float(payload.get("wbc", 7.2)),
        "lactate": float(payload.get("lactate", 1.2)),
        "creatinine": float(payload.get("creatinine", 1.0)),
        "hba1c": float(payload.get("hba1c", 5.8)),
        "bmi": float(payload.get("bmi", 26.0)),
        "medication_adherence": float(payload.get("medication_adherence", 0.9)),
        "medication_fill_rate": float(payload.get("medication_fill_rate", 0.92)),
        "portal_logins_30d": int(payload.get("portal_logins_30d", 2)),
    }


class PatientCreateFormRequest(BaseModel):
    patient_id: str = Field(min_length=1)
    mrn: Optional[str] = ""
    first_name: str = Field(min_length=1)
    last_name: str = Field(min_length=1)
    dob: str
    gender: str = "U"
    risk_score: Optional[float] = 0.25
    chronic_conditions: Optional[int] = 1
    prior_admissions_12m: Optional[int] = 0
    mobility_status: Optional[str] = "ambulatory"
    diagnoses: Optional[str] = ""
    medications: Optional[str] = ""


class PatientCreateHL7Request(BaseModel):
    raw_message: str = Field(min_length=10)


class LabResultCreateRequest(BaseModel):
    patient_id: str
    test_name: str
    value: str
    unit: Optional[str] = ""
    reference_range: Optional[str] = ""
    abnormal_flag: Optional[str] = ""
    status: Optional[str] = "final"
    collected_at: Optional[str] = None
    source_system: Optional[str] = "LIS"


class ImagingCreateRequest(BaseModel):
    patient_id: str
    modality: str
    findings_text: Optional[str] = ""
    image_base64: Optional[str] = ""
    performed_at: Optional[str] = None
    source_system: Optional[str] = "PACS"
    run_dl_diagnosis: bool = True


class ImagingOverrideRequest(BaseModel):
    reviewer_name: str
    override_diagnosis: str
    review_note: Optional[str] = ""


class ImagingSignoffRequest(BaseModel):
    signer_name: str
    final_diagnosis: Optional[str] = ""
    signoff_note: Optional[str] = ""


def _filename_ext(name: str) -> str:
    val = (name or "").lower().strip()
    idx = val.rfind(".")
    return val[idx:] if idx >= 0 else ""


def _is_dicom_upload(content_type: str, filename: str) -> bool:
    return (content_type or "").lower() in {"application/dicom", "application/dicom+json"} or _filename_ext(filename) == ".dcm"


def _validate_imaging_upload(modality: str, content_type: str, filename: str, content_bytes: bytes):
    if not content_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    if len(content_bytes) > MAX_IMAGING_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail=f"File too large. Max size is {MAX_IMAGING_UPLOAD_MB} MB")

    ct = (content_type or "").lower().strip()
    ext = _filename_ext(filename)
    if ct not in ALLOWED_IMAGE_MIME_TYPES:
        raise HTTPException(status_code=400, detail=f"Unsupported content type: {content_type}")
    if ext and ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported file extension: {ext}")
    if ct == "application/octet-stream" and ext != ".dcm":
        raise HTTPException(status_code=400, detail="application/octet-stream is only allowed for DICOM (.dcm) uploads")

    m = (modality or "").lower().strip()
    is_dicom = _is_dicom_upload(ct, filename)
    if m in {"xray", "mri", "ct", "echo", "ultrasound", "other", "ecg"}:
        if not (ct.startswith("image/") or is_dicom):
            raise HTTPException(status_code=400, detail=f"{m.upper()} uploads must be image/* or DICOM")


def _append_imaging_audit_event(
    imaging_result_id: str,
    patient_id: str,
    event_type: str,
    actor: Optional[Dict[str, Any]] = None,
    details: Optional[Dict[str, Any]] = None,
):
    in_memory_store.insert(
        "imaging_audit_events",
        {
            "audit_event_id": f"img_aud_{uuid.uuid4().hex[:12]}",
            "imaging_result_id": imaging_result_id,
            "patient_id": patient_id,
            "event_type": event_type,
            "actor_id": (actor or {}).get("id"),
            "actor_name": (actor or {}).get("full_name") or (actor or {}).get("email"),
            "details": details or {},
            "created_at": _utc_now(),
        },
    )


def _find_imaging_result_or_404(imaging_result_id: str) -> Dict[str, Any]:
    rows = in_memory_store.find("imaging_results", {"imaging_result_id": imaging_result_id})
    if not rows:
        raise HTTPException(status_code=404, detail=f"Imaging result not found: {imaging_result_id}")
    return rows[0]


@router.post("/patients/create-form")
async def create_patient_from_form(
    req: PatientCreateFormRequest,
    _: dict = Depends(require_role("super_admin", "admin", "doctor", "nurse", "radiologist", "it_admin")),
):
    if in_memory_store.find("patient_records", {"patient_id": req.patient_id}):
        raise HTTPException(status_code=409, detail=f"Patient already exists: {req.patient_id}")
    payload = req.model_dump()
    record = _default_patient_record(payload)
    in_memory_store.insert("patient_records", record)
    in_memory_store.insert("patient_intake_events", {
        "event_id": f"pie_{uuid.uuid4().hex[:10]}",
        "patient_id": record["patient_id"],
        "source_type": "form",
        "source_payload": payload,
        "created_at": _utc_now(),
    })
    return {"status": "created", "source": "form", "patient": record}


@router.post("/patients/create-hl7")
async def create_patient_from_hl7(
    req: PatientCreateHL7Request,
    _: dict = Depends(require_role("super_admin", "admin", "doctor", "nurse", "radiologist", "it_admin")),
):
    parsed = integration_engine.parse_hl7_message(req.raw_message)
    p = (parsed.parsed_data or {}).get("patient") or {}
    patient_id = p.get("id") or parsed.patient_id
    if not patient_id:
        raise HTTPException(status_code=400, detail="HL7 PID segment missing patient id")
    if in_memory_store.find("patient_records", {"patient_id": patient_id}):
        raise HTTPException(status_code=409, detail=f"Patient already exists: {patient_id}")

    payload = {
        "patient_id": patient_id,
        "first_name": p.get("first_name", ""),
        "last_name": p.get("last_name", ""),
        "dob": _normalize_dob(p.get("dob", "")),
        "gender": p.get("gender", "U"),
        "diagnoses": ",".join((d.get("description") or d.get("code") or "") for d in (parsed.parsed_data or {}).get("diagnoses", [])),
    }
    record = _default_patient_record(payload)
    in_memory_store.insert("patient_records", record)
    in_memory_store.insert("patient_intake_events", {
        "event_id": f"pie_{uuid.uuid4().hex[:10]}",
        "patient_id": record["patient_id"],
        "source_type": "hl7",
        "source_payload": {"message_type": parsed.message_type, "event_type": parsed.event_type},
        "created_at": _utc_now(),
    })
    return {
        "status": "created",
        "source": "hl7",
        "message_type": parsed.message_type,
        "event_type": parsed.event_type,
        "patient": record,
    }


@router.get("/patients/list")
async def list_created_patients(
    limit: int = Query(default=100, ge=1, le=1000),
    _: dict = Depends(require_role("super_admin", "admin", "doctor", "nurse", "radiologist", "it_admin", "analyst")),
):
    rows = in_memory_store.find("patient_records")
    rows = sorted(rows, key=lambda x: x.get("record_date", ""), reverse=True)
    return rows[:limit]


@router.post("/labs/results")
async def create_lab_result(
    req: LabResultCreateRequest,
    _: dict = Depends(require_role("super_admin", "admin", "doctor", "nurse", "radiologist", "it_admin")),
):
    if not in_memory_store.find("patient_records", {"patient_id": req.patient_id}):
        raise HTTPException(status_code=404, detail=f"Patient not found: {req.patient_id}")
    row = req.model_dump()
    row["lab_result_id"] = f"lab_{uuid.uuid4().hex[:12]}"
    row["created_at"] = _utc_now()
    row["collected_at"] = req.collected_at or row["created_at"]
    in_memory_store.insert("lab_results", row)
    return {"status": "recorded", "result": row}


@router.get("/labs/results/{patient_id}")
async def list_lab_results(
    patient_id: str,
    limit: int = Query(default=50, ge=1, le=500),
    days: Optional[int] = Query(default=None, ge=1, le=3650),
    from_date: Optional[str] = Query(default=None),
    to_date: Optional[str] = Query(default=None),
    _: dict = Depends(require_role("super_admin", "admin", "doctor", "nurse", "radiologist", "it_admin", "analyst")),
):
    rows = in_memory_store.find("lab_results", {"patient_id": patient_id})
    if days or from_date or to_date:
        rows = [r for r in rows if _is_in_window(r.get("collected_at"), days=days, from_date=from_date, to_date=to_date)]
    rows = sorted(rows, key=lambda r: r.get("collected_at", ""), reverse=True)
    return rows[:limit]


@router.post("/imaging/results")
async def create_imaging_result(
    req: ImagingCreateRequest,
    user: dict = Depends(require_role("super_admin", "admin", "doctor", "nurse", "radiologist", "it_admin")),
):
    if not in_memory_store.find("patient_records", {"patient_id": req.patient_id}):
        raise HTTPException(status_code=404, detail=f"Patient not found: {req.patient_id}")

    prediction = None
    if req.run_dl_diagnosis:
        prediction = imaging_dl_service.predict(req.modality, req.findings_text or "", req.image_base64 or "")

    row = req.model_dump()
    row["imaging_result_id"] = f"img_{uuid.uuid4().hex[:12]}"
    row["created_at"] = _utc_now()
    row["performed_at"] = req.performed_at or row["created_at"]
    if prediction:
        row["predicted_diagnosis"] = prediction.diagnosis
        row["prediction_confidence"] = prediction.confidence
        row["prediction_probabilities"] = prediction.probabilities
        row["model_name"] = prediction.model_name
        row["model_family"] = prediction.model_family
    in_memory_store.insert("imaging_results", row)
    _append_imaging_audit_event(
        row["imaging_result_id"],
        req.patient_id,
        "result_created",
        actor=user,
        details={"modality": req.modality, "run_dl_diagnosis": req.run_dl_diagnosis},
    )

    return {
        "status": "recorded",
        "result": row,
        "diagnosis": {
            "predicted_diagnosis": row.get("predicted_diagnosis"),
            "confidence": row.get("prediction_confidence"),
            "probabilities": row.get("prediction_probabilities", {}),
            "model_name": row.get("model_name"),
            "model_family": row.get("model_family"),
        } if prediction else None,
    }


@router.post("/imaging/upload")
async def upload_imaging_result(
    patient_id: str = Form(...),
    modality: str = Form(...),
    findings_text: str = Form(default=""),
    source_system: str = Form(default="PACS"),
    run_dl_diagnosis: bool = Form(default=True),
    file: UploadFile = File(...),
    user: dict = Depends(require_role("super_admin", "admin", "doctor", "nurse", "radiologist", "it_admin")),
):
    if not in_memory_store.find("patient_records", {"patient_id": patient_id}):
        raise HTTPException(status_code=404, detail=f"Patient not found: {patient_id}")

    content = await file.read()
    _validate_imaging_upload(modality, file.content_type or "", file.filename or "", content)
    image_base64 = base64.b64encode(content).decode("ascii")
    prediction = imaging_dl_service.predict(modality, findings_text or "", image_base64) if run_dl_diagnosis else None

    now = _utc_now()
    row = {
        "imaging_result_id": f"img_{uuid.uuid4().hex[:12]}",
        "patient_id": patient_id,
        "modality": modality,
        "findings_text": findings_text,
        "image_base64": image_base64,
        "image_filename": file.filename,
        "image_content_type": file.content_type,
        "performed_at": now,
        "source_system": source_system,
        "run_dl_diagnosis": run_dl_diagnosis,
        "workflow_status": "predicted" if prediction else "uploaded",
        "created_at": now,
    }
    if prediction:
        row["predicted_diagnosis"] = prediction.diagnosis
        row["prediction_confidence"] = prediction.confidence
        row["prediction_probabilities"] = prediction.probabilities
        row["model_name"] = prediction.model_name
        row["model_family"] = prediction.model_family
    in_memory_store.insert("imaging_results", row)
    _append_imaging_audit_event(
        row["imaging_result_id"],
        patient_id,
        "file_uploaded",
        actor=user,
        details={
            "filename": file.filename,
            "content_type": file.content_type,
            "size_bytes": len(content),
            "modality": modality,
            "workflow_status": row["workflow_status"],
        },
    )
    return {
        "status": "recorded",
        "result": row,
        "diagnosis": {
            "predicted_diagnosis": row.get("predicted_diagnosis"),
            "confidence": row.get("prediction_confidence"),
            "probabilities": row.get("prediction_probabilities", {}),
            "model_name": row.get("model_name"),
            "model_family": row.get("model_family"),
        } if prediction else None,
    }


@router.post("/imaging/predict")
async def predict_imaging_diagnosis(
    req: ImagingCreateRequest,
    _: dict = Depends(require_role("super_admin", "admin", "doctor", "nurse", "radiologist", "it_admin", "analyst")),
):
    prediction = imaging_dl_service.predict(req.modality, req.findings_text or "", req.image_base64 or "")
    return {
        "predicted_diagnosis": prediction.diagnosis,
        "confidence": prediction.confidence,
        "probabilities": prediction.probabilities,
        "model_name": prediction.model_name,
        "model_family": prediction.model_family,
    }


@router.post("/imaging/results/{imaging_result_id}/override")
async def override_imaging_diagnosis(
    imaging_result_id: str,
    req: ImagingOverrideRequest,
    current_user: dict = Depends(require_role("radiologist")),
):
    row = _find_imaging_result_or_404(imaging_result_id)
    updates = {
        "radiologist_reviewer": current_user.get("full_name") or current_user.get("email") or req.reviewer_name,
        "override_diagnosis": req.override_diagnosis,
        "review_note": req.review_note or "",
        "reviewed_at": _utc_now(),
        "workflow_status": "overridden",
    }
    in_memory_store.update("imaging_results", {"imaging_result_id": imaging_result_id}, updates)
    row.update(updates)
    _append_imaging_audit_event(
        imaging_result_id,
        row.get("patient_id", ""),
        "diagnosis_overridden",
        actor=current_user,
        details={"override_diagnosis": req.override_diagnosis, "review_note": req.review_note or ""},
    )
    return {"status": "overridden", "result": row}


@router.post("/imaging/results/{imaging_result_id}/signoff")
async def signoff_imaging_diagnosis(
    imaging_result_id: str,
    req: ImagingSignoffRequest,
    current_user: dict = Depends(require_role("radiologist")),
):
    row = _find_imaging_result_or_404(imaging_result_id)
    final_dx = (
        (req.final_diagnosis or "").strip()
        or (row.get("override_diagnosis") or "").strip()
        or (row.get("predicted_diagnosis") or "").strip()
    )
    if not final_dx:
        raise HTTPException(status_code=400, detail="No diagnosis available to sign off")
    updates = {
        "signoff_by": current_user.get("full_name") or current_user.get("email") or req.signer_name,
        "signoff_note": req.signoff_note or "",
        "final_diagnosis": final_dx,
        "signed_off_at": _utc_now(),
        "final_sign_off": True,
        "workflow_status": "signed_off",
    }
    in_memory_store.update("imaging_results", {"imaging_result_id": imaging_result_id}, updates)
    row.update(updates)
    _append_imaging_audit_event(
        imaging_result_id,
        row.get("patient_id", ""),
        "final_signed_off",
        actor=current_user,
        details={"final_diagnosis": final_dx, "signoff_note": req.signoff_note or ""},
    )
    return {"status": "signed_off", "result": row}


@router.delete("/imaging/results/{imaging_result_id}")
async def delete_imaging_result(
    imaging_result_id: str,
    current_user: dict = Depends(require_role("super_admin", "admin", "radiologist")),
):
    row = _find_imaging_result_or_404(imaging_result_id)
    _append_imaging_audit_event(
        imaging_result_id,
        row.get("patient_id", ""),
        "result_deleted",
        actor=current_user,
        details={
            "workflow_status": row.get("workflow_status"),
            "modality": row.get("modality"),
            "filename": row.get("image_filename"),
        },
    )
    removed = in_memory_store.delete("imaging_results", {"imaging_result_id": imaging_result_id})
    in_memory_store.delete("imaging_audit_events", {"imaging_result_id": imaging_result_id})
    if removed == 0:
        raise HTTPException(status_code=404, detail=f"Imaging result not found: {imaging_result_id}")
    return {"status": "deleted", "imaging_result_id": imaging_result_id, "patient_id": row.get("patient_id")}


@router.get("/imaging/results/{patient_id}")
async def list_imaging_results(
    patient_id: str,
    limit: int = Query(default=50, ge=1, le=500),
    days: Optional[int] = Query(default=None, ge=1, le=3650),
    from_date: Optional[str] = Query(default=None),
    to_date: Optional[str] = Query(default=None),
    _: dict = Depends(require_role("super_admin", "admin", "doctor", "nurse", "radiologist", "it_admin", "analyst")),
):
    rows = in_memory_store.find("imaging_results", {"patient_id": patient_id})
    if days or from_date or to_date:
        rows = [r for r in rows if _is_in_window(r.get("performed_at"), days=days, from_date=from_date, to_date=to_date)]
    rows = sorted(rows, key=lambda r: r.get("performed_at", ""), reverse=True)
    return rows[:limit]


@router.get("/imaging/results/{imaging_result_id}/timeline")
async def imaging_result_timeline(
    imaging_result_id: str,
    _: dict = Depends(require_role("super_admin", "admin", "doctor", "nurse", "radiologist", "it_admin", "analyst")),
):
    row = _find_imaging_result_or_404(imaging_result_id)
    events = in_memory_store.find("imaging_audit_events", {"imaging_result_id": imaging_result_id})
    events = sorted(events, key=lambda e: e.get("created_at", ""))
    if not events:
        inferred = []
        if row.get("created_at"):
            inferred.append({
                "audit_event_id": f"inf_{imaging_result_id}_created",
                "imaging_result_id": imaging_result_id,
                "patient_id": row.get("patient_id"),
                "event_type": "result_created",
                "actor_name": None,
                "details": {"modality": row.get("modality")},
                "created_at": row.get("created_at"),
            })
        if row.get("reviewed_at"):
            inferred.append({
                "audit_event_id": f"inf_{imaging_result_id}_reviewed",
                "imaging_result_id": imaging_result_id,
                "patient_id": row.get("patient_id"),
                "event_type": "diagnosis_overridden",
                "actor_name": row.get("radiologist_reviewer"),
                "details": {"override_diagnosis": row.get("override_diagnosis")},
                "created_at": row.get("reviewed_at"),
            })
        if row.get("signed_off_at"):
            inferred.append({
                "audit_event_id": f"inf_{imaging_result_id}_signed",
                "imaging_result_id": imaging_result_id,
                "patient_id": row.get("patient_id"),
                "event_type": "final_signed_off",
                "actor_name": row.get("signoff_by"),
                "details": {"final_diagnosis": row.get("final_diagnosis")},
                "created_at": row.get("signed_off_at"),
            })
        events = inferred
    return {"imaging_result_id": imaging_result_id, "patient_id": row.get("patient_id"), "timeline": events}

