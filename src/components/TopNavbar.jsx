import { Bell, Menu, Search } from "lucide-react";

const pageTitles = {
  dashboard: "Dashboard",
  monitoring: "Agent Monitoring",
  tasks: "Task Tracking",
  workflow: "Workflow",
  logs: "Logs & Activities",
  failures: "Failure Analysis",
  costs: "Cost Analytics",
  control: "Human Control",
};

export default function TopNavbar({ onMenuClick }) {
  return (
    <header className="flex h-16 shrink-0 items-center gap-4 border-b border-white/10 bg-navy-900/70 px-4 backdrop-blur-xl md:px-8">
      <button
        onClick={onMenuClick}
        className="rounded-md p-2 text-slate-400 hover:bg-white/10 hover:text-white lg:hidden"
      >
        <Menu className="h-5 w-5" />
      </button>

      <h1 className="text-base font-semibold text-white md:text-lg">
        {pageTitles.dashboard}
      </h1>

      <div className="ml-auto flex items-center gap-2 md:gap-3">
        <div className="relative hidden sm:block">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
          <input
            type="text"
            placeholder="Search agents, tasks..."
            className="w-44 rounded-lg border border-white/10 bg-white/5 py-2 pl-9 pr-3 text-sm text-slate-200 placeholder-slate-500 outline-none transition-all focus:w-56 focus:border-accent-blue/50 focus:bg-white/10 md:w-56 md:focus:w-64"
          />
        </div>

        <button className="relative rounded-lg border border-white/10 bg-white/5 p-2 text-slate-400 transition-colors hover:bg-white/10 hover:text-white">
          <Bell className="h-4 w-4" />
          <span className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-accent-violet ring-2 ring-navy-900" />
        </button>

        <button className="flex items-center gap-2.5 rounded-lg border border-white/10 bg-white/5 py-1.5 pl-1.5 pr-2.5 transition-colors hover:bg-white/10">
          <div className="flex h-7 w-7 items-center justify-center rounded-full bg-gradient-to-br from-accent-blue to-accent-violet text-xs font-semibold text-white">
            AC
          </div>
          <div className="hidden text-left leading-tight md:block">
            <span className="block text-xs font-medium text-white">
              Admin User
            </span>
            <span className="block text-[10px] text-slate-400">
              Operations Lead
            </span>
          </div>
        </button>
      </div>
    </header>
  );
}
