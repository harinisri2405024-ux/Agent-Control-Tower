import { useState } from "react";
import Sidebar from "./components/Sidebar.jsx";
import TopNavbar from "./components/TopNavbar.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import AgentMonitoring from "./pages/AgentMonitoring.jsx";
import TaskTracking from "./pages/TaskTracking.jsx";
import Workflow from "./pages/Workflow.jsx";
import LogsActivities from "./pages/LogsActivities.jsx";
import FailureAnalysis from "./pages/FailureAnalysis.jsx";
import CostAnalytics from "./pages/CostAnalytics.jsx";
import HumanControl from "./pages/HumanControl.jsx";

const pages = {
  dashboard: Dashboard,
  monitoring: AgentMonitoring,
  tasks: TaskTracking,
  workflow: Workflow,
  logs: LogsActivities,
  failures: FailureAnalysis,
  costs: CostAnalytics,
  control: HumanControl,
};

export default function App() {
  const [activePage, setActivePage] = useState("dashboard");
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const ActivePage = pages[activePage];

  return (
    <div className="flex h-screen overflow-hidden bg-navy-950">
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
            <ActivePage />
          </div>
        </main>
      </div>
    </div>
  );
}
