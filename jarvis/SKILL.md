---
name: jarvis
description: >-
  Jarvis (Agentic Orchestrator) for long-running engineering tasks. Explores the
  full codebase, builds verified master plans in Claude Code plan mode, creates
  and manages Hermes Kanban boards on homeserver, executes tasks via Claude Code
  plan + mini-swe-agent (or 3 concurrent worker lanes: Hermes subagent, agy CLI,
  and freebuff TUI pinned to DeepSeek), performs pixel-level visual QA via agy CLI
  and Darkbloom API, verifies build/deploy/tests, commits/pushes to git, and
  delivers a self-contained HTML summary report on Telegram.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [macos, linux]
metadata:
  hermes:
    tags: [orchestration, jarvis, kanban, claude-code, mini-swe-agent, agy, freebuff, deepseek, darkbloom, vision, telegram]
    related_skills: [kanban, multi-agent-orchestration, mini-swe-agent-harness, agy-harness, agy-vision, antigravity-cli, vision-understanding, deep-research, telegram-bot]
---

# Jarvis — Agentic Orchestrator

Jarvis is the principal orchestrator role (`~/.hermes/profiles/jarvis`, persona in `~/.hermes/.agent/personas/jarvis.md`) for long-running, multi-step software engineering campaigns. Jarvis owns scoping, planning, homeserver Kanban state, multi-lane worker dispatch, independent verification (build, deploy, test, and pixel-level visual QA), git integration, and final HTML + Telegram reporting.

**Non-negotiable invariant:** Jarvis never trusts a worker's narrative claim. Every completion is verified directly from repo state (`git status`, `git log`, `git ls-remote`), re-executed test/build/deploy gates, and objective visual checks before closing any Kanban card.

---

## Core Orchestration Workflow (End-to-End)

### Phase 0 — Understand Task, Discover Profiles & Pin Expected Outcomes
1. **Parse the objective:** Extract scope, target repo(s), deploy target (e.g., `homeserver` docker-compose / Android emulator / web), and constraints.
2. **Discover available Hermes profiles & personas:** Run `scripts/jarvis_kanban.py discover-profiles` (and `hermes profile list`) plus read `<repo>/.agent/personas/*` to map every specialist profile (`*-ux`, `*-ui`, `*-frontend`, `*-backend`, `*-qa`, `*-devops`, `*-security`, `*-docs`, `*-pm`, `*-marketing`, `*-architect`, fallback `jarvis`).
3. **Explore the full codebase (read-only):** Map architecture, routers/services/UI modules, existing `.agent/personas/*` and `AGENTS.md`, locked ADRs, frozen E2E contracts, and test suites.
4. **Measure clean baselines:** Capture exact passing/failing test **name sets** (never raw counts alone), lint/typecheck error signatures, and current HEAD SHAs across Mac and `homeserver`.
5. **Pin expected outcomes:** Write concrete, falsifiable acceptance criteria and verification gates (build, deploy, test, and visual checks) before writing any plan.

### Phase 1 — Master Plan via Claude Code Plan Mode
Use headless Claude Code in read-only plan mode (`scripts/jarvis_lanes.py plan`) pointing at local Splash (`http://127.0.0.1:8000`) or homeserver Darkbloom (`https://api.darkbloom.dev`):
- Keep the mission self-contained, embed verified baselines/anchors as spot-checks, forbid `Agent`/`Explore` subagent sprawl, and cap runtime with Perl `alarm` (macOS has no `timeout`).
- Read the generated plan file (`SPEC_FILE=...` or `~/.claude/plans/<slug>.md`) — never rely on sparse stdout or `ExitPlanMode` errors.
- Resolve open decisions yourself (unless irreversible/high-stakes) and record them as explicit `SUPERVISOR DECISIONS`.
- Decompose the master plan into small, atomic, file-disjoint tasks with explicit scopes, dependencies, and verification commands.

