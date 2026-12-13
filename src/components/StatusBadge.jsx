export const statusStyles = {
  running: {
    dot: "bg-blue-500",
    glow: "animate-pulse-glow",
    badge: "bg-blue-50 text-blue-700 border-blue-200 dark:bg-blue-500/10 dark:text-blue-300 dark:border-blue-500/40",
    label: "Running",
  },
  completed: {
    dot: "bg-emerald-500",
    glow: "",
    badge: "bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-500/10 dark:text-emerald-300 dark:border-emerald-500/40",
    label: "Completed",
  },
  failed: {
    dot: "bg-rose-500",
    glow: "animate-pulse-red",
    badge: "bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-500/10 dark:text-rose-300 dark:border-rose-500/40",
    label: "Failed",
  },
  queued: {
    dot: "bg-amber-500",
    glow: "",
    badge: "bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-500/10 dark:text-amber-300 dark:border-amber-500/40",
    label: "Queued",
  },
  "waiting-approval": {
    dot: "bg-amber-500",
    glow: "",
    badge: "bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-500/10 dark:text-amber-300 dark:border-amber-500/40",
    label: "Waiting Approval",
  },
  blocked: {
    dot: "bg-slate-400",
    glow: "",
    badge: "bg-slate-100 text-slate-600 border-slate-200 dark:bg-slate-500/10 dark:text-slate-400 dark:border-slate-500/40",
    label: "Blocked",
  },
  idle: {
    dot: "bg-slate-300",
    glow: "",
    badge: "bg-slate-50 text-slate-500 border-slate-200 dark:bg-slate-500/10 dark:text-slate-400 dark:border-slate-500/40",
    label: "Idle",
  },
  info: {
    dot: "bg-brand-500",
    glow: "",
    badge: "bg-brand-50 text-brand-700 border-brand-200 dark:bg-brand-500/10 dark:text-brand-200 dark:border-brand-500/40",
    label: "Info",
  },
};

export default function StatusBadge({ status, className = "" }) {
  const style = statusStyles[status] ?? statusStyles.queued;
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${style.badge} ${className}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${style.dot} ${style.glow}`} />
      {style.label}
    </span>
  );
}
