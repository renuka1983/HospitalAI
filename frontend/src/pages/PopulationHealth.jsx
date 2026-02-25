import { useState } from "react";
import PageShell from "../components/PageShell";
import Card from "../components/Card";
import ModuleNote from "../components/ModuleNote";
import PatientSelector from "../components/PatientSelector";
import { populationAPI } from "../api/client";
import { Megaphone, Layers, Pencil } from "lucide-react";
import { useTimeFilter } from "../components/TimeFilterContext";

const SAMPLE_STRATIFY = {
  patients: [
    { patient_id: "P1", risk_score: 85, conditions: ["Diabetes", "CHF"] },
    { patient_id: "P2", risk_score: 45, conditions: ["Hypertension"] },
    { patient_id: "P3", risk_score: 92, conditions: ["COPD", "Diabetes"] },
    { patient_id: "P4", risk_score: 20, conditions: [] },
    { patient_id: "P5", risk_score: 68, conditions: ["Hypertension", "Obesity"] },
  ],
};

export default function PopulationHealth() {
  const { days, from, to } = useTimeFilter();
  const [sdohForm, setSdohForm] = useState({
    patient_id: "P001",
    housing_stable: true,
    food_secure: true,
    transportation_access: true,
    social_isolation: false,
    health_literacy: "adequate",
  });
  const [sdohResult, setSdohResult] = useState(null);
  const [sdohLoading, setSdohLoading] = useState(false);

  const [campaignForm, setCampaignForm] = useState({
    target_population: "Diabetic patients, A1C > 9",
    campaign_type: "chronic_management",
    channel: "sms",
    message: "Reminder: Schedule your quarterly lab work.",
    target_count: 500,
  });
  const [campaignResult, setCampaignResult] = useState(null);
  const [campaignLoading, setCampaignLoading] = useState(false);

  const [stratifyResult, setStratifyResult] = useState(null);
  const [stratifyLoading, setStratifyLoading] = useState(false);
  const [patientLocked, setPatientLocked] = useState(false);

  const handleSdohSubmit = async (e) => {
    e.preventDefault();
    setSdohLoading(true);
    setSdohResult(null);
    try {
      const { data } = await populationAPI.assessSDOH(sdohForm, { days, from, to });
      setSdohResult(data);
    } catch (err) {
      setSdohResult({ error: err.response?.data?.message || err.message });
    } finally {
      setSdohLoading(false);
    }
  };

  const handleCampaignSubmit = async (e) => {
    e.preventDefault();
    setCampaignLoading(true);
    setCampaignResult(null);
    try {
      const { data } = await populationAPI.createCampaign(campaignForm, { days, from, to });
      setCampaignResult(data);
    } catch (err) {
      setCampaignResult({ error: err.response?.data?.message || err.message });
    } finally {
      setCampaignLoading(false);
    }
  };

  const handleStratifyRun = async () => {
    setStratifyLoading(true);
    setStratifyResult(null);
    try {
      const { data } = await populationAPI.stratify(SAMPLE_STRATIFY, { days, from, to });
      setStratifyResult(data);
    } catch (err) {
      setStratifyResult({ error: err.response?.data?.message || err.message });
    } finally {
      setStratifyLoading(false);
    }
  };

  return (
    <PageShell title="Population Health">
      <div className="space-y-6">
        <ModuleNote
          about="Population Health Management focuses on community-level health improvement through three capabilities: Social Determinants of Health (SDOH) assessment identifies patients with housing, food, transportation, or social isolation barriers and generates referral recommendations. Outreach Campaigns enable targeted health initiatives (screenings, education, chronic disease management). Population Stratification segments patients into risk tiers for proactive care management."
          dataSource="SDOH data is collected during patient intake interviews and community health assessments. Stratification uses aggregated risk scores and condition lists from the EHR across the entire patient panel. Campaign data is managed by population health coordinators."
          instructions="SDOH Assessment: enter a Patient ID, toggle the social determinant checkboxes (housing stable, food secure, transportation access, social isolation), select health literacy level, and click 'Assess'. The system returns the number of risk factors and recommended community referrals. Outreach Campaign: define the target population, choose campaign type and channel, write a message, set the target count, and click 'Create'. Stratification: click 'Run Stratification' to classify a sample of 5 patients into risk tiers (Critical/High/Moderate/Low) with recommended programs."
        />
        <PatientSelector
          onPatientLoaded={(data) => {
            if (data) {
              setSdohForm({
                patient_id: data.patient_id,
                housing_stable: data.housing_stable ?? true,
                food_secure: data.food_secure ?? true,
                transportation_access: data.transportation_access ?? true,
                social_isolation: data.social_isolation ?? false,
                health_literacy: data.health_literacy || "adequate",
              });
              setPatientLocked(true);
              setSdohResult(null);
            } else {
              setPatientLocked(false);
            }
          }}
        />
        {patientLocked && (
          <button
            type="button"
            onClick={() => setPatientLocked(false)}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-white border border-indigo-300 text-indigo-700 hover:bg-indigo-50 mb-4"
          >
            <Pencil size={12} /> Edit patient data
          </button>
        )}
        <Card title="SDOH Assessment">
          <form onSubmit={handleSdohSubmit} className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Patient ID</label>
                <input
                  type="text"
                  value={sdohForm.patient_id}
                  onChange={(e) => setSdohForm((p) => ({ ...p, patient_id: e.target.value }))}
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Health literacy</label>
                <select
                  value={sdohForm.health_literacy}
                  onChange={(e) => setSdohForm((p) => ({ ...p, health_literacy: e.target.value }))}
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                >
                  <option value="adequate">Adequate</option>
                  <option value="low">Low</option>
                  <option value="high">High</option>
                </select>
              </div>
              <div className="md:col-span-2 flex flex-wrap gap-6">
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={sdohForm.housing_stable}
                    onChange={(e) => setSdohForm((p) => ({ ...p, housing_stable: e.target.checked }))}
                    className="rounded border-gray-300"
                  />
                  <span className="text-sm text-gray-700">Housing stable</span>
                </label>
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={sdohForm.food_secure}
                    onChange={(e) => setSdohForm((p) => ({ ...p, food_secure: e.target.checked }))}
                    className="rounded border-gray-300"
                  />
                  <span className="text-sm text-gray-700">Food secure</span>
                </label>
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={sdohForm.transportation_access}
                    onChange={(e) => setSdohForm((p) => ({ ...p, transportation_access: e.target.checked }))}
                    className="rounded border-gray-300"
                  />
                  <span className="text-sm text-gray-700">Transportation access</span>
                </label>
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={sdohForm.social_isolation}
                    onChange={(e) => setSdohForm((p) => ({ ...p, social_isolation: e.target.checked }))}
                    className="rounded border-gray-300"
                  />
                  <span className="text-sm text-gray-700">Social isolation</span>
                </label>
              </div>
            </div>
            <button
              type="submit"
              disabled={sdohLoading}
              className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-50"
            >
              {sdohLoading ? "Assessing…" : "Assess SDOH"}
            </button>
          </form>
          {sdohResult && (
            <div className="mt-6 pt-6 border-t border-gray-100">
              {sdohResult.error ? (
                <p className="text-red-600 text-sm">{sdohResult.error}</p>
              ) : (
                <>
                  <div className="flex items-center gap-4 mb-4">
                    <span className="text-4xl font-bold text-gray-900">{sdohResult.sdoh_risk_count ?? 0}</span>
                    <span className="text-gray-600">SDOH risk factors</span>
                  </div>
                  {(sdohResult.referrals ?? []).length > 0 && (
                    <div>
                      <p className="text-sm font-medium text-gray-700 mb-2">Referrals</p>
                      <ul className="list-disc list-inside text-sm text-gray-600 space-y-1">
                        {sdohResult.referrals.map((r, i) => (
                          <li key={i}>{typeof r === "string" ? r : r.name ?? r.type ?? JSON.stringify(r)}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </>
              )}
            </div>
          )}
        </Card>

        <Card title="Outreach Campaign">
          <form onSubmit={handleCampaignSubmit} className="space-y-4">
            <div className="grid grid-cols-1 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Target population</label>
                <input
                  type="text"
                  value={campaignForm.target_population}
                  onChange={(e) => setCampaignForm((p) => ({ ...p, target_population: e.target.value }))}
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                />
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Campaign type</label>
                  <select
                    value={campaignForm.campaign_type}
                    onChange={(e) => setCampaignForm((p) => ({ ...p, campaign_type: e.target.value }))}
                    className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                  >
                    <option value="screening">Screening</option>
                    <option value="education">Education</option>
                    <option value="chronic_management">Chronic management</option>
                    <option value="wellness">Wellness</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Channel</label>
                  <select
                    value={campaignForm.channel}
                    onChange={(e) => setCampaignForm((p) => ({ ...p, channel: e.target.value }))}
                    className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                  >
                    <option value="sms">SMS</option>
                    <option value="email">Email</option>
                    <option value="phone">Phone</option>
                    <option value="mail">Mail</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Message</label>
                <textarea
                  value={campaignForm.message}
                  onChange={(e) => setCampaignForm((p) => ({ ...p, message: e.target.value }))}
                  rows={3}
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Target count</label>
                <input
                  type="number"
                  min={0}
                  value={campaignForm.target_count}
                  onChange={(e) => setCampaignForm((p) => ({ ...p, target_count: +e.target.value }))}
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm max-w-[200px]"
                />
              </div>
            </div>
            <button
              type="submit"
              disabled={campaignLoading}
              className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-50"
            >
              {campaignLoading ? "Creating…" : "Create Campaign"}
            </button>
          </form>
          {campaignResult && (
            <div className="mt-4 pt-4 border-t border-gray-100">
              {campaignResult.error ? (
                <p className="text-red-600 text-sm">{campaignResult.error}</p>
              ) : (
                <p className="text-sm text-gray-700 flex items-center gap-2">
                  <Megaphone size={18} /> Campaign ID: <span className="font-mono font-semibold">{campaignResult.campaign_id ?? campaignResult.id ?? "—"}</span>
                </p>
              )}
            </div>
          )}
        </Card>

        <Card title="Population Stratification">
          <p className="text-sm text-gray-600 mb-4">Run with sample data (5 patients with varying risk scores and conditions).</p>
          <button
            type="button"
            onClick={handleStratifyRun}
            disabled={stratifyLoading}
            className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-50 flex items-center gap-2"
          >
            <Layers size={18} /> {stratifyLoading ? "Running…" : "Run Stratification"}
          </button>
          {stratifyResult && (
            <div className="mt-6 pt-6 border-t border-gray-100">
              {stratifyResult.error ? (
                <p className="text-red-600 text-sm">{stratifyResult.error}</p>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                  {(stratifyResult.segments ?? stratifyResult.tiers ?? []).map((seg, i) => (
                    <div
                      key={i}
                      className={`p-4 rounded-xl border-2 ${
                        (seg.risk_tier ?? seg.tier ?? "").toLowerCase().includes("high") || (seg.risk_tier ?? seg.tier) === "critical"
                          ? "border-red-200 bg-red-50"
                          : (seg.risk_tier ?? seg.tier) === "medium"
                          ? "border-amber-200 bg-amber-50"
                          : "border-emerald-200 bg-emerald-50"
                      }`}
                    >
                      <p className="text-xs font-semibold uppercase tracking-wide text-gray-600">
                        {seg.risk_tier ?? seg.tier ?? "Segment"}
                      </p>
                      <p className="text-2xl font-bold text-gray-900 mt-1">{seg.count ?? seg.patient_count ?? 0}</p>
                      <p className="text-sm text-gray-600 mt-1">Avg score: {seg.avg_score ?? seg.average_risk ?? "—"}</p>
                      {seg.programs && seg.programs.length > 0 && (
                        <ul className="mt-2 text-xs text-gray-600 list-disc list-inside">
                          {seg.programs.map((p, j) => (
                            <li key={j}>{p}</li>
                          ))}
                        </ul>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </Card>
      </div>
    </PageShell>
  );
}
