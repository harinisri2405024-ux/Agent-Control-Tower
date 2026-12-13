# Project memory

## Product intent & audience

- Project: **Agent Control Tower** — enterprise SaaS dashboard for monitoring and controlling multi-agent systems; developer/ops-facing.
- Staged development: Stage 1 (layout/placeholder pages) done; Stage 2 partially done — Main Dashboard and Agent Monitoring modules implemented with illustrative demo data; remaining six modules deferred until explicit approval.
- 10-agent pipeline defined: Requirement Analysis, Project Planning, Architecture Design, UI/UX Design, Coding, Code Review, Testing, Security, Deployment, Monitoring & Maintenance.
- Demo data is clearly labeled as such throughout; architecture kept ready for future FastAPI + WebSocket integration.

## Brand personality & voice

- Professional, premium enterprise SaaS tone; clean and trustworthy, ops-tooling aesthetic.

## Visual design & UX direction

- Theme was switched from dark navy to **white/light-blue enterprise look**: white cards with light-blue borders, blue + violet accents, soft shadows.
- Sidebar structure preserved (ACT gradient radio-tower logo, 8 nav links, "All systems operational" pill, mobile slide-over with backdrop) and navbar (search, bell, profile chip) — restyled, not redesigned.
- Dashboard (Module 1): 4 stat cards with animated counters (Total 10 / Running 4 / Completed 3 / Failed 1), Recharts interactive area chart with staggered animations, workflow progress bars, recent-activity feed, system-health uptime meters.
- Agent Monitoring (Module 2): agent cards (name, status, current task, execution time, last heartbeat), pulsing glow on running agents, hover lift, status filter chips with counts, search, slide-in detail panel with success-rate meter.
- Reusable component pattern established; page transitions fade/slide; navbar title now wired to active page (previous gap fixed).

## Decisions, constraints & rationale

- Stack: React + Vite, Tailwind CSS, Recharts, Lucide React. Production build verified passing.
- User constraints: work only on the existing GitHub "frontend branch"; never create branches, touch main/backend/AI-agent/integration-testing files, or commit/push without approval.
- Workspace is **not a git repo** — no history, no branch to connect; all work stays local/uncommitted and remote branches can't be affected from here. Flagged honestly on each branch-verification request; secrets kept out of committed files (`.gitignore` excludes `.env`).
- User explicitly forbade: implementing the other six modules, removing nav items, wholesale redesign, backend changes, committing/publishing.
- Known note: Recharts bundle size triggers a Vite chunk warning — harmless now, code-splitting candidate later.

## Open questions & assumptions

- Will the user connect/sync the actual frontend branch (re-import with Git history), or keep building locally?
- Preview visuals need user confirmation (assistant can't inspect the UI); confirm theme switch and both modules look right on their side.
- Awaiting approval for next steps: remaining six modules, or FastAPI/WebSocket wiring.