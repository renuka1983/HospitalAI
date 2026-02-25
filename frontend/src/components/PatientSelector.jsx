import { useState, useEffect, useCallback } from "react";
import { patientsAPI } from "../api/client";
import { User, CalendarClock, AlertTriangle, Pencil, Lock } from "lucide-react";

const TIER_COLORS = {
  CRITICAL: "bg-red-100 text-red-700 border-red-200",
  HIGH: "bg-orange-100 text-orange-700 border-orange-200",
  MODERATE: "bg-yellow-100 text-yellow-700 border-yellow-200",
  LOW: "bg-green-100 text-green-700 border-green-200",
};

export default function PatientSelector({ onPatientLoaded, fieldKeys }) {
  const [patients, setPatients] = useState([]);
  const [selectedId, setSelectedId] = useState("");
  const [patientData, setPatientData] = useState(null);
  const [recordDate, setRecordDate] = useState("");
  const [loading, setLoading] = useState(false);
  const [editable, setEditable] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    patientsAPI
      .list()
      .then((res) => setPatients(res.data || []))
      .catch(() => setPatients([]));
  }, []);

  const handleSelect = useCallback(
    (id) => {
      setSelectedId(id);
      setEditable(false);
      if (!id) {
        setPatientData(null);
        setRecordDate("");
        onPatientLoaded(null);
        return;
      }
      setLoading(true);
      setError("");
      patientsAPI
        .get(id)
        .then((res) => {
          const data = res.data;
          setPatientData(data);
          setRecordDate(data.record_date || "");
          onPatientLoaded(data);
        })
        .catch((err) => {
          setError(err.response?.data?.detail || "Failed to load patient data");
          setPatientData(null);
          onPatientLoaded(null);
        })
        .finally(() => setLoading(false));
    },
    [onPatientLoaded],
  );

  const selectedPatient = patients.find((p) => p.patient_id === selectedId);

  return (
    <div className="mb-6 rounded-xl border border-indigo-200 bg-gradient-to-r from-indigo-50 to-blue-50 p-5">
      <div className="flex flex-wrap items-center gap-4 mb-3">
        <div className="flex items-center gap-2">
          <User size={18} className="text-indigo-600" />
          <span className="text-sm font-semibold text-indigo-900">
            Select Patient
          </span>
        </div>
        <select
          value={selectedId}
          onChange={(e) => handleSelect(e.target.value)}
          className="px-3 py-2 rounded-lg border border-indigo-300 bg-white text-sm min-w-[280px] focus:ring-2 focus:ring-indigo-400 focus:border-indigo-400"
        >
          <option value="">-- Choose a patient --</option>
          {patients.map((p) => (
            <option key={p.patient_id} value={p.patient_id}>
              {p.label}
            </option>
          ))}
        </select>

        {loading && (
          <div className="w-5 h-5 border-2 border-indigo-500 border-t-transparent rounded-full animate-spin" />
        )}

        {patientData && (
          <button
            type="button"
            onClick={() => setEditable(!editable)}
            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
              editable
                ? "bg-indigo-600 text-white hover:bg-indigo-700"
                : "bg-white border border-indigo-300 text-indigo-700 hover:bg-indigo-50"
            }`}
          >
            {editable ? (
              <>
                <Pencil size={12} /> Editing enabled
              </>
            ) : (
              <>
                <Lock size={12} /> Enable editing
              </>
            )}
          </button>
        )}
      </div>

      {error && (
        <div className="rounded-lg bg-red-50 border border-red-200 px-4 py-2 text-sm text-red-700 mb-3">
          {error}
        </div>
      )}

      {selectedPatient && patientData && (
        <div className="flex flex-wrap items-center gap-3 text-sm">
          <span className="text-gray-700">
            <strong>{patientData.first_name} {patientData.last_name}</strong>
            {" "}
            <span className="text-gray-500">
              ({patientData.gender}, {patientData.age}y)
            </span>
          </span>
          <span className="text-gray-400">|</span>
          <span className="text-gray-600">DOB: {patientData.dob}</span>
          {patientData.risk_tier && (
            <>
              <span className="text-gray-400">|</span>
              <span
                className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium border ${
                  TIER_COLORS[patientData.risk_tier] || "bg-gray-100 text-gray-700 border-gray-200"
                }`}
              >
                <AlertTriangle size={11} />
                {patientData.risk_tier}
              </span>
            </>
          )}
          <span className="text-gray-400">|</span>
          <span className="inline-flex items-center gap-1 text-gray-500 text-xs">
            <CalendarClock size={12} />
            Record:{" "}
            {recordDate
              ? new Date(recordDate).toLocaleString()
              : "N/A"}
          </span>
          {!editable && (
            <span className="text-xs text-indigo-600 italic">
              Fields pre-filled and locked. Click &quot;Enable editing&quot; to modify.
            </span>
          )}
        </div>
      )}
    </div>
  );
}
