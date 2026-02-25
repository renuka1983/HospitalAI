"""
Module 14 – Data Integration & Interoperability
HL7 parsing, data quality monitoring, master patient index.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)


@dataclass
class HL7ParsedMessage:
    message_type: str
    event_type: str
    patient_id: str
    parsed_data: Dict[str, Any] = field(default_factory=dict)
    raw_segments: List[str] = field(default_factory=list)
    received_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class DataQualityReport:
    source: str
    total_records: int
    valid_records: int
    issues: List[Dict[str, Any]] = field(default_factory=list)

    @property
    def completeness(self) -> float:
        return round(self.valid_records / self.total_records * 100, 1) if self.total_records else 0

    @property
    def accuracy(self) -> float:
        error_count = sum(1 for i in self.issues if i.get("severity") == "error")
        return round((1 - error_count / self.total_records) * 100, 1) if self.total_records else 100


@dataclass
class PatientIdentity:
    patient_id: str
    mrn: str
    first_name: str
    last_name: str
    dob: str
    gender: str
    ssn_last4: Optional[str] = None
    source_system: str = "EHR"
    confidence: float = 1.0


class DataIntegrationEngine:
    """HL7 parsing, MPI management, and data quality monitoring."""

    def __init__(self):
        self._mpi: Dict[str, PatientIdentity] = {}
        self._quality_reports: List[DataQualityReport] = []

    # ------------------------------------------------------------------
    # HL7 v2 message parsing
    # ------------------------------------------------------------------

    @staticmethod
    def parse_hl7_message(raw: str) -> HL7ParsedMessage:
        segments = [s.strip() for s in raw.strip().split("\n") if s.strip()]
        parsed: Dict[str, Any] = {}
        msg_type = event_type = patient_id = ""

        for seg in segments:
            fields = seg.split("|")
            seg_id = fields[0] if fields else ""

            if seg_id == "MSH" and len(fields) > 9:
                msg_info = fields[8].split("^") if len(fields) > 8 else []
                msg_type = msg_info[0] if msg_info else ""
                event_type = msg_info[1] if len(msg_info) > 1 else ""
                parsed["sending_facility"] = fields[3] if len(fields) > 3 else ""
                parsed["message_datetime"] = fields[6] if len(fields) > 6 else ""

            elif seg_id == "PID" and len(fields) > 5:
                patient_id = fields[3].split("^")[0] if len(fields) > 3 else ""
                name_parts = fields[5].split("^") if len(fields) > 5 else []
                parsed["patient"] = {
                    "id": patient_id,
                    "last_name": name_parts[0] if name_parts else "",
                    "first_name": name_parts[1] if len(name_parts) > 1 else "",
                    "dob": fields[7] if len(fields) > 7 else "",
                    "gender": fields[8] if len(fields) > 8 else "",
                }

            elif seg_id == "PV1" and len(fields) > 3:
                parsed["visit"] = {
                    "patient_class": fields[2] if len(fields) > 2 else "",
                    "attending_doctor": fields[7].split("^")[0] if len(fields) > 7 else "",
                    "admit_date": fields[44] if len(fields) > 44 else "",
                }

            elif seg_id == "DG1" and len(fields) > 3:
                diag_code = fields[3].split("^")[0] if len(fields) > 3 else ""
                diag_desc = fields[3].split("^")[1] if len(fields) > 3 and "^" in fields[3] else ""
                parsed.setdefault("diagnoses", []).append({
                    "code": diag_code, "description": diag_desc,
                })

            elif seg_id == "OBX" and len(fields) > 5:
                obs_id = fields[3].split("^")[0] if len(fields) > 3 else ""
                parsed.setdefault("observations", []).append({
                    "observation_id": obs_id,
                    "value": fields[5] if len(fields) > 5 else "",
                    "units": fields[6] if len(fields) > 6 else "",
                    "status": fields[11] if len(fields) > 11 else "",
                })

        return HL7ParsedMessage(
            message_type=msg_type,
            event_type=event_type,
            patient_id=patient_id,
            parsed_data=parsed,
            raw_segments=segments,
        )

    # ------------------------------------------------------------------
    # Master Patient Index
    # ------------------------------------------------------------------

    def add_to_mpi(self, identity: PatientIdentity) -> Tuple[str, bool]:
        """Returns (matched_id, is_duplicate)."""
        match = self._find_duplicate(identity)
        if match:
            logger.info("Duplicate detected: %s matches existing %s", identity.patient_id, match)
            return match, True
        self._mpi[identity.patient_id] = identity
        return identity.patient_id, False

    def search_mpi(self, last_name: str, dob: str) -> List[PatientIdentity]:
        return [
            p for p in self._mpi.values()
            if p.last_name.lower() == last_name.lower() and p.dob == dob
        ]

    def _find_duplicate(self, identity: PatientIdentity) -> Optional[str]:
        for pid, existing in self._mpi.items():
            if (
                existing.last_name.lower() == identity.last_name.lower()
                and existing.first_name.lower() == identity.first_name.lower()
                and existing.dob == identity.dob
                and existing.gender == identity.gender
            ):
                return pid
            if identity.ssn_last4 and existing.ssn_last4 == identity.ssn_last4 and existing.dob == identity.dob:
                return pid
        return None

    # ------------------------------------------------------------------
    # Data quality monitoring
    # ------------------------------------------------------------------

    @staticmethod
    def assess_data_quality(
        source: str,
        records: List[Dict[str, Any]],
        required_fields: List[str],
    ) -> DataQualityReport:
        issues: List[Dict[str, Any]] = []
        valid = 0

        for idx, record in enumerate(records):
            missing = [f for f in required_fields if not record.get(f)]
            if missing:
                issues.append({
                    "record_index": idx,
                    "severity": "warning" if len(missing) < len(required_fields) / 2 else "error",
                    "missing_fields": missing,
                })
            else:
                valid += 1

            for key, val in record.items():
                if isinstance(val, str) and val.strip() == "":
                    issues.append({
                        "record_index": idx,
                        "severity": "warning",
                        "issue": f"Empty string value for field '{key}'",
                    })

        return DataQualityReport(
            source=source,
            total_records=len(records),
            valid_records=valid,
            issues=issues,
        )

    def run_quality_check(self, source: str, records: List[Dict], required_fields: List[str]) -> DataQualityReport:
        report = self.assess_data_quality(source, records, required_fields)
        self._quality_reports.append(report)
        return report

    def quality_summary(self) -> Dict[str, Any]:
        if not self._quality_reports:
            return {"total_sources": 0}
        return {
            "total_sources": len(self._quality_reports),
            "reports": [
                {
                    "source": r.source,
                    "total": r.total_records,
                    "valid": r.valid_records,
                    "completeness": r.completeness,
                    "accuracy": r.accuracy,
                    "issue_count": len(r.issues),
                }
                for r in self._quality_reports
            ],
        }
