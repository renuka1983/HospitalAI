import { useState, useEffect } from "react";
import PageShell from "../components/PageShell";
import Card from "../components/Card";
import AlertBadge from "../components/AlertBadge";
import ModuleNote from "../components/ModuleNote";
import PatientSelector from "../components/PatientSelector";
import { qualityAPI } from "../api/client";
import { Pencil } from "lucide-react";
import { useTimeFilter } from "../components/TimeFilterContext";

const SEED_MEASURES = [
  { measure_id: "SEP-1", numerator: 82, denominator: 100 },
  { measure_id: "VTE-1", numerator: 86, denominator: 100 },
  { measure_id: "READM-30", numerator: 12, denominator: 100 },
  { measure_id: "HCAHPS", numerator: 72, denominator: 100 },
];

export default function QualityCompliance() {
  const { days, from, to, period, label, key: timeFilterKey } = useTimeFilter();
  const [patientLocked, setPatientLocked] = useState(false);
  const [dashboard, setDashboard] = useState(null);
  const [evtForm, setEvt] = useState({ event_type: "fall", patient_id: "", severity: "YELLOW", description: "" });
  const [evtResult, setEvtResult] = useState(null);

  const loadDashboard = async () => {
    for (const m of SEED_MEASURES) {
      await qualityAPI.updateMeasure({ ...m, period });
    }
    const { data } = await qualityAPI.dashboard(period, { days, from, to });
    setDashboard(data);
  };

  useEffect(() => { loadDashboard(); }, [timeFilterKey]);

  const handleSafety = async () => {
    try {
      const { data } = await qualityAPI.reportSafety({ ...evtForm, contributing_factors: [] });
      setEvtResult(data);
    } catch (e) { console.error(e); }
  };

  return (
    <PageShell title="Quality & Compliance">
      <ModuleNote
        about="This module tracks CMS core quality measures (SEP-1 sepsis compliance, VTE-1 thromboprophylaxis, READM-30 readmission rate, HCAHPS patient satisfaction) and manages safety event reporting. It computes compliance rates against national targets, identifies gaps, and generates prioritised corrective actions."
        dataSource="Quality measure numerators and denominators are sourced from clinical documentation, billing data, and patient surveys (HCAHPS). Safety events are reported by staff. The dashboard auto-loads sample measures for the current period (2026-Q1) on page load."
        instructions="The Core Measures table loads automatically -- review each measure's rate vs. target, gap, and status badge. Priority Actions list the most urgent improvements. To report a Safety Event, select a patient from the dropdown, choose event type, severity, add a description, and click 'Report Event'. The system returns recommended corrective actions."
      />
      <PatientSelector
        onPatientLoaded={(data) => {
          if (data) {
            setEvt({
              event_type: evtForm.event_type,
              patient_id: data.patient_id,
              severity: evtForm.severity,
              description: "",
            });
            setPatientLocked(true);
            setEvtResult(null);
          } else {
            setPatientLocked(false);
          }
        }}
      />

      {dashboard && (
        <div className="mb-6">
          <div className="flex items-center gap-4 mb-4">
            <h3 className="text-lg font-bold text-gray-800">Overall Compliance</h3>
            <span className={`text-3xl font-bold ${dashboard.overall_compliance >= 50 ? "text-emerald-600" : "text-red-600"}`}>{dashboard.overall_compliance}%</span>
            <span className="text-sm text-gray-500">Period: {period} ({label})</span>
          </div>

          <Card title="Core Measures">
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead><tr className="border-b text-left text-gray-500"><th className="pb-2">ID</th><th>Name</th><th>Rate</th><th>Target</th><th>Gap</th><th>Status</th></tr></thead>
                <tbody>
                  {dashboard.measures.map(m => (
                    <tr key={m.measure_id} className="border-b">
                      <td className="py-3 font-mono text-xs">{m.measure_id}</td>
                      <td className="font-medium">{m.name}</td>
                      <td>{m.rate}%</td>
                      <td>{m.target}%</td>
                      <td className={m.gap < 0 ? "text-red-600 font-medium" : "text-emerald-600"}>{m.gap > 0 ? "+" : ""}{m.gap}%</td>
                      <td><AlertBadge severity={m.status}>{m.status}</AlertBadge></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>

          {dashboard.priority_actions.length > 0 && (
            <Card title="Priority Actions" className="mt-4">
              {dashboard.priority_actions.map((a, i) => (
                <div key={i} className="flex items-start gap-2 py-2 border-b last:border-0">
                  <span className="w-6 h-6 rounded-full bg-red-100 text-red-700 flex items-center justify-center text-xs font-bold shrink-0">{i + 1}</span>
                  <p className="text-sm text-gray-700">{a}</p>
                </div>
              ))}
            </Card>
          )}
        </div>
      )}

      {patientLocked && (
        <button type="button" onClick={() => setPatientLocked(false)}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-white border border-indigo-300 text-indigo-700 hover:bg-indigo-50 mb-4">
          <Pencil size={12} /> Edit patient data
        </button>
      )}
      <Card title="Report Safety Event">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">Event type</label>
            <select className="w-full border rounded-lg px-3 py-2 text-sm" value={evtForm.event_type} onChange={e => setEvt({ ...evtForm, event_type: e.target.value })}>
              <option value="fall">Fall</option>
              <option value="medication_error">Medication Error</option>
              <option value="pressure_injury">Pressure Injury</option>
              <option value="hac_infection">HAC Infection</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">Patient ID</label>
            <input readOnly={patientLocked} className={`w-full border rounded-lg px-3 py-2 text-sm${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`} placeholder="Select patient above or type ID" value={evtForm.patient_id} onChange={e => setEvt({ ...evtForm, patient_id: e.target.value })} />
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">Severity</label>
            <select className="w-full border rounded-lg px-3 py-2 text-sm" value={evtForm.severity} onChange={e => setEvt({ ...evtForm, severity: e.target.value })}>
              <option value="RED">RED - Critical</option>
              <option value="YELLOW">YELLOW - Moderate</option>
              <option value="GREEN">GREEN - Minor</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">Description</label>
            <textarea className="w-full border rounded-lg px-3 py-2 text-sm" rows={2} placeholder="Describe the event..." value={evtForm.description} onChange={e => setEvt({ ...evtForm, description: e.target.value })} />
          </div>
        </div>
        <button onClick={handleSafety} className="mt-4 bg-red-600 text-white px-6 py-2 rounded-lg text-sm font-medium hover:bg-red-700">Report Event</button>
        {evtResult && (
          <div className="mt-3 p-3 bg-amber-50 rounded-lg">
            <p className="text-xs font-medium text-amber-800 mb-1">Corrective Actions:</p>
            {evtResult.corrective_actions?.map((a, i) => <p key={i} className="text-xs text-amber-700">- {a}</p>)}
          </div>
        )}
      </Card>
    </PageShell>
  );
}
