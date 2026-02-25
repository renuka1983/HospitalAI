import { useState } from "react";
import { Pencil } from "lucide-react";
import PageShell from "../components/PageShell";
import Card from "../components/Card";
import ModuleNote from "../components/ModuleNote";
import PatientSelector from "../components/PatientSelector";
import { monitoringAPI } from "../api/client";
import { useTimeFilter } from "../components/TimeFilterContext";

const initialForm = {
  patient_id: "",
  temperature: "",
  heart_rate: "",
  respiratory_rate: "",
  oxygen_saturation: "",
  systolic_bp: "",
  wbc: "",
  lactate: "",
  creatinine: "",
  potassium: "",
  baseline_creatinine: "",
};

export default function PatientMonitoring() {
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
        creatinine: form.creatinine ? Number(form.creatinine) : undefined,
        potassium: form.potassium ? Number(form.potassium) : undefined,
      },
      baseline_creatinine: form.baseline_creatinine ? Number(form.baseline_creatinine) : undefined,
    };
    monitoringAPI
      .check(payload, { days, from, to })
      .then((res) => setResult(res.data))
      .catch((err) => {
        setError(err.response?.data?.message || err.message || "Check failed");
      })
      .finally(() => setLoading(false));
  };

  const alerts = result?.alerts ?? result?.warnings ?? (result?.alert ? [result.alert] : []) ?? [];
  const newsScore = result?.news_score ?? result?.news ?? result?.score;

  return (
    <PageShell title="Patient Monitoring">
      <ModuleNote
        about="Real-time patient monitoring evaluates incoming vitals and labs against clinical thresholds to generate immediate alerts. It computes the NEWS2 (National Early Warning Score), screens for Sepsis (SIRS criteria + organ dysfunction), detects Acute Kidney Injury (AKI by KDIGO criteria), and flags critical electrolyte or vital sign abnormalities."
        dataSource="In production, vital signs stream from bedside monitors via HL7/FHIR interfaces and lab results arrive from the LIS. Baseline creatinine comes from the patient's historical lab record. For this demo, enter current readings manually."
        instructions="Enter a Patient ID. Fill in the current vitals: temperature (Celsius, normal ~36.5-37.5), heart rate (bpm, normal 60-100), respiratory rate (breaths/min, normal 12-20), SpO2 (%, normal 95-100), and systolic BP (mmHg, normal 90-140). Enter lab values: WBC (x10^9/L, normal 4-11), lactate (mmol/L, normal <2), creatinine (mg/dL, normal 0.6-1.2), potassium (mEq/L, normal 3.5-5.0). Enter the baseline creatinine if known. Click 'Monitor' to see the NEWS score and any triggered alerts with severity levels and recommended actions."
      />
      <PatientSelector
        onPatientLoaded={(data) => {
          if (data) {
            setForm({
              patient_id: data.patient_id ?? "",
              temperature: data.temperature ?? "",
              heart_rate: data.heart_rate ?? "",
              respiratory_rate: data.respiratory_rate ?? "",
              oxygen_saturation: data.oxygen_saturation ?? "",
              systolic_bp: data.systolic_bp ?? "",
              wbc: data.wbc ?? "",
              lactate: data.lactate ?? "",
              creatinine: data.creatinine ?? "",
              potassium: data.potassium ?? "",
              baseline_creatinine: data.baseline_creatinine ?? "",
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
        <Card title="Vitals & labs">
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
            <div className="grid grid-cols-2 gap-2">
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
            <div className="grid grid-cols-2 gap-2">
              {[
                { key: "wbc", label: "WBC" },
                { key: "lactate", label: "Lactate" },
                { key: "creatinine", label: "Creatinine" },
                { key: "potassium", label: "Potassium" },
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
              <label className="block text-sm font-medium text-gray-700 mb-1">Baseline creatinine</label>
              <input
                type="number"
                name="baseline_creatinine"
                value={form.baseline_creatinine}
                onChange={handleChange}
                step="any"
                readOnly={patientLocked}
                className={`w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`}
              />
            </div>
            <button
              type="submit"
              disabled={loading}
              className="w-full py-2.5 px-4 rounded-lg bg-blue-600 text-white font-medium text-sm hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {loading ? "Checking…" : "Monitor"}
            </button>
          </form>
        </Card>

        <div className="space-y-4">
          {typeof newsScore === "number" && (
            <Card title="NEWS Score">
              <div className="flex justify-center">
                <div
                  className="w-32 h-32 rounded-full border-4 flex items-center justify-center text-3xl font-bold"
                  style={{
                    borderColor:
                      newsScore >= 7
                        ? "#dc2626"
                        : newsScore >= 4
                          ? "#d97706"
                          : "#059669",
                    color:
                      newsScore >= 7
                        ? "#dc2626"
                        : newsScore >= 4
                          ? "#b45309"
                          : "#047857",
                    backgroundColor:
                      newsScore >= 7
                        ? "#fef2f2"
                        : newsScore >= 4
                          ? "#fffbeb"
                          : "#ecfdf5",
                  }}
                >
                  {newsScore}
                </div>
              </div>
              <p className="text-center text-sm text-gray-500 mt-3">
                {newsScore >= 7 ? "High risk – escalate" : newsScore >= 4 ? "Medium – increase frequency" : "Low risk"}
              </p>
            </Card>
          )}

          <Card title="Alerts">
            {error && (
              <div className="p-4 rounded-lg bg-red-50 border border-red-200 text-red-700 text-sm">
                {error}
              </div>
            )}
            {alerts.length > 0 && (
              <div className="space-y-3">
                {alerts.map((alert, i) => {
                  const severity = (alert.severity ?? alert.level ?? "YELLOW").toUpperCase();
                  const isRed = severity === "RED" || severity === "CRITICAL";
                  const isYellow = severity === "YELLOW" || severity === "WARNING";
                  return (
                    <div
                      key={i}
                      className={`p-4 rounded-xl border ${
                        isRed
                          ? "bg-red-50 border-red-200"
                          : isYellow
                            ? "bg-amber-50 border-amber-200"
                            : "bg-gray-50 border-gray-200"
                      }`}
                    >
                      <div className="font-medium text-sm text-gray-800 mb-1">
                        {alert.alert_type ?? alert.type ?? "Alert"}
                      </div>
                      <p className="text-sm text-gray-700 mb-2">
                        {alert.message ?? alert.description ?? alert.text}
                      </p>
                      {alert.recommended_actions && (
                        <ul className="list-disc list-inside text-xs text-gray-600 space-y-0.5">
                          {(Array.isArray(alert.recommended_actions)
                            ? alert.recommended_actions
                            : [alert.recommended_actions]
                          ).map((action, j) => (
                            <li key={j}>{typeof action === "string" ? action : action.action}</li>
                          ))}
                        </ul>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
            {result && alerts.length === 0 && typeof newsScore !== "number" && (
              <pre className="text-xs text-gray-600 bg-gray-50 p-3 rounded-lg overflow-auto">
                {JSON.stringify(result, null, 2)}
              </pre>
            )}
            {!result && !error && (
              <p className="text-sm text-gray-500">Run Monitor to see alerts and NEWS score.</p>
            )}
          </Card>
        </div>
      </div>
    </PageShell>
  );
}
