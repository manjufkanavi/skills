# Legacy Codebase Transformation - Kanban Board Creation Recipe

Complete step-by-step recipe for creating a production-grade transformation roadmap using Hermes Kanban.

## Prerequisites Checklist

Before starting, ensure you have:

- [ ] Discovered available profiles (`hermes profile list`)
- [ ] Identified existing codebase structure (directories, key files)
- [ ] Understood current architectural debts/problems
- [ ] Defined success criteria for "production ready"
- [ ] Allocated realistic timeline (typically 6-8 weeks minimum)
- [ ] Secured stakeholder buy-in for extended investment

---

## Step-by-Step Creation Process

### Phase 0: Preparation (5 minutes)

```bash
# Discover profiles
hermes profile list

# Check existing boards
hermes kanban boards list

# Decide board name (be specific!)
# GOOD: "iacgenie-platform-transformation"
# BAD: "project-work", "temp-board"
```

### Phase 1: Create Board (2 minutes)

```bash
# Option A: Rename default if empty
hermes kanban boards rename default iacgenie-platform

# Option B: Create fresh (preserves old as graveyard)
hermes kanban boards create iacgenie-platform
hermes kanban boards switch iacgenie-platform
```

**Naming convention:** `{product-name}-transformation` or `{product-name}-roadmap`

### Phase 2: Define Six Phases (10 minutes)

Draft outline mapping to your specific context:

| Your Phase 0 | Your Phase 1 | Your Phase 2 | ...
|--------------|--------------|--------------|
| Foundation fixes | Core logic | Validation |
| Circular imports → DI | API integrations | Security scanning |
| Global state removal | Data pipelines | Input sanitization |

Adjust phase names/content based on actual codebase needs.

### Phase 3: Task Decomposition (30-60 minutes)

For each phase, create granular tasks following atomic boundaries rule:

**Template per task:**
```markdown
TITLE: {phase}.{num} {clear_action_description}
ASSIGNEE: {specialist-profile-from-list}
PRIORITY: {1=critical, 2=high, 3=medium, 4=low, 5=backlog}
BODY:
# TASK: {Title}

## Objective
One paragraph explaining WHY this matters.

## Current State
What exists now, what's missing/broken.

## Implementation Steps
1. Concrete action verb + object
2. Another discrete step
3. Third step...
(maximum 5 steps ideally)

## Verification Criteria
- [ ] Measurable outcome 1
- [ ] Measurable outcome 2
- [ ] Measurable outcome 3
(binary checkboxes, not vague qualities)

## Deliverables
- File/module/doc created
- Test coverage achieved
- Documentation updated

## MANDATORY RULE
After completion, commit changes to git repository and push to master branch:
```bash
git add -A
git commit -m '{conventional-commit-message}'
git push origin main
```

## Notes
Any caveats, dependencies, or context worth preserving.
```

### Phase 4: Bulk Creation Script Pattern (15 minutes)

Use Python/bash loop to avoid repetitive typing:

```python
import subprocess

def create_task(title, assignee, body, priority=1):
    cmd = [
        'hermes', 'kanban', 'create', title,
        '--assignee', assignee,
        '--priority', str(priority),
        '--body', body
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.returncode == 0, result.stdout + result.stderr

# Define all tasks as data structure
tasks = [
    {
        'title': '0.1 Fix circular dependency',
        'assignee': 'iacgenie-architect',
        'body': '# TASK: ...full body text...',
        'priority': 1
    },
    # ...more tasks
]

# Create them all
for task in tasks:
    success, output = create_task(**task)
    status = 'OK' if success else 'FAIL'
    print(f'[{status}] {task["title"]}')
```

**Benefits:**
- Consistency across all tasks
- Easy to iterate/modify before execution
- Audit trail in script itself
- Reproducible for similar projects

### Phase 5: Link Dependencies (5 minutes)

After creating tasks, establish parent-child relationships:

```bash
# Get task IDs from list output
hermes kanban list --json | jq '.[].id'

# Link children to parents
hermes kanban link <parent-id> <child-id>

# Example:
hermes kanban link t_abc123 t_def456  # Links child to parent
```

**Note:** The `--parent` flag on `create` DOES NOT WORK reliably. Always create first, then link.

