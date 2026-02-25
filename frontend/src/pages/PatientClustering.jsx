import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { PieChart, Pie, Cell, Tooltip, Legend, ResponsiveContainer } from "recharts";
import PageShell from "../components/PageShell";
import Card from "../components/Card";
import ModuleNote from "../components/ModuleNote";
import { useTimeFilter } from "../components/TimeFilterContext";

import { clusteringAPI } from "../api/client";

const METHOD_OPTIONS = [
  { value: "kmeans", label: "K-Means" },
  { value: "hierarchical", label: "Hierarchical" },
  { value: "dbscan", label: "DBSCAN" },
];

const COLORS = ["#10b981", "#6366f1", "#0ea5e9", "#f59e0b", "#ec4899", "#8b5cf6", "#ef4444"];

export default function PatientClustering() {
  const navigate = useNavigate();
  const { days, from, to } = useTimeFilter();
  const [method, setMethod] = useState("kmeans");
  const [clusters, setClusters] = useState([]);
  const [selectedClusterId, setSelectedClusterId] = useState(null);
  const [clusterPatients, setClusterPatients] = useState([]);
  const [lastRefreshedAt, setLastRefreshedAt] = useState("");
  const [silhouette, setSilhouette] = useState(null);
  const [loading, setLoading] = useState(false);
  const [patientsLoading, setPatientsLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    setLoading(true);
    setError("");
    setSelectedClusterId(null);
    setClusterPatients([]);
    clusteringAPI
      .getClusters(method, { days, from, to })
      .then((res) => {
        const payload = res.data || {};
        setClusters(payload.clusters || []);
        setLastRefreshedAt(payload.last_refreshed_at || "");
        setSilhouette(payload.silhouette_score ?? null);
      })
      .catch((err) => {
        setError(err.response?.data?.detail || err.message || "Failed to load clusters");
        setClusters([]);
      })
      .finally(() => setLoading(false));
  }, [method, days, from, to]);

  const pieData = useMemo(
    () =>
      clusters.map((c, idx) => ({
        cluster_id: c.cluster_id,
        name: `${c.name} (#${c.cluster_id})`,
        value: c.size,
        color: COLORS[idx % COLORS.length],
      })),
    [clusters]
  );

  const selectedCluster = useMemo(
    () => clusters.find((c) => Number(c.cluster_id) === Number(selectedClusterId)) || null,
    [clusters, selectedClusterId]
  );

  const loadClusterPatients = (clusterId) => {
    setSelectedClusterId(clusterId);
    setPatientsLoading(true);
    clusteringAPI
      .getClusterPatients(method, clusterId, { days, from, to })
      .then((res) => setClusterPatients(res.data?.patients || []))
      .catch(() => setClusterPatients([]))
      .finally(() => setPatientsLoading(false));
  };

  return (
    <PageShell title="Patient Clustering">
      <div className="space-y-6">
        <ModuleNote
          about="Patient Clustering segments the population using configurable methods (K-Means, Hierarchical, DBSCAN) so care teams can identify clinically similar groups and prioritize outreach."
          dataSource="This view uses patient-level longitudinal records from the backend patient registry and derived risk/utilization features. Clusters are refreshed daily and served from the latest snapshot."
          instructions="Choose a clustering method, click a cluster slice or row to drill down into patients, and click a patient row to open Patient 360 with that patient preselected."
        />

        <Card
          title="Cluster Distribution"
          actions={
            <div className="flex items-center gap-3">
              <label htmlFor="method" className="text-xs text-gray-600">
                Method
              </label>
              <select
                id="method"
                value={method}
                onChange={(e) => setMethod(e.target.value)}
                className="px-2 py-1 rounded-lg border border-gray-300 text-xs"
              >
                {METHOD_OPTIONS.map((m) => (
                  <option key={m.value} value={m.value}>
                    {m.label}
                  </option>
                ))}
              </select>
            </div>
          }
        >
          <div className="mb-3 text-xs text-gray-600">
            Last refreshed: {lastRefreshedAt ? new Date(lastRefreshedAt).toLocaleString() : "—"}
            {typeof silhouette === "number" ? ` • Silhouette: ${silhouette.toFixed(3)}` : ""}
          </div>
          <div className="h-80">
            {loading ? (
              <div className="h-full flex items-center justify-center text-sm text-gray-500">Loading clusters...</div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={pieData}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={100}
                    paddingAngle={2}
                    dataKey="value"
                    nameKey="name"
                    onClick={(entry) => loadClusterPatients(entry.cluster_id)}
                    label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                  >
                    {pieData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip formatter={(value, name) => [value, name]} contentStyle={{ borderRadius: 8, border: "1px solid #e5e7eb" }} />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            )}
          </div>
          {error && <p className="mt-3 text-sm text-red-700">{error}</p>}
        </Card>

        <Card title="Cluster Details">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-gray-200">
                  <th className="text-left py-3 px-4 font-semibold text-gray-800">Cluster</th>
                  <th className="text-left py-3 px-4 font-semibold text-gray-800">Count</th>
                  <th className="text-left py-3 px-4 font-semibold text-gray-800">Avg Age</th>
                  <th className="text-left py-3 px-4 font-semibold text-gray-800">Avg Risk</th>
                  <th className="text-left py-3 px-4 font-semibold text-gray-800">Avg LOS</th>
                </tr>
              </thead>
              <tbody>
                {clusters.map((row) => (
                  <tr
                    key={row.cluster_id}
                    className={`border-b border-gray-100 hover:bg-gray-50 cursor-pointer ${
                      Number(selectedClusterId) === Number(row.cluster_id) ? "bg-blue-50" : ""
                    }`}
                    onClick={() => loadClusterPatients(row.cluster_id)}
                  >
                    <td className="py-3 px-4 font-medium text-gray-800">
                      {row.name} <span className="text-xs text-gray-500">#{row.cluster_id}</span>
                    </td>
                    <td className="py-3 px-4 text-gray-600">{row.size}</td>
                    <td className="py-3 px-4 text-gray-600">{row.characteristics?.avg_age ?? "—"}</td>
                    <td className="py-3 px-4 text-gray-600">{row.characteristics?.avg_risk_score ?? "—"}</td>
                    <td className="py-3 px-4 text-gray-600">{row.characteristics?.avg_los ?? "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>

        {selectedCluster && (
          <Card title={`Patients in ${selectedCluster.name} (#${selectedCluster.cluster_id})`}>
            {patientsLoading ? (
              <p className="text-sm text-gray-500">Loading patients...</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-gray-200 text-left">
                      <th className="py-2 pr-3">Patient ID</th>
                      <th className="py-2 pr-3">Name</th>
                      <th className="py-2 pr-3">Age</th>
                      <th className="py-2 pr-3">Gender</th>
                      <th className="py-2 pr-3">Risk Tier</th>
                      <th className="py-2 pr-3">Chronic Conditions</th>
                      <th className="py-2 pr-3">Last Admission</th>
                      <th className="py-2 pr-3">LOS</th>
                      <th className="py-2 pr-3">Latest Vitals Score</th>
                    </tr>
                  </thead>
                  <tbody>
                    {clusterPatients.map((p) => (
                      <tr
                        key={p.patient_id}
                        className="border-b border-gray-100 hover:bg-gray-50 cursor-pointer"
                        onClick={() => navigate(`/patient-360?patient_id=${encodeURIComponent(p.patient_id)}`)}
                      >
                        <td className="py-2 pr-3 font-medium text-blue-700">{p.patient_id}</td>
                        <td className="py-2 pr-3">{p.name}</td>
                        <td className="py-2 pr-3">{p.age}</td>
                        <td className="py-2 pr-3">{p.gender}</td>
                        <td className="py-2 pr-3">{p.risk_tier}</td>
                        <td className="py-2 pr-3">{p.chronic_conditions}</td>
                        <td className="py-2 pr-3">{p.last_admission || "—"}</td>
                        <td className="py-2 pr-3">{p.los ?? "—"}</td>
                        <td className="py-2 pr-3">{p.latest_vitals_score}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Card>
        )}
      </div>
    </PageShell>
  );
}
