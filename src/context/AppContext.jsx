import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { projects } from "../data/demoData.js";

const AppContext = createContext(null);

export function AppProvider({ children }) {
  const [theme, setTheme] = useState(() => {
    if (typeof window === "undefined") return "light";
    const saved = localStorage.getItem("nexus-theme");
    if (saved === "light" || saved === "dark") return saved;
    return window.matchMedia("(prefers-color-scheme: dark)").matches
      ? "dark"
      : "light";
  });

  const [projectId, setProjectId] = useState(projects[0].id);

  const [toasts, setToasts] = useState([]);

  useEffect(() => {
    const root = document.documentElement;
    root.classList.add(theme === "dark" ? "dark" : "light");
    root.classList.remove(theme === "dark" ? "light" : "dark");
    root.style.colorScheme = theme;
    localStorage.setItem("nexus-theme", theme);
  }, [theme]);

  const toggleTheme = useCallback(() => {
    setTheme((t) => (t === "dark" ? "light" : "dark"));
  }, []);

  const pushToast = useCallback((message, type = "info") => {
    const id = Date.now() + Math.random();
    setToasts((prev) => [...prev, { id, message, type }]);
    window.setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 4000);
  }, []);

  const dismissToast = useCallback((id) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const project = projects.find((p) => p.id === projectId) ?? projects[0];

  return (
    <AppContext.Provider
      value={{
        theme,
        toggleTheme,
        projectId,
        setProjectId,
        project,
        toasts,
        pushToast,
        dismissToast,
      }}
    >
      {children}
    </AppContext.Provider>
  );
}

export function useApp() {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error("useApp must be used within AppProvider");
  return ctx;
}