### Phase 6: Verification Sweep (5 minutes)

Confirm everything looks correct:

```bash
# List all tasks grouped by phase
hermes kanban list --json | python3 -c "
import json, sys
tasks = json.load(sys.stdin)
by_phase = {}
for t in tasks:
    phase = t['title'].split('.')[0]
    if phase not in by_phase:
        by_phase[phase] = []
    by_phase[phase].append(t)

for phase in sorted(by_phase.keys()):
    print(f'\nPHASE {phase}:')
    for task in sorted(by_phase[phase], key=lambda x: x['title']):
        print(f'  [{task["status"]:8s}] P{task["priority"]} {task["title"]}')
"
```

Check for:
- [ ] All tasks have valid assignees (exists in profile list)
- [ ] Priorities assigned logically (critical path = higher priority)
- [ ] Bodies contain complete MANDATORY RULE sections
- [ ] Dependencies properly linked where needed
- [ ] No orphaned tasks without purpose

---

## Quality Assurance Checks

### Task Body Completeness

Every task MUST have:
1. Clear objective statement
2. Numbered implementation steps (3-5 max)
3. Binary verification criteria (checkboxes)
4. Explicit deliverables list
5. Embedded MANDATORY RULE with git commands
6. Assigned specialist profile

### Profile Assignment Sanity

Cross-reference against expertise:

| Task Type | Correct Profile | Incorrect Alternative |
|-----------|-----------------|----------------------|
| Architecture refactoring | `*-architect` | `*-backend` ❌ |
| API implementation | `*-backend` | `*-frontend` ❌ |
| UI component work | `*-frontend` | `*-designer` ❌ |
| Security audit | `*-security` | `*-qa` ❌ |
| Deployment automation | `*-devops` | `*-backend` ❌ |

### Priority Calibration

Standard scale interpretation:

- **P1 (Critical):** Blocking entire project, immediate attention
- **P2 (High):** Essential for MVP, next sprint
- **P3 (Medium):** Nice-to-have, can defer slightly
- **P4 (Low):** Polish/improvement, future consideration
- **P5 (Backlog):** Ideas for later, maybe never

Avoid giving everything P1 — dilutes urgency signaling.

---

## Common Pitfalls to Avoid

### ❌ Pitfall 1: Vague Task Titles

**Bad:** "Improve backend"  
**Good:** "1.2 Implement Gemini connector with error handling"

**Rule:** Title should tell someone WHAT will be done without reading body.

### ❌ Pitfall 2: Monolithic Tasks

**Bad:** "Build entire authentication system" (takes weeks)  
**Good:** Split into:
- "1.1.a Create JWT token issuance endpoint"
- "1.1.b Implement refresh token rotation"
- "1.1.c Add logout/revocation logic"

**Rule:** Each task fits within 4-8 hours focused work.

### ❌ Pitfall 3: Missing Verification Gates

**Bad:** "Make sure it works well"  
**Good:** "[x] Passes pytest suite with ≥90% coverage"

**Rule:** Binary/measurable outcomes only.

### ❌ Pitfall 4: Ignoring Dependencies

**Bad:** Creating "1.2 Generation Engine" without linking to prerequisite "1.1 LLM Connectors"  
**Good:** Use `hermes kanban link` to establish explicit ordering

**Rule:** If B requires A complete, link B→A.

### ❌ Pitfall 5: Forgetting Commit-Push Rule

**Bad:** Assuming workers know to commit  
**Good:** Embed exact git commands in EVERY task body

**Rule:** Assume zero tribal knowledge; spell out expectations explicitly.

### ❌ Pitfall 6: Marking Done on Syntax Alone

**Bad:** `py_compile` passes → "verified working, all tests pass"  
**Good:** Cite the strongest check actually run (import/boot → happy-path exercise → real assertions) with its real output; if a check couldn't run, say so

**Rule:** Terminal states are immutable — a falsely-completed task can never be reverted. Compile ≠ import ≠ exercise ≠ assert. Also check `git remote -v` before promising a push: local-only clones with no remote must be reported as "committed locally," never as pushed.

---

## Post-Creation Rituals

### Immediate Follow-Up (Day 1)

