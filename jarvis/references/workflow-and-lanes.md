# Jarvis Workflow, 3-Lane Harness & Recovery Playbook

Technical reference for every tool, flag, environment setup, and failure mode in the Jarvis orchestration loop.

---

## 1. Environment Topology (Mac vs `homeserver`)

| Capability | Local Mac (`~/.hermes`) | `homeserver` (`192.168.0.116`, user `mkanavi`) |
|---|---|---|
| `claude` (Claude Code) | `/opt/homebrew/bin/claude` (Splash `:8000` via env override) | `/usr/bin/claude` (Darkbloom via `~/.claude/settings.json`) |
| `mini` (`mini-swe-agent`) | `~/.local/bin/mini` (Qwen4-35B on Splash `:8000`) | Not installed |
| `agy` (Antigravity CLI) | `~/.local/bin/agy` (`gemini-helium-*`, `gemini-4-hydrogen-*`) | Not installed |
| `freebuff` (TUI) | `/opt/homebrew/bin/freebuff` (`deepseek/deepseek-v4-flash` et al.) | Not installed |
| `hermes` CLI & Kanban | `~/.local/bin/hermes` | `~/.local/bin/hermes` (authoritative Kanban boards in `~/.hermes/kanban/boards/`) |
| Docker / Emulator / Deploy | Worktree edits & Mac builds | `docker-compose` stack, Postgres, Android emulator (`emulator-5554`), `~/reports-host/` |
| Darkbloom Vision API | Query via SSH or env | `DARK_BLOOM_BASE_URL` + `DARKBLOOK_API_KEY` in `~/.bash_profile` |
| Telegram delivery | `hermes send --to telegram:<chat_id>` (`~/.hermes/.env`) | `hermes send --to telegram:<chat_id>` (`~/.hermes/.env`) |

---

## 2. Claude Code Plan Mode (`claude -p --permission-mode plan`)

