# E2E Generation-Run Unblocks (prompt → code → stages → fix loop)

Concrete blockers hit while driving a FULL end-to-end generation run through the real UI (not just unit tests), with the verified cure for each. These are the failures that only surface when you exercise the live stack — each side's unit tests stay green.

## The human-review Approve button is gated on diagram status

`InlineReviewPanel` keeps **Approve & Continue** disabled while `diagram == null || diagram.status === 'pending'`. It only unlocks on `ready`/`error`, or after an ~8-minute wait-window expires (`gateWaitExpired`). So a stuck-pending diagram bricks the gate long before any real error.

- Symptom: spec panel renders, but Approve stays greyed and the note reads "Architecture diagram is still rendering".
- Diagnose: `GET /api/workflow/{sid}/diagram` → `status: pending` with NO matching `generate_diagram_task[...] received` line in `docker logs iacgenie_celery_worker`. The auto-enqueue rides the clarify-completion path (`services/diagram_trigger.maybe_enqueue_diagram`) and can be missed for a session.
- Cure WITHOUT waiting 8 min — enqueue manually from the worker container:
  ```
  docker exec iacgenie_celery_worker python3 -c "from celery_worker import generate_diagram_task; generate_diagram_task.delay(session_id='<sid>', refined_spec=<spec_dict>)"
  ```
  The sidecar renders in seconds; confirm with `generate_diagram_task[...] succeeded` in the worker log, reload the generator, and Approve unlocks. Grab `<spec_dict>` from the session's stored spec (generation_jobs.refined_spec, double-decoded JSON — see SKILL.md) or pass a minimal `{'provider':'aws','resources':[...]}` just to unstick the gate.
- Do NOT debug the Approve button's click handler first — the disable is a deliberate gate, not a broken click.

## Model-config `provider` drives litellm routing — use `custom`, never `openai`

The saved `model_configs.provider` value decides how litellm is called. With `provider='openai'` the clarify/coder path passes the **bare** model name to litellm, which rejects it:

```
litellm.BadRequestError: LLM Provider NOT provided. Pass in the LLM provider you are trying to call.
You passed model=unsloth/Qwen4-35B-A3B-MLX-4bit ... pass e.g. 'huggingface/starcoder'
```

Only `custom` (and the lmstudio/custom family) get the `openai/` prefix litellm needs (`openai/<model_name>`).

- Trap: the wizard's **"Test Connection" (`POST /api/model-configs/{pid}/test-body`) PASSES** with the wrong provider because it only probes `{base_url}/models` — it never exercises the litellm completion path. So a green test + a failing generation is the signature of this exact mismatch.
- Cure: set the row's `provider` to `custom` (`PUT /api/model-configs/{pid}/{cid}` with `"provider":"custom"`), keeping base_url ending `/v1` and a non-empty dummy api_key. Verify the SAVED row's `provider` column, not the wizard's displayed label.
- Related non-fatal noise: litellm logs `This model isn't mapped yet ... model_prices_and_context_window.json` DEBUG lines for custom models — those are cost-map lookups only and do NOT fail the call. Don't chase them; the real failure is the `BadRequestError` above.

## Backend image build context grabs the wrong requirements file

The backend image builds with context `platform/`:

```
docker build --platform linux/arm64 -t iacgenie-backend:latest -f platform/backend/Dockerfile platform/
```

Docker `COPY` resolves against the **build context**, never the `-f` Dockerfile's own directory. A bare `COPY requirements.txt` therefore picks up the stale monorepo-era `platform/requirements.txt` (unsatisfiable pins like `pydantic>=2.41.5`) instead of the live `platform/backend/requirements.txt`, and pip install dies on a version the running container clearly doesn't use.

- Fix: `COPY backend/requirements.txt /app/requirements.txt` (context-relative path).
- General rule: when a repo carries two same-named config/requirements files at different depths, every COPY must state the context-relative path explicitly.
- After rebuilding, prove the swap: `docker inspect iacgenie_backend --format '{{.Image}}'` vs `docker images iacgenie-backend:latest`, then recreate via the full canonical compose invocation (env file included).

