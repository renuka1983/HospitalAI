import { useState, useEffect } from "react";
import PageShell from "../components/PageShell";
import ModuleNote from "../components/ModuleNote";
import { connectionsAPI, mappingsAPI } from "../api/admin";
import { useAuth } from "../components/AuthContext";
import { ChevronDown, ChevronRight, Trash2, Play } from "lucide-react";

const initialForm = {
  name: "",
  source_table: "",
  source_column: "",
  target_entity: "",
  target_field: "",
  transform_function: "",
};

export default function AdminMapping() {
  const { hasRole } = useAuth();
  const [connections, setConnections] = useState([]);
  const [selectedConnId, setSelectedConnId] = useState("");
  const [targetSchema, setTargetSchema] = useState({});
  const [sourceSchema, setSourceSchema] = useState(null);
  const [introspectLoading, setIntrospectLoading] = useState(false);
  const [mappings, setMappings] = useState([]);
  const [syncJobs, setSyncJobs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [form, setForm] = useState(initialForm);
  const [expandedTables, setExpandedTables] = useState(new Set());
  const [submitting, setSubmitting] = useState(false);
  const [runSyncLoading, setRunSyncLoading] = useState(false);

  const entities = Object.keys(targetSchema);
  const entityFields = (entity) => (targetSchema[entity] || []);
  const tables = sourceSchema ? Object.keys(sourceSchema.tables || {}) : [];
  const tableColumns = (table) => (sourceSchema?.tables?.[table] || []);

  const loadConnections = () => {
    connectionsAPI
      .list()
      .then((res) => setConnections(res.data || []))
      .catch((err) => setError(err.response?.data?.detail || err.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => loadConnections(), []);

  useEffect(() => {
    mappingsAPI
      .targetSchema()
      .then((res) => setTargetSchema(res.data || {}))
      .catch(() => setTargetSchema({}));
  }, []);

  useEffect(() => {
    if (!selectedConnId) {
      setMappings([]);
      setSourceSchema(null);
      return;
    }
    mappingsAPI
      .list(selectedConnId)
      .then((res) => setMappings(Array.isArray(res.data) ? res.data : []))
      .catch(() => setMappings([]));
  }, [selectedConnId]);

  const handleIntrospect = () => {
    if (!selectedConnId) return;
    setError("");
    setIntrospectLoading(true);
    mappingsAPI
      .introspect(selectedConnId)
      .then((res) => setSourceSchema(res.data || { tables: {} }))
      .catch((err) =>
        setError(err.response?.data?.detail || err.message || "Introspection failed")
      )
      .finally(() => setIntrospectLoading(false));
  };

  const toggleTable = (table) => {
    setExpandedTables((prev) => {
      const next = new Set(prev);
      if (next.has(table)) next.delete(table);
      else next.add(table);
      return next;
    });
  };

  const handleCreateMapping = (e) => {
    e.preventDefault();
    if (!selectedConnId) return;
    setError("");
    setSubmitting(true);
    mappingsAPI
      .create({
        connection_id: selectedConnId,
        name: form.name,
        source_table: form.source_table,
        source_column: form.source_column,
        target_entity: form.target_entity,
        target_field: form.target_field,
        transform_function: form.transform_function || undefined,
      })
      .then(() => {
        setForm(initialForm);
        mappingsAPI.list(selectedConnId).then((res) => setMappings(Array.isArray(res.data) ? res.data : []));
      })
      .catch((err) =>
        setError(err.response?.data?.detail || err.message || "Failed to create mapping")
      )
      .finally(() => setSubmitting(false));
  };

  const handleDeleteMapping = (id) => {
    mappingsAPI
      .remove(id)
      .then(() => mappingsAPI.list(selectedConnId).then((res) => setMappings(Array.isArray(res.data) ? res.data : [])))
      .catch((err) => setError(err.response?.data?.detail || err.message));
  };

  const handleRunSync = () => {
    if (!selectedConnId) return;
    setError("");
    setRunSyncLoading(true);
    mappingsAPI
      .runSync(selectedConnId)
      .then(() =>
        mappingsAPI.syncJobs(selectedConnId).then((res) => setSyncJobs(res.data || []))
      )
      .catch((err) =>
        setError(err.response?.data?.detail || err.message || "Sync failed")
      )
      .finally(() => setRunSyncLoading(false));
  };

  useEffect(() => {
    if (selectedConnId) {
      mappingsAPI.syncJobs(selectedConnId).then((res) => setSyncJobs(res.data || []));
    } else {
      setSyncJobs([]);
    }
  }, [selectedConnId]);

  if (!hasRole("super_admin", "admin", "it_admin")) {
    return (
      <PageShell title="Data Mapping">
        <div className="rounded-lg bg-amber-50 border border-amber-200 p-4 text-amber-800">
          You do not have permission to access this page.
        </div>
      </PageShell>
    );
  }

  return (
    <PageShell title="Data Mapping">
      <ModuleNote
        about="Data mapping connects external source fields to the application's internal schema. Select a connection, introspect to see source tables/columns, then define mappings to target entities and fields."
        dataSource="Target schema from the application; source schema from the selected connection introspection."
        instructions="Choose a connection, click Introspect, then create mappings. Run Sync to execute a sync job for the connection."
      />

      {error && (
        <div className="mb-4 rounded-lg bg-red-50 border border-red-200 px-4 py-2 text-sm text-red-700">
          {error}
        </div>
      )}

      <div className="mb-6 flex flex-wrap items-center gap-4">
        <label className="flex items-center gap-2">
          <span className="text-sm font-medium text-gray-700">Connection</span>
          <select
            value={selectedConnId}
            onChange={(e) => setSelectedConnId(e.target.value)}
            className="px-3 py-2 rounded-lg border border-gray-300 text-sm min-w-[200px]"
          >
            <option value="">Select connection</option>
            {connections.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name} ({c.conn_type})
              </option>
            ))}
          </select>
        </label>
        <button
          type="button"
          onClick={handleIntrospect}
          disabled={!selectedConnId || introspectLoading}
          className="px-4 py-2 rounded-lg bg-blue-600 text-white text-sm font-medium hover:bg-blue-700 disabled:opacity-50"
        >
          {introspectLoading ? "Introspecting…" : "Introspect"}
        </button>
        {selectedConnId && (
          <button
            type="button"
            onClick={handleRunSync}
            disabled={runSyncLoading}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-emerald-600 text-white text-sm font-medium hover:bg-emerald-700 disabled:opacity-50"
          >
            <Play size={14} />
            {runSyncLoading ? "Running…" : "Run Sync"}
          </button>
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
        <div className="rounded-xl border border-gray-200 bg-white overflow-hidden">
          <div className="px-4 py-3 bg-gray-50 border-b border-gray-200 font-semibold text-gray-800">
            Source Schema
          </div>
          <div className="p-4 max-h-[400px] overflow-y-auto">
            {!sourceSchema?.tables || tables.length === 0 ? (
              <p className="text-sm text-gray-500">
                {selectedConnId ? "Select a connection and click Introspect." : "Select a connection first."}
              </p>
            ) : (
              <ul className="space-y-1 text-sm">
                {tables.map((table) => (
                  <li key={table}>
                    <button
                      type="button"
                      onClick={() => toggleTable(table)}
                      className="flex items-center gap-1 w-full text-left py-1 hover:bg-gray-50 rounded"
                    >
                      {expandedTables.has(table) ? (
                        <ChevronDown size={14} className="text-gray-500" />
                      ) : (
                        <ChevronRight size={14} className="text-gray-500" />
                      )}
                      <span className="font-medium text-gray-800">{table}</span>
                    </button>
                    {expandedTables.has(table) && (
                      <ul className="ml-5 mb-2 text-gray-600">
                        {tableColumns(table).map((col) => (
                          <li key={col}>{col}</li>
                        ))}
                      </ul>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>

        <div className="rounded-xl border border-gray-200 bg-white overflow-hidden">
          <div className="px-4 py-3 bg-gray-50 border-b border-gray-200 font-semibold text-gray-800">
            Target Schema
          </div>
          <div className="p-4 max-h-[400px] overflow-y-auto">
            {entities.length === 0 ? (
              <p className="text-sm text-gray-500">No target schema loaded.</p>
            ) : (
              <ul className="space-y-2 text-sm">
                {entities.map((entity) => (
                  <li key={entity}>
                    <span className="font-medium text-gray-800">{entity}</span>
                    <ul className="ml-4 text-gray-600">
                      {(entityFields(entity) || []).map((f) => (
                        <li key={f}>{f}</li>
                      ))}
                    </ul>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </div>

      <div className="mb-6 p-6 rounded-xl border border-gray-200 bg-white">
        <h3 className="text-sm font-semibold text-gray-800 mb-4">Create mapping</h3>
        <form onSubmit={handleCreateMapping} className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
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
            <label className="block text-xs font-medium text-gray-600 mb-1">Source table</label>
            <select
              value={form.source_table}
              onChange={(e) =>
                setForm((f) => ({ ...f, source_table: e.target.value, source_column: "" }))
              }
              className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm"
            >
              <option value="">Select</option>
              {tables.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">Source column</label>
            <select
              value={form.source_column}
              onChange={(e) => setForm((f) => ({ ...f, source_column: e.target.value }))}
              className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm"
            >
              <option value="">Select</option>
              {tableColumns(form.source_table).map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">Target entity</label>
            <select
              value={form.target_entity}
              onChange={(e) =>
                setForm((f) => ({ ...f, target_entity: e.target.value, target_field: "" }))
              }
              className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm"
            >
              <option value="">Select</option>
              {entities.map((e) => (
                <option key={e} value={e}>
                  {e}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-600 mb-1">Target field</label>
            <select
              value={form.target_field}
              onChange={(e) => setForm((f) => ({ ...f, target_field: e.target.value }))}
              className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm"
            >
              <option value="">Select</option>
              {(entityFields(form.target_entity) || []).map((f) => (
                <option key={f} value={f}>
                  {f}
                </option>
              ))}
            </select>
          </div>
          <div className="sm:col-span-2">
            <label className="block text-xs font-medium text-gray-600 mb-1">Transform (optional)</label>
            <input
              type="text"
              value={form.transform_function}
              onChange={(e) => setForm((f) => ({ ...f, transform_function: e.target.value }))}
              className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm"
              placeholder="e.g. trim, uppercase"
            />
          </div>
          <div>
            <button
              type="submit"
              disabled={!selectedConnId || submitting}
              className="px-4 py-2 rounded-lg bg-blue-600 text-white text-sm font-medium hover:bg-blue-700 disabled:opacity-50"
            >
              {submitting ? "Creating…" : "Create mapping"}
            </button>
          </div>
        </form>
      </div>

      {selectedConnId && (
        <>
          <div className="rounded-xl border border-gray-200 bg-white overflow-hidden mb-6">
            <div className="px-4 py-3 bg-gray-50 border-b border-gray-200 font-semibold text-gray-800">
              Mappings for this connection
            </div>
            {mappings.length === 0 ? (
              <div className="p-6 text-center text-sm text-gray-500">No mappings yet.</div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead className="bg-gray-50 border-b border-gray-200">
                    <tr>
                      <th className="text-left px-4 py-3 font-semibold text-gray-700">Name</th>
                      <th className="text-left px-4 py-3 font-semibold text-gray-700">Source</th>
                      <th className="text-left px-4 py-3 font-semibold text-gray-700">Target</th>
                      <th className="text-left px-4 py-3 font-semibold text-gray-700">Transform</th>
                      <th className="text-right px-4 py-3 font-semibold text-gray-700">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {mappings.map((m) => (
                      <tr key={m.id} className="hover:bg-gray-50">
                        <td className="px-4 py-3 text-gray-900">{m.name}</td>
                        <td className="px-4 py-3 text-gray-700 font-mono text-xs">
                          {m.source_table}.{m.source_column}
                        </td>
                        <td className="px-4 py-3 text-gray-700 font-mono text-xs">
                          {m.target_entity}.{m.target_field}
                        </td>
                        <td className="px-4 py-3 text-gray-600">{m.transform_function || "—"}</td>
                        <td className="px-4 py-3 text-right">
                          <button
                            type="button"
                            onClick={() => handleDeleteMapping(m.id)}
                            className="p-1.5 rounded text-red-600 hover:bg-red-50"
                            title="Delete"
                          >
                            <Trash2 size={14} />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {syncJobs.length > 0 && (
            <div className="rounded-xl border border-gray-200 bg-white overflow-hidden">
              <div className="px-4 py-3 bg-gray-50 border-b border-gray-200 font-semibold text-gray-800">
                Sync jobs
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead className="bg-gray-50 border-b border-gray-200">
                    <tr>
                      <th className="text-left px-4 py-3 font-semibold text-gray-700">ID</th>
                      <th className="text-left px-4 py-3 font-semibold text-gray-700">Status</th>
                      <th className="text-left px-4 py-3 font-semibold text-gray-700">Started</th>
                      <th className="text-left px-4 py-3 font-semibold text-gray-700">Message</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {syncJobs.slice(0, 20).map((j) => (
                      <tr key={j.id} className="hover:bg-gray-50">
                        <td className="px-4 py-3 text-gray-700">{j.id}</td>
                        <td className="px-4 py-3">
                          <span
                            className={`inline-flex px-2 py-0.5 rounded text-xs font-medium ${
                              j.status === "success" || j.status === "completed"
                                ? "bg-emerald-100 text-emerald-700"
                                : j.status === "error" || j.status === "failed"
                                  ? "bg-red-100 text-red-700"
                                  : "bg-gray-100 text-gray-700"
                            }`}
                          >
                            {j.status}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-gray-600">
                          {j.started_at ? new Date(j.started_at).toLocaleString() : "—"}
                        </td>
                        <td className="px-4 py-3 text-gray-600">{j.message || "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </>
      )}
    </PageShell>
  );
}
