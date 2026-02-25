import { useState, useEffect } from "react";
import PageShell from "../components/PageShell";
import { adminAPI } from "../api/admin";
import { useAuth } from "../components/AuthContext";

export default function AdminAudit() {
  const { hasRole } = useAuth();
  const [entries, setEntries] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    adminAPI
      .auditLog(100)
      .then((res) => {
        const list = res.data || [];
        list.sort((a, b) => new Date(b.timestamp || 0) - new Date(a.timestamp || 0));
        setEntries(list);
      })
      .catch((err) => setError(err.response?.data?.detail || err.message))
      .finally(() => setLoading(false));
  }, []);

  if (!hasRole("super_admin", "admin", "it_admin")) {
    return (
      <PageShell title="Audit Log">
        <div className="rounded-lg bg-amber-50 border border-amber-200 p-4 text-amber-800">
          You do not have permission to access this page.
        </div>
      </PageShell>
    );
  }

  return (
    <PageShell title="Audit Log">
      {error && (
        <div className="mb-4 rounded-lg bg-red-50 border border-red-200 px-4 py-2 text-sm text-red-700">
          {error}
        </div>
      )}

      <div className="rounded-xl border border-gray-200 bg-white overflow-hidden">
        {loading ? (
          <div className="p-8 text-center text-gray-500">Loading audit log…</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-gray-50 border-b border-gray-200">
                <tr>
                  <th className="text-left px-4 py-3 font-semibold text-gray-700">Timestamp</th>
                  <th className="text-left px-4 py-3 font-semibold text-gray-700">User</th>
                  <th className="text-left px-4 py-3 font-semibold text-gray-700">Action</th>
                  <th className="text-left px-4 py-3 font-semibold text-gray-700">Entity Type</th>
                  <th className="text-left px-4 py-3 font-semibold text-gray-700">Entity ID</th>
                  <th className="text-left px-4 py-3 font-semibold text-gray-700">IP Address</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {entries.map((e, i) => (
                  <tr key={e.id ?? i} className="hover:bg-gray-50">
                    <td className="px-4 py-3 text-gray-700">
                      {e.timestamp ? new Date(e.timestamp).toLocaleString() : "—"}
                    </td>
                    <td className="px-4 py-3 text-gray-900">{e.user_email ?? e.user_id ?? "—"}</td>
                    <td className="px-4 py-3 text-gray-700">{e.action ?? "—"}</td>
                    <td className="px-4 py-3 text-gray-700">{e.entity_type ?? "—"}</td>
                    <td className="px-4 py-3 text-gray-700">{e.entity_id ?? "—"}</td>
                    <td className="px-4 py-3 text-gray-600 font-mono text-xs">{e.ip_address ?? "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {!loading && entries.length === 0 && (
          <div className="p-8 text-center text-gray-500">No audit entries.</div>
        )}
      </div>
    </PageShell>
  );
}
