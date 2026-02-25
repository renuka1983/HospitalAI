import { useEffect, useMemo, useState } from "react";
import PageShell from "../components/PageShell";
import Card from "../components/Card";
import ModuleNote from "../components/ModuleNote";
import { mlAPI } from "../api/client";
import { useAuth } from "../components/AuthContext";
import { useTimeFilter } from "../components/TimeFilterContext";

function formatTs(ts) {
  if (!ts) return "—";
  const date = new Date(ts);
  return Number.isNaN(date.getTime()) ? "—" : date.toLocaleString();
}

function metricSummary(metrics) {
  if (!metrics || typeof metrics !== "object") return "—";
  return Object.entries(metrics)
    .map(([k, v]) => `${k}: ${typeof v === "number" ? v.toFixed(4) : String(v)}`)
    .join(" | ");
}

export default function MLModelOps() {
  const { hasRole } = useAuth();
  const { days, from, to, label, key: timeFilterKey } = useTimeFilter();
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [training, setTraining] = useState(false);
  const [taskTraining, setTaskTraining] = useState({});

  const load = () => {
    setLoading(true);
    setError("");
    const dynamicLimit = Math.max(10, Math.min(200, days || 30));
    mlAPI
      .opsSummary(dynamicLimit, { days, from, to })
      .then((res) => setSummary(res.data))
      .catch((err) => setError(err.response?.data?.detail || err.message || "Failed to load ML operations summary"))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [timeFilterKey]);

  const taskRows = useMemo(() => summary?.tasks || [], [summary]);
  const logs = summary?.logs || { training_runs: [], prediction_runs: [], prediction_jobs: [] };

  if (!hasRole("super_admin", "admin", "it_admin")) {
    return (
      <PageShell title="ML Model Operations">
        <div className="rounded-lg bg-amber-50 border border-amber-200 p-4 text-amber-800">
          You do not have permission to access this page.
        </div>
      </PageShell>
    );
  }

  return (
    <PageShell title="ML Model Operations">
      <div className="space-y-6">
        <ModuleNote
          about="This module tracks model training outcomes and prediction execution for each ML task across the platform."
          dataSource="Data is read from ML registry tables (model registry, predictions, and prediction jobs) maintained by backend training and event workflows."
          instructions={`Use Refresh to reload current logs, Run Training for full retrain, or Train per task. Review champion version, best metrics, run status, and drift alerts. Log sections follow selected time window (${label}).`}
        />

        {error && (
          <div className="rounded-lg bg-red-50 border border-red-200 px-4 py-2 text-sm text-red-700">
            {error}
          </div>
        )}

        <Card
          title="Training Outcomes by Module"
          actions={
            <>
              <button
                type="button"
                onClick={load}
                className="px-3 py-1.5 rounded-lg border border-gray-300 text-xs font-medium hover:bg-gray-50"
              >
                Refresh
              </button>
              <button
                type="button"
                disabled={training}
                onClick={() => {
                  setTraining(true);
                  mlAPI
                    .trainAll()
                    .then(() => load())
                    .catch((err) => setError(err.response?.data?.detail || err.message || "Training failed"))
                    .finally(() => setTraining(false));
                }}
                className="px-3 py-1.5 rounded-lg bg-blue-600 text-white text-xs font-medium hover:bg-blue-700 disabled:opacity-50"
              >
                {training ? "Training..." : "Run Training"}
              </button>
            </>
          }
        >
          {loading ? (
            <div className="text-sm text-gray-500">Loading training summary...</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="border-b border-gray-200 text-left">
                  <tr>
                    <th className="py-2 pr-3">Task</th>
                    <th className="py-2 pr-3">Best Model</th>
                    <th className="py-2 pr-3">Champion Version</th>
                    <th className="py-2 pr-3">Best Metrics</th>
                    <th className="py-2 pr-3">Training Runs</th>
                    <th className="py-2 pr-3">Predictions</th>
                    <th className="py-2 pr-3">Run Status</th>
                    <th className="py-2 pr-3">Open Drift</th>
                    <th className="py-2 pr-3">Last Trained</th>
                    <th className="py-2 pr-3">Last Prediction</th>
                    <th className="py-2 pr-3">Action</th>
                  </tr>
                </thead>
                <tbody>
                  {taskRows.map((row) => (
                    <tr key={row.task_name} className="border-b border-gray-100">
                      <td className="py-2 pr-3 font-medium text-gray-800">{row.task_name}</td>
                      <td className="py-2 pr-3 text-gray-700">
                        {row.champion_model_name ? `${row.champion_model_name} (${row.champion_model_family})` : "—"}
                      </td>
                      <td className="py-2 pr-3 text-gray-700">{row.champion_model_version || "—"}</td>
                      <td className="py-2 pr-3 text-gray-700">{metricSummary(row.best_metrics)}</td>
                      <td className="py-2 pr-3 text-gray-700">{row.training_run_count ?? 0}</td>
                      <td className="py-2 pr-3 text-gray-700">{row.prediction_count ?? 0}</td>
                      <td className="py-2 pr-3 text-gray-700">{row.latest_run_status || "—"}</td>
                      <td className="py-2 pr-3 text-gray-700">{row.open_drift_alerts ?? 0}</td>
                      <td className="py-2 pr-3 text-gray-700">{formatTs(row.last_trained_at)}</td>
                      <td className="py-2 pr-3 text-gray-700">{formatTs(row.last_prediction_at)}</td>
                      <td className="py-2 pr-3">
                        <button
                          type="button"
                          disabled={!!taskTraining[row.task_name]}
                          onClick={() => {
                            setTaskTraining((prev) => ({ ...prev, [row.task_name]: true }));
                            mlAPI
                              .trainOne(row.task_name)
                              .then(() => load())
                              .catch((err) => setError(err.response?.data?.detail || err.message || "Task training failed"))
                              .finally(() => {
                                setTaskTraining((prev) => ({ ...prev, [row.task_name]: false }));
                              });
                          }}
                          className="px-2 py-1 rounded-md bg-slate-100 border border-slate-300 text-xs hover:bg-slate-200 disabled:opacity-50"
                        >
                          {taskTraining[row.task_name] ? "Training..." : "Train"}
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {!taskRows.length && <div className="pt-4 text-sm text-gray-500">No task training data available.</div>}
            </div>
          )}
        </Card>

        <div className="grid grid-cols-1 xl:grid-cols-5 gap-6">
          <Card title="Training Run Logs">
            <div className="space-y-2 max-h-[380px] overflow-auto text-xs">
              {(logs.training_runs || []).map((row) => (
                <div key={row.run_id || row.model_id} className="p-2 rounded border border-gray-200 bg-gray-50">
                  <p className="font-semibold text-gray-800">{row.task_name}</p>
                  <p className="text-gray-600">Status: {row.status || "completed"}</p>
                  <p className="text-gray-500">Started: {formatTs(row.started_at || row.trained_at)}</p>
                </div>
              ))}
              {!(logs.training_runs || []).length && <p className="text-gray-500">No training logs.</p>}
            </div>
          </Card>

          <Card title="Prediction Run Logs">
            <div className="space-y-2 max-h-[380px] overflow-auto text-xs">
              {(logs.prediction_runs || []).map((row) => (
                <div key={row.prediction_id} className="p-2 rounded border border-gray-200 bg-gray-50">
                  <p className="font-semibold text-gray-800">{row.task_name}</p>
                  <p className="text-gray-600">Patient: {row.patient_id} • Value: {row.prediction_value}</p>
                  <p className="text-gray-500">Predicted: {formatTs(row.predicted_at)}</p>
                </div>
              ))}
              {!(logs.prediction_runs || []).length && <p className="text-gray-500">No prediction logs.</p>}
            </div>
          </Card>

          <Card title="Prediction Job Logs">
            <div className="space-y-2 max-h-[380px] overflow-auto text-xs">
              {(logs.prediction_jobs || []).map((row) => (
                <div key={row.job_id} className="p-2 rounded border border-gray-200 bg-gray-50">
                  <p className="font-semibold text-gray-800">{row.trigger_event}</p>
                  <p className="text-gray-600">Patient: {row.patient_id} • Status: {row.status}</p>
                  <p className="text-gray-500">Queued: {formatTs(row.queued_at)}</p>
                </div>
              ))}
              {!(logs.prediction_jobs || []).length && <p className="text-gray-500">No job logs.</p>}
            </div>
          </Card>

          <Card title="Model Versions">
            <div className="space-y-2 max-h-[380px] overflow-auto text-xs">
              {(logs.model_versions || []).map((row) => (
                <div key={row.model_version_id} className="p-2 rounded border border-gray-200 bg-gray-50">
                  <p className="font-semibold text-gray-800">{row.task_name}</p>
                  <p className="text-gray-600">{row.version} • {row.model_name}</p>
                  <p className="text-gray-500">Stage: {row.stage}</p>
                </div>
              ))}
              {!(logs.model_versions || []).length && <p className="text-gray-500">No model version logs.</p>}
            </div>
          </Card>

          <Card title="Drift Alerts">
            <div className="space-y-2 max-h-[380px] overflow-auto text-xs">
              {(logs.drift_alerts || []).map((row) => (
                <div key={row.alert_id} className="p-2 rounded border border-gray-200 bg-gray-50">
                  <p className="font-semibold text-gray-800">{row.task_name}</p>
                  <p className="text-gray-600">{row.drift_type} • score: {row.drift_score ?? "—"}</p>
                  <p className="text-gray-500">Status: {row.status} • {formatTs(row.triggered_at)}</p>
                </div>
              ))}
              {!(logs.drift_alerts || []).length && <p className="text-gray-500">No drift alerts.</p>}
            </div>
          </Card>
        </div>
      </div>
    </PageShell>
  );
}
