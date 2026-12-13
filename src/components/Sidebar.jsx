import {
  LayoutDashboard,
  Bot,
  ListChecks,
  Workflow as WorkflowIcon,
  ScrollText,
  AlertTriangle,
  DollarSign,
  Users,
  X,
  Radio,
  Settings,
} from "lucide-react";
import { navItems } from "./navItems.js";

export default function Sidebar({ activePage, onNavigate, isOpen, onClose }) {
  return (
    <>
      {isOpen && (
        <div
          className="fixed inset-0 z-30 bg-slate-900/50 backdrop-blur-sm lg:hidden"
          onClick={onClose}
        />
      )}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col bg-navy-900 text-slate-300 shadow-2xl transition-transform duration-300 lg:static lg:translate-x-0 ${
          isOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex h-16 items-center justify-between border-b border-white/10 px-5">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 animate-logo-glow items-center justify-center rounded-lg bg-gradient-to-br from-brand-500 to-accent-violet">
              <Radio className="h-5 w-5 text-white" />
            </div>
            <div className="leading-tight">
              <span className="block text-sm font-bold tracking-wide text-white">
                NEXUS
              </span>
              <span className="block text-[11px] font-medium text-slate-400">
                AI Agent Control Tower
              </span>
            </div>
          </div>
          <button
            onClick={onClose}
            className="rounded-md p-1 text-slate-400 hover:bg-white/10 hover:text-white lg:hidden"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = activePage === item.id;
            return (
              <button
                key={item.id}
                onClick={() => {
                  onNavigate(item.id);
                  onClose();
                }}
                className={`group relative flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-all duration-200 ${
                  isActive
                    ? "bg-gradient-to-r from-brand-600/90 to-brand-500/60 text-white shadow-glow"
                    : "text-slate-400 hover:bg-white/5 hover:text-white"
                }`}
              >
                {isActive && (
                  <span className="absolute left-0 top-1/2 h-6 w-1 -translate-y-1/2 rounded-r-full bg-gradient-to-b from-brand-400 to-accent-violet shadow-glow" />
                )}
                <Icon
                  className={`h-[18px] w-[18px] transition-transform duration-200 group-hover:scale-110 ${
                    isActive ? "text-white" : "text-slate-500 group-hover:text-brand-300"
                  }`}
                />
                <span className="truncate">{item.label}</span>
                {isActive && (
                  <span className="ml-auto h-1.5 w-1.5 rounded-full bg-accent-violet shadow-[0_0_8px_rgba(139,92,246,0.9)]" />
                )}
              </button>
            );
          })}

          <div className="pt-3">
            <div className="h-px bg-white/10" />
            <button
              onClick={() => {
                onNavigate("settings");
                onClose();
              }}
              className={`group mt-3 flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-all duration-200 ${
                activePage === "settings"
                  ? "bg-white/10 text-white"
                  : "text-slate-500 hover:bg-white/5 hover:text-white"
              }`}
            >
              <Settings className="h-[18px] w-[18px] text-slate-500 group-hover:text-slate-300" />
              Settings
            </button>
          </div>
        </nav>

        <div className="border-t border-white/10 p-4">
          <div className="flex items-center gap-2 rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-3 py-2.5">
            <span className="relative flex h-2 w-2">
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-75" />
              <span className="relative inline-flex h-2 w-2 rounded-full bg-emerald-500" />
            </span>
            <span className="text-xs font-medium text-emerald-300">
              All systems operational
            </span>
          </div>
        </div>
      </aside>
    </>
  );
}
