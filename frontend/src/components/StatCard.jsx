const COLOR_MAP = {
  blue:   { bg: "bg-blue-50",   icon: "text-blue-600",   text: "text-blue-700" },
  green:  { bg: "bg-emerald-50",icon: "text-emerald-600",text: "text-emerald-700" },
  red:    { bg: "bg-red-50",    icon: "text-red-600",    text: "text-red-700" },
  yellow: { bg: "bg-amber-50",  icon: "text-amber-600",  text: "text-amber-700" },
  purple: { bg: "bg-purple-50", icon: "text-purple-600", text: "text-purple-700" },
  slate:  { bg: "bg-slate-50",  icon: "text-slate-600",  text: "text-slate-700" },
};

export default function StatCard({ title, value, subtitle, icon: Icon, color = "blue", trend }) {
  const c = COLOR_MAP[color] || COLOR_MAP.blue;

  return (
    <div className="bg-white rounded-xl border border-gray-200 p-5 flex items-start gap-4 hover:shadow-md transition-shadow">
      <div className={`p-3 rounded-xl ${c.bg}`}>
        <Icon size={22} className={c.icon} />
      </div>
      <div className="flex-1 min-w-0">
        <p className="text-xs font-medium text-gray-500 uppercase tracking-wide">{title}</p>
        <p className={`text-2xl font-bold mt-1 ${c.text}`}>{value}</p>
        {subtitle && <p className="text-xs text-gray-400 mt-1">{subtitle}</p>}
        {trend && (
          <p className={`text-xs mt-1 font-medium ${trend > 0 ? "text-emerald-500" : "text-red-500"}`}>
            {trend > 0 ? "+" : ""}{trend}% vs last period
          </p>
        )}
      </div>
    </div>
  );
}