## Frontend/backend wire-vocabulary mismatches are invisible to per-layer tests

When a card adds BOTH sides of an API (a frontend service that POSTs + a backend router that guards), each side's unit tests pass because each is internally consistent — but they can disagree on a string vocabulary at the boundary. Observed: the stage-fix UI sent a concrete tool id (`opentofu`) while the router dispatched on coarse families (`tofu`/`cm`), so every Fix-with-AI request returned `400 UNKNOWN_STAGE` with a green suite on both sides.

- The ONLY catch is firing the real request. When verifying any client/server-boundary change, capture the actual request body (network listener or a `fetch` wrapper in `page.evaluate`) and diff the WIRE field values against the receiver's accepted vocabulary — never trust either side's mocks.
- Fix pattern: translate at the boundary (a `toWireTool()` mapper in the frontend service) and pin the wire format in the consumer's test; update any test that asserted the old wire value.

## Stage-run + Fix-with-AI loop, verified live

The redesigned IDE workspace runs the full loop end-to-end: prompt → clarify → human-review gate (+ diagram) → code gen → Monaco workspace → **Run full pipeline** → per-stage chips (fmt/init/validate/security/plan/apply for OpenTofu; syntax-check/lint/check/deploy for Ansible) → a genuine stage failure surfaces inline with a **Fix with AI** button → POST `/api/tofu/{sid}/stage-fixes` → review dialog with attempt chip (n/3) + per-hunk Accept/Reject → accept writes buffers and auto re-runs the failed stage (bounded retries).

- Safety doctrine holds: only an explicit Accept mutates code; Reject/stale/capped states render distinct panels and never fake a patch.
- Honest-limitation note: the strict hunks parser refuses prose/partial diffs and returns an EMPTY hunk list when the local model proposes no valid `@@` change — the UI then shows "select at least one hunk" rather than fabricating a patch. An empty proposal is a model-capability outcome, not a loop defect; the mechanics are still proven.

## Recording an E2E video when Playwright MCP video/screencast is unavailable

The Playwright MCP `browser_start_video`/`browser_stop_video` pair reports "started" but produces NO artifact (the MCP-managed browser context lacks `recordVideo`; `stop_video` dies with ENOENT copying a nonexistent `.webm`). CDP `Page.startScreencast` via `browser_run_code_unsafe` also fails: the server evals code with no `require` AND no dynamic `import()` ("A dynamic import callback was not specified"), so you cannot write files from inside it.

If `browser_start_video` DOES produce an artifact in your environment, prefer it: pass explicit `size` (e.g. 1440×900) + `fps` (+`cursor: true` for demo usability); the mp4 exists only AFTER stop — ffprobe-verify duration/size before sending, and transcode AV1→H.264 (`ffmpeg -c:v libx264 -preset veryfast -crf 30 -an -movflags +faststart`) for Telegram.