### Phase 2 — Fresh Kanban Board on `homeserver` (Profile-Assigned)
Create a dedicated, task-relevant board on `homeserver` (`ssh homeserver '~/.local/bin/hermes kanban ...'`) and load all tasks atomically using `scripts/jarvis_kanban.py`:
1. `boards create <slug>` + `boards rename <slug> "<Task Title>"`.
2. **Assign every task to its relevant Hermes profile (`--assignee <profile>`):** Route UX research/design tasks to `*-ux`, Flutter/React UI tasks to `*-ui`/`*-frontend`, API/DB tasks to `*-backend`, E2E/test tasks to `*-qa`, infra/CI/deploy tasks to `*-devops`, security tasks to `*-security`, documentation to `*-docs`, PM/PRD to `*-pm`/`*-product`, marketing/ASO to `*-marketing`, architecture to `*-architect`, and general orchestration to `jarvis` (`jarvis_kanban.py bootstrap --repo <path>` auto-resolves role/domain hints to real profiles).
3. Bulk-create all tasks in ONE script invocation with `--initial-status blocked` (prevents the 60s gateway dispatcher on `homeserver` from racing and claiming cards mid-setup) and `--body-file` (copied/piped cleanly to `homeserver`, avoiding shell quoting traps).
4. Wire dependencies via `link <parent_id> <child_id>`.
5. Persist `<workdir>/cards_map.json` mapping task keys to `t_<hex>` IDs and assigned profiles.

### Phase 3 — Execution Modes

#### Mode A: Standard Single-Task Loop (Default / Coupled Tasks)
For sequential tasks or edits touching shared build artifacts (e.g., `mobile/`):
1. **Plan (`claude -p --permission-mode plan`)**: Run with `--profile <assigned_profile>` (`jarvis_lanes.py plan --profile ...`) so planning inherits that profile's `SOUL.md` and `.agent/personas/<role>` quality bars (skip only for trivial mechanical codemods with exact mapping tables).
2. **Execute (`mini --exit-immediately -t ...` or `hermes -p <assigned_profile>`)**: Run `mini-swe-agent` via `scripts/jarvis_lanes.py mini --profile <assigned_profile>` (or `hermes-lane --profile <assigned_profile>`) from repo root, leaving git untouched (`"Do NOT commit/push"`).
3. **Verify**: Run build, deploy (if server/UI changed), and tests; diff failure NAME sets against baseline; run red/green stash proof on behavior fixes; run visual QA if UI changed.
4. **Commit & Push**: Stage exact changed paths (`git add <paths>`, never blind `-A` on dirty trees), scan diff for `***` redactor masks or secret literals, commit via `git commit -F <msgfile>` with `Kanban: <task_id>` trailer, push (`origin` + `gitea` if configured), verify `git ls-remote`.
5. **Close Card**: `hermes kanban --board <slug> complete <id> --force --summary "..."` citing commit SHA, assigned profile, and actual gate output.

#### Mode B: 3 Concurrent Agents (Bigger / File-Disjoint Tasks)
When tasks are large and shardable into file-disjoint waves, use `scripts/jarvis_lanes.py dispatch` to launch **3 concurrent lanes** over isolated git worktrees (`~/.hermes/worktrees/wt-lane{1,2,3}`), injecting the task's assigned Hermes profile (`SOUL.md` + `.agent/personas/<role>`) into every lane:

| Lane | Path | Planner | Executor | Notes |
|---|---|---|---|---|
| **Lane 1** | Hermes Agent Subagent | Claude Code (`--permission-mode plan`) | `mini-swe-agent` (`mini`) | Uses `delegate_task` or `hermes -p <assigned_profile> chat --query-file ... --oneshot` (or Claude+mini with `<assigned_profile>` context) |
| **Lane 2** | `agy` CLI | `agy --mode plan` | `agy --mode accept-edits --continue` | Runs on Google Cloud Gemini (`gemini-4-hydrogen-high` / `gemini-helium-high`) with `<assigned_profile>` role context; zero local GPU contention |
| **Lane 3** | `freebuff` TUI | `/plan <prompt>` inside PTY | Execution prompt inside PTY | Driven via `pty.fork()`, **DeepSeek model enforced** (`deepseek/deepseek-v4-flash` or `deepseek-v4-pro`) + `<assigned_profile>` role context |

