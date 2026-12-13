import { Construction } from "lucide-react";

export default function PagePlaceholder({ title, description }) {
  return (
    <div className="mx-auto max-w-3xl">
      <div className="glass animate-slide-up rounded-2xl p-10 text-center">
        <div className="mx-auto mb-6 flex h-16 w-16 items-center justify-center rounded-2xl bg-gradient-to-br from-accent-blue/20 to-accent-violet/20 border border-white/10">
          <Construction className="h-7 w-7 text-accent-blue" />
        </div>
        <h2 className="mb-3 text-2xl font-semibold text-white">{title}</h2>
        <p className="mx-auto max-w-md text-sm leading-relaxed text-slate-400">
          {description}
        </p>
        <div className="mt-8 inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/5 px-4 py-1.5 text-xs font-medium text-slate-400">
          <span className="h-1.5 w-1.5 rounded-full bg-accent-violet" />
          Placeholder — coming in the next stage
        </div>
      </div>
    </div>
  );
}
