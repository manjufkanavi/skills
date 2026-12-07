# Phase-Based Platform Transformation Pattern

Use this pattern when users request systematic platform completion through phased execution (e.g., "complete phase 0", "proceed with phase 1", "finish all phases").

## When to Use

This pattern applies to **large-scale platform transformations** where:
1. Multiple phases of work exist (foundation → core logic → validation → frontend → testing → production)
2. User wants visible progress tracking via kanban board
3. Each phase builds on previous phases
4. Verification gates must pass before advancing
5. User expects periodic checkpoints and approval gates

Distinct from infrastructure planning (focuses on VM/services) — this is about **software feature development lifecycle**.

## Core Principle: Progressive Disclosure

Balance three competing needs:
- **Autonomy** — Doing substantive work without constant interruption
- **Transparency** — Showing stakeholders what's been done and what's coming
- **Control** — Giving users decision points to redirect course

Progressive disclosure achieves all three by making the full roadmap visible upfront while executing incrementally with approval gates.

## Step-by-Step Procedure

### Step 1: Create Comprehensive Kanban Board Upfront

Create ALL tasks for ALL phases in one batch:

```bash
# Phase 0: Foundation Fixes
hermes kanban create "0.1 Fix circular dependency" --assignee architect --priority 1
hermes kanban create "0.2 Remove global singletons" --assignee architect --priority 1

# Phase 1: Core Business Logic
hermes kanban create "1.1 Implement LLM connectors" --assignee backend --priority 1
hermes kanban create "1.2 Build Terraform generator" --assignee backend --priority 1
hermes kanban create "1.3 Implement container generator" --assignee backend --priority 1

# Phase 2: Validation & Security
hermes kanban create "2.1 Integrate validation tools" --assignee backend --priority 2
hermes kanban create "2.2 Implement secret detection" --assignee security --priority 2

# ... continue for all phases
```

**Why upfront?** Users lose confidence when they can't see the full journey. Having all phases visible immediately shows the complete roadmap and helps prioritize discussions.

### Step 2: Execute Sequentially by Phase

Complete **all tasks in Phase N** before touching Phase N+1:

```bash
# Work on Phase 0 tasks only
# ... implement fixes ...

# Verify each task individually
hermes kanban complete t_0eb84dfc --summary "Fixed circular dependency. Compile passes."
hermes kanban complete t_9ac319f1 --summary "Removed global singletons. DI helpers added."

# ONLY AFTER both Phase 0 tasks are done, consider Phase 1
```

**Never skip ahead.** Downstream phases depend on upstream foundations. Building Phase 1 on broken Phase 0 architecture creates technical debt.

### Step 3: Atomic Commits Per Task

One task = one focused commit:

```bash
# After completing task 0.1
git add backend/main.py backend/app_factory.py
git commit -m "refactor(architecture): resolve circular dependency in main.py"

# Immediately mark kanban task done
hermes kanban complete t_0eb84dfc --summary "Resolved circular import chain. Verified compilation."
```

**Why atomic?** Creates auditable trail where every code change maps to exactly one kanban card. Enables precise rollback if needed.

### Step 4: Provide Phase Completion Reports

After completing each phase, generate structured summary:

```markdown
## PHASE X COMPLETION SUMMARY

### Tasks Completed: N/N
- ✅ Task X.1: [brief description]
- ✅ Task X.2: [brief description]

### Code Statistics
- Lines added: +XXX
- Files created: Y
- Git commit: abc1234

### Board Progress
Overall: XX% complete (M/N tasks)
Phase X: ██████████ 100% ← JUST COMPLETED
Phase Y: ░░░░░░░░░░   0% (next)

### Next Available Phase
Phase Y: [description]
- Task Y.1: ...
- Task Y.2: ...

🚀 Ready to proceed upon your approval!
```

**Why reports?** Builds trust through transparency. Users see concrete achievements, not vague assurances.

### Step 5: Wait for User Approval Before Advancing

Even if technically ready, PAUSE and ask:

> "Phase X is complete with all verification gates passed. Ready to proceed to Phase Y?"

