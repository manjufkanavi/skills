---
name: git-dual-remote-sync
description: >
  Mirror commits to a second git remote via hooks.
---

# Git Dual-Remote Sync

Set up automatic simultaneous push to two Git remotes using a pre-push hook.

## When to use

- You maintain a mirror deployment (e.g. GitHub primary + self-hosted Gitea)
- You want instant sync on `git push`, not just cron-based fallback
- You need the push to survive even if one remote is temporarily down

## Setup steps

1. **Add the second remote** to each repo:
   ```
   git remote add gitea https://<token>@gitea.iacgenie.com/<org>/<repo>.git
   ```

2. **Place the hook script** as `scripts/gitea-push-hook.sh` inside the repo.
   Every repo should carry its own copy.

3. **Install the pre-push wrapper** at `.git/hooks/pre-push`:
   ```bash
   HOOK_DIR="$(cd "$(dirname "$0")" && pwd)"
   REPO_ROOT="$(cd "$HOOK_DIR/../.." && pwd)"
   SHARED="$REPO_ROOT/scripts/gitea-push-hook.sh"
   # Guard against missing script
   if [ ! -f "$SHARED" ]; then
     exit 0
   fi
   exec bash "$SHARED" "$1"
   ```
   Key: `"$1"` passes the trigger remote (origin or gitea) to the shared script.

4. **Enable the hook**:
   ```bash
   chmod +x .git/hooks/pre-push
   ```

5. **Deploy the same scripts** to all target repos (local + VM, etc.).

## Async post-commit mirror (commit-time alternative)

When the requirement is "every COMMIT lands on the mirror" rather than "every push does", install a **post-commit** hook. A pre-commit hook cannot do this — the commit object does not exist yet when pre-commit runs — and pre-push only fires on explicit pushes. Contract (proven in production: subsequent commits auto-synced to Gitea within seconds of `git commit`):

```bash
#!/bin/bash
# .git/hooks/post-commit — async mirror; NEVER blocks or fails the commit
LOG="$HOME/.hermes/<project>/logs/mirror_sync.log"
mkdir -p "$(dirname "$LOG")"
[ "$(git symbolic-ref --short HEAD 2>/dev/null)" = "main" ] || exit 0   # branch guard
git remote get-url mirror >/dev/null 2>&1 || exit 0                      # remote guard
( GIT_TERMINAL_PROMPT=0 timeout 60 git push mirror main >>"$LOG" 2>&1 \
  && echo "[$(date '+%F %T')] SYNCED $(git rev-parse --short HEAD)" >>"$LOG" \
  || echo "[$(date '+%F %T')] PUSH_FAILED rc=$? head=$(git rev-parse --short HEAD)" >>"$LOG" ) &
exit 0
```

Rules: always `exit 0` (a mirror outage must never fail the local commit); push in a DETACHED subshell with a timeout so the committer's prompt never waits; guard on branch and remote existence; log every outcome so sync status is auditable from the log alone. Transport: HTTPS + token via credential store (see gitea-infrastructure — built-in Gitea SSH may reject keys); verify after the first commit with `git ls-remote mirror main` == local HEAD.

## Critical pitfalls

- **Pre-push stdin is FOUR fields per line**: `<local_ref> <local_sha> <remote_ref> <remote_sha>` (tab-separated). A `while read -r LOCAL_REF REMOTE_REF` loop captures the SHA blob into REMOTE_REF and produces garbage refspecs — mirror pushes then fail silently behind warn-not-fail. Parse all four (`read -r L LS R RS`) and build `L:R`. Test hooks with REALISTIC stdin (`printf 'refs/heads/main\tsha1\trefs/heads/main\tsha2\n' | bash hook.sh origin`), not synthetic 2-field lines — a fallback-path-only test hides this bug.
- **Hook must NOT push the trigger remote**: if the hook internally pushes the same remote git is about to push natively, the native push dies with `cannot lock ref ... is at X but expected Y` (CAS race). Mirror only the NON-trigger remote; let git's native push handle the trigger.
- **Infinite recursion**: `git push` always triggers the pre-push hook for the
  target remote. The shared script MUST check `GIT_DUAL_SYNC` env var and exit
  early on recursive invocations.
- **Use `--no-verify` on internal pushes**: The push to the *other* remote
  (not the trigger) should always use `--no-verify` as a second safety net.
- **Path resolution**: `.git/hooks/..` = `.git`, NOT repo root. Use
  `" $HOOK_DIR/../.. "` to reach the repo root.
- **Script location**: Place `gitea-push-hook.sh` in `scripts/` inside the
  repo so every repo carries its own copy. A shared location in `/tmp` or
  `~/bin` breaks when the repo is moved.
- **Gitea repo must exist before first push (CRITICAL)**: The Gitea pre-push hook will silently fail with `fatal: repository '...' not found` if the target repo has never been created on the Gitea instance. The remote URL may be configured, but the repo itself doesn't exist yet — the API returns 404 for empty instances. **Always verify Gitea repo existence before syncing:**
  1. Check via Gitea API: `curl -s 'http://<gitea>/api/v1/user/repos?limit=20'`
  2. If no repos returned, the Gitea instance is new/empty — create the repo first via `hermes kanban create` or the Gitea web UI
  3. Update the remote URL to point to the correct Gitea path: `git remote set-url gitea https://<token>@gitea.iacgenie.com/<org>/<repo>.git`
- **Gitea runner health**: After setting up Gitea CI, verify the runner is healthy: `systemctl status gitea-runner`. If the runner enters an auto-restart loop, check the runner binary and config file at `/home/mkanavi/.runner`.

## Diagnosing a 502 on the mirrored (Gitea) remote

A `502` from a tunneled/proxied git remote while the backing container is healthy means the fault is in the **proxy/tunnel routing layer, not the app**. Never restart the app or re-init a service to chase it. Diagnose hop-by-hop, innermost first:

1. **Origin health** — on the VM, curl the container's published port directly (e.g. `curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:<port>/api/v1/version`). A normal auth/403/200 response proves the origin is alive; a refusal/connection-error is the only case that implicates the app.
2. **Vhost routing** — from INSIDE the proxy container, curl with the correct Host header (`curl -sk https://127.0.0.1/<path> -H 'Host: <service>.<domain>'`), then compare against `nginx -T | grep server_name`. A hostname trimmed out of the vhost config falls through to the `default_server` catch-all and surfaces as 404/502 at the edge. Fix in the Ansible template (the source of truth — never hand-edit the deployed conf), render it, `nginx -t`, then `nginx -s reload`.
3. **Tunnel dial target** — `docker logs <cloudflared> --tail` shows what the tunnel actually dials (e.g. `dial tcp [::1]:3000: connection refused`). A **dashboard-managed** Cloudflare tunnel keeps its public-hostname→origin rules in the Cloudflare dashboard, NOT in VM-side config files — a stale rule there is invisible to any VM config inspection and requires dashboard/API access to correct. Distinguish this from the vhost case: if the vhost answers correctly with the right Host header but the tunnel still 502s, the stale rule is dashboard-side.

**Campaign resilience:** a broken secondary remote must never block a multi-card campaign or a supervised fleet. Push to the remote that works, verify the ref actually moved (`git ls-remote <remote> <branch>` must equal local HEAD), and reconcile the broken remote after the campaign. Report the blocker honestly rather than inventing a sync result.

## Behavior

| Gitea status | Action |
|---|---|
| UP | Push to trigger remote → Push to gitea |
| DOWN | Push to GitHub only, print warning, cron catches up in 6h |

## Reference

- `references/gitea-api-token.md` — creating Gitea API tokens for Git auth
