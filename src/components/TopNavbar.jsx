import { Bell, Menu, Search } from "lucide-react";
import { navItems } from "./Sidebar.jsx";

export default function TopNavbar({ activePage, onMenuClick }) {
  const title = navItems.find((item) => item.id === activePage)?.label ?? "";

  return (
    <header className="flex h-16 shrink-0 items-center gap-4 border-b border-brand-200/70 bg-white/80 px-4 backdrop-blur-xl md:px-8">
      <button
        onClick={onMenuClick}
        className="rounded-md p-2 text-slate-500 hover:bg-brand-50 hover:text-slate-700 lg:hidden"
      >
        <Menu className="h-5 w-5" />
      </button>

      <h1 className="text-base font-semibold text-slate-900 md:text-lg">
        {title}
      </h1>

      <div className="ml-auto flex items-center gap-2 md:gap-3">
        <div className="relative hidden sm:block">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            placeholder="Search agents, tasks..."
            className="w-44 rounded-lg border border-brand-200 bg-white py-2 pl-9 pr-3 text-sm text-slate-700 placeholder-slate-400 outline-none transition-all focus:border-brand-400 focus:shadow-glow md:w-56 md:focus:w-64"
          />
        </div>

        <button className="relative rounded-lg border border-brand-200 bg-white p-2 text-slate-500 transition-colors hover:bg-brand-50 hover:text-slate-700">
          <Bell className="h-4 w-4" />
          <span className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-accent-violet ring-2 ring-white" />
        </button>

        <button className="flex items-center gap-2.5 rounded-lg border border-brand-200 bg-white py-1.5 pl-1.5 pr-2.5 transition-colors hover:bg-brand-50">
          <div className="flex h-7 w-7 items-center justify-center rounded-full bg-gradient-to-br from-accent-blue to-accent-violet text-xs font-semibold text-white">
            AC
          </div>
          <div className="hidden text-left leading-tight md:block">
            <span className="block text-xs font-medium text-slate-900">
              Admin User
            </span>
            <span className="block text-[10px] text-slate-500">
              Operations Lead
            </span>
          </div>
        </button>
      </div>
    </header>
  );
}
