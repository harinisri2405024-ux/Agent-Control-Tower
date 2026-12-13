import { useEffect, useMemo, useState } from "react";
import { Activity, Clock, Search, Timer, X, Bot } from "lucide-react";
import StatusBadge from "../components/StatusBadge.jsx";
import { statusStyles } from "../components/StatusBadge.jsx";
import { agents } from "../data/demoData.js";

const filters = [
  { id: "all", label: "All" },
  { id: "running", label: "Running" },
  { id: "completed", label: "Completed" },
  { id: "failed", label: "Failed" },
  { id: "queued", label: "Queued" },
];

function AgentCard({ agent, onClick }) {
  const style = statusStyles[agent.status];
  return (
    <button
      onClick={onClick}
      className="card card-hover animate-slide-up group p-5 text-left"
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-3">
          <div
            className={`flex h-10 w-10 items-center justify-center rounded-lg bg-gradient-to-br ${
              agent.status === "failed"
                ? "from-rose-500 to-rose-600 shadow-rose-500/25"
                : agent.status === "completed"
                  ? "from-brand-500 to-brand-600 shadow-brand-500/25"
                  : agent.status === "queued"
                    ? "from-amber-400 to-amber-500 shadow-amber-500/25"
                    : "from-emerald-500 to-emerald-600 shadow-emerald-500/25"
            } shadow-lg`}
          >
            <Bot className="h-5 w-5 text-white" />
          </div>
          <div>
            <p className="text-sm font-semibold text-slate-900 dark:text-white">{agent.name}</p>
            <span
              className={`mt-1 inline-flex items-center gap-1.5 text-xs font-medium ${
                agent.status === "running" ? "text-emerald-600 dark:text-emerald-400" : "text-slate-500 dark:text-slate-400"
              }`}
            >
              <span
                className={`h-1.5 w-1.5 rounded-full ${style.dot} ${style.glow}`}
              />
              {style.label}
            </span>
          </div>
        </div>
        <StatusBadge status={agent.status} />
      </div>

      <div className="mt-4 space-y-2 border-t border-slate-100 pt-4 text-xs dark:border-slate-700/60">
        <p className="flex items-center gap-2 text-slate-600 dark:text-slate-300">
          <Activity className="h-3.5 w-3.5 shrink-0 text-slate-400" />
          <span className="truncate">{agent.task}</span>
        </p>
        <div className="flex items-center justify-between text-slate-500 dark:text-slate-400">
          <span className="flex items-center gap-1.5">
            <Timer className="h-3.5 w-3.5 text-slate-400" />
            {agent.executionTime}
          </span>
          <span className="flex items-center gap-1.5">
            <Clock className="h-3.5 w-3.5 text-slate-400" />
            {agent.lastHeartbeat}
          </span>
        </div>
      </div>
    </button>
  );
}

