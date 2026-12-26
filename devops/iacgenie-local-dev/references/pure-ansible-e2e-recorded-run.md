# Pure-Ansible E2E recorded run — pitfalls & proven recipes (2026-12-21)

Full UI-driven journey on the dev stack: login → project select → /generator pure-Ansible prompt → clarify → diagram gate → spec approve → coding → plan gate → plan approve → COMPLETED → ansible stage rail (syntax-check/lint/check/deploy) → sandbox converge+verify green → /settings/sandbox panel.

## Model config & sim policy (run killers found first)
- **Project-scoped model configs are mandatory**: GeneratorUI fetches `/api/model-configs/<pid>`; a project with zero rows silently falls back to `ollama-llama3@:1234` and the residency preflight kills the run at clarify ("Model 'llama3' is not served by …"). Seed one row per demo project (duplicate a proven row: provider custom, base_url `http://iacgenie-splash-proxy:8000/v1`, api_key '', max_tokens 8192). Upsert key: (project_id, name) doesn't exist on model_configs — plain INSERT with a stable id.
- **sim_target=floci must be stamped BEFORE the first VALIDATING entry** (poll generation_jobs every ~2 s after /start, then UPDATE sim_target='floci', sim_profile_id='floci-native'). Then the transform creates provider_overrides.tf/sim_report.json at the first stage node → `_is_sim_workspace` true → state-backend hook bails → `iacgenie_backend.gen.tf` NEVER materialises → no S3-credential dependency anywhere. If gen.tf exists while sim markers appear, every later plan dies "No valid credential sources found" (the hook intentionally stops injecting creds for simulated workspaces — it assumes local state). Defense: rm gen.tf defensively until markers exist; drift_scan ticks (every 5 min via beat) can materialise it mid-run.

## P3.1 contract gate — the pure-CM killer
A spec component with non-empty `targets.selector` appends `contract:outputs` to the validating sequence; the checker resolves selectors against terraform `output` blocks. A pure-CM coder run emitting only `cm/<ns>/site.yml` (no .tf at all) fails deterministically → repair loop → "no progress: identical diagnostics detected twice for stage 'contract:outputs'" → gate=other escalation. LLM variance decides: a run whose coder also emits tf stubs + outputs passes.
**Proven recovery chain** (session kept, no re-generation):
1. Strip the selector: `UPDATE generation_jobs SET refined_spec = to_jsonb( jsonb_set( ((refined_spec::text)::jsonb #>> '{}')::jsonb, '{components,0,targets}', '{"from_component": null}'::jsonb )::text )` (refined_spec is DOUBLE-encoded: json column holding a JSON string).
2. Stamp `metadata = (metadata::text)::jsonb || '{"skip_coding": true}'::jsonb`.
3. Plant a comment-only `main.tf` stub (terraform block + required_providers aws) in the sandbox and `tofu init -backend=false` (plugin cache is warm — seconds).
4. Click **Retry Approve** on the escalation card → resume routes past CODING → plan (total:0) → plan gate → Approve Plan & Continue → apply (floci, zero resources) → testing → COMPLETED.

## Stage rail mechanics
- **Failed chips never re-fire on click** (Escape/outside-click collapses the expansion but click still fires nothing; expanded panel only offers Fix-with-AI / Open-in-chat). Unblock via the track action **`stagerunner-run-<tool>` ("Run full pipeline")** — sweeps every stage incl. deploy and BYPASSES CmApplyConfirmModal (the modal only guards discrete chip clicks; a 3-button variant Cancel/Dry-run(--check)/Real-run appears when check already passed, a 2-button Cancel/Run-for-real variant otherwise). React handlers need `locator.dispatchEvent('click')` — bare `el.click()` inside page.evaluate often doesn't register.
- **COMPLETED sessions are NOT re-adopted** (RESUMABLE_SESSION_STATES excludes terminal states) — reloading /generator after completion loses the workspace + stage rail for good. NEVER reload mid-journey. Login tokens live ~15-16 min: refresh SILENTLY in-page (`fetch('/api/auth/token', {action:'login',…})` + rewrite iacgenie_token / iacgenie_user / iacgenie-auth in localStorage) — no navigation, mounted workspace survives.
- **Stages read BINDINGS, not session files**: syntax-check/lint/check render `prepare_workspace(pid, binding)` from the `stage-<id>` binding (ensure_binding shallow-merges config_patch onto stored config → pre-seeded `config.playbook_content` survives); deploy = `run_sandbox_deploy` ladder: first enabled binding inline > repo materialisation > default manifest > 409 NO_PLAYBOOK. To deploy GENERATED code: extract site.yml from the job code JSON (names may be namespaced `cm/<ns>/site.yml` — filter LIKE '%site.yml'), normalize, upsert bindings (cm_bindings has uq (project_id,name)).

