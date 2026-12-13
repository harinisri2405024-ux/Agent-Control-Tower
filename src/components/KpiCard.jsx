import AnimatedCounter from "./AnimatedCounter.jsx";
import {
  ResponsiveContainer,
  LineChart,
  Line,
} from "recharts";

const toneStyles = {
  indigo: {
    icon: "from-brand-500 to-accent-violet shadow-brand-500/25",
    text: "text-brand-600 dark:text-brand-400",
    stroke: "#6366F1",
  },
  blue: {
    icon: "from-accent-blue to-brand-500 shadow-accent-blue/25",
    text: "text-sky-600 dark:text-sky-400",
    stroke: "#0EA5E9",
  },
  violet: {
    icon: "from-accent-violet to-brand-600 shadow-accent-violet/25",
    text: "text-violet-600 dark:text-violet-400",
    stroke: "#8B5CF6",
  },
  rose: {
    icon: "from-rose-500 to-rose-600 shadow-rose-500/25",
    text: "text-rose-600 dark:text-rose-400",
    stroke: "#EF4444",
  },
};

export default function KpiCard({ label, value, icon: Icon, tone, trend, trendUp, delta, spark, delay = 0 }) {
  const t = toneStyles[tone] ?? toneStyles.indigo;
  const sparkData = spark.map((v, i) => ({ i, v }));

  return (
    <div
      className="card card-hover animate-slide-up group relative overflow-hidden p-5"
      style={{ animationDelay: `${delay}ms` }}
    >
      <div
        className={`pointer-events-none absolute -right-10 -top-10 h-28 w-28 rounded-full bg-gradient-to-br opacity-10 blur-2xl ${t.icon}`}
      />
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm font-medium text-slate-500 dark:text-slate-400">{label}</p>
          <AnimatedCounter
            value={value}
            className="mt-1 block text-3xl font-semibold tracking-tight text-slate-900 dark:text-white"
          />
        </div>
        <div
          className={`flex h-11 w-11 items-center justify-center rounded-lg bg-gradient-to-br text-white shadow-lg transition-transform duration-300 group-hover:scale-110 group-hover:-rotate-3 ${t.icon}`}
        >
          <Icon className="h-5 w-5" />
        </div>
      </div>

      <div className="mt-3 flex items-end justify-between gap-2">
        <div>
          <span
            className={`inline-flex items-center gap-1 text-xs font-semibold ${trendUp ? "text-emerald-600 dark:text-emerald-400" : "text-rose-600 dark:text-rose-400"}`}
          >
            {trend}
            <span className="font-medium text-slate-400 dark:text-slate-500">{delta}</span>
          </span>
        </div>
        <div className="h-8 w-20">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={sparkData}>
              <Line type="monotone" dataKey="v" stroke={t.stroke} strokeWidth={2} dot={false} isAnimationActive animationDuration={1200} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
