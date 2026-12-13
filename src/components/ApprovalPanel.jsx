import { useState } from "react";
import { Check, X, Clock, ArrowRight, ShieldAlert } from "lucide-react";
import { approvalQueue } from "../data/demoData.js";
import { useApp } from "../context/AppContext.jsx";

function ConfirmDialog({ item, decision, onConfirm, onCancel }) {
  return (
    <div className="fixed inset-0 z-[60] flex items-center justify-center p-4">
      <div
        className="absolute inset-0 bg-slate-900/40 backdrop-blur-sm animate-fade-in"
        onClick={onCancel}
      />
      <div className="card relative z-10 w-full max-w-sm animate-slide-up p-6 text-center shadow-2xl">
        <div
          className={`mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-full ${
            decision === "approve"
              ? "bg-emerald-100 text-emerald-600 dark:bg-emerald-500/15 dark:text-emerald-300"
              : "bg-rose-100 text-rose-600 dark:bg-rose-500/15 dark:text-rose-300"
          }`}
        >
          {decision === "approve" ? <Check className="h-6 w-6" /> : <X className="h-6 w-6" />}
        </div>
        <h4 className="text-base font-semibold text-slate-900 dark:text-white">
          {decision === "approve" ? "Approve request?" : "Reject request?"}
        </h4>
        <p className="mt-1.5 text-sm text-slate-500 dark:text-slate-400">
          {item.title} from <span className="font-medium">{item.agent}</span>.
          This is a simulated demo action — no live agent is affected.
        </p>
        <div className="mt-5 flex gap-3">
          <button
            onClick={onCancel}
            className="flex-1 rounded-lg border border-slate-200 py-2 text-sm font-medium text-slate-600 transition-colors hover:bg-slate-50 dark:border-slate-600 dark:text-slate-300 dark:hover:bg-slate-700"
          >
            Cancel
          </button>
          <button
            onClick={onConfirm}
            className={`flex-1 rounded-lg py-2 text-sm font-semibold text-white transition-transform hover:scale-[1.03] ${
              decision === "approve"
                ? "bg-gradient-to-r from-emerald-500 to-emerald-600"
                : "bg-gradient-to-r from-rose-500 to-rose-600"
            }`}
          >
            {decision === "approve" ? "Approve" : "Reject"}
          </button>
        </div>
      </div>
    </div>
  );
}

export default function ApprovalPanel({ onGoToControl }) {
  const { pushToast } = useApp();
  const [items, setItems] = useState(approvalQueue);
  const [dialog, setDialog] = useState(null);

  const confirm = () => {
    setItems((prev) => prev.filter((i) => i.id !== dialog.item.id));
    pushToast(
      dialog.decision === "approve"
        ? `${dialog.item.title} approved (simulated)`
        : `${dialog.item.title} rejected (simulated)`,
      dialog.decision === "approve" ? "success" : "error"
    );
    setDialog(null);
  };

  return (
    <div>
      {items.length === 0 ? (
        <div className="flex flex-col items-center gap-2 py-8 text-center">
          <Check className="h-8 w-8 text-emerald-500" />
          <p className="text-sm font-medium text-slate-700 dark:text-slate-300">
            All caught up — no pending approvals
          </p>
        </div>
      ) : (
        <ul className="space-y-3">
          {items.map((item, i) => (
            <li
              key={item.id}
              className="animate-slide-up rounded-lg border border-slate-100 bg-slate-50/60 p-3.5 transition-colors hover:border-brand-200 dark:border-slate-700/60 dark:bg-slate-800/50"
              style={{ animationDelay: `${i * 80}ms` }}
            >
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <p className="text-sm font-semibold text-slate-900 dark:text-white">
                    {item.title}
                  </p>
                  <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
                    {item.detail}
                  </p>
                  <p className="mt-1.5 flex items-center gap-1.5 text-[11px] text-slate-400">
                    <ShieldAlert className="h-3 w-3" /> {item.agent} · <Clock className="h-3 w-3" /> {item.time}
                  </p>
                </div>
                <div className="flex shrink-0 gap-2">
                  <button
                    onClick={() => setDialog({ item, decision: "approve" })}
                    className="rounded-lg bg-gradient-to-r from-emerald-500 to-emerald-600 p-1.5 text-white shadow-sm transition-transform hover:scale-110"
                    title="Approve"
                  >
                    <Check className="h-4 w-4" />
                  </button>
                  <button
                    onClick={() => setDialog({ item, decision: "reject" })}
                    className="rounded-lg bg-gradient-to-r from-rose-500 to-rose-600 p-1.5 text-white shadow-sm transition-transform hover:scale-110"
                    title="Reject"
                  >
                    <X className="h-4 w-4" />
                  </button>
                </div>
              </div>
            </li>
          ))}
        </ul>
      )}

      <button
        onClick={onGoToControl}
        className="mt-4 inline-flex items-center gap-1.5 text-xs font-semibold text-brand-600 transition-all hover:gap-2.5 hover:text-brand-700 dark:text-brand-400"
      >
        Open Human Control <ArrowRight className="h-3.5 w-3.5" />
      </button>

      {dialog && (
        <ConfirmDialog
          item={dialog.item}
          decision={dialog.decision}
          onConfirm={confirm}
          onCancel={() => setDialog(null)}
        />
      )}
    </div>
  );
}
