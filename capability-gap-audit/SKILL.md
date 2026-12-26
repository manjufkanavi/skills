---
name: capability-gap-audit
description: Use when auditing whether a feature is end-to-end complete.
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [audit, architecture, gap-analysis, codebase-review, platform]
metadata:
  hermes:
    tags: [audit, architecture, gap-analysis, codebase-review, platform]
    related_skills: [mini-swe-agent-harness, security-audit]
---

# Capability Gap Audit — End-to-End Feature Completeness Review

## When to Use

The user asks to evaluate whether a capability is "implemented end to end", or to find gaps in UX/UI/backend/design for an existing feature loop (drift detection, deploy pipelines, approval flows). Read-only: the deliverable is an evaluation report, never code changes.

Evaluate whether a claimed capability (e.g. drift detection → alert → triage → remediate → rollback) is implemented END TO END in a codebase, and deliver a severity-rated gap list across backend, UX, UI, and design. Read-only: the deliverable is an evaluation report, never code changes.

## Method (in order)

1. **Decompose the loop into stages** from the product claim (detect → notify → triage → repair → rollback), then locate the owning module for each stage by symbol search before reading anything.
2. **Verify REACHABILITY, not existence.** A grep hit proves a symbol exists, not that the path is live. For every stage check: route registration (include_router/mount tables, app factory wiring), whether a scheduled task is actually registered in the beat schedule, WHO consumes each state transition (e.g. does an 'approved' row have a consumer that executes the apply?), and for async tasks whether the task's QUEUE is one a deployed worker actually subscribes to (`-Q` lists in compose/Ansible worker args vs the task's `task_routes` entry) — a beat-registered task routed to an unsubscribed default queue is silently dead, and this failure mode hides behind perfectly healthy-looking schedules.
3. **Find the real executor of the dangerous action.** Grep ALL call sites of the mutating verb (apply/destroy/deploy) and attribute each to its owning pipeline — an approval router plus an unrelated deploy-path apply is NOT a wired remediation loop; absence of the executor is the single most common hidden gap.
4. **Cross-check the frontend↔backend contract in BOTH directions:** backend endpoints with no UI/service consumer (orphaned capability the user cannot reach), and UI code calling endpoints that don't exist. Compare response shapes against frontend TypeScript types/services field-for-field.
5. **Cross-cutting checks** (each is a likely gap category): migration chain integrity AND adapter wiring (a table created in a migration but absent from the ORM/adapter `_define_tables` is invisible at runtime); per-stage test coverage; authZ floors applied to every endpoint in the loop; multi-tenant scoping of events/schedules/alerts; observability OF the system itself (metrics/dashboards for the drift loop, not just by it).
6. **Run it as a paired-planner job** (see mini-swe-agent-harness → 'Paired planner'): a self-contained read-only mission prompt for `claude -p --permission-mode plan`, with a deliverable contract embedded. While the planner runs, do YOUR OWN independent spot-checks of 3–5 load-bearing premises — the supervisor's corrections go into the final report even when the planner's narrative sounds complete.

## Deliverable format (frozen contract)

1. **Executive verdict** — one paragraph; per stage rate DONE / PARTIAL / MISSING, each backed by cited file paths.
2. **Pipeline trace table** — stage | component (file paths) | status | notes.
3. **Gap analysis** grouped BACKEND / UX / UI / DESIGN — each gap: severity (critical/high/medium/low), description, evidence (file paths), recommended fix.
4. **Test coverage assessment** — which stages have no tests.
5. **Risks / open questions** for the supervisor (headless planners cannot ask anything).

## Mission-prompt rules

- Hard constraints up front: do NOT write/edit any repo files; do NOT ask questions or wait for approval (record open decisions in the Risks section); cite every claim with a path VERIFIED to exist.
- Embed supervisor-verified facts as a SPOT-CHECK LIST, not gospel — tell the planner to verify each against the current tree and record corrections (stale line numbers and misattributed symbols are routine; planner corrections are authoritative over the brief).
- Pin the deliverable format verbatim in the mission so the plan file IS the report.
- Skeleton: `templates/audit-mission.md`.

## Handoff: audit → product design document

When the user asks to "design" or "build" features (not just "fix gaps"), the audit becomes Phase 1 of a design-document workflow. The deliverable is an implementation-ready design doc committed to the PRODUCT repo's `docs/` directory (not the skills repo).

### Workflow

1. **Gap audit first** (existing method above) — map what exists, what's partial, what's missing. Produce the current-state table (DONE / PARTIAL / MISSING per feature, with cited file paths).
2. **External research per feature area** — batched `web_search` rounds targeting industry-standard tooling/patterns (official docs preferred). Identify the canonical lifecycle, command equivalents, and testing/sandbox patterns for each tool or subsystem involved.
3. **Synthesize the design doc** with this structure:
   - Executive summary + current-state table
   - Architecture decisions (numbered, with rationale)
   - Per-feature: DB migrations (SQL), API endpoint contracts, UI wireframes (ASCII), per-tool implementation details
   - Phased deployment plan (week-by-week, with test gates per phase)
   - Risk register (risk → mitigation)
   - References (source paths + external URLs)
4. **Respect existing invariants** discovered during the audit — e.g., if the codebase has an `advisory_only` flag distinguishing proven evidence from predictions, the design must preserve that distinction; if tool election is human-made (not LLM-decided), the design must not introduce LLM-driven tool selection at deploy time.
5. **Deliver as `.md` + `.html`** (self-contained dark-theme HTML via `markdown` lib with `tables`+`fenced_code` extensions) committed to the product repo. Send the `.html` via Telegram `MEDIA:` line.
6. **Still create deep-research traceability artifacts** (pages.json, themes.json, index.json entry) if external research was substantial — they live in the skills repo per the deep-research skill's git flow.