WORKING recipe that produces a real MP4:
1. Drive the flow + capture frames in ONE `browser_run_code_unsafe` call using `page.screenshot({path})` — THIS works (it is Playwright's own API, not your `require`), e.g. `await page.screenshot({path:'/tmp/e2e_frames/frame_001.png'})`. Pre-`mkdir` the frame dir from the shell first (screenshot does not create parent dirs). Click React buttons with `page.evaluate(()=>btn.click())`, NOT coordinate clicks — coordinate `mouse.click` frequently fails to fire handlers in this app while JS `.click()` always works.
2. Assemble with ffmpeg concat demuxer: per-frame `duration` lines in a list file, repeat the last frame, then `ffmpeg -f concat -safe 0 -i list.txt -vf scale/pad/format=yuv420p -c:v libx264 -crf 23 -r 25 -movflags +faststart out.mp4`. Verify with ffprobe (duration/size) and extract 2-3 frames (`ffmpeg -ss T -i out.mp4 -frames:v 1`) to confirm they are not blank (a real UI frame is >100KB PNG).

## Fresh-session model config: pass project_id or CLARIFY dies on a dead default

`POST /api/workflow/start` WITHOUT `project_id` falls back to a default model config pointing at `llama3 @ http://host.docker.internal:1234` (LM Studio, dead) → ClarifyAgent "Residency preflight failed ... not served" → session FAILED instantly. ALWAYS include `project_id` of a project whose `model_configs` row is `provider='custom'` → Splash (`unsloth/Qwen4-35B-A3B-MLX-4bit`, base_url `.../v1`). A benign `Circuit breaker open for provider unsloth` WARNING still falls back to direct litellm and succeeds.

## Generated-code pipeline stage failures are usually MODEL output quality, not infra

On a clean run the stage runner passed Format/Init/Validate/Security then FAILED Plan. Root causes seen: (a) Validate — LLM emits cross-file reference mismatches (`aws_vpc.main` referenced but resource named differently) → `tofu validate` 9 errors; (b) Plan — LLM adds an S3 `backend` block, and the sandbox has no AWS creds → "No valid credential sources found / no EC2 IMDS role". Diagnose by running the tofu command manually in the sandbox: `docker exec iacgenie_tofu_runner sh -c 'cd /workspace/sandboxes/<sid> && tofu validate -json'` (or `tofu plan -out=tfplan`). These are honest outcomes to show, not defects to hide; the Fix-with-AI loop exists precisely for (a).

## Injected browser session wiped by the boot-time refresh probe

A correctly shaped three-store localStorage injection (see SKILL.md Auth section) can STILL bounce to /signin: on startup the app calls `POST /api/auth/token/refresh`; when that returns 401 `TOKEN_EXPIRED`, the auth guard CLEARS all three stores and redirects.

- Verified mechanism: the unified `POST /api/auth/token` login response contains NO refreshToken, and the refresh endpoint rejects an access token even while it is still unexpired — so an access-token-only injected session ALWAYS fails this probe. Confirmed by probing refresh directly with a fresh valid token → 401.
- Signature (distinct from a malformed blob): after reload, `iacgenie_token` is GONE and `iacgenie-auth` is reset to `{user:null,token:null,isAuthenticated:false}`. Keys VANISHING means the guard erased them — do not re-debug the injection shape.
- Diagnose via the newest `console-*.log` Playwright writes under `~/.hermes/product-demo-video/recordings/` — it shows the refresh 401 + "Token has expired and cannot be refreshed" wipe sequence, plus which authenticated fetches fired first.
- Workaround directions (NOT yet proven — verify before relying on them): route-mock/intercept `/api/auth/token/refresh` to return 200 (or block it) before page load, or mint a session WITH a real refreshToken via the legacy `POST /api/auth/login` (returns `data.token` + `data.refreshToken`) and inject that complete pair.

## Showing generated code in Monaco: the editor mounts only AFTER the plan gate

The generator's Monaco workspace (`MonacoWorkspacePanel` + PROJECT FILES tree) is NOT visible while the run is parked at the spec or plan-approval gate — `.monaco-editor` first appears after the approving resume completes the pipeline. For a "run the workflow and show me the code" demo through the UI:

1. Abort any auto-adopted stale session (the generator hijacks the screen with the newest resumable row — see SKILL.md adoption pitfalls).
2. Submit the prompt via `[data-testid=generator-submit-button]`; click "Skip questions" to force-finalize the spec straight past clarify.
3. CODING runs ~45–60 s; the run parks at "Infrastructure Plan Approval Required" — click Approve Plan & Continue (native `.click()` via evaluate).
4. Wait ~30 s: `.monaco-editor` mounts with the file tree (versions.tf / variables.tf / main.tf / outputs.tf). Click a file-tree node to switch the editor buffer.
5. `window.monaco` is NOT exposed globally — inspect rendered code from the DOM: `.view-lines .view-line` text nodes. Those are virtualized (only visible lines exist in the DOM), so DOM line count ≠ file length — never conclude the file is truncated from it. Screenshot the viewport for the deliverable.
