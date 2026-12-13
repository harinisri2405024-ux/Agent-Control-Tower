import { useState } from "react";
import {
  Activity,
  Bot,
  Briefcase,
  CheckCircle2,
  Server,
  Workflow as WorkflowIcon,
  XCircle,
  ArrowRight,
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
import KpiCard from "../components/KpiCard.jsx";
import SectionPanel from "../components/SectionPanel.jsx";
import AgentOverview from "../components/AgentOverview.jsx";
import WorkflowOverview from "../components/WorkflowOverview.jsx";
import FailureImpactCard from "../components/FailureImpactCard.jsx";
import RecoveryPanel from "../components/RecoveryPanel.jsx";
import ActivityTimeline from "../components/ActivityTimeline.jsx";
import ApprovalPanel from "../components/ApprovalPanel.jsx";
import CostSummary from "../components/CostSummary.jsx";
import { useApp } from "../context/AppContext.jsx";
import {
  agents,
  executionOverview,
  fleetSummary,
  kpis,
  systemHealth,
} from "../data/demoData.js";

const summaryChips = [
  { label: "Total Agents", value: fleetSummary.total, icon: Bot, dot: "bg-brand-500" },
  { label: "Running", value: fleetSummary.running, icon: Activity, dot: "bg-blue-500 animate-pulse" },
  { label: "Completed", value: fleetSummary.completed, icon: CheckCircle2, dot: "bg-emerald-500" },
  { label: "Failed", value: fleetSummary.failed, icon: XCircle, dot: "bg-rose-500 animate-pulse" },
];

function ChartTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs shadow-card dark:border-slate-600 dark:bg-slate-800">
      <p className="mb-1 font-semibold text-slate-900 dark:text-white">{label}</p>
      {payload.map((entry) => (
        <p key={entry.name} style={{ color: entry.color }} className="font-medium">
          {entry.name}: {entry.value}
        </p>
      ))}
    </div>
  );
}

function AgentStatusSummary() {
  return (
    <div className="card animate-slide-up flex flex-wrap items-center gap-4 p-4 sm:gap-6" style={{ animationDelay: "160ms" }}>
      <div className="flex items-center gap-2.5 border-r border-slate-100 pr-5 dark:border-slate-700/60">
        <span className="relative flex h-2.5 w-2.5">
          <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-brand-400 opacity-75" />
          <span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-brand-500" />
        </span>
        <div>
          <p className="text-xs text-slate-500 dark:text-slate-400">Agent Status Summary</p>
          <p className="text-sm font-semibold text-slate-900 dark:text-white">
            Live fleet breakdown (demo)
          </p>
        </div>
      </div>
      {summaryChips.map((chip) => {
        const Icon = chip.icon;
        return (
          <div key={chip.label} className="flex items-center gap-2.5">
            <span className={`h-2.5 w-2.5 rounded-full ${chip.dot}`} />
            <Icon className="h-4 w-4 text-slate-400" />
            <span className="text-2xl font-semibold tracking-tight text-slate-900 dark:text-white">
              {chip.value}
            </span>
            <span className="text-xs text-slate-500 dark:text-slate-400">{chip.label}</span>
          </div>
        );
      })}
    </div>
  );
}

