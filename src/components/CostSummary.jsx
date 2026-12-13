import { ArrowRight, Coins, Zap } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
  Cell,
} from "recharts";
import { costSummary } from "../data/demoData.js";

function CostTooltip({ active, payload, label, format }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs shadow-card dark:border-slate-600 dark:bg-slate-800">
      <p className="mb-1 font-semibold text-slate-900 dark:text-white">{label}</p>
      {payload.map((entry) => (
        <p key={entry.name} style={{ color: entry.color || entry.fill }} className="font-medium">
          {format === "usd" ? `$${entry.value}` : `${entry.value.toLocaleString()}`} {entry.name}
        </p>
      ))}
    </div>
  );
}

export default function CostSummary({ onGoToCosts }) {
  return (
    <div>
      <div className="grid grid-cols-2 gap-3">
        <div className="rounded-lg border border-slate-100 bg-slate-50/60 p-3 dark:border-slate-700/60 dark:bg-slate-800/50">
          <p className="flex items-center gap-1.5 text-xs text-slate-500 dark:text-slate-400">
            <Zap className="h-3.5 w-3.5 text-brand-500" /> Total tokens
          </p>
          <p className="mt-1 text-xl font-semibold text-slate-900 dark:text-white">
            {costSummary.totalTokens.toLocaleString()}
          </p>
        </div>
        <div className="rounded-lg border border-slate-100 bg-slate-50/60 p-3 dark:border-slate-700/60 dark:bg-slate-800/50">
          <p className="flex items-center gap-1.5 text-xs text-slate-500 dark:text-slate-400">
            <Coins className="h-3.5 w-3.5 text-amber-500" /> Est. spend
          </p>
          <p className="mt-1 text-xl font-semibold text-slate-900 dark:text-white">
            ${costSummary.estimatedCost.toFixed(2)}
          </p>
        </div>
      </div>

      <div className="mt-3 rounded-lg border border-slate-100 p-3 dark:border-slate-700/60">
        <p className="mb-2 text-xs font-medium text-slate-500 dark:text-slate-400">
          Cost by agent
        </p>
        <div className="h-32">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={costSummary.byAgent} margin={{ top: 0, right: 0, left: -24, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
              <XAxis dataKey="name" tick={{ fontSize: 9, fill: "#94a3b8" }} axisLine={false} tickLine={false} interval={0} angle={-20} textAnchor="end" height={40} />
              <YAxis tick={{ fontSize: 10, fill: "#94a3b8" }} axisLine={false} tickLine={false} />
              <Tooltip content={<CostTooltip format="usd" />} cursor={{ fill: "rgba(99,102,241,0.06)" }} />
              <Bar dataKey="cost" name="spent" radius={[4, 4, 0, 0]}>
                {costSummary.byAgent.map((entry) => (
                  <Cell key={entry.name} fill={entry.color} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="mt-3 rounded-lg border border-slate-100 p-3 dark:border-slate-700/60">
        <p className="mb-2 text-xs font-medium text-slate-500 dark:text-slate-400">
          Cost trend (this week)
        </p>
        <div className="h-24">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={costSummary.trend} margin={{ top: 4, right: 4, left: -28, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
              <XAxis dataKey="day" tick={{ fontSize: 10, fill: "#94a3b8" }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fontSize: 10, fill: "#94a3b8" }} axisLine={false} tickLine={false} tickFormatter={(v) => `$${v}`} />
              <Tooltip content={<CostTooltip format="usd" />} />
              <Line type="monotone" dataKey="cost" name="spent" stroke="#6366F1" strokeWidth={2.5} dot={{ r: 3, fill: "#6366F1" }} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="mt-3 flex items-center justify-between rounded-lg bg-gradient-to-r from-rose-50 to-amber-50 p-3 dark:from-rose-500/10 dark:to-amber-500/10">
        <p className="text-xs text-slate-600 dark:text-slate-300">
          Highest-cost agent:{" "}
          <span className="font-semibold text-rose-600 dark:text-rose-300">
            {costSummary.highestAgent}
          </span>
        </p>
        <button
          onClick={onGoToCosts}
          className="inline-flex items-center gap-1 text-xs font-semibold text-brand-600 transition-all hover:gap-2 dark:text-brand-400"
        >
          Cost Analytics <ArrowRight className="h-3.5 w-3.5" />
        </button>
      </div>

      <p className="mt-3 text-[11px] text-slate-400 dark:text-slate-500">
        Illustrative demo values — not real billing data.
      </p>
    </div>
  );
}
