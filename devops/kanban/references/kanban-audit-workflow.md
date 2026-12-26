# Kanban Board Audit Workflow

Systematic process for auditing kanban task claims against actual source code and VM state.

## When to Use

- User asks "how much is done" or "review implementation status"
- Before starting downstream work that depends on kanban task status
- Periodic health check of project progress
- When tasks may have been marked done by crashed workers without actual results

## Step 1: List All Tasks

```bash
hermes kanban boards current          # note current board
hermes kanban boards list             # see all boards
hermes kanban boards switch <slug>    # switch to target board
hermes kanban list --json             # get all tasks
```

**PITFALL:** the board may live on a REMOTE host (e.g. `ssh homeserver`); local boards are unrelated. Check `boards current`/`boards list` on the host the user names before assuming.

**PITFALL:** `kanban list --json` returns tasks with key `id` (NOT `task_id`). Use:
```bash
hermes kanban list --json 2>/dev/null | python3 -c "
import json, sys
tasks = json.load(sys.stdin)
for t in tasks:
    print(f'  {t[\"id\"]:15s} [{t[\"status\"]:8s}] {t[\"title\"][:60]}')
"
```

## Step 2: Audit Each Phase

For each phase, check:

### Infrastructure (Phase 0)
- **Docker containers:** `ssh user@vm "docker ps --format 'table {{.Names}}\t{{.Status}}'"`
- **Service health:** `ssh user@vm "curl -f http://127.0.0.1:PORT/health"`
- **Models:** `ssh user@vm "curl -s http://127.0.0.1:11434/api/tags"`
- **Storage:** `ssh user@vm "curl -s http://127.0.0.1:9000/minio/health/live"`
- **Auth:** `ssh user@vm "curl -s http://127.0.0.1:8200/v1/sys/health"`
- **Nginx:** `ssh user@vm "cat /path/to/nginx/conf.d/*.conf"`
- **Tunnel:** `ssh user@vm "cloudflared tunnel list"`

### Code (Phase 1+)
- **Source files:** `find /path/to/project -type f -name "*.py" -o -name "*.ts" -o -name "*.tsx"`
- **API endpoints:** `ssh user@vm "curl -s http://127.0.0.1:PORT/openapi.json" | python3 -c "import json,sys; spec=json.load(sys.stdin); [print(f'  {m.upper():6s} {p}') for p,methods in sorted(spec.get('paths',{}).items()) for m in methods if m in ('get','post','put','delete')]"`
- **Docker compose:** `ssh user@vm "cat /path/to/docker-compose.yml"`

### Frontend
- **Container serving correct app:** `ssh user@vm "curl -s http://127.0.0.1:PORT/ | head -5"`
- **Source code exists:** check local repo for frontend files

### Detecting Demo Stubs and Placeholder Work (Local Code Verification)
For locally-cloned projects, a task can be marked `done` while the code contains only a **demo stub** — surface wiring that looks complete but does nothing real. Auth/OIDC flows are the most common place this hides (easy to fake with a demo path). Before trusting a `done` task, grep the source for stub markers:
```bash
# Demo / placeholder patterns => "not actually done"
grep -rnE "loginDemo|demo-token|demo_user|For the preview|here we finalize" <srcdir>
grep -rnE "CHANGE_ME|TODO|FIXME|placeholder" <srcdir>/api

# A real auth flow needs a backend route handler, not just a frontend button
grep -rnE "@router\.(get|post)\(\"/keycloak/(login|callback|logout)\"" <srcdir>/api

# Frontend callback must actually exchange the code for a token, not just loginDemo()
grep -rnE "exchange|/auth/exchange" <srcdir>/webui/src/app

# Confirm new routes are registered in the app on import
hermes kanban ...   # see references/kanban-board-troubleshooting.md for route inspection
```

A `done` task is **NOT done** if its only evidence is: a frontend button calling `loginDemo()` or a stub callback; backend files present but with no route handlers wired into the app (`main.py`); or secrets still at default `CHANGE_ME` values. Add an audit comment and do not treat it as a valid dependency for downstream work.

### Android App Tasks — Verifying Screens Are Reachable (Not Just Committed)

For UI-feature tasks, "done" is often satisfied by **domain/logic code + tests** that never became a real screen. Engines, schedulers, and ledgers live in `:core`/`:domain` with unit tests but no UI; committing them does NOT fulfill a task that asks for a screen. The navigation graph is the source of truth for what is reachable, not git log or test pass count.

