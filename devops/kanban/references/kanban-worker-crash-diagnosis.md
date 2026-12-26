# Kanban Worker Crash — Diagnosis Tree

When a kanban task crashes repeatedly, diagnose which failure pattern you have (A–D) before taking action.

## Pattern A: API / Provider Failure

**Symptom:** Every run fails within seconds (10-15s), no output produced, same error each time.

**How to detect:** Run `hermes kanban log <task_id>` — look for `API call failed` / HTTP errors in the logs.

**Common causes:**
1. **Wrong model/provider for the profile** — The profile's `model` is set to a local model but `provider` points to an API endpoint that doesn't support it (e.g., `local/Qwen3.6-35B-A3B-UD-MLX-4bit` configured under `provider: gemini`).
2. **Missing API key** — `hermes config show -p <profile>` to check keys.
3. **Endpoint down / model not found** — HTTP 404 on the provider endpoint.

**Fix:**
```bash
# Check the profile config
hermes config show -p <profile_name>

# Fix model or provider
hermes model -p <profile_name>
# Or edit config directly
hermes config edit -p <profile_name>
```

**Verify:** `hermes --profile <name> chat -q "test"` before retrying the task.

## Pattern B: Protocol Violation

**Symptom:** Worker runs for ~60s, produces output, then exits with "worker exited cleanly (rc=0) without calling kanban_complete or kanban_block — protocol violation".

**How to detect:** `hermes kanban log <task_id>` shows `protocol_violation` with `exit_code: 0`.

**Root cause:** The agent produced its output but the kanban protocol runner didn't receive the completion signal. Usually caused by:
1. **Context window overflow** — the response was too long and got truncated before the protocol handshake
2. **Worker killed by timeout** — the runner process was terminated before it could finish
3. **Agent crash mid-response** — OOM, memory pressure, or other termination

**Fix:**
1. **Chunk the work** — break the task body into smaller steps
2. **Increase max turns** — if the task needs many turns
3. **Use goal_mode** for complex multi-step work
4. **If the work actually completed** (check filesystem for artifacts), manually mark done: `hermes kanban complete <id>`

## Pattern C: PID Not Alive

**Symptom:** "pid XXXX not alive" — the worker process was terminated externally.

**How to detect:** `hermes kanban log <task_id>` shows `crashed` with `pid XXXX not alive`.

**Common causes:**
1. **System OOM killer** — especially on memory-constrained machines
2. **Agent running out of context** — model fails to produce output
3. **Profile has no working model** — falls through to default which may not be available

**Fix:** Same as Pattern A — check the profile's model/provider config first.

## Pattern D: Profile Has No Model Configured (Owner Rejects Spawn)

**Symptom:** Worker spawns and exits rc=1 within ~60s having produced no task output; run error reads `Kanban owner refused: Kanban execution unknown; retained by owner` (or a similarly opaque owner rejection). Distinct from Pattern A: there are no HTTP/API errors because the owner never starts an agent session at all.

**How to detect:** `hermes config show -p <assignee_profile>` shows an empty Model field while the main profile's `hermes config show` has `model.default` + `provider` populated. Bulk-created profiles commonly have SOUL.md + skills but no `model:`/`providers:` stanza in config.yaml.

**Side effect — zombie claims:** while owners reject, the dispatcher still books the attempt, so many tasks sit in `running` with no live worker process (`ps` shows nothing). After fixing the config these must be cleared (see Post-Fix).

**Fix:**
1. Replicate the working main profile's model stanza into each affected profile's config.yaml:
```yaml
model:
  default: <model-id>
  provider: <provider>
  context_length: <n>
  max_tokens: <n>
providers:
  <provider>:
    api_key: ***
    api_mode: chat_completions
    base_url: <url>
    default_model: <model-id>
```
Copy exact values from the working profile — do not guess. Guard against double-append: skip profiles whose config.yaml already contains a `model:` key.
2. Verify: `hermes config show -p <profile>` displays the model.
3. Smoke-test ONE task end-to-end before trusting the fleet: dispatch `--max 1`, confirm the run completes with a substantive summary.