1. **Stakeholder briefing:** Walk through board structure, explain phases
2. **Profile notifications:** Tag relevant team members on their assigned tasks
3. **Calendar invites:** Schedule weekly demo/showcase meetings
4. **Documentation hub:** Create shared doc space for artifacts

### Weekly Cadence

- Monday: Sprint planning/refinement
- Wednesday: Mid-week progress check
- Friday: Demo + retro celebration

### Monthly Retrospective

Reflect on:
- Velocity trends (are estimates accurate?)
- Bottleneck identification (where do tasks stall?)
- Quality metrics (test coverage, bug rates)
- Team morale/sustainability

---

## Adaptation Guidelines

### For Small Teams (1-3 people)

- Reduce granularity (fewer, larger tasks OK)
- Combine related responsibilities (full-stack devs wear multiple hats)
- Faster iteration cycles (daily standups optional)

### For Large Organizations (10+ people)

- Increase granularity (very fine-grained tasks)
- Strict specialization (dedicated roles per domain)
- Formal approval gates (senior review required)
- Extensive documentation requirements

### For Remote/Distributed Teams

- Emphasize async communication (written updates over verbal)
- Timezone-aware scheduling (rotating meeting times fair)
- Recording mandatory (meetings recorded for absentees)
- Clear ownership boundaries (reduce coordination overhead)

---

## Success Metrics Dashboard

Track these KPIs throughout transformation:

| Metric | Target | Measurement Method |
|--------|--------|--------------------|
| Task completion rate | ≥80% on-time | Kanban analytics |
| Code coverage | ≥80% overall | pytest-cov reports |
| Mean time to resolve | Decreasing trend | Ticket aging reports |
| Bug escape rate | <5% post-launch | Production incident tracking |
| Team velocity stability | ±10% variance | Story points burned/chart |

Review monthly; adjust processes based on observations.

---

## Emergency Protocols

### If Behind Schedule

Options (ranked by preference):
1. **Descoping:** Cut nice-to-haves, focus on MVP essentials
2. **Resource augmentation:** Hire contractors/temporary staff
3. **Timeline extension:** Communicate revised dates proactively
4. **Crunch mode:** Last resort, burnout risk high

### If Key Person Leaves

Mitigation checklist:
- [ ] Activate cross-trained backup immediately
- [ ] Initiate knowledge transfer sessions (if notice period allows)
- [ ] Document tacit knowledge urgently
- [ ] Rebalance workload across remaining team
- [ ] Recruit/backfill position promptly

### If Scope Creeps Uncontrollably

Change control process:
1. Log new requirement formally
2. Estimate impact (hours/days)
3. Assess trade-offs (what gets displaced?)
4. Obtain stakeholder sign-off
5. Update board/tasks accordingly

Never absorb unplanned work silently.

---

## Template Library

Reuse these proven patterns:

### Pattern A: API Integration Task

```
TITLE: {phase}.{num} Implement {service-name} integration
ASSIGNEE: *-backend
BODY highlights:
- Abstract base class design
- Rate limiting/circuit breaker inclusion
- Credential management via secrets vault
- Comprehensive error handling
- Mock-based unit tests
```

### Pattern B: Security Hardening Task

```
TITLE: {phase}.{num} Add {vulnerability-class} protections
ASSIGNEE: *-security
BODY highlights:
- Threat model documentation
- Specific attack vector addressed
- Defense-in-depth measures
- Penetration test validation
- Incident response procedures
```

### Pattern C: Documentation Task

```
TITLE: {phase}.{num} Document {feature/component}
ASSIGNEE: *-technical-writer OR subject-matter-expert
BODY highlights:
- Audience definition (developers/end-users/admins)
- Format selection (reference/tutorial/how-to/concept)
- Example code snippets included
- Cross-links to related docs
- Review/approval workflow defined
```

---

## Conclusion

This recipe transforms chaotic codebases into structured transformation roadmaps through disciplined task decomposition, explicit ownership assignment, and rigorous verification gates.

**Remember:** The goal isn't perfect planning—it's actionable clarity enabling steady forward momentum toward production excellence.

Start small, measure often, adapt continuously. Happy transforming! 🚀