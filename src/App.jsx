import { useState } from "react";
import Sidebar from "./components/Sidebar.jsx";
import TopNavbar from "./components/TopNavbar.jsx";
import ToastHost from "./components/ToastHost.jsx";
import AssistantChat from "./components/AssistantChat.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import AgentMonitoring from "./pages/AgentMonitoring.jsx";
import TaskTracking from "./pages/TaskTracking.jsx";
import Workflow from "./pages/Workflow.jsx";
import LogsActivities from "./pages/LogsActivities.jsx";
import FailureAnalysis from "./pages/FailureAnalysis.jsx";
import CostAnalytics from "./pages/CostAnalytics.jsx";
import HumanControl from "./pages/HumanControl.jsx";
import Settings from "./pages/Settings.jsx";
import { AppProvider } from "./context/AppContext.jsx";

const pages = {
  dashboard: Dashboard,
  monitoring: AgentMonitoring,
  tasks: TaskTracking,
  workflow: Workflow,
  logs: LogsActivities,
  failures: FailureAnalysis,
  costs: CostAnalytics,
  control: HumanControl,
  settings: Settings,
};

function Shell() {
  const [activePage, setActivePage] = useState("dashboard");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [assistantOpen, setAssistantOpen] = useState(false);

  const ActivePage = pages[activePage];

  return (
    <div className="flex h-screen overflow-hidden bg-[#F5F7FB] transition-colors duration-500 dark:bg-navy-950">
      <Sidebar
        activePage={activePage}
        onNavigate={setActivePage}
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />
      <div className="flex flex-1 flex-col overflow-hidden">
        <TopNavbar activePage={activePage} onMenuClick={() => setSidebarOpen(true)} />
        <main className="flex-1 overflow-y-auto p-4 md:p-8">
          <div key={activePage} className="animate-fade-in">
            <ActivePage onNavigate={setActivePage} />
          </div>
        </main>
      </div>
      <AssistantChat
        open={assistantOpen}
        onOpen={() => setAssistantOpen(true)}
        onClose={() => setAssistantOpen(false)}
      />
      <ToastHost />
    </div>
  );
}

export default function App() {
  return (
    <AppProvider>
      <Shell />
    </AppProvider>
  );
}
