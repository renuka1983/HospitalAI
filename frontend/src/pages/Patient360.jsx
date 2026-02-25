import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { UserRoundSearch, RefreshCw } from "lucide-react";
import PageShell from "../components/PageShell";
import Card from "../components/Card";
import ModuleNote from "../components/ModuleNote";
import AlertBadge from "../components/AlertBadge";
import { patientsAPI } from "../api/client";
import { useTimeFilter } from "../components/TimeFilterContext";

function riskToSeverity(value) {
  if (value >= 0.7) return "RED";
  if (value >= 0.4) return "YELLOW";
  return "GREEN";
}

export default function Patient360() {
  const { days, from, to } = useTimeFilter();
  const [searchParams] = useSearchParams();
  const requestedPatientId = searchParams.get("patient_id") || "";
  const [patients, setPatients] = useState([]);
  const [selectedId, setSelectedId] = useState("");
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    patientsAPI
      .list()
      .then((res) => {
        const list = res.data || [];
        setPatients(list);
        if (list.length === 0) return;
        const requestedExists = requestedPatientId && list.some((p) => p.patient_id === requestedPatientId);
        setSelectedId(requestedExists ? requestedPatientId : list[0].patient_id);
      })
      .catch(() => setPatients([]));
  }, [requestedPatientId]);

  useEffect(() => {
    if (!selectedId) return;
    setLoading(true);
    setError("");
    patientsAPI
      .quick360(selectedId, { days, from, to })
      .then((res) => setData(res.data))
      .catch((err) => {
        setError(err.response?.data?.detail || err.message || "Failed to load patient 360 data");
        setData(null);
      })
      .finally(() => setLoading(false));
  }, [selectedId, days, from, to]);

  const patientName = useMemo(() => {
    if (!data?.patient) return "";
    return `${data.patient.first_name || ""} ${data.patient.last_name || ""}`.trim();
  }, [data]);

  return (
    <PageShell title="Patient 360 Quick View">
      <ModuleNote
        about="Patient 360 provides a complete longitudinal snapshot for one patient: historical vitals trend, medications and refill behavior, adherence, encounter history, allergies, SDOH, mental health screening, outreach campaigns, alerts, care team, and risk predictions."
        dataSource="Data is assembled from patient registry, monitoring, engagement, population-health and operational records. In this demo environment, historical and longitudinal slices are generated from available patient records."
        instructions="Select a patient from the dropdown to instantly load the complete 360 profile. Use the charts for trend review and tables for medication, encounter, campaign, and alerts history."
      />

      <Card
        title="Select Patient"
        actions={
          <button
            type="button"
            onClick={() => {
              if (!selectedId) return;
              setLoading(true);
              patientsAPI.quick360(selectedId, { days, from, to })
                .then((res) => setData(res.data))
                .catch((err) => setError(err.response?.data?.detail || err.message || "Refresh failed"))
                .finally(() => setLoading(false));
            }}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-gray-300 text-xs font-medium hover:bg-gray-50"
          >
            <RefreshCw size={12} />
            Refresh
          </button>
        }
      >
        <div className="flex flex-wrap items-center gap-3">
          <UserRoundSearch size={16} className="text-blue-600" />
          <select
            value={selectedId}
            onChange={(e) => setSelectedId(e.target.value)}
            className="px-3 py-2 rounded-lg border border-gray-300 text-sm min-w-[280px]"
          >
            {patients.map((p) => (
              <option key={p.patient_id} value={p.patient_id}>
                {p.label}
              </option>
            ))}
          </select>
          {loading && <span className="text-xs text-gray-500">Loading...</span>}
          {data?.patient && (
            <span className="text-sm text-gray-700">
              {patientName} (MRN: {data.patient.mrn})
            </span>
          )}
        </div>
        {error && (
          <div className="mt-3 rounded-lg bg-red-50 border border-red-200 px-3 py-2 text-sm text-red-700">
            {error}
          </div>
        )}
      </Card>

      {data && (
        <div className="mt-6 space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
            <Card title="Predictions">
              <div className="space-y-2 text-sm">
                <div className="flex items-center justify-between">
                  <span>Readmission</span>
                  <AlertBadge severity={riskToSeverity(data.predictions.readmission_risk)}>
                    {(data.predictions.readmission_risk * 100).toFixed(0)}%
                  </AlertBadge>
                </div>
                <div className="flex items-center justify-between">
                  <span>Sepsis</span>
                  <AlertBadge severity={riskToSeverity(data.predictions.sepsis_risk)}>
                    {(data.predictions.sepsis_risk * 100).toFixed(0)}%
                  </AlertBadge>
                </div>
                <div className="flex items-center justify-between">
                  <span>Bed Fall Risk</span>
                  <AlertBadge severity={riskToSeverity(data.predictions.bed_fall_risk || 0)}>
                    {((data.predictions.bed_fall_risk || 0) * 100).toFixed(0)}%
                  </AlertBadge>
                </div>
                <div className="flex items-center justify-between">
                  <span>Adherence Risk</span>
                  <AlertBadge severity={riskToSeverity(data.predictions.adherence_risk)}>
                    {(data.predictions.adherence_risk * 100).toFixed(0)}%
                  </AlertBadge>
                </div>
                <div className="flex items-center justify-between">
                  <span>Predicted LOS</span>
                  <span className="font-semibold text-blue-700">{data.predictions.predicted_los_days} days</span>
                </div>
              </div>
            </Card>

            <Card title="Care Team" className="lg:col-span-3">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-sm">
                <div className="p-3 rounded-lg bg-blue-50 border border-blue-100">
                  <p className="text-xs text-gray-500">PCP</p>
                  <p className="font-semibold text-gray-800">{data.care_team.pcp}</p>
                </div>
                <div className="md:col-span-2 p-3 rounded-lg bg-gray-50 border border-gray-100">
                  <p className="text-xs text-gray-500 mb-1">Attending Doctors</p>
                  <div className="flex flex-wrap gap-2">
                    {data.care_team.attending_doctors.map((doc) => (
                      <span key={doc} className="px-2 py-1 rounded-full text-xs bg-slate-100 border border-slate-200">
                        {doc}
                      </span>
                    ))}
                  </div>
                </div>
              </div>
            </Card>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card title="Vitals Trend (14 days)">
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={data.vitals_trend}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                    <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Line type="monotone" dataKey="heart_rate" stroke="#ef4444" strokeWidth={2} dot={false} />
                    <Line type="monotone" dataKey="systolic_bp" stroke="#3b82f6" strokeWidth={2} dot={false} />
                    <Line type="monotone" dataKey="oxygen_saturation" stroke="#10b981" strokeWidth={2} dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </Card>

            <Card title="Medication Refill & Adherence Trend">
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={data.adherence_trend}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                    <XAxis dataKey="month" tick={{ fontSize: 11 }} />
                    <YAxis tick={{ fontSize: 11 }} domain={[0, 1]} />
                    <Tooltip formatter={(v) => (typeof v === "number" ? `${(v * 100).toFixed(0)}%` : v)} />
                    <Line type="monotone" dataKey="adherence_rate" stroke="#8b5cf6" strokeWidth={2} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </Card>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card title="Medication History">
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b text-left text-gray-500">
                      <th className="pb-2">Medication</th>
                      <th>Prescribed</th>
                      <th>Last Refill</th>
                      <th>Refills</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.medication_history.map((m) => (
                      <tr key={m.name} className="border-b">
                        <td className="py-2 font-medium">{m.name}</td>
                        <td>{m.prescribed_date}</td>
                        <td>{m.last_refill_date}</td>
                        <td>{m.refill_count}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>

            <Card title="Encounter History">
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b text-left text-gray-500">
                      <th className="pb-2">Date</th>
                      <th>Type</th>
                      <th>Reason</th>
                      <th>Doctor</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.encounter_history.map((e) => (
                      <tr key={e.encounter_id} className="border-b">
                        <td className="py-2">{e.date}</td>
                        <td>{e.type}</td>
                        <td>{e.reason}</td>
                        <td>{e.attending_doctor}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <Card title="Allergies">
              <div className="space-y-2">
                {data.clinical_summary.allergies.map((a) => (
                  <div key={`${a.allergen}-${a.reaction}`} className="p-2 rounded-lg bg-red-50 border border-red-100 text-sm">
                    <p className="font-medium">{a.allergen}</p>
                    <p className="text-xs text-gray-600">{a.reaction}</p>
                    <p className="text-xs text-red-700">{a.severity}</p>
                  </div>
                ))}
              </div>
            </Card>

            <Card title="SDOH">
              <div className="space-y-2 text-sm">
                <p><strong>Housing:</strong> {data.sdoh.housing_stable ? "Stable" : "Unstable"}</p>
                <p><strong>Food Security:</strong> {data.sdoh.food_secure ? "Secure" : "Insecure"}</p>
                <p><strong>Transport Access:</strong> {data.sdoh.transportation_access ? "Available" : "Limited"}</p>
                <p><strong>Social Isolation:</strong> {data.sdoh.social_isolation ? "Yes" : "No"}</p>
                <p><strong>Health Literacy:</strong> {data.sdoh.health_literacy}</p>
              </div>
            </Card>

            <Card title="Mental Health">
              <div className="space-y-2 text-sm">
                <p><strong>Tool:</strong> {data.mental_health.screening_tool}</p>
                <p><strong>Last Score:</strong> {data.mental_health.last_score}</p>
                <p><strong>Risk Level:</strong> {data.mental_health.risk_level}</p>
                <p><strong>Last Screened:</strong> {data.mental_health.last_screened_date}</p>
              </div>
            </Card>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card title="Campaigns Sent">
              <div className="space-y-2">
                {data.campaigns_sent.map((c, idx) => (
                  <div key={`${c.campaign_name}-${idx}`} className="p-3 rounded-lg bg-indigo-50 border border-indigo-100 text-sm">
                    <p className="font-medium text-indigo-800">{c.campaign_name}</p>
                    <p className="text-xs text-gray-600">{c.date} • {c.channel} • {c.status}</p>
                  </div>
                ))}
              </div>
            </Card>
            <Card title="Alerts Sent">
              <div className="space-y-2">
                {data.alerts_sent.map((a, idx) => (
                  <div key={`${a.date}-${idx}`} className="p-3 rounded-lg bg-amber-50 border border-amber-100 text-sm">
                    <div className="flex items-center justify-between">
                      <p className="font-medium text-gray-800">{a.message}</p>
                      <AlertBadge severity={a.severity}>{a.severity}</AlertBadge>
                    </div>
                    <p className="text-xs text-gray-600 mt-1">{a.date} • {a.channel}</p>
                  </div>
                ))}
              </div>
            </Card>
          </div>

          <Card title="Actuals vs Predictions">
            {Array.isArray(data.actual_vs_prediction) && data.actual_vs_prediction.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b text-left text-gray-500">
                      <th className="pb-2">Task</th>
                      <th>Predicted</th>
                      <th>Actual</th>
                      <th>Error</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.actual_vs_prediction.map((row) => (
                      <tr key={row.task_name} className="border-b">
                        <td className="py-2 font-medium">{row.task_name}</td>
                        <td>{row.predicted_value?.toFixed ? row.predicted_value.toFixed(3) : row.predicted_value}</td>
                        <td>{row.actual_value?.toFixed ? row.actual_value.toFixed(3) : row.actual_value ?? "Pending"}</td>
                        <td>{row.error_value ?? "—"}</td>
                        <td>
                          {row.is_correct === null || row.is_correct === undefined ? (
                            <span className="text-xs text-gray-500">Regression</span>
                          ) : (
                            <AlertBadge severity={row.is_correct ? "GREEN" : "RED"}>
                              {row.is_correct ? "Correct" : "Mismatch"}
                            </AlertBadge>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-sm text-gray-500">No comparison records yet.</p>
            )}
          </Card>
        </div>
      )}
    </PageShell>
  );
}
