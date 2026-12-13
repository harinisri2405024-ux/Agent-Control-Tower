// Illustrative demo data only — will be replaced by FastAPI/WebSocket feeds later.

export const fleetSummary = {
  total: 10,
  running: 4,
  completed: 3,
  failed: 1,
  queued: 2,
};

export const agentNames = [
  "Requirement Analysis",
  "Project Planning",
  "Architecture Design",
  "UI/UX Design",
  "Coding",
  "Code Review",
  "Testing",
  "Security",
  "Deployment",
  "Monitoring & Maintenance",
];

export const agents = [
  {
    id: "agent-01",
    name: "Requirement Analysis",
    status: "running",
    task: "Parsing PRD-118 user stories",
    executionTime: "00:14:32",
    lastHeartbeat: "2s ago",
    successRate: 98.2,
    tasksCompleted: 142,
  },
  {
    id: "agent-02",
    name: "Project Planning",
    status: "running",
    task: "Generating sprint plan v3",
    executionTime: "00:08:05",
    lastHeartbeat: "1s ago",
    successRate: 96.7,
    tasksCompleted: 98,
  },
  {
    id: "agent-03",
    name: "Architecture Design",
    status: "running",
    task: "Drafting service boundary diagram",
    executionTime: "00:21:47",
    lastHeartbeat: "3s ago",
    successRate: 94.1,
    tasksCompleted: 76,
  },
  {
    id: "agent-04",
    name: "UI/UX Design",
    status: "completed",
    task: "Dashboard wireframe set delivered",
    executionTime: "01:02:11",
    lastHeartbeat: "12m ago",
    successRate: 97.5,
    tasksCompleted: 134,
  },
  {
    id: "agent-05",
    name: "Coding",
    status: "running",
    task: "Implementing auth module endpoints",
    executionTime: "00:37:19",
    lastHeartbeat: "1s ago",
    successRate: 92.8,
    tasksCompleted: 221,
  },
  {
    id: "agent-06",
    name: "Code Review",
    status: "failed",
    task: "Review batch #47 — lint timeout",
    executionTime: "00:03:58",
    lastHeartbeat: "6m ago",
    successRate: 89.4,
    tasksCompleted: 187,
  },
  {
    id: "agent-07",
    name: "Testing",
    status: "completed",
    task: "Regression suite run 88 passed",
    executionTime: "00:45:26",
    lastHeartbeat: "25m ago",
    successRate: 95.3,
    tasksCompleted: 164,
  },
  {
    id: "agent-08",
    name: "Security",
    status: "queued",
    task: "Awaiting dependency scan slot",
    executionTime: "—",
    lastHeartbeat: "31m ago",
    successRate: 99.0,
    tasksCompleted: 73,
  },
  {
    id: "agent-09",
    name: "Deployment",
    status: "completed",
    task: "Staging release 2.4.0 shipped",
    executionTime: "00:18:44",
    lastHeartbeat: "48m ago",
    successRate: 98.8,
    tasksCompleted: 95,
  },
  {
    id: "agent-10",
    name: "Monitoring & Maintenance",
    status: "queued",
    task: "Awaiting production telemetry window",
    executionTime: "—",
    lastHeartbeat: "52m ago",
    successRate: 99.4,
    tasksCompleted: 58,
  },
];

export const executionOverview = [
  { time: "06:00", running: 2, completed: 1, failed: 0 },
  { time: "08:00", running: 3, completed: 2, failed: 0 },
  { time: "10:00", running: 5, completed: 4, failed: 1 },
  { time: "12:00", running: 4, completed: 7, failed: 1 },
  { time: "14:00", running: 6, completed: 9, failed: 2 },
  { time: "16:00", running: 5, completed: 12, failed: 2 },
  { time: "18:00", running: 4, completed: 15, failed: 3 },
  { time: "20:00", running: 4, completed: 18, failed: 3 },
];

export const workflowStages = [
  { name: "Intake & Triage", progress: 100, agents: 2 },
  { name: "Design & Architecture", progress: 72, agents: 3 },
  { name: "Build & Review", progress: 45, agents: 4 },
  { name: "QA & Security", progress: 18, agents: 3 },
  { name: "Release & Monitor", progress: 6, agents: 2 },
];

export const recentActivities = [
  { id: 1, agent: "Coding", action: "Committed auth module endpoints", time: "1m ago", status: "running" },
  { id: 2, agent: "Requirement Analysis", action: "Extracted 24 user stories from PRD-118", time: "4m ago", status: "running" },
  { id: 3, agent: "Deployment", action: "Staging release 2.4.0 shipped", time: "48m ago", status: "completed" },
  { id: 4, agent: "Code Review", action: "Review batch #47 failed — lint timeout", time: "6m ago", status: "failed" },
  { id: 5, agent: "Testing", action: "Regression suite run 88 passed", time: "25m ago", status: "completed" },
  { id: 6, agent: "Project Planning", action: "Sprint plan v3 draft generated", time: "8m ago", status: "running" },
];

export const systemHealth = [
  { label: "API Gateway", value: 99.98, status: "healthy" },
  { label: "Message Broker", value: 99.91, status: "healthy" },
  { label: "Agent Runtime", value: 98.6, status: "healthy" },
  { label: "Vector Store", value: 97.2, status: "degraded" },
];