function AgentDetailPanel({ agent, onClose }) {
  if (!agent) return null;
  const style = statusStyles[agent.status];
  return (
    <>
      <div
        className="fixed inset-0 z-40 bg-slate-900/30 backdrop-blur-sm"
        onClick={onClose}
      />
      <aside className="fixed inset-y-0 right-0 z-50 flex w-full max-w-md animate-slide-in-right flex-col border-l border-slate-200 bg-white shadow-2xl dark:border-slate-700 dark:bg-slate-900">
        <div className="flex items-center justify-between border-b border-brand-100 px-6 py-5 dark:border-slate-700/60">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-gradient-to-br from-brand-500 to-accent-violet shadow-lg shadow-brand-500/25">
              <Bot className="h-5 w-5 text-white" />
            </div>
            <div>
              <h3 className="text-base font-semibold text-slate-900 dark:text-white">
                {agent.name}
              </h3>
              <span
                className={`mt-0.5 inline-flex items-center gap-1.5 text-xs font-medium ${
                  agent.status === "running" ? "text-emerald-600 dark:text-emerald-400" : "text-slate-500 dark:text-slate-400"
                }`}
              >
                <span
                  className={`h-1.5 w-1.5 rounded-full ${style.dot} ${style.glow}`}
                />
                {style.label}
              </span>
            </div>
          </div>
          <button
            onClick={onClose}
            className="rounded-md p-1.5 text-slate-400 hover:bg-brand-50 hover:text-slate-600 dark:hover:bg-white/10 dark:hover:text-white"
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
              { label: "Tasks Completed", value: agent.tasksCompleted },
              { label: "Success Rate", value: `${agent.successRate}%` },
              { label: "Agent ID", value: agent.id },
            ].map((item) => (
              <div key={item.label} className="rounded-lg border border-brand-100 bg-brand-50/50 p-3 dark:border-slate-700/60 dark:bg-slate-800/60">
                <p className="text-xs text-slate-500 dark:text-slate-400">{item.label}</p>
                <p className="mt-0.5 text-sm font-semibold text-slate-900 dark:text-white">
                  {item.value}
                </p>
              </div>
            ))}
          </div>

          <div className="rounded-lg border border-brand-100 p-4 dark:border-slate-700/60">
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
            Live telemetry (heartbeats, streaming logs) will connect via
            WebSocket in a later stage.
          </p>
        </div>
      </aside>
    </>
  );
}

export default function AgentMonitoring() {
  const [statusFilter, setStatusFilter] = useState("all");
  const [query, setQuery] = useState("");
  const [selectedId, setSelectedId] = useState(null);

  const visibleAgents = useMemo(() => {
    return agents.filter((agent) => {
      const matchesStatus =
        statusFilter === "all" || agent.status === statusFilter;
      const matchesQuery = agent.name
        .toLowerCase()
        .includes(query.trim().toLowerCase());
      return matchesStatus && matchesQuery;
    });
  }, [statusFilter, query]);

  const selectedAgent = agents.find((a) => a.id === selectedId) ?? null;

  return (
    <div className="space-y-5">
      <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-2 text-xs font-medium text-amber-700 dark:border-amber-500/40 dark:bg-amber-500/10 dark:text-amber-300">
        Demo data shown for illustration — live feeds arrive with backend
        integration.
      </div>

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-wrap gap-2">
          {filters.map((filter) => {
            const count =
              filter.id === "all"
                ? agents.length
                : agents.filter((a) => a.status === filter.id).length;
            const isActive = statusFilter === filter.id;
            return (
              <button
                key={filter.id}
                onClick={() => setStatusFilter(filter.id)}
                className={`rounded-lg border px-3 py-1.5 text-xs font-medium transition-all duration-200 ${
                  isActive
                    ? "border-brand-500 bg-brand-500 text-white shadow-glow"
                    : "border-slate-200 bg-white text-slate-600 hover:border-brand-300 hover:bg-brand-50 dark:border-slate-600 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700"
                }`}
              >
                {filter.label}
                <span
                  className={`ml-1.5 ${isActive ? "text-brand-100" : "text-slate-400 dark:text-slate-500"}`}
                >
                  {count}
                </span>
              </button>
            );
          })}
        </div>

        <div className="relative sm:w-64">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search agents..."
            className="w-full rounded-lg border border-slate-200 bg-white py-2 pl-9 pr-3 text-sm text-slate-700 placeholder-slate-400 outline-none transition-all focus:border-brand-400 focus:shadow-glow dark:border-slate-600 dark:bg-slate-800 dark:text-slate-200 dark:placeholder-slate-500"
          />
        </div>
      </div>

      {visibleAgents.length === 0 ? (
        <div className="card p-10 text-center text-sm text-slate-500 dark:text-slate-400">
          No agents match your search or filter.
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
          {visibleAgents.map((agent) => (
            <AgentCard
              key={agent.id}
              agent={agent}
              onClick={() => setSelectedId(agent.id)}
            />
          ))}
        </div>
      )}

      <AgentDetailPanel
        agent={selectedAgent}
        onClose={() => setSelectedId(null)}
      />
    </div>
  );
}
