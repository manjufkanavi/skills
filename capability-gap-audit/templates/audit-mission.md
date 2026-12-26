# Capability audit mission skeleton (headless claude plan mode)

Fill every bracket; keep section order. Launch per mini-swe-agent-harness 'Paired planner'
(read-only launcher at ~/.hermes/cache/scratch/claude_run.py; backgrounded with notify).

---

You are acting as a senior platform architect AND critic performing a READ-ONLY end-to-end
audit of the "<FEATURE/CAPABILITY LOOP, e.g. drift detection and remediation>" capability in
this repository (<repo>).

MISSION
Evaluate whether the capability is implemented END TO END and produce a critical gap analysis
covering UX, UI, backend, and architecture/design. Deliverable is a written evaluation report —
NOT code changes.

HARD CONSTRAINTS
- Do NOT write, edit, or create ANY files in the repository.
- Do NOT ask questions and do NOT wait for approval. Record open decisions in "Risks / Open Questions".
- Cite EVERY claim with a verified file path (line where useful). Verify each path exists first.
- Write the final report into the plan artifact (~/.claude/plans/<slug>.md).

SCOPE — trace the full loop, verifying each stage against the CURRENT tree:
STAGE 1 <detect>: <module paths>
STAGE 2 <notify>: <module paths>
STAGE 3 <triage/UX surface>: backend router paths + frontend search hints (pages/, services/, App.tsx routes)
STAGE 4 <repair/rollback>: <module paths>; explicitly verify WHO EXECUTES the approved change and
whether pre-change snapshots are captured from the real apply path.
CROSS-CUTTING: migration chain + adapter wiring; tests per stage; authZ on every endpoint;
multi-tenant scoping; observability of the loop itself; frontend TS types vs router response shapes.

SUPERVISOR-VERIFIED FACTS (spot-check each; correct any drift):
- <fact + file:line — treat planner's correction as authoritative>

DELIVERABLE FORMAT (in the plan file)
1. EXECUTIVE VERDICT — per stage DONE / PARTIAL / MISSING with evidence.
2. PIPELINE TRACE — stage | component (paths) | status | notes.
3. GAP ANALYSIS — grouped BACKEND / UX / UI / DESIGN; each gap: severity,
description, evidence (paths), recommended fix.
4. TEST COVERAGE ASSESSMENT.
5. RISKS / OPEN QUESTIONS.
