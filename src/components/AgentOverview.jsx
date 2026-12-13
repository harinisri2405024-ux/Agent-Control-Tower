import { useState } from "react";
import {
  X,
  FileSearch,
  ClipboardList,
  DraftingCompass,
  PenTool,
  Code2,
  ScanSearch,
  FlaskConical,
  ShieldCheck,
  Rocket,
  Activity,
  ChevronRight,
} from "lucide-react";
import StatusBadge from "./StatusBadge.jsx";
import { statusStyles } from "./StatusBadge.jsx";
import { agents } from "../data/demoData.js";

const agentIcons = {
  "Requirement Analysis": FileSearch,
  "Project Planning": ClipboardList,
  "Architecture Design": DraftingCompass,
  "UI/UX Design": PenTool,
  Coding: Code2,
  "Code Review": ScanSearch,
  Testing: FlaskConical,
  Security: ShieldCheck,
  Deployment: Rocket,
  "Monitoring & Maintenance": Activity,
};

const iconTones = {
  running: "from-blue-500 to-accent-blue shadow-blue-500/25",
  completed: "from-emerald-500 to-emerald-600 shadow-emerald-500/25",
  failed: "from-rose-500 to-rose-600 shadow-rose-500/25",
  blocked: "from-slate-400 to-slate-500 shadow-slate-500/25",
  queued: "from-amber-400 to-amber-500 shadow-amber-500/25",
  "waiting-approval": "from-amber-400 to-amber-500 shadow-amber-500/25",
  idle: "from-slate-300 to-slate-400 shadow-slate-400/25",
};

const cardGlows = {
  running: "ring-1 ring-blue-400/40 shadow-[0_0_24px_rgba(14,165,233,0.18)]",
  failed: "ring-1 ring-rose-400/40 shadow-[0_0_24px_rgba(239,68,68,0.18)]",
};

