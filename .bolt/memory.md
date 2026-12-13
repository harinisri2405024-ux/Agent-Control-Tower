# Project memory

## Product intent & audience

- Project: **NEXUS** (formerly "Agent Control Tower") — enterprise AI operations centre for monitoring/controlling a multi-agent SDLC pipeline; developer/ops-facing, built for a national-level hackathon demo.
- 10-agent pipeline: Requirement Analysis → Planning → Architecture → UI/UX → Coding → Code Review → Testing → Security → Deployment → Monitoring & Maintenance.
- 8 sidebar modules; Main Dashboard and Agent Monitoring are implemented. Six full modules (Task Tracking, Workflow Visualization, Logs & Activities, Failure Analysis, Cost Monitoring, Human Control) are deferred — dashboard may contain compact summaries only.
- All data is illustrative demo data labeled "DEMO DATA – Not connected to live agents"; AI chat and recovery suggestions explicitly simulated (no real LLM claimed); architecture prepared for future FastAPI + PostgreSQL + WebSocket integration via a separate service layer (Axios).

## Brand personality & voice

- Premium, intelligent, trustworthy enterprise AI-ops tone; communicates automation, real-time monitoring, human-controlled decision making. "NEXUS AI Assistant" is the assistant persona.

## Visual design & UX direction

- Full light/dark theme toggle, persisted in localStorage, smooth transitions; charts/tooltips/modals must stay readable in both themes.
- Dark theme: deep navy background, dark glass cards, indigo/electric-blue glow accents. Light theme: light-blue background, white cards, dark navy text, blue/violet accents, subtle shadows.
- Dark-navy NEXUS sidebar with glowing logo; all 8 modules + Settings item preserved. Header has project selector (3 demo projects), live search, notifications dropdown with pulsing badge, theme toggle.
- Main Dashboard sections: KPI cards with count-up + sparklines; agent status strip (10/4/3/1); failure impact card with pulsing affected-agent chips; sequential 5-step AI recovery panel; 10-agent execution overview with slide-in detail panel; React Flow SDLC workflow (animated edges, red failure path, click-to-trace downstream highlight); activity timeline (progressive line, sliding events); approvals panel (confirm modals + toasts); cost & token widget (cost-by-agent bars, trend chart, highest-cost agent).
- Floating NEXUS AI Assistant: gradient circular button with pulsing aura → glassmorphism chat panel with typing indicator, suggested-question chips, simulated responses.
- Patterns: reusable components, animated entrances (Framer Motion), status glows, hover lift; "Ask AI" and "Request Approval" buttons on recovery suggestions; no dead buttons — simulated responses shown where backend absent.

## Decisions, constraints & rationale

- Stack: React + Vite, Tailwind CSS, Recharts, Lucide React, Axios, React Flow; Framer Motion added for animations. Production build passes.
- Human-in-the-loop rule: recovery actions never auto-execute; approvals/pauses/resumes are simulated and require human confirmation; never claim real agent operations occurred.
- User constraints: no branches, no commits/push/merge without explicit approval, no backend/AI-agent code changes, no removing nav items or wholesale redesigns, don't damage existing components.
- Workspace is not a git repo — all work stays local/uncommitted; flagged honestly when branch verification requested. `.gitignore` excludes `.env`; no secrets in frontend code.
- Known: Recharts/React Flow large-bundle Vite warning — harmless, code-splitting candidate later.

## Open questions & assumptions

- Preview visuals can't be inspected by assistant — user must confirm dashboard sections, NEXUS sidebar, theme toggle, and Agent Monitoring dark-mode restyle look right.
- Will the user connect/sync the actual frontend branch, or keep building locally?
- Awaiting approval for next stage: the six remaining full modules, or FastAPI/WebSocket backend wiring.