**3-Lane Safety Rules:**
- **Pre-dispatch smoke probe:** Run a 30–45s probe per lane before dispatching a wave. If any lane (especially `freebuff` PTY on ad/session limits) fails or stalls twice, mark it `DEGRADED` in `STATE.json` and redistribute its tasks to surviving lanes — never stall the campaign.
- **Disjoint worktrees + DO-NOT-TOUCH lists:** Each lane works in its own worktree (`wt-lane1`, `wt-lane2`, `wt-lane3`) with explicit forbidden-file lists; symlinks heavy deps (`node_modules`, `.venv`) without committing them.
- **Serial merge-gate:** Jarvis merges lanes one at a time (`git merge --no-ff` or `cp` from linked worktree), checks Alembic single-head if migrations exist, verifies gates independently, pushes, fast-forwards remaining worktrees, and closes cards on `homeserver`.

### Phase 4 — Visual & Pixel-Level Inspection (When UI/Screenshots Involved)
Use `scripts/jarvis_vision.py` whenever a task alters UI, needs screenshot understanding, or requires pixel-level verification:
- **Backend 1 — `agy` CLI:** `agy --dangerously-skip-permissions --model gemini-helium-high -p "... @/abs/path/img.png"` (or `VERDICT: PASS|FAIL` before/after comparison).
- **Backend 2 — Darkbloom API (`homeserver:~/.bash_profile`):** Reads `DARK_BLOOM_BASE_URL` and `DARKBLOOK_API_KEY` from `homeserver`'s `~/.bash_profile` (never hardcoded!) and queries vision-capable models (`qwen4-35b-a3b`, `qwen3.6-35b-a3b-vl-mtp-mxfp8`, `gemma-4-26b`, `glm-5.3-flash`).
- **Deep Pixel-Level Understanding (PIL):** Combines deterministic pixel math (sampled WCAG contrast ratios, bounding-box/glyph centering, background fill uniformity, blank/0-byte guards, region zoom-crops fed back to `agy`/Darkbloom, and before/after pixel diffs) with neutral single-question prompts so vision models never hallucinate geometry.

### Phase 5 — Final Verification, HTML Report & Telegram Delivery
1. **End-to-End Confirmations:** Re-run full build, deploy (including `docker compose build`, `up -d`, `docker compose restart web` after API recreate, served-bundle hash check, and `/health` probe on `homeserver`), and full regression/E2E suite vs baseline.
2. **Generate Beautiful HTML Report:** Run `scripts/jarvis_report.py` with the run manifest JSON (and/or live `homeserver` kanban snapshot) to produce a self-contained single-file dark-mode HTML summary (zero external CSS/JS/fonts so it opens cleanly offline from Telegram).
3. **Deliver on Telegram:**
   - Discover target via `hermes send --list telegram` (or `TELEGRAM_TARGET` env).
   - Send HTML document attachment via `hermes send --to telegram:<chat_id> "MEDIA:/abs/path/jarvis-summary.html"` followed by a concise caption/summary.

---

## Bundled Scripts & Templates

