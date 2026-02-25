import { NavLink } from "react-router-dom";
import {
  LayoutDashboard,
  UserRoundSearch,
  Stethoscope,
  Users,
  ClipboardList,
  HeartPulse,
  Building2,
  ShieldCheck,
  DollarSign,
  Bug,
  BarChart3,
  UserCheck,
  Video,
  GraduationCap,
  Globe,
  Database,
  UserCog,
  PlugZap,
  ArrowLeftRight,
  ScrollText,
  LogOut,
  Cpu,
  UserPlus,
  Microscope,
} from "lucide-react";
import { useAuth } from "./AuthContext";

const NAV = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard },
  { to: "/patient-360", label: "Patient 360 Quick View", icon: UserRoundSearch },
  { to: "/diagnosis", label: "Diagnosis Prediction", icon: Stethoscope },
  { to: "/clustering", label: "Patient Clustering", icon: Users },
  { to: "/recommendations", label: "Clinical Recommendations", icon: ClipboardList },
  { to: "/monitoring", label: "Patient Monitoring", icon: HeartPulse },
  { to: "/operations", label: "Operations", icon: Building2 },
  { to: "/quality", label: "Quality & Compliance", icon: ShieldCheck },
  { to: "/financial", label: "Revenue Cycle", icon: DollarSign },
  { to: "/infection", label: "Infection Control", icon: Bug },
  { to: "/analytics", label: "Advanced Analytics", icon: BarChart3 },
  { to: "/engagement", label: "Patient Engagement", icon: UserCheck },
  { to: "/telehealth", label: "Telehealth & RPM", icon: Video },
  { to: "/workforce", label: "Workforce", icon: GraduationCap },
  { to: "/population", label: "Population Health", icon: Globe },
  { to: "/integration", label: "Data Integration", icon: Database },
  { to: "/patient-creation", label: "Patient Creation", icon: UserPlus },
  { to: "/lab-imaging", label: "Lab & Imaging Results", icon: Microscope },
];

const ADMIN_NAV = [
  { to: "/admin/users", label: "User Management", icon: UserCog },
  { to: "/admin/doctors", label: "Doctor Profiles", icon: Stethoscope },
  { to: "/admin/connections", label: "Data Sources", icon: PlugZap },
  { to: "/admin/mapping", label: "Data Mapping", icon: ArrowLeftRight },
  { to: "/admin/ml-ops", label: "ML Operations", icon: Cpu },
  { to: "/admin/audit", label: "Audit Log", icon: ScrollText },
];

export default function Sidebar() {
  const { user, logout, hasRole } = useAuth();
  const showAdmin = hasRole("super_admin", "admin", "it_admin");

  return (
    <aside className="fixed left-0 top-0 z-40 h-screen w-64 bg-slate-900 text-white overflow-y-auto flex flex-col">
      <div className="flex items-center gap-2 px-5 py-5 border-b border-slate-700">
        <span className="text-2xl">🏥</span>
        <div>
          <h1 className="text-base font-bold leading-tight">Hospital AI</h1>
          <p className="text-[11px] text-slate-400">Analytics Platform</p>
        </div>
      </div>

      <nav className="flex-1 px-3 py-3 space-y-0.5">
        {NAV.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2 rounded-lg text-[13px] font-medium transition-colors ${
                isActive
                  ? "bg-blue-600 text-white"
                  : "text-slate-300 hover:bg-slate-800 hover:text-white"
              }`
            }
          >
            <Icon size={16} />
            {label}
          </NavLink>
        ))}

        {showAdmin && (
          <>
            <div className="my-3 border-t border-slate-700" />
            <div className="px-3 py-1.5 text-[11px] font-semibold text-slate-500 uppercase tracking-wider">
              Administration
            </div>
            {ADMIN_NAV.map(({ to, label, icon: Icon }) => (
              <NavLink
                key={to}
                to={to}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2 rounded-lg text-[13px] font-medium transition-colors ${
                    isActive
                      ? "bg-blue-600 text-white"
                      : "text-slate-300 hover:bg-slate-800 hover:text-white"
                  }`
                }
              >
                <Icon size={16} />
                {label}
              </NavLink>
            ))}
          </>
        )}
      </nav>

      {user && (
        <div className="border-t border-slate-700 p-3">
          <button
            type="button"
            onClick={logout}
            className="flex items-center gap-3 w-full px-3 py-2 rounded-lg text-[13px] font-medium text-slate-300 hover:bg-slate-800 hover:text-white transition-colors"
          >
            <LogOut size={16} />
            <span className="truncate">{user.full_name || user.email}</span>
          </button>
        </div>
      )}

      <div className="px-5 py-4 border-t border-slate-700 text-xs text-slate-500">
        v1.0.0 &middot; 16 Modules
      </div>
    </aside>
  );
}
