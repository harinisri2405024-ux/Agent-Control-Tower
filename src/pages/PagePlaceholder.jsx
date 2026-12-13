import { Construction } from "lucide-react";

export default function PagePlaceholder({ title, description }) {
  return (
    <div className="mx-auto max-w-3xl">
      <div className="card animate-slide-up rounded-2xl p-10 text-center">
        <div className="mx-auto mb-6 flex h-16 w-16 items-center justify-center rounded-2xl border border-brand-100 bg-gradient-to-br from-brand-500/10 to-accent-violet/10 dark:border-brand-500/30">
          <Construction className="h-7 w-7 text-brand-500" />
        </div>
        <h2 className="mb-3 text-2xl font-semibold text-slate-900 dark:text-white">
          {title}
        </h2>
        <p className="mx-auto max-w-md text-sm leading-relaxed text-slate-500 dark:text-slate-400">
          {description}
        </p>
        <div className="mt-8 inline-flex items-center gap-2 rounded-full border border-slate-200 bg-slate-50 px-4 py-1.5 text-xs font-medium text-slate-500 dark:border-slate-600 dark:bg-slate-800 dark:text-slate-400">
          <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-accent-violet" />
          Placeholder — coming in the next stage
        </div>
      </div>
    </div>
  );
}
