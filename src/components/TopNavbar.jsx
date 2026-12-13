import { useState } from "react";
import {
  Bell,
  Menu,
  Moon,
  Search,
  Sun,
  ChevronDown,
  Check,
  Sparkles,
  X,
} from "lucide-react";
import { useApp } from "../context/AppContext.jsx";
import { projects } from "../data/demoData.js";
import { navItems } from "./navItems.js";

const notifications = [
  { id: 1, title: "Coding Agent failed", detail: "API Integration Failed — 4 agents affected", tone: "bg-rose-500", time: "6m ago" },
  { id: 2, title: "AI recovery suggestion ready", detail: "5-step recovery plan generated", tone: "bg-accent-violet", time: "5m ago" },
  { id: 3, title: "Deployment approval pending", detail: "Staging release 2.4.0 awaits sign-off", tone: "bg-amber-500", time: "48m ago" },
];

export default function TopNavbar({ activePage, onMenuClick }) {
  const { theme, toggleTheme, projectId, setProjectId, pushToast } = useApp();
  const [selectorOpen, setSelectorOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const [query, setQuery] = useState("");

  const project = projects.find((p) => p.id === projectId) ?? projects[0];
  const pageTitle = navItems.find((item) => item.id === activePage)?.label ?? "";

  const active = query.trim().length > 0;
  const searchResults = active
    ? [
        { type: "Agent", label: "Coding — failed, API Integration Error" },
        { type: "Agent", label: "Requirement Analysis — running" },
        { type: "Project", label: `${project.name} — ${project.client}` },
        { type: "Task", label: "T-204 Payment connector — blocked" },
      ]
    : [];

  return (
    <header className="relative z-20 flex h-16 shrink-0 items-center gap-3 border-b border-slate-200/80 bg-white/80 px-4 backdrop-blur-xl dark:border-slate-700/60 dark:bg-slate-900/70 md:px-8">
      <button
        onClick={onMenuClick}
        className="rounded-md p-2 text-slate-500 hover:bg-slate-100 hover:text-slate-700 dark:text-slate-400 dark:hover:bg-white/10 dark:hover:text-white lg:hidden"
      >
        <Menu className="h-5 w-5" />
      </button>

      <div className="min-w-0">
        <h1 className="truncate text-base font-semibold text-slate-900 dark:text-white md:text-lg">
          {pageTitle}
        </h1>
        {activePage === "dashboard" && (
          <p className="hidden truncate text-xs text-slate-500 dark:text-slate-400 md:block">
            Monitor and manage your AI-powered software development workflows
          </p>
        )}
      </div>

      <div className="ml-auto flex items-center gap-2 md:gap-3">
        {/* Client Project Selector */}
        <div className="relative">
          <button
            onClick={() => {
              setSelectorOpen((v) => !v);
              setNotifOpen(false);
            }}
            className="flex items-center gap-2 rounded-lg border border-slate-200 bg-white py-1.5 pl-2 pr-2.5 transition-colors hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:hover:bg-slate-700"
          >
            <span
              className={`flex h-7 w-7 items-center justify-center rounded-md bg-gradient-to-br text-[10px] font-bold text-white ${project.color}`}
            >
              {project.code}
            </span>
            <span className="hidden text-left leading-tight md:block">
              <span className="block max-w-[140px] truncate text-xs font-medium text-slate-900 dark:text-white">
                {project.name}
              </span>
              <span className="block text-[10px] text-slate-500 dark:text-slate-400">
                {project.client}
              </span>
            </span>
            <ChevronDown className={`h-4 w-4 text-slate-400 transition-transform ${selectorOpen ? "rotate-180" : ""}`} />
          </button>

          {selectorOpen && (
            <>
              <div className="fixed inset-0 z-30" onClick={() => setSelectorOpen(false)} />
              <div className="card absolute right-0 z-40 mt-2 w-72 animate-slide-up p-2">
                <p className="px-2 py-1.5 text-xs font-semibold text-slate-500 dark:text-slate-400">
                  Client projects (demo)
                </p>
                {projects.map((p) => (
                  <button
                    key={p.id}
                    onClick={() => {
                      setProjectId(p.id);
                      setSelectorOpen(false);
                      if (p.id !== projectId) pushToast(`Switched to ${p.name} (demo data)`, "info");
                    }}
                    className="flex w-full items-center gap-3 rounded-lg px-2 py-2 text-left transition-colors hover:bg-slate-50 dark:hover:bg-white/5"
                  >
                    <span className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-md bg-gradient-to-br text-[10px] font-bold text-white ${p.color}`}>
                      {p.code}
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-sm font-medium text-slate-900 dark:text-white">
                        {p.name}
                      </span>
                      <span className="block text-xs text-slate-500 dark:text-slate-400">
                        {p.client}
                      </span>
                    </span>
                    {p.id === projectId && (
                      <Check className="h-4 w-4 shrink-0 text-brand-500" />
                    )}
                  </button>
                ))}
                <p className="border-t border-slate-100 px-2 pt-2 text-[10px] text-slate-400 dark:border-slate-700 dark:text-slate-500">
                  Demo projects — not connected to real customer systems.
                </p>
              </div>
            </>
          )}
        </div>

        {/* Global Search */}
        <div className="relative hidden sm:block">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setSearchOpen(true);
            }}
            onFocus={() => setSearchOpen(true)}
            placeholder="Search agents, tasks..."
            className="w-44 rounded-lg border border-slate-200 bg-white py-2 pl-9 pr-3 text-sm text-slate-700 placeholder-slate-400 outline-none transition-all focus:border-brand-400 focus:shadow-glow dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:placeholder-slate-500 md:w-56 md:focus:w-64"
          />
          {active && searchOpen && (
            <>
              <div className="fixed inset-0 z-30" onClick={() => setSearchOpen(false)} />
              <div className="card absolute left-0 z-40 mt-2 w-72 animate-slide-up p-2 md:w-80">
                {searchResults.map((r) => (
                  <div key={r.label} className="flex items-center gap-2 rounded-lg px-2 py-2 text-sm">
                    <span className="rounded bg-brand-50 px-1.5 py-0.5 text-[10px] font-semibold text-brand-700 dark:bg-brand-500/10 dark:text-brand-300">
                      {r.type}
                    </span>
                    <span className="truncate text-slate-700 dark:text-slate-300">{r.label}</span>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>

        {/* Theme toggle */}
        <button
          onClick={toggleTheme}
          title="Toggle light / dark theme"
          className="rounded-lg border border-slate-200 bg-white p-2 text-slate-500 transition-all hover:scale-105 hover:bg-slate-50 hover:text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700 dark:hover:text-white"
        >
          {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
        </button>

        {/* Notifications */}
        <div className="relative">
          <button
            onClick={() => {
              setNotifOpen((v) => !v);
              setSelectorOpen(false);
            }}
            className="relative rounded-lg border border-slate-200 bg-white p-2 text-slate-500 transition-colors hover:bg-slate-50 hover:text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700 dark:hover:text-white"
          >
            <Bell className="h-4 w-4" />
            <span className="absolute right-1.5 top-1.5 h-2 w-2 animate-pulse rounded-full bg-accent-violet ring-2 ring-white dark:ring-slate-900" />
          </button>

          {notifOpen && (
            <>
              <div className="fixed inset-0 z-30" onClick={() => setNotifOpen(false)} />
              <div className="card absolute right-0 z-40 mt-2 w-80 animate-slide-up p-2">
                <div className="flex items-center justify-between px-2 py-1.5">
                  <p className="text-xs font-semibold text-slate-500 dark:text-slate-400">
                    Notifications
                  </p>
                  <button onClick={() => setNotifOpen(false)} className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200">
                    <X className="h-4 w-4" />
                  </button>
                </div>
                {notifications.map((n) => (
                  <div key={n.id} className="flex items-start gap-2.5 rounded-lg px-2 py-2 transition-colors hover:bg-slate-50 dark:hover:bg-white/5">
                    <span className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${n.tone}`} />
                    <div className="min-w-0 flex-1">
                      <p className="text-sm font-medium text-slate-900 dark:text-white">{n.title}</p>
                      <p className="truncate text-xs text-slate-500 dark:text-slate-400">{n.detail}</p>
                      <p className="mt-0.5 text-[10px] text-slate-400 dark:text-slate-500">{n.time}</p>
                    </div>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>

        {/* Profile */}
        <button className="flex items-center gap-2.5 rounded-lg border border-slate-200 bg-white py-1.5 pl-1.5 pr-2.5 transition-colors hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:hover:bg-slate-700">
          <div className="flex h-7 w-7 items-center justify-center rounded-full bg-gradient-to-br from-brand-500 to-accent-violet text-xs font-semibold text-white">
            AC
          </div>
          <div className="hidden text-left leading-tight md:block">
            <span className="block text-xs font-medium text-slate-900 dark:text-white">
              Admin User
            </span>
            <span className="block text-[10px] text-slate-500 dark:text-slate-400">
              Administrator
            </span>
          </div>
        </button>
      </div>
    </header>
  );
}
