# Pipeline & CM-stage architecture — generation to Ansible deployment

Server-side map of what actually runs, read from source. Complements the UI-facing
code-gen flow in SKILL.md and the runtime constraints in cm-sandbox-convergence.md.
All paths relative to `platform/backend/`.

## Two engines coexist — know which one answered
1. **AgenticPipeline** (`pipeline/pipeline_engine.py`, entry `POST /api/pipeline/start`
   via `routers/pipeline.py`) — phase-agent chain, wired and primary. Phase handlers:
   CLARIFY → GENERATE → FORMAT → STATIC_ANALYSIS → INIT → VALIDATE → PLAN_REVIEW →
   PLAN → APPLY_REVIEW → APPLY → (CONFIGURE → VERIFY) → COMPLETE; any failure →
   ESCALATE (human intervention). Each agent returns `{success, next_phase}`;
   the engine checkpoints `IaCState` after every transition (`resume_pipeline`,
   `handle_human_intervention`, `approve_plan` all reload from StateRepository).
2. **LangGraph WorkflowOrchestrator** (`modules/workflow_engine/orchestrator.py`,
   `/api/workflow`) — SessionState DAG (CREATED→CLARIFY→CODING→VALIDATING→PLANNING→
   APPLYING→TESTING→GIT_PUSH→CI_*…). The Celery coder path lives here; the CM
   stages are framework-free precisely so this engine can adopt them later.
   When tracing a bug, confirm WHICH engine the request entered before reading code.

Note `routers/generations.py` (`/api/generations`) is DEPRECATED (`X-Deprecation`
header points at `/api/pipeline/runs`).

## After APPLY: the CM routing decision
`ApplyAgent` finalizes with spec-first routing (`services/spec_components.py::resolve_cm_tool`):
- A composite spec's CM component WINS; flat specs consult the project's `cm_tool`
  election (projects column, migration 019) as fallback only.
- Tool ≠ `none` → CONFIGURE; else COMPLETE. `/api/pipeline/start` pre-resolves the
  election (`_resolve_project_cm_tool`) and raises 422 UNSUPPORTED_CM_TOOL up front —
  an unsupported tool stored in DB fails at start, not 40 min into a converge.
- Degradations (no adapter, unknown project, pre-migration DB) resolve to `none` +
  warning — they SKIP CM stages rather than failing a deploy that never asked.

## CONFIGURE/VERIFY stages (`agents/cm_stage_agent.py`)
Two thin agents: `CmStageAgent("converge")` (mutating) → VERIFY; `CmStageAgent("verify")`
(look-only) → COMPLETE. Policy they owe the engine:
- Decline defensively: `initialize()` returns False without project_id + real cm_tool.
- Verdicts mirror the persisted `cm_runs` row — no path reports success without the
  container agreeing (`succeeded` advances; anything else escalates; substrings in
  the error column matching "substrate had a bad day" classify RETRYABLE, rest FATAL).
- Logs republished onto the PIPELINE WebSocket channel (`cm_stages.make_session_bridge`).

Orchestration seam (`services/cm_stages.py`, framework-free — no FastAPI/ORM):
- `ensure_binding` find-or-create idempotent; re-read after write to win unique races.
- `launch_inline_run` executes IN-PROCESS (not Celery) so events land on the session's
  own WS channel; Celery `cm_converge`/`cm_verify` (queue `cm`) exist for the HTTP lane.
- THE ROW PRECEDES THE WORK: `cm_runs` written `queued` before execution — a crash
  leaves a visible queued row, never invisible work.

## Inventory comes from the state file, not from guessing (`services/cm_inventory.py`)
- Reads `<work_dir>/terraform.tfstate` `outputs` block directly (NOT `tofu output`:
  subprocess on hot path + stdout truncation cap). Recognizes shapes tofu emits
  (`web_public_ips`, name→dns maps) → host list.
- NEVER invent address/user/port (None everywhere else); hosts without identity are
  dropped into `discarded`; missing/corrupt state = empty inventory + warning, not error.
- Hosts written back onto the binding BEFORE the run — the mounted workspace always
  reflects what was actually deployed.

## Runner engine (`services/cm_runner.py`) — argv-only, sync-pure
Same module drives the API process (`asyncio.to_thread`) and the Celery worker.
Rules it refuses to break:
1. NO SHELL EVER — every spawn is an argv list; ids/playbooks/overrides are data.
2. NEVER FAKE SUCCESS — missing docker/image/secret raises `CmRuntimeError`; a CLI
   absent from the pinned image raises `CmCliUnavailable` classified
   `cli_unavailable:<program>` BEFORE spawning.
3. Secrets pass through ENVIRONMENT only: `secret_ref` is an OpenBao KV path; the
   value enters the container as a single bare `-e CM_SECRET` (never argv/ps/logs).
4. Hard wall-clock timers kill whole process groups (`docker run` in own session).

Key functions: `resolve_image` (pinned `iacgenie-runner-cm-<tool>:<RUNNER_VERSION>`;
pins single-sourced in `infra/runner-images/versions.env` — ansible-core 2.19.x is the
ceiling on bookworm/python 3.11), `prepare_workspace`, `build_argv`, `run_stream`,
`execute_cm_run`. Sandbox lifecycle (`spawn_node_containers`, `sandbox_argv`) reuses
the same argv tables.

Workspace layout `<CM_WORKSPACE_ROOT>/<project_id>/<binding_id>/`:
- ansible: `inventory.ini` (INI stanzas with `ansible_host/port/user` hostvars +
  group sections) + `site.yml`; chef: `attributes.json`; puppet: Bolt `inventory.json`.
- `site.yml` sourced in STRICT precedence: bound Gitea repo (`repo_url`, fetched via
  `gitea_client`) → inline `config.playbook_content` (only when NO repo — inline wins
  as newer truth) → in-workspace `config.playbook` path (absolute/`../` rejected).
  A binding that DECLARES a repo converges from it or raises `CmBindingRejected` —
  never silently substitutes local content the user never reviewed.
- Default argv vectors: converge `ansible-playbook site.yml -i inventory.ini`;
  verify adds `--check --diff`. Chef has NO native noop — its "verify" is an InsSpec
  preflight that proves profiles parse and nothing more; never present it as simulated apply.
- Basename allowlist per tool (`{ansible-playbook, ansible, ansible-lint, ansible-galaxy}`);
  `inventory_mode` (tofu_outputs/manual, migration 024) records WHERE hosts came from —
  both modes render `binding['inventory']` identically.
- `filter_inventory_for_target`: case-sensitive hostname/address equality; blank target
  returns full inventory — caller decides acceptability, the function never refuses.

## Standalone CM HTTP surface (`routers/cm.py`)
Bindings CRUD, `/runs`, `/verify`, `/dry-run`, `/preview`, `/sandbox/deploy` (throwaway
node containers), `/remediate`, `/gitea/status`, `/repo-check`. Same runner code as the
pipeline stages — one implementation trusted by both hosts is the design intent.
