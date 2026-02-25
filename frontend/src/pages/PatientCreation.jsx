import { useEffect, useState } from "react";
import PageShell from "../components/PageShell";
import Card from "../components/Card";
import ModuleNote from "../components/ModuleNote";
import { clinicalRecordsAPI } from "../api/client";

const TABS = ["Create via Form", "Create via HL7"];

const SAMPLE_HL7 = `MSH|^~\\&|ADT|HOSPITAL|ANALYTICS|HQ|20260223||ADT^A01|MSG1001|P|2.5
PID|1||P90001^^^MRN||Doe^Alice||19860321|F
DG1|1||J45.901^Asthma^ICD10`;

export default function PatientCreation() {
  const [tab, setTab] = useState(0);
  const [patients, setPatients] = useState([]);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [loading, setLoading] = useState(false);

  const [form, setForm] = useState({
    patient_id: "",
    mrn: "",
    first_name: "",
    last_name: "",
    dob: "",
    gender: "F",
    risk_score: 0.25,
    chronic_conditions: 1,
    prior_admissions_12m: 0,
    mobility_status: "ambulatory",
    diagnoses: "",
    medications: "",
  });
  const [hl7, setHl7] = useState(SAMPLE_HL7);

  const refreshPatients = async () => {
    try {
      const { data } = await clinicalRecordsAPI.listPatients(30);
      setPatients(data || []);
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    refreshPatients();
  }, []);

  const submitFormCreate = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    setSuccess("");
    try {
      const { data } = await clinicalRecordsAPI.createPatientForm(form);
      setSuccess(`Created patient ${data?.patient?.patient_id || ""} from form.`);
      await refreshPatients();
    } catch (e) {
      setError(e.response?.data?.detail || e.message || "Failed to create patient");
    } finally {
      setLoading(false);
    }
  };

  const submitHL7Create = async () => {
    setLoading(true);
    setError("");
    setSuccess("");
    try {
      const { data } = await clinicalRecordsAPI.createPatientHL7({ raw_message: hl7 });
      setSuccess(`Created patient ${data?.patient?.patient_id || ""} from HL7 (${data?.message_type || "ADT"}).`);
      await refreshPatients();
    } catch (e) {
      setError(e.response?.data?.detail || e.message || "Failed to create patient from HL7");
    } finally {
      setLoading(false);
    }
  };

  return (
    <PageShell title="Patient Creation">
      <ModuleNote
        about="Patient Creation supports onboarding patients either from a structured registration form or directly from inbound HL7 ADT messages."
        dataSource="Form data is entered by users; HL7 data is parsed from integration feeds (MSH/PID/DG1 segments)."
        instructions="Use 'Create via Form' for manual registration, or paste an HL7 ADT message in 'Create via HL7'. After creation, patients are immediately available in patient dropdowns across modules."
      />

      <div className="flex gap-2 mb-4">
        {TABS.map((t, i) => (
          <button
            key={t}
            type="button"
            onClick={() => setTab(i)}
            className={`px-4 py-2 rounded-lg text-sm font-medium ${tab === i ? "bg-blue-600 text-white" : "bg-white border text-gray-700"}`}
          >
            {t}
          </button>
        ))}
      </div>

      {error && <div className="text-sm text-red-700 bg-red-50 border border-red-200 rounded-lg p-3">{error}</div>}
      {success && <div className="text-sm text-green-700 bg-green-50 border border-green-200 rounded-lg p-3">{success}</div>}

      {tab === 0 && (
        <Card title="Create Patient via Form">
          <form onSubmit={submitFormCreate} className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {[
              ["Patient ID", "patient_id"],
              ["MRN", "mrn"],
              ["First name", "first_name"],
              ["Last name", "last_name"],
              ["DOB (YYYY-MM-DD)", "dob"],
              ["Diagnoses", "diagnoses"],
              ["Medications", "medications"],
            ].map(([label, key]) => (
              <div key={key}>
                <label className="block text-xs font-medium text-gray-600 mb-1">{label}</label>
                <input
                  className="w-full border rounded-lg px-3 py-2 text-sm"
                  value={form[key]}
                  onChange={(e) => setForm((p) => ({ ...p, [key]: e.target.value }))}
                />
              </div>
            ))}
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Gender</label>
              <select className="w-full border rounded-lg px-3 py-2 text-sm" value={form.gender} onChange={(e) => setForm((p) => ({ ...p, gender: e.target.value }))}>
                <option value="F">F</option>
                <option value="M">M</option>
                <option value="O">O</option>
                <option value="U">U</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Risk score</label>
              <input type="number" step="0.01" min="0" max="1" className="w-full border rounded-lg px-3 py-2 text-sm" value={form.risk_score} onChange={(e) => setForm((p) => ({ ...p, risk_score: Number(e.target.value) }))} />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Chronic conditions</label>
              <input type="number" className="w-full border rounded-lg px-3 py-2 text-sm" value={form.chronic_conditions} onChange={(e) => setForm((p) => ({ ...p, chronic_conditions: Number(e.target.value) }))} />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Prior admissions (12m)</label>
              <input type="number" className="w-full border rounded-lg px-3 py-2 text-sm" value={form.prior_admissions_12m} onChange={(e) => setForm((p) => ({ ...p, prior_admissions_12m: Number(e.target.value) }))} />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">Mobility status</label>
              <select className="w-full border rounded-lg px-3 py-2 text-sm" value={form.mobility_status} onChange={(e) => setForm((p) => ({ ...p, mobility_status: e.target.value }))}>
                <option value="ambulatory">Ambulatory</option>
                <option value="limited">Limited</option>
                <option value="bedbound">Bedbound</option>
              </select>
            </div>
            <div className="md:col-span-2 lg:col-span-3">
              <button type="submit" disabled={loading} className="px-4 py-2 rounded-lg bg-blue-600 text-white text-sm font-medium hover:bg-blue-700 disabled:opacity-50">
                {loading ? "Creating..." : "Create Patient"}
              </button>
            </div>
          </form>
        </Card>
      )}

      {tab === 1 && (
        <Card title="Create Patient via HL7">
          <div className="space-y-3">
            <div>
              <label className="block text-xs font-medium text-gray-600 mb-1">HL7 message</label>
              <textarea rows={8} className="w-full border rounded-lg px-3 py-2 text-sm font-mono" value={hl7} onChange={(e) => setHl7(e.target.value)} />
            </div>
            <button type="button" disabled={loading} onClick={submitHL7Create} className="px-4 py-2 rounded-lg bg-blue-600 text-white text-sm font-medium hover:bg-blue-700 disabled:opacity-50">
              {loading ? "Creating..." : "Create from HL7"}
            </button>
          </div>
        </Card>
      )}

      <Card title="Recently Created Patients">
        <div className="overflow-x-auto">
          <table className="min-w-full text-sm">
            <thead>
              <tr className="text-left text-gray-500 border-b">
                <th className="py-2 pr-4">Patient ID</th>
                <th className="py-2 pr-4">Name</th>
                <th className="py-2 pr-4">DOB</th>
                <th className="py-2 pr-4">Gender</th>
                <th className="py-2 pr-4">Risk Tier</th>
              </tr>
            </thead>
            <tbody>
              {patients.slice(0, 20).map((p) => (
                <tr key={p.patient_id} className="border-b">
                  <td className="py-2 pr-4">{p.patient_id}</td>
                  <td className="py-2 pr-4">{`${p.first_name || ""} ${p.last_name || ""}`.trim()}</td>
                  <td className="py-2 pr-4">{p.dob || "-"}</td>
                  <td className="py-2 pr-4">{p.gender || "-"}</td>
                  <td className="py-2 pr-4">{p.risk_tier || "-"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </PageShell>
  );
}

