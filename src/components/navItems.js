import {
  LayoutDashboard,
  Bot,
  ListChecks,
  Workflow as WorkflowIcon,
  ScrollText,
  AlertTriangle,
  DollarSign,
  Users,
} from "lucide-react";

export const navItems = [
  { id: "dashboard", label: "Main Dashboard", icon: LayoutDashboard },
  { id: "monitoring", label: "Agent Monitoring", icon: Bot },
  { id: "tasks", label: "Task Tracking", icon: ListChecks },
  { id: "workflow", label: "Workflow Visualization", icon: WorkflowIcon },
  { id: "logs", label: "Logs & Activities", icon: ScrollText },
  { id: "failures", label: "Failure Analysis", icon: AlertTriangle },
  { id: "costs", label: "Cost Monitoring", icon: DollarSign },
  { id: "control", label: "Human Control", icon: Users },
];
