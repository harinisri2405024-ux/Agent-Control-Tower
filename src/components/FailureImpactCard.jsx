import { useState } from "react";
import { AlertTriangle, XCircle, ArrowDown, Eye, Sparkles, X } from "lucide-react";
import { failureEvent } from "../data/demoData.js";

export default function FailureImpactCard({ onAskAi }) {
  const [detailsOpen, setDetailsOpen] = useState(false);

  return (
    <div className="relative overflow-hidden rounded-xl border border-rose-300/70 bg-white shadow-[0_0_28px_rgba(239,68,68,0.15)] animate-slide-up dark:border-rose-500/40 dark:bg-slate-900/70">
      <div className="pointer-events-none absolute -right-12 -top-12 h-40 w-40 rounded-full bg-rose-500/10 blur-3xl" />

      <div className="flex flex-wrap items-start justify-between gap-3 p-5 pb-4">
        <div className="flex items-start gap-3">
          <div className="flex h-11 w-11 shrink-0 animate-pulse-red items-center justify-center rounded-lg bg-gradient-to-br from-rose-500 to-rose-600 shadow-lg shadow-rose-500/30">
            <AlertTriangle className="h-5 w-5 text-white" />
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="text-base font-semibold text-slate-900 dark:text-white">
                {failureEvent.agent} failed
              </h3>
              <span className="rounded-full bg-rose-100 px-2 py-0.5 text-[11px] font-semibold text-rose-700 dark:bg-rose-500/15 dark:text-rose-300">
                Severity: {failureEvent.severity}
              </span>
            </div>
            <p className="mt-0.5 text-sm text-rose-600 dark:text-rose-300">
              <XCircle className="mr-1 inline h-4 w-4" />
              {failureEvent.error}
            </p>
            <p className="mt-1 max-w-xl text-xs text-slate-500 dark:text-slate-400">
              {failureEvent.detail}
            </p>
          </div>
        </div>
        <span className="rounded-full bg-rose-50 px-3 py-1 text-xs font-semibold text-rose-700 dark:bg-rose-500/10 dark:text-rose-300">
          {failureEvent.affectedAgents.length} agents affected
        </span>
      </div>

      <div className="grid grid-cols-1 gap-3 px-5 pb-4 sm:grid-cols-2">
        <div className="rounded-lg border border-rose-100 bg-rose-50/60 p-3 dark:border-rose-500/30 dark:bg-rose-500/10">
          <p className="text-xs font-semibold uppercase tracking-wide text-rose-600 dark:text-rose-300">
            Direct impact
          </p>
          <p className="mt-1 text-xs text-slate-600 dark:text-slate-300">
            {failureEvent.directImpact}
          </p>
        </div>
        <div className="rounded-lg border border-amber-100 bg-amber-50/60 p-3 dark:border-amber-500/30 dark:bg-amber-500/10">
          <p className="text-xs font-semibold uppercase tracking-wide text-amber-600 dark:text-amber-300">
            Indirect impact
          </p>
          <p className="mt-1 text-xs text-slate-600 dark:text-slate-300">
            {failureEvent.indirectImpact}
          </p>
        </div>
      </div>

      <div className="px-5 pb-4">
        <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-400">
          Affected downstream agents
        </p>
        <div className="flex flex-wrap gap-2">
          {failureEvent.affectedAgents.map((a, i) => (
            <span
              key={a.name}
              className="inline-flex animate-pulse items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 dark:border-slate-600 dark:bg-slate-800 dark:text-slate-200"
              style={{ animationDelay: `${i * 300}ms` }}
            >
              <ArrowDown className="h-3 w-3 text-rose-500" />
              {a.name}
              <span className="text-slate-400">· {a.status}</span>
            </span>
          ))}
        </div>
      </div>

      {detailsOpen && (
        <div className="border-t border-rose-100 bg-rose-50/50 px-5 py-3 dark:border-rose-500/20 dark:bg-rose-500/5">
          <div className="flex items-start justify-between gap-2">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wide text-rose-600 dark:text-rose-300">
                Affected tasks
              </p>
              <ul className="mt-1.5 space-y-1">
                {failureEvent.affectedTasks.map((t) => (
                  <li key={t} className="text-xs text-slate-600 dark:text-slate-300">
                    {t}
                  </li>
                ))}
              </ul>
            </div>
            <button onClick={() => setDetailsOpen(false)} className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200">
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>
      )}

      <div className="flex flex-wrap gap-3 border-t border-slate-100 p-4 dark:border-slate-700/60">
        <button
          onClick={() => setDetailsOpen((v) => !v)}
          className="inline-flex items-center gap-2 rounded-lg border border-rose-200 bg-rose-50 px-4 py-2 text-sm font-semibold text-rose-700 transition-all hover:scale-[1.03] hover:bg-rose-100 dark:border-rose-500/40 dark:bg-rose-500/10 dark:text-rose-300"
        >
          <Eye className="h-4 w-4" />
          {detailsOpen ? "Hide Failure Details" : "View Failure Details"}
        </button>
        <button
          onClick={onAskAi}
          className="inline-flex items-center gap-2 rounded-lg bg-gradient-to-r from-brand-500 to-accent-violet px-4 py-2 text-sm font-semibold text-white shadow-glow transition-all hover:scale-[1.03]"
        >
          <Sparkles className="h-4 w-4" />
          Ask AI for Solution
        </button>
      </div>
    </div>
  );
}
