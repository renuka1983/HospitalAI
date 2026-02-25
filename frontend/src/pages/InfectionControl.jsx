import { useState, useEffect } from "react";
import PageShell from "../components/PageShell";
import Card from "../components/Card";
import StatCard from "../components/StatCard";
import AlertBadge from "../components/AlertBadge";
import { Bug, ShieldAlert, Pill, Pencil } from "lucide-react";
import ModuleNote from "../components/ModuleNote";
import PatientSelector from "../components/PatientSelector";
import { infectionAPI } from "../api/client";
import { useTimeFilter } from "../components/TimeFilterContext";

export default function InfectionControl() {
  const { days, from, to, label, key: timeFilterKey } = useTimeFilter();
  const [surveillance, setSurv] = useState(null);
  const [infForm, setInf] = useState({ infection_type: "CLABSI", patient_id: "", unit: "ICU-A", organism: "", risk_factors: "" });
  const [infResult, setInfResult] = useState(null);
  const [amForm, setAm] = useState({ patient_id: "", current_antibiotics: "vancomycin,meropenem", days_on_therapy: 5, culture_result: "", is_empiric: true });
  const [amResult, setAmResult] = useState(null);
  const [patientLocked, setPatientLocked] = useState(false);

  useEffect(() => { infectionAPI.surveillance(days || 30, { days, from, to }).then(r => setSurv(r.data)).catch(() => {}); }, [timeFilterKey]);

  const handleReport = async () => {
    try {
      const { data } = await infectionAPI.report({ ...infForm, risk_factors: infForm.risk_factors ? infForm.risk_factors.split(",").map(s => s.trim()) : [] });
      setInfResult(data);
      infectionAPI.surveillance(days || 30, { days, from, to }).then(r => setSurv(r.data));
    } catch (e) { console.error(e); }
  };

  const handleAMR = async () => {
    try {
      const { data } = await infectionAPI.antimicrobialReview({ ...amForm, current_antibiotics: amForm.current_antibiotics.split(",").map(s => s.trim()), days_on_therapy: parseInt(amForm.days_on_therapy) });
      setAmResult(data);
    } catch (e) { console.error(e); }
  };

  return (
    <PageShell title="Infection Control">
      <ModuleNote
        about="The Infection Control module provides Healthcare-Associated Infection (HAI) surveillance, outbreak detection, and antimicrobial stewardship. It tracks CLABSI, CAUTI, SSI, VAP, MRSA, and CDI infections by type and unit, identifies potential outbreaks when thresholds are exceeded, and reviews antibiotic therapy for de-escalation opportunities."
        dataSource="Infection events are reported by infection preventionists from microbiology culture results and clinical assessments. Antimicrobial data comes from the pharmacy system (current antibiotics, duration of therapy). Surveillance summaries aggregate reported events over the selected time filter."
        instructions="Report Infection: select the infection type (CLABSI/CAUTI/SSI/VAP/MRSA/CDI), enter the Patient ID, unit (e.g. ICU-A), and the identified organism, then click 'Report'. Antimicrobial Review: enter the Patient ID, list current antibiotics (comma-separated, e.g. vancomycin, meropenem), days on therapy, culture result (if available), and check whether this is empiric therapy. Click 'Review' to see de-escalation recommendations and broad-spectrum alerts. The Surveillance Summary at the bottom follows the selected time window."
      />
      <div className="grid grid-cols-3 gap-4 mb-6">
        <StatCard title={`Total Infections (${label})`} value={surveillance?.total_infections ?? "..."} icon={Bug} color="red" />
        <StatCard title="Active" value={surveillance?.active_count ?? 0} icon={ShieldAlert} color="yellow" />
        <StatCard title="Types Tracked" value={surveillance ? Object.keys(surveillance.by_type || {}).length : 0} icon={Pill} color="blue" />
      </div>

      <div className="grid grid-cols-2 gap-6 mb-6">
        <Card title="Report Infection">
          <div className="space-y-3">
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Infection type</label>
              <select className="w-full border rounded-lg px-3 py-2 text-sm" value={infForm.infection_type} onChange={e => setInf({ ...infForm, infection_type: e.target.value })}>
                {["CLABSI", "CAUTI", "SSI", "VAP", "MRSA", "CDI"].map(t => <option key={t}>{t}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Patient ID</label>
              <input className={`w-full border rounded-lg px-3 py-2 text-sm${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`} placeholder="Select patient above or type ID" value={infForm.patient_id} onChange={e => setInf({ ...infForm, patient_id: e.target.value })} readOnly={patientLocked} />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Unit</label>
              <input className="w-full border rounded-lg px-3 py-2 text-sm" placeholder="e.g. ICU-A" value={infForm.unit} onChange={e => setInf({ ...infForm, unit: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Organism</label>
              <input className="w-full border rounded-lg px-3 py-2 text-sm" placeholder="e.g. MRSA, E. coli" value={infForm.organism} onChange={e => setInf({ ...infForm, organism: e.target.value })} />
            </div>
            <button onClick={handleReport} className="w-full bg-red-600 text-white py-2 rounded-lg text-sm font-medium hover:bg-red-700">Report</button>
          </div>
          {infResult && <p className="mt-3 text-sm text-green-700 bg-green-50 px-3 py-2 rounded-lg">Recorded: {infResult.event_id}</p>}
        </Card>

        <Card title="Antimicrobial Review">
          <div className="space-y-3">
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Patient ID</label>
              <input className={`w-full border rounded-lg px-3 py-2 text-sm${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`} placeholder="Select patient above or type ID" value={amForm.patient_id} onChange={e => setAm({ ...amForm, patient_id: e.target.value })} readOnly={patientLocked} />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Current antibiotics (comma-separated)</label>
              <input className="w-full border rounded-lg px-3 py-2 text-sm" placeholder="e.g. vancomycin, meropenem" value={amForm.current_antibiotics} onChange={e => setAm({ ...amForm, current_antibiotics: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Days on therapy</label>
              <input type="number" className="w-full border rounded-lg px-3 py-2 text-sm" value={amForm.days_on_therapy} onChange={e => setAm({ ...amForm, days_on_therapy: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Culture result</label>
              <input className="w-full border rounded-lg px-3 py-2 text-sm" placeholder="If available" value={amForm.culture_result} onChange={e => setAm({ ...amForm, culture_result: e.target.value })} />
            </div>
            <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={amForm.is_empiric} onChange={e => setAm({ ...amForm, is_empiric: e.target.checked })} /> Empiric therapy</label>
            <button onClick={handleAMR} className="w-full bg-blue-600 text-white py-2 rounded-lg text-sm font-medium hover:bg-blue-700">Review</button>
          </div>
          {amResult && (
            <div className="mt-4 space-y-2">
              <div className={`p-3 rounded-lg ${amResult.de_escalation_possible ? "bg-amber-50" : "bg-green-50"}`}>
                <p className="text-sm font-medium">{amResult.recommendation}</p>
              </div>
              {amResult.broad_spectrum_in_use?.length > 0 && (
                <div className="p-3 bg-red-50 rounded-lg">
                  <p className="text-xs font-medium text-red-700">Broad-spectrum in use: {amResult.broad_spectrum_in_use.join(", ")}</p>
                </div>
              )}
              <p className="text-xs text-gray-500">De-escalation possible: <strong>{amResult.de_escalation_possible ? "Yes" : "No"}</strong></p>
            </div>
          )}
        </Card>
      </div>

      {surveillance && Object.keys(surveillance.by_type || {}).length > 0 && (
        <Card title="Surveillance Summary">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <p className="text-xs font-medium text-gray-500 mb-2">By Type</p>
              {Object.entries(surveillance.by_type).map(([t, c]) => (
                <div key={t} className="flex justify-between py-1.5 border-b text-sm"><span>{t}</span><span className="font-bold">{c}</span></div>
              ))}
            </div>
            <div>
              <p className="text-xs font-medium text-gray-500 mb-2">By Unit</p>
              {Object.entries(surveillance.by_unit || {}).map(([u, c]) => (
                <div key={u} className="flex justify-between py-1.5 border-b text-sm"><span>{u}</span><span className="font-bold">{c}</span></div>
              ))}
            </div>
          </div>
        </Card>
      )}
    </PageShell>
  );
}
