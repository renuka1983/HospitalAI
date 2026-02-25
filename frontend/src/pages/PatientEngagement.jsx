import { useState } from "react";
import PageShell from "../components/PageShell";
import Card from "../components/Card";
import StatCard from "../components/StatCard";
import AlertBadge from "../components/AlertBadge";
import ModuleNote from "../components/ModuleNote";
import PatientSelector from "../components/PatientSelector";
import { engagementAPI } from "../api/client";
import { PieChart, Pie, Cell, ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip } from "recharts";
import { BookOpen, MessageSquare, Pencil } from "lucide-react";
import { useTimeFilter } from "../components/TimeFilterContext";

const SAMPLE_ENGAGEMENT = {
  patient_id: "P001",
  portal_logins_30d: 12,
  kept_appointments: 8,
  total_appointments: 10,
  medication_fill_rate: 0.85,
  education_modules_completed: 3,
  education_modules_assigned: 5,
};

export default function PatientEngagement() {
  const { days, from, to } = useTimeFilter();
  const [engagementForm, setEngagementForm] = useState(SAMPLE_ENGAGEMENT);
  const [engagementResult, setEngagementResult] = useState(null);
  const [engagementLoading, setEngagementLoading] = useState(false);

  const [educationForm, setEducationForm] = useState({
    patient_id: "P001",
    diagnoses: "Diabetes, Hypertension",
    fall_risk: false,
    recent_surgery: false,
  });
  const [educationResult, setEducationResult] = useState(null);
  const [educationLoading, setEducationLoading] = useState(false);

  const [feedbackForm, setFeedbackForm] = useState({
    patient_id: "P001",
    survey_type: "Post-Discharge",
    communication: 5,
    cleanliness: 5,
    pain_management: 4,
    responsiveness: 5,
  });
  const [feedbackResult, setFeedbackResult] = useState(null);
  const [feedbackLoading, setFeedbackLoading] = useState(false);
  const [patientLocked, setPatientLocked] = useState(false);

  const handleEngagementSubmit = async (e) => {
    e.preventDefault();
    setEngagementLoading(true);
    setEngagementResult(null);
    try {
      const { data } = await engagementAPI.engagementScore(engagementForm, { days, from, to });
      setEngagementResult(data);
    } catch (err) {
      setEngagementResult({ error: err.response?.data?.message || err.message });
    } finally {
      setEngagementLoading(false);
    }
  };

  const handleEducationSubmit = async (e) => {
    e.preventDefault();
    setEducationLoading(true);
    setEducationResult(null);
    try {
      const { data } = await engagementAPI.education(educationForm, { days, from, to });
      setEducationResult(data);
    } catch (err) {
      setEducationResult({ error: err.response?.data?.message || err.message });
    } finally {
      setEducationLoading(false);
    }
  };

  const handleFeedbackSubmit = async (e) => {
    e.preventDefault();
    setFeedbackLoading(true);
    setFeedbackResult(null);
    try {
      const payload = {
        patient_id: feedbackForm.patient_id,
        survey_type: feedbackForm.survey_type,
        responses: {
          communication: feedbackForm.communication,
          cleanliness: feedbackForm.cleanliness,
          pain_management: feedbackForm.pain_management,
          responsiveness: feedbackForm.responsiveness,
        },
      };
      const { data } = await engagementAPI.feedback(payload, { days, from, to });
      setFeedbackResult(data);
    } catch (err) {
      setFeedbackResult({ error: err.response?.data?.message || err.message });
    } finally {
      setFeedbackLoading(false);
    }
  };

  const engagementBarData = engagementResult?.scores
    ? Object.entries(engagementResult.scores)
        .filter(([k]) => k !== "overall")
        .map(([name, value]) => ({ name: name.replace(/_/g, " "), value: Number(value) }))
    : [];

  return (
    <PageShell title="Patient Engagement">
      <div className="space-y-6">
        <ModuleNote
          about="The Patient Engagement module measures and improves how actively patients participate in their care. It calculates an Engagement Score from portal usage, appointment adherence, medication compliance, and education completion. It also recommends tailored educational materials based on diagnoses and risk factors, and collects structured patient satisfaction feedback."
          dataSource="Engagement metrics come from the patient portal (login counts), scheduling system (kept vs. total appointments), pharmacy system (medication fill rate), and the LMS (education module completion). Feedback data is from patient satisfaction surveys (HCAHPS-style)."
          instructions="Engagement Score: enter a Patient ID, number of portal logins in the last 30 days, kept and total appointments, medication fill rate (0 to 1), and education modules completed vs. assigned. Click 'Calculate Score' to see the overall engagement score, per-factor breakdown, and disengagement risk. Education: enter diagnoses (comma-separated) and toggle risk flags. Click 'Get Recommendations'. Feedback: rate communication, cleanliness, pain management, and responsiveness on a 1-5 scale. Click 'Submit Feedback'."
        />
        <PatientSelector
          onPatientLoaded={(data) => {
            if (data) {
              setEngagementForm({
                patient_id: data.patient_id,
                portal_logins_30d: data.portal_logins_30d ?? 0,
                kept_appointments: data.kept_appointments ?? 0,
                total_appointments: data.total_appointments ?? 0,
                medication_fill_rate: data.medication_fill_rate ?? 0,
                education_modules_completed: data.education_modules_completed ?? 0,
                education_modules_assigned: data.education_modules_assigned ?? 0,
              });
              setEducationForm((f) => ({ ...f, patient_id: data.patient_id, diagnoses: data.diagnoses || f.diagnoses }));
              setFeedbackForm((f) => ({ ...f, patient_id: data.patient_id }));
              setPatientLocked(true);
              setEngagementResult(null);
              setEducationResult(null);
              setFeedbackResult(null);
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
        <Card title="Engagement Score Calculator">
          <form onSubmit={handleEngagementSubmit} className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Patient ID</label>
                <input
                  type="text"
                  value={engagementForm.patient_id}
                  onChange={(e) => setEngagementForm((p) => ({ ...p, patient_id: e.target.value }))}
                  readOnly={patientLocked}
                  className={`w-full rounded-lg border border-gray-300 px-3 py-2 text-sm${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`}
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Portal logins (30d)</label>
                <input
                  type="number"
                  min={0}
                  value={engagementForm.portal_logins_30d}
                  onChange={(e) => setEngagementForm((p) => ({ ...p, portal_logins_30d: +e.target.value }))}
                  readOnly={patientLocked}
                  className={`w-full rounded-lg border border-gray-300 px-3 py-2 text-sm${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`}
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Kept appointments</label>
                <input
                  type="number"
                  min={0}
                  value={engagementForm.kept_appointments}
                  onChange={(e) => setEngagementForm((p) => ({ ...p, kept_appointments: +e.target.value }))}
                  readOnly={patientLocked}
                  className={`w-full rounded-lg border border-gray-300 px-3 py-2 text-sm${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`}
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Total appointments</label>
                <input
                  type="number"
                  min={0}
                  value={engagementForm.total_appointments}
                  onChange={(e) => setEngagementForm((p) => ({ ...p, total_appointments: +e.target.value }))}
                  readOnly={patientLocked}
                  className={`w-full rounded-lg border border-gray-300 px-3 py-2 text-sm${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`}
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Medication fill rate (0–1)</label>
                <input
                  type="number"
                  min={0}
                  max={1}
                  step={0.01}
                  value={engagementForm.medication_fill_rate}
                  onChange={(e) => setEngagementForm((p) => ({ ...p, medication_fill_rate: +e.target.value }))}
                  readOnly={patientLocked}
                  className={`w-full rounded-lg border border-gray-300 px-3 py-2 text-sm${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`}
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Education completed</label>
                <input
                  type="number"
                  min={0}
                  value={engagementForm.education_modules_completed}
                  onChange={(e) => setEngagementForm((p) => ({ ...p, education_modules_completed: +e.target.value }))}
                  readOnly={patientLocked}
                  className={`w-full rounded-lg border border-gray-300 px-3 py-2 text-sm${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`}
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Education assigned</label>
                <input
                  type="number"
                  min={0}
                  value={engagementForm.education_modules_assigned}
                  onChange={(e) => setEngagementForm((p) => ({ ...p, education_modules_assigned: +e.target.value }))}
                  readOnly={patientLocked}
                  className={`w-full rounded-lg border border-gray-300 px-3 py-2 text-sm${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`}
                />
              </div>
            </div>
            <button
              type="submit"
              disabled={engagementLoading}
              className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-50"
            >
              {engagementLoading ? "Calculating…" : "Calculate Score"}
            </button>
          </form>
          {engagementResult && (
            <div className="mt-6 pt-6 border-t border-gray-100">
              {engagementResult.error ? (
                <p className="text-red-600 text-sm">{engagementResult.error}</p>
              ) : (
                <>
                  <div className="flex flex-wrap items-start gap-6">
                    <div className="flex flex-col items-center">
                      <ResponsiveContainer width={140} height={140}>
                        <PieChart>
                          <Pie
                            data={[
                              { name: "Score", value: engagementResult.overall_score ?? 0, fill: "#2563eb" },
                              { name: "Remain", value: 100 - (engagementResult.overall_score ?? 0), fill: "#e5e7eb" },
                            ]}
                            cx="50%"
                            cy="50%"
                            innerRadius={45}
                            outerRadius={60}
                            startAngle={90}
                            endAngle={90 - (360 * (engagementResult.overall_score ?? 0)) / 100}
                            dataKey="value"
                            strokeWidth={0}
                          />
                        </PieChart>
                      </ResponsiveContainer>
                      <span className="text-2xl font-bold text-gray-800">{engagementResult.overall_score ?? 0}%</span>
                      <span className="text-xs text-gray-500">Overall</span>
                    </div>
                    <div className="flex-1 min-w-[200px]">
                      {engagementResult.risk_of_disengagement != null && (
                        <div className="mb-3">
                          <AlertBadge severity={engagementResult.risk_of_disengagement ? "RED" : "GREEN"}>
                            {engagementResult.risk_of_disengagement ? "Risk of disengagement" : "Engaged"}
                          </AlertBadge>
                        </div>
                      )}
                      {engagementBarData.length > 0 && (
                        <ResponsiveContainer width="100%" height={160}>
                          <BarChart data={engagementBarData} layout="vertical" margin={{ left: 0, right: 20 }}>
                            <XAxis type="number" domain={[0, 100]} />
                            <YAxis type="category" dataKey="name" width={100} tick={{ fontSize: 11 }} />
                            <Tooltip />
                            <Bar dataKey="value" fill="#2563eb" radius={[0, 4, 4, 0]} />
                          </BarChart>
                        </ResponsiveContainer>
                      )}
                    </div>
                  </div>
                </>
              )}
            </div>
          )}
        </Card>

        {/* Education Recommendations */}
        <Card title="Education Recommendations">
          <form onSubmit={handleEducationSubmit} className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Patient ID</label>
                <input
                  type="text"
                  value={educationForm.patient_id}
                  onChange={(e) => setEducationForm((p) => ({ ...p, patient_id: e.target.value }))}
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Diagnoses (comma-separated)</label>
                <input
                  type="text"
                  value={educationForm.diagnoses}
                  onChange={(e) => setEducationForm((p) => ({ ...p, diagnoses: e.target.value }))}
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                  placeholder="e.g. Diabetes, Hypertension"
                />
              </div>
              <div className="flex items-center gap-4">
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={educationForm.fall_risk}
                    onChange={(e) => setEducationForm((p) => ({ ...p, fall_risk: e.target.checked }))}
                    className="rounded border-gray-300"
                  />
                  <span className="text-sm text-gray-700">Fall risk</span>
                </label>
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={educationForm.recent_surgery}
                    onChange={(e) => setEducationForm((p) => ({ ...p, recent_surgery: e.target.checked }))}
                    className="rounded border-gray-300"
                  />
                  <span className="text-sm text-gray-700">Recent surgery</span>
                </label>
              </div>
            </div>
            <button
              type="submit"
              disabled={educationLoading}
              className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-50"
            >
              {educationLoading ? "Loading…" : "Get Recommendations"}
            </button>
          </form>
          {educationResult && (
            <div className="mt-6 pt-6 border-t border-gray-100">
              {educationResult.error ? (
                <p className="text-red-600 text-sm">{educationResult.error}</p>
              ) : (
                <div className="grid gap-3">
                  {(educationResult.materials ?? educationResult.recommendations ?? []).map((m, i) => (
                    <div
                      key={i}
                      className="p-4 rounded-lg border border-gray-200 bg-gray-50 flex items-start gap-3"
                    >
                      <BookOpen className="text-blue-600 shrink-0 mt-0.5" size={20} />
                      <div>
                        <p className="font-medium text-gray-900">{m.topic ?? m.title ?? "Material"}</p>
                        <p className="text-sm text-gray-600 mt-1">{m.summary ?? m.description ?? ""}</p>
                        {m.format && (
                          <span className="inline-block mt-2 text-xs text-gray-500 bg-white px-2 py-0.5 rounded">
                            {m.format}
                          </span>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </Card>

        {/* Patient Feedback */}
        <Card title="Patient Feedback">
          <form onSubmit={handleFeedbackSubmit} className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Patient ID</label>
                <input
                  type="text"
                  value={feedbackForm.patient_id}
                  onChange={(e) => setFeedbackForm((p) => ({ ...p, patient_id: e.target.value }))}
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Survey type</label>
                <input
                  type="text"
                  value={feedbackForm.survey_type}
                  onChange={(e) => setFeedbackForm((p) => ({ ...p, survey_type: e.target.value }))}
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                />
              </div>
              {["communication", "cleanliness", "pain_management", "responsiveness"].map((key) => (
                <div key={key}>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    {key.replace(/_/g, " ")} (1–5)
                  </label>
                  <select
                    value={feedbackForm[key]}
                    onChange={(e) => setFeedbackForm((p) => ({ ...p, [key]: +e.target.value }))}
                    className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                  >
                    {[1, 2, 3, 4, 5].map((n) => (
                      <option key={n} value={n}>{n}</option>
                    ))}
                  </select>
                </div>
              ))}
            </div>
            <button
              type="submit"
              disabled={feedbackLoading}
              className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-50"
            >
              {feedbackLoading ? "Submitting…" : "Submit Feedback"}
            </button>
          </form>
          {feedbackResult && (
            <div className="mt-6 pt-6 border-t border-gray-100">
              {feedbackResult.error ? (
                <p className="text-red-600 text-sm">{feedbackResult.error}</p>
              ) : (
                <div className="flex items-center gap-3">
                  <MessageSquare className="text-emerald-600" size={28} />
                  <div>
                    <p className="text-sm text-gray-500">Average score</p>
                    <p className="text-2xl font-bold text-emerald-700">
                      {feedbackResult.avg_score ?? feedbackResult.average_score ?? "—"}
                    </p>
                  </div>
                </div>
              )}
            </div>
          )}
        </Card>
      </div>
    </PageShell>
  );
}
