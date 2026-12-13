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
} from "lucide-react";

const navItems = [
  { id: "dashboard", label: "Dashboard", icon: LayoutDashboard },
  { id: "monitoring", label: "Agent Monitoring", icon: Bot },
  { id: "tasks", label: "Task Tracking", icon: ListChecks },
  { id: "workflow", label: "Workflow", icon: WorkflowIcon },
  { id: "logs", label: "Logs & Activities", icon: ScrollText },
  { id: "failures", label: "Failure Analysis", icon: AlertTriangle },
  { id: "costs", label: "Cost Analytics", icon: DollarSign },
  { id: "control", label: "Human Control", icon: Users },
];

export default function Sidebar({ activePage, onNavigate, isOpen, onClose }) {
  return (
    <>
      {isOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/60 backdrop-blur-sm lg:hidden"
          onClick={onClose}
        />
      )}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-white/10 bg-navy-900/95 backdrop-blur-xl transition-transform duration-300 lg:static lg:translate-x-0 ${
          isOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex h-16 items-center justify-between border-b border-white/10 px-5">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-gradient-to-br from-accent-blue to-accent-violet shadow-lg shadow-accent-blue/20">
              <Radio className="h-5 w-5 text-white" />
            </div>
            <div className="leading-tight">
              <span className="block text-sm font-semibold text-white">
                Agent Control
              </span>
              <span className="block text-xs font-medium text-slate-400">
                Tower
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
                className={`group flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-all duration-200 ${
                  isActive
                    ? "bg-gradient-to-r from-accent-blue/20 to-accent-violet/20 text-white shadow-sm border border-white/10"
                    : "text-slate-400 hover:bg-white/5 hover:text-slate-200 border border-transparent"
                }`}
              >
                <Icon
                  className={`h-[18px] w-[18px] transition-colors ${
                    isActive
                      ? "text-accent-blue"
                      : "text-slate-500 group-hover:text-slate-300"
                  }`}
                />
                {item.label}
                {isActive && (
                  <span className="ml-auto h-1.5 w-1.5 rounded-full bg-accent-violet" />
                )}
              </button>
            );
          })}
        </nav>

        <div className="border-t border-white/10 p-4">
          <div className="glass rounded-lg p-3">
            <div className="flex items-center gap-2">
              <span className="relative flex h-2 w-2">
                <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-75" />
                <span className="relative inline-flex h-2 w-2 rounded-full bg-emerald-400" />
              </span>
              <span className="text-xs font-medium text-slate-300">
                All systems operational
              </span>
            </div>
          </div>
        </div>
      </aside>
    </>
  );
}
