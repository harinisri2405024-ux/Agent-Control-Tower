export const statusStyles = {
  running: {
    dot: "bg-emerald-500",
    glow: "animate-pulse-glow",
    badge: "bg-emerald-50 text-emerald-700 border-emerald-200",
    label: "Running",
  },
  completed: {
    dot: "bg-brand-500",
    glow: "",
    badge: "bg-brand-50 text-brand-700 border-brand-200",
    label: "Completed",
  },
  failed: {
    dot: "bg-rose-500",
    glow: "",
    badge: "bg-rose-50 text-rose-700 border-rose-200",
    label: "Failed",
  },
  queued: {
    dot: "bg-amber-500",
    glow: "",
    badge: "bg-amber-50 text-amber-700 border-amber-200",
    label: "Queued",
  },
};

export default function StatusBadge({ status, className = "" }) {
  const style = statusStyles[status] ?? statusStyles.queued;
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${style.badge} ${className}`}
    >
      <span
        className={`h-1.5 w-1.5 rounded-full ${style.dot} ${style.glow}`}
      />
      {style.label}
    </span>
  );
}