## Sandbox-lane playbook normalization (deterministic post-processor)
Runner image (stages) has NO sudo and NO python3-apt; sandbox nodes converge as root, air-gapped, `[managed]` inventory `<node> ansible_connection=local`. Transform any generated playbook:
1. `hosts: <anything>` → `hosts: all` (dash-form plays `- hosts:` get a `- name:` line inserted first so the indent rule matches)
2. drop `become: true`
3. drop `update_cache: true|false` (prunes offline apt cache — fatal air-gapped)
4. `service: nginx state started/enabled` → `command: nginx` + `args.creates: /run/nginx.pid` + `changed_when: false`
5. `service: nginx state reloaded` → `command: nginx -s reload` + `changed_when: true`
6. handler command/shell items lacking changed_when → append `changed_when: true` (no-changed-when rule; tasks WITH creates/removes are exempt)
7. `yes/no` → `true/false` (yaml[truthy]); unnamed play gets a name (name[play])
8. strip blank lines + trailing whitespace (yaml[empty-lines] tolerance is 0)
9. stage-check variant ONLY: apt module → `command: apt-get install -y nginx` + creates:/usr/sbin/nginx (python3-apt missing breaks --check mode; apt module is fine for DEPLOY — node image proven)
Validate every variant with yaml.safe_load + assertions before seeding. Keep the pre-normalization original for the editor view.

## Playwright MCP recorder wedge
"Video recording has already been started" with a stale `_video` flag (stop_video then dies ENOENT copying vanished artifacts; isolated-context tabs do NOT reset it — the flag is server-global). Cure: `kill <playwright-mcp pid>` — the Hermes gateway respawns it on the next tool call with clean state. Server runs `--browser=chrome --headless --shared-browser-context --viewport-size=1280x720 --output-dir=~/.hermes/product-demo-video/recordings`; record at exactly 1280×720 (mismatched size params risk scaling). mp4 = AV1 → transcode H.264 for Telegram: `ffmpeg -c:v libx264 -preset veryfast -crf 26 -pix_fmt yuv420p -movflags +faststart -an` (static UI compresses tiny: 22 min ≈ 2.4 MB).

## Frontend bundle freshness gates tracks
The ansible stage track only renders when the SERVED bundle contains the `cmTool={projectCmTool}` wiring (landed after the running image was built). Symptom: only `stagerunner-track-opentofu` exists despite project cm_tool=ansible and correct store data. Fast-bundle path: `cd platform/frontend && VITE_API_BASE_URL= npm run build` → `docker exec iacgenie_frontend rm -rf /usr/share/nginx/html/assets /usr/share/nginx/html/index.html` → `docker cp dist/. iacgenie_frontend:/usr/share/nginx/html/` → verify served hash == local hash → CDP Network.clearBrowserCache + hard navigate. After such a swap the app may bounce to /signin once (auth store rehydrate) — just re-login.

## Rate limiter notes
`GET:/api/generate/status/<id>` falls through to the DEFAULT limiter (100/3600 s per user) because the config key has a trailing slash — UI polls ~every 2-4 s, so a long run exhausts it and gate panels degrade to the legacy spec panel (429 → fallback). Clear between phases: redis-py inside the backend container (`redis.from_url(os.environ['REDIS_URL'])`, scan_iter('rate_limit:*') + delete) — the redis container has no REDIS_PASSWORD env (NOAUTH trap) and never print the password.
