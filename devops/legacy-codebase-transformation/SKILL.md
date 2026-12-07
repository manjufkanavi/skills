---
name: legacy-codebase-transformation
description: Transform codebases to production via phased remediation.
vversion: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [transformation, legacy, refactoring, production, roadmap]
    related_skills: [kanban, product-on-existing-infra]
updated: 2026-12-06
---

# Legacy Codebase Transformation Methodology

Complete guide for systematically transforming existing scaffolded codebases into production-grade platforms through phased remediation, strict ownership assignment, and rigorous verification gates.

## Contents

| Section | Description |
|---------|-------------|
| [1. When to Use This Skill](#when-to-use-this-skill) | Identifying transformation candidates vs greenfield builds |
| [2. Six-Phase Framework](#six-phase-framework) | Foundation → Core → Validation → Enhancement → Testing → Ship |
| [3. Task Decomposition Principles](#task-decomposition-principles) | Breaking work into executable chunks with clear boundaries |
| [4. Profile Assignment Strategy](#profile-assignment-strategy) | Mapping tasks to specialist expertise areas |
| [5. Verification Gate Design](#verification-gate-design) | Defining measurable completion criteria per task |
| [6. Commit-Push Discipline](#commit-push-discipline) | Maintaining incremental progress visibility |
| [7. Risk Mitigation Strategies](#risk-mitigation-strategies) | Addressing common failure modes upfront |
| [8. Stakeholder Communication](#stakeholder-communication) | Keeping everyone aligned during extended timelines |

---

## 1. When to Use This Skill

Use this methodology when you encounter:

### ✅ Perfect Fit Scenarios

**Scenario A: Scaffolded Prototype Needs Production Polish**
- Codebase exists with UI/API skeletons but missing core business logic
- Known architectural debts (circular imports, global state, tight coupling)
- Clear feature roadmap defined in specs/docs
- Team ready to invest weeks-months for proper completion

**Scenario B: Acquired/Forked Codebase Requires Modernization**
- External contribution brings valuable domain logic
- Original authors departed or lost interest
- Internal team inherits responsibility for maintenance/enhancement
- Need to reconcile conflicting styles/practices

**Scenario C: Academic/Research Project Graduating to Product**
- Proof-of-concept demonstrates viability
- Research insights need translation to robust engineering
- Dataset/model trained, now needs production wrapper
- Publication deadline driving urgency

### ❌ Wrong Fit Scenarios

**Greenfield Projects:** Starting from zero? Use standard agile/scrum methodologies instead.

**Pure Bug-Fix Campaigns:** Small targeted patches don't need multi-phase orchestration.

**Team Turnover Cleanup:** Personnel changes affecting many parts simultaneously suggest organizational issues beyond code scope.

---

## 2. Six-Phase Framework

Structure transformation efforts into six sequential phases, each addressing specific concern layers:

### Phase 0: CRITICAL FOUNDATION FIXES (Days 1-3)

**Objective:** Eliminate structural blockers preventing any meaningful progress.

**Typical Tasks:**
- Resolve circular import chains
- Refactor away from global singletons → dependency injection
- Establish proper module/package boundaries
- Set up testing infrastructure basics

**Success Criteria:**
- Application starts cleanly without ImportError/RuntimeWarning
- Unit tests can instantiate app without side effects
- No mutable global state persists between requests
- All modules declare explicit dependencies

**Risk Level:** HIGH — Delays here cascade catastrophically downstream.

**Lead Role:** Software Architect (owns big-picture coherence)

---

### Phase 1: CORE BUSINESS LOGIC IMPLEMENTATION (Weeks 1-2)

**Objective:** Build the heart of the product—the algorithms/logic that differentiate it.

**Typical Tasks:**
- Implement external service integrations (APIs, databases)
- Create data transformation pipelines
- Build domain-specific calculators/analytics engines
- Develop AI/ML model connectors (if applicable)

**Design Principle:** Focus on CORRECTNESS first, performance optimizations later.

**Success Criteria:**
- Happy path workflows complete successfully end-to-end
- Error handling catches edge cases gracefully
- Logging provides sufficient debug visibility
- Basic unit test coverage achieved (≥70%)

**Risk Level:** MEDIUM — Complexity concentrated here demands careful attention.

**Lead Roles:** Backend Engineers (algorithm implementation), Domain Experts (validation)

---

### Phase 2: VALIDATION & SECURITY HARDENING (Weeks 2-3)

**Objective:** Ensure generated outputs meet enterprise standards before exposing to users.

**Typical Tasks:**
- Integrate static analysis tools (linters, type checkers)
- Add security scanning (dependency vulns, secrets detection)
- Implement input sanitization/validation layers
- Build output verification pipelines

**Philosophy:** Fail fast with helpful error messages rather than corrupt downstream systems.

**Success Criteria:**
- Validation pipeline rejects malicious/malformed inputs reliably
- Security scans flag critical vulnerabilities automatically
- Custom policy rules enforce org-specific requirements
- Exit codes communicate severity levels clearly

**Risk Level:** MEDIUM — False positives frustrate developers; tune carefully.

**Lead Roles:** Security Specialists, QA Engineers

---

### Phase 3: FRONTEND ENHANCEMENTS & UX POLISH (Weeks 3-4)

**Objective:** Transform functional prototypes into delightful user experiences.

**Typical Tasks:**
- Upgrade code editors/viewers with smart features
- Build interactive visualizations/dashboards
- Optimize mobile responsiveness/accessibility
- Streamline onboarding/tutorial flows

**Guiding Question:** Does this reduce cognitive load for users accomplishing their goals?

**Success Criteria:**
- Users complete primary tasks intuitively without training
- Accessibility WCAG AA compliance achieved
- Cross-browser/device rendering consistent
- Performance feels snappy (<2s perceived latency)

**Risk Level:** LOW-MEDIUM — Subjective quality judgments require iterative refinement.

**Lead Roles:** Frontend Developers, UX Designers

---

### Phase 4: COMPREHENSIVE TESTING & DOCUMENTATION (Weeks 4-5)

**Objective:** Achieve confidence level suitable for public exposure.

**Typical Tasks:**
- Expand test pyramid (unit/integration/E2E balance)
- Conduct load/performance benchmarking
- Write exhaustive API documentation portals
- Create troubleshooting guides/FAQs

**Coverage Targets:**
- Overall: ≥80% line coverage
- Critical paths: ≥90% branch coverage
- Mutation testing score: ≥70%

**Success Criteria:**
- Automated test suites run green consistently
- Benchmark baselines established for regression detection
- Documentation searchable/navigable intuitively
- Feedback channels active monitoring user sentiment

**Risk Level:** LOW — Exhaustive preparation reduces surprise factor dramatically.

**Lead Roles:** QA Automation Engineers, Technical Writers

---

### Phase 5: PRODUCTION READINESS & LAUNCH (Weeks 5-8+)

**Objective:** Coordinate final preparations ensuring smooth go-live transition.

**Typical Tasks:**
- Arrange third-party security audits/penetration tests
- Automate blue-green deployment pipelines
- Recruit/manage beta tester cohorts
- Prepare marketing/support materials

**Gate Criteria Before Public Announcement:**
- Clean security audit report signed off
- Two consecutive zero-error deployments demonstrated
- Beta conversion rate ≥80% OR strong advocacy metrics
- Support capacity scaled appropriately

**Risk Level:** HIGH — Irreversible reputational consequences if rushed prematurely.

**Lead Roles:** DevOps Leads, Product Managers, Marketing Coordinators

---

## 3. Task Decomposition Principles

Effective task breakdown balances granularity with tractability:

### Granularity Sweet Spot

| Too Coarse | Just Right | Too Fine |
|------------|------------|----------|
| "Build entire backend" | "Implement Gemini connector with error handling" | "Fix typo in README.md" |
| Duration: Months | Duration: Days | Duration: Hours |
| Ownership ambiguous | Single person accountable | Micromanagement overhead |
| Progress opaque | Weekly checkpoints feasible | Constant status ping-pong |

**Heuristic:** Each task should fit comfortably within one developer's focused workday (4-8 hours ideal).

### Atomic Boundaries Rule

Every task must have:
1. **Single Responsibility** — Addresses exactly one concern area
2. **Independent Verifiability** — Can be tested/completed without waiting on siblings
3. **Explicit Dependencies** — Clearly states prerequisites (uses `parents=` links)
4. **Defined Artifacts** — Specifies tangible outputs (code files, docs, configs)

### Parent-Child Relationships

Establish hierarchical dependencies using Kanban's `link` mechanism:

```python
# Grand-parent phase task
phase_one = kanban_create("PHASE 1: Core Logic", priority=1)

# Child tasks depending on phase completion
task_1_1 = kanban_create("1.1 LLM Connectors", parents=[phase_one])
task_1_2 = kanban_create("1.2 Generation Engine", parents=[phase_one])

# Sub-sub-task showing finer decomposition
task_1_1_a = kanban_create("1.1.a Gemini Adapter", parents=[task_1_1])
```

**Benefit:** Completing parent automatically promotes children to ready state, creating natural workflow momentum.

---

## 4. Profile Assignment Strategy

Match tasks to individuals based on expertise alignment AND capacity availability:

### Expertise Mapping Template

| Specialization | Typical Responsibilities |
|----------------|-------------------------|
| **Software Architect** | Cross-cutting concerns, design decisions, refactoring initiatives |
| **Backend Engineer** | Algorithm implementation, API development, database integration |
| **Frontend Developer** | UI components, styling, client-side logic, browser compatibility |
| **DevOps Engineer** | Deployment automation, monitoring setup, infrastructure provisioning |
| **QA Engineer** | Test strategy execution, benchmarking, regression prevention |
| **Security Specialist** | Threat modeling, vulnerability assessments, compliance adherence |
| **Product Manager** | Feature prioritization, stakeholder communication, market positioning |
| **Technical Writer** | Documentation creation, tutorial development, knowledge transfer |

### Capacity Balancing Heuristics

Avoid overload patterns:
- **Same-person bottleneck:** Three concurrent tasks assigned to same individual → redistribute
- **Skill mismatch:** Assigning ML researcher to write CSS stylesheets → reassign to appropriate expert
- **Context switching tax:** Rapid alternation between unrelated domains → batch similar tasks together

Track utilization percentages aiming for 60-80% sweet spot (allows buffer for unexpected complications).

---

## 5. Verification Gate Design

Concrete measurability separates accomplished tasks from aspirational wishes:

### Universal Gate Categories

**Functional Gates:**
- [ ] Primary use case completes successfully
- [ ] Secondary/use-case variations behave correctly
- [ ] Edge cases handled gracefully (no crashes/hangs)

**Quality Gates:**
- [ ] Code passes linters/type-checkers without warnings
- [ ] Test suite executes green (zero failures)
- [ ] Performance benchmarks meet targets

**Integration Gates:**
- [ ] Works with dependent services/components
- [ ] Data flows correctly through pipeline stages
- [ ] External APIs respond as expected

**Documentation Gates:**
- [ ] Inline comments explain non-obvious logic
- [ ] README/API docs updated reflecting changes
- [ ] Changelog entry added describing modification

### Task-Specific Examples

**Task: Implement Secret Detection Scanner**
```
Verification Criteria:
[x] Scans sample vulnerable configs demonstrating detections
[x] Recall ≥95% on curated threat dataset
[x] False positive rate ≤5% acceptable tolerance
[x] Redacted replacements clearly marked (***REDACTED***)
[x] Audit trail logged securely for forensics
```

**Task: Build Interactive Pipeline Visualization**
```
Verification Criteria:
[x] Renders node graph accurately representing workflow
[x] Click interactions reveal detail panes responsively
[x] Export functions produce valid PNG/SVG/PDF outputs
[x] Mobile breakpoint collapses gracefully to linear view
[x] Animations smooth (300ms easing transitions)
```

### Binary vs Gradient Assessment

Prefer binary checkboxes over subjective ratings:
- ❌ Bad: "Code quality good enough"
- ✅ Good: "Passes flake8/black/pyright with zero violations"

Gradient scales okay for nuanced aspects:
- Acceptable: "NPS score improves quarter-over-quarter (+5 points minimum)"

---

## 6. Commit-Push Discipline

Commits are cheap and reversible; **claims of completion are not**. Never let commit hygiene masquerade as verification.

### Evidence-Based Completion — Hard Gate

Mark a task done ONLY after running the strongest verification the environment permits, in ascending order of strength:

1. **Compile** (`python -m py_compile`, `tsc --noEmit`) — weakest; proves syntax only, proves NOTHING about imports or runtime behavior
2. **Import/load** — `python -c "import module"` or boot the app; catches circular imports, missing deps, undefined names
3. **Exercise** — run the actual happy path end-to-end (invoke the generator, hit the endpoint, render the component)
4. **Assert** — tests pass with real assertions, not just "ran without traceback"

**Pitfall:** `py_compile` passing is routinely reported as "verified" — it only byte-compiles; it never resolves imports or executes a line. An import test that dies on a missing third-party package is inconclusive, not a pass: install the dependency or state plainly that runtime verification was not possible. Never dress a weaker check as a stronger one.

**Pitfall:** Fabricating verification output (hand-written "expected" test results, invented tool output) is worse than admitting the check was skipped. If a check could not run, say so in the completion summary.

### Commit Workflow Per Completed Task

```bash
# Stage only files this task touched — never blanket-add unrelated dirt
git add <specific-files>

# Conventional commit message
git commit -m '<type>(<scope>): <subject>'

# Push IF a remote exists and credentials work
git remote -v && git push origin main

# VERIFY the push landed — a local commit is not a pushed commit
git ls-remote origin main   # must show the new SHA
```

**Pitfall:** Repos cloned locally often have NO remote configured. Check `git remote -v` BEFORE promising a push; if absent, report "committed locally, no remote configured" — never imply the work reached a remote. After pushing, confirm the remote ref moved (`git ls-remote`); divergence between clones is common.

### Honest Benefits of Frequent Commits

1. **Early Conflict Detection:** Frequent pushes surface merge collisions sooner
2. **Continuous Integration Feeds:** Triggers automated build/test runs naturally
3. **Peer Visibility:** Colleagues observe progress organically without asking
4. **Rollback Capability:** Smaller increments easier to revert selectively
5. **Audit Trail Integrity:** Timestamped history preserves decision rationale

### Conventional Commits Taxonomy

Adopt standardized prefixes communicating intent semantically:

| Prefix | Purpose |
|--------|---------|
| `feat:` | New feature addition |
| `fix:` | Bug correction |
| `docs:` | Documentation-only changes |
| `style:` | Formatting/refactoring (no logic change) |
| `refactor:` | Code restructuring maintaining behavior |
| `perf:` | Performance optimization |
| `test:` | Adding/modifying tests |
| `chore:` | Maintenance tasks (deps, tooling) |

Enforced via commit-msg hooks optionally rejecting malformed messages.

---

## 7. Risk Mitigation Strategies

Anticipate foreseeable obstacles proactively:

### Technical Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Third-party API instability | Medium | High | Implement circuit breakers + fallback providers |
| Dependency deprecation waves | Medium | Medium | Pin versions strictly; schedule quarterly upgrades |
| Scaling bottlenecks emerge late | Low | Critical | Load-test aggressively early; profile hotspots continuously |
| Knowledge silo formation | High | Medium | Pair-program rotations; mandate documentation handoffs |

### Organizational Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Key personnel departure mid-flight | Medium | High | Bus-factor reduction via cross-training; extensive runbooks |
| Stakeholder expectation misalignment | Medium | Medium | Biweekly demo cadences; transparent backlog grooming sessions |
| Scope creep consuming slack buffers | High | Medium | Strict change-control board; trade-off discussions forced |
| Burnout from sustained crunch mode | Medium | High | Enforce reasonable WIP limits; recognize achievements publicly |

### Contingency Planning Templates

Prepare emergency response kits:

**If Phase 0 delayed >1 week:**
- Convene architecture war-room involving senior engineers
- Consider hiring contractor specializing in relevant tech stack
- Temporarily freeze feature development until stabilized

**If beta testers churn unexpectedly:**
- Interview departing users soliciting candid feedback anonymously
- Accelerate roadmap adjustments addressing pain points voiced
- Reinforce incentive structures encouraging continued participation

---

## 8. Stakeholder Communication

Extended transformations demand ongoing transparency balancing optimism realism:

### Regular Rituals Calendar

| Frequency | Activity | Audience | Format |
|-----------|----------|----------|--------|
| Daily | Standup sync | Engineering team | 15-min verbal circle |
| Weekly | Demo showcase | Mixed stakeholders | 30-min presentation + Q&A |
| Monthly | Retrospective reflection | Whole squad | Blameless postmortem culture |
| Quarterly | Strategic reassessment | Executives/board | Slide deck + discussion |

### Transparency Principles

**Celebrate Wins Loudly:**
- Highlight completed milestones enthusiastically
- Attribute credit specifically contributors deserve
- Share customer praise/testimonials widely internally

**Surface Concerns Honestly:**
- Report slippage risks proactively before deadlines breach
- Propose realistic replanning options rather than hiding bad news
- Invite constructive criticism challenging assumptions gently

**Manage Expectations Pragmatically:**
- Avoid promising unrealistic accelerations under pressure
- Educate audiences regarding inherent complexity nature
- Anchor predictions historical velocity trends objectively

### Artifact Repository Structure

Centralize living documents facilitating asynchronous digestion:

```
docs/transformation-roadmap/
├── executive-summary.md          ← One-page overview elevator pitch
├── detailed-phases.md            ← Full six-phase elaboration
├── risk-register.csv             ← Living spreadsheet tracking threats/opportunities
├── stakeholder-feedback-log.md   ← Chronological commentary aggregation
└── retrospective-archive/        ← Past sprint learnings preservation folder
```

Link directly from Kanban task bodies enabling contextual discovery.

---

## Quick Reference Cheat Sheet

**Six Phases Mnemonic:** FCVTLS (Foundation-Core-Validation-Testing-Launched-Shipped)

**Three Questions Per Task:**
1. What specific artifact proves completion?
2. Which specialist possesses requisite skills/experience?
3. How does this contribute cumulatively toward ultimate goal?

**Four Cardinal Sins to Avoid:**
1. Skipping Phase 0 hoping problems magically resolve themselves
2. Overloading star performers while ignoring quieter colleagues
3. Vague success criteria inviting disagreement debates later
4. Delaying commits/pushes accumulating unwieldy mega-commits

**Fifth Sin (equally grave): Claiming completion without evidence.** Reporting "all tests pass" or "verified working" when only syntax-checked, or when no test was ever run, destroys trust faster than any bug. Every completion claim must cite the specific command run and its actual output. If verification was impossible, say "could not verify because X" — that is a legitimate status; a fabricated one is not.

**Proof-request trap:** When asked to "show me proof it works," do NOT answer with keyword-greps for expected class/function names — symbol-presence proves a file mentions a token, not that it imports, runs, or is correct, and grepping your own fresh code is circular (it always passes). Exercise the real happy path and paste actual output. See `references/evidence-based-proof.md` for the proof-strength ladder, the local-`compose`-vs-shared-infra port-collision fix, and what a trustworthy per-phase proof looks like.

**Remember:** Successful transformations reward patience discipline over heroic midnight oil-burning marathons. Steady incremental progress beats sporadic bursts exhausting teams unsustainable lengths.
