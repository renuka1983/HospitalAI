import { useState } from "react";
import PageShell from "../components/PageShell";
import Card from "../components/Card";
import AlertBadge from "../components/AlertBadge";
import ModuleNote from "../components/ModuleNote";
import { workforceAPI } from "../api/client";
import { UserPlus, BookOpen, ClipboardList, AlertTriangle } from "lucide-react";
import { useTimeFilter } from "../components/TimeFilterContext";

const ROLES = ["RN", "MD", "PA", "NP", "RT", "PharmD"];
const DEPTS = ["ICU", "ED", "Med-Surg", "OR", "Pediatrics"];
const CATEGORIES = ["mandatory", "clinical", "safety", "leadership"];

function StatusBadge({ status }) {
  const s = (status ?? "").toLowerCase();
  if (s.includes("complete") || s === "completed") return <AlertBadge severity="GREEN">{status}</AlertBadge>;
  if (s.includes("overdue")) return <AlertBadge severity="RED">{status}</AlertBadge>;
  return <AlertBadge severity="YELLOW">{status}</AlertBadge>;
}

export default function Workforce() {
  const { days, from, to } = useTimeFilter();
  const [registerForm, setRegisterForm] = useState({
    staff_id: "STF001",
    name: "Jane Smith",
    role: "RN",
    department: "ICU",
    certifications: "ACLS, BLS",
  });
  const [registerResult, setRegisterResult] = useState(null);
  const [registerLoading, setRegisterLoading] = useState(false);

  const [trainingForm, setTrainingForm] = useState({
    staff_id: "STF001",
    course_name: "HIPAA Refresher",
    category: "mandatory",
    due_date: new Date(Date.now() + 30 * 24 * 60 * 60 * 1000).toISOString().slice(0, 10),
    credits: 1,
  });
  const [trainingResult, setTrainingResult] = useState(null);
  const [trainingLoading, setTrainingLoading] = useState(false);

  const [statusStaffId, setStatusStaffId] = useState("STF001");
  const [statusResult, setStatusResult] = useState(null);
  const [statusLoading, setStatusLoading] = useState(false);

  const [overdueResult, setOverdueResult] = useState(null);
  const [overdueLoading, setOverdueLoading] = useState(false);

  const handleRegisterSubmit = async (e) => {
    e.preventDefault();
    setRegisterLoading(true);
    setRegisterResult(null);
    try {
      const { data } = await workforceAPI.register(registerForm, { days, from, to });
      setRegisterResult(data);
    } catch (err) {
      setRegisterResult({ error: err.response?.data?.message || err.message });
    } finally {
      setRegisterLoading(false);
    }
  };

  const handleTrainingSubmit = async (e) => {
    e.preventDefault();
    setTrainingLoading(true);
    setTrainingResult(null);
    try {
      const { data } = await workforceAPI.assignTraining(trainingForm, { days, from, to });
      setTrainingResult(data);
    } catch (err) {
      setTrainingResult({ error: err.response?.data?.message || err.message });
    } finally {
      setTrainingLoading(false);
    }
  };

  const handleStatusLoad = async () => {
    setStatusLoading(true);
    setStatusResult(null);
    try {
      const { data } = await workforceAPI.trainingStatus(statusStaffId, { days, from, to });
      setStatusResult(data);
    } catch (err) {
      setStatusResult({ error: err.response?.data?.message || err.message });
    } finally {
      setStatusLoading(false);
    }
  };

  const handleOverdueLoad = async () => {
    setOverdueLoading(true);
    setOverdueResult(null);
    try {
      const { data } = await workforceAPI.overdueTraining({ days, from, to });
      setOverdueResult(data);
    } catch (err) {
      setOverdueResult({ error: err.response?.data?.message || err.message });
    } finally {
      setOverdueLoading(false);
    }
  };

  const statusRows = statusResult?.courses ?? statusResult?.training ?? statusResult?.items ?? [];
  const overdueRows = overdueResult?.items ?? overdueResult?.overdue ?? [];

  return (
    <PageShell title="Workforce Management">
      <div className="space-y-6">
        <ModuleNote
          about="The Workforce Management module handles staff registration, competency tracking, and training compliance. It maintains a registry of clinical and administrative staff with roles and certifications, assigns and tracks mandatory and optional training courses, monitors completion status, flags overdue training, and supports performance review recording."
          dataSource="Staff data comes from the HR/credentialing system (staff ID, name, role, department, certifications). Training assignments and completion records are maintained by the Learning Management System (LMS). Performance metrics come from departmental reviews. For this demo, enter data manually."
          instructions="Register Staff: enter a unique Staff ID, name, select role (RN/MD/PA/NP/RT/PharmD) and department, list certifications (comma-separated), and click 'Register'. Assign Training: enter the Staff ID, course name, select a category (mandatory/clinical/safety/leadership), set a due date and credit hours, then click 'Assign'. Training Status: enter a Staff ID and click 'Load' to see all assigned courses with completion status. Overdue Report: click 'Load Overdue' to see all overdue training items across the organisation."
        />
        <Card title="Register Staff">
          <form onSubmit={handleRegisterSubmit} className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Staff ID</label>
                <input
                  type="text"
                  value={registerForm.staff_id}
                  onChange={(e) => setRegisterForm((p) => ({ ...p, staff_id: e.target.value }))}
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Name</label>
                <input
                  type="text"
                  value={registerForm.name}
                  onChange={(e) => setRegisterForm((p) => ({ ...p, name: e.target.value }))}
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Role</label>
                <select
                  value={registerForm.role}
                  onChange={(e) => setRegisterForm((p) => ({ ...p, role: e.target.value }))}
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                >
                  {ROLES.map((r) => (
                    <option key={r} value={r}>{r}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Department</label>
                <select
                  value={registerForm.department}
                  onChange={(e) => setRegisterForm((p) => ({ ...p, department: e.target.value }))}
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                >
                  {DEPTS.map((d) => (
                    <option key={d} value={d}>{d}</option>
                  ))}
                </select>
              </div>
              <div className="md:col-span-2">
                <label className="block text-sm font-medium text-gray-700 mb-1">Certifications (comma-separated)</label>
                <input
                  type="text"
                  value={registerForm.certifications}
                  onChange={(e) => setRegisterForm((p) => ({ ...p, certifications: e.target.value }))}
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                />
              </div>
            </div>
            <button
              type="submit"
              disabled={registerLoading}
              className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-50"
            >
              {registerLoading ? "Registering…" : "Register"}
            </button>
          </form>
          {registerResult && (
            <div className="mt-4 pt-4 border-t border-gray-100">
              {registerResult.error ? (
                <p className="text-red-600 text-sm">{registerResult.error}</p>
              ) : (
                <p className="text-sm text-emerald-700 flex items-center gap-2">
                  <UserPlus size={18} /> {registerResult.message ?? "Staff registered successfully."}
                </p>
              )}
            </div>
          )}
        </Card>

        <Card title="Assign Training">
          <form onSubmit={handleTrainingSubmit} className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Staff ID</label>
                <input
                  type="text"
                  value={trainingForm.staff_id}
                  onChange={(e) => setTrainingForm((p) => ({ ...p, staff_id: e.target.value }))}
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Course name</label>
                <input
                  type="text"
                  value={trainingForm.course_name}
                  onChange={(e) => setTrainingForm((p) => ({ ...p, course_name: e.target.value }))}
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Category</label>
                <select
                  value={trainingForm.category}
                  onChange={(e) => setTrainingForm((p) => ({ ...p, category: e.target.value }))}
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                >
                  {CATEGORIES.map((c) => (
                    <option key={c} value={c}>{c}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Due date</label>
                <input
                  type="date"
                  value={trainingForm.due_date}
                  onChange={(e) => setTrainingForm((p) => ({ ...p, due_date: e.target.value }))}
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Credits</label>
                <input
                  type="number"
                  min={0}
                  value={trainingForm.credits}
                  onChange={(e) => setTrainingForm((p) => ({ ...p, credits: +e.target.value }))}
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                />
              </div>
            </div>
            <button
              type="submit"
              disabled={trainingLoading}
              className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-50"
            >
              {trainingLoading ? "Assigning…" : "Assign Training"}
            </button>
          </form>
          {trainingResult && (
            <div className="mt-4 pt-4 border-t border-gray-100">
              {trainingResult.error ? (
                <p className="text-red-600 text-sm">{trainingResult.error}</p>
              ) : (
                <p className="text-sm text-gray-700">
                  Record ID: <span className="font-mono font-semibold">{trainingResult.record_id ?? trainingResult.id ?? "—"}</span>
                </p>
              )}
            </div>
          )}
        </Card>

        <Card title="Training Status">
          <div className="flex flex-wrap items-end gap-4 mb-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Staff ID</label>
              <input
                type="text"
                value={statusStaffId}
                onChange={(e) => setStatusStaffId(e.target.value)}
                className="w-32 rounded-lg border border-gray-300 px-3 py-2 text-sm"
              />
            </div>
            <button
              type="button"
              onClick={handleStatusLoad}
              disabled={statusLoading}
              className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-50"
            >
              {statusLoading ? "Loading…" : "Load"}
            </button>
          </div>
          {statusResult && (
            <div className="border-t border-gray-100 pt-4">
              {statusResult.error ? (
                <p className="text-red-600 text-sm">{statusResult.error}</p>
              ) : (
                <>
                  {(statusResult.completed_count != null || statusResult.total_count != null) && (
                    <p className="text-sm text-gray-600 mb-3">
                      Completed: {statusResult.completed_count ?? 0} / {statusResult.total_count ?? statusRows.length}
                    </p>
                  )}
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                      <thead>
                        <tr className="border-b border-gray-200 text-left text-gray-500">
                          <th className="pb-2 pr-4">Course</th>
                          <th className="pb-2 pr-4">Status</th>
                          <th className="pb-2">Due date</th>
                        </tr>
                      </thead>
                      <tbody>
                        {statusRows.map((row, i) => (
                          <tr key={i} className="border-b border-gray-100">
                            <td className="py-2 pr-4 font-medium">{row.course ?? row.course_name ?? "—"}</td>
                            <td className="py-2 pr-4"><StatusBadge status={row.status} /></td>
                            <td className="py-2 text-gray-600">{row.due_date ?? row.due ?? "—"}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </>
              )}
            </div>
          )}
        </Card>

        <Card title="Overdue Report">
          <button
            type="button"
            onClick={handleOverdueLoad}
            disabled={overdueLoading}
            className="px-4 py-2 bg-amber-600 text-white rounded-lg text-sm font-medium hover:bg-amber-700 disabled:opacity-50 flex items-center gap-2"
          >
            <AlertTriangle size={18} /> {overdueLoading ? "Loading…" : "Load Overdue Training"}
          </button>
          {overdueResult && (
            <div className="mt-4 pt-4 border-t border-gray-100">
              {overdueResult.error ? (
                <p className="text-red-600 text-sm">{overdueResult.error}</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-gray-200 text-left text-gray-500">
                        <th className="pb-2 pr-4">Staff / Course</th>
                        <th className="pb-2 pr-4">Due date</th>
                        <th className="pb-2">Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {overdueRows.length === 0 ? (
                        <tr><td colSpan={3} className="py-4 text-gray-500 text-center">No overdue items</td></tr>
                      ) : (
                        overdueRows.map((row, i) => (
                          <tr key={i} className="border-b border-gray-100">
                            <td className="py-2 pr-4 font-medium">{row.staff_name ?? row.staff_id ?? row.course ?? "—"}</td>
                            <td className="py-2 pr-4 text-gray-600">{row.due_date ?? row.due ?? "—"}</td>
                            <td className="py-2"><StatusBadge status={row.status ?? "Overdue"} /></td>
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}
        </Card>
      </div>
    </PageShell>
  );
}