```bash
# 1. Count actual screens (exclude build/ — it holds compiled dex of every screen ever built)
find . -name "*Screen*.kt" -not -path "*/build/*"

# 2. Read the navigation graph — every composable() block there is a reachable screen
cat <app>/src/main/.../navigation/AppNavHost.kt   # or any NavHost file
# If Quiz/Profile/Rewards have no composable() route, that feature exists nowhere in the running app.

# 3. Cross-reference docs screen inventory (e.g. docs/ia-and-screens.md)
#    Spec lists S1..S9 but NavHost has only Home + Lesson => those screens were never built as UI.

# 4. Empty modules produce zero screens: a feature module with build.gradle.kts but no src .kt
find <feature-module>/src -name "*.kt"   # empty dir => the screen was never written
```

A UI task is **NOT done** when: logic exists in `:core`/`:domain` with tests but no `*Screen.kt`; NavHost has fewer routes than the spec's screen inventory; or a feature module exists on disk but contains no source. Report reachable-screen count vs spec, not git log or test counts.

## Step 3: Update Kanban Tasks

For each task, categorize as:
- **DONE** — actually implemented and verified
- **PARTIAL** — code exists but not working/configured
- **NOT DONE** — no evidence of work

### Updating Tasks

```bash
# For DONE tasks — try complete first
hermes kanban complete <task_id> "DONE: <verification details>"

# For PARTIAL/NOT DONE — add audit comment
hermes kanban comment <task_id> "AUDIT: <finding>"

# For GRAND tasks (PHASE N) — add summary comment
hermes kanban comment <grand_task_id> "AUDIT SUMMARY: <phase summary>"
```

### Handling Stuck Tasks

Some tasks get stuck in `todo` state and refuse all CLI operations:
- `kanban complete` → "unknown id or terminal state"
- `kanban reclaim` → "not running or unknown id"
- `kanban block` → "not blocked/scheduled?"

**Workaround:** Add an audit comment documenting the actual state, then proceed. Do not waste time trying to force-complete. The task will appear in the board but won't block future work.

```bash
hermes kanban comment <stuck_task_id> "AUDIT: DONE in reality. Task stuck in todo state - cannot complete via CLI."
```

## Doc-vs-Board Completion Audit ("is everything actually fixed?")

When the user asks whether all features/bugs are fixed except known blocked cards, compare the repo's OWN status docs against the board instead of re-auditing infrastructure:

1. **Locate the summary doc** — it usually lives in the remote clone's `docs/` dir, not where you first look. Find it remotely: `ssh <host> 'find ~/.hermes/git_clone_dir/<repo> -maxdepth 3 -iname "*status*report*" -o -iname "*final*"'`. Expect a superseding pair (historical baseline report + FINAL-STATUS/verification report); read both — the baseline enumerates every bug ID, the final doc claims resolution per bug.
2. **Pull done tasks**: `ssh <host> 'hermes kanban list --json'`, filter `status == 'done'`, and match task titles (e.g. `P3.6`, `Fix B11`) against the doc's claimed fixes.
3. **Verdict per item**: every bug/feature gets FIXED / DEFERRED-HONEST / PENDING, citing the commit SHA or test the doc names. A card marked done with no matching doc entry (or vice versa) is a discrepancy to flag.
4. **Surface remainder BEYOND blocked cards** — this is the part the user actually wants. Scan for: unverified-evidence gaps ("fix proven only by unit/API tests; on-device E2E never run"), constraints attached to "fixed" items (partial fix with a documented caveat), failing tests even if pre-existing, and features from the repo's own TODO/feature-list files (`features_to_implement.txt` etc.) that NO kanban card ever covered. End by offering to create cards for them.

PITFALL: platform READMEs under `documentation/` can carry stale feature matrices that contradict the newest dated `docs/FINAL-STATUS.md` — trust the newest dated doc and say which one you used.

## Step 4: Report

Summarize:
- Total tasks, done count, partial count, missing count
- Critical blockers preventing production use
- What's actually working vs what's claimed

## Common Pitfalls

| Pitfall | Fix |
|---------|-----|
| `kanban list --json` key is `id` not `task_id` | Use `t["id"]` in python |
| Board lives on a remote host | `ssh <host>` first; check `boards current` there |
| SSH + python3 f-strings with quotes get mangled | Use `chr()` codes or avoid f-strings |
| `kanban complete` fails on stuck `todo` tasks | Add comment, proceed |
| `kanban show --json` returns empty for stuck tasks | Use `kanban list --json` and grep |
| Frontend container serving wrong app | Check `curl` response for actual content |
| n8n workflow JSON exists but not activated | Check n8n API for active workflows |
| Keycloak running but client not configured | Admin API returns 401 — verify client exists |
| OpenBao running but secrets not injected | Check env vars in docker-compose for CHANGE_ME defaults |