function AgentTile({ agent, index, onClick }) {
  const Icon = agentIcons[agent.name] ?? Activity;
  const style = statusStyles[agent.status] ?? statusStyles.idle;
  const tone = iconTones[agent.status] ?? iconTones.idle;

  return (
    <button
      onClick={onClick}
      className={`card card-hover animate-slide-up group relative p-4 text-left ${cardGlows[agent.status] ?? ""}`}
      style={{ animationDelay: `${index * 60}ms` }}
    >
      {agent.status === "failed" && (
        <span className="absolute right-3 top-3 h-2.5 w-2.5 animate-pulse-red rounded-full bg-rose-500" />
      )}
      <div className="flex items-center gap-3">
        <div
          className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-gradient-to-br shadow-lg transition-transform duration-200 group-hover:scale-110 ${tone}`}
        >
          <Icon className="h-5 w-5 text-white" />
        </div>
        <div className="min-w-0 flex-1">
          <p className="truncate text-sm font-semibold text-slate-900 dark:text-white">
            {agent.name}
          </p>
          <span
            className={`mt-0.5 inline-flex items-center gap-1.5 text-xs font-medium ${
              agent.status === "running"
                ? "text-blue-600 dark:text-blue-400"
                : agent.status === "failed"
                  ? "text-rose-600 dark:text-rose-400"
                  : "text-slate-500 dark:text-slate-400"
            }`}
          >
            <span className={`h-1.5 w-1.5 rounded-full ${style.dot} ${style.glow}`} />
            {style.label}
          </span>
        </div>
      </div>

      <p className="mt-3 truncate text-xs text-slate-500 dark:text-slate-400">
        {agent.task}
      </p>

      <div className="mt-3">
        <div className="mb-1 flex items-center justify-between text-[11px] text-slate-500 dark:text-slate-400">
          <span>Progress</span>
          <span className="font-semibold text-slate-700 dark:text-slate-200">
            {agent.successRate}%
          </span>
        </div>
        <div className="h-1.5 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-700/60">
          <div
            className={`h-full rounded-full transition-all duration-1000 ${
              agent.status === "failed"
                ? "bg-gradient-to-r from-rose-500 to-rose-400"
                : agent.status === "completed"
                  ? "bg-gradient-to-r from-emerald-500 to-emerald-400"
                  : agent.status === "running"
                    ? "bg-gradient-to-r from-blue-500 to-accent-blue"
                    : "bg-slate-300 dark:bg-slate-600"
            }`}
            style={{ width: `${agent.successRate}%` }}
          />
        </div>
      </div>

      <div className="mt-3 flex items-center justify-between border-t border-slate-100 pt-2.5 text-[11px] text-slate-400 dark:border-slate-700/60 dark:text-slate-500">
        <span>Exec {agent.executionTime}</span>
        <span className="inline-flex items-center gap-0.5 font-medium text-brand-600 opacity-0 transition-opacity group-hover:opacity-100 dark:text-brand-400">
          Details <ChevronRight className="h-3 w-3" />
        </span>
      </div>
    </button>
  );
}

function AgentDetailPanel({ agent, onClose, onGoToMonitoring }) {
  if (!agent) return null;
  const style = statusStyles[agent.status] ?? statusStyles.idle;
  return (
    <>
      <div
        className="fixed inset-0 z-40 bg-slate-900/30 backdrop-blur-sm"
        onClick={onClose}
      />
      <aside className="fixed inset-y-0 right-0 z-50 flex w-full max-w-md animate-slide-in-right flex-col border-l border-slate-200 bg-white shadow-2xl dark:border-slate-700 dark:bg-slate-900">
        <div className="flex items-center justify-between border-b border-slate-100 px-6 py-5 dark:border-slate-700/60">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-gradient-to-br from-brand-500 to-accent-violet shadow-lg shadow-brand-500/25">
              {(() => {
                const PanelIcon = agentIcons[agent.name] ?? Activity;
                return <PanelIcon className="h-5 w-5 text-white" />;
              })()}
            </div>
            <div>
              <h3 className="text-base font-semibold text-slate-900 dark:text-white">
                {agent.name}
              </h3>
              <span
                className={`mt-0.5 inline-flex items-center gap-1.5 text-xs font-medium ${
                  agent.status === "running"
                    ? "text-blue-600 dark:text-blue-400"
                    : "text-slate-500 dark:text-slate-400"
                }`}
              >
                <span className={`h-1.5 w-1.5 rounded-full ${style.dot} ${style.glow}`} />
                {style.label}
              </span>
            </div>
          </div>
          <button
            onClick={onClose}
            className="rounded-md p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-600 dark:hover:bg-white/10 dark:hover:text-white"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="flex-1 space-y-5 overflow-y-auto p-6">
          <div className="grid grid-cols-2 gap-3">
            {[
              { label: "Current Status", value: style.label },
              { label: "Execution Time", value: agent.executionTime },
              { label: "Last Heartbeat", value: agent.lastHeartbeat },
              { label: "Tasks Completed", value: String(agent.tasksCompleted) },
              { label: "Success Rate", value: `${agent.successRate}%` },
              { label: "Agent ID", value: agent.id },
            ].map((item) => (
              <div
                key={item.label}
                className="rounded-lg border border-slate-100 bg-slate-50/60 p-3 dark:border-slate-700/60 dark:bg-slate-800/60"
              >
                <p className="text-xs text-slate-500 dark:text-slate-400">{item.label}</p>
                <p className="mt-0.5 text-sm font-semibold text-slate-900 dark:text-white">
                  {item.value}
                </p>
              </div>
            ))}
          </div>

          <div className="rounded-lg border border-slate-100 p-4 dark:border-slate-700/60">
            <p className="text-xs font-medium uppercase tracking-wide text-slate-400">
              Current Task
            </p>
            <p className="mt-1.5 text-sm text-slate-700 dark:text-slate-300">{agent.task}</p>
          </div>

          <div>
            <div className="mb-1.5 flex justify-between text-xs text-slate-500 dark:text-slate-400">
              <span>Success rate</span>
              <span>{agent.successRate}%</span>
            </div>
            <div className="h-2 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-700/60">
              <div
                className="h-full rounded-full bg-gradient-to-r from-brand-500 to-accent-violet transition-all duration-1000"
                style={{ width: `${agent.successRate}%` }}
              />
            </div>
          </div>

          <p className="rounded-lg bg-amber-50 px-3 py-2 text-xs font-medium text-amber-700 dark:bg-amber-500/10 dark:text-amber-300">
            DEMO DATA — Not connected to live agents.
          </p>

          <button
            onClick={onGoToMonitoring}
            className="flex w-full items-center justify-center gap-2 rounded-lg bg-gradient-to-r from-brand-500 to-brand-600 py-2.5 text-sm font-semibold text-white shadow-glow transition-transform hover:scale-[1.02]"
          >
            Open Agent Monitoring <ChevronRight className="h-4 w-4" />
          </button>
        </div>
      </aside>
    </>
  );
}

export default function AgentOverview({ onGoToMonitoring }) {
  const [selectedId, setSelectedId] = useState(null);
  const selected = agents.find((a) => a.id === selectedId) ?? null;

  return (
    <>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-5">
        {agents.map((agent, i) => (
          <AgentTile key={agent.id} agent={agent} index={i} onClick={() => setSelectedId(agent.id)} />
        ))}
      </div>

      <AgentDetailPanel
        agent={selected}
        onClose={() => setSelectedId(null)}
        onGoToMonitoring={onGoToMonitoring}
      />
    </>
  );
}