### Key Rules
- **Splash Endpoint (Local Mac):** Set per-invocation env:
  - `ANTHROPIC_BASE_URL="http://127.0.0.1:8000"`
  - `ANTHROPIC_MODEL` from `curl -s http://127.0.0.1:8000/v1/models` (e.g., `unsloth/Qwen4-35B-A3B-MLX-4bit`)
  - `ANTHROPIC_API_KEY` assembled at runtime via octal `printf` in launcher files (Splash accepts any non-empty key; never write literal key-like assignments in generated scripts because Hermes's redactor masks them to `***`).
- **macOS Timeout Cap:** macOS has no `timeout` binary — always wrap with `perl -e 'alarm <secs>; exec @ARGV' claude -p ... < /dev/null`.
- **Artifact Extraction:** Headless `-p` runs often fail `ExitPlanMode` / `AskUserQuestion` at the end while still writing the full plan to `~/.claude/plans/<slug>.md`. Require the mission to emit `SPEC_FILE=<abs_path>` on stdout AND fall back to inspecting the newest `~/.claude/plans/*.md` created after launch timestamp if needed.
- **Budget Guard:** Include `"Do NOT spawn Agent/Explore subagents; max 25 tool calls; partial plan beats no plan; do NOT modify any repository files"` in every mission.

---

## 3. `mini-swe-agent` Execution (`mini`)

### Canonical Invocation
```bash
export PATH="$HOME/.local/bin:$PATH"
cd /abs/path/to/repo
mini --exit-immediately -t "$(cat /tmp/exec_prompt.md)"
```
*(If a newer `mini` build rejects `-t`, check `mini --help` and switch to `--exit-immediately --yolo --task`.)*

### Verification & Pitfalls
- **Cosmetic submit failure:** `echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT` returning `-1` after edits/commits landed is harmless; judge by `git status`, `git diff`, and `MINI_EXIT=`.
- **Transient A/B restores:** Do not judge `git status` while `mini` is alive; it may briefly stash/restore files to compare lint/test counts.
- **Do NOT commit inside `mini` by default:** Unless the batch driver explicitly assigns self-commits, tell `mini` `"Do NOT commit or push; leave changes in the working tree"` so Jarvis inspects the diff, re-runs gates, and commits via `git commit -F <msgfile>`.

---

## 4. `homeserver` Kanban Board Protocol & Specialist Assignment

### Profile Discovery & Routing (Step 0)
Before creating tasks, run `python3 ~/.hermes/skills/jarvis/scripts/jarvis_kanban.py discover-profiles` (and `hermes profile list`) to read all local `~/.hermes/profiles/*` and `homeserver` Kanban assignees:
- **UX Research / Design:** `splitaro-ux`, `iacgenie-ux`
- **UI / Flutter / React Frontend:** `splitaro-ui`, `iacgenie-ui`, `iacgenie-frontend`
- **Backend / API / DB Migrations:** `splitaro-backend`, `iacgenie-backend`
- **QA / Tests / E2E:** `splitaro-qa`, `iacgenie-qa`
- **DevOps / CI / Docker / Deploy:** `splitaro-devops`, `iacgenie-devops`
- **Security / Threat Model / AuthZ:** `iacgenie-security`
- **Documentation:** `iacgenie-docs`
- **Product / PRD / Backlog:** `splitaro-pm`, `iacgenie-product`
- **Marketing / ASO:** `splitaro-marketing`
- **Architecture / ADRs:** `splitaro-architect`, `iacgenie-architect`
- **General Orchestration Fallback:** `jarvis`

`jarvis_kanban.py bootstrap --repo <path>` resolves each task's `assignee` / `role` / domain automatically using `scripts/jarvis_profiles.py` and creates every card with `--assignee <resolved_profile>`. Never assign to a nonexistent profile when relying on autonomous dispatch.

### Atomic Bootstrap (Avoid the 60s Dispatcher Race)
`homeserver`'s gateway runs an active Kanban dispatcher that auto-claims `ready` and `todo` cards within ~60s.
1. Always create boards & cards via `scripts/jarvis_kanban.py` (which sends a single Python/shell payload or list-arg subprocesses over SSH with `stdin=subprocess.DEVNULL` so SSH never swallows loop stdin).
2. Pass `--initial-status blocked` on EVERY `create` call for Jarvis-managed tasks — cards are born non-dispatchable without racing the daemon.
3. Link dependencies (`hermes kanban --board <slug> link <parent_id> <child_id>`) only after all cards exist.
4. Close cards via `hermes kanban --board <slug> complete <id> --force --summary "<evidence>"` (unlink stale parents first if parallel execution finished a child early).

---

## 5. The 3 Concurrent Execution Paths (Detail)

When launching 3 concurrent lanes on a wave of file-disjoint tasks:

### Worktree Setup
```bash
mkdir -p ~/.hermes/worktrees
git -C <repo> worktree add -B feat/lane1 ~/.hermes/worktrees/wt-lane1 origin/main
git -C <repo> worktree add -B feat/lane2 ~/.hermes/worktrees/wt-lane2 origin/main
git -C <repo> worktree add -B feat/lane3 ~/.hermes/worktrees/wt-lane3 origin/main
```
- Symlink heavy read-only deps (`node_modules`, `.venv`) if gitignored so builds/tests run offline.
- Prepend each lane's prompt with:
  - Authoritative worktree path + branch + `HEAD` SHA
  - Explicit `DO-NOT-TOUCH` file list of the other 2 lanes
  - Exact baseline failure NAME sets & lint error signatures
  - `"Do NOT push; leave clean commit or uncommitted diff for coordinator merge gate."`

### Path 1 — Hermes Agent Subagent (Relevant Profile + Claude Plan + `mini` Execute)
- **Inside a running Hermes session:** Use `delegate_task` with `goal` + full self-contained `context` including the assigned profile's `SOUL.md` + `.agent/personas/<role>` instructions, instructing the child to run `claude -p --permission-mode plan` (read-only) then `mini --exit-immediately -t ...` in `wt-lane1`.
- **From CLI / Python orchestrator (`jarvis_lanes.py`):**
  - `--lane1-mode hermes-cli` invokes `hermes -p <assigned_profile> chat --query-file <mission_file> --oneshot -Q --in <wt-lane1> --yolo` directly using that specialist Hermes profile!
  - `--lane1-mode claude-mini` (default) injects the assigned profile's `SOUL.md` + repo persona context into `run_claude_plan(..., profile=assigned_profile)` and `run_mini_exec(..., profile=assigned_profile)`.

### Path 2 — `agy` CLI (Cloud Gemini Plan + Execute with Role Context)
- **Valid models (verify via `agy models`):** `gemini-4-hydrogen-high` (deep coding), `gemini-helium-high` / `gemini-helium-low`. Never pass `--effort` when the model slug already includes effort.
- **Profile injection:** Pass `--profile <assigned_profile>` (automatic in `dispatch`) so `agy` plans and executes wearing that specialist profile's `SOUL.md` and `.agent/personas/<role>` rules.
- **Two-phase complex task:**
  1. `agy --dangerously-skip-permissions --model gemini-4-hydrogen-high --mode plan --add-dir <wt-lane2> -p "<mission_text>"`
  2. Read stdout / `implementation_plan.md`, append supervisor decisions, then:
     `agy --dangerously-skip-permissions --model gemini-4-hydrogen-high --mode accept-edits --continue --add-dir <wt-lane2> -p "<approval_and_exec_prompt>"`
- **Surgical fast path:** Skip `--mode plan` and invoke `--mode accept-edits` directly with exact line anchors, frozen contracts, and verification commands.

### Path 3 — `freebuff` Coding Terminal UI (DeepSeek Model Enforced + Role Context)
- `freebuff` (`/opt/homebrew/bin/freebuff`) is an interactive Bun TUI (`~/.config/manicode/freebuff`) with no non-interactive `-p` flag; it MUST be driven via a PTY (`pty.fork()`). Pass `--profile <assigned_profile>` (automatic in `dispatch`) so the TUI receives the assigned specialist role context.
- **DeepSeek Model Pinning (MANDATORY):**
  Before spawning `freebuff`, update `~/.config/manicode/settings.json` atomically so:
  - `"freebuffModel": "deepseek/deepseek-v4-flash"` (or `"deepseek/deepseek-v4-pro"` / `"deepseek/deepseek-v4-flash-fast"` if configured)
  - `"hasSubmittedFirstPrompt": true`
  Wait for the TUI prompt (`?>` or startup settle ~10–14s). If the configured model is not DeepSeek, send `/model` or re-pin `settings.json` before sending the prompt.
- **Planning + Execution in `freebuff`:**
  1. Send `/plan <concise mission with file scope & constraints>\r` (triggers Freebuff's built-in plan template `G4R`). Wait until output settles (no new bytes for `settle_seconds`, e.g., 15–20s, and prompt indicator returns).
  2. Send execution confirmation: `Proceed to implement the plan above in the current working directory. Edit only the scoped files, run the verification commands, and report exact results.\r`.
- **Non-blocking Teardown (Critical):**
  Interactive TUI child processes often ignore `SIGTERM` and hang `os.waitpid()`. Always tear down with:
  ```python
  os.kill(pid, signal.SIGKILL)
  os.close(fd)
  ```
  *(Or in a forked subprocess, `os._exit(0)`).*
- **Automatic Degradation:**
  `freebuff` free sessions can hit session-over holding (`Freebuff session over; holding queued messages until rejoin`) or capacity waits. If the 40s pre-dispatch PTY smoke probe fails (or a task stalls twice with zero file diffs), mark Lane 3 `DEGRADED` in `STATE.json` and immediately redistribute its remaining cards to Lanes 1 & 2.

---

## 6. Serial Merge-Gate & Verification Checklist

Run sequentially after any lane completes:
1. **Scope audit:** `git -C <wt> diff --name-only origin/main..HEAD` (or working tree) — reject/stash foreign edits outside the task's scope.
2. **Redaction/secret check:** Assert `grep -c '\*\*\*'` is `0` across the diff; scan for secret literals.
3. **Frozen-contract & migration check:** Verify frozen E2E files / `design-tokens.json` are untouched; if Alembic migrations exist, ensure single linear head across merged lanes (rewrite `down_revision` on Lane B if two lanes both added migrations).
4. **Integrate onto `main`:**
   - Merge worktree commit (`git merge --no-ff`) or for uncommitted worktrees copy changed files cleanly and `git commit -F <msgfile>` with `Kanban: <id>` trailer.
5. **Independent Gate Battery:**
   - Backend: `py_compile`, `pytest` (with `TZ=UTC`, isolated retry before blaming, compare failure NAME sets vs baseline).
   - Web: `export PATH="/opt/homebrew/bin:$PATH"`, `npx tsc -b` (never `--noEmit` on solution tsconfigs), `vitest`, lint delta.
   - Mobile: `flutter analyze` (0 errors bar) + `flutter test` failure NAME-set diff (`git checkout -- mobile/pubspec.lock` if churned).
   - Deploy (`homeserver`): `git pull`, confirm `HEAD == expected SHA` and clean tree, `sudo -n docker compose build` (no `| tail` without `pipefail`), `up -d`, `docker compose restart web` after any API recreate, verify `/health`, served bundle hash, and public endpoint probe (Chrome UA).
6. **Push & Verify:** `git push origin main` (plus `gitea` if configured), verify `git ls-remote origin main` == local `HEAD`.
7. **Fast-forward surviving lanes:** `git -C <wt> merge --ff-only -q main` before dispatching the next wave.
