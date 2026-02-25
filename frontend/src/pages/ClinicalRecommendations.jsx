import { useState } from "react";
import { Pencil } from "lucide-react";
import PageShell from "../components/PageShell";
import Card from "../components/Card";
import AlertBadge from "../components/AlertBadge";
import ModuleNote from "../components/ModuleNote";
import PatientSelector from "../components/PatientSelector";
import { recommendationsAPI } from "../api/client";
import { useTimeFilter } from "../components/TimeFilterContext";

const initialForm = {
  patient_id: "",
  diagnoses: "",
  temperature: "",
  heart_rate: "",
  respiratory_rate: "",
  wbc: "",
  hba1c: "",
  medications: "",
  last_hba1c_days: "",
};

function urgencyToSeverity(u) {
  const s = String(u).toLowerCase();
  if (["high", "urgent", "red", "critical"].includes(s)) return "RED";
  if (["medium", "yellow", "moderate"].includes(s)) return "YELLOW";
  return "GREEN";
}

export default function ClinicalRecommendations() {
  const { days, from, to } = useTimeFilter();
  const [form, setForm] = useState(initialForm);
  const [patientLocked, setPatientLocked] = useState(false);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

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
      diagnoses: form.diagnoses
        ? form.diagnoses.split(",").map((s) => s.trim()).filter(Boolean)
        : undefined,
      vitals: {
        temperature: form.temperature ? Number(form.temperature) : undefined,
        heart_rate: form.heart_rate ? Number(form.heart_rate) : undefined,
        respiratory_rate: form.respiratory_rate ? Number(form.respiratory_rate) : undefined,
      },
      labs: {
        wbc: form.wbc ? Number(form.wbc) : undefined,
        hba1c: form.hba1c ? Number(form.hba1c) : undefined,
      },
      medications: form.medications
        ? form.medications.split(",").map((s) => s.trim()).filter(Boolean)
        : undefined,
      last_hba1c_days: form.last_hba1c_days ? Number(form.last_hba1c_days) : undefined,
    };
    recommendationsAPI
      .generate(payload, { days, from, to })
      .then((res) => setResult(res.data))
      .catch((err) => {
        setError(err.response?.data?.message || err.message || "Generate failed");
      })
      .finally(() => setLoading(false));
  };

  const recommendations = Array.isArray(result?.recommendations)
  ? result.recommendations
  : Array.isArray(result) ? result : [];

  return (
    <PageShell title="Clinical Recommendations">
      <ModuleNote
        about="The Clinical Decision Support (CDS) engine generates evidence-based, next-best-action recommendations for a patient. It evaluates current diagnoses, vitals, lab results, and medications to surface actionable alerts -- from sepsis protocol activation to overdue screening reminders -- each with urgency level, rationale, and evidence grading."
        dataSource="Patient diagnoses come from the problem list in the EHR, vitals from bedside monitors or nursing flowsheets, lab values from the LIS, and the current medication list from the pharmacy system. For this demo, enter values manually."
        instructions="Enter a Patient ID. List diagnoses separated by commas (e.g. 'Type 2 DM, Hypertension'). Fill in available vitals (temperature in Celsius, heart rate, respiratory rate) and labs (WBC, HbA1c). List current medications separated by commas. Optionally enter days since the last HbA1c test. Click 'Generate' to receive prioritised recommendations with urgency badges, rationale, and action checklists."
      />
      <PatientSelector
        onPatientLoaded={(data) => {
          if (data) {
            setForm((prev) => ({
              ...prev,
              patient_id: data.patient_id ?? "",
              diagnoses: data.diagnoses ?? "",
              temperature: data.temperature ?? "",
              heart_rate: data.heart_rate ?? "",
              respiratory_rate: data.respiratory_rate ?? "",
              wbc: data.wbc ?? "",
              hba1c: data.hba1c ?? "",
              medications: data.medications ?? "",
              last_hba1c_days: "",
            }));
            setPatientLocked(true);
            setResult(null);
            setError("");
          } else {
            setPatientLocked(false);
          }
        }}
      />
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card title="Inputs">
          <form onSubmit={handleSubmit} className="space-y-4">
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
              <label className="block text-sm font-medium text-gray-700 mb-1">Diagnoses (comma-separated)</label>
              <input
                type="text"
                name="diagnoses"
                value={form.diagnoses}
                onChange={handleChange}
                readOnly={patientLocked}
                className={`w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`}
                placeholder="e.g. Type 2 DM, Hypertension"
              />
            </div>
            <div className="grid grid-cols-3 gap-2">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Temp (°C)</label>
                <input
                  type="number"
                  name="temperature"
                  value={form.temperature}
                  onChange={handleChange}
                  step="any"
                  readOnly={patientLocked}
                  className={`w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`}
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Heart rate</label>
                <input
                  type="number"
                  name="heart_rate"
                  value={form.heart_rate}
                  onChange={handleChange}
                  readOnly={patientLocked}
                  className={`w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`}
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Resp. rate</label>
                <input
                  type="number"
                  name="respiratory_rate"
                  value={form.respiratory_rate}
                  onChange={handleChange}
                  readOnly={patientLocked}
                  className={`w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`}
                />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">WBC</label>
                <input
                  type="number"
                  name="wbc"
                  value={form.wbc}
                  onChange={handleChange}
                  step="any"
                  readOnly={patientLocked}
                  className={`w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`}
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">HbA1c</label>
                <input
                  type="number"
                  name="hba1c"
                  value={form.hba1c}
                  onChange={handleChange}
                  step="any"
                  readOnly={patientLocked}
                  className={`w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`}
                />
              </div>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Medications (comma-separated)</label>
              <input
                type="text"
                name="medications"
                value={form.medications}
                onChange={handleChange}
                readOnly={patientLocked}
                className={`w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`}
                placeholder="e.g. Metformin, Lisinopril"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Days since last HbA1c</label>
              <input
                type="number"
                name="last_hba1c_days"
                value={form.last_hba1c_days}
                onChange={handleChange}
                min="0"
                className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
              />
            </div>
            <button
              type="submit"
              disabled={loading}
              className="w-full py-2.5 px-4 rounded-lg bg-blue-600 text-white font-medium text-sm hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {loading ? "Generating…" : "Generate"}
            </button>
          </form>
        </Card>

        <div className="space-y-4">
          <Card title="Recommendations">
            {error && (
              <div className="p-4 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm">
                {error}
              </div>
            )}
            {Array.isArray(recommendations) && recommendations.length > 0 && (
              <div className="space-y-4">
                {recommendations.map((rec, i) => (
                  <div
                    key={i}
                    className="p-4 rounded-xl border border-gray-200 bg-gray-50/50 space-y-3"
                  >
                    <div className="flex items-center gap-2 flex-wrap">
                      <AlertBadge severity={urgencyToSeverity(rec.urgency ?? rec.priority)}>
                        {rec.urgency ?? rec.priority ?? "Normal"}
                      </AlertBadge>
                      {rec.evidence_level && (
                        <span className="text-xs text-gray-500">Evidence: {rec.evidence_level}</span>
                      )}
                    </div>
                    {(rec.description || rec.title || rec.recommendation) && (
                      <p className="text-sm text-gray-700">
                        {rec.description ?? rec.title ?? rec.recommendation}
                      </p>
                    )}
                    {rec.rationale && (
                      <p className="text-xs text-gray-600 italic">{rec.rationale}</p>
                    )}
                    {rec.action_items && rec.action_items.length > 0 && (
                      <ul className="list-none space-y-1">
                        {rec.action_items.map((item, j) => (
                          <li key={j} className="flex items-start gap-2 text-sm text-gray-700">
                            <span className="text-gray-400 mt-0.5">☐</span>
                            <span>{typeof item === "string" ? item : item.text ?? item.action}</span>
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                ))}
              </div>
            )}
            {result && recommendations.length === 0 && (
              <pre className="text-xs text-gray-600 bg-gray-50 p-3 rounded-lg overflow-auto">
                {JSON.stringify(result, null, 2)}
              </pre>
            )}
            {!result && !error && (
              <p className="text-sm text-gray-500">Generate recommendations to see results.</p>
            )}
          </Card>
        </div>
      </div>
    </PageShell>
  );
}
