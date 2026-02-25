import { useTimeFilter } from "./TimeFilterContext";

const PRESETS = [
  { id: "7d", label: "7D" },
  { id: "30d", label: "30D" },
  { id: "90d", label: "90D" },
  { id: "180d", label: "180D" },
  { id: "365d", label: "365D" },
  { id: "ytd", label: "YTD" },
  { id: "all", label: "All" },
];

export default function ModuleTimeFilterBar() {
  const { state, setState, label } = useTimeFilter();

  return (
    <div className="rounded-xl border border-gray-200 bg-white p-3">
      <div className="flex flex-wrap items-center gap-3">
        <span className="text-xs font-semibold text-gray-600 uppercase tracking-wide">Time Filter</span>
        <div className="flex flex-wrap gap-2">
          {PRESETS.map((p) => (
            <button
              key={p.id}
              type="button"
              onClick={() => setState((prev) => ({ ...prev, mode: "preset", preset: p.id }))}
              className={`px-2.5 py-1 rounded-md text-xs font-medium border ${
                state.mode === "preset" && state.preset === p.id
                  ? "bg-blue-600 text-white border-blue-600"
                  : "bg-white text-gray-700 border-gray-300 hover:bg-gray-50"
              }`}
            >
              {p.label}
            </button>
          ))}
        </div>
        <div className="flex items-center gap-2 ml-auto">
          <span className="text-xs text-gray-500">Custom:</span>
          <input
            type="date"
            value={state.from}
            onChange={(e) => setState((prev) => ({ ...prev, mode: "custom", from: e.target.value }))}
            className="border rounded-md px-2 py-1 text-xs"
          />
          <span className="text-xs text-gray-400">to</span>
          <input
            type="date"
            value={state.to}
            onChange={(e) => setState((prev) => ({ ...prev, mode: "custom", to: e.target.value }))}
            className="border rounded-md px-2 py-1 text-xs"
          />
        </div>
      </div>
      <p className="text-xs text-gray-500 mt-2">Applied window: {label}</p>
    </div>
  );
}

