import axios from "axios";

const api = axios.create({ baseURL: "/api/v1" });

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem("token");
      localStorage.removeItem("user");
      if (window.location.pathname !== "/login") window.location.href = "/login";
    }
    return Promise.reject(err);
  }
);

export const authAPI = {
  login: (data) => api.post("/auth/login", data),
  me: () => api.get("/auth/me"),
  changePassword: (data) => api.post("/auth/change-password", data),
};

export const adminAPI = {
  listUsers: () => api.get("/admin/users"),
  createUser: (data) => api.post("/admin/users", data),
  updateUser: (id, data) => api.put(`/admin/users/${id}`, data),
  deleteUser: (id) => api.delete(`/admin/users/${id}`),
  listDoctors: () => api.get("/admin/doctors"),
  createDoctor: (data) => api.post("/admin/doctors", data),
  updateDoctor: (id, data) => api.put(`/admin/doctors/${id}`, data),
  deleteDoctor: (id) => api.delete(`/admin/doctors/${id}`),
  auditLog: (limit = 100) => api.get("/admin/audit-log", { params: { limit } }),
};

export const connectionsAPI = {
  types: () => api.get("/connections/types"),
  list: () => api.get("/connections/"),
  create: (data) => api.post("/connections/", data),
  update: (id, data) => api.put(`/connections/${id}`, data),
  remove: (id) => api.delete(`/connections/${id}`),
  test: (id) => api.post(`/connections/${id}/test`),
};

export const mappingsAPI = {
  targetSchema: () => api.get("/mappings/target-schema"),
  introspect: (connId) => api.post(`/mappings/introspect/${connId}`),
  list: (connectionId) =>
    api.get("/mappings/", { params: connectionId ? { connection_id: connectionId } : {} }),
  create: (data) => api.post("/mappings/", data),
  remove: (id) => api.delete(`/mappings/${id}`),
  syncJobs: (connectionId) =>
    api.get("/mappings/sync-jobs", { params: connectionId ? { connection_id: connectionId } : {} }),
  runSync: (connectionId) => api.post("/mappings/sync-jobs/run", { connection_id: connectionId }),
};

export default api;
