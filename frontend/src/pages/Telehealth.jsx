import { useState, useEffect } from "react";
import PageShell from "../components/PageShell";
import Card from "../components/Card";
import StatCard from "../components/StatCard";
import AlertBadge from "../components/AlertBadge";
import ModuleNote from "../components/ModuleNote";
import PatientSelector from "../components/PatientSelector";
import { telehealthAPI } from "../api/client";
import { Video, Activity, Pencil } from "lucide-react";
import { useTimeFilter } from "../components/TimeFilterContext";

export default function Telehealth() {
  const { days, from, to, label, key: timeFilterKey } = useTimeFilter();
  const [sessionStats, setSessionStats] = useState({ sessionsToday: 0, rpmAlerts: 0 });

  const [scheduleForm, setScheduleForm] = useState({
    patient_id: "P001",
    provider_id: "PRV001",
    session_type: "video",
    scheduled_time: new Date().toISOString().slice(0, 16),
  });
  const [scheduleResult, setScheduleResult] = useState(null);
  const [scheduleLoading, setScheduleLoading] = useState(false);

  const [rpmForm, setRpmForm] = useState({
    patient_id: "P001",
    device_type: "bp_cuff",
    reading_type: "blood_pressure_systolic",
    value: 120,
    unit: "mmHg",
  });
  const [rpmResult, setRpmResult] = useState(null);
  const [rpmLoading, setRpmLoading] = useState(false);

  const [rpmSummaryPatientId, setRpmSummaryPatientId] = useState("P001");
  const [rpmSummaryDays, setRpmSummaryDays] = useState(days || 7);
  const [rpmSummaryResult, setRpmSummaryResult] = useState(null);
  const [rpmSummaryLoading, setRpmSummaryLoading] = useState(false);
  const [patientLocked, setPatientLocked] = useState(false);

  useEffect(() => {
    telehealthAPI
      .utilisation({ days, from, to })
      .then(({ data }) => {
        setSessionStats({
          sessionsToday: data.sessions_today ?? data.sessionsToday ?? 0,
          rpmAlerts: data.rpm_alerts ?? data.rpmAlerts ?? 0,
        });
      })
      .catch(() => {});
  }, [days, from, to]);

  useEffect(() => {
    setRpmSummaryDays(days || 7);
  }, [timeFilterKey]);

  const handleScheduleSubmit = async (e) => {
    e.preventDefault();
    setScheduleLoading(true);
    setScheduleResult(null);
    try {
      const { data } = await telehealthAPI.schedule(scheduleForm, { days, from, to });
      setScheduleResult(data);
    } catch (err) {
      setScheduleResult({ error: err.response?.data?.message || err.message });
    } finally {
      setScheduleLoading(false);
    }
  };

  const handleRpmSubmit = async (e) => {
    e.preventDefault();
    setRpmLoading(true);
    setRpmResult(null);
    try {
      const { data } = await telehealthAPI.recordRPM(rpmForm, { days, from, to });
      setRpmResult(data);
    } catch (err) {
      setRpmResult({ error: err.response?.data?.message || err.message });
    } finally {
      setRpmLoading(false);
    }
  };

  const handleRpmSummaryLoad = async () => {
    setRpmSummaryLoading(true);
    setRpmSummaryResult(null);
    try {
      const { data } = await telehealthAPI.rpmSummary(rpmSummaryPatientId, rpmSummaryDays, { days: rpmSummaryDays });
      setRpmSummaryResult(data);
    } catch (err) {
      setRpmSummaryResult({ error: err.response?.data?.message || err.message });
    } finally {
      setRpmSummaryLoading(false);
    }
  };

  return (
    <PageShell title="Telehealth & Remote Monitoring">
      <div className="space-y-6">
        <ModuleNote
          about="The Telehealth module manages virtual care sessions (video, phone, async messaging) and Remote Patient Monitoring (RPM). It schedules and tracks telehealth visits, records RPM device readings (blood pressure, glucose, pulse oximetry, weight), triggers alerts when readings fall outside safe ranges, and provides patient-level RPM summaries over configurable time windows."
          dataSource="Session data comes from the telehealth platform (scheduling system). RPM readings are transmitted from connected medical devices (BP cuffs, glucometers, pulse oximeters, smart scales) via Bluetooth or cellular gateways. Utilisation stats aggregate across all active patients."
          instructions="Schedule Session: enter Patient ID, Provider ID, choose session type (video/phone/async), select a date-time, and click 'Schedule'. RPM Reading: enter Patient ID, select the device type and reading type, enter the measured value and unit (e.g. 140 mmHg), and click 'Record Reading' -- an alert badge will appear if the value is abnormal. RPM Summary: enter a Patient ID and number of days to look back, click 'Load' to see aggregated stats by reading type."
        />
        <PatientSelector
          onPatientLoaded={(data) => {
            if (data) {
              setScheduleForm((f) => ({ ...f, patient_id: data.patient_id }));
              setRpmForm((f) => ({ ...f, patient_id: data.patient_id }));
              setRpmSummaryPatientId(data.patient_id);
              setPatientLocked(true);
              setScheduleResult(null);
              setRpmResult(null);
              setRpmSummaryResult(null);
            } else {
              setPatientLocked(false);
            }
          }}
        />
        {patientLocked && (
          <button
            type="button"
            onClick={() => setPatientLocked(false)}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-white border border-indigo-300 text-indigo-700 hover:bg-indigo-50 mb-4"
          >
            <Pencil size={12} /> Edit patient data
          </button>
        )}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <StatCard
            title="Sessions Today"
            value={sessionStats.sessionsToday}
            icon={Video}
            color="blue"
          />
          <StatCard
            title="RPM Alerts"
            value={sessionStats.rpmAlerts}
            icon={Activity}
            color="red"
          />
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Card title="Schedule Session">
            <form onSubmit={handleScheduleSubmit} className="space-y-4">
              <div className="grid grid-cols-1 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Patient ID</label>
                  <input
                    type="text"
                    value={scheduleForm.patient_id}
                    onChange={(e) => setScheduleForm((p) => ({ ...p, patient_id: e.target.value }))}
                    readOnly={patientLocked}
                    className={`w-full rounded-lg border border-gray-300 px-3 py-2 text-sm${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`}
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Provider ID</label>
                  <input
                    type="text"
                    value={scheduleForm.provider_id}
                    onChange={(e) => setScheduleForm((p) => ({ ...p, provider_id: e.target.value }))}
                    className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Session type</label>
                  <select
                    value={scheduleForm.session_type}
                    onChange={(e) => setScheduleForm((p) => ({ ...p, session_type: e.target.value }))}
                    className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                  >
                    <option value="video">Video</option>
                    <option value="phone">Phone</option>
                    <option value="async_message">Async message</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Scheduled time</label>
                  <input
                    type="datetime-local"
                    value={scheduleForm.scheduled_time}
                    onChange={(e) => setScheduleForm((p) => ({ ...p, scheduled_time: e.target.value }))}
                    className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                  />
                </div>
              </div>
              <button
                type="submit"
                disabled={scheduleLoading}
                className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-50"
              >
                {scheduleLoading ? "Scheduling…" : "Schedule"}
              </button>
            </form>
            {scheduleResult && (
              <div className="mt-4 pt-4 border-t border-gray-100">
                {scheduleResult.error ? (
                  <p className="text-red-600 text-sm">{scheduleResult.error}</p>
                ) : (
                  <p className="text-sm text-gray-700">
                    Session ID: <span className="font-mono font-semibold">{scheduleResult.session_id ?? "—"}</span>
                  </p>
                )}
              </div>
            )}
          </Card>

          <Card title="RPM Reading">
            <form onSubmit={handleRpmSubmit} className="space-y-4">
              <div className="grid grid-cols-1 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Patient ID</label>
                  <input
                    type="text"
                    value={rpmForm.patient_id}
                    onChange={(e) => setRpmForm((p) => ({ ...p, patient_id: e.target.value }))}
                    readOnly={patientLocked}
                    className={`w-full rounded-lg border border-gray-300 px-3 py-2 text-sm${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`}
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Device type</label>
                  <select
                    value={rpmForm.device_type}
                    onChange={(e) => setRpmForm((p) => ({ ...p, device_type: e.target.value }))}
                    className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                  >
                    <option value="bp_cuff">BP cuff</option>
                    <option value="glucometer">Glucometer</option>
                    <option value="pulse_ox">Pulse oximeter</option>
                    <option value="scale">Scale</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Reading type</label>
                  <select
                    value={rpmForm.reading_type}
                    onChange={(e) => setRpmForm((p) => ({ ...p, reading_type: e.target.value }))}
                    className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                  >
                    <option value="blood_pressure_systolic">Blood pressure (systolic)</option>
                    <option value="blood_glucose">Blood glucose</option>
                    <option value="heart_rate">Heart rate</option>
                    <option value="oxygen_saturation">Oxygen saturation</option>
                    <option value="weight_change_lbs">Weight change (lbs)</option>
                  </select>
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Value</label>
                    <input
                      type="number"
                      step="any"
                      value={rpmForm.value}
                      onChange={(e) => setRpmForm((p) => ({ ...p, value: +e.target.value }))}
                      className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Unit</label>
                    <input
                      type="text"
                      value={rpmForm.unit}
                      onChange={(e) => setRpmForm((p) => ({ ...p, unit: e.target.value }))}
                      className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                      placeholder="mmHg"
                    />
                  </div>
                </div>
              </div>
              <button
                type="submit"
                disabled={rpmLoading}
                className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-50"
              >
                {rpmLoading ? "Recording…" : "Record Reading"}
              </button>
            </form>
            {rpmResult && (
              <div className="mt-4 pt-4 border-t border-gray-100 space-y-2">
                {rpmResult.error ? (
                  <p className="text-red-600 text-sm">{rpmResult.error}</p>
                ) : (
                  <>
                    <p className="text-sm text-gray-700">
                      Alert triggered: <span className="font-medium">{rpmResult.alert_triggered ? "Yes" : "No"}</span>
                    </p>
                    {rpmResult.alert_triggered && rpmResult.alert_severity && (
                      <AlertBadge severity={rpmResult.alert_severity === "critical" ? "RED" : "YELLOW"}>
                        {rpmResult.alert_severity}
                      </AlertBadge>
                    )}
                  </>
                )}
              </div>
            )}
          </Card>
        </div>

        <Card title="RPM Summary">
          <div className="flex flex-wrap items-end gap-4 mb-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Patient ID</label>
              <input
                type="text"
                value={rpmSummaryPatientId}
                onChange={(e) => setRpmSummaryPatientId(e.target.value)}
                readOnly={patientLocked}
                className={`w-32 rounded-lg border border-gray-300 px-3 py-2 text-sm${patientLocked ? " bg-gray-100 cursor-not-allowed" : ""}`}
              />
            </div>
            <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Days ({label})</label>
              <input
                type="number"
                min={1}
                value={rpmSummaryDays}
                onChange={(e) => setRpmSummaryDays(+e.target.value)}
                className="w-20 rounded-lg border border-gray-300 px-3 py-2 text-sm"
              />
            </div>
            <button
              type="button"
              onClick={handleRpmSummaryLoad}
              disabled={rpmSummaryLoading}
              className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-50"
            >
              {rpmSummaryLoading ? "Loading…" : "Load"}
            </button>
          </div>
          {rpmSummaryResult && (
            <div className="border-t border-gray-100 pt-4">
              {rpmSummaryResult.error ? (
                <p className="text-red-600 text-sm">{rpmSummaryResult.error}</p>
              ) : (
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                  {(rpmSummaryResult.by_reading_type ?? rpmSummaryResult.stats ?? []).map((s, i) => (
                    <div key={i} className="p-4 rounded-lg bg-gray-50 border border-gray-200">
                      <p className="text-xs font-medium text-gray-500 uppercase tracking-wide">
                        {s.reading_type ?? s.type ?? "Reading"}
                      </p>
                      <p className="text-xl font-bold text-gray-800 mt-1">{s.count ?? s.avg ?? s.value ?? "—"}</p>
                      {s.unit && <p className="text-xs text-gray-500">{s.unit}</p>}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </Card>
      </div>
    </PageShell>
  );
}
