// Illustrative demo data only — will be replaced by FastAPI/WebSocket feeds later.

export const projects = [
  { id: "prj-1", name: "Atlas Retail Platform", client: "NovaRetail Inc.", color: "from-brand-500 to-accent-violet", code: "ATL" },
  { id: "prj-2", name: "Helios Banking Suite", client: "Helios Financial", color: "from-accent-blue to-brand-500", code: "HEL" },
  { id: "prj-3", name: "MediTrack Portal", client: "CarePoint Health", color: "from-emerald-500 to-accent-blue", code: "MED" },
];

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
    status: "failed",
    task: "API Integration Failed — payment connector",
    executionTime: "00:37:19",
    lastHeartbeat: "6m ago",
    successRate: 92.8,
    tasksCompleted: 221,
  },
  {
    id: "agent-06",
    name: "Code Review",
    status: "blocked",
    task: "Blocked — waiting on Coding output",
    executionTime: "—",
    lastHeartbeat: "6m ago",
    successRate: 89.4,
    tasksCompleted: 187,
  },
  {
    id: "agent-07",
    name: "Testing",
    status: "blocked",
    task: "Blocked — waiting on Coding output",
    executionTime: "—",
    lastHeartbeat: "6m ago",
    successRate: 95.3,
    tasksCompleted: 164,
  },
  {
    id: "agent-08",
    name: "Security",
    status: "blocked",
    task: "Waiting for code artifacts",
    executionTime: "—",
    lastHeartbeat: "6m ago",
    successRate: 99.0,
    tasksCompleted: 73,
  },
  {
    id: "agent-09",
    name: "Deployment",
    status: "blocked",
    task: "Blocked — upstream failure",
    executionTime: "—",
    lastHeartbeat: "6m ago",
    successRate: 98.8,
    tasksCompleted: 95,
  },
  {
    id: "agent-10",
    name: "Monitoring & Maintenance",
    status: "completed",
    task: "Staging telemetry sweep clean",
    executionTime: "00:18:44",
    lastHeartbeat: "48m ago",
    successRate: 99.4,
    tasksCompleted: 58,
  },
];

export const kpis = {
  totalProjects: { value: 3, trend: "+1", trendUp: true, delta: "12.5%", spark: [2, 2, 3, 3, 3, 3, 3] },
  activeWorkflows: { value: 2, trend: "live", trendUp: true, delta: "2 running", spark: [1, 2, 2, 3, 2, 2, 2] },
  totalAgents: { value: 10, trend: "4 active", trendUp: true, delta: "40%", spark: [6, 7, 8, 8, 9, 10, 10] },
  activeFailures: { value: 1, trend: "+1", trendUp: false, delta: "new", spark: [0, 0, 1, 0, 0, 0, 1] },
};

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

// Linear SDLC chain used by the dashboard workflow overview.
export const workflowChain = [
  { id: "a1", name: "Requirement Analysis", status: "completed" },
  { id: "a2", name: "Project Planning", status: "completed" },
  { id: "a3", name: "Architecture Design", status: "completed" },
  { id: "a4", name: "UI/UX Design", status: "completed" },
  { id: "a5", name: "Coding", status: "failed" },
  { id: "a6", name: "Code Review", status: "blocked" },
  { id: "a7", name: "Testing", status: "blocked" },
  { id: "a8", name: "Security", status: "blocked" },
  { id: "a9", name: "Deployment", status: "blocked" },
  { id: "a10", name: "Monitoring & Maintenance", status: "blocked" },
];

export const failureEvent = {
  agentId: "agent-05",
  agent: "Coding Agent",
  error: "API Integration Failed",
  detail: "Payment connector handshake returned HTTP 502 while generating service endpoints.",
  severity: "High",
  directImpact: "Code artifacts for the payment module were not produced.",
  indirectImpact: "Quality, security and release gates are stalled for this cycle.",
  affectedAgents: [
    { name: "Code Review", relation: "direct", status: "Blocked" },
    { name: "Testing", relation: "direct", status: "Blocked" },
    { name: "Security", relation: "direct", status: "Waiting for code" },
    { name: "Deployment", relation: "indirect", status: "Blocked" },
  ],
  affectedTasks: ["T-204 Payment connector", "T-205 Endpoint tests", "T-206 Release candidate"],
};

export const recoveryPlan = {
  summary:
    "Your Coding Agent encountered an API integration error. Four downstream agents are affected.",
  steps: [
    "Inspect the API integration error.",
    "Correct the generated code.",
    "Retry the Coding Agent.",
    "Validate the output.",
    "Resume dependent agents after successful completion.",
  ],
};

