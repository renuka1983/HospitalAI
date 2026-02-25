const styles = {
  RED:    "bg-red-100 text-red-700 border-red-200",
  YELLOW: "bg-amber-100 text-amber-700 border-amber-200",
  GREEN:  "bg-emerald-100 text-emerald-700 border-emerald-200",
};

export default function AlertBadge({ severity, children }) {
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${styles[severity] || styles.GREEN}`}>
      {children || severity}
    </span>
  );
}
