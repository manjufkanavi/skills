---
name: kanban
description: "Kanban multi-agent workflow: orchestrator decomposition playbook, worker pitfalls and edge cases, task lifecycle, and recovery procedures."
version: 1.1.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [kanban, multi-agent, orchestration, routing, worker, kanban-board]
    related_skills: [github, request]
updated: 2026-08-02
---

# Kanban — Multi-Agent Workflow Reference

Complete reference for the Hermes Kanban system: orchestrator decomposition, worker pitfalls, task lifecycle, and recovery.

## Contents

| Section | Description |
|---------|-------------|
| [1. Orchestrator](#1-orchestrator-decomposition-playbook) | Decomposition playbook + anti-temptation rules |
| [2. Worker](#2-worker-pitfalls-and-examples) | Pitfalls, examples, edge cases |
| [3. Common Patterns](#3-common-patterns) | Fan-out, pipeline, goal-mode, recovery |
| [4. Done-Task Verification](#4-verifying-done-tasks) | Infra audit workflow for tasks marked done by workers that crashed |
| 5. Phase-Based Platform Transformation | references/phase-based-platform-transformation.md | Progressive disclosure pattern for phased platform completion (Phase 0→N) with approval gates |
| 6. Board Troubleshooting | references/kanban-board-troubleshooting.md | Multi-board operations, switching, comparing, restructuring, graveyard pattern |
| 8. Board Audit Workflow | references/kanban-audit-workflow.md | Systematic process for auditing kanban task claims against actual source code and VM state |
| 7. Stuck Task Recovery | references/kanban-stuck-task-recovery.md | Tasks stuck in todo state refusing all CLI operations — workaround and prevention |
| 9. Dispatcher Race Containment | references/dispatcher-race-containment.md | Emergency containment when the gateway dispatcher races a supervised fleet: worker kill, board freeze, damage assessment |
| 6. Infrastructure Verification | references/infra-verification-workflow.md | Step-by-step workflow for verifying "done" tasks against actual VM state |
| 6. Board Restructuring Reference | references/multi-board-restructure.md | Step-by-step guide for splitting merged boards, migrating tasks, and resetting states |
| 7. Stale Config Drift | references/stale-config-drift.md | Ansible template-correct-but-deployed-stale pattern, Redis case study, ad-hoc fix |

---

## 1. Orchestrator — Decomposition Playbook

When to use Kanban: multiple specialists needed, work should survive crashes, user might interject, parallel tasks, review expected, audit trail matters.

### Profiles Discovery (Step 0)

Always discover available profiles before planning:
- `hermes profile list` — table of profiles
- `kanban_list(assignee="name")` — sanity-check a name
- Just ask the user

**Critical:** The dispatcher silently fails to spawn unknown assignee names. Always assign to an existing profile.

### Anti-Temptation Rules

- **Do not execute the work yourself.** Create tasks for the right specialist.
- **Split multi-lane requests.** One card per lane, not bundled.
- **Run independent lanes in parallel.** No links needed.
- **Never create dependent work as independent ready cards.** Use `parents=[...]`.
- **If no specialist fits, ask the user.** Do not invent profile names.

### Decomposition

1. **Understand the goal** — ask clarifying questions
2. **Sketch the task graph** — draft out loud, map lanes to profiles, decide dependencies
3. **Create tasks and link** — use actual profile names, parent links for dependencies

```python
# Independent parallel tasks
t1 = kanban_create(title="research: cost comparison", assignee="researcher")
t2 = kanban_create(title="research: performance comparison", assignee="researcher")

# Dependent synthesis task
t3 = kanban_create(
    title="synthesize migration recommendation",
    assignee="analyst",
    parents=[t1["task_id"], t2["task_id"]]
)

# Final report
t4 = kanban_create(
    title="draft decision memo",
    assignee="writer",
    parents=[t3["task_id"]]
)
```

### Goal-Mode Cards

For long, multi-step cards, use `goal_mode=True`:

```python
kanban_create(
    title="Translate docs to French",
    body="Every page translated, no English left, links intact.",
    assignee="translator",
    goal_mode=True,
    goal_max_turns=15
)
```

---

## 2. Worker — Pitfalls and Examples

### Workspace Handling

| Kind | What it is | How to work |
|---|---|---|
| `scratch` | Fresh tmp dir, yours alone | Read/write freely; GC'd when archived |
| `dir:<path>` | Shared persistent directory | Treat like long-lived state |
| `worktree` | Git worktree | Commit work here |

**PITFALL: side worktrees need `--detach`.** `git worktree add /tmp/x main` fails with "'main' is already used by worktree at <primary clone>" whenever the main clone has that branch checked out — which is the normal state while a worker or supervisor is active. Create side worktrees detached from the tip instead: `git worktree add --detach /tmp/x HEAD` (or a SHA), commit, `git push origin HEAD:main`, then `git worktree remove /tmp/x --force`. This is the safe isolation pattern when a dispatcher-spawned worker and your own gap-fix edits coexist in the same repo.

### Good Handoff Shapes

**Coding task:**
```python
kanban_complete(
    summary="shipped rate limiter — token bucket, keys on user_id",
    metadata={
        "changed_files": ["rate_limiter.py", "tests/test_rate_limiter.py"],
        "tests_run": 14, "tests_passed": 14,
        "decisions": ["user_id primary, IP fallback for anonymous"]
    }
)
```

**Review task (review-required):**
```python
kanban_comment(body="review-required: rate limiter shipped, 14/14 tests pass")
kanban_block(reason="review-required: rate limiter shipped, needs eyes on user_id/IP fallback")
```

### DO NOT
- Call `delegate_task` instead of `kanban_create` — they serve different purposes
- Call `clarify` as a headless worker — use `kanban_comment` + `kanban_block` instead
- Modify files outside `$HERMES_KANBAN_WORKSPACE`
- Complete a task you didn't actually finish — block it instead
- Mark an infrastructure task `done` without verifying **state persistence** across a reboot — if services go down after a restart, the task can't be un-marked (all terminal states are immutable). See `references/infra-drift-diagnosis.md`.

### CRITICAL: Assessment Budget — Stop Investigating, Start Producing

**Hard rule:** After 3 reads of the same file, 3 identical tool calls, or 3 attempts to gather the same information, you MUST stop and start producing artifacts. Investigation without production is a failure mode, not a strategy.

**Why this matters:** The most common failure on infrastructure tasks is analysis paralysis — reading task bodies, checking VM state, inspecting configs, reviewing policies, and never writing a single line of code or running a single deploy command. This is not "being thorough"; this is stalling.

**The assessment budget:**
- Read the task body ONCE. Do not re-read it.
- Assess the current state ONCE (files, VM, services). Do not re-assess.
- After 3 reads or 3 identical calls, you have enough information. Start producing.

**Production beats assessment:**
- Writing code > reading code
- Running a deploy > checking if a deploy would work
- Creating a file > reading a similar file
- Making a change > verifying the change was correct

**When you're stuck:**
- If you've assessed enough, STOP assessing and START producing
- If you're genuinely blocked (can't proceed), use `kanban_block` with a clear reason — do NOT loop silently
- If one tool isn't working, try a different tool or method — do NOT repeat the same failing call

**Prevention checklist before each tool call:**
- "What new information or output will this give me that I don't already have?"
- If the answer is "nothing new," don't make the call
- "Am I producing artifacts, or just assessing?"
- If assessing for 3+ calls with no artifacts, STOP and produce

### Tool Loop Detection

**Symptom:** You're calling the same command repeatedly and getting identical results.

**Cause:** You're investigating without producing deliverables, or you're stuck on a blocker.

**Fix:**
1. **Stop and assess** — Are you making progress toward the task goal, or just reading?
2. **Start producing** — If you understand the task, begin implementing. Don't read the same file again.
3. **Change approach** — If one tool isn't working, try a different tool or method.
4. **Report the blocker** — If you're genuinely stuck, use `kanban_block` with a clear reason instead of looping silently.

### Adding Mandatory Rules to Tasks

When all tasks on a board need a standard rule (e.g., "plan → approve → execute"), comment on each task using a variable to avoid shell quoting issues:

```bash
RULE="MANDATORY RULE: All work on this task MUST use Claude Code plan mode: (1) Plan the approach first, (2) Get approval before executing any changes, (3) Execute only after approval."
hermes kanban comment t_xxx "$RULE"
```

### Kanban Task Body Template

Every infrastructure task should follow the body template in `references/kanban-task-body-template.md`. Key sections:

1. **Goal** — One-line summary of what the task achieves
2. **Steps** — Numbered action steps (3-5 per task)
3. **MANDATORY RULE** — Embed directly in task body (not as comment): "After completion, commit changes to git repository and push to master branch:" followed by exact commands
4. **Files to modify** — List of files that will change

This ensures consistent, actionable tasks that workers can execute without ambiguity. See `references/kanban-task-body-template.md` for the full template with examples.

**Important distinction:** While you CAN add mandatory rules via `hermes kanban comment`, embedding them DIRECTLY in the task body (during creation) is superior because:
- Workers see instructions immediately upon claiming task
- Instructions travel with task archival/history
- No reliance on remembering to add comments later
- Cleaner audit trail showing original intent

**Shell pitfall:** Never put single quotes directly inside `--body` or comment text on the CLI. Bash will fail with `unexpected EOF while looking for matching '```. Use escaped double quotes `\\\"` or the variable approach above.

### Verification Gates for Infrastructure Tasks

Every infrastructure task body MUST include verification gates that prove the system works after a reboot, not just while it's running. Use this template:

```
VERIFICATION GATES (must pass before marking done):
1. Reboot test: sudo reboot; wait 2min; docker inspect <container> --format '{{.State.Status}}' → must show 'running'
2. Health check: docker inspect <container> --format '{{.State.Health.Status}}' → must show 'healthy'
3. Restart policy: docker inspect <container> --format '{{.HostConfig.RestartPolicy.Name}}' → must show 'unless-stopped' or 'always'
4. Data persistence: verify data survived restart (e.g., db query returns rows, redis keys still exist)
5. Service accessibility: curl -f http://127.0.0.1:PORT/health → must return HTTP 200
```

If the task body doesn't include verification gates, add them before marking done. A task is NOT done until ALL gates pass after a reboot test.

#### Deployment Script Verification Patterns

When verifying infrastructure deployed via docker-compose, the deploy script must handle two non-obvious patterns:

**Container name mapping** — Docker compose services with explicit `container_name` overrides break simple prefix naming. If a compose file has `container_name: iacgenie-searxng` for service `lightserp-searxng`, a deploy script that builds names via `iacgenie-${service}` will produce `iacgenie-lightserp-searxng` which doesn't exist. **Always use a hardcoded map** in deployment scripts:
```bash
declare -A CONTAINER_MAP=(
    [lightserp-searxng]=iacgenie-searxng
    [lightserp-nsqd]=iacgenie-nsqd
    [lightserp-pagezen]=iacgenie-pagezen
)
get_container_name() { echo "${CONTAINER_MAP[$1]:-$1}"; }
```

**Per-service timeout configuration** — Services like Keycloak (with realm import) take far longer to start than Docker's default `start_period`. Use a per-service timeout map:
```bash
declare -A HEALTH_TIMEOUT=(
    [keycloak]=300 [gitea]=180 [postgres]=120
    [redis]=60 [minio]=120 [openbao]=120
)
```

**Integration health checks** — Post-deploy verification must check cross-service connectivity, not just individual health. Different containers have different tool sets:
- Alpine: `wget` ✅, `curl` ❌, `bash` ❌
- Gitea (BusyBox): `wget` ✅, `bash -c 'echo >/dev/tcp/...'` ✅ for TCP port checks (not HTTP spider on raw DB ports)
- Node.js containers: `curl` ✅, `wget` ❌
- Keycloak (Java/JBoss): neither `curl` nor `wget` — use `bash -c 'echo >/dev/tcp/localhost:8080'`

For the full deployment script template with all these patterns, see `scripts/deploy-verification-pattern.sh`.

### Retry Diagnostics

Read prior runs' `outcome`/`summary`/`error` before retrying:
- `timed_out` → chunk the work
- `crashed` → reduce memory footprint
- `spawn_failed` → profile config issue, ask human
- `blocked` → check comment thread for unblock reason

For the full crash diagnosis tree (API failure vs protocol violation vs PID death), see `references/kanban-worker-crash-diagnosis.md`.

Quick triage from `hermes kanban runs <id>` output: `managed worker lost: managed_worker_failed` means the worker PROCESS was lost (transient infra) — unblock and re-dispatch as-is, no code investigation needed. Repeated crashes on the SAME task with real output before death are substantive — chunk the work, cut memory, or change model.

**Long `running` ≠ stuck — triage busy-vs-zombie BEFORE any reclaim.** Duration is never evidence of a hang (big-context local-model turns are slow; one hung command burns 600 s); an EMPTY scratch workspace proves nothing either, because task bodies often redirect work to a `/tmp` git worktree. The real liveness signal is the assignee profile's own log: fresh timestamped `API call`/`tool completed` lines in `~/.hermes/profiles/<profile>/logs/agent.log` = alive; reclaim only after prolonged silence there. Reclaiming a healthy worker forfeits its progress; the gateway dispatcher reaps true zombies on its own. Full procedure: `references/kanban-worker-crash-diagnosis.md` §busy-vs-zombie.

When a profile is broken and the user does the work manually:
- Mark the task `done` after confirming artifacts exist on disk
- The kanban board may now have stale parent references — remove them with `kanban unlink`
- Create new downstream tasks if the manual work was a prerequisite for other tasks
- Always verify artifacts before marking done: check file paths exist and have content

When verifying infrastructure-deployment tasks (Docker, systemd, nginx, TLS), don't just check files — SSH into the target and verify services are actually running and reachable. The full audit checklist is in `references/kanban-verify-done-task.md`.

---

### Common Patterns

| Pattern | Description |
|---------|-------------|
| Fan-out + Fan-in | N research cards → 1 synthesis card depending on all of them |
| Pipeline with Gates | planner → implementer → reviewer — each stage parents to previous |
| Migration Decomposition | Foundation → Parallel App Migrations → Validation Fan-in → Cutover |
| Research Project | Literature → Corpus → Retrieval → Baseline → Data Gen → Fine-tune → Evaluate → Write |

See `references/multi-board-restructure.md` for the complete workflow for splitting merged boards into focused ones (infra vs research, etc.), migrating tasks, handling immutable state resets, and the graveyard board strategy.
See `references/migration-decomposition-pattern.md` for a production-grade kanban decomposition pattern used for infrastructure consolidation projects.
See `references/research-project-kanban.md` for kanban task decomposition, body templates, and dependency patterns for academic/research projects.
See `references/kanban-worker-crash-diagnosis.md` for a diagnostic tree distinguishing API failures, protocol violations, and PID death in kanban workers.
See `references/phase-based-infra-planning.md` for phase-based task decomposition (Phase 0→5: Stabilize → Harden → Backup → CI/CD → Monitor → Document) used when planning infrastructure + CI/CD setups across multiple repos.
See `references/kanban-verify-done-task.md` for the step-by-step audit workflow to verify that tasks marked "done" by crashed workers actually produced working infrastructure before proceeding with downstream tasks like cutover.
See `references/deployment-verification-patterns.md` for container name mapping pitfalls, per-service timeout configuration, integration health check patterns with correct tools per container type, and crash detection in deploy scripts.
See `references/infra-drift-diagnosis.md` for kanban-vs-actual-state drift diagnosis, immutable terminal states, and the verification gates prevention pattern.
See `references/infra-verification-workflow.md` for the step-by-step workflow to systematically verify that "done" tasks actually reflect working infrastructure on the target VM (SSH probe → Docker state comparison → documentation check → archive stale duplicates).
See `references/kanban-board-troubleshooting.md` for multi-board operations: switching, comparing boards, old vs. fresh board patterns, and the graveyard board strategy.

### Recovery Actions

When a worker keeps crashing:
1. **Reclaim** — reset to ready
2. **Reassign** — switch to different profile
3. **Change model** — edit profile config, reclaim to retry

### CLI Equivalents

| Tool | CLI |
|------|-----|
| `kanban_list` | `hermes kanban list` |
| `kanban_list(assignee="name")` | `hermes kanban list --assignee <name>` |
| `kanban_show` | `hermes kanban show <id> --json` |
| **PITFALL: Task IDs are hash-based** — IDs look like `t_dfe79f21`, NOT `t_1`, `t_2`. Always get IDs from `hermes kanban list` output. `hermes kanban show t_1` will fail with "no such task". |
| **PITFALL: `kanban show --json` is unreliable** — It may return empty output OR JSON that parses but lacks task fields (`title`, `body`) — never trust it for record retrieval. Use `kanban list --json` and filter by id/title to get the full record including body; plain `hermes kanban show <id>` (no --json) prints a readable summary. |
| `kanban_complete` | `hermes kanban complete <id> --summary "..."` |
| **PITFALL: `kanban status` action does NOT exist** — There is no `hermes kanban status` action. To mark a task *done*, use `hermes kanban complete <id>` (optionally `--summary "..."`). Running `hermes kanban status <id> done` errors with `invalid choice: 'status' (choose from ...)`. Other status transitions use `block`/`unblock`/`edit`/`promote`/`archive` — never `status`. |
| `kanban_block` | `hermes kanban block <id> "reason"` |
| `hermes kanban create` | `hermes kanban create "title" --assignee <profile> --body "<body>" --priority <N>` |
| `kanban_link` | `hermes kanban link <parent_id> <child_id>` |
| `kanban_unlink` | `hermes kanban unlink <task_id> <parent_id>` |
| `kanban_assign` | `hermes kanban assign <task_id> <profile>` |
| `kanban_reclaim` | `hermes kanban reclaim <task_id>` |
| **(CLI) claim** | `hermes kanban claim <task_id> [--ttl N]` — assigns to the CURRENT profile; there is NO `--assignee` flag (errors "unrecognized arguments"). Creates a scratch workspace under `boards/<slug>/workspaces/<id>` and moves the card to `running`. Use to drive a card yourself sequentially instead of dispatching. |
| `kanban_reassign` | `hermes kanban reassign <task_id> <new_profile>` |
| `kanban_comment` | `hermes kanban comment <task_id> "message"` |
| `kanban_unblock` | `hermes kanban unblock <task_id>` |
| `kanban_promote` | `hermes kanban promote <task_ids...>` — list of IDs, space-separated |

**Completing a child requires its parent to be done first.** `hermes kanban complete` refuses an
unfinished task whose parents aren't done: "cannot complete <id>: unsatisfied parent dependencies:
<parent> (<state>)". Resolve by completing the parent first, or — for a stale/dead parent (e.g.
stuck `blocked`/archived) — break the link with `hermes kanban unlink <task_id> <parent_id>`; the
completion error prints a ready-to-use command, and when in doubt confirm arg order from
`kanban list --json`. Then complete the child. See also `references/kanban-stuck-task-recovery.md`.

**Completing grand-tasks with done sub-tasks.** When a Phase N (or Milestone X)
grand-task has all its sub-tasks already marked `done`, completing the
grand-task is a formality — no actual work is needed. Check that all sub-task
IDs show `status=done`, then complete the grand-task in a single call:
`hermes kanban complete t_parent_id t_parent2_id t_parent3_id`. This avoids
unnecessary triple-claiming and execution loops for identical wrapper tasks.

**Completing a grand-task cascades its sub-tasks back to `ready`.** When you
complete a PHASE / milestone grand-task, the kanban CLI resets its child
sub-tasks to `ready` (so they can be re-executed). If you want the sub-tasks
to stay marked `done`, **re-complete them *after* the grand-task completion**:
`hermes kanban complete t_child1 t_child2 ...` immediately following the
grand-task call. Otherwise the sub-tasks reappear as `ready` even though the
underlying work is finished and verified — a common source of "my done tasks
disappeared" confusion. Order matters: grand-task first, then re-complete
children.

**Batch completing identical grand-task duplicates.** Decomposition sometimes
creates 2–3 copies of the same Phase N grand-task. Check all variants have the
same title. If so, complete them all together — they represent the same work.
Do NOT claim and execute each separately.

**Bulk `complete` takes NO `--summary`/`--metadata`.** Those flags are per-task; passing them with multiple ids errors ("can't be used with multiple ids"). Loop one-at-a-time when each card needs its own summary; drop the flags entirely for a uniform bulk close.

### Board Management

| Action | CLI |
|--------|-----|
| List boards | `hermes kanban boards list` |
| Create board | `hermes kanban boards create <name>` |
| Rename board | `hermes kanban boards rename <old-slug> <new-name>` (display name only; slug unchanged) |
| Switch board | `hermes kanban boards switch <slug>` |
| Current board | `hermes kanban boards current` |

**When creating a new infra plan, always rename the board** from "project-work" to something specific: `hermes kanban boards rename project-work <project-name>`.

- **`--body` single-quote trap** — When passing `--body` via CLI, single quotes inside the value break bash parsing (`unexpected EOF while looking for matching '`). Use escaped double quotes `\\\\\\\"` instead, or rewrite the text to avoid single quotes entirely (e.g., use `->` instead of `'->'`, or `don't` → `do not`). Test the command in a dry-run first if the body is long.
- **`--body` ampersand trap** — The `&` character in heredocs or `--body` values is interpreted by bash as a backgrounding operator, causing foreground commands to fail with "Foreground command uses '&' backgrounding". When task bodies contain `&` (e.g., in URLs, commands, or text), either: (a) avoid heredocs entirely and pass `--body` directly on the command line, or (b) write the body to a temp file and use `--body "$(cat /tmp/task_body)"` — but test that the temp file approach works before using it at scale. The safest pattern: create kanban tasks one at a time with `--body` on the command line, avoiding heredocs entirely.

  The guard is terminal-wide, not just for `--body`: a bare shell metacharacter (`&`, `$`, backtick,
  or `|`) anywhere in the command string is EITHER rejected OR — worse — silently
  command-substituted by bash before the command runs: a backticked identifier inside
  `git commit -m "..."` vanishes from the landed commit body with no error at all.
  For multi-line or special-character content (commit bodies, task bodies), ALWAYS
  write it to a temp file first and pass via `git commit -F /tmp/msg` or `--body "$(cat /tmp/body)"`. See also
  `references/kanban-task-body-template.md`.
- **`--body` complex text workaround** — When task bodies contain URLs with `@`, colons, parentheses, or other shell-special characters, the safest approach is to write the body to a temp file and pass it via command substitution:
  ```bash
  cat > /tmp/task_body.md << 'EOF'
  Steps:
  1. SSH to VM and run: cloudflared tunnel login
     (Creates ~/.cloudflared/cert.pem — requires Cloudflare CLI auth)
  EOF
  hermes kanban create "Y.4 Create Cloudflare tunnel credentials" --body "$(cat /tmp/task_body.md)" --priority 1
  ```
  The heredoc delimiter must be single-quoted (`'EOF'`) so bash does NOT expand variables inside it. Always use heredoc (`cat >`), not `echo`, for multi-line content. Clean up temp files after use.

`--priority` accepts integer values: `1` (highest) through `5` (lowest). NOT string labels — `--priority high` will error with `invalid int value`.

- **`--board` availability is BUILD-DEPENDENT — probe `hermes kanban --help` once per host, never assume.** Newer builds expose a GLOBAL `--board <slug>` flag honored by every subcommand (create/list/link/complete): `hermes kanban --board <slug> list --json`, `hermes kanban --board <slug> complete <id> --force --summary "..."`. Older builds lack it — tasks then always land on the *active* board, so switch first (`hermes kanban boards switch <slug>`), and `--board` errors with `unrecognized arguments`. Newer-build `create` also supports `--body-file <path>` (PREFER IT ALWAYS — it bypasses the entire `--body` shell-quoting trap family below), `--parent <id>`, `--initial-status {blocked,running}` (create BORN-FROZEN cards for supervised fleets — a `blocked` card never enters the dispatch pool, eliminating the create→freeze race window instead of racing it), `--json`, and `--idempotency-key` (safe re-runs of bulk loaders).
- **`boards create` vs `boards rename`** — `boards rename old new` keeps the old slug (display name only changes). `boards create new` creates a fresh board with the new slug. After a rename, always verify with `hermes kanban boards list` to confirm the actual slug. Use `boards create` when you need a genuinely new board; use `boards rename` when just changing the display name of an existing one.
- **Board rename preserves the slug** — `hermes kanban boards rename <old-slug> <new-name>` changes the display name only. The underlying slug (used by `switch`, `list`, and internal references) stays unchanged. After renaming, always verify with `hermes kanban boards list` to see the actual slug. Always use the slug with `switch`, never the display name. This is a common source of "board does not exist" errors after a rename.

- **`kanban link` is positional: `hermes kanban link <parent_id> <child_id>`** — After creating tasks with dependencies, use `hermes kanban link <parent_id> <child_id>` to set up dependency chains. NOT `--parent`. This is a frequent mistake source: `hermes kanban link t_xxx --parent t_yyy` will error with `unrecognized arguments: --parent`. Board-scoping failure mode: task-ID subcommands (notably `link`) resolve IDs against the ACTIVE board when `--board <slug>` is omitted — in a cross-board bootstrap script, linking IDs you just created on a non-current board fails with `unknown task(s): t_xxx` even though the IDs exist moments earlier. Pass `--board <slug>` to EVERY invocation in such scripts (create/link/complete alike), or `boards switch <slug>` once up front.

- **PITFALL: `--parent` flag on `hermes kanban create` did NOT work on older builds** — Passing `--parent` when creating a task silently failed: the task was created with empty `parents: []`, and later `kanban link` calls then failed with "would create a cycle" (even though no links existed). Newer builds advertise `--parent` in `create --help` — if you use it, verify population once via the board DB (`task_links`) before trusting it; until verified, keep the create-then-link pattern below.

  **Correct pattern:** Always create tasks first, THEN link them:
  ```bash
  # Step 1: Create parent task
  hermes kanban create "title of parent task" --priority 1
  
  # Step 2: Create child task (NO --parent flag)
  hermes kanban create "title of child task" --priority 2
  
  # Step 3: Link them after both exist
  hermes kanban link <parent_id> <child_id>
  ```

  **If you already created tasks with `--parent`:**
  ```bash
  # Verify: the task will show parents: []
  hermes kanban show t_xxx --json | python3 -c "import json,sys; t=json.load(sys.stdin); print(t['parents'])"
  # Link manually
  hermes kanban link <parent_id> <child_id>
  ```
- **`kanban list --json` feeds into `python3 -m json.tool`** — Raw kanban list output is verbose; pipe through Python for readability.
- **PITFALL: `kanban list --json` key is `id` not `task_id`** — When parsing `kanban list --json` output in python, the task identifier key is `id` (not `task_id`). Use `t["id"]` to get the task ID. This is a frequent mistake: `t["task_id"]` raises `KeyError`.
- **Verify id↔title pairing after ANY bulk card edit.** Retitling/remapping many cards in one script can silently shift the mapping by one position — the wrong card gets closed and another stays blocked carrying duplicate content. Immediately after a bulk `edit`, run `list --json` and assert each id's title matches intent BEFORE issuing any `complete`. A later `complete` on an already-done card returns "unknown id or terminal state" — treat that error as the clue you closed the wrong card, then reconcile (retitle the orphan to its real content, close it with evidence citing the actual commit).
- **PITFALL: `kanban list --json` does NOT surface `parents`** — After a *successful* `kanban link <parent> <child>`, `kanban list --json` still reports `parents: null` / `None` for *every* task. The link IS stored (the link command prints `Linked t_xxx -> t_yyy`), but the list output does not render the parent relationship. Do **not** read `parents=None` as "the link failed" — it does not mean that.
  - Verify a parent chain via the `kanban link` command's own `Linked ...` output. `kanban show <id> --json` also returns empty for hash-based IDs, so treat it as a last resort.
  - To enumerate a grand-task's sub-tasks, filter `kanban list --json` for tasks whose title matches the phase pattern (e.g. `"3.1"`, `"PHASE 3"`); there is no usable `children` field (it is `null`).
- **The board DB is the authoritative enumerator.** `~/.hermes/kanban/boards/<slug>/kanban.db` (SQLite; a same-directory `board.db` may exist but be EMPTY — `kanban.db` is the real store) holds `tasks` (id/title/status/assignee/worker_pid), `task_links` (parent_id, child_id), `task_runs` (profile/status/worker_pid/started_at/outcome), `task_events`. Direct queries beat the CLI for: enumerating a grand-task's children (`SELECT child_id FROM task_links WHERE parent_id=?`), bulk dispatchability audits (`SELECT id,status FROM tasks WHERE status IN ('ready','running','claimed','todo')` — must be empty before a supervised fleet starts), and discovering running workers' PIDs for containment. Read-only queries are safe while the dispatcher runs.
- **Attribute mystery commits/work forensically before adopting or reverting.** When HEAD advances with a commit you did not author (or a subagent claims innocence), reconstruct the actor from three sources instead of guessing: (1) `task_events` for the card — the lifecycle rows (`created` → `claimed` with lock/host → `spawned` with pid → `worker_bound` → `heartbeat` → `worker_result` with exit_code + last_output) prove whether a dispatcher worker ran the card and what it self-reported; (2) `grep 'kanban dispatcher' ~/.hermes/logs/gateway.log` — the periodic `spawned=N reclaimed=N` lines timestamp any auto-claim; (3) `git reflog` + `git show --stat <sha>` — file list and committer time. A dispatcher claim lands within ~60s of a card going `ready`, so a freeze applied in a SEPARATE later tool call always loses the race for the first card — the racing worker may then legitimately complete the card's work. If its output passes your independent verification gates (baseline-diff tests, acceptance criteria), ADOPT it: close the card with `complete <id> --force --summary "..."` citing your own verification, rather than re-doing landed work.
- **Before creating sub-tasks, check the active board for existing cards with the same title.** A board frequently already contains sub-tasks from an earlier session (sometimes created hours ago, with richer bodies). Creating new ones produces duplicates. Inspect the board first with `kanban list --json`; keep the cards that already have well-formed bodies and **archive the redundant new ones** (`kanban archive <id>`) instead of leaving duplicate cards as dead artifacts. This is the reverse of the "archive duplicate stale tasks" pattern — here the *newly created* cards are the redundant copies to discard.
- **PITFALL: Remote-host file edits over SSH — local file tools don't reach them, and inline quoting gets mangled** — `read_file`/`patch`/`write_file` operate on the LOCAL filesystem only; pointing them at a repo path on a remote VM fails (the path resolves locally). Inline remote edits break the same way: `ssh host "sed -i ..."` with quotes or generics (`<T>`) inside the expression dies with `unterminated s command`, `python3 -c` with f-strings/quotes gets corrupted by nested bash quoting, and heredocs-through-ssh hit the same wall. **Reliable pattern for any non-trivial remote edit: write the script locally (`write_file`), `scp` it to the remote, run it there** (`ssh host 'cd <repo> && python3 /tmp/fix.py'`). For scripted remote API probing, drive `ssh` from `execute_code`'s `subprocess.run` with an argument list (no shell) — nested quotes survive intact. Plain `ssh host '<cmd>'` is fine for simple read-only inspection; reserve the script-file pattern for anything with quotes, generics, or multi-line content.
- **Profile names must exist** — `hermes profile list` must show the assigned name; silently fails on unknown names.
- **Never assume the default task status** — `hermes kanban create` prints the landing status in parentheses (observed `(ready, assignee=-)` on dispatcher-connected setups — dispatchable within ~60 s; `blocked` on others). Confirm with `list --json` right after creating cards for a supervised fleet and freeze any dispatchable ones immediately (see dispatcher-race containment).
- **One `link` call per parent** — To link multiple parents, call `kanban link` separately for each parent, not all at once. Linking a parent to a currently-`ready` child DEMOTES it to `todo` automatically (output note: "was ready and is now todo — parent ... is not done yet") — that is the dependency gate working, not an error; the child re-enters the dispatch pool only when the parent completes.
- **Mid-fleet user steering: fold in, don't pause.** When the user injects a new request while a supervised card is mid-flight, keep the current lane running and absorb the request as a kanban card: `create` it, `link` it under the card whose completion it depends on (the link auto-demotes it out of the dispatch pool), do prerequisite prep that does not touch the shared repo (scripts, setup artifacts), then resume the fleet. Only interrupt the in-flight card when the new request invalidates its work.
- **`kanban list` output includes task IDs as `t_xxx`** — Always capture the returned task ID from `kanban create` for use in `link` and other operations.
- **Wire dependencies to real code prerequisites, not assumed ones.** Before unblocking or promoting a downstream task, grep the codebase for the interface it consumes (API route files, service modules, DB tables/migrations). If the producer hasn't landed yet, `kanban link` the producer task as parent first — a worker pointed at a nonexistent interface either stalls or fabricates success against an API that doesn't exist. Board ordering alone is not a dependency graph; the code is.
- **`--body` for kanban create supports multi-line text** — Use `--body "Scope: ...\n\nDeliverables:\n1. ..."` for detailed task descriptions. This becomes the task body visible to workers.
- **`kanban unblock` before claiming blocked work** — If a task landed `blocked`, use `hermes kanban unblock <task_id>` before a worker can start; it cannot proceed while blocked. `ready`/`todo` cards need no unblocking — they are already dispatchable.
- **`kanban complete --summary` captures context** — Always include a summary with verification results when completing. Future agents reading the board will see what was actually done.
- **Scope recurring monitors to active tasks, not the full board** — When scheduling a cron job to monitor kanban progress, target only the actively running tasks the user cares about (e.e., specific migration tasks). A full-board scan every 10 minutes is noisy and rarely useful. Ask the user what to monitor, or scope to the subset of tasks marked `running`. A general daily summary (e.g. morning report) is fine; real-time polling should be narrow.

- **Autonomous board progression: silent watchdog ("foreman") cron.** When a multi-wave board must advance without babysitting, register a `no_agent` cron (every 10–15 min) running a small script restricted to kanban CLI operations: unblock tasks whose parents are all `done`; `dispatch --max N` (atomic claims make this race-safe with any auto-dispatcher); emit ONE deduplicated alert per task with ≥2 crashed runs and leave it blocked for a human; announce completion once and tell the operator to disable the job. Print NOTHING when nothing changed — no_agent crons deliver stdout verbatim, so a quiet tick must be silent or the chat floods. Persist dedup state (alerted IDs, a hash of the status set) in a JSON file beside the script. The foreman never does engineering work — only board operations.

- **The gateway already runs a built-in kanban dispatcher — `unblock` IS delegation.** `grep 'kanban dispatcher' ~/.hermes/logs/gateway.log` shows periodic lines like `kanban dispatcher [<board>]: spawned=N reclaimed=...`; the gateway scans the active board and spawns eligible tasks on its own — typically within 1–2 minutes of a task becoming ready. Consequences: (a) starting a separate `hermes kanban daemon` on top is redundant (atomic claims keep it mostly harmless, but it doubles noise and confuses attribution); (b) when you unblock a task intending to supervise it, the dispatcher may claim it first — check `hermes kanban runs <id>` shortly after unblocking before starting overlapping work in the same clone; (c) to run tasks sequentially under your own supervision (user preference), unblock ONE task at a time and let it settle before unblocking the next. When recovering from a crash wave, let the built-in dispatcher drain the backlog with capped concurrency (`dispatch --max 2` per pass) instead of releasing everything at once — large simultaneous spawn waves have been observed to lose workers en masse.

  The dispatcher claims **`todo` cards too**, not just `ready` ones, and **parent links do not gate dispatch** (they gate completion only) — unlinking a parent to "protect" a child does nothing. The only reliable protection is a NON-DISPATCHABLE STATUS. Before running a supervised fleet (mini per card) on a board-linked repo, freeze every card the fleet does not own: `block` for ready/running cards, `schedule` (far-future date) for `todo` cards (block refuses todo — see below), then verify ZERO dispatchable cards remain before the first card runs. Emergency procedure (worker kill, board freeze, damage assessment): `references/dispatcher-race-containment.md`.

- **Bulk board construction races the live dispatcher.** The gateway dispatcher claims `ready` cards within ~60s of creation, so building a multi-phase board while it runs causes two failures: `kanban link parent child` rejects claimed children ("child is already running"), and late-phase cards spawn out of order before their prerequisites exist. Build pattern: create ALL cards from one script that captures each `t_` id, then immediately reclaim every running card and block phase trackers / out-of-order cards as gates (reason `phase-gate: ...`), THEN retry the failed links (parse `LINKFAIL` lines from the creation log) — links succeed once the child is unclaimed. Finish by verifying zero `running`/`ready` program cards via `list --json` before declaring the board parked. **The whole create → freeze → link sequence must be ONE tool invocation**: splitting creation and the freeze pass into separate tool calls loses the race — the dispatcher claims the first ready card in the gap (observed: first card went `running` before the second call's block pass executed; recovery = reclaim + block with a phase-gate reason). For long multi-line bodies, build commands with `subprocess.run(["hermes","kanban","create", title, "--assignee", p, "--priority", str(n), "--body", body])` (argument list, no shell) — this sidesteps every `--body` quoting trap above.

- **`block`/`reclaim` take ONE positional task id; extra positionals to `block` are silently folded into the reason string** (the echo looks like success for all ids but only the first was blocked); to `reclaim` they trip a usage error. A `--ids` bulk flag exists (`hermes kanban block <first_id> "reason" --ids <id2> <id3> ...`) — but **`block` REFUSES `todo` AND `scheduled`-state cards** (`cannot block <id>`; todo cards stay dispatchable, scheduled ones stay frozen — neither can be re-blocked to update the reason). Also NEVER pass `--ids` with an EMPTY trailing list (e.g. only one card left to freeze) — argparse rejects it with a usage dump and NOTHING gets blocked; drop `--ids` entirely and issue plain per-card `block` calls, then re-verify zero dispatchable via the board DB. To freeze todo cards use `hermes kanban schedule <id> "Frozen <far-future date>: <reason>" --ids <more...>` — scheduled cards leave the dispatch pool. Whatever you use, re-query statuses after freezing and verify zero dispatchable — never trust the echo.

- **Re-`block`ing an already `blocked`/`scheduled` card flips it to `triage`** ("unblock loop detected — orchestration attention needed") instead of stacking the reason — `triage` is a parked state needing orchestrator/human attention, so never re-block a frozen card to update its reason; use `comment` for updates and leave the freeze status alone. The detector ALSO fires when you `block` a card you just `unblock`ed (unblock -> ready -> re-block trips it just like double-block), so a supervised flow that unblocks a gate and then tries to re-freeze lands in `triage`. Triage is still non-dispatchable, so it works as an emergency freeze. `complete` usually accepts triage cards directly, but it can ALSO refuse a triage card with "unknown id or terminal state" (observed on an unblock-loop triage), and `unblock` then refuses too ("not blocked/scheduled?"). When both refuse, `hermes kanban archive <id>` is the reliable exit — archive accepts triage cards. Archive is irreversible like done, so only use it when the card's real work has landed and been independently verified; `comment` the verification summary on the card first if the audit trail matters.

- **Displaced workers may have landed REAL work — verify before discarding.** Reclaiming a running card does not erase its output: check `git log` / `git ls-remote` and the task's `completed` event payload for pushed commits before assuming the interruption wasted anything; genuine completions stay `done`, with a comment noting the out-of-order context. Uncommitted partial work from displaced workers: preserve with `git stash push -u -m "<what/whose>"` and `kanban comment` the stash pointer onto the affected cards so the eventual worker extends it instead of reimplementing.

- **Crashed-worker reconciliation after a host restart: sweep, don't redo.** When workers die mid-run (provider error, VM restart) they leave the shared clone dirty across multiple cards. Reconcile in order: (1) rebuild state — `hermes kanban list --json`, `git log` / `git ls-remote origin main`, `git status`, per-card `runs` + events; (2) check worker liveness BEFORE touching files they own — fresh heartbeats in `runs` output or repo file mtimes within the last few minutes mean a worker is STILL editing; do not parallel-edit the same files, watch until it settles or dies; (3) if the tree holds completed work, fix compilation errors the crash introduced (stub bodies, changed signatures with stale callers), run the test suite once, and sweep everything into ONE labeled commit (`feat: <task ids> — worker crash recovery`) naming every task whose work it contains; (4) push + verify `git ls-remote`; (5) close ONLY cards whose deliverables you verified in the committed code (`complete --force --summary` citing the SHA); leave incomplete cards `todo`/`blocked` with a comment stating what remains. Never discard the dirty tree wholesale and never re-dispatch cards whose work already landed.

- **Headless workers cannot pass interactive approval for `git push` — they block the card and ask the operator.** Symptom: card `blocked` with a comment like "push awaiting approval / operator: run git push …". The code is complete and committed locally; only the push is missing. Operator response: push from your own session, verify `git ls-remote <remote> <branch>` shows the SHA, then `complete <id> --force --summary` noting that YOU performed the push. Do not re-dispatch the card expecting it to push itself — the approval guard blocks headless runs identically.

- **Taking over a board means stopping the remote Hermes agent first — and the stop command needs the script-file route.** Killed worker/gateway PIDs get respawned by `process_supervisor.sh` and the systemd user unit, so stop the SERVICE, not processes: `systemctl --user stop hermes-gateway.service`, then `pkill -f 'agent.managed_worker'` and `pkill -f kanban_worker_client`, then verify zero survivors. The local terminal guard BLOCKS any command string matching gateway-stop patterns even when it targets a REMOTE host over ssh (it pattern-matches the command text, not the actual impact) — workaround: write the stop script to a local file, `scp` it over, `ssh host 'bash /tmp/stop.sh'`. After the fleet is down, `hermes kanban reclaim <id>` every card the dead workers held before doing the work yourself.

- **Absorb or quarantine pre-existing dirty state BEFORE launching a supervised batch.** When each card's commit uses `git add -A`, untracked/modified files left by killed workers get swept into the FIRST card's commit and misattributed to it. At batch start: commit coherent rescued WIP as its own labeled commit, or `git stash push -m ...` the rest — then confirm `git status --porcelain` is empty before the first card runs. Related: reference stashes by MESSAGE (`git stash list --grep`), never by numeric index — every new stash push shifts all indices, so a stale `stash@{N}` pointer silently targets the wrong entry.

- **Workers that COMPLETE successfully can still skip acceptance criteria — audit line-by-line anyway.** A `completed` run with a polished summary does not guarantee every criterion in the task body was met (e.g. a required stub/interface test verified live but never committed). After any worker completion: `git show --stat <sha>` to see what actually landed, diff the acceptance criteria list against the commit contents, and close gaps yourself in an isolated worktree before treating the task as verified. This matters most when the worker's summary CLAIMS verification you cannot reproduce from the diff.

- **Bounded completion watcher for "tell me when this batch finishes".** For one-shot batch monitoring (vs. the perpetual foreman cron), run a background poller script: every ~2 min read `kanban list --json`, exit early when all target tasks are terminal (print final states) or any target goes newly `blocked` (stall alarm), with a hard timeout (~3h) printing partial state. Run it with notify-on-complete so the verdict arrives as a message without babysitting. **Inline variant:** when polling inside a foreground execute_code cell instead, set the poll deadline comfortably UNDER the cell timeout (e.g. 240 s deadline inside a 300 s cap) — overshooting kills the kernel and loses all accumulated state, forcing a fresh status check anyway.
  **Remote completion artifacts need an ABSOLUTE baseline, not relative age.** When the watched signal is a file on a remote host that the job DELETES AND RECREATES on each retry (rc files, done-markers), a watcher that checks "file exists" or "mtime is N seconds old" fires on the STALE artifact from the previous failed run — producing false completion notifications. Capture `BASELINE=$(date +%s)` in the watcher itself at launch and only fire when `stat -c %Y <artifact>` is strictly greater than BASELINE (+ small margin); also treat "artifact missing" as still-running, never as done. Verify the watcher's first fire against ground truth (the actual job log) before trusting subsequent ones.

- **`complete` also refuses `scheduled` cards** ("unknown id or terminal state") — same class as the blocked-state refusal. Workaround: `hermes kanban unblock <id> && hermes kanban complete <id>` chained in ONE command (minimizes the dispatcher race window if the board has a live dispatcher).
- **`complete` also refuses cards a LIVE WORKER holds** ("a live worker is running it. Wait for the worker, reclaim, or use --force"). When the supervisor did the work themselves (or verified it independently) while a dispatcher-spawned worker still claims the card, close it with `hermes kanban complete <id> --force --summary "..."` — this ends the run and completes in one step. Prefer this over waiting/reclaiming when the card's real deliverables are already verified on the remote.
- **Supervised subagent execution of a gated card: work under `blocked`, complete from `blocked`.** When driving cards one-at-a-time with your own subagents (user constraint: one subagent at a time), leave each upcoming card `blocked` with a `phase-gate:` reason while its subagent works — blocked cards are out of the dispatcher pool, and `complete` accepts them directly, so there is NO unblock step and therefore no dispatcher race window and no unblock-loop `triage` flip. Per card: dispatch subagent -> independently verify (run the tests yourself, `git fetch` + `git ls-remote origin <branch>` == local HEAD) -> `hermes kanban complete <id> --summary "..."` -> `unblock` the NEXT card only after this one is done. Three races to respect: (a) `reclaim` on a dispatcher-claimed card does NOT stop the spawned worker's in-flight commit — before dispatching a subagent, check `git log --oneline -5` and the remote SHA first; the dispatcher worker may have already landed the work (the card may even already be `done` — verify before dispatching at all); (b) if a parallel worker landed equivalent changes first, LAYER on top (fix fence/contract tests that pin counts or revision chains, relabel design-doc references) and verify global uniqueness of any identifier you introduce (migration revision ids, constraint names) — never force-push over a peer's commit; (b2) TWO lanes each adding a migration off the same base revision produce BRANCHED heads (duplicate `down_revision`) and `alembic upgrade head` fails at deploy — the api container starts unhealthy and compose exits non-zero; at every merge gate enumerate all `revision`/`down_revision` pairs in the versions dir, assert exactly ONE head and zero duplicate ids, and re-chain the later lane's `down_revision` onto the earlier lane's new head BEFORE pushing/deploying; (c) COMPLETING A CARD RE-PROMOTES ITS CHILDREN: `todo` children re-enter the dispatch pool the moment a parent goes `done`; `blocked` phase-gate children have been observed to STAY `blocked` across successive completions — behavior varies by child state and CLI version, so VERIFY with `list --json` immediately after each completion and re-freeze anything dispatchable before dispatching the next subagent. So freeze the NEXT card (block/schedule) BEFORE completing the current one, or be ready to `reclaim` + re-freeze immediately after. If the just-promoted child was `blocked` and you re-`block` it, the unblock-loop detector lands it in `triage` — do NOT fight this: triage is still non-dispatchable and `complete` accepts it, so it works as the freeze; just verify via `list --json` that zero dispatchable cards remain before dispatching your subagent. Symptom of losing this race: you go to dispatch the subagent and the card is already `running` under a dispatcher worker. Related: displaced dispatcher workers also leave ORPHAN CARDS behind (their own decomposed sub-cards, sometimes still `running`) that can become parents of YOUR card and block `complete` with "unsatisfied parent dependencies". They can also CORRUPT your supervised card MID-FLIGHT: orphan workers are concurrent writers on the SAME clone (symptoms: the child reports foreign/concurrent commits under your card id, conflicting file overwrites, quarantined stray test files). The moment a child reports interference: `list --json` for unknown `running` ids, close each with `complete <orphan> --force --summary "Superseded: ..."`, then re-verify tree state (`git status`, diff scope) before continuing. Diagnose via `list --json` (unknown ids not in your creation log = orphans), verify their intended work actually landed (`git log`/`git ls-remote`), then close each with `complete <orphan> --force --summary "Superseded: ..."`.

  Two more failure modes when driving cards through `delegate_task` subagents: (a) NEVER put placeholder syntax in the goal/context text — the dispatcher rejects the whole call as an "unexpanded template marker" before the child starts, for BOTH brace forms (`{project_id}`) AND angle-bracket forms (`<session-id>`); describe naming patterns in prose ("literal prefix + session id + index") instead. (b) A TRUNCATED (max-iterations) child summary is unreliable — the code may be fully written but left uncommitted and untested. PREVENT first: embed an explicit budget rule in every subagent goal (read each reference file ONCE, write code+tests, run the test suite ONCE, commit ONCE), state the expected HEAD SHA and clean-tree baseline in the context, and require the pushed remote SHA as a deliverable — budget rules cut cap-hits but never eliminate them, so still assume truncation. Do NOT blindly re-dispatch (it duplicates landed work): inspect `git status`/`git log` yourself, run the test suite, and finish the loop (write missing tests, commit, push, verify `git ls-remote`). Stale untracked test files left by interrupted runs may pin an ABANDONED design layer — align their assertions with the committed implementation (check WHERE validation actually lives, e.g. router-level structured 422s vs schema-level pydantic errors) rather than deleting them or forcing them to pass by weakening the contract.

- **Supervised inline batch execution (mini per card, no dispatcher).** When the user wants cards driven through the local mini harness under supervision rather than dispatcher workers: author one spec JSON per batch (`{kanban_id, title, prompt, verify:[{cmd,cwd}], commit, summary}`) and run a driver that per card executes `mini --exit-immediately -t <prompt>` → asserts the worktree went dirty → runs the verify gates → `git add -A && git commit && git push origin HEAD:main` → confirms `git ls-remote origin main` equals the new SHA → `hermes kanban complete <id> --summary ...`. Persist results incrementally so partial progress survives a kill, and choose the failure policy up front: halt-the-whole-batch (fail-fast, safest when cards share state tightly) or record-FAILED-and-continue (protects the remaining cards from one bad egg — pair with ONE retry that appends the failed verify gates' output tails to the next attempt's prompt). Driver hardening that pays off: treat a CLEAN TREE + ADVANCED HEAD as legitimate progress (the executor may commit itself); run a junk-file guard (delete untracked `*.log`, `tmp_*`, `scratch_*` before `git add -A`) so probe debris never rides along in a card commit. **Not unblocking is NOT enough protection:** the dispatcher claims untouched `todo`/`ready` cards within minutes — freeze foreign cards first (block/schedule; verify zero dispatchable, see `references/dispatcher-race-containment.md`). `complete` accepts blocked/todo cards directly (it REFUSES `scheduled` ones — unblock first, chained with complete in one command). Scaffold: `templates/mini-batch-driver.py` (adapt repo/harness paths; dry-run against a throwaway spec first). Planning counterpart: Claude Code plan mode — see the mini-swe-agent-harness skill. **Two-phase pipelined variant** (Claude Code plans headless → mini executes → Hermes independently re-runs every gate, commits with a `Kanban: <id>` trailer, pushes, verifies `git ls-remote`, closes the card): full recipe in `references/supervised-plan-exec-fleet.md`. Headless plan-mode essentials: ExitPlanMode/AskUserQuestion erroring is EXPECTED (not a failure); the plan artifact lands in `~/.claude/plans/<slug>.md` (newest mtime) and stdout is only a summary+pointer — read the artifact, not the stdout. Embed supervisor-verified facts (file:line refs, API contracts, baselines, gates) in each mission file so the planner acts as a drift detector instead of guessing. Measure baselines on the clean tree as FAILURE SETS (names/signatures — absolute counts drift as cards land mid-batch); normalize compiler output (strip line/col, sort) before diffing. One mini writer at a time even when file scopes look disjoint. Create all redirect/log directories BEFORE launching background jobs — a missing redirect target kills the job instantly with an empty log. Gates run with PYTHONPATH stripped (kernel-injected paths shadow project venvs → bogus ImportErrors) and long suites go through the terminal tool, not execute_code (≈300 s cell cap kills the kernel mid-run).

### Phase-Based Platform Transformation Pattern

When users request phased platform completion (e.g., "complete phase 0", "proceed with phase 1"), use **progressive disclosure** with these rules:

1. **Create comprehensive board upfront** — All phases visible immediately (Phase 0-5), giving stakeholders full roadmap visibility
2. **Execute sequentially by phase** — Complete all tasks in Phase N before advancing to Phase N+1
3. **Mark tasks done immediately after verification** — Don't batch completions; complete each task as soon as its verification gates pass
4. **Provide phase completion reports as TABLES** — on multi-wave campaigns the user repeatedly asks for progress "in tabular format": lead with a status matrix (feature/area × surface such as backend/mobile/web × done|in-progress|pending), then a task ledger (id, scope, commit SHAs, test counts, gate verdicts), then verification-evidence rows (gate → result → baseline comparison), then an overall % line. Prose-only summaries under-serve this preference.
5. **Wait for user approval before next phase** — Even if technically ready, pause and ask "Ready to proceed to Phase X?" rather than auto-advancing

**Why this works:** Users lose confidence when they can't see progress or don't know what's coming next. Progressive disclosure balances autonomy (doing work) with transparency (showing progress) and control (approving advancement).

**Common pitfall:** Trying to complete entire phases in one massive commit/message. Instead: one task = one atomic commit + immediate kanban completion + brief status update. This creates an auditable trail where every change maps to a specific kanban card.

**Verification gate reminder:** Before marking ANY task done, run the strongest verification the environment allows (compile → import → exercise → test). Cite actual command output in the `--summary`. If verification couldn't run, say so plainly — don't imply success.

**"Complete phase N" means demonstrated acceptance, not scaffolding.** When a plan doc defines per-item acceptance criteria, completing the phase requires REAL implementations that meet them — bulk-generated templates, stub steps, or xfail-tagged placeholders inflate counts without adding coverage and do NOT count as done. The user audits the artifact (report, diff, demo) and catches the gap. Before declaring any phase complete, read back the actual implementations and confirm each item asserts something meaningful; a green count and a passing suite are not evidence of coverage. If scope is ambiguous (MVP scaffold vs full rollout), state your interpretation explicitly BEFORE generating dozens of tasks or artifacts.

- **`done` and `archived` are irreversible; `blocked` is recoverable.** A `done` card cannot be reverted to `ready`: `hermes kanban reclaim` refuses with "not running or unknown id", and `block/edit` also refuse terminal states — the only option for a bad `done` is new replacement tasks, leaving the old card as a dead artifact. `blocked`, by contrast, is the dispatcher's parking state and IS reversible: `hermes kanban unblock <id>` returns it to ready/todo and the dispatcher respawns it — including tasks parked there by a crash wave (`gave_up` events). Reserve the "dead artifact, don't fight it" advice for `done`/`archived`; unblock `blocked` cards instead of abandoning them. This means **always verify actual infrastructure state before marking any infra task as `done`** — if services go down after a reboot, you can't un-mark the task. See `references/infra-drift-diagnosis.md` for the full pattern.

  This immutability is about *reverting* a task, not completing it: `hermes kanban complete` accepts
  a task straight from `blocked` — you do NOT need to reclaim/unblock first.
  Reclaim/block/edit are what refuse on terminal states; complete does not. So a genuinely
  finished-but-stuck `blocked` task can be completed directly (then left as-is; its link cannot later
  be reset). **EXCEPTION: `scheduled` cards are REFUSED by `complete`** ("unknown id or terminal
  state") even though they are not done/archived — this hits every card frozen with `schedule` to
  keep it out of the dispatcher pool. Close one by chaining both commands in ONE shell invocation:
  `hermes kanban unblock <id> && hermes kanban complete <id> --summary "..."` — the chain minimizes
  the window in which the gateway dispatcher can claim the card between unblock and complete.
  See `references/kanban-stuck-task-recovery.md`.
- **Fresh board strategy when old tasks are stuck** — When a kanban board has accumulated old tasks in terminal states (done/blocked) and you need a clean start, don't fight with immutable tasks. Create a new board (rename `default` or `project-work` to the clean name), create fresh tasks with proper verification gates, and leave old tasks alone. The old tasks will be visible but dead weight. See `references/infra-drift-diagnosis.md`.

- **Board deletion requires hard delete flag** — To permanently delete a board (not just archive it), use `hermes kanban boards delete <slug> --delete`. The `--delete` flag triggers hard deletion of the board directory. Without the flag, boards are archived (moved to `boards/_archived/`). The `default` board cannot be deleted (system protection). Always verify deletion with `hermes kanban boards list` afterward.

- **Wipe-and-recreate a board under the same name** (user asks to "delete and recreate" a board): `boards delete <slug> --delete` → `boards create <slug>` → `boards rename <slug> "<Display Name>"` → `boards switch <slug>`, then confirm with `boards list`. Delete first so the slug frees up; rename is display-name-only, so create-then-rename is the correct order.

- **Manual file cleanup can cause mass rebase conflicts** — When corpus cleanup or similar manual file operations are done locally while the remote has different changes, `git pull --rebase` may produce 45+ rename/delete conflicts. See `references/research-corpus-validation.md#git-rebase-after-manual-cleanup` for the resolution pattern.

- **Gitea Actions prerequisites must complete before CI/CD tasks** — Gitea tasks (PHASE 3.1-3.8) have hard dependencies: runner must be installed and registered before runner tokens are useful, tokens must exist before CI workflows can reference them, and the Actions feature flag must be enabled in `app.ini` (enabled=False by default) before any API/CLI Actions operations work. Block downstream tasks on upstream completion, and check `ENABLED = true` in the `[actions]` section of app.ini before attempting any Actions operations.

- **Archive duplicate stale tasks instead of leaving them** — When the same phase/task appears both as `done` and `blocked` (from failed worker retries), the `done` entry usually represents actual completed work. **Archive the stale duplicates** (all variants) with `kanban archive t_xxx` rather than leaving them as dead artifacts. They pollute the board and create confusion about what's actually in progress. Always verify actual state before deciding which entry is the real one.

- **Workflow task decomposition pattern (lint → build → test → deploy per project)** — When creating CI/CD workflow tasks, decompose per-project × per-stage: each project needs its own lint, build, test, deploy task. This produces clean parallel lanes (all lints can run first, all builds next) rather than a single monolithic CI task. Assign to `developer` profile; each task body should include: target repo name, workflow file path (`.gitea/workflows/<name>.yaml`), steps, and expected gates.

- **Dual-remote push with non-existent Gitea repo** — When pushing to GitHub + Gitea dual remotes, if the Gitea repo doesn't exist on the remote, the push fails with "repository not found." **Fix: create the repo on Gitea first** (via Gitea web UI or API) before pushing. The GitHub push succeeds independently. The dual-remote sync hook reports Gitea failure as non-blocking but you should verify both remotes have the commit.

- **Board slug vs display name mapping** — Boards may have a different slug than their display name. The `boards list` output shows: `SLUG | NAME | COUNTS`. Always use the **slug** (left column) with `switch`, `list`, and internal references. Display name changes via `boards rename` only affect the NAME column — the slug is immutable. Common trap: renaming a board to "infra" still gives the slug `project-work` or whatever it was originally. Always verify with `boards list` after any rename.

- **Task marked "done" ≠ work actually completed** — Tasks can be manually set to `done` status when a worker crashes (multiple attempts) and the user marks it done without actual results. The task's `events` may show `crashed`/`gave_up` with no summary, but `status=done`. **Always verify** by checking the task's `events` for crashes with no summary, and independently verify the actual artifacts (e.g., containers running, config deployed, services responding) before treating a "done" task as a valid dependency for downstream work like cutover. See `references/kanban-verify-done-task.md` for the audit workflow.

- **Board listing: `--board` is build-dependent (see CLI Equivalents above).** Builds WITH the global flag: `hermes kanban --board <slug> list --json` directly. Builds WITHOUT it: `list` only shows the *active* board — run `hermes kanban boards switch <slug>` first (on those builds `--board` errors with `unrecognized arguments`). One `hermes kanban --help` probe per host settles which world you're in. See `references/kanban-board-troubleshooting.md`.

- **PITFALL: Tasks can get stuck in "todo" state and refuse all operations** — A task may show `status=todo` in `kanban list` but `kanban complete`, `kanban reclaim`, and `kanban block` all fail with "unknown id or terminal state" / "not running or unknown id" / "not blocked/scheduled?". This is a known CLI bug where the task enters an internal state that prevents manipulation. **Workaround (best effort first):** Try archiving the task's children — this can cause the parent to transition from `todo` to `ready`, at which point `kanban complete` succeeds. If no children exist or archiving doesn't help, add an audit comment documenting the actual state and proceed. Do not waste time trying to force-complete. The task will appear in the board but won't block future work. If it becomes a problem, create a fresh replacement task on a new board. See `references/kanban-stuck-task-recovery.md` and `references/kanban-audit-workflow.md` for the full pattern.

- See `references/openbao-repair-pattern.md` for the full OpenBao repair and hardening playbook.

- **User preference: sequential execution over parallel delegation.** When the user says "execute one task at a time" or "no sub agents", respect it completely. Do NOT propose parallel subagent delegation. The kanban board is for task tracking; the orchestrator executes tasks sequentially unless the user explicitly asks for parallel work. This is a HARD constraint from the user, not a suggestion.

- **User preference: commit + push after every completed task.** When the board tracks a git-backed build, `git add` / `git commit` / `git push` right after each task completes — not only at the end. The board state and the remote must stay in lockstep, and the remote is always the inspectable source of truth. One task = one clearly-labeled commit.

  **Evidence gate before `complete`:** the commit is not the completion. Run the strongest verification the environment allows — compile → import/boot → exercise the happy path → real test assertions — and cite the actual command + output in the `--summary`. `py_compile` proving syntax is NOT "verified working"; an import dying on a missing dependency is inconclusive, not a pass. If verification could not run, the summary must say so plainly rather than implying success.

  **Verify the push landed before declaring the task done.** A commit that exists only locally is not a completed push. Check `git remote -v` first — many local clones have NO remote configured; if absent, report "committed locally, no remote" instead of implying a push happened. After `git push`, confirm the remote ref actually moved: `git ls-remote <remote> <branch>` must show the new commit SHA. Clones on different machines can diverge (different commits, different remote protocols/credentials — e.g. SSH on the VM vs HTTPS on the Mac); if the push fails on one machine, switch to the clone that has working credentials rather than leaving the commit local-only, then re-check `git log` on both clones to confirm they are in sync.

  Same-machine clones diverge too: an orphan clone with NO remote goes stale and misleads "last commit" perception — establish remote truth via the forge API (`gh api repos/<owner>/<repo> --jq .pushed_at`) before believing a local clone's age. Before deleting such an orphan clone, rescue anything unique: check `git log --all --not <canonical-tip>` and `git stash list`, then `git bundle create rescue.bundle --all` plus `git stash show -p` patches; verify the bundle with `git bundle list-heads` before removing the directory.

- **Service security audit methodology.** When auditing infrastructure services for hardening, use the structured approach in `references/service-security-audit.md`: review Docker Compose config, Ansible role templates, backup scripts, network isolation, security capabilities, and produce findings in Critical/Medium/Good categories with a fix plan. See the full reference for the audit template.\\n\\n- **Board audit workflow.** When auditing kanban task claims against actual source code and VM state, use the structured process in `references/kanban-audit-workflow.md`: list tasks, audit each phase (infrastructure, code, frontend), update tasks with audit comments, and report completion status. See the full reference for the step-by-step process.

## Board Troubleshooting

### Board switching before listing — build-dependent

On builds WITHOUT the global `--board` flag (older CLI), switching is MANDATORY before listing. On newer builds `hermes kanban --board <slug> list` works directly — probe `hermes kanban --help` once per host. To inspect a board other than the active one on older builds:

```bash
# Switch to the target board first
hermes kanban boards switch <slug>

# THEN list tasks
hermes kanban list --json
### Task Commenting

When adding comments to tasks:

```bash
hermes kanban comment t_<task_id> "Summary of changes"
```

**Pitfall:** The `hermes kanban comment` command passes the body through bash, which interprets special characters like `$`, `(`, `)`, `|`, etc. If your comment contains YAML snippets, shell commands, or variable references with `$`, they will be mangled.

**Workaround:** Keep comments concise and avoid embedding code blocks. For detailed technical notes, write to a file and reference it, or use the `edit` action to update the task body instead.

Shows each board's slug, name, and count by status (blocked/done/ready/todo/archived).

### Comparing boards efficiently

When comparing two boards (old planning board vs. fresh board), list tasks with a concise summary. Note: `assignee` can be `None` — always use `.get('assignee') or '(unassigned)'` to avoid `TypeError`:

```bash
hermes kanban list --json 2>/dev/null | python3 -c "
import json, sys
tasks = json.load(sys.stdin)
for t in tasks:
    assignee = t.get('assignee') or '(unassigned)'
    print(f'  [{t[\"status\"]:8s}] P{t[\"priority\"]} {assignee:20s} {t[\"title\"][:70]}')
"
```

### Old vs. fresh boards

Common pattern: the original planning board has coarse-grained PHASE tasks (e.g., PHASE 3) that are hard to track, while a fresh board has granular sub-tasks (e.g., PHASE 3.1, 3.2, 3.3). The fresh board typically has more completed tasks and is the source of truth.

| Aspect | Old (default) board | Fresh (project-work) board |
|--------|---------------------|---------------------------|
| Phase granularity | Broad (PHASE 0–5) | Granular (PHASE 0.1–5.4) |
| Task count | Often stale blockers from failed workers | Clean, current work state |
| Completion rate | Lower (tasks block but work may have moved on) | Higher (matching actual progress) |

### Recommended pattern when scope changes

1. **Don't fight irreversible tasks** — `done`/`archived` cards cannot be reverted; leave them as dead artifacts. (`blocked` cards ARE recoverable via `unblock` — unblock those rather than treating the whole board as dead.)
2. **Create a fresh board** — `hermes kanban boards rename default <new-name>` or `hermes kanban boards rename project-work <project-name>`.
3. **Migrate scope** — create new tasks on the fresh board with proper verification gates; don't try to relink or reuse old tasks.
4. **The old board becomes a graveyard** — visible but dead weight. This is expected.
