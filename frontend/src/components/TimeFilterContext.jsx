import { createContext, useContext, useEffect, useMemo, useState } from "react";

const STORAGE_KEY = "module_time_filter_v1";

const defaultState = {
  mode: "preset",
  preset: "30d",
  from: "",
  to: "",
};

const TimeFilterContext = createContext(null);

function daysBetween(fromDate, toDate) {
  const ms = toDate.getTime() - fromDate.getTime();
  return Math.max(1, Math.ceil(ms / (1000 * 60 * 60 * 24)));
}

function todayISO() {
  return new Date().toISOString().slice(0, 10);
}

function ytdDays() {
  const now = new Date();
  const start = new Date(now.getFullYear(), 0, 1);
  return daysBetween(start, now);
}

function resolveDays(state) {
  if (state.mode === "custom") {
    if (!state.from || !state.to) return null;
    const from = new Date(state.from);
    const to = new Date(state.to);
    if (Number.isNaN(from.getTime()) || Number.isNaN(to.getTime())) return null;
    return daysBetween(from, to);
  }
  const map = {
    "7d": 7,
    "30d": 30,
    "90d": 90,
    "180d": 180,
    "365d": 365,
    ytd: ytdDays(),
    all: null,
  };
  return map[state.preset] ?? 30;
}

function resolveLabel(state) {
  if (state.mode === "custom" && state.from && state.to) {
    return `${state.from} to ${state.to}`;
  }
  const map = {
    "7d": "Last 7 days",
    "30d": "Last 30 days",
    "90d": "Last 90 days",
    "180d": "Last 180 days",
    "365d": "Last 365 days",
    ytd: "Year to date",
    all: "All time",
  };
  return map[state.preset] || "Last 30 days";
}

function resolveQuarterPeriod(days) {
  if (!days) return "ALL";
  const now = new Date();
  const quarter = Math.floor(now.getMonth() / 3) + 1;
  return `${now.getFullYear()}-Q${quarter}-${days}d`;
}

export function TimeFilterProvider({ children }) {
  const [state, setState] = useState(() => {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (!saved) return defaultState;
    try {
      return { ...defaultState, ...JSON.parse(saved) };
    } catch {
      return defaultState;
    }
  });

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
  }, [state]);

  const value = useMemo(() => {
    const days = resolveDays(state);
    const label = resolveLabel(state);
    const to = state.mode === "custom" && state.to ? state.to : todayISO();
    const from =
      state.mode === "custom" && state.from
        ? state.from
        : days
          ? new Date(Date.now() - days * 24 * 60 * 60 * 1000).toISOString().slice(0, 10)
          : "";
    return {
      state,
      setState,
      days,
      label,
      from,
      to,
      period: resolveQuarterPeriod(days),
      key: `${state.mode}-${state.preset}-${state.from}-${state.to}`,
    };
  }, [state]);

  return <TimeFilterContext.Provider value={value}>{children}</TimeFilterContext.Provider>;
}

export function useTimeFilter() {
  const ctx = useContext(TimeFilterContext);
  if (!ctx) throw new Error("useTimeFilter must be used inside TimeFilterProvider");
  return ctx;
}

