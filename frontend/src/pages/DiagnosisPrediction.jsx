import { useState } from "react";
import { Pencil } from "lucide-react";
import PageShell from "../components/PageShell";
import Card from "../components/Card";
import AlertBadge from "../components/AlertBadge";
import ModuleNote from "../components/ModuleNote";
import PatientSelector from "../components/PatientSelector";
import { diagnosisAPI } from "../api/client";
import { useTimeFilter } from "../components/TimeFilterContext";

const SYMPTOM_OPTIONS = [
  "fever",
  "cough",
  "dyspnea",
  "chest_pain",
  "nausea",
  "headache",
  "edema",
  "weakness",
];

const initialForm = {
  patient_id: "",
  symptoms: [],
  temperature: "",
  heart_rate: "",
  respiratory_rate: "",
  oxygen_saturation: "",
  systolic_bp: "",
  wbc: "",
  lactate: "",
  troponin: "",
  creatinine: "",
  age: "",
};

export default function DiagnosisPrediction() {
  const { days, from, to } = useTimeFilter();
  const [form, setForm] = useState(initialForm);
  const [patientLocked, setPatientLocked] = useState(false);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  const toggleSymptom = (s) => {
    setForm((prev) => ({
      ...prev,
      symptoms: prev.symptoms.includes(s)
        ? prev.symptoms.filter((x) => x !== s)
        : [...prev.symptoms, s],
    }));
  };

  const handleChange = (e) => {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: value }));
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    setError(null);
    setResult(null);
    setLoading(true);
    const payload = {
      patient_id: form.patient_id || undefined,
      symptoms: form.symptoms,
      vitals: {
        temperature: form.temperature ? Number(form.temperature) : undefined,
        heart_rate: form.heart_rate ? Number(form.heart_rate) : undefined,
        respiratory_rate: form.respiratory_rate ? Number(form.respiratory_rate) : undefined,
        oxygen_saturation: form.oxygen_saturation ? Number(form.oxygen_saturation) : undefined,
        systolic_bp: form.systolic_bp ? Number(form.systolic_bp) : undefined,
      },
      labs: {
        wbc: form.wbc ? Number(form.wbc) : undefined,
        lactate: form.lactate ? Number(form.lactate) : undefined,
        troponin: form.troponin ? Number(form.troponin) : undefined,
        creatinine: form.creatinine ? Number(form.creatinine) : undefined,
      },
      age: form.age ? Number(form.age) : undefined,
    };
    diagnosisAPI
      .predict(payload, { days, from, to })
      .then((res) => {
        setResult(res.data);
      })
      .catch((err) => {
        setError(err.response?.data?.message || err.message || "Prediction failed");
      })
      .finally(() => setLoading(false));
  };

  return (
    <PageShell title="Diagnosis Prediction">
      <ModuleNote
        about="This module predicts likely ICD-10 diagnoses based on the patient's presenting symptoms, vital signs, and laboratory results. It uses rule-based clinical logic to score conditions such as Sepsis, Pneumonia, COPD, UTI, Heart Failure, and ACS, returning confidence scores and recommended follow-up tests."
        dataSource="In production, data feeds from the EHR (Electronic Health Record) -- vital signs from bedside monitors, lab results from the LIS (Laboratory Information System), and symptom documentation from nursing assessments. For this demo, enter values manually."
        instructions="Enter a Patient ID (any text identifier). Select one or more symptoms using the checkboxes. Fill in the vital signs (temperature in Celsius, heart rate in bpm, respiratory rate in breaths/min, SpO2 as %, systolic BP in mmHg) and lab values (WBC in x10^9/L, lactate in mmol/L, troponin in ng/mL, creatinine in mg/dL). Enter the patient's age, then click 'Predict'. Results appear on the right showing ranked diagnoses with confidence bars, recommended tests, and overall risk level."
      />
      <PatientSelector
        onPatientLoaded={(data) => {
          if (data) {
            setForm({
              patient_id: data.patient_id,
              symptoms: data.symptoms ? data.symptoms.split(",").map((s) => s.trim()) : [],
              temperature: data.temperature ?? "",
              heart_rate: data.heart_rate ?? "",
              respiratory_rate: data.respiratory_rate ?? "",
              oxygen_saturation: data.oxygen_saturation ?? "",
              systolic_bp: data.systolic_bp ?? "",
              wbc: data.wbc ?? "",
              lactate: data.lactate ?? "",
              troponin: data.troponin ?? "",
              creatinine: data.creatinine ?? "",
              age: data.age ?? "",
            });
            setPatientLocked(true);
            setResult(null);
            setError("");
          } else {
            setPatientLocked(false);
          }
        }}
      />
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card title="Patient & inputs">
          <form onSubmit={handleSubmit} className="space-y-5">
            {patientLocked && (
              <button
                type="button"
                onClick={() => setPatientLocked(false)}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-white border border-indigo-300 text-indigo-700 hover:bg-indigo-50"
              >
                <Pencil size={12} /> Edit patient data
              </button>
            )}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Patient ID</label>
              <input
                type="text"
                name="patient_id"
                value={form.patient_id}
                onChange={handleChange}
                readOnly={patientLocked}
                className={`w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`}
                placeholder="e.g. P001"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Symptoms</label>
              <div className={`flex flex-wrap gap-2${patientLocked ? " opacity-75 pointer-events-none" : ""}`}>
                {SYMPTOM_OPTIONS.map((s) => (
                  <label key={s} className="inline-flex items-center gap-1.5 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={form.symptoms.includes(s)}
                      onChange={() => toggleSymptom(s)}
                      disabled={patientLocked}
                      className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                    />
                    <span className="text-sm text-gray-700">{s.replace("_", " ")}</span>
                  </label>
                ))}
              </div>
            </div>
            <div className="grid grid-cols-2 gap-3">
              {[
                { key: "temperature", label: "Temp (°C)" },
                { key: "heart_rate", label: "Heart rate" },
                { key: "respiratory_rate", label: "Resp. rate" },
                { key: "oxygen_saturation", label: "SpO₂ (%)" },
                { key: "systolic_bp", label: "Systolic BP" },
              ].map(({ key, label }) => (
                <div key={key}>
                  <label className="block text-sm font-medium text-gray-700 mb-1">{label}</label>
                  <input
                    type="number"
                    name={key}
                    value={form[key]}
                    onChange={handleChange}
                    step="any"
                    readOnly={patientLocked}
                    className={`w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`}
                  />
                </div>
              ))}
            </div>
            <div className="grid grid-cols-2 gap-3">
              {[
                { key: "wbc", label: "WBC" },
                { key: "lactate", label: "Lactate" },
                { key: "troponin", label: "Troponin" },
                { key: "creatinine", label: "Creatinine" },
              ].map(({ key, label }) => (
                <div key={key}>
                  <label className="block text-sm font-medium text-gray-700 mb-1">{label}</label>
                  <input
                    type="number"
                    name={key}
                    value={form[key]}
                    onChange={handleChange}
                    step="any"
                    readOnly={patientLocked}
                    className={`w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`}
                  />
                </div>
              ))}
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Age</label>
              <input
                type="number"
                name="age"
                value={form.age}
                onChange={handleChange}
                min="0"
                readOnly={patientLocked}
                className={`w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`}
              />
            </div>
            <button
              type="submit"
              disabled={loading}
              className="w-full py-2.5 px-4 rounded-lg bg-blue-600 text-white font-medium text-sm hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {loading ? "Predicting…" : "Predict"}
            </button>
          </form>
        </Card>

        <Card title="Results">
          {error && (
            <div className="p-4 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm">
              {error}
            </div>
          )}
          {result && !error && (
            <div className="space-y-4">
              {result.predicted_diagnoses && result.predicted_diagnoses.length > 0 && (
                <div>
                  <h4 className="text-sm font-semibold text-gray-800 mb-2">Predicted diagnoses</h4>
                  <ul className="space-y-2">
                    {(result.predicted_diagnoses || []).map((d, i) => (
                      <li key={i} className="flex items-center gap-3">
                        <span className="text-sm text-gray-700 flex-1">{d.name || d.diagnosis || d}</span>
                        <div className="w-24 h-2 rounded-full bg-gray-200 overflow-hidden">
                          <div
                            className="h-full rounded-full bg-blue-500"
                            style={{
                              width: `${Math.min(100, (d.confidence ?? d.score ?? 0) * 100)}%`,
                            }}
                          />
                        </div>
                        <span className="text-xs text-gray-500 w-10">
                          {Math.round((d.confidence ?? d.score ?? 0) * 100)}%
                        </span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              {result.recommended_tests && result.recommended_tests.length > 0 && (
                <div>
                  <h4 className="text-sm font-semibold text-gray-800 mb-2">Recommended tests</h4>
                  <div className="flex flex-wrap gap-2">
                    {result.recommended_tests.map((t, i) => (
                      <span
                        key={i}
                        className="px-2.5 py-1 rounded-full text-xs font-medium bg-slate-100 text-slate-700 border border-slate-200"
                      >
                        {typeof t === "string" ? t : t.name || t.test}
                      </span>
                    ))}
                  </div>
                </div>
              )}
              {result.risk_level != null && (
                <div>
                  <h4 className="text-sm font-semibold text-gray-800 mb-1">Risk level</h4>
                  <AlertBadge
                    severity={
                      ["low", "green"].includes(String(result.risk_level).toLowerCase())
                        ? "GREEN"
                        : ["medium", "yellow", "moderate"].includes(String(result.risk_level).toLowerCase())
                          ? "YELLOW"
                          : "RED"
                    }
                  >
                    {result.risk_level}
                  </AlertBadge>
                </div>
              )}
              {result.diagnoses && result.diagnoses.length > 0 && !result.predicted_diagnoses && (
                <div>
                  <h4 className="text-sm font-semibold text-gray-800 mb-2">Diagnoses</h4>
                  <ul className="space-y-2">
                    {result.diagnoses.map((d, i) => (
                      <li key={i} className="flex items-center gap-3">
                        <span className="text-sm text-gray-700 flex-1">{d.name || d}</span>
                        {d.confidence != null && (
                          <>
                            <div className="w-24 h-2 rounded-full bg-gray-200 overflow-hidden">
                              <div
                                className="h-full rounded-full bg-blue-500"
                                style={{ width: `${Math.min(100, d.confidence * 100)}%` }}
                              />
                            </div>
                            <span className="text-xs text-gray-500 w-10">
                              {Math.round(d.confidence * 100)}%
                            </span>
                          </>
                        )}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              {result && !result.predicted_diagnoses && !result.diagnoses && !result.recommended_tests && result.risk_level == null && (
                <pre className="text-xs text-gray-600 bg-gray-50 p-3 rounded-lg overflow-auto">
                  {JSON.stringify(result, null, 2)}
                </pre>
              )}
            </div>
          )}
          {!result && !error && (
            <p className="text-sm text-gray-500">Submit the form to see prediction results.</p>
          )}
        </Card>
      </div>
    </PageShell>
  );
}
