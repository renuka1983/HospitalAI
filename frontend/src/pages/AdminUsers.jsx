import { useState, useEffect } from "react";
import PageShell from "../components/PageShell";
import ModuleNote from "../components/ModuleNote";
import AlertBadge from "../components/AlertBadge";
import { adminAPI } from "../api/admin";
import { useAuth } from "../components/AuthContext";
import { UserPlus, Pencil, Trash2 } from "lucide-react";

const ROLES = [
  "super_admin",
  "admin",
  "doctor",
  "nurse",
  "radiologist",
  "finance",
  "analyst",
  "it_admin",
];

const initialForm = { email: "", password: "", full_name: "", role: "analyst" };
const initialEdit = { email: "", full_name: "", role: "analyst", is_active: true };

export default function AdminUsers() {
  const { hasRole } = useAuth();
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState(initialForm);
  const [editingId, setEditingId] = useState(null);
  const [editForm, setEditForm] = useState(initialEdit);
  const [deleteConfirm, setDeleteConfirm] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const load = () => {
    setLoading(true);
    adminAPI
      .listUsers()
      .then((res) => setUsers(res.data || []))
      .catch((err) => setError(err.response?.data?.detail || err.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => load(), []);

  const handleCreate = (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    adminAPI
      .createUser(form)
      .then(() => {
        setForm(initialForm);
        setShowForm(false);
        load();
      })
      .catch((err) => setError(err.response?.data?.detail || err.message || "Failed to create user"))
      .finally(() => setSubmitting(false));
  };

  const startEdit = (u) => {
    setEditingId(u.id);
    setEditForm({
      email: u.email || "",
      full_name: u.full_name || "",
      role: u.role || "analyst",
      is_active: u.is_active !== false,
    });
    setError("");
  };

  const handleUpdate = (e) => {
    e.preventDefault();
    if (!editingId) return;
    setError("");
    setSubmitting(true);
    adminAPI
      .updateUser(editingId, editForm)
      .then(() => {
        setEditingId(null);
        setEditForm(initialEdit);
        load();
      })
      .catch((err) => setError(err.response?.data?.detail || err.message || "Failed to update user"))
      .finally(() => setSubmitting(false));
  };

  const handleDelete = (id) => {
    setSubmitting(true);
    adminAPI
      .deleteUser(id)
      .then(() => {
        setDeleteConfirm(null);
        load();
      })
      .catch((err) => setError(err.response?.data?.detail || err.message || "Failed to delete user"))
      .finally(() => setSubmitting(false));
  };

  if (!hasRole("super_admin", "admin")) {
    return (
      <PageShell title="User Management">
        <div className="rounded-lg bg-amber-50 border border-amber-200 p-4 text-amber-800">
          You do not have permission to access this page.
        </div>
      </PageShell>
    );
  }

  return (
    <PageShell title="User Management">
      <ModuleNote
        about="Manage user accounts for the Hospital AI Analytics Platform."
        dataSource="User records are stored in the application database."
        instructions="Create users with email and role. Edit to change name, role, or active status. Only super_admin and admin can access this page."
      />

      {error && (
        <div className="mb-4 rounded-lg bg-red-50 border border-red-200 px-4 py-2 text-sm text-red-700">
          {error}
        </div>
      )}

      <div className="mb-6">
        <button
          type="button"
          onClick={() => {
            setShowForm(!showForm);
            setEditingId(null);
            setError("");
          }}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-blue-600 text-white text-sm font-medium hover:bg-blue-700"
        >
          <UserPlus size={16} />
          Create User
        </button>
      </div>

      {showForm && !editingId && (
        <div className="mb-6 p-6 rounded-xl border border-gray-200 bg-white">
          <h3 className="text-sm font-semibold text-gray-800 mb-4">New user</h3>
          <form onSubmit={handleCreate} className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Email</label>
              <input
                type="email"
                value={form.email}
                onChange={(e) => setForm((f) => ({ ...f, email: e.target.value }))}
                className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Password</label>
              <input
                type="password"
                value={form.password}
                onChange={(e) => setForm((f) => ({ ...f, password: e.target.value }))}
                className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Full name</label>
              <input
                type="text"
                value={form.full_name}
                onChange={(e) => setForm((f) => ({ ...f, full_name: e.target.value }))}
                className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Role</label>
              <select
                value={form.role}
                onChange={(e) => setForm((f) => ({ ...f, role: e.target.value }))}
                className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm"
              >
                {ROLES.map((r) => (
                  <option key={r} value={r}>
                    {r}
                  </option>
                ))}
              </select>
            </div>
            <div className="sm:col-span-2">
              <button
                type="submit"
                disabled={submitting}
                className="px-4 py-2 rounded-lg bg-blue-600 text-white text-sm font-medium hover:bg-blue-700 disabled:opacity-50"
              >
                {submitting ? "Creating…" : "Create"}
              </button>
            </div>
          </form>
        </div>
      )}

      {editingId && (
        <div className="mb-6 p-6 rounded-xl border border-gray-200 bg-white">
          <h3 className="text-sm font-semibold text-gray-800 mb-4">Edit user</h3>
          <form onSubmit={handleUpdate} className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Email</label>
              <input
                type="email"
                value={editForm.email}
                onChange={(e) => setEditForm((f) => ({ ...f, email: e.target.value }))}
                className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Full name</label>
              <input
                type="text"
                value={editForm.full_name}
                onChange={(e) => setEditForm((f) => ({ ...f, full_name: e.target.value }))}
                className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Role</label>
              <select
                value={editForm.role}
                onChange={(e) => setEditForm((f) => ({ ...f, role: e.target.value }))}
                className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm"
              >
                {ROLES.map((r) => (
                  <option key={r} value={r}>
                    {r}
                  </option>
                ))}
              </select>
            </div>
            <div className="flex items-end gap-2">
              <label className="flex items-center gap-2 text-sm text-gray-700">
                <input
                  type="checkbox"
                  checked={editForm.is_active}
                  onChange={(e) => setEditForm((f) => ({ ...f, is_active: e.target.checked }))}
                  className="rounded border-gray-300"
                />
                Active
              </label>
            </div>
            <div className="sm:col-span-2 flex gap-2">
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

      <div className="rounded-xl border border-gray-200 bg-white overflow-hidden">
        {loading ? (
          <div className="p-8 text-center text-gray-500">Loading users…</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-gray-50 border-b border-gray-200">
                <tr>
                  <th className="text-left px-4 py-3 font-semibold text-gray-700">Name</th>
                  <th className="text-left px-4 py-3 font-semibold text-gray-700">Email</th>
                  <th className="text-left px-4 py-3 font-semibold text-gray-700">Role</th>
                  <th className="text-left px-4 py-3 font-semibold text-gray-700">Status</th>
                  <th className="text-left px-4 py-3 font-semibold text-gray-700">Created</th>
                  <th className="text-right px-4 py-3 font-semibold text-gray-700">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {users.map((u) => (
                  <tr key={u.id} className="hover:bg-gray-50">
                    <td className="px-4 py-3 text-gray-900">{u.full_name || "—"}</td>
                    <td className="px-4 py-3 text-gray-700">{u.email}</td>
                    <td className="px-4 py-3">
                      <AlertBadge severity={u.role === "super_admin" ? "RED" : "GREEN"}>
                        {u.role}
                      </AlertBadge>
                    </td>
                    <td className="px-4 py-3">
                      <AlertBadge severity={u.is_active !== false ? "GREEN" : "YELLOW"}>
                        {u.is_active !== false ? "Active" : "Inactive"}
                      </AlertBadge>
                    </td>
                    <td className="px-4 py-3 text-gray-600">
                      {u.created_at ? new Date(u.created_at).toLocaleString() : "—"}
                    </td>
                    <td className="px-4 py-3 text-right">
                      {deleteConfirm === u.id ? (
                        <span className="flex items-center justify-end gap-2">
                          <span className="text-xs text-gray-600">Delete?</span>
                          <button
                            type="button"
                            onClick={() => handleDelete(u.id)}
                            disabled={submitting}
                            className="text-red-600 hover:underline text-xs font-medium"
                          >
                            Yes
                          </button>
                          <button
                            type="button"
                            onClick={() => setDeleteConfirm(null)}
                            className="text-gray-600 hover:underline text-xs"
                          >
                            No
                          </button>
                        </span>
                      ) : (
                        <span className="flex items-center justify-end gap-2">
                          <button
                            type="button"
                            onClick={() => startEdit(u)}
                            className="p-1.5 rounded text-gray-600 hover:bg-gray-100"
                            title="Edit"
                          >
                            <Pencil size={14} />
                          </button>
                          <button
                            type="button"
                            onClick={() => setDeleteConfirm(u.id)}
                            className="p-1.5 rounded text-red-600 hover:bg-red-50"
                            title="Delete"
                          >
                            <Trash2 size={14} />
                          </button>
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {!loading && users.length === 0 && (
          <div className="p-8 text-center text-gray-500">No users yet. Create one above.</div>
        )}
      </div>
    </PageShell>
  );
}
