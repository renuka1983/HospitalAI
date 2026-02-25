import { useState, useEffect } from "react";
import PageShell from "../components/PageShell";
import ModuleNote from "../components/ModuleNote";
import { adminAPI } from "../api/admin";
import { useAuth } from "../components/AuthContext";
import { UserPlus, Pencil, Trash2 } from "lucide-react";

const DEPARTMENTS = [
  "ICU",
  "ED",
  "Med-Surg",
  "OR",
  "Pediatrics",
  "Cardiology",
  "Oncology",
  "Neurology",
];

const initialForm = {
  user_id: "",
  specialty: "",
  license_number: "",
  npi: "",
  department: "Med-Surg",
  phone: "",
};

export default function AdminDoctors() {
  const { hasRole } = useAuth();
  const [doctors, setDoctors] = useState([]);
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState(initialForm);
  const [editingId, setEditingId] = useState(null);
  const [editForm, setEditForm] = useState(initialForm);
  const [deleteConfirm, setDeleteConfirm] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const doctorUsers = users.filter((u) => u.role === "doctor");

  const load = () => {
    setLoading(true);
    Promise.all([adminAPI.listDoctors(), adminAPI.listUsers()])
      .then(([docRes, userRes]) => {
        setDoctors(docRes.data || []);
        setUsers(userRes.data || []);
      })
      .catch((err) => setError(err.response?.data?.detail || err.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => load(), []);

  const getUserName = (userId) => {
    const u = users.find((x) => x.id === userId);
    return u ? u.full_name || u.email : "—";
  };

  const handleCreate = (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    adminAPI
      .createDoctor(form)
      .then(() => {
        setForm(initialForm);
        setShowForm(false);
        load();
      })
      .catch((err) =>
        setError(err.response?.data?.detail || err.message || "Failed to create doctor")
      )
      .finally(() => setSubmitting(false));
  };

  const startEdit = (d) => {
    setEditingId(d.id);
    setEditForm({
      user_id: d.user_id ?? "",
      specialty: d.specialty || "",
      license_number: d.license_number || "",
      npi: d.npi || "",
      department: d.department || "Med-Surg",
      phone: d.phone || "",
    });
    setError("");
  };

  const handleUpdate = (e) => {
    e.preventDefault();
    if (!editingId) return;
    setError("");
    setSubmitting(true);
    adminAPI
      .updateDoctor(editingId, editForm)
      .then(() => {
        setEditingId(null);
        setEditForm(initialForm);
        load();
      })
      .catch((err) =>
        setError(err.response?.data?.detail || err.message || "Failed to update doctor")
      )
      .finally(() => setSubmitting(false));
  };

  const handleDelete = (id) => {
    setSubmitting(true);
    adminAPI
      .deleteDoctor(id)
      .then(() => {
        setDeleteConfirm(null);
        load();
      })
      .catch((err) =>
        setError(err.response?.data?.detail || err.message || "Failed to delete doctor")
      )
      .finally(() => setSubmitting(false));
  };

  if (!hasRole("super_admin", "admin")) {
    return (
      <PageShell title="Doctor Profiles">
        <div className="rounded-lg bg-amber-50 border border-amber-200 p-4 text-amber-800">
          You do not have permission to access this page.
        </div>
      </PageShell>
    );
  }

  return (
    <PageShell title="Doctor Profiles">
      <ModuleNote
        about="Manage clinical profiles for doctor users. Link user accounts to specialty, license, NPI, department, and contact info."
        dataSource="Doctor profiles and user accounts from the application database."
        instructions="Create a doctor profile by selecting a user with role 'doctor' and filling in clinical details. Edit or delete profiles as needed."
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
          Add Doctor Profile
        </button>
      </div>

      {(showForm || editingId) && (
        <div className="mb-6 p-6 rounded-xl border border-gray-200 bg-white">
          <h3 className="text-sm font-semibold text-gray-800 mb-4">
            {editingId ? "Edit doctor" : "New doctor profile"}
          </h3>
          <form
            onSubmit={editingId ? handleUpdate : handleCreate}
            className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4"
          >
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">User (doctor)</label>
              <select
                value={editingId ? editForm.user_id : form.user_id}
                onChange={(e) =>
                  editingId
                    ? setEditForm((f) => ({ ...f, user_id: e.target.value }))
                    : setForm((f) => ({ ...f, user_id: e.target.value }))
                }
                className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm"
                required
              >
                <option value="">Select user</option>
                {doctorUsers.map((u) => (
                  <option key={u.id} value={u.id}>
                    {u.full_name || u.email} ({u.email})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Specialty</label>
              <input
                type="text"
                value={editingId ? editForm.specialty : form.specialty}
                onChange={(e) =>
                  editingId
                    ? setEditForm((f) => ({ ...f, specialty: e.target.value }))
                    : setForm((f) => ({ ...f, specialty: e.target.value }))
                }
                className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">License number</label>
              <input
                type="text"
                value={editingId ? editForm.license_number : form.license_number}
                onChange={(e) =>
                  editingId
                    ? setEditForm((f) => ({ ...f, license_number: e.target.value }))
                    : setForm((f) => ({ ...f, license_number: e.target.value }))
                }
                className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">NPI</label>
              <input
                type="text"
                value={editingId ? editForm.npi : form.npi}
                onChange={(e) =>
                  editingId
                    ? setEditForm((f) => ({ ...f, npi: e.target.value }))
                    : setForm((f) => ({ ...f, npi: e.target.value }))
                }
                className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Department</label>
              <select
                value={editingId ? editForm.department : form.department}
                onChange={(e) =>
                  editingId
                    ? setEditForm((f) => ({ ...f, department: e.target.value }))
                    : setForm((f) => ({ ...f, department: e.target.value }))
                }
                className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm"
              >
                {DEPARTMENTS.map((d) => (
                  <option key={d} value={d}>
                    {d}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Phone</label>
              <input
                type="text"
                value={editingId ? editForm.phone : form.phone}
                onChange={(e) =>
                  editingId
                    ? setEditForm((f) => ({ ...f, phone: e.target.value }))
                    : setForm((f) => ({ ...f, phone: e.target.value }))
                }
                className="w-full px-3 py-2 rounded-lg border border-gray-300 text-sm"
              />
            </div>
            <div className="sm:col-span-2 flex gap-2">
              <button
                type="submit"
                disabled={submitting}
                className="px-4 py-2 rounded-lg bg-blue-600 text-white text-sm font-medium hover:bg-blue-700 disabled:opacity-50"
              >
                {submitting ? "Saving…" : editingId ? "Save" : "Create"}
              </button>
              {(showForm || editingId) && (
                <button
                  type="button"
                  onClick={() => {
                    setShowForm(false);
                    setEditingId(null);
                  }}
                  className="px-4 py-2 rounded-lg border border-gray-300 text-sm font-medium text-gray-700 hover:bg-gray-50"
                >
                  Cancel
                </button>
              )}
            </div>
          </form>
        </div>
      )}

      <div className="rounded-xl border border-gray-200 bg-white overflow-hidden">
        {loading ? (
          <div className="p-8 text-center text-gray-500">Loading doctor profiles…</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-gray-50 border-b border-gray-200">
                <tr>
                  <th className="text-left px-4 py-3 font-semibold text-gray-700">Name</th>
                  <th className="text-left px-4 py-3 font-semibold text-gray-700">Specialty</th>
                  <th className="text-left px-4 py-3 font-semibold text-gray-700">License</th>
                  <th className="text-left px-4 py-3 font-semibold text-gray-700">NPI</th>
                  <th className="text-left px-4 py-3 font-semibold text-gray-700">Department</th>
                  <th className="text-left px-4 py-3 font-semibold text-gray-700">Phone</th>
                  <th className="text-right px-4 py-3 font-semibold text-gray-700">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {doctors.map((d) => (
                  <tr key={d.id} className="hover:bg-gray-50">
                    <td className="px-4 py-3 text-gray-900">{getUserName(d.user_id)}</td>
                    <td className="px-4 py-3 text-gray-700">{d.specialty || "—"}</td>
                    <td className="px-4 py-3 text-gray-700">{d.license_number || "—"}</td>
                    <td className="px-4 py-3 text-gray-700">{d.npi || "—"}</td>
                    <td className="px-4 py-3 text-gray-700">{d.department || "—"}</td>
                    <td className="px-4 py-3 text-gray-700">{d.phone || "—"}</td>
                    <td className="px-4 py-3 text-right">
                      {deleteConfirm === d.id ? (
                        <span className="flex items-center justify-end gap-2">
                          <span className="text-xs text-gray-600">Delete?</span>
                          <button
                            type="button"
                            onClick={() => handleDelete(d.id)}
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
                            onClick={() => startEdit(d)}
                            className="p-1.5 rounded text-gray-600 hover:bg-gray-100"
                            title="Edit"
                          >
                            <Pencil size={14} />
                          </button>
                          <button
                            type="button"
                            onClick={() => setDeleteConfirm(d.id)}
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
        {!loading && doctors.length === 0 && (
          <div className="p-8 text-center text-gray-500">No doctor profiles yet.</div>
        )}
      </div>
    </PageShell>
  );
}
