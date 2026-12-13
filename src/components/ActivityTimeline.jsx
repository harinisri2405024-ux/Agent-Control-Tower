import { ArrowRight, Clock } from "lucide-react";
import { recentActivities } from "../data/demoData.js";

const typeTones = {
  Error: "bg-rose-500",
  Blocked: "bg-slate-400",
  AI: "bg-accent-violet",
  Completion: "bg-emerald-500",
  Start: "bg-blue-500",
};

export default function ActivityTimeline({ onGoToLogs }) {
  return (
    <div className="relative">
      <div className="absolute bottom-2 left-[5.5px] top-2 w-px bg-gradient-to-b from-brand-300 via-slate-200 to-transparent dark:from-brand-500/60 dark:via-slate-700" />
      <ul className="space-y-4">
        {recentActivities.map((activity, i) => (
          <li
            key={activity.id}
            className="relative flex animate-slide-up items-start gap-3"
            style={{ animationDelay: `${i * 70}ms` }}
          >
            <span
              className={`relative mt-1.5 h-2.5 w-2.5 shrink-0 rounded-full ring-4 ring-white dark:ring-slate-900 ${
                typeTones[activity.type] ?? "bg-brand-500"
              } ${activity.type === "Error" ? "animate-pulse-red" : ""}`}
            />
            <div className="min-w-0 flex-1">
              <p className="text-sm text-slate-700 dark:text-slate-300">
                <span className="font-medium text-slate-900 dark:text-white">
                  {activity.agent}
                </span>{" "}
                — {activity.action}
              </p>
              <p className="mt-0.5 flex flex-wrap items-center gap-2 text-xs text-slate-400 dark:text-slate-500">
                <span className="inline-flex items-center gap-1">
                  <Clock className="h-3 w-3" /> {activity.time}
                </span>
                <span className="rounded bg-slate-100 px-1.5 py-0.5 font-medium text-slate-500 dark:bg-slate-700/60 dark:text-slate-400">
                  {activity.type}
                </span>
              </p>
            </div>
          </li>
        ))}
      </ul>

      <button
        onClick={onGoToLogs}
        className="mt-5 inline-flex items-center gap-1.5 text-xs font-semibold text-brand-600 transition-all hover:gap-2.5 hover:text-brand-700 dark:text-brand-400"
      >
        View all in Logs & Activities <ArrowRight className="h-3.5 w-3.5" />
      </button>
    </div>
  );
}
