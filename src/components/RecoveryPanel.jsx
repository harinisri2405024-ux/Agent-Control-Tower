import { useEffect, useState } from "react";
import { Sparkles, CheckCircle2, MessageSquare, ShieldCheck } from "lucide-react";
import { recoveryPlan } from "../data/demoData.js";
import { useApp } from "../context/AppContext.jsx";

export default function RecoveryPanel({ onAskAi }) {
  const { pushToast } = useApp();
  const [visibleSteps, setVisibleSteps] = useState(0);
  const [requested, setRequested] = useState(false);

  useEffect(() => {
    if (visibleSteps >= recoveryPlan.steps.length) return;
    const t = window.setTimeout(() => setVisibleSteps((v) => v + 1), 350);
    return () => window.clearTimeout(t);
  }, [visibleSteps]);

  return (
    <div className="relative overflow-hidden rounded-xl border border-brand-300/60 bg-white/80 shadow-[0_0_28px_rgba(99,102,241,0.18)] backdrop-blur-xl animate-slide-up dark:border-brand-500/40 dark:bg-slate-900/70">
      <div className="pointer-events-none absolute -left-12 -top-12 h-40 w-40 rounded-full bg-accent-violet/15 blur-3xl" />
      <div className="pointer-events-none absolute -bottom-12 -right-12 h-40 w-40 rounded-full bg-brand-500/15 blur-3xl" />

      <div className="flex items-start gap-3 p-5 pb-3">
        <div className="relative">
          <Sparkles className="h-6 w-6 animate-float text-accent-violet" />
          <span className="absolute inset-0 -m-1.5 animate-ping rounded-full bg-accent-violet/20" />
        </div>
        <div>
          <h3 className="flex items-center gap-2 text-base font-semibold text-slate-900 dark:text-white">
            AI Recovery Recommendation
            <span className="rounded-full bg-brand-50 px-2 py-0.5 text-[10px] font-semibold text-brand-700 dark:bg-brand-500/15 dark:text-brand-300">
              Simulated
            </span>
          </h3>
          <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">
            {recoveryPlan.summary}
          </p>
        </div>
      </div>

      <ol className="space-y-2.5 px-5 pb-4">
        {recoveryPlan.steps.map((step, i) => (
          <li
            key={step}
            className={`flex items-start gap-3 transition-all duration-500 ${
              i < visibleSteps
                ? "translate-y-0 opacity-100"
                : "pointer-events-none translate-y-2 opacity-0"
            }`}
          >
            <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-brand-500 to-accent-violet text-[10px] font-bold text-white">
              {i + 1}
            </span>
            <span className="text-sm text-slate-700 dark:text-slate-300">{step}</span>
          </li>
        ))}
      </ol>

      <div className="flex flex-wrap gap-3 border-t border-brand-100 p-4 dark:border-brand-500/20">
        <button
          onClick={onAskAi}
          className="inline-flex items-center gap-2 rounded-lg bg-gradient-to-r from-brand-500 to-accent-violet px-4 py-2 text-sm font-semibold text-white shadow-glow transition-transform hover:scale-[1.03]"
        >
          <MessageSquare className="h-4 w-4" />
          Ask AI
        </button>
        <button
          onClick={() => {
            setRequested(true);
            pushToast(
              "Approval request sent (simulated) — a human must sign off before any recovery action runs.",
              "success"
            );
          }}
          className="inline-flex items-center gap-2 rounded-lg border border-brand-200 bg-white px-4 py-2 text-sm font-semibold text-brand-700 transition-all hover:scale-[1.03] hover:bg-brand-50 dark:border-brand-500/40 dark:bg-slate-800 dark:text-brand-300"
        >
          <ShieldCheck className="h-4 w-4" />
          {requested ? "Approval requested" : "Request Approval"}
        </button>
      </div>

      <p className="border-t border-brand-100 bg-brand-50/50 px-5 py-2 text-[11px] text-slate-500 dark:border-brand-500/20 dark:bg-brand-500/5 dark:text-slate-400">
        Recovery actions are never executed automatically — human approval is always required.
      </p>
    </div>
  );
}