## Long-Running Task: Busy-vs-Zombie Triage

**Trigger:** a task shows `running` for a long time (30 min–2+ h) and someone suspects it is stuck. This is NOT a crash pattern — the worker may be perfectly healthy.

**Rule: elapsed time is never evidence of a hang.** Local-model workers with large contexts legitimately run 1+ h per task: per-turn latency scales with input tokens, browser-verification loops add tens of seconds per check, and one hung terminal command burns its full 600 s timeout. Reclaim only on positive evidence of death, never on duration.

**An empty scratch workspace proves nothing.** Many task bodies direct workers to `git worktree add /tmp/<task>-<id> main` instead of the scratch workspace — the board workspace dir staying empty through a healthy run is EXPECTED. Do not conclude zombie from `ls` on the workspace.

**Positive liveness checks, in order:**
1. `hermes kanban runs <task_id>` — current run still `(running)` vs `crashed`/`completed`, and elapsed.
2. The ASSIGNEE profile's own agent log: `tail -5 ~/.hermes/profiles/<profile>/logs/agent.log` — timestamped `API call #N` / `tool ... completed` lines within the last few minutes = ALIVE. Companion `logs/errors.log` shows struggles (shell-guard rejections, command timeouts) but struggle ≠ death.
3. Only if the profile log has been silent for many minutes AND `runs` shows no movement: `hermes kanban reclaim <id>` and re-dispatch.

**Cost asymmetry:** reclaiming a healthy worker forfeits all its progress and restarts from zero; leaving a truly dead one costs little — the gateway dispatcher reaps zombies on its own ticks (`kanban dispatcher: reaped N zombie worker(s)` in gateway.log). When in doubt, read the profile log before reclaiming.

## Decision Flow

```
Task crashes repeatedly?
  │
  ├── Log shows API errors (HTTP 400/404/500)?
  │     → Pattern A: Fix profile model/provider config
  │
  ├── Run error says "Kanban owner refused" / no task output at all,
  │   and tasks pile up as `running` with no live worker?
  │     → Pattern D: Check profile model config (hermes config show -p)
  │
  ├── Log shows protocol_violation + exit_code 0?
  │     → Pattern B: Chunk the work; check for context overflow
  │
  ├── Log shows "pid XXXX not alive"?
  │     → Pattern C: Check system resources (OOM?) and profile config
  │
  └── Unknown?
        → Run: hermes kanban log <task_id> | tail -40
           Then check: hermes config show -p <assignee_profile>
```

## Post-Fix: Recovering the Board

After fixing the root cause:
1. **Clear zombie claims** — every task stuck `running` with no live worker: `hermes kanban reclaim <id>` each (reclaim fails on terminal states; that's fine — only `running` claims need clearing).
2. **Re-feed the pipeline** — `hermes kanban unblock <id>` for blocked tasks whose parents are all `done`, then `hermes kanban dispatch --max <small>`. Claims are atomic, so dispatching alongside an auto-dispatcher is race-safe.
3. **Cap concurrency** when workers share one local model server — MoE backends degrade (repetition loops) above ~2 concurrent requests; keep `--max 2` until the server proves otherwise.
4. Let the dispatcher re-spawn the worker, OR manually start: `hermes -p <profile> chat -q "work kanban task <id>"`
5. **Smoke-test one task** before unleashing the full wave; confirm the run's summary cites real verification output.

## Manual Work Outside Kanban

When a profile is broken and the user does the work manually:
- Mark the task `done` after confirming artifacts exist on disk
- The kanban board may now have stale parent references — remove them with `hermes kanban unlink`
- Create new downstream tasks if the manual work was a prerequisite for other tasks
- Always verify artifacts before marking done: check file paths exist and have content