Do NOT auto-advance. Reasons:
- User may want to review/test current phase first
- Priorities may shift based on business needs
- Unexpected issues may require re-planning
- Gives user agency over pacing

**Exception:** If user explicitly said "complete all phases autonomously", you may proceed continuously but still provide interim summaries.

## Common Pitfalls

### ❌ Batch Completing Multiple Tasks

**Wrong:**
```bash
# Doing all Phase 0 work, then marking everything done at once
hermes kanban complete t_001 t_002 t_003 --summary "Done"
```

**Right:**
```bash
# Complete each task immediately after its verification passes
hermes kanban complete t_001 --summary "Specific evidence for this task"
hermes kanban complete t_002 --summary "Different specific evidence"
hermes kanban complete t_003 --summary "Yet another specific piece"
```

**Why it matters:** Batch completion obscures which specific work produced which result. Atomic completions create clear accountability.

### ❌ Skipping Verification Gates

**Wrong:**
```bash
# Assuming code works without testing
hermes kanban complete t_001 --summary "Implemented feature"
```

**Right:**
```bash
# Actually verify before claiming done
python -m py_compile module.py  # Compiles ✅
pytest tests/test_module.py     # Tests pass ✅
hermes kanban complete t_001 --summary "Compiles cleanly, 12 tests passing"
```

**Why it matters:** Kanban `done` state implies verified working code. False positives erode trust in the entire process.

### ❌ Fighting Infrastructure During Verification

**Wrong:**
```bash
# Spending hours debugging Docker port conflicts
# While trying to prove a UI component works
sudo systemctl stop postgresql
# ... 2 hours later still fighting ...
```

**Right:**
```bash
# Create standalone demo that isolates the component
# Prove it works in isolation first
# Defer full-stack integration until environment stabilizes
```

**Why it matters:** Component verification ≠ full-stack integration. Isolate concerns to make progress on multiple fronts simultaneously.

### ❌ Auto-Advancing Without Permission

**Wrong:**
```bash
# Completing Phase 0, immediately starting Phase 1 without asking
hermes kanban complete t_phase0_all
# ... straight into Phase 1 implementation ...
```

**Right:**
```bash
# Completing Phase 0, pausing to ask
hermes kanban complete t_phase0_all
"Phase 0 complete. Ready to proceed to Phase 1?"
# WAIT for response
```

**Why it matters:** User retains control over pace and priorities. Surprising them with unexpected progress undermines collaboration.

## Example Session Flow

```python
# User: "Complete phase 0 tasks"

# Agent action:
# 1. Work on task 0.1
# 2. Verify it compiles/tests pass
# 3. Commit + mark done
# 4. Work on task 0.2
# 5. Verify + commit + mark done
# 6. Generate phase completion report
# 7. Ask: "Ready for Phase 1?"

# User: "Yes, proceed"

# Agent action:
# 8. Start Phase 1 task 1.1
# 9. Continue cycle...
```

## Integration with Other Patterns

- **Architecture Review** (`dev-workflow` §1) — Inform phase planning with audit findings
- **Execute-Verification** (`dev-workflow` §7) — Use standalone demos when full stack unavailable
- **Pre-commit Code Review** (`dev-workflow` §4) — Run security scans before marking tasks done
- **Parallel Infra Deployment** (`dev-workflow` §9) — Coordinate infra changes alongside feature development

## Success Metrics

A well-executed phase-based transformation exhibits:

1. **Clear audit trail** — Every commit traces to specific kanban card
2. **Stakeholder confidence** — Regular progress reports build trust
3. **Minimal rework** — Sequential execution prevents foundation cracks
4. **User satisfaction** — Approval gates give sense of partnership
5. **Knowledge transfer** — Phase reports serve as institutional memory

## Anti-Patterns to Avoid

- **Waterfall illusion** — Pretending phases are strictly sequential when reality is iterative
- **Big bang reveals** — Hiding progress until "everything is done"
- **Verification theater** — Marking done without actual testing
- **Approval fatigue** — Asking permission for every microscopic decision
- **Scope creep silence** — Adding unplanned work without board updates

---

**Remember:** The goal isn't just completing tasks—it's building a trustworthy partnership where stakeholders feel informed, involved, and confident in the direction.