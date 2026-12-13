// Service layer prepared for the future FastAPI backend. Today every call
// resolves with illustrative demo data; swap the bodies for real endpoints
// (axios + WebSocket) without touching the components.
import axios from "axios";
import {
  agents,
  approvalQueue,
  assistantResponses,
  costSummary,
  executionOverview,
  failureEvent,
  fleetSummary,
  kpis,
  projects,
  recentActivities,
  recoveryPlan,
  systemHealth,
  workflowChain,
  workflowStages,
} from "../data/demoData.js";

// Base URL is injected from the environment when the backend ships; no
// secrets are stored in frontend code.
const http = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api",
  timeout: 10000,
});

const delay = (ms) => new Promise((resolve) => window.setTimeout(resolve, ms));

export async function fetchProjects() {
  return projects;
}

export async function fetchKpis() {
  await delay(200);
  return kpis;
}

export async function fetchFleetSummary() {
  return fleetSummary;
}

export async function fetchAgents() {
  return agents;
}

export async function fetchExecutionOverview() {
  return executionOverview;
}

export async function fetchWorkflowStages() {
  return workflowStages;
}

export async function fetchWorkflowChain() {
  return workflowChain;
}

export async function fetchFailureEvent() {
  return failureEvent;
}

export async function fetchRecoveryPlan() {
  return recoveryPlan;
}

export async function fetchRecentActivities() {
  return recentActivities;
}

export async function fetchApprovalQueue() {
  return approvalQueue;
}

export async function fetchCostSummary() {
  return costSummary;
}

export async function fetchSystemHealth() {
  return systemHealth;
}

export async function askAssistant(question) {
  await delay(900 + Math.random() * 600);
  const q = question.toLowerCase();
  if (q.includes("progress")) return assistantResponses.progress;
  if (q.includes("why") || q.includes("fail")) return assistantResponses.whyFailed;
  if (q.includes("affect") || q.includes("impact")) return assistantResponses.affected;
  if (q.includes("resolve") || q.includes("fix") || q.includes("error")) return assistantResponses.resolve;
  if (q.includes("cost")) return assistantResponses.cost;
  if (q.includes("pause")) return assistantResponses.pause;
  return assistantResponses.default;
}

export async function submitApproval(decision) {
  await delay(600);
  return { ok: true, decision, simulated: true };
}
