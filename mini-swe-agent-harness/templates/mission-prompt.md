# Planner mission template (claude -p --permission-mode plan)

Fill every bracket; delete nothing else. Launch from the repo root, backgrounded with notify-on-complete, stdout/stderr to files in a directory created beforehand.

---

You are producing a READ-ONLY implementation plan for <change-class: surgical frontend change / backend migration / cleanup> in the <project> repository.

REPOSITORY ROOT: <absolute path> (branch <branch>)
<one line: stack + app layout, e.g. "Frontend: platform/frontend (React 18 + TS + Vite + vitest + zustand). Backend: platform/backend (FastAPI + SQLAlchemy).">

TASK (kanban card <ID>, priority <P?>): <one-sentence goal>. <Scope boundary, e.g. "FRONTEND ONLY. No backend changes." or "Removal only; NO replacement features.">

SUPERVISOR-VERIFIED FACTS (spot-check each by reading the files; correct any drift you find):
- <file>:<line-ish region>: <fact — payload shape, contract, dead-code finding, "backend X needed" or "NO backend change needed" with the evidence>
- <keep listing every anchor you verified; planners reliably find stale line numbers and symbols in different files — their corrections win>

REQUIRED OUTCOME:
1. <numbered behavior-level outcomes, not implementation details>
2. ...

HARD CONSTRAINTS:
- <scope limits: files/areas untouchable, no UI expansion, defaults preserved, etc.>
- Baselines: vitest <N passed / M failed (sole allowed failure: <test file + name>)>; tsc/lint <N pre-existing errors, gate = zero NEW signatures>. Compare failure SETS, never absolute counts.
- <environment rules, e.g. export PATH=/opt/homebrew/bin:$PATH before npx>
- <sequencing notes if earlier cards may have landed: "read CURRENT file states; do not assume historical descriptions">

DELIVERABLE — your plan file must contain:
1. Per-file edit list with exact regions and resulting code (show code wherever non-obvious).
2. Test additions/updates with actual test code, following the repo's existing mocking style (read neighboring tests first).
3. Verification commands with cwd (targeted suites first, then full suite, then checker diff, then grep gates).
4. Risks/open questions section — record EVERY open decision here with your recommendation; you cannot ask anyone (AskUserQuestion/ExitPlanMode die in -p runs) and the supervisor decides from this section.
Every path you cite MUST be verified by reading it. Do NOT write or modify ANY repository files — the plan artifact is your only output.
