import {
  Activity,
  Bot,
  CheckCircle2,
  XCircle,
  Server,
  Clock,
} from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import StatCard from "../components/StatCard.jsx";
import StatusBadge from "../components/StatusBadge.jsx";
import {
  fleetSummary,
  executionOverview,
  workflowStages,
  recentActivities,
  systemHealth,
} from "../data/demoData.js";

function Panel({ title, subtitle, children, className = "" }) {
  return (
    <section className={`card animate-slide-up p-5 ${className}`}>
      <div className="mb-4">
        <h3 className="text-sm font-semibold text-slate-900">{title}</h3>
        {subtitle && (
          <p className="mt-0.5 text-xs text-slate-500">{subtitle}</p>
        )}
      </div>
      {children}
    </section>
  );
}

function ChartTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="rounded-lg border border-brand-200 bg-white px-3 py-2 shadow-card text-xs">
      <p className="mb-1 font-semibold text-slate-900">{label}</p>
      {payload.map((entry) => (
        <p key={entry.name} style={{ color: entry.color }} className="font-medium">
          {entry.name}: {entry.value}
        </p>
      ))}
    </div>
  );
}

export default function Dashboard() {
  return (
    <div className="space-y-6">
      <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-2 text-xs font-medium text-amber-700">
        Demo data shown for illustration — live feeds arrive with backend
        integration.
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Total Agents" value={fleetSummary.total} icon={Bot} tone="total" />
        <StatCard label="Running" value={fleetSummary.running} icon={Activity} tone="running" />
        <StatCard label="Completed" value={fleetSummary.completed} icon={CheckCircle2} tone="completed" />
        <StatCard label="Failed" value={fleetSummary.failed} icon={XCircle} tone="failed" />
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
        <Panel
          title="Agent Execution Overview"
          subtitle="Agents by state over time (demo)"
          className="xl:col-span-2"
        >
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={executionOverview} margin={{ top: 4, right: 8, left: -16, bottom: 0 }}>
                <defs>
                  <linearGradient id="gradRunning" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#2563eb" stopOpacity={0.35} />
                    <stop offset="100%" stopColor="#2563eb" stopOpacity={0.02} />
                  </linearGradient>
                  <linearGradient id="gradCompleted" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#7c3aed" stopOpacity={0.3} />
                    <stop offset="100%" stopColor="#7c3aed" stopOpacity={0.02} />
                  </linearGradient>
                  <linearGradient id="gradFailed" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#f43f5e" stopOpacity={0.3} />
                    <stop offset="100%" stopColor="#f43f5e" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis dataKey="time" tick={{ fontSize: 11, fill: "#94a3b8" }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fontSize: 11, fill: "#94a3b8" }} axisLine={false} tickLine={false} allowDecimals={false} />
                <Tooltip content={<ChartTooltip />} />
                <Area type="monotone" dataKey="running" name="Running" stroke="#2563eb" strokeWidth={2} fill="url(#gradRunning)" animationDuration={900} />
                <Area type="monotone" dataKey="completed" name="Completed" stroke="#7c3aed" strokeWidth={2} fill="url(#gradCompleted)" animationDuration={1100} />
                <Area type="monotone" dataKey="failed" name="Failed" stroke="#f43f5e" strokeWidth={2} fill="url(#gradFailed)" animationDuration={1300} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Panel>

        <Panel title="System Health" subtitle="Uptime by service (demo)">
          <ul className="space-y-4">
            {systemHealth.map((service) => (
              <li key={service.label} className="flex items-center gap-3">
                <span
                  className={`h-2.5 w-2.5 shrink-0 rounded-full ${
                    service.status === "healthy"
                      ? "bg-emerald-500 animate-pulse-glow"
                      : "bg-amber-500"
                  }`}
                />
                <div className="min-w-0 flex-1">
                  <div className="flex items-center justify-between text-sm">
                    <span className="flex items-center gap-1.5 font-medium text-slate-700">
                      <Server className="h-3.5 w-3.5 text-slate-400" />
                      {service.label}
                    </span>
                    <span className="font-semibold text-slate-900">
                      {service.value}%
                    </span>
                  </div>
                  <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-slate-100">
                    <div
                      className={`h-full rounded-full transition-all duration-1000 ${
                        service.status === "healthy"
                          ? "bg-gradient-to-r from-accent-blue to-accent-violet"
                          : "bg-amber-400"
                      }`}
                      style={{ width: `${service.value}%` }}
                    />
                  </div>
                </div>
              </li>
            ))}
          </ul>
        </Panel>
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
        <Panel title="Workflow Progress" subtitle="Stage completion (demo)" className="xl:col-span-2">
          <ul className="space-y-4">
            {workflowStages.map((stage) => (
              <li key={stage.name}>
                <div className="mb-1.5 flex items-center justify-between text-sm">
                  <span className="font-medium text-slate-700">{stage.name}</span>
                  <span className="text-xs text-slate-500">
                    {stage.agents} agents · {stage.progress}%
                  </span>
                </div>
                <div className="h-2 overflow-hidden rounded-full bg-slate-100">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-accent-blue to-accent-violet transition-all duration-1000"
                    style={{ width: `${stage.progress}%` }}
                  />
                </div>
              </li>
            ))}
          </ul>
        </Panel>

        <Panel title="Recent Agent Activities" subtitle="Latest fleet events (demo)">
          <ul className="space-y-3">
            {recentActivities.map((activity) => (
              <li key={activity.id} className="flex items-start gap-3">
                <span
                  className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${
                    activity.status === "running"
                      ? "bg-emerald-500 animate-pulse-glow"
                      : activity.status === "failed"
                        ? "bg-rose-500"
                        : "bg-brand-500"
                  }`}
                />
                <div className="min-w-0">
                  <p className="truncate text-sm text-slate-700">
                    <span className="font-medium text-slate-900">{activity.agent}</span>{" "}
                    — {activity.action}
                  </p>
                  <p className="mt-0.5 flex items-center gap-1 text-xs text-slate-400">
                    <Clock className="h-3 w-3" /> {activity.time}
                  </p>
                </div>
              </li>
            ))}
          </ul>
        </Panel>
      </div>
    </div>
  );
}
