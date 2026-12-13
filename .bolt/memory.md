# Project memory

## Product intent & audience

- Project: **Agent Control Tower** — enterprise SaaS dashboard for monitoring and controlling multi-agent systems.
- Development is staged: Stage 1 = layout/placeholder pages only; functionality comes later.
- User works in an approval-first workflow: no commits or pushes without explicit approval.

## Brand personality & voice

- Professional, modern enterprise SaaS tone; developer/ops-facing tooling aesthetic.

## Visual design & UX direction

- Dark navy background; blue and violet accent colors; clean modern UI with subtle glassmorphism and smooth animations.
- Layout: fixed left sidebar (ACT logo, 8 nav links: Dashboard, Agent Monitoring, Task Tracking, Workflow, Logs & Activities, Failure Analysis, Cost Analytics, Human Control) + top navbar (page title, search, notification bell, profile chip) + responsive main content area.
- Implemented details: gradient radio-tower logo icon, active-link blue-to-violet gradient highlight, "All systems operational" status pill in sidebar, sidebar slides over dimmed backdrop on mobile, fade/slide page transitions, styled placeholder cards on all 8 pages.
- Known gap: navbar title is hardcoded to "Dashboard"; should follow the active page.

## Decisions, constraints & rationale

- Approved stack: React + Vite, Tailwind CSS, Lucide React icons. Production build verified passing.
- Branch constraints from user: work only on the existing GitHub "frontend branch"; never create branches, modify main/backend/ai-agents/integration-testing, or commit/push without approval.
- Workspace reality: the workspace is **not a git repository** — no Git history, no branch to verify or connect. All work stays local/uncommitted; remote branches cannot be affected from here. Flagged honestly to user each time branch verification is requested.
- No approval yet to commit/push or to wire functionality — Stage 1 was file creation only, per user instruction.
- Keep secrets out of committed files (`.gitignore` excludes `.env`).

## Open questions & assumptions

- Will the user connect/sync the actual frontend branch (re-import with Git history), or continue building locally for now?
- Confirm preview visuals on user's side (assistant can't visually inspect the UI).
- Proposed next steps awaiting approval: wire navbar title to active page; begin Stage 2 (real dashboard content).