### Pitfall: design ≠ audit

The audit identifies gaps; the DESIGN proposes solutions grounded in both the existing architecture AND external best practices. Never ship an audit report as the final deliverable when the user asked for a design — they are different documents with different audiences (auditor vs implementor).

## Handoff: architecture fitness review ("can the platform handle scenario X?")

When the user asks whether the architecture can handle a scenario that SPANS existing features (a mixed prompt needing two tool classes, a new workload type, a cross-cutting concern) and wants a detailed plan — not a gap list:

1. **Trace the scenario through the pipeline in code order** — entry payload/schema → each stage node → terminal state. At every stage ask: where does the scenario's data live, and what happens when it does NOT fit that stage's schema/prompt?
2. **Rank failure modes by occurrence order; the worst is SILENT.** When a stage's schema or prompt supports only one vocabulary, the unsupported half is typically dropped silently (green pipeline, wrong outcome) rather than erroring — verify where the dropped content actually lands (often smuggled into an unmanaged passthrough field the platform never sees again). Silent degradation is the headline finding, not a loud crash.
3. **Read the repo's own design docs BEFORE proposing anything** (docs/, platform/docs/, *.md beside the modules) — an existing design doc's "Key Architectural Decisions" section is a CONSTRAINT on the new proposal (e.g. no-LLM-in-deploy-path, advisory-vs-proven evidence ranking); a plan violating a locked decision gets rejected.
4. **Separate seams from gaps**: enumerate extension points that already exist (phase enums containing the needed stages, cross-module contracts like state-outputs→inventory bridges, schema columns that anticipate multi-source rows) vs what is missing (usually a PLANNER/decomposition layer — the unit-of-work granularity is the real blocker, not missing machinery). A verdict table `aspect | ✅/⚠️/❌ | evidence path` communicates "good bones, wrong granularity" instantly.
5. **Plan shape that landed well**: phased plan with per-phase dependency/effort/risk table, explicit NON-GOALS (deferred scope named so it isn't re-litigated), and a "decisions to lock in" list; call out which phases ship standalone value first (cheap fail-loud honesty and contract validators before big refactors).
6. Same verification discipline as the audit: every current-state claim cites a file path or symbol verified in THIS session; a design doc describing a feature is not proof it is wired (see Pitfalls).

## Handoff: audit → remediation campaign

When the user asks to "fix the gaps" after an audit, convert the report into a kanban board rather than starting ad-hoc work:

1. **Resolve the audit's open questions YOURSELF first** — encode each answer as a SUPERVISOR DECISIONS block that travels inside every affected card body. The executor reads only the card + plan file; a decision made only in chat dies there.
2. **One card per gap-cluster, assigned to the profile that owns the layer** (backend gaps → backend profile, UI gaps → frontend/UI profile, deploy/ops steps → devops, E2E proof → qa). Each card body carries: goal, scope with file paths from the audit, verification gates, and the mandatory plan→exec→verify→commit workflow note.
3. **Dependency-chain by code prerequisite, not narrative order**: executor cards block ops/demo cards; ops card blocks E2E-verification card. Create all cards from ONE script that captures each `t_` id (the `--parent` flag silently fails — link after creation), then freeze everything against the dispatcher before any supervised execution.
4. **Measure baselines on the clean tree before the first card** (test pass/failure-SET counts) so every executor's gate is "zero NEW failures," and write a resume RUNBOOK beside the campaign dir holding card ids, decisions, baselines, and the next action.
5. Ops/E2E cards must state verified environment facts inline (host, what is/isn't running, config knobs) so the worker never re-derives them — and must forbid direct edits to deployed files where Ansible/compose templates are the source of truth.
6. **Per-card plan mode doubles as a second audit pass.** Planners routinely surface material defects ADJACENT to the card's scope (stranded task queues, duplicate SQL constants, stale contract comments). Review each finding and decide explicitly: BUNDLE it into the exec prompt when the campaign's end-to-end goal depends on it (a one-line fix that unblocks the demo belongs in the card that owns the file), or DEFER it as a noted follow-up. Record the decision in the exec prompt's SUPERVISOR DECISIONS block so the executor doesn't re-litigate scope.

## Pitfalls

- Grepping the feature keyword floods results with docs/comments/fixtures — narrow to service/router/migration directories and to the MUTATING verbs before concluding anything is wired.
- A module's own docstring describing the full loop is a design document, not proof of implementation — the docstrings in well-documented repos deliberately describe future cards ('F7.9 routes DELIBERATELY ABSENT'); trust call graphs over prose.
- Frontend coverage/ directories contain stale generated copies of sources — exclude `coverage/`, `dist/`, `node_modules/` from every grep or you will cite deleted components.
- 'Endpoint exists + page exists' is not UI integration: confirm the page is routed (switch/route table) and actually imports the service functions you found.
- Do not rate a stage DONE because a worker task exists — DONE requires trigger (beat/manual) → executor → persistence → human-visible surface, all four verified.
- **Infra assets need the same reachability check as code:** a config file sitting in the repo (`alert_rules.yml.j2`, a dashboard JSON, a scrape config) proves nothing unless a provisioning task references it — grep the deploy tooling (Ansible roles/tasks, compose generators) for each asset's filename before crediting it as deployed; orphaned files that docs reference are routine, and the LIVE config may carry a dangling path plus a missing scrape job. Check both directions: assets nobody deploys, and live configs pointing at files nobody ships.
- **Deployed generated files are a third copy of the truth:** when compose/prometheus configs are TEMPLATED by the deploy tooling, the repo's hand-written equivalents and the on-host generated file can all disagree — cite the template as source of truth, verify the host's generated file only as evidence of what is ACTUALLY running, and never propose editing deployed files directly.
