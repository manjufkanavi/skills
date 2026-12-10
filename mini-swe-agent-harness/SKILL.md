---
name: mini-swe-agent-harness
description: "Default coding harness for coding tasks: mini-swe-agent (mini CLI) on local Qwen4-35B."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [macos]
metadata:
  hermes:
    tags: [coding, harness, mini-swe-agent, swe-agent, qwen4, splash, local-llm, delegation]
---

# mini-swe-agent — Default Coding Harness (MANDATORY)

The default coding harness on this machine is **mini-swe-agent** (`mini` CLI, installed via `uv tool install mini-swe-agent`, binaries in `~/.local/bin`). For any non-trivial coding task — feature implementation, refactoring, bug fixing, multi-file changes, code generation — the work MUST be executed through `mini`. The Hermes profile supervises: scopes the task, runs it, verifies the result, commits.

Global configuration (already set up, do not recreate):

- **Model:** `unsloth/Qwen4-35B-A3B-MLX-4bit` served by the local **Splash** inference server
- **Endpoint:** `http://127.0.0.1:8000/v1` (OpenAI-compatible, dummy key `local-n…auth`)
- **Context:** 1,048,576 tokens (1M), declared in the litellm model registry
- **Agent mode:** `yolo` (no per-action confirmation prompts)

## Canonical invocation (one-shot, supervised)

```bash
export PATH="$HOME/.local/bin:$PATH"
cd <target-repo-root>   # mini acts on the cwd; it only has bash
mini --exit-immediately -t "<precise, self-contained task description>"
```

- `--exit-immediately` is REQUIRED for non-interactive runs — without it mini drops into an interactive REPL and aborts on EOF (exit 1) even after finishing the task.
- The agent submits by emitting `echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT` and cannot continue afterwards — make the task precise and complete up front.
- Trajectories are saved under `~/Library/Application Support/mini-swe-agent/` by default; override with `-o /path/trajectory.json`.
- Per-run overrides: `-m <model>` (swap model), `--cost-limit 0` (disable cost cap), `-c key=value` (merge extra config).

## Paired planner: Claude Code plan mode

