import { useState, useEffect } from "react";
import PageShell from "../components/PageShell";
import ModuleNote from "../components/ModuleNote";
import { connectionsAPI } from "../api/admin";
import { useAuth } from "../components/AuthContext";
import { PlugZap, Pencil, Trash2, CheckCircle, XCircle, HelpCircle } from "lucide-react";

const initialForm = {
  name: "",
  conn_type: "",
  host: "",
  port: "",
  database_name: "",
  username: "",
  password: "",
  extra_options: "{}",
};

export default function AdminConnections() {
  const { hasRole } = useAuth();
  const [connections, setConnections] = useState([]);
  const [types, setTypes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [form, setForm] = useState(initialForm);
  const [editingId, setEditingId] = useState(null);
  const [editForm, setEditForm] = useState(initialForm);
  const [testResult, setTestResult] = useState({}); // id -> { status, message }
  const [submitting, setSubmitting] = useState(false);

  const load = () => {
    setLoading(true);
    Promise.all([connectionsAPI.list(), connectionsAPI.types()])
      .then(([listRes, typesRes]) => {
        setConnections(listRes.data || []);
        const t = typesRes.data?.types || [];
        setTypes(Array.isArray(t) ? t : []);
        if (!form.conn_type && t.length) setForm((f) => ({ ...f, conn_type: t[0] }));
      })
      .catch((err) => setError(err.response?.data?.detail || err.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => load(), []);

  const handleCreate = (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    let extra = {};
    try {
      extra = form.extra_options ? JSON.parse(form.extra_options) : {};
    } catch {
      setError("extra_options must be valid JSON");
      setSubmitting(false);
      return;
    }
    const payload = {
      name: form.name,
      conn_type: form.conn_type,
      host: form.host,
      port: form.port ? Number(form.port) : undefined,
      database_name: form.database_name || undefined,
      username: form.username || undefined,
      password: form.password || undefined,
      extra_options: extra,
    };
    connectionsAPI
      .create(payload)
      .then(() => {
        setForm(initialForm);
        load();
      })
      .catch((err) =>
        setError(err.response?.data?.detail || err.message || "Failed to create connection")
      )
      .finally(() => setSubmitting(false));
  };

  const startEdit = (c) => {
    setEditingId(c.id);
    setEditForm({
      name: c.name || "",
      conn_type: c.conn_type || "",
      host: c.host || "",
      port: c.port ?? "",
      database_name: c.database_name || "",
      username: c.username || "",
      password: "",
      extra_options:
        typeof c.extra_options === "string"
          ? c.extra_options
          : JSON.stringify(c.extra_options || {}, null, 2),
    });
    setError("");
  };

  const handleUpdate = (e) => {
    e.preventDefault();
    if (!editingId) return;
    setError("");
    setSubmitting(true);
    let extra = {};
    try {
      extra = editForm.extra_options ? JSON.parse(editForm.extra_options) : {};
    } catch {
      setError("extra_options must be valid JSON");
      setSubmitting(false);
      return;
    }
    const payload = {
      name: editForm.name,
      conn_type: editForm.conn_type,
      host: editForm.host,
      port: editForm.port ? Number(editForm.port) : undefined,
      database_name: editForm.database_name || undefined,
      username: editForm.username || undefined,
      extra_options: extra,
    };
    if (editForm.password) payload.password = editForm.password;
    connectionsAPI
      .update(editingId, payload)
      .then(() => {
        setEditingId(null);
        load();
      })
      .catch((err) =>
        setError(err.response?.data?.detail || err.message || "Failed to update connection")
      )
      .finally(() => setSubmitting(false));
  };

  const handleDelete = (id) => {
    if (!confirm("Delete this connection?")) return;
    setSubmitting(true);
    connectionsAPI
      .remove(id)
      .then(() => load())
      .catch((err) => setError(err.response?.data?.detail || err.message))
      .finally(() => setSubmitting(false));
  };

  const handleTest = (id) => {
    setTestResult((r) => ({ ...r, [id]: null }));
    connectionsAPI
      .test(id)
      .then((res) => setTestResult((prev) => ({ ...prev, [id]: res.data || {} })))
      .catch((err) =>
        setTestResult((prev) => ({
          ...prev,
          [id]: {
            status: "error",
            message: err.response?.data?.message || err.response?.data?.detail || err.message,
          },
        }))
      );
  };

  const statusIcon = (c) => {
    const last = c.last_status ?? c.last_test_status;
    if (last === "success" || last === true) return <CheckCircle size={16} className="text-emerald-500" />;
    if (last === "error" || last === "failed" || last === false)
      return <XCircle size={16} className="text-red-500" />;
    return <HelpCircle size={16} className="text-gray-400" />;
  };

  if (!hasRole("super_admin", "admin", "it_admin")) {
    return (
      <PageShell title="Data Sources">
        <div className="rounded-lg bg-amber-50 border border-amber-200 p-4 text-amber-800">
          You do not have permission to access this page.
        </div>
      </PageShell>
    );
  }

  return (
    <PageShell title="Data Sources">
      <ModuleNote
        about="Configure external database and service connections used for data integration and mapping."
        dataSource="Connection definitions are stored in the application; credentials are encrypted."
        instructions="Add a connection with type, host, port, and credentials. Use Test to verify. Edit or delete as needed."
      />

      {error && (
        <div className="mb-4 rounded-lg bg-red-50 border border-red-200 px-4 py-2 text-sm text-red-700">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4 mb-8">
        {connections.map((c) => (
          <div
            key={c.id}
            className="rounded-xl border border-gray-200 bg-white p-5 flex flex-col"
          >
            <div className="flex items-start justify-between gap-2 mb-3">
              <div className="flex items-center gap-2">
                <PlugZap size={20} className="text-blue-600 shrink-0" />
                <span className="font-medium text-gray-900">{c.name}</span>
              </div>
              <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-slate-100 text-slate-700">
                {c.conn_type}
              </span>
            </div>
            <p className="text-sm text-gray-600 mb-3">
              {c.host}:{c.port ?? "—"}
              {c.database_name ? ` / ${c.database_name}` : ""}
            </p>
            <div className="flex items-center gap-2 mb-4">
              {statusIcon(c)}
              <span className="text-xs text-gray-500">Status</span>
              {testResult[c.id] && (
                <span
                  className={`text-xs ${
                    testResult[c.id].status === "success" ? "text-emerald-600" : "text-red-600"
                  }`}
                >
                  {testResult[c.id].message || testResult[c.id].status}
                </span>
              )}
            </div>
            <div className="flex flex-wrap gap-2 mt-auto">
              <button
                type="button"
                onClick={() => handleTest(c.id)}
                className="px-3 py-1.5 rounded-lg border border-gray-300 text-xs font-medium text-gray-700 hover:bg-gray-50"
              >
                Test
              </button>
              <button
                type="button"
                onClick={() => startEdit(c)}
                className="p-1.5 rounded text-gray-600 hover:bg-gray-100"
                title="Edit"
              >
                <Pencil size={14} />
              </button>
              <button
                type="button"
                onClick={() => handleDelete(c.id)}
                className="p-1.5 rounded text-red-600 hover:bg-red-50"
                title="Delete"
              >
                <Trash2 size={14} />
              </button>
            </div>
          </div>
        ))}
      </div>

      {editingId && (
        <div className="mb-6 p-6 rounded-xl border border-gray-200 bg-white">
          <h3 className="text-sm font-semibold text-gray-800 mb-4">Edit connection</h3>
          <form onSubmit={handleUpdate} className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Name</label>
              <input
                type="text"
                value={editForm.name}
                onChange={(e) => setEditForm((f) => ({ ...f, name: e.target.value }))}
                className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Type</label>
              <select
                value={editForm.conn_type}
                onChange={(e) => setEditForm((f) => ({ ...f, conn_type: e.target.value }))}
                className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm"
              >
                {types.map((t) => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Host</label>
              <input
                type="text"
                value={editForm.host}
                onChange={(e) => setEditForm((f) => ({ ...f, host: e.target.value }))}
                className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Port</label>
              <input
                type="text"
                value={editForm.port}
                onChange={(e) => setEditForm((f) => ({ ...f, port: e.target.value }))}
                className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Database name</label>
              <input
                type="text"
                value={editForm.database_name}
                onChange={(e) => setEditForm((f) => ({ ...f, database_name: e.target.value }))}
                className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Username</label>
              <input
                type="text"
                value={editForm.username}
                onChange={(e) => setEditForm((f) => ({ ...f, username: e.target.value }))}
                className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Password (leave blank to keep)</label>
              <input
                type="password"
                value={editForm.password}
                onChange={(e) => setEditForm((f) => ({ ...f, password: e.target.value }))}
                className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm"
              />
            </div>
            <div className="sm:col-span-2">
              <label className="block text-xs font-medium text-gray-600 mb-1">Extra options (JSON)</label>
              <textarea
                value={editForm.extra_options}
                onChange={(e) => setEditForm((f) => ({ ...f, extra_options: e.target.value }))}
                className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm font-mono min-h-[80px]"
                rows={3}
              />
            </div>
            <div className="flex gap-2">
              <button
                type="submit"
                disabled={submitting}
                className="px-4 py-2 rounded-lg bg-blue-600 text-white text-sm font-medium hover:bg-blue-700 disabled:opacity-50"
              >
                {submitting ? "Saving…" : "Save"}
              </button>
              <button
                type="button"
                onClick={() => setEditingId(null)}
                className="px-4 py-2 rounded-lg border border-gray-300 text-sm font-medium text-gray-700 hover:bg-gray-50"
              >
                Cancel
              </button>
            </div>
          </form>
        </div>
      )}

      <div className="p-6 rounded-xl border border-gray-200 bg-white">
        <h3 className="text-sm font-semibold text-gray-800 mb-4">Add connection</h3>
        <form onSubmit={handleCreate} className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">Name</label>
            <input
              type="text"
              value={form.name}
              onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
              className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm"
              required
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">Type</label>
            <select
              value={form.conn_type}
              onChange={(e) => setForm((f) => ({ ...f, conn_type: e.target.value }))}
              className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm"
            >
              {types.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">Host</label>
            <input
              type="text"
              value={form.host}
              onChange={(e) => setForm((f) => ({ ...f, host: e.target.value }))}
              className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">Port</label>
            <input
              type="text"
              value={form.port}
              onChange={(e) => setForm((f) => ({ ...f, port: e.target.value }))}
              className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">Database name</label>
            <input
              type="text"
              value={form.database_name}
              onChange={(e) => setForm((f) => ({ ...f, database_name: e.target.value }))}
              className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">Username</label>
            <input
              type="text"
              value={form.username}
              onChange={(e) => setForm((f) => ({ ...f, username: e.target.value }))}
              className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">Password</label>
            <input
              type="password"
              value={form.password}
              onChange={(e) => setForm((f) => ({ ...f, password: e.target.value }))}
              className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm"
            />
          </div>
          <div className="sm:col-span-2">
            <label className="block text-xs font-medium text-gray-600 mb-1">Extra options (JSON)</label>
            <textarea
              value={form.extra_options}
              onChange={(e) => setForm((f) => ({ ...f, extra_options: e.target.value }))}
              className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm font-mono min-h-[80px]"
              rows={3}
              placeholder="{}"
            />
          </div>
          <div>
            <button
              type="submit"
              disabled={submitting}
              className="px-4 py-2 rounded-lg bg-blue-600 text-white text-sm font-medium hover:bg-blue-700 disabled:opacity-50"
            >
              {submitting ? "Creating…" : "Add connection"}
            </button>
          </div>
        </form>
      </div>
    </PageShell>
  );
}
