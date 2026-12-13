import { useApp } from "../context/AppContext.jsx";
import { Moon, Sun } from "lucide-react";

export default function Settings() {
  const { theme, toggleTheme } = useApp();
  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <div className="card animate-slide-up p-6">
        <h2 className="text-base font-semibold text-slate-900 dark:text-white">
          Appearance
        </h2>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Switch between the light workspace and the deep-navy operations theme.
        </p>
        <button
          onClick={toggleTheme}
          className="mt-4 inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-4 py-2 text-sm font-semibold text-slate-700 transition-all hover:scale-[1.02] hover:bg-slate-50 dark:border-slate-600 dark:bg-slate-800 dark:text-slate-200"
        >
          {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          Switch to {theme === "dark" ? "light" : "dark"} theme
        </button>
      </div>

      <div className="card animate-slide-up p-6" style={{ animationDelay: "80ms" }}>
        <h2 className="text-base font-semibold text-slate-900 dark:text-white">
          Backend integration
        </h2>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          The service layer is prepared for FastAPI REST APIs and WebSocket live
          updates. No credentials or API keys are stored in the frontend.
        </p>
      </div>
    </div>
  );
}
