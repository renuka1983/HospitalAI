import axios from "axios";

const api = axios.create({ baseURL: "/api/v1" });

const buildTimeParams = (timeWindow = {}) => {
  const params = {};
  if (timeWindow?.days != null && timeWindow.days !== "") params.days = Number(timeWindow.days);
  if (timeWindow?.from) params.from_date = timeWindow.from;
  if (timeWindow?.to) params.to_date = timeWindow.to;
  return params;
};

const withTimeWindow = (payload = {}, timeWindow = {}) => ({
  ...payload,
  ...buildTimeParams(timeWindow),
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

export const diagnosisAPI = {
  predict: (data, timeWindow) => api.post("/diagnosis/predict", withTimeWindow(data, timeWindow)),
};

export const recommendationsAPI = {
  generate: (data, timeWindow) => api.post("/recommendations/generate", withTimeWindow(data, timeWindow)),
};

export const monitoringAPI = {
  check: (data, timeWindow) => api.post("/monitoring/check", withTimeWindow(data, timeWindow)),
  newsScore: (vitals, timeWindow) => api.post("/monitoring/news-score", withTimeWindow(vitals, timeWindow)),
};

export const operationsAPI = {
  dischargeReadiness: (data, timeWindow) => api.post("/operations/discharge-readiness", withTimeWindow(data, timeWindow)),
  staffing: (data, timeWindow) => api.post("/operations/staffing", withTimeWindow(data, timeWindow)),
  supplyOptimisation: (data, timeWindow) => api.post("/operations/supply-optimisation", withTimeWindow(data, timeWindow)),
  edThroughput: (params, timeWindow) => api.post("/operations/ed-throughput", null, { params: { ...(params || {}), ...buildTimeParams(timeWindow) } }),
};

export const qualityAPI = {
  updateMeasure: (data) => api.post("/quality/measures/update", data),
  dashboard: (period, timeWindow) => api.get("/quality/dashboard", { params: { period, ...buildTimeParams(timeWindow) } }),
  reportSafety: (data) => api.post("/quality/safety-events", data),
  safetySummary: (days, timeWindow) =>
    api.get("/quality/safety-summary", { params: { days, ...buildTimeParams(timeWindow) } }),
};

export const financialAPI = {
  codingAnalysis: (data, timeWindow) => api.post("/financial/coding-analysis", withTimeWindow(data, timeWindow)),
  recordDenial: (data) => api.post("/financial/denials/record", data),
  denialAnalysis: (timeWindow) => api.get("/financial/denials/analysis", { params: buildTimeParams(timeWindow) }),
  caseCost: (data, timeWindow) => api.post("/financial/case-cost", withTimeWindow(data, timeWindow)),
  readmissionCost: (params, timeWindow) =>
    api.get("/financial/readmission-cost", { params: { ...(params || {}), ...buildTimeParams(timeWindow) } }),
};

export const infectionAPI = {
  report: (data) => api.post("/infection-control/report", data),
  surveillance: (days, timeWindow) =>
    api.get("/infection-control/surveillance", { params: { days, ...buildTimeParams(timeWindow) } }),
  outbreaks: (days, timeWindow) =>
    api.get("/infection-control/outbreaks", { params: { window_days: days, ...buildTimeParams(timeWindow) } }),
  antimicrobialReview: (data) => api.post("/infection-control/antimicrobial-review", data),
  contacts: (id, timeWindow) => api.get(`/infection-control/contacts/${id}`, { params: buildTimeParams(timeWindow) }),
};

export const analyticsAPI = {
  predictReadmission: (data, timeWindow) => api.post("/analytics/predict-readmission", withTimeWindow(data, timeWindow)),
  predictSepsis: (data, timeWindow) => api.post("/analytics/predict-sepsis", withTimeWindow(data, timeWindow)),
  predictLOS: (data, timeWindow) => api.post("/analytics/predict-los", withTimeWindow(data, timeWindow)),
  compareTreatments: (data, timeWindow) => api.post("/analytics/compare-treatments", withTimeWindow(data, timeWindow)),
  extractEntities: (data, timeWindow) => api.post("/analytics/extract-entities", withTimeWindow(data, timeWindow)),
};

export const engagementAPI = {
  education: (data, timeWindow) => api.post("/engagement/education", withTimeWindow(data, timeWindow)),
  reminders: (data) => api.post("/engagement/reminders", data),
  engagementScore: (data, timeWindow) => api.post("/engagement/engagement-score", withTimeWindow(data, timeWindow)),
  feedback: (data, timeWindow) => api.post("/engagement/feedback", withTimeWindow(data, timeWindow)),
  satisfaction: (timeWindow) => api.get("/engagement/satisfaction", { params: buildTimeParams(timeWindow) }),
};

export const telehealthAPI = {
  schedule: (data, timeWindow) => api.post("/telehealth/sessions/schedule", withTimeWindow(data, timeWindow)),
  complete: (data, timeWindow) => api.post("/telehealth/sessions/complete", withTimeWindow(data, timeWindow)),
  upcoming: (providerId, timeWindow) =>
    api.get("/telehealth/sessions/upcoming", { params: { provider_id: providerId, ...buildTimeParams(timeWindow) } }),
  recordRPM: (data, timeWindow) => api.post("/telehealth/rpm/reading", withTimeWindow(data, timeWindow)),
  rpmSummary: (id, days, timeWindow) =>
    api.get(`/telehealth/rpm/summary/${id}`, { params: { days, ...buildTimeParams(timeWindow) } }),
  utilisation: (timeWindow) => api.get("/telehealth/utilisation", { params: buildTimeParams(timeWindow) }),
};

export const workforceAPI = {
  register: (data, timeWindow) => api.post("/workforce/staff/register", withTimeWindow(data, timeWindow)),
  getStaff: (id) => api.get(`/workforce/staff/${id}`),
  assignTraining: (data, timeWindow) => api.post("/workforce/training/assign", withTimeWindow(data, timeWindow)),
  completeTraining: (id) => api.post(`/workforce/training/complete/${id}`),
  trainingStatus: (id, timeWindow) => api.get(`/workforce/training/status/${id}`, { params: buildTimeParams(timeWindow) }),
  overdueTraining: (timeWindow) => api.get("/workforce/training/overdue", { params: buildTimeParams(timeWindow) }),
  recordPerformance: (data, timeWindow) => api.post("/workforce/performance/record", withTimeWindow(data, timeWindow)),
  getPerformance: (id, timeWindow) => api.get(`/workforce/performance/${id}`, { params: buildTimeParams(timeWindow) }),
  department: (name, timeWindow) => api.get(`/workforce/department/${name}`, { params: buildTimeParams(timeWindow) }),
};

export const populationAPI = {
  stratify: (data, timeWindow) => api.post("/population-health/stratify", data, { params: buildTimeParams(timeWindow) }),
  assessSDOH: (data, timeWindow) => api.post("/population-health/sdoh/assess", withTimeWindow(data, timeWindow)),
  sdohSummary: (timeWindow) => api.get("/population-health/sdoh/summary", { params: buildTimeParams(timeWindow) }),
  createCampaign: (data, timeWindow) => api.post("/population-health/campaigns/create", withTimeWindow(data, timeWindow)),
  campaignSummary: (timeWindow) => api.get("/population-health/campaigns/summary", { params: buildTimeParams(timeWindow) }),
  equityAnalysis: (data, timeWindow) => api.post("/population-health/equity-analysis", withTimeWindow(data, timeWindow)),
};

export const integrationAPI = {
  parseHL7: (data, timeWindow) => api.post("/integration/hl7/parse", withTimeWindow(data, timeWindow)),
  registerMPI: (data, timeWindow) => api.post("/integration/mpi/register", withTimeWindow(data, timeWindow)),
  searchMPI: (params, timeWindow) => api.get("/integration/mpi/search", { params: { ...(params || {}), ...buildTimeParams(timeWindow) } }),
  dataQualityCheck: (data, timeWindow) => api.post("/integration/data-quality/check", withTimeWindow(data, timeWindow)),
  dataQualitySummary: (timeWindow) => api.get("/integration/data-quality/summary", { params: buildTimeParams(timeWindow) }),
};

export const patientsAPI = {
  list: (timeWindow) => api.get("/patients/", { params: buildTimeParams(timeWindow) }),
  get: (id, timeWindow) => api.get(`/patients/${id}`, { params: buildTimeParams(timeWindow) }),
  quick360: (id, timeWindow) => api.get(`/patients/${id}/quick-360`, { params: buildTimeParams(timeWindow) }),
};

export const clusteringAPI = {
  getClusters: (method, timeWindow) => api.get("/clustering/clusters", { params: { method, ...buildTimeParams(timeWindow) } }),
  getClusterPatients: (method, clusterId, timeWindow) =>
    api.get(`/clustering/clusters/${clusterId}/patients`, { params: { method, ...buildTimeParams(timeWindow) } }),
  refresh: (method) => api.post("/clustering/clusters/refresh", null, { params: method ? { method } : {} }),
};

export const mlAPI = {
  trainAll: () => api.post("/ml/train/all"),
  trainOne: (taskName) => api.post(`/ml/train/${taskName}`),
  predictTask: (taskName, payload) => api.post(`/ml/predict/${taskName}`, payload),
  trainingRuns: (taskName, limit = 100) =>
    api.get("/ml/training/runs", { params: { task_name: taskName || undefined, limit } }),
  trainingRun: (runId) => api.get(`/ml/training/runs/${runId}`),
  modelVersions: (taskName, limit = 200) =>
    api.get("/ml/models/versions", { params: { task_name: taskName || undefined, limit } }),
  promoteModel: (payload) => api.post("/ml/models/promote", payload),
  monitoringSummary: () => api.get("/ml/monitoring/summary"),
  driftAlerts: (status, limit = 200) => api.get("/ml/monitoring/drift", { params: { status: status || undefined, limit } }),
  opsSummary: (limit = 20, timeWindow) =>
    api.get("/ml/ops/summary", { params: { limit, ...buildTimeParams(timeWindow) } }),
};

export const aiAPI = {
  insights: (payload) => api.post("/ai/insights", payload),
};

export const clinicalRecordsAPI = {
  createPatientForm: (payload) => api.post("/clinical-records/patients/create-form", payload),
  createPatientHL7: (payload) => api.post("/clinical-records/patients/create-hl7", payload),
  listPatients: (limit = 100) => api.get("/clinical-records/patients/list", { params: { limit } }),
  createLabResult: (payload) => api.post("/clinical-records/labs/results", payload),
  listLabResults: (patientId, limit = 50, timeWindow) =>
    api.get(`/clinical-records/labs/results/${patientId}`, { params: { limit, ...buildTimeParams(timeWindow) } }),
  predictImaging: (payload) => api.post("/clinical-records/imaging/predict", payload),
  createImagingResult: (payload) => api.post("/clinical-records/imaging/results", payload),
  uploadImagingFile: (formData) => api.post("/clinical-records/imaging/upload", formData),
  overrideImagingResult: (imagingResultId, payload) =>
    api.post(`/clinical-records/imaging/results/${imagingResultId}/override`, payload),
  signoffImagingResult: (imagingResultId, payload) =>
    api.post(`/clinical-records/imaging/results/${imagingResultId}/signoff`, payload),
  deleteImagingResult: (imagingResultId) =>
    api.delete(`/clinical-records/imaging/results/${imagingResultId}`),
  imagingTimeline: (imagingResultId) =>
    api.get(`/clinical-records/imaging/results/${imagingResultId}/timeline`),
  listImagingResults: (patientId, limit = 50, timeWindow) =>
    api.get(`/clinical-records/imaging/results/${patientId}`, { params: { limit, ...buildTimeParams(timeWindow) } }),
};

export const healthAPI = {
  check: () => axios.get("/health"),
};

export default api;
