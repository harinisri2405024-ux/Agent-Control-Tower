import AnimatedCounter from "./AnimatedCounter.jsx";

export default function StatCard({ label, value, icon: Icon, tone }) {
  const tones = {
    total: "from-brand-500 to-brand-600 shadow-brand-500/25",
    running: "from-emerald-500 to-emerald-600 shadow-emerald-500/25",
    completed: "from-accent-blue to-brand-600 shadow-brand-500/25",
    failed: "from-rose-500 to-rose-600 shadow-rose-500/25",
  };
  return (
    <div className="card card-hover animate-slide-up p-5">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm font-medium text-slate-500">{label}</p>
          <AnimatedCounter
            value={value}
            className="mt-1 block text-3xl font-semibold text-slate-900"
          />
        </div>
        <div
          className={`flex h-11 w-11 items-center justify-center rounded-lg bg-gradient-to-br text-white shadow-lg ${tones[tone]}`}
        >
          <Icon className="h-5 w-5" />
        </div>
      </div>
    </div>
  );
}
