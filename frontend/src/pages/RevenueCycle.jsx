import { useState, useEffect } from "react";
import PageShell from "../components/PageShell";
import Card from "../components/Card";
import StatCard from "../components/StatCard";
import { DollarSign, TrendingDown, AlertTriangle, Pencil } from "lucide-react";
import ModuleNote from "../components/ModuleNote";
import PatientSelector from "../components/PatientSelector";
import { financialAPI } from "../api/client";
import { useTimeFilter } from "../components/TimeFilterContext";

export default function RevenueCycle() {
  const { days, from, to } = useTimeFilter();
  const [patientLocked, setPatientLocked] = useState(false);
  const [codingForm, setCF] = useState({ patient_id: "P001", diagnoses: "E11.65,I50.9,N18.3", current_drg: "291" });
  const [codingResult, setCR] = useState(null);
  const [costForm, setCostF] = useState({ drg: "291", actual_los: 6, supply_cost: 3200, pharmacy_cost: 4500, labour_cost: 8000 });
  const [costResult, setCostR] = useState(null);
  const [readmCost, setReadmCost] = useState(null);

  useEffect(() => { financialAPI.readmissionCost({ count: 15 }, { days, from, to }).then(r => setReadmCost(r.data)).catch(() => {}); }, [days, from, to]);

  const handleCoding = async () => {
    try {
      const { data } = await financialAPI.codingAnalysis({ ...codingForm, diagnoses: codingForm.diagnoses.split(",").map(s => s.trim()), procedures: [] }, { days, from, to });
      setCR(data);
    } catch (e) { console.error(e); }
  };

  const handleCost = async () => {
    try {
      const { data } = await financialAPI.caseCost({ ...costForm, actual_los: parseFloat(costForm.actual_los), supply_cost: parseFloat(costForm.supply_cost), pharmacy_cost: parseFloat(costForm.pharmacy_cost), labour_cost: parseFloat(costForm.labour_cost) }, { days, from, to });
      setCostR(data);
    } catch (e) { console.error(e); }
  };

  return (
    <PageShell title="Revenue Cycle">
      <ModuleNote
        about="The Revenue Cycle module optimises hospital financial performance through DRG/HCC coding analysis (identifies missed diagnosis codes and suggests higher-weighted DRGs), case cost analysis (compares actual costs against expected benchmarks), and readmission financial impact estimation (calculates CMS penalty exposure from avoidable readmissions)."
        dataSource="Coding data comes from the billing/CDI (Clinical Documentation Improvement) system -- patient diagnoses (ICD-10 codes), current DRG assignment, and procedures. Cost data is from the cost accounting system (supply, pharmacy, and labour costs per case). Readmission counts are from claims data."
        instructions="Coding Analysis: enter a Patient ID, list ICD-10 diagnoses separated by commas (e.g. E11.65, I50.9, N18.3), and the current DRG code. Click 'Analyse Coding' to see missed HCC codes, suggested DRG upgrades, and revenue impact. Case Cost: enter the DRG, actual length of stay, and cost components (supply, pharmacy, labour in dollars). Click 'Analyse Cost' to compare against benchmarks. Readmission Impact loads automatically at the bottom of the page."
      />
      <PatientSelector
        onPatientLoaded={(data) => {
          if (data) {
            setCF({
              patient_id: data.patient_id,
              diagnoses: data.diagnoses || "",
              current_drg: data.drg || "",
            });
            setCostF((f) => ({ ...f, drg: data.drg || f.drg, actual_los: data.los ?? f.actual_los }));
            setPatientLocked(true);
            setCR(null);
            setCostR(null);
          } else {
            setPatientLocked(false);
          }
        }}
      />
      <div className="grid grid-cols-3 gap-4 mb-6">
        <StatCard title="Revenue Opportunity" value="$1.2M" icon={DollarSign} color="green" subtitle="Annual estimate" />
        <StatCard title="Denial Rate" value="3.2%" icon={TrendingDown} color="red" subtitle="Target < 2.5%" />
        <StatCard title="Readmission Penalty" value={readmCost ? `$${(readmCost.cms_penalty_estimate / 1000).toFixed(0)}K` : "..."} icon={AlertTriangle} color="yellow" subtitle="CMS annual estimate" />
      </div>

      {patientLocked && (
        <button type="button" onClick={() => setPatientLocked(false)}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-white border border-indigo-300 text-indigo-700 hover:bg-indigo-50 mb-4">
          <Pencil size={12} /> Edit patient data
        </button>
      )}
      <div className="grid grid-cols-2 gap-6 mb-6">
        <Card title="Coding Analysis">
          <div className="space-y-3">
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Patient ID</label>
              <input readOnly={patientLocked} className={`w-full border rounded-lg px-3 py-2 text-sm${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`} placeholder="Select patient above or type ID" value={codingForm.patient_id} onChange={e => setCF({ ...codingForm, patient_id: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Diagnoses (comma-separated ICD-10)</label>
              <input readOnly={patientLocked} className={`w-full border rounded-lg px-3 py-2 text-sm${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`} placeholder="e.g. E11.65, I50.9, N18.3" value={codingForm.diagnoses} onChange={e => setCF({ ...codingForm, diagnoses: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Current DRG</label>
              <input readOnly={patientLocked} className={`w-full border rounded-lg px-3 py-2 text-sm${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`} placeholder="e.g. 291" value={codingForm.current_drg} onChange={e => setCF({ ...codingForm, current_drg: e.target.value })} />
            </div>
            <button onClick={handleCoding} className="w-full bg-blue-600 text-white py-2 rounded-lg text-sm font-medium hover:bg-blue-700">Analyse Coding</button>
          </div>
          {codingResult && (
            <div className="mt-4 space-y-3">
              {codingResult.suggested_drg && <p className="text-sm"><strong>Suggested DRG:</strong> {codingResult.suggested_drg} (+${codingResult.estimated_revenue_impact?.toLocaleString()})</p>}
              {codingResult.missed_hcc_codes?.length > 0 && (
                <div>
                  <p className="text-xs font-medium text-gray-500 mb-1">Missed HCC Codes:</p>
                  {codingResult.missed_hcc_codes.map((h, i) => (
                    <div key={i} className="text-xs bg-amber-50 text-amber-800 px-3 py-1.5 rounded-lg mb-1">{h}</div>
                  ))}
                </div>
              )}
              {codingResult.recommendations?.map((r, i) => <p key={i} className="text-xs text-blue-700 bg-blue-50 px-3 py-1.5 rounded-lg">{r}</p>)}
            </div>
          )}
        </Card>

        <Card title="Case Cost Analysis">
          <div className="space-y-3">
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">DRG</label>
                <input className="w-full border rounded-lg px-3 py-2 text-sm" value={costForm.drg} onChange={e => setCostF({ ...costForm, drg: e.target.value })} />
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">Actual LOS (days)</label>
                <input type="number" className="w-full border rounded-lg px-3 py-2 text-sm" value={costForm.actual_los} onChange={e => setCostF({ ...costForm, actual_los: e.target.value })} />
              </div>
            </div>
            <div className="grid grid-cols-3 gap-2">
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">Supply cost ($)</label>
                <input type="number" className="w-full border rounded-lg px-3 py-2 text-sm" value={costForm.supply_cost} onChange={e => setCostF({ ...costForm, supply_cost: e.target.value })} />
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">Pharmacy cost ($)</label>
                <input type="number" className="w-full border rounded-lg px-3 py-2 text-sm" value={costForm.pharmacy_cost} onChange={e => setCostF({ ...costForm, pharmacy_cost: e.target.value })} />
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">Labour cost ($)</label>
                <input type="number" className="w-full border rounded-lg px-3 py-2 text-sm" value={costForm.labour_cost} onChange={e => setCostF({ ...costForm, labour_cost: e.target.value })} />
              </div>
            </div>
            <button onClick={handleCost} className="w-full bg-blue-600 text-white py-2 rounded-lg text-sm font-medium hover:bg-blue-700">Analyse Cost</button>
          </div>
          {costResult && (
            <div className="mt-4 space-y-2 text-sm">
              <div className="grid grid-cols-2 gap-2">
                <div className="bg-gray-50 p-3 rounded-lg"><p className="text-xs text-gray-500">Expected LOS</p><p className="font-bold">{costResult.expected_los} days</p></div>
                <div className="bg-gray-50 p-3 rounded-lg"><p className="text-xs text-gray-500">Actual LOS</p><p className="font-bold">{costResult.actual_los} days</p></div>
                <div className="bg-gray-50 p-3 rounded-lg"><p className="text-xs text-gray-500">Total Cost</p><p className="font-bold">${costResult.total_cost?.toLocaleString()}</p></div>
                <div className={`p-3 rounded-lg ${costResult.excess_cost > 0 ? "bg-red-50" : "bg-green-50"}`}><p className="text-xs text-gray-500">Excess Cost</p><p className="font-bold">${costResult.excess_cost?.toLocaleString()}</p></div>
              </div>
            </div>
          )}
        </Card>
      </div>

      {readmCost && (
        <Card title="Readmission Financial Impact">
          <div className="grid grid-cols-3 gap-4 text-center">
            <div className="p-4 bg-red-50 rounded-xl"><p className="text-xs text-gray-500 mb-1">Direct Cost</p><p className="text-2xl font-bold text-red-700">${(readmCost.direct_cost / 1000).toFixed(0)}K</p></div>
            <div className="p-4 bg-amber-50 rounded-xl"><p className="text-xs text-gray-500 mb-1">CMS Penalty</p><p className="text-2xl font-bold text-amber-700">${(readmCost.cms_penalty_estimate / 1000).toFixed(0)}K</p></div>
            <div className="p-4 bg-slate-100 rounded-xl"><p className="text-xs text-gray-500 mb-1">Total Impact</p><p className="text-2xl font-bold text-slate-800">${(readmCost.total_financial_impact / 1000).toFixed(0)}K</p></div>
          </div>
        </Card>
      )}
    </PageShell>
  );
}