export const recentActivities = [
  { id: 1, agent: "Coding", action: "Coding Agent encountered an error", time: "6m ago", status: "failed", type: "Error" },
  { id: 2, agent: "Code Review", action: "Code Review blocked by upstream failure", time: "6m ago", status: "blocked", type: "Blocked" },
  { id: 3, agent: "System", action: "AI recovery suggestion generated", time: "5m ago", status: "info", type: "AI" },
  { id: 4, agent: "UI/UX Design", action: "Dashboard wireframe set completed", time: "12m ago", status: "completed", type: "Completion" },
  { id: 5, agent: "Coding", action: "Coding Agent started payment module", time: "37m ago", status: "running", type: "Start" },
  { id: 6, agent: "Architecture Design", action: "Service boundary diagram completed", time: "48m ago", status: "completed", type: "Completion" },
  { id: 7, agent: "Project Planning", action: "Sprint plan v3 started", time: "1h ago", status: "running", type: "Start" },
  { id: 8, agent: "Requirement Analysis", action: "PRD-118 analysis completed", time: "2h ago", status: "completed", type: "Completion" },
];

export const approvalQueue = [
  {
    id: "apr-1",
    title: "Coding Agent retry request",
    agent: "Coding",
    detail: "AI recommends retrying the failed Coding Agent after error inspection.",
    time: "5m ago",
  },
  {
    id: "apr-2",
    title: "Architecture output approval",
    agent: "Architecture Design",
    detail: "Service boundary diagram ready for managerial sign-off.",
    time: "22m ago",
  },
  {
    id: "apr-3",
    title: "Deployment approval",
    agent: "Deployment",
    detail: "Staging release 2.4.0 awaiting production promotion.",
    time: "48m ago",
  },
];

export const costSummary = {
  totalTokens: 1284000,
  estimatedCost: 38.52,
  highestAgent: "Coding",
  byAgent: [
    { name: "Coding", tokens: 420000, cost: 12.6, color: "#EF4444" },
    { name: "Testing", tokens: 215000, cost: 6.45, color: "#6366F1" },
    { name: "Architecture", tokens: 198000, cost: 5.94, color: "#0EA5E9" },
    { name: "Code Review", tokens: 176000, cost: 5.28, color: "#8B5CF6" },
    { name: "Planning", tokens: 143000, cost: 4.29, color: "#16A34A" },
    { name: "Other", tokens: 132000, cost: 3.96, color: "#94A3B8" },
  ],
  trend: [
    { day: "Mon", cost: 4.2 },
    { day: "Tue", cost: 5.1 },
    { day: "Wed", cost: 4.8 },
    { day: "Thu", cost: 6.3 },
    { day: "Fri", cost: 7.4 },
    { day: "Sat", cost: 5.2 },
    { day: "Sun", cost: 5.5 },
  ],
};

export const systemHealth = [
  { label: "API Gateway", value: 99.98, status: "healthy" },
  { label: "Message Broker", value: 99.91, status: "healthy" },
  { label: "Agent Runtime", value: 98.6, status: "healthy" },
  { label: "Vector Store", value: 97.2, status: "degraded" },
];

// Simulated NEXUS AI Assistant responses (no live LLM connected).
export const assistantResponses = {
  progress:
    "Current project progress is 62% overall. Intake, planning, architecture and design phases are complete (4 of 10 agents done). The Coding agent is blocked by an API integration failure, which is stalling the four downstream quality and release agents.",
  whyFailed:
    "The Coding Agent failed with an API integration error: the payment connector handshake returned HTTP 502 while generating service endpoints. This happened 6 minutes ago after 37 minutes of execution.",
  affected:
    "Four agents are affected: Code Review, Testing and Security are directly blocked waiting on code artifacts, and Deployment is indirectly blocked as the release gate cannot proceed.",
  resolve:
    "Recommended recovery: 1) inspect the API integration error, 2) correct the generated code, 3) retry the Coding Agent, 4) validate the output, 5) resume dependent agents. All steps require your approval before execution.",
  cost:
    "The Coding Agent has the highest AI cost this cycle: approximately $12.60 of the $38.52 total spend, driven by large code-generation context windows.",
  pause:
    "Pausing an agent halts its current task and queues all downstream dependents. In the current state, pausing Code Review would have no immediate effect since it is already blocked — but resuming the Coding Agent would unblock all four downstream agents.",
  default:
    "I'm a simulated assistant for this demo — no live LLM is connected yet. I can discuss project progress, agent failures, cross-agent impact, recovery steps and cost summaries. What would you like to know?",
};

export const assistantSuggestions = [
  "What is the current project progress?",
  "Why did an agent fail?",
  "Which agents are affected?",
  "How can I resolve this error?",
  "Which agent has the highest AI cost?",
  "What happens if I pause this agent?",
];