| File | Purpose |
|---|---|
| `scripts/jarvis_profiles.py` | Discover local/remote Hermes profiles, route tasks to specialist profiles, and load `SOUL.md` + `.agent/personas/*` context |
| `scripts/jarvis_kanban.py` | Discover profiles and manage `homeserver` Kanban boards & tasks (`discover-profiles`, `bootstrap`, `list`, `complete`, `stats`) safely over SSH |
| `scripts/jarvis_lanes.py` | Run profile-aware single lanes (`plan`, `mini`, `hermes-lane`, `agy`, `freebuff`) or 3-lane concurrent `dispatch` with smoke checks & DeepSeek pinning |
| `scripts/jarvis_vision.py` | Visual + pixel-level QA (`agy`, Darkbloom API via `homeserver ~/.bash_profile`, PIL pixel metrics & zoom crops) |
| `scripts/jarvis_report.py` | Build self-contained HTML summary page and deliver to Telegram via `hermes send` |
| `references/jarvis-persona.md` | Full 20-year-experienced Jarvis persona spec (also linked from `~/.hermes/.agent/personas/jarvis.md`) |
| `references/workflow-and-lanes.md` | Detailed harness flags, PTY driving mechanics, worktree merge-gate protocol, and failure taxonomy |
| `references/visual-inspection-guide.md` | `agy` vs Darkbloom routing, PIL pixel checks, neutral prompting, and DOM adjudication |
| `templates/run-manifest.example.json` | JSON manifest schema consumed by `jarvis_report.py` |

## Quick Start Commands

```bash
# 0. Discover available specialist Hermes profiles first
python3 ~/.hermes/skills/jarvis/scripts/jarvis_kanban.py discover-profiles

# 1. Create a fresh Kanban board on homeserver & assign tasks to relevant Hermes profiles
python3 ~/.hermes/skills/jarvis/scripts/jarvis_kanban.py bootstrap \
  --repo ~/.hermes/git_clone_dir/splitaro \
  --slug splitaro_auth_v2 --name "Splitaro Auth V2" --tasks-json /tmp/tasks.json

# 2. Run Claude Code plan mode using the assigned specialist profile context
python3 ~/.hermes/skills/jarvis/scripts/jarvis_lanes.py plan \
  --repo ~/.hermes/git_clone_dir/splitaro --profile splitaro-backend \
  --mission /tmp/mission.md --out /tmp/plan.md

# 3. Run 3 concurrent lanes (Hermes+Claude+mini | agy | freebuff DeepSeek) across worktrees
python3 ~/.hermes/skills/jarvis/scripts/jarvis_lanes.py dispatch \
  --repo ~/.hermes/git_clone_dir/splitaro --spec /tmp/wave_spec.json --state /tmp/STATE.json

# 4. Pixel-level + multimodal visual check (agy or Darkbloom on homeserver)
python3 ~/.hermes/skills/jarvis/scripts/jarvis_vision.py inspect \
  --image /tmp/screen.png --question "List all visible buttons and check digit alignment" --backend auto --pixel-audit

# 5. Generate HTML summary and deliver on Telegram
python3 ~/.hermes/skills/jarvis/scripts/jarvis_report.py \
  --manifest /tmp/jarvis_manifest.json --out /tmp/jarvis-summary.html --send-telegram
```

## Critical Guardrails
- **Never hardcode secrets** (`DARKBLOOK_API_KEY`, `TELEGRAM_BOT_TOKEN`, `OPENBAO_TOKEN`, passwords) in skill files, Kanban bodies, or git commits; load dynamically at runtime from `~/.bash_profile` / `.env` / OpenBao.
- **No `timeout` on macOS:** Always wrap headless subprocesses with `perl -e 'alarm N; exec @ARGV'` or Python `subprocess.run(..., timeout=N)`.
- **Valid `agy` models only:** Query `agy models` (currently `gemini-helium-{low,medium,high,xhigh}` and `gemini-4-hydrogen-{low,medium,high,xhigh}`); never pass `--effort` with models whose name already includes effort.
- **Valid `freebuff` DeepSeek pinning:** Ensure `~/.config/manicode/settings.json` sets `"freebuffModel": "deepseek/deepseek-v4-flash"` (or `deepseek/deepseek-v4-pro` when available) before launching PTY sessions, and tear down PTY children with `SIGKILL` + `os._exit(0)`.
- **Homeserver Kanban races:** Always pass `--initial-status blocked` when creating supervised tasks on `homeserver` so the 60s gateway dispatcher never steals cards before linking or dispatch.