Standing division of labour for large multi-card missions (user's stated pattern): **Claude Code in plan mode produces the read-only execution plan; mini executes card-by-card; the supervisor verifies, commits, pushes, and closes kanban cards.**

Invocation (from repo root, non-interactive):

```bash
export ANTHROPIC_BASE_URL="http://127.0.0.1:8000" \
       ANTHROPIC_MODEL="<model id from: curl -s http://127.0.0.1:8000/v1/models>" \
       ANTHROPIC_API_KEY=***
claude -p --permission-mode plan "<self-contained mission>" > /tmp/plan.md 2>/tmp/plan.err
```

- Claude Code speaks the **Anthropic Messages dialect**, and Splash serves it on the same `:8000` endpoint (`POST /v1/messages`). Point Claude Code at Splash with per-invocation env overrides — **never edit `~/.claude/settings.json`**; that belongs to the user's own gateway integration.
- **Diagnose before trusting:** a one-shot `claude -p "Reply with exactly: OK"` isolates transport problems. An HTTP 400 chat-template error means `ANTHROPIC_MODEL` is not served by `ANTHROPIC_BASE_URL` — list models at `<base>/v1/models` and override to one that IS served. An HTTP 507 memory-ceiling means pick a smaller served model or use Splash. Then probe **tool use** (`claude -p "... use the Bash tool to run: echo X ..."`) before letting it plan against a repo — a model that can converse but not call tools produces unusable plans.
- **Output buffers until completion** in `-p` mode (nothing streams) — launch it backgrounded with notify-on-complete writing stdout/stderr to files; do not poll expecting incremental progress.
- **Headless plan mode: the plan artifact is a FILE, not stdout.** The `ExitPlanMode` tool commonly errors in `-p` runs (no approver to answer it); the run still completes and writes the full plan to `~/.claude/plans/<slug>.md` — stdout is only a short pointer. Read that file for the deliverable; never conclude "planning failed" from the ExitPlanMode error or sparse stdout.
- The mission prompt must be self-contained: repo layout, authoritative spec paths, per-unit scope, deliverable contract, and an explicit **"Do NOT write any files"** — plan mode is read-only, and a vague prompt yields a plan that invents file paths. Require every cited path to be verified by exploration.

## Config file locations

| File | Purpose |
|---|---|
| `~/Library/Application Support/mini-swe-agent/.env` | Global env: `MSWEA_MODEL_NAME`, `MSWEA_CONFIGURED=true`, registry + config paths |
| `~/Library/Application Support/mini-swe-agent/mini.yaml` | Prompts, `model_kwargs` (api_base, custom_llm_provider), `mode: yolo` |
| `~/Library/Application Support/mini-swe-agent/qwen4_registry.json` | litellm registry: 1M `max_tokens`, zero cost, provider `openai` |

## Preconditions & pitfalls

- **Splash must be running.** Check: `curl -s http://127.0.0.1:8000/v1/models` must list the Qwen4 model. Service is launchd `ai.inco.splash`; never start/kill it ad hoc (see splash-inference skill).
- **Never remove `MSWEA_CONFIGURED=true`** from the `.env` — without it mini launches an interactive setup wizard and aborts in non-TTY runs.
- **Thinking-model starvation:** Qwen4 with thinking enabled can spend the whole output budget on reasoning and return empty content (`finish_reason=length`). If a run produces nothing, tighten the task, check `~/Library/Logs/splash/splash.log`, and retry.
- **Dummy api_key is intentional:** litellm refuses local calls without a non-empty `api_key`.
- **Verify before reporting done:** mini's success is not trustworthy on its own — run the project's tests / inspect `git diff` after every mini run, then commit.
- **Cosmetic submit failure ≠ failed run:** mini's final action can error (`action was not executed`, returncode -1) AFTER the work, commit, and push have all landed. Judge the run by repo state (`git log`, `git ls-remote`, tests), never by the exit status or the narrative — and never re-run blindly, which would duplicate the work.
- **Detach exec children from the kernel:** execute_code cells have a HARD 300s cap; a timeout kills the kernel AND its process-group children (mini dies mid-run, rc cascades). Launch mini with `subprocess.Popen(..., start_new_session=True)` and keep every wait loop ≤280s. Surviving kernels lose in-memory globals — keep helper definitions re-loadable (write them to a scratch .py and exec() at session start).
- **Gate bugs orphan work into the NEXT card's commit:** when a card fails only on a faulty verification gate (wrong cwd, bash syntax), the driver leaves its work uncommitted — and the next card's `git add -A` sweeps it under the WRONG commit message. Prevention: validate every gate command standalone before the batch (simulate cwd + `bash -n`); recovery: classify dirty files by diff inspection (grep for the failing card's markers like migration numbers/component names), commit the clean set with the right `Kanban:` trailer, and close the board card via supervisor evidence rather than re-running mini.
- **Kanban dispatcher races supervised fleets:** the board daemon auto-claims every `todo`/`ready` card (severing parent links does NOT stop it) and spawns profile workers that run `mini` in the SAME repo clone. Before batch-running cards yourself: (1) `hermes kanban block <ids>` every card you own (some todo cards refuse block — use `hermes kanban schedule <id> "frozen" --ids ...` with a far date instead), (2) verify zero dispatchable cards via the board DB (`status IN ('ready','running','claimed','todo')`), (3) hunt ORPHANED mini children after killing workers: `pgrep -fl "mini --exit"` — worker-client death leaves mini grandchildren writing to the tree; kill their whole process tree. The gateway process hosts your own session — never kill it to stop dispatch; starving the pool works.
- **Batch-driving many cards (fleet driver):** run cards sequentially through a thin driver driven by a spec JSON (prompt + verify gates + commit message + kanban id per card). The driver must: (a) persist results after EVERY card so a kill/restart resumes by skipping OK cards; (b) retry a failed card ONCE with the failing gate output tails injected as feedback; (c) treat "clean tree but HEAD advanced" as SUCCESS — mini sometimes commits itself; harvest its commits, never double-commit; (d) sweep obvious junk (`*.log`, `*.bak`, `tmp_*`) from untracked files before `git add -A`; (e) wrap each card in try/except so one crash never kills the batch; (f) `hermes kanban unblock` before `complete` on supervisor-blocked cards; (g) validate push by comparing `git ls-remote origin main` to local HEAD. Failed cards: continue past them and reconcile at the boundary. Full spec schema + recovery playbook: references/batch-driver.md.
- **Verification gates must be baseline-aware:** scope lint/test gates to the files the card TOUCHED, never whole legacy trees — a repo with pre-existing lint debt makes a tree-wide gate permanently red and burns the retry budget on noise. Resolve every relative interpreter path in a gate against its cwd before launch (simulate `normpath(join(cwd, frag))` and check existence); subprocess does NOT expand `~` in cwd strings either — validate all (cwd, cmd) pairs up front, and wrap gate execution in try/except so a broken gate fails the card instead of crashing the driver.
- **Track migration files before pushing successors:** a migration referenced by a later revision's `down_revision` must be TRACKED on the remote, not just present locally — verify with `git cat-file -e origin/main:<path>` after the introducing card lands. An untracked predecessor breaks every clone's chain even when local `alembic heads` looks healthy; the next card's `git add -A` often sweeps it in, but CONFIRM.
- **Salvage displaced-worker WIP by message, not stash index:** indices SHIFT when anyone pushes a new stash mid-session — locate with `git stash list --format='%gd|%gs' | grep -i <keyword>` and extract individual files via `git show "<idx>^3":<path> > dest` (the `^3` commit holds the untracked files). NEVER `stash pop`/`drop` a mixed stash — it drags in stale hunks that regress shipped work.
- **Parallel-workstream etiquette (multiple agents sharing one repo dir):** (1) migration numbers = next free integer above the highest COMMITTED revision, chain `down_revision` by ID linkage (numerals need not be ordered); document the rule in WORKSPACE-CONVENTIONS.md — concurrent workers follow it and renumber their own drafts. (2) Pin-tests that assert `heads == ["NNN"]` go red on any successor — generalize to the single-head invariant instead of leaving origin red. (3) Shared files carrying foreign uncommitted hunks: stage a CLEAN BLOB (`git hash-object -w` of HEAD+your-lines, then `git update-index --cacheinfo`) so the worktree/index of others stays untouched; never `git add` the mixed file. (4) Foreign half-finished files: quarantine via `git stash push -- <paths>` or move to scratch — never delete, never commit. (5) Expect the index/worktree to shift UNDER you between checks (another session commits mid-run); re-inspect `git status` + `git log` immediately before every commit, and re-derive migration chain state fresh each time.
- **Node version split on this Mac:** the agent/subprocess PATH leads with hermes `node-26.12.1`, but the user's login shell (and the project baseline) uses Homebrew `node v22` at `/opt/homebrew/bin`. Node 26's experimental built-in `localStorage` global breaks vitest+jsdom (`window.localStorage` undefined → suites fail at import with `Cannot read properties of undefined (reading 'getItem')`). ALWAYS run frontend verification with `export PATH="/opt/homebrew/bin:$PATH"` first; if FE tests fail mysteriously en masse, check `node --version` before blaming the code.
- Trivial single-line edits may be done directly; anything multi-step or multi-file goes through `mini`.

## Maintenance & redistribution

- **Validate before trusting:** run `scripts/smoke_test.sh` (in this skill's directory) after any change to the config files, the Splash service, or the `mini` package — it checks the server and model, runs a one-shot task, and verifies the output file. Allow a few minutes; model cold-load dominates.
- **Upgrade path:** `uv tool upgrade mini-swe-agent`. All configuration lives outside the tool venv (`~/Library/Application Support/mini-swe-agent/`), so upgrades never touch it.
- **Edits must be redistributed:** the canonical copy is `~/.hermes/skills/mini-swe-agent-harness/SKILL.md` (mirrored in the skills git repo). Every Hermes profile carries its own snapshot under `~/.hermes/profiles/<name>/skills/mini-swe-agent-harness/SKILL.md` — after editing the canonical copy, re-copy it to every profile and commit/push the skills repo, otherwise profiles keep running stale instructions.