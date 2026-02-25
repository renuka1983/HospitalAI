import { useState } from "react";
import PageShell from "../components/PageShell";
import Card from "../components/Card";
import StatCard from "../components/StatCard";
import AlertBadge from "../components/AlertBadge";
import { Building2, Clock, Users, Pencil } from "lucide-react";
import ModuleNote from "../components/ModuleNote";
import PatientSelector from "../components/PatientSelector";
import { operationsAPI } from "../api/client";
import { useTimeFilter } from "../components/TimeFilterContext";

export default function Operations() {
  const { days, from, to } = useTimeFilter();
  const [patientLocked, setPatientLocked] = useState(false);
  const [dForm, setD] = useState({ patient_id: "", admission_date: "", diagnosis: "", complications: "", mobility_status: "ambulatory", medication_adherence: 1 });
  const [dResult, setDResult] = useState(null);
  const [sForm, setS] = useState({ acuities: "0.8,0.9,0.7,0.85", nurses: 2, doctors: 1 });
  const [sResult, setSResult] = useState(null);
  const [supForm, setSupForm] = useState({ items: "gloves:500:50:2,masks:100:30:3,gowns:200:20:2" });
  const [supResult, setSupResult] = useState(null);

  const handleDischarge = async () => {
    try {
      const { data } = await operationsAPI.dischargeReadiness({
        ...dForm,
        complications: dForm.complications ? dForm.complications.split(",").map(s => s.trim()) : [],
        medication_adherence: parseFloat(dForm.medication_adherence),
      }, { days, from, to });
      setDResult(data);
    } catch (e) { console.error(e); }
  };

  const handleStaffing = async () => {
    try {
      const { data } = await operationsAPI.staffing({
        patient_acuities: sForm.acuities.split(",").map(Number),
        current_nurses: parseInt(sForm.nurses),
        current_doctors: parseInt(sForm.doctors),
      }, { days, from, to });
      setSResult(data);
    } catch (e) { console.error(e); }
  };

  const handleSupply = async () => {
    try {
      const inventory = {}, rates = {}, leads = {};
      supForm.items.split(",").forEach(item => {
        const [name, qty, usage, lead] = item.split(":");
        inventory[name.trim()] = parseInt(qty);
        rates[name.trim()] = parseFloat(usage);
        leads[name.trim()] = parseInt(lead);
      });
      const { data } = await operationsAPI.supplyOptimisation({ current_inventory: inventory, daily_consumption_rate: rates, lead_time_days: leads }, { days, from, to });
      setSupResult(data);
    } catch (e) { console.error(e); }
  };

  return (
    <PageShell title="Operational Efficiency">
      <ModuleNote
        about="The Operational Efficiency module optimises hospital logistics across three areas: Discharge Readiness (scores patients for safe discharge based on clinical and mobility criteria), Staffing Optimisation (calculates required nurse/doctor levels from patient acuity scores), and Supply Chain Management (monitors inventory levels and flags reorder needs based on burn rate and lead times)."
        dataSource="Discharge data comes from clinical documentation (admission date, diagnosis, complications, mobility assessments, medication adherence). Staffing data uses real-time patient acuity scores from the census. Supply inventory data is sourced from the materials management system. For this demo, enter values manually."
        instructions="Discharge Readiness: enter a Patient ID, admission date, diagnosis code (e.g. J18.9), any complications (comma-separated), mobility status, and medication adherence (0-1 scale), then click 'Assess Readiness'. Staffing: enter patient acuity scores as comma-separated decimals (0-1) and current nurse/doctor counts, then click 'Optimise'. Supply Chain: enter items in format name:quantity:daily_usage:lead_days (comma-separated), then click 'Analyse'."
      />
      <PatientSelector
        onPatientLoaded={(data) => {
          if (data) {
            setD({
              patient_id: data.patient_id,
              admission_date: data.admission_date || "",
              diagnosis: data.diagnoses || "",
              complications: data.complications || "",
              mobility_status: data.mobility_status || "ambulatory",
              medication_adherence: data.medication_adherence ?? 1,
            });
            setPatientLocked(true);
            setDResult(null);
          } else {
            setPatientLocked(false);
          }
        }}
      />
      <div className="grid grid-cols-3 gap-4 mb-6">
        <StatCard title="Bed Occupancy" value="87%" icon={Building2} color="blue" subtitle="220 of 253 beds" />
        <StatCard title="ED Wait Time" value="2.1 hrs" icon={Clock} color="yellow" subtitle="Target < 2 hrs" />
        <StatCard title="Staff on Duty" value="156" icon={Users} color="green" subtitle="Fully staffed" />
      </div>

      {patientLocked && (
        <button type="button" onClick={() => setPatientLocked(false)}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-white border border-indigo-300 text-indigo-700 hover:bg-indigo-50 mb-4">
          <Pencil size={12} /> Edit patient data
        </button>
      )}
      <div className="grid grid-cols-2 gap-6 mb-6">
        <Card title="Discharge Readiness">
          <div className="space-y-3">
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Patient ID</label>
              <input readOnly={patientLocked} className={`w-full border rounded-lg px-3 py-2 text-sm${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`} placeholder="Select patient above or type ID" value={dForm.patient_id} onChange={e => setD({ ...dForm, patient_id: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Admission date</label>
              <input readOnly={patientLocked} type="date" className={`w-full border rounded-lg px-3 py-2 text-sm${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`} value={dForm.admission_date} onChange={e => setD({ ...dForm, admission_date: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Diagnosis</label>
              <input readOnly={patientLocked} className={`w-full border rounded-lg px-3 py-2 text-sm${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`} placeholder="e.g. J18.9" value={dForm.diagnosis} onChange={e => setD({ ...dForm, diagnosis: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Complications (comma-separated)</label>
              <input readOnly={patientLocked} className={`w-full border rounded-lg px-3 py-2 text-sm${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`} placeholder="e.g. AKI, sepsis" value={dForm.complications} onChange={e => setD({ ...dForm, complications: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Mobility status</label>
              <select disabled={patientLocked} className={`w-full border rounded-lg px-3 py-2 text-sm${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`} value={dForm.mobility_status} onChange={e => setD({ ...dForm, mobility_status: e.target.value })}>
                <option value="ambulatory">Ambulatory</option>
                <option value="requiring_assistance">Requiring Assistance</option>
                <option value="immobile">Immobile</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Medication adherence</label>
              <div className="flex items-center gap-2">
                <input readOnly={patientLocked} type="range" min="0" max="1" step="0.1" className={`flex-1${patientLocked ? " cursor-not-allowed" : ""}`} value={dForm.medication_adherence} onChange={e => setD({ ...dForm, medication_adherence: e.target.value })} />
                <span className="text-sm font-medium w-10">{dForm.medication_adherence}</span>
              </div>
            </div>
            <button onClick={handleDischarge} className="w-full bg-blue-600 text-white py-2 rounded-lg text-sm font-medium hover:bg-blue-700">Assess Readiness</button>
          </div>
          {dResult && (
            <div className="mt-4 p-4 bg-gray-50 rounded-lg">
              <div className="flex items-center gap-3 mb-3">
                <span className="text-sm font-medium">Readiness:</span>
                <div className="flex-1 bg-gray-200 rounded-full h-4">
                  <div className="h-4 rounded-full transition-all" style={{ width: `${dResult.readiness_score * 100}%`, backgroundColor: dResult.readiness_score > 0.7 ? "#10b981" : dResult.readiness_score > 0.4 ? "#f59e0b" : "#ef4444" }} />
                </div>
                <span className="text-sm font-bold">{(dResult.readiness_score * 100).toFixed(0)}%</span>
              </div>
              {dResult.barriers.length > 0 && (
                <div>
                  <p className="text-xs font-medium text-gray-500 mb-1">Barriers:</p>
                  {dResult.barriers.map((b, i) => <p key={i} className="text-xs text-red-600">- {b}</p>)}
                </div>
              )}
            </div>
          )}
        </Card>

        <Card title="Staffing Optimisation">
          <div className="space-y-3">
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Patient acuities (comma-separated, 0-1)</label>
              <input className="w-full border rounded-lg px-3 py-2 text-sm" placeholder="e.g. 0.8,0.9,0.7" value={sForm.acuities} onChange={e => setS({ ...sForm, acuities: e.target.value })} />
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">Current nurses</label>
                <input type="number" className="w-full border rounded-lg px-3 py-2 text-sm" value={sForm.nurses} onChange={e => setS({ ...sForm, nurses: e.target.value })} />
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">Current doctors</label>
                <input type="number" className="w-full border rounded-lg px-3 py-2 text-sm" value={sForm.doctors} onChange={e => setS({ ...sForm, doctors: e.target.value })} />
              </div>
            </div>
            <button onClick={handleStaffing} className="w-full bg-blue-600 text-white py-2 rounded-lg text-sm font-medium hover:bg-blue-700">Optimise</button>
          </div>
          {sResult && (
            <div className="mt-4 space-y-2">
              {[{ label: "Nurses", rec: sResult.recommended_nurses, cur: sResult.current_nurses, gap: sResult.nurse_gap },
                { label: "Doctors", rec: sResult.recommended_doctors, cur: sResult.current_doctors, gap: sResult.doctor_gap }].map(r => (
                <div key={r.label} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                  <span className="text-sm font-medium">{r.label}</span>
                  <div className="text-sm">Current: <strong>{r.cur}</strong> | Recommended: <strong>{r.rec}</strong></div>
                  <AlertBadge severity={r.gap > 0 ? "RED" : "GREEN"}>{r.gap > 0 ? `Need +${r.gap}` : "OK"}</AlertBadge>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>

      <Card title="Supply Chain Optimisation">
        <p className="text-xs text-gray-500 mb-2">Format: name:qty:daily_usage:lead_days (comma-separated items)</p>
        <div className="flex gap-2">
          <input className="flex-1 border rounded-lg px-3 py-2 text-sm" value={supForm.items} onChange={e => setSupForm({ items: e.target.value })} />
          <button onClick={handleSupply} className="bg-blue-600 text-white px-6 py-2 rounded-lg text-sm font-medium hover:bg-blue-700">Analyse</button>
        </div>
        {supResult && (
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-sm">
              <thead><tr className="border-b text-left text-gray-500"><th className="pb-2">Item</th><th>Qty</th><th>Daily Use</th><th>Reorder Point</th><th>Days Left</th><th>Action</th></tr></thead>
              <tbody>
                {Object.entries(supResult).map(([item, info]) => (
                  <tr key={item} className="border-b">
                    <td className="py-2 font-medium">{item}</td>
                    <td>{info.current_qty}</td>
                    <td>{info.daily_usage}</td>
                    <td>{info.reorder_point}</td>
                    <td>{info.days_until_stockout === Infinity ? "N/A" : info.days_until_stockout}</td>
                    <td><AlertBadge severity={info.action === "CRITICAL_REORDER" ? "RED" : info.action === "REORDER" ? "YELLOW" : "GREEN"}>{info.action}</AlertBadge></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </PageShell>
  );
}
