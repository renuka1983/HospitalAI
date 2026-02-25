import { useState } from "react";
import PageShell from "../components/PageShell";
import Card from "../components/Card";
import StatCard from "../components/StatCard";
import ModuleNote from "../components/ModuleNote";
import { integrationAPI } from "../api/client";
import { FileCode, UserCheck, CheckCircle } from "lucide-react";
import { useTimeFilter } from "../components/TimeFilterContext";

const SAMPLE_HL7 = `MSH|^~\\&|ADT|HOSPITAL|ANALYTICS|HQ|20260223||ADT^A01|MSG001|P|2.5
PID|1||P12345^^^MRN||Doe^John||19500115|M
DG1|1||J18.9^Pneumonia^ICD10`;

export default function DataIntegration() {
  const { days, from, to } = useTimeFilter();
  const [hl7Raw, setHl7Raw] = useState(SAMPLE_HL7);
  const [parseResult, setParseResult] = useState(null);
  const [parseLoading, setParseLoading] = useState(false);

  const [mpiForm, setMpiForm] = useState({
    patient_id: "P001",
    mrn: "MRN001",
    first_name: "John",
    last_name: "Doe",
    dob: "1990-01-15",
    gender: "M",
  });
  const [mpiResult, setMpiResult] = useState(null);
  const [mpiLoading, setMpiLoading] = useState(false);

  const [qualityForm, setQualityForm] = useState({
    source: "EHR",
    records: JSON.stringify([{ id: "1", name: "John", dob: "1990-01-15" }, { id: "2", name: "Jane" }], null, 2),
    required_fields: "id,name,dob",
  });
  const [qualityResult, setQualityResult] = useState(null);
  const [qualityLoading, setQualityLoading] = useState(false);
  const [patientLocked, setPatientLocked] = useState(false);

  const handleParse = async () => {
    setParseLoading(true);
    setParseResult(null);
    try {
      const { data } = await integrationAPI.parseHL7({ raw_message: hl7Raw }, { days, from, to });
      setParseResult(data);
    } catch (err) {
      setParseResult({ error: err.response?.data?.message || err.message });
    } finally {
      setParseLoading(false);
    }
  };

  const handleMpiSubmit = async (e) => {
    e.preventDefault();
    setMpiLoading(true);
    setMpiResult(null);
    try {
      const { data } = await integrationAPI.registerMPI(mpiForm, { days, from, to });
      setMpiResult(data);
    } catch (err) {
      setMpiResult({ error: err.response?.data?.message || err.message });
    } finally {
      setMpiLoading(false);
    }
  };

  const handleQualitySubmit = async (e) => {
    e.preventDefault();
    setQualityLoading(true);
    setQualityResult(null);
    let records;
    try {
      records = JSON.parse(qualityForm.records);
    } catch {
      setQualityResult({ error: "Invalid JSON in records." });
      setQualityLoading(false);
      return;
    }
    try {
      const { data } = await integrationAPI.dataQualityCheck({
        source: qualityForm.source,
        records,
        required_fields: qualityForm.required_fields.split(",").map((s) => s.trim()).filter(Boolean),
      }, { days, from, to });
      setQualityResult(data);
    } catch (err) {
      setQualityResult({ error: err.response?.data?.message || err.message });
    } finally {
      setQualityLoading(false);
    }
  };

  return (
    <PageShell title="Data Integration">
      <div className="space-y-6">
        <ModuleNote
          about="The Data Integration module provides three essential interoperability tools: HL7 v2 Message Parser decodes raw HL7 messages (ADT, ORU, etc.) into structured fields. Master Patient Index (MPI) manages unique patient identities across systems and detects duplicates. Data Quality Engine validates incoming records for completeness, format accuracy, and required field presence."
          dataSource="HL7 messages arrive from upstream clinical systems (ADT feeds, lab interfaces, radiology). MPI data aggregates patient demographics across all connected facilities. Data quality checks run against any structured data source (EHR exports, lab feeds, claims files)."
          instructions="HL7 Parser: a sample ADT^A01 message is pre-filled in the text area -- click 'Parse' to extract message type, event type, patient ID, and all parsed segments. You can paste any valid HL7 v2 message. MPI: enter patient demographics (ID, MRN, first name, last name, date of birth, gender) and click 'Register' to check for duplicates. Data Quality: enter a source name, paste a JSON array of records into the text area, list required field names (comma-separated, e.g. id, name, dob), and click 'Check Quality' to see completeness %, accuracy %, and issue details."
        />
        <PatientSelector
          onPatientLoaded={(data) => {
            if (data) {
              setMpiForm({
                patient_id: data.patient_id,
                mrn: data.mrn || "",
                first_name: data.first_name || "",
                last_name: data.last_name || "",
                dob: data.dob || "",
                gender: data.gender || "",
              });
              setPatientLocked(true);
              setMpiResult(null);
            } else {
              setPatientLocked(false);
            }
          }}
        />
        <Card title="HL7 Message Parser">
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Raw HL7 message</label>
              <textarea
                value={hl7Raw}
                onChange={(e) => setHl7Raw(e.target.value)}
                rows={6}
                className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm font-mono"
                placeholder="Paste HL7 message…"
              />
            </div>
            <button
              type="button"
              onClick={handleParse}
              disabled={parseLoading}
              className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-50 flex items-center gap-2"
            >
              <FileCode size={18} /> {parseLoading ? "Parsing…" : "Parse"}
            </button>
          </div>
          {parseResult && (
            <div className="mt-6 pt-6 border-t border-gray-100">
              {parseResult.error ? (
                <p className="text-red-600 text-sm">{parseResult.error}</p>
              ) : (
                <div className="space-y-3">
                  <div className="flex flex-wrap gap-4 text-sm">
                    <span><strong>Message type:</strong> {parseResult.message_type ?? "—"}</span>
                    <span><strong>Event type:</strong> {parseResult.event_type ?? "—"}</span>
                    <span><strong>Patient ID:</strong> {parseResult.patient_id ?? "—"}</span>
                  </div>
                  <div>
                    <p className="text-sm font-medium text-gray-700 mb-2">Parsed data</p>
                    <pre className="p-4 rounded-lg bg-gray-50 border border-gray-200 text-xs overflow-x-auto max-h-64 overflow-y-auto">
                      {JSON.stringify(parseResult.parsed_data ?? parseResult, null, 2)}
                    </pre>
                  </div>
                </div>
              )}
            </div>
          )}
        </Card>

        <Card title="Master Patient Index">
          <form onSubmit={handleMpiSubmit} className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Patient ID</label>
                <input
                  type="text"
                  value={mpiForm.patient_id}
                  onChange={(e) => setMpiForm((p) => ({ ...p, patient_id: e.target.value }))}
                  readOnly={patientLocked}
                  className={`w-full rounded-lg border border-gray-300 px-3 py-2 text-sm${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`}
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">MRN</label>
                <input
                  type="text"
                  value={mpiForm.mrn}
                  onChange={(e) => setMpiForm((p) => ({ ...p, mrn: e.target.value }))}
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">First name</label>
                <input
                  type="text"
                  value={mpiForm.first_name}
                  onChange={(e) => setMpiForm((p) => ({ ...p, first_name: e.target.value }))}
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Last name</label>
                <input
                  type="text"
                  value={mpiForm.last_name}
                  onChange={(e) => setMpiForm((p) => ({ ...p, last_name: e.target.value }))}
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">DOB</label>
                <input
                  type="text"
                  value={mpiForm.dob}
                  onChange={(e) => setMpiForm((p) => ({ ...p, dob: e.target.value }))}
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                  placeholder="YYYY-MM-DD"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Gender</label>
                <select
                  value={mpiForm.gender}
                  onChange={(e) => setMpiForm((p) => ({ ...p, gender: e.target.value }))}
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                >
                  <option value="M">M</option>
                  <option value="F">F</option>
                  <option value="O">Other</option>
                </select>
              </div>
            </div>
            <button
              type="submit"
              disabled={mpiLoading}
              className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-50"
            >
              {mpiLoading ? "Registering…" : "Register MPI"}
            </button>
          </form>
          {mpiResult && (
            <div className="mt-4 pt-4 border-t border-gray-100">
              {mpiResult.error ? (
                <p className="text-red-600 text-sm">{mpiResult.error}</p>
              ) : (
                <p className="text-sm text-gray-700 flex items-center gap-2">
                  <UserCheck size={18} />
                  Duplicate: <span className="font-semibold">{mpiResult.is_duplicate ? "Yes" : "No"}</span>
                </p>
              )}
            </div>
          )}
        </Card>

        <Card title="Data Quality Check">
          <form onSubmit={handleQualitySubmit} className="space-y-4">
            <div className="grid grid-cols-1 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Source name</label>
                <input
                  type="text"
                  value={qualityForm.source}
                  onChange={(e) => setQualityForm((p) => ({ ...p, source: e.target.value }))}
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm max-w-xs"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Records (JSON array)</label>
                <textarea
                  value={qualityForm.records}
                  onChange={(e) => setQualityForm((p) => ({ ...p, records: e.target.value }))}
                  rows={6}
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm font-mono"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Required fields (comma-separated)</label>
                <input
                  type="text"
                  value={qualityForm.required_fields}
                  onChange={(e) => setQualityForm((p) => ({ ...p, required_fields: e.target.value }))}
                  className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm max-w-md"
                  placeholder="id,name,dob"
                />
              </div>
            </div>
            <button
              type="submit"
              disabled={qualityLoading}
              className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-50 flex items-center gap-2"
            >
              <CheckCircle size={18} /> {qualityLoading ? "Checking…" : "Run Check"}
            </button>
          </form>
          {qualityResult && (
            <div className="mt-6 pt-6 border-t border-gray-100">
              {qualityResult.error ? (
                <p className="text-red-600 text-sm">{qualityResult.error}</p>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  <StatCard
                    title="Completeness"
                    value={`${qualityResult.completeness ?? qualityResult.completeness_pct ?? 0}%`}
                    icon={CheckCircle}
                    color="green"
                  />
                  <StatCard
                    title="Accuracy"
                    value={`${qualityResult.accuracy ?? qualityResult.accuracy_pct ?? 0}%`}
                    icon={CheckCircle}
                    color="blue"
                  />
                  <StatCard
                    title="Issue count"
                    value={qualityResult.issue_count ?? qualityResult.issues ?? 0}
                    icon={CheckCircle}
                    color="red"
                  />
                </div>
              )}
            </div>
          )}
        </Card>
      </div>
    </PageShell>
  );
}
