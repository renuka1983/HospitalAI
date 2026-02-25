import { useEffect, useState } from "react";
import PageShell from "../components/PageShell";
import Card from "../components/Card";
import ModuleNote from "../components/ModuleNote";
import PatientSelector from "../components/PatientSelector";
import { clinicalRecordsAPI } from "../api/client";
import { useAuth } from "../components/AuthContext";
import { useTimeFilter } from "../components/TimeFilterContext";

const MODALITIES = ["xray", "mri", "ecg", "echo", "ct", "ultrasound", "other"];

export default function LabImagingResults() {
  const { hasRole } = useAuth();
  const { days, from, to, label, key: timeFilterKey } = useTimeFilter();
  const canRadiologyReview = hasRole("radiologist");
  const canDeleteImaging = hasRole("super_admin") || hasRole("admin") || hasRole("radiologist");
  const [patientId, setPatientId] = useState("");
  const [labs, setLabs] = useState([]);
  const [imaging, setImaging] = useState([]);
  const [selectedImaging, setSelectedImaging] = useState(null);
  const [timeline, setTimeline] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [imagingDiag, setImagingDiag] = useState(null);
  const [imagingFile, setImagingFile] = useState(null);
  const [imagingPreviewUrl, setImagingPreviewUrl] = useState("");
  const [overrideForm, setOverrideForm] = useState({
    override_diagnosis: "",
    review_note: "",
  });
  const [signoffForm, setSignoffForm] = useState({
    final_diagnosis: "",
    signoff_note: "",
  });

  const [labForm, setLabForm] = useState({
    test_name: "WBC",
    value: "12.4",
    unit: "10^9/L",
    reference_range: "4.0-11.0",
    abnormal_flag: "H",
    status: "final",
  });
  const [imgForm, setImgForm] = useState({
    modality: "xray",
    findings_text: "Bilateral infiltrates and patchy consolidation. Concern for pneumonia.",
    source_system: "PACS",
  });

  useEffect(() => {
    return () => {
      if (imagingPreviewUrl) {
        URL.revokeObjectURL(imagingPreviewUrl);
      }
    };
  }, [imagingPreviewUrl]);

  const loadHistory = async (pid) => {
    if (!pid) return;
    setLoading(true);
    try {
      const [labsRes, imgRes] = await Promise.all([
        clinicalRecordsAPI.listLabResults(pid, 200, { days, from, to }),
        clinicalRecordsAPI.listImagingResults(pid, 200, { days, from, to }),
      ]);
      setLabs(labsRes.data || []);
      const imgRows = imgRes.data || [];
      setImaging(imgRows);
      if (selectedImaging?.imaging_result_id) {
        const updated = imgRows.find((r) => r.imaging_result_id === selectedImaging.imaging_result_id);
        setSelectedImaging(updated || null);
      } else {
        setSelectedImaging(imgRows[0] || null);
      }
    } catch (e) {
      setError(e.response?.data?.detail || e.message || "Failed to load lab/imaging history");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (patientId) {
      loadHistory(patientId);
    }
  }, [timeFilterKey]);

  useEffect(() => {
    const loadTimeline = async () => {
      if (!selectedImaging?.imaging_result_id) {
        setTimeline([]);
        return;
      }
      try {
        const { data } = await clinicalRecordsAPI.imagingTimeline(selectedImaging.imaging_result_id);
        setTimeline(data?.timeline || []);
      } catch (e) {
        console.error(e);
        setTimeline([]);
      }
    };
    loadTimeline();
  }, [selectedImaging?.imaging_result_id]);

  const saveLab = async () => {
    if (!patientId) return;
    setError("");
    try {
      await clinicalRecordsAPI.createLabResult({ patient_id: patientId, ...labForm });
      await loadHistory(patientId);
    } catch (e) {
      setError(e.response?.data?.detail || e.message || "Failed to save lab result");
    }
  };

  const runImagingDL = async () => {
    if (!patientId) return;
    setError("");
    try {
      const { data } = await clinicalRecordsAPI.predictImaging({
        patient_id: patientId,
        ...imgForm,
        image_base64: "",
        run_dl_diagnosis: true,
      });
      setImagingDiag(data);
    } catch (e) {
      setError(e.response?.data?.detail || e.message || "Failed imaging prediction");
    }
  };

  const uploadAndSaveImaging = async () => {
    if (!patientId || !imagingFile) return;
    setError("");
    try {
      const formData = new FormData();
      formData.append("patient_id", patientId);
      formData.append("modality", imgForm.modality);
      formData.append("findings_text", imgForm.findings_text || "");
      formData.append("source_system", imgForm.source_system || "PACS");
      formData.append("run_dl_diagnosis", "true");
      formData.append("file", imagingFile);
      const { data } = await clinicalRecordsAPI.uploadImagingFile(formData);
      setImagingDiag(data?.diagnosis || null);
      await loadHistory(patientId);
    } catch (e) {
      setError(e.response?.data?.detail || e.message || "Failed to upload imaging result");
    }
  };

  const applyOverride = async () => {
    if (!selectedImaging?.imaging_result_id) return;
    setError("");
    try {
      await clinicalRecordsAPI.overrideImagingResult(selectedImaging.imaging_result_id, overrideForm);
      await loadHistory(patientId);
      const { data } = await clinicalRecordsAPI.imagingTimeline(selectedImaging.imaging_result_id);
      setTimeline(data?.timeline || []);
    } catch (e) {
      setError(e.response?.data?.detail || e.message || "Failed to override diagnosis");
    }
  };

  const applySignoff = async () => {
    if (!selectedImaging?.imaging_result_id) return;
    setError("");
    try {
      await clinicalRecordsAPI.signoffImagingResult(selectedImaging.imaging_result_id, signoffForm);
      await loadHistory(patientId);
      const { data } = await clinicalRecordsAPI.imagingTimeline(selectedImaging.imaging_result_id);
      setTimeline(data?.timeline || []);
    } catch (e) {
      setError(e.response?.data?.detail || e.message || "Failed final sign-off");
    }
  };

  const deleteSelectedImaging = async () => {
    if (!selectedImaging?.imaging_result_id) return;
    const ok = window.confirm("Delete this imaging result permanently?");
    if (!ok) return;
    setError("");
    try {
      await clinicalRecordsAPI.deleteImagingResult(selectedImaging.imaging_result_id);
      setTimeline([]);
      setSelectedImaging(null);
      setImagingDiag(null);
      if (imagingPreviewUrl) {
        URL.revokeObjectURL(imagingPreviewUrl);
        setImagingPreviewUrl("");
      }
      await loadHistory(patientId);
    } catch (e) {
      setError(e.response?.data?.detail || e.message || "Failed to delete imaging result");
    }
  };

  return (
    <PageShell title="Lab & Imaging Results">
      <ModuleNote
        about="This module captures laboratory and imaging results. Imaging studies can run a DL diagnosis model to suggest probable conditions."
        dataSource="Lab data is captured from LIS/manual entry and imaging data from PACS upload streams or manual uploads."
        instructions="Select a patient first. Save lab results in the lab section. In imaging, upload a file, run DL diagnosis, save, then use review workflow for radiologist override and final sign-off. You can also delete an imaging result from the viewer panel. Allowed upload types: JPG/JPEG, PNG, WEBP, GIF, DICOM (.dcm), max 15 MB. History lists follow the selected time window."
      />

      <PatientSelector
        onPatientLoaded={(p) => {
          const pid = p?.patient_id || "";
          setPatientId(pid);
          setLabs([]);
          setImaging([]);
          setSelectedImaging(null);
          setImagingDiag(null);
          setError("");
          if (pid) loadHistory(pid);
        }}
      />

      {error && <div className="text-sm text-red-700 bg-red-50 border border-red-200 rounded-lg p-3">{error}</div>}

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <Card title="Lab Results">
          <div className="space-y-3">
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Test name</label>
              <input className="w-full border rounded-lg px-3 py-2 text-sm" value={labForm.test_name} onChange={(e) => setLabForm((p) => ({ ...p, test_name: e.target.value }))} />
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">Value</label>
                <input className="w-full border rounded-lg px-3 py-2 text-sm" value={labForm.value} onChange={(e) => setLabForm((p) => ({ ...p, value: e.target.value }))} />
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">Unit</label>
                <input className="w-full border rounded-lg px-3 py-2 text-sm" value={labForm.unit} onChange={(e) => setLabForm((p) => ({ ...p, unit: e.target.value }))} />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">Reference range</label>
                <input className="w-full border rounded-lg px-3 py-2 text-sm" value={labForm.reference_range} onChange={(e) => setLabForm((p) => ({ ...p, reference_range: e.target.value }))} />
              </div>
              <div>
                <label className="block text-xs font-medium text-gray-600 mb-1">Abnormal flag</label>
                <input className="w-full border rounded-lg px-3 py-2 text-sm" value={labForm.abnormal_flag} onChange={(e) => setLabForm((p) => ({ ...p, abnormal_flag: e.target.value }))} />
              </div>
            </div>
            <button disabled={!patientId} onClick={saveLab} className="px-4 py-2 rounded-lg bg-blue-600 text-white text-sm font-medium hover:bg-blue-700 disabled:opacity-50">
              Save Lab Result
            </button>
          </div>
        </Card>

        <Card title="Imaging Results + DL Diagnosis">
          <div className="space-y-3">
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Modality</label>
              <select className="w-full border rounded-lg px-3 py-2 text-sm" value={imgForm.modality} onChange={(e) => setImgForm((p) => ({ ...p, modality: e.target.value }))}>
                {MODALITIES.map((m) => <option key={m} value={m}>{m.toUpperCase()}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Findings text</label>
              <textarea rows={4} className="w-full border rounded-lg px-3 py-2 text-sm" value={imgForm.findings_text} onChange={(e) => setImgForm((p) => ({ ...p, findings_text: e.target.value }))} />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Upload imaging file</label>
              <input
                type="file"
                accept="image/*,.dcm"
                className="w-full border rounded-lg px-3 py-2 text-sm bg-white"
                onChange={(e) => {
                  const f = e.target.files?.[0] || null;
                  setImagingFile(f);
                  if (imagingPreviewUrl) URL.revokeObjectURL(imagingPreviewUrl);
                  if (f && f.type.startsWith("image/")) {
                    setImagingPreviewUrl(URL.createObjectURL(f));
                  } else {
                    setImagingPreviewUrl("");
                  }
                }}
              />
              <p className="mt-1 text-xs text-gray-500">
                Allowed: JPG, JPEG, PNG, WEBP, GIF, DICOM (.dcm). Max file size: 15 MB.
              </p>
            </div>
            <div className="flex gap-2">
              <button disabled={!patientId} onClick={runImagingDL} className="px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-medium hover:bg-indigo-700 disabled:opacity-50">
                Run DL Diagnosis (Findings)
              </button>
              <button disabled={!patientId || !imagingFile} onClick={uploadAndSaveImaging} className="px-4 py-2 rounded-lg bg-blue-600 text-white text-sm font-medium hover:bg-blue-700 disabled:opacity-50">
                Upload & Save Imaging
              </button>
            </div>
            {imagingDiag && (
              <div className="text-sm bg-indigo-50 border border-indigo-200 rounded-lg p-3">
                <div><strong>Diagnosis:</strong> {imagingDiag.predicted_diagnosis || "-"}</div>
                <div><strong>Confidence:</strong> {Math.round((imagingDiag.confidence || 0) * 100)}%</div>
                <div><strong>Model:</strong> {imagingDiag.model_name || "-"} ({imagingDiag.model_family || "-"})</div>
              </div>
            )}
          </div>
        </Card>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <Card title={`Recent Lab Results (${label})`}>
          {loading ? (
            <p className="text-sm text-gray-500">Loading...</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full text-sm">
                <thead>
                  <tr className="text-left text-gray-500 border-b">
                    <th className="py-2 pr-3">Test</th>
                    <th className="py-2 pr-3">Value</th>
                    <th className="py-2 pr-3">Flag</th>
                    <th className="py-2 pr-3">Date</th>
                  </tr>
                </thead>
                <tbody>
                  {labs.map((r) => (
                    <tr key={r.lab_result_id} className="border-b">
                      <td className="py-2 pr-3">{r.test_name}</td>
                      <td className="py-2 pr-3">{`${r.value || ""} ${r.unit || ""}`.trim()}</td>
                      <td className="py-2 pr-3">{r.abnormal_flag || "-"}</td>
                      <td className="py-2 pr-3">{(r.collected_at || "").slice(0, 16).replace("T", " ")}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>

        <Card title={`Recent Imaging Results (${label})`}>
          {loading ? (
            <p className="text-sm text-gray-500">Loading...</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full text-sm">
                <thead>
                  <tr className="text-left text-gray-500 border-b">
                    <th className="py-2 pr-3">Modality</th>
                    <th className="py-2 pr-3">Predicted diagnosis</th>
                    <th className="py-2 pr-3">Final diagnosis</th>
                    <th className="py-2 pr-3">Confidence</th>
                    <th className="py-2 pr-3">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {imaging.map((r) => (
                    <tr
                      key={r.imaging_result_id}
                      className={`border-b cursor-pointer ${selectedImaging?.imaging_result_id === r.imaging_result_id ? "bg-indigo-50" : ""}`}
                      onClick={() => setSelectedImaging(r)}
                    >
                      <td className="py-2 pr-3">{(r.modality || "").toUpperCase()}</td>
                      <td className="py-2 pr-3">{r.predicted_diagnosis || "-"}</td>
                      <td className="py-2 pr-3">{r.final_diagnosis || r.override_diagnosis || "-"}</td>
                      <td className="py-2 pr-3">{r.prediction_confidence ? `${Math.round(r.prediction_confidence * 100)}%` : "-"}</td>
                      <td className="py-2 pr-3">{r.workflow_status || "-"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>

        <Card title="Imaging Viewer & Review Workflow">
          {!selectedImaging ? (
            <p className="text-sm text-gray-500">Select an imaging result to view and review.</p>
          ) : (
            <div className="space-y-4">
              <div className="rounded-lg border bg-gray-50 p-3 min-h-[220px] flex items-center justify-center">
                {selectedImaging.image_base64 ? (
                  <img
                    src={`data:${selectedImaging.image_content_type || "image/jpeg"};base64,${selectedImaging.image_base64}`}
                    alt="Imaging preview"
                    className="max-h-[320px] max-w-full rounded object-contain"
                  />
                ) : imagingPreviewUrl ? (
                  <img src={imagingPreviewUrl} alt="Uploaded imaging preview" className="max-h-[320px] max-w-full rounded object-contain" />
                ) : (
                  <span className="text-sm text-gray-400">No image preview available</span>
                )}
              </div>

              <div className="text-sm bg-indigo-50 border border-indigo-200 rounded-lg p-3">
                <div><strong>Predicted:</strong> {selectedImaging.predicted_diagnosis || "-"}</div>
                <div><strong>Override:</strong> {selectedImaging.override_diagnosis || "-"}</div>
                <div><strong>Final:</strong> {selectedImaging.final_diagnosis || "-"}</div>
                <div><strong>Status:</strong> {selectedImaging.workflow_status || "-"}</div>
              </div>

              <div className="flex justify-end">
                <button
                  disabled={!canDeleteImaging}
                  onClick={deleteSelectedImaging}
                  className="px-3 py-2 rounded-lg bg-red-600 text-white text-sm font-medium hover:bg-red-700 disabled:opacity-50"
                >
                  Delete Image
                </button>
              </div>
              {!canDeleteImaging && (
                <p className="text-xs text-amber-700">Only `super_admin`, `admin`, or `radiologist` can delete imaging records.</p>
              )}

              <div className="space-y-2 border rounded-lg p-3">
                <p className="text-sm font-semibold text-gray-700">Radiologist Override</p>
                <input
                  placeholder="Override diagnosis"
                  className="w-full border rounded-lg px-3 py-2 text-sm"
                  value={overrideForm.override_diagnosis}
                  onChange={(e) => setOverrideForm((p) => ({ ...p, override_diagnosis: e.target.value }))}
                />
                <textarea
                  rows={2}
                  placeholder="Review note"
                  className="w-full border rounded-lg px-3 py-2 text-sm"
                  value={overrideForm.review_note}
                  onChange={(e) => setOverrideForm((p) => ({ ...p, review_note: e.target.value }))}
                />
                <button
                  disabled={!canRadiologyReview}
                  onClick={applyOverride}
                  className="px-3 py-2 rounded-lg bg-amber-600 text-white text-sm font-medium hover:bg-amber-700 disabled:opacity-50"
                >
                  Apply Override
                </button>
                {!canRadiologyReview && (
                  <p className="text-xs text-amber-700">Only users with role `radiologist` can override diagnosis.</p>
                )}
              </div>

              <div className="space-y-2 border rounded-lg p-3">
                <p className="text-sm font-semibold text-gray-700">Final Sign-off</p>
                <input
                  placeholder="Final diagnosis (optional)"
                  className="w-full border rounded-lg px-3 py-2 text-sm"
                  value={signoffForm.final_diagnosis}
                  onChange={(e) => setSignoffForm((p) => ({ ...p, final_diagnosis: e.target.value }))}
                />
                <textarea
                  rows={2}
                  placeholder="Sign-off note"
                  className="w-full border rounded-lg px-3 py-2 text-sm"
                  value={signoffForm.signoff_note}
                  onChange={(e) => setSignoffForm((p) => ({ ...p, signoff_note: e.target.value }))}
                />
                <button
                  disabled={!canRadiologyReview}
                  onClick={applySignoff}
                  className="px-3 py-2 rounded-lg bg-emerald-600 text-white text-sm font-medium hover:bg-emerald-700 disabled:opacity-50"
                >
                  Final Sign-off
                </button>
                {!canRadiologyReview && (
                  <p className="text-xs text-amber-700">Only users with role `radiologist` can perform final sign-off.</p>
                )}
              </div>

              <div className="space-y-2 border rounded-lg p-3">
                <p className="text-sm font-semibold text-gray-700">Audit Timeline</p>
                {timeline.length === 0 ? (
                  <p className="text-xs text-gray-500">No audit events yet for this study.</p>
                ) : (
                  <div className="space-y-2">
                    {timeline.map((ev) => (
                      <div key={ev.audit_event_id} className="text-xs border rounded-md p-2 bg-gray-50">
                        <div className="font-medium text-gray-700">
                          {ev.event_type?.replaceAll("_", " ") || "event"}
                        </div>
                        <div className="text-gray-500">
                          {(ev.created_at || "").slice(0, 19).replace("T", " ")}
                          {ev.actor_name ? ` | ${ev.actor_name}` : ""}
                        </div>
                        <div className="text-gray-600">{JSON.stringify(ev.details || {})}</div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )}
        </Card>
      </div>
    </PageShell>
  );
}

