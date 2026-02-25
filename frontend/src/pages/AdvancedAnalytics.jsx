import { useState } from "react";
import { Pencil } from "lucide-react";
import PageShell from "../components/PageShell";
import Card from "../components/Card";
import AlertBadge from "../components/AlertBadge";
import ModuleNote from "../components/ModuleNote";
import PatientSelector from "../components/PatientSelector";
import { analyticsAPI } from "../api/client";
import { mlAPI } from "../api/client";
import { useTimeFilter } from "../components/TimeFilterContext";

const TABS = ["Readmission Risk", "LOS Prediction", "Bed Fall Prediction", "Clinical NLP"];

export default function AdvancedAnalytics() {
  const { days, from, to } = useTimeFilter();
  const [tab, setTab] = useState(0);
  const [patientLocked, setPatientLocked] = useState(false);

  const [rForm, setR] = useState({ patient_id: "", age: "", chronic_conditions: "", prior_admissions_12m: "", los: "", discharge_disposition: "home", has_follow_up: true });
  const [rResult, setRResult] = useState(null);

  const [lForm, setL] = useState({ patient_id: "", drg: "", age: "", comorbidity_count: "", admission_source: "ED" });
  const [lResult, setLResult] = useState(null);

  const [nlpText, setNlpText] = useState("Patient presents with fever, cough, and dyspnea. Currently on metformin and lisinopril. History of diabetes and hypertension. Started on heparin for DVT prophylaxis.");
  const [nlpResult, setNlpResult] = useState(null);
  const [fallResult, setFallResult] = useState(null);

  const handleReadm = async () => {
    try {
      const { data } = await analyticsAPI.predictReadmission({ ...rForm, age: +rForm.age, chronic_conditions: +rForm.chronic_conditions, prior_admissions_12m: +rForm.prior_admissions_12m, los: +rForm.los }, { days, from, to });
      setRResult(data);
    } catch (e) { console.error(e); }
  };

  const handleLOS = async () => {
    try {
      const { data } = await analyticsAPI.predictLOS({ ...lForm, age: +lForm.age, comorbidity_count: +lForm.comorbidity_count }, { days, from, to });
      setLResult(data);
    } catch (e) { console.error(e); }
  };

  const handleNLP = async () => {
    try {
      const { data } = await analyticsAPI.extractEntities({ text: nlpText }, { days, from, to });
      setNlpResult(data);
    } catch (e) { console.error(e); }
  };

  const locked = patientLocked;
  const lockCls = locked ? " bg-gray-100 cursor-not-allowed" : "";

  return (
    <PageShell title="Advanced Analytics">
      <ModuleNote
        about="Advanced Analytics provides three predictive and analytical tools: Readmission Risk predicts the 30-day readmission probability using patient demographics, chronic conditions, and discharge factors. LOS Prediction estimates expected length of stay based on DRG, age, and comorbidities. Clinical NLP extracts structured medical entities (symptoms, medications, conditions) from free-text clinical notes."
        dataSource="Readmission and LOS models use structured data from the EHR: patient demographics, admission history, DRG codes, and discharge disposition. The NLP engine processes unstructured clinical text from physician notes, discharge summaries, or nursing assessments."
        instructions="Use the tabs to switch between tools. Readmission Risk: enter Patient ID, age, number of chronic conditions, prior admissions in last 12 months, length of stay, discharge disposition, and follow-up status; click 'Predict'. LOS Prediction: enter Patient ID, DRG code, age, comorbidity count, and admission source; click 'Predict LOS'. Clinical NLP: paste or type a clinical note into the text area; click 'Extract Entities' to see identified symptoms, medications, and conditions as colour-coded chips."
      />
      <PatientSelector
        onPatientLoaded={(data) => {
          if (data) {
            setR({
              patient_id: data.patient_id,
              age: data.age ?? "",
              chronic_conditions: data.chronic_conditions ?? "",
              prior_admissions_12m: data.prior_admissions_12m ?? "",
              los: data.los ?? "",
              discharge_disposition: data.discharge_disposition || "home",
              has_follow_up: data.has_follow_up ?? true,
            });
            setL({
              patient_id: data.patient_id,
              drg: data.drg ?? "",
              age: data.age ?? "",
              comorbidity_count: data.chronic_conditions ?? "",
              admission_source: "ED",
            });
            setPatientLocked(true);
            setRResult(null);
            setLResult(null);
            setFallResult(null);
          } else {
            setPatientLocked(false);
          }
        }}
      />
      <div className="flex gap-2 mb-6">
        {TABS.map((t, i) => (
          <button key={t} onClick={() => setTab(i)} className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${tab === i ? "bg-blue-600 text-white" : "bg-white text-gray-600 border hover:bg-gray-50"}`}>{t}</button>
        ))}
      </div>

      {tab === 0 && (
        <Card title="30-Day Readmission Prediction">
          <div className="grid grid-cols-2 gap-6">
            <div className="space-y-3">
              {locked && (
                <button type="button" onClick={() => setPatientLocked(false)}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-white border border-indigo-300 text-indigo-700 hover:bg-indigo-50">
                  <Pencil size={12} /> Edit patient data
                </button>
              )}
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">Patient ID</label>
                <input className={`w-full border rounded-lg px-3 py-2 text-sm${lockCls}`} value={rForm.patient_id} onChange={e => setR({ ...rForm, patient_id: e.target.value })} readOnly={locked} />
              </div>
              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">Age</label>
                  <input type="number" className={`w-full border rounded-lg px-3 py-2 text-sm${lockCls}`} value={rForm.age} onChange={e => setR({ ...rForm, age: e.target.value })} readOnly={locked} />
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">Chronic conditions</label>
                  <input type="number" className={`w-full border rounded-lg px-3 py-2 text-sm${lockCls}`} value={rForm.chronic_conditions} onChange={e => setR({ ...rForm, chronic_conditions: e.target.value })} readOnly={locked} />
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">Prior admissions (12m)</label>
                  <input type="number" className={`w-full border rounded-lg px-3 py-2 text-sm${lockCls}`} value={rForm.prior_admissions_12m} onChange={e => setR({ ...rForm, prior_admissions_12m: e.target.value })} readOnly={locked} />
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">LOS (days)</label>
                  <input type="number" className={`w-full border rounded-lg px-3 py-2 text-sm${lockCls}`} value={rForm.los} onChange={e => setR({ ...rForm, los: e.target.value })} readOnly={locked} />
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">Discharge disposition</label>
                <select className={`w-full border rounded-lg px-3 py-2 text-sm${lockCls}`} value={rForm.discharge_disposition} onChange={e => setR({ ...rForm, discharge_disposition: e.target.value })} disabled={locked}>
                  <option value="home">Home</option>
                  <option value="snf">SNF</option>
                  <option value="rehab">Rehab</option>
                  <option value="LTAC">LTAC</option>
                </select>
              </div>
              <label className="flex items-center gap-2 text-sm">
                <input type="checkbox" checked={rForm.has_follow_up} onChange={e => setR({ ...rForm, has_follow_up: e.target.checked })} disabled={locked} />
                Follow-up scheduled
              </label>
              <button onClick={handleReadm} className="w-full bg-blue-600 text-white py-2 rounded-lg text-sm font-medium hover:bg-blue-700">Predict</button>
            </div>
            {rResult && (
              <div className="flex flex-col items-center justify-center">
                <div className={`w-32 h-32 rounded-full flex items-center justify-center text-3xl font-bold text-white ${rResult.probability > 0.5 ? "bg-red-500" : rResult.probability > 0.3 ? "bg-amber-500" : "bg-emerald-500"}`}>
                  {(rResult.probability * 100).toFixed(0)}%
                </div>
                <p className="mt-3 text-sm font-medium text-gray-600">Readmission Probability</p>
                {rResult.confidence_interval && <p className="text-xs text-gray-400">CI: {(rResult.confidence_interval.lower * 100).toFixed(0)}-{(rResult.confidence_interval.upper * 100).toFixed(0)}%</p>}
                <div className="mt-4 w-full">
                  <p className="text-xs font-medium text-gray-500 mb-1">Risk Factors:</p>
                  {rResult.risk_factors?.map((f, i) => <p key={i} className="text-xs text-red-700 bg-red-50 px-2 py-1 rounded mb-1">- {f}</p>)}
                </div>
              </div>
            )}
          </div>
        </Card>
      )}

      {tab === 1 && (
        <Card title="Length of Stay Prediction">
          <div className="grid grid-cols-2 gap-6">
            <div className="space-y-3">
              {locked && (
                <button type="button" onClick={() => setPatientLocked(false)}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-white border border-indigo-300 text-indigo-700 hover:bg-indigo-50">
                  <Pencil size={12} /> Edit patient data
                </button>
              )}
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">Patient ID</label>
                <input className={`w-full border rounded-lg px-3 py-2 text-sm${lockCls}`} value={lForm.patient_id} onChange={e => setL({ ...lForm, patient_id: e.target.value })} readOnly={locked} />
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">DRG</label>
                <input className={`w-full border rounded-lg px-3 py-2 text-sm${lockCls}`} value={lForm.drg} onChange={e => setL({ ...lForm, drg: e.target.value })} readOnly={locked} />
              </div>
              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">Age</label>
                  <input type="number" className={`w-full border rounded-lg px-3 py-2 text-sm${lockCls}`} value={lForm.age} onChange={e => setL({ ...lForm, age: e.target.value })} readOnly={locked} />
                </div>
                <div>
                  <label className="block text-xs font-medium text-gray-600 mb-1">Comorbidities</label>
                  <input type="number" className={`w-full border rounded-lg px-3 py-2 text-sm${lockCls}`} value={lForm.comorbidity_count} onChange={e => setL({ ...lForm, comorbidity_count: e.target.value })} readOnly={locked} />
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">Admission source</label>
                <select className={`w-full border rounded-lg px-3 py-2 text-sm${lockCls}`} value={lForm.admission_source} onChange={e => setL({ ...lForm, admission_source: e.target.value })} disabled={locked}>
                  <option value="ED">Emergency Department</option>
                  <option value="direct">Direct Admission</option>
                  <option value="transfer">Transfer</option>
                </select>
              </div>
              <button onClick={handleLOS} className="w-full bg-blue-600 text-white py-2 rounded-lg text-sm font-medium hover:bg-blue-700">Predict LOS</button>
            </div>
            {lResult && (
              <div className="flex flex-col items-center justify-center">
                <p className="text-5xl font-bold text-blue-700">{lResult.predicted_los}</p>
                <p className="text-sm text-gray-500 mt-1">Predicted Days</p>
                <p className="text-xs text-gray-400 mt-1">Base: {lResult.base_los} days | Range: {lResult.confidence_range?.[0]}-{lResult.confidence_range?.[1]} days</p>
              </div>
            )}
          </div>
        </Card>
      )}

      {tab === 2 && (
        <Card title="Bed Fall Risk Prediction (ML)">
          <div className="grid grid-cols-2 gap-6">
            <div className="space-y-3">
              <p className="text-sm text-gray-600">
                Uses the same ML training/versioning strategy as other platform tasks. Prediction is generated on demand for the selected patient.
              </p>
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">Patient ID</label>
                <input className={`w-full border rounded-lg px-3 py-2 text-sm${lockCls}`} value={rForm.patient_id} onChange={e => setR({ ...rForm, patient_id: e.target.value })} readOnly={locked} />
              </div>
              <button
                onClick={async () => {
                  try {
                    const { data } = await mlAPI.predictTask("bed_fall_prediction", {
                      patient_id: rForm.patient_id,
                      trigger_event: "manual_bed_fall_check",
                    });
                    setFallResult(data);
                  } catch (e) {
                    console.error(e);
                  }
                }}
                className="w-full bg-blue-600 text-white py-2 rounded-lg text-sm font-medium hover:bg-blue-700"
              >
                Predict Bed Fall Risk
              </button>
            </div>
            {fallResult && (
              <div className="flex flex-col items-center justify-center">
                <div className={`w-32 h-32 rounded-full flex items-center justify-center text-3xl font-bold text-white ${
                  (fallResult.value || 0) > 0.6 ? "bg-red-500" : (fallResult.value || 0) > 0.35 ? "bg-amber-500" : "bg-emerald-500"
                }`}>
                  {((fallResult.value || 0) * 100).toFixed(0)}%
                </div>
                <p className="mt-3 text-sm font-medium text-gray-600">Bed Fall Risk</p>
                <p className="text-xs text-gray-500 mt-1">Label: {fallResult.label || "—"}</p>
                <p className="text-xs text-gray-400 mt-1">Model Version: {fallResult.model_version_id || "—"}</p>
              </div>
            )}
          </div>
        </Card>
      )}

      {tab === 3 && (
        <Card title="Clinical Note NLP">
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">Clinical note text</label>
            <textarea className="w-full border rounded-lg px-3 py-2 text-sm" rows={5} value={nlpText} onChange={e => setNlpText(e.target.value)} />
          </div>
          <button onClick={handleNLP} className="mt-3 bg-blue-600 text-white px-6 py-2 rounded-lg text-sm font-medium hover:bg-blue-700">Extract Entities</button>
          {nlpResult && (
            <div className="mt-4 grid grid-cols-3 gap-4">
              {[{ title: "Symptoms", items: nlpResult.symptoms, color: "red" }, { title: "Medications", items: nlpResult.medications, color: "blue" }, { title: "Conditions", items: nlpResult.conditions, color: "purple" }].map(({ title, items, color }) => (
                <div key={title}>
                  <p className="text-xs font-medium text-gray-500 mb-2">{title}</p>
                  <div className="flex flex-wrap gap-1">
                    {items?.map((it, i) => <span key={i} className={`px-2 py-1 text-xs rounded-full bg-${color}-100 text-${color}-700`}>{it}</span>)}
                    {(!items || items.length === 0) && <span className="text-xs text-gray-400">None found</span>}
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>
      )}
    </PageShell>
  );
}