export default function Dashboard({ onNavigate }) {
  const { project } = useApp();
  const [assistantOpen, setAssistantOpen] = useState(false);
  const openAssistant = () => setAssistantOpen(true);

  return (
    <div className="space-y-6">
      <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-2 text-xs font-medium text-amber-700 dark:border-amber-500/40 dark:bg-amber-500/10 dark:text-amber-300">
        DEMO DATA — Not connected to live agents. Viewing project: {project.name} ({project.client}).
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard label="Total Client Projects" value={kpis.totalProjects.value} icon={Briefcase} tone="indigo" trend={kpis.totalProjects.trend} trendUp={kpis.totalProjects.trendUp} delta={kpis.totalProjects.delta} spark={kpis.totalProjects.spark} delay={0} />
        <KpiCard label="Active Workflows" value={kpis.activeWorkflows.value} icon={WorkflowIcon} tone="blue" trend={kpis.activeWorkflows.trend} trendUp={kpis.activeWorkflows.trendUp} delta={kpis.activeWorkflows.delta} spark={kpis.activeWorkflows.spark} delay={80} />
        <KpiCard label="Total AI Agents" value={kpis.totalAgents.value} icon={Bot} tone="violet" trend={kpis.totalAgents.trend} trendUp={kpis.totalAgents.trendUp} delta={kpis.totalAgents.delta} spark={kpis.totalAgents.spark} delay={160} />
        <KpiCard label="Active Failures" value={kpis.activeFailures.value} icon={XCircle} tone="rose" trend={kpis.activeFailures.trend} trendUp={kpis.activeFailures.trendUp} delta={kpis.activeFailures.delta} spark={kpis.activeFailures.spark} delay={240} />
      </div>

      <AgentStatusSummary />

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <FailureImpactCard onAskAi={openAssistant} />
        <RecoveryPanel onAskAi={openAssistant} />
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
        <SectionPanel
          title="Agent Execution Overview"
          subtitle="Agents by state over time (demo)"
          className="xl:col-span-2"
        >
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={executionOverview} margin={{ top: 4, right: 8, left: -16, bottom: 0 }}>
                <defs>
                  <linearGradient id="gradRunning" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#0EA5E9" stopOpacity={0.35} />
                    <stop offset="100%" stopColor="#0EA5E9" stopOpacity={0.02} />
                  </linearGradient>
                  <linearGradient id="gradCompleted" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#6366F1" stopOpacity={0.3} />
                    <stop offset="100%" stopColor="#6366F1" stopOpacity={0.02} />
                  </linearGradient>
                  <linearGradient id="gradFailed" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#EF4444" stopOpacity={0.3} />
                    <stop offset="100%" stopColor="#EF4444" stopOpacity={0.02} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
                <XAxis dataKey="time" tick={{ fontSize: 11, fill: "#94a3b8" }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fontSize: 11, fill: "#94a3b8" }} axisLine={false} tickLine={false} allowDecimals={false} />
                <Tooltip content={<ChartTooltip />} />
                <Area type="monotone" dataKey="running" name="Running" stroke="#0EA5E9" strokeWidth={2} fill="url(#gradRunning)" animationDuration={900} />
                <Area type="monotone" dataKey="completed" name="Completed" stroke="#6366F1" strokeWidth={2} fill="url(#gradCompleted)" animationDuration={1100} />
                <Area type="monotone" dataKey="failed" name="Failed" stroke="#EF4444" strokeWidth={2} fill="url(#gradFailed)" animationDuration={1300} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </SectionPanel>

        <SectionPanel title="System Health" subtitle="Uptime by service (demo)">
          <ul className="space-y-4">
            {systemHealth.map((service) => (
              <li key={service.label} className="flex items-center gap-3">
                <span
                  className={`h-2.5 w-2.5 shrink-0 rounded-full ${
                    service.status === "healthy" ? "bg-emerald-500 animate-pulse-glow" : "bg-amber-500"
                  }`}
                />
                <div className="min-w-0 flex-1">
                  <div className="flex items-center justify-between text-sm">
                    <span className="flex items-center gap-1.5 font-medium text-slate-700 dark:text-slate-300">
                      <Server className="h-3.5 w-3.5 text-slate-400" />
                      {service.label}
                    </span>
                    <span className="font-semibold text-slate-900 dark:text-white">
                      {service.value}%
                    </span>
                  </div>
                  <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-700/60">
                    <div
                      className={`h-full rounded-full transition-all duration-1000 ${
                        service.status === "healthy"
                          ? "bg-gradient-to-r from-brand-500 to-accent-blue"
                          : "bg-amber-400"
                      }`}
                      style={{ width: `${service.value}%` }}
                    />
                  </div>
                </div>
              </li>
            ))}
          </ul>
        </SectionPanel>
      </div>

      <SectionPanel
        title="AI Agent Execution Overview"
        subtitle="All 10 specialized agents across the software development lifecycle (demo)"
      >
        <AgentOverview onGoToMonitoring={() => onNavigate("monitoring")} />
      </SectionPanel>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
        <SectionPanel
          title="Workflow Overview"
          subtitle="Software development lifecycle across the agent chain (demo)"
          className="xl:col-span-2"
          action={
            <button
              onClick={() => onNavigate("workflow")}
              className="inline-flex items-center gap-1.5 rounded-lg border border-brand-200 bg-white px-3 py-1.5 text-xs font-semibold text-brand-700 transition-all hover:scale-[1.03] hover:bg-brand-50 dark:border-brand-500/40 dark:bg-slate-800 dark:text-brand-300"
            >
              View Full Workflow <ArrowRight className="h-3.5 w-3.5" />
            </button>
          }
        >
          <WorkflowOverview />
        </SectionPanel>

        <SectionPanel
          title="Recent Activities"
          subtitle="Latest fleet events (demo)"
          action={
            <button
              onClick={() => onNavigate("logs")}
              className="text-xs font-semibold text-brand-600 transition-all hover:text-brand-700 dark:text-brand-400"
            >
              View all
            </button>
          }
        >
          <ActivityTimeline onGoToLogs={() => onNavigate("logs")} />
        </SectionPanel>
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <SectionPanel
          title="Pending Human Approvals"
          subtitle="Simulated requests — nothing runs without your sign-off (demo)"
        >
          <ApprovalPanel onGoToControl={() => onNavigate("control")} />
        </SectionPanel>

        <SectionPanel
          title="AI Cost & Token Usage"
          subtitle="Cycle-to-date consumption across the fleet (demo)"
        >
          <CostSummary onGoToCosts={() => onNavigate("costs")} />
        </SectionPanel>
      </div>
    </div>
  );
}
