# Frontend rebuild + live-testing gotchas (IaCGenie local dev)

## Rebuilding the frontend image
Build context MUST be `platform/` (NOT `platform/frontend/`):
```
docker build --platform linux/amd64 -t iacgenie-frontend:latest \
  -f platform/frontend/Dockerfile platform/
```
The running container is pinned to an image ID, so `docker restart` will NOT pick up a
rebuilt tag. You must remove + recreate:
```
docker rm -f iacgenie_frontend
docker run -d --name iacgenie_frontend --restart unless-stopped \
  -p 127.0.0.1:3002:80 \
  -v <repo>/platform/frontend/nginx.conf:/etc/nginx/conf.d/iacgenie.conf \
  --network iacgenie_default iacgenie-frontend:latest
docker network connect iacgenie_iacgenie-backend iacgenie_frontend
```
The `network connect` step is required so nginx can resolve `iacgenie-backend:8010`
(the compose proxy target). Verify the new bundle is served:
```
docker exec iacgenie_frontend grep -l <new-testid> /usr/share/nginx/html/assets/*.js
```

## Backend session cache + generator auto-adopt
- The backend caches workflow sessions in memory (log line `db_version=N > mem_version=M`).
  Direct DB edits to `generation_jobs.status` need a `docker restart iacgenie_backend` to take effect.
- GeneratorUI's auto-adopt (`pickMostRecentResumableSession`) grabs the newest RESUMABLE session
  (CLARIFY/HUMAN_REVIEW/CODING/VALIDATING/PLANNING/APPLYING/TESTING) and SKIPS terminal states
  (COMPLETED/FAILED/ABORTED). So a stuck HUMAN_REVIEW session blocks reaching a COMPLETED
  session's results mount.
- To reach a completed session's workspace: set the stuck session to ABORTED in the DB,
  restart the backend, reload the generator.

## tofu_runner has no git binary (pre-existing gap)
The runner image lacks `git`, so any generated code using `git::https://` module sources fails
`tofu init` with "git must be available and on the PATH". Plain-resource prompts pass.
Fix = add git to the runner image (separate task).

## Driving the generator E2E (headless walkthrough / video)
Sequence that works on the live stack (plain-resource prompts only — see git gap above):
1. Load `/generator` on a clean landing (no resumable session — see auto-adopt above).
2. Fill the prompt textarea with the NATIVE SETTER + bubbling `input` event (React controlled
   inputs ignore `.value=`), then DISMISS `#prompt-suggestions-listbox` BEFORE clicking submit —
   the suggestions dropdown overlays the Generate button and its pointer-events intercept the
   click (strict-mode/timeout error otherwise).
3. Clarify can ask MULTIPLE rounds — click "Skip questions" in a poll loop until the page leaves
   CLARIFY; do not assume one skip suffices.
4. Wait for the literal text "Plan Approval Required", then click "Approve Plan & Continue".
5. The results mount renders the directory-scoped workspace: `[data-testid=directory-tree]`,
   `scoped-tabbar`, `scoped-pipeline-panel`, and ONE `[data-testid=next-action-btn]`.
6. Drive the pipeline by clicking `next-action-btn` repeatedly; poll `[data-testid=pipe-progress]`
   ("n / 6 stages") and the dir badge (`[data-testid^=dir-badge-]`: ready→running→approve→done)
   between clicks.

Pitfall — apply 409s on a stale plan sha: the workspace Plan stage REGENERATES the plan, which
invalidates any earlier approval. The server refuses apply unless the CURRENT plan sha is approved
("Approve the plan before applying"). Confirming the simulated-apply modal must call
`approveTofuPlan(sessionId)` for the latest sha before `runStage('apply')`; a bare apply after a
regenerated plan returns 409.

## Recording a demo video
- Capture frames with Playwright `browser_start_video`/`browser_stop_video` (NOT
  `browser_start_recording`, which records actions, not pixels). Call
  `browser_video_show_actions` first for an annotated cursor.
- A recording persists across tool calls; starting a second while one is active errors
  ("already been started"). Always `browser_stop_video` before re-starting; stopping finalizes
  the file and returns its path.
- Keep captures SHORT: the access JWT lives ~15 min and a recording that outlives it floods 401s
  and stalls the UI mid-flow.

## Fresh auth before a long capture
- Decode `iacgenie_token`'s `exp` first; if <~10 min remain, re-login before recording.
- `/signin` auto-redirects while ANY auth state exists. To force the form clear ALL FOUR
  localStorage keys — `iacgenie_token`, `iacgenie_refresh_token`, `iacgenie_user`, `iacgenie-auth`
  — then reload. Clearing only `iacgenie_token` is not enough. Dev users come from
  `scripts/seed-dev-data.sh` (read it; don't hardcode creds).

## Clean slate before a demo run
Auto-adopt hijacks the screen with any resumable session (above). Before a capture, abort every
non-terminal session AND flush the in-memory cache, then reload `/generator` and confirm a clean
landing (no `· <sessionid>` header):
```
docker exec iacgenie_postgres psql -U iacgenie -d iacgenie -c \
  "UPDATE generation_jobs SET status='ABORTED' WHERE status NOT IN ('COMPLETED','FAILED','ABORTED');"
docker exec iacgenie_postgres psql -U iacgenie -d iacgenie -c \
  "UPDATE session_states SET status='ABORTED' WHERE status NOT IN ('aborted','ABORTED','COMPLETED','FAILED','');"
docker restart iacgenie_backend
```

## Diagnosing "apply won't complete"
The pause banner is generic — get the real error before retrying.
- **"transformed config failed tofu validate; apply refused"**: the orchestrator rewrites provider
  overrides for Floci then runs `tofu validate` and pauses on failure. Reproduce to see the actual
  compiler error: `docker exec iacgenie_tofu_runner sh -c 'cd /workspace/sandboxes/<sid>* && tofu validate -no-color'`.
  Usual cause: the transform PRUNED an unsupported resource but left `outputs.tf` referencing it →
  "Reference to undeclared resource" (a codegen/transform mismatch, not a frontend issue).
- **"simulated apply blocked: profile 'plan-only' ..."**: `decide_profile` uses the DB's explicit
  `sim_profile_id` if set, else auto-downgrades to `plan-only` when `analyze_stack` finds ONLY
  Floci-unsupported resources. Floci emulates only these prefixes:
  `aws_s3_ aws_dynamodb_ aws_sqs_ aws_sns_ aws_ssm_ aws_secretsmanager_`. Run `analyze_stack` on the
  sandbox dir from inside `iacgenie_backend` (`sys.path[:0]=['/app','/app/services']`); `kept=[]`
  means the guard is correctly refusing unsupported infra — not a bug.
- **Floci reachability** must be checked from INSIDE the backend container — host-side curl cannot
  resolve the compose DNS name. From `iacgenie_backend`, resolve `iacgenie-floci` (e.g.
  `getent hosts iacgenie-floci`) and confirm something answers on port 4566. If DNS resolves but the
  port doesn't, the Floci container/network is the culprit, not the sim guard.

## Trust-but-verify: the coder can diverge from the approved spec
The approved SPEC may say "one resource" while the coder agent emits a different/larger stack
(e.g. a full VPC). Before approving a plan, inspect what was actually generated:
`docker exec iacgenie_backend sh -c 'grep -h "^resource" /workspace/sandboxes/<sid>*/*.tf'`.
If the types fall outside the Floci prefixes above, apply is blocked by design — re-prompt with an
explicit single-resource constraint or accept the guard is correct.
