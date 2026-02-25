import { useEffect, useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { Activity, AlertTriangle, BedDouble, Users } from "lucide-react";
import PageShell from "../components/PageShell";
import Card from "../components/Card";
import StatCard from "../components/StatCard";
import AlertBadge from "../components/AlertBadge";
import ModuleNote from "../components/ModuleNote";
import { healthAPI } from "../api/client";

const DEPARTMENT_DATA = [
  { name: "ICU", occupancy: 92, fill: "#0ea5e9" },
  { name: "Med-Surg", occupancy: 78, fill: "#6366f1" },
  { name: "ER", occupancy: 88, fill: "#f59e0b" },
  { name: "Pediatrics", occupancy: 65, fill: "#10b981" },
  { name: "OB-GYN", occupancy: 72, fill: "#ec4899" },
];

const MOCK_ALERTS = [
  { id: 1, severity: "RED", message: "Patient 1042 – Critical vitals, BP 82/54" },
  { id: 2, severity: "YELLOW", message: "Patient 2087 – Elevated lactate, trending up" },
  { id: 3, severity: "GREEN", message: "Patient 3011 – Discharge criteria met" },
  { id: 4, severity: "YELLOW", message: "Patient 1543 – Missed medication window" },
];

const MODULES = [
  "Diagnosis Prediction",
  "Patient Clustering",
  "Clinical Recommendations",
  "Patient Monitoring",
  "Operations",
  "Quality & Compliance",
  "Revenue Cycle",
  "Infection Control",
  "Advanced Analytics",
  "Patient Engagement",
  "Telehealth",
  "Workforce",
  "Population Health",
  "Data Integration",
];

export default function Dashboard() {
  const [systemStatus, setSystemStatus] = useState(null);

  useEffect(() => {
    healthAPI
      .check()
      .then((res) => setSystemStatus(res.data))
      .catch(() => setSystemStatus({ status: "error" }));
  }, []);

  return (
    <PageShell title="Dashboard">
      <div className="space-y-6">
        <ModuleNote
          about="The Dashboard is the central command centre for the Hospital Analytics Platform. It provides a real-time overview of patient census, clinical alerts, bed occupancy across departments, and the operational status of all 14 analytics modules."
          dataSource="Summary metrics are aggregated from each module's backend engine. Department occupancy and alert data shown here are illustrative samples; in production, they pull from the hospital's ADT (Admit-Discharge-Transfer) system, bed management, and the real-time monitoring engine."
          instructions="This page is read-only. Review the stat cards for key KPIs, scan the Clinical Alerts list for items needing immediate attention, check the Department Occupancy chart for capacity planning, and verify all 14 modules show green status. Use the sidebar to navigate to any module for deeper analysis."
        />
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard
            title="Active Patients"
            value="247"
            subtitle="Inpatient census"
            icon={Activity}
            color="blue"
          />
          <StatCard
            title="Alerts Today"
            value="12"
            subtitle="Require attention"
            icon={AlertTriangle}
            color="red"
          />
          <StatCard
            title="Bed Occupancy"
            value="87%"
            subtitle="Across all units"
            icon={BedDouble}
            color="purple"
          />
          <StatCard
            title="Staff on Duty"
            value="156"
            subtitle="Current shift"
            icon={Users}
            color="green"
          />
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Card title="Clinical Alerts">
            <ul className="space-y-3">
              {MOCK_ALERTS.map((a) => (
                <li
                  key={a.id}
                  className="flex items-start gap-3 p-3 rounded-lg bg-gray-50 border border-gray-100"
                >
                  <AlertBadge severity={a.severity} />
                  <span className="text-sm text-gray-700">{a.message}</span>
                </li>
              ))}
            </ul>
          </Card>
          <Card title="Department Occupancy">
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={DEPARTMENT_DATA} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                  <XAxis dataKey="name" tick={{ fontSize: 12 }} stroke="#6b7280" />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 12 }} stroke="#6b7280" />
                  <Tooltip
                    formatter={(v) => [`${v}%`, "Occupancy"]}
                    contentStyle={{ borderRadius: 8, border: "1px solid #e5e7eb" }}
                  />
                  <Bar dataKey="occupancy" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Card>
        </div>

        <Card title="Module Status">
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-7 gap-3">
            {MODULES.map((name) => (
              <div
                key={name}
                className="flex items-center gap-2 p-3 rounded-lg bg-emerald-50 border border-emerald-200"
              >
                <span
                  className="w-2.5 h-2.5 rounded-full bg-emerald-500 shrink-0"
                  aria-hidden
                />
                <span className="text-xs font-medium text-emerald-800 truncate">{name}</span>
              </div>
            ))}
          </div>
          {systemStatus && (
            <p className="text-xs text-gray-500 mt-4">
              System: {systemStatus.status === "healthy" ? "Healthy" : "Check failed"} | v{systemStatus.version} | {systemStatus.modules_loaded} modules
            </p>
          )}
        </Card>
      </div>
    </PageShell>
  );
}
