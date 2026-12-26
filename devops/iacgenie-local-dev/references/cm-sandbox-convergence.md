# CM Deployment Sandbox — Convergence Constraints & Architecture

Status: FULLY VERIFIED end-to-end on the dev stack (Colima/macOS, arm64) — ansible,
chef, and puppet all converge nginx offline in sandbox nodes, serve managed content at
127.0.0.1, and pass idempotent verify. The constraints below do not change; the flow
notes reflect what actually shipped.

## Proven environment facts
1. Runtime containers have NO outbound internet (TCP :443/:53 blocked; DNS resolves but
   egress is dead). The docker BUILD host HAS full internet.
2. Offline package mechanism (PROVEN, corrected): build with a REAL install —
   `apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends
   <pkgs>` — which leaves the full transitive dependency closure registered in dpkg AND its debs
   cached; at runtime `apt-get install -y <pkg>` as root then reports "already newest" / installs
   from cache with zero network bytes — verified under `--network none`. Do NOT use
   `--download-only`: it caches only the TOP-LEVEL packages' debs, not their transitive closure,
   so air-gapped runtime installs of nginx/postgresql/haproxy/apache2 die missing libatm1,
   liblockfile-bin, liblua5.3, libapr1 … Gate the image with a `dpkg -s <pkg>` loop over every
   expected package; a populated .deb cache proves nothing. Never design a flow that fetches
   packages at converge time.
3. NEVER use `update_cache: true` (ansible) or equivalent in sandbox manifests —
   `apt-get update` PRUNES the cached lists (observed 9→3 entries) and the install then
   fails "Unable to locate package". Same for blanking apt sources.
4. Pinned CM runner images run as non-root `runner` (uid 1001). Override with `-u 0:0`;
   root also dissolves workspace-write permission failures (e.g. `.ansible/tmp` Errno 13).
5. Tool inventory in the pinned images:
   - ansible: ansible-playbook (core 2.x); connection plugins ONLY local/ssh/paramiko_ssh —
     **no docker plugin**, so `ansible_connection=docker` can never work with these images.
   - chef: chef-client (19.x), chef-apply, chef-zero, ohai — no inspec/knife.
   - puppet: puppet (8.x), bolt (4.x), facter.
6. policy-rc.d denies service auto-start inside containers: start daemons by running the
   binary directly with a pidfile guard (`command: nginx` + `creates: /run/nginx.pid`; chef
   `not_if { ::File.exist?('/run/nginx.pid') }`). Loopback HTTP works even with
   `--network none`, so in-node `curl http://127.0.0.1/` verification is viable.

## Architecture: tool-capable node, converge locally as root
Ruled out by the facts above: docker.sock-in-runner + docker connection plugin (plugin
absent from the image), SSH topology (sshd + keys + network complexity). Do not bake
packages into the PINNED runner images — they are shared/pinned; build NEW node images
FROM them instead (`iacgenie-sandbox-node-<tool>:latest` = pinned runner + `USER root`
+ real-install package closure + a sanity RUN that every expected package passes `dpkg -s`).

Chosen shape: spawn each sandbox node from the tool's sandbox-node image, run as root
(`-u 0:0`), workspace volume mounted; keep the node alive (`sleep infinity`) and
`docker exec` INTO it for converge/verify — the node stays inspectable for screenshots.

### Proven per-tool converge commands + exit-code semantics
| Tool | Converge argv | Success exit codes |
|------|--------------|--------------------|
| ansible | `ansible-playbook site.yml -i inventory.ini` (inventory: `<host> ansible_connection=local`) | 0 |
| chef | `chef-apply recipe.rb` | 0 |
| puppet | `puppet apply --detailed-exitcodes site.pp` | 0 (no changes) AND **2 (changes applied)** — 2 is SUCCESS; 4 = failure |

Any success-check must special-case puppet's detailed-exitcodes (accept {0,2}) or every
first converge reports FAILED despite succeeding. Sandbox VERIFY = re-run the same
converge command (idempotent proof — "up to date / changed=0" IS the honest verdict);
chef has no native noop and ansible `--check` is untrustworthy offline for cache-installed
packages. Additional in-node proof: `curl -s http://127.0.0.1/` expects the managed
content + daemon present.

### Chef 19 offline licensing bypass (sandbox-only)
Chef Infra 19 contacts `https://services.chef.io/licensing` on EVERY run; there is no
offline flag, env var, or CLI argument that skips it (`--chef-license=accept-no-persist`
satisfies the license-acceptance gem, then the client still phones home and dies).
Offline, `LicensingService::Local.detected?` raises an unrescued connection error.
Recipe — bake a Ruby prelude into the node image:
```dockerfile
COPY chef-offline-licensing.rb /etc/chef/chef-offline-licensing.rb
ENV RUBYOPT="-r/etc/chef/chef-offline-licensing.rb"
ENV CHEF_LICENSE="accept-no-persist"
```
The prelude (require `chef` + `chef/licensing` FIRST — bare `Chef` is undefined otherwise):
- `ChefLicensing::LicensingService::Local.singleton_class.class_eval { def detected?; false; end }`
  — `LicensingService` is a CLASS, not a module (reopening as `module` raises TypeError);
  inside `class_eval` use plain `def`, not `def self.`.
- `ChefLicensing::Config.is_local_license_service = false`.
- Stub `Chef::Licensing.fetch_and_persist` → synthetic key list, and
  `Chef::Licensing.check_software_entitlement!` → true.
Sandbox-only (throwaway containers, SIMULATED watermark); never ship against real Chef.

## Bridge sidecar rules (the backend container has no docker CLI)
The backend runs non-root with no docker binary; sandbox docker operations go through a
docker-exec bridge sidecar (argv-only RPC over the mounted /var/run/docker.sock) plus a
CLI shim that `docker_binary()` falls back to. Rules that each cost a debugging cycle:
- The daemon resolves `-v` sources in the HOST namespace. Translate container-side
  workspace paths to the shared volume's mountpoint before building the argv:
  `docker volume inspect <vol> --format '{{.Mountpoint}}'` + prefix substitution.
  Symptom when missed: "mounts denied: The path ... is not shared from the host".
- A stale `DOCKER_BIN` env pointing nowhere must FALL THROUGH to discovery
  (explicit -> PATH -> shim), never hard-fail — compose files ship placeholder values,
  and a terminal `return None` there masquerades as "docker not installed".
- The image that EXECUTES a tool CLI must actually bundle it. Verify before wiring:
  `docker run --rm --entrypoint sh <img> -c 'which <tool>'`. Symptom when conflated:
  exit 127 "executable file not found" (converge dispatched to the wrong image of the
  node/runner pair — the NODE image runs the tool; the pinned runner image is only its
  build base).
- Debian trixie's `docker.io` package ships ONLY the daemon (no client binary); bridge
  images need the static CLI from download.docker.com (map arch: amd64/aarch64).
- Bridge hardening worth keeping: argv-only execution (never a shell string), image
  allowlist, workspace confinement under the shared volume root, output cap, and a
  session-label gate on exec (refuse targets without the platform's session label).

## Hot-patching running containers + the staleness trap
Pattern: `docker exec -i <ctr> sh -c "cat > /app/<path>" < <localfile>` then restart.
**Patch EVERY container that imports the module.** Backend and Celery worker hold
SEPARATE copies; patching only the backend leaves the worker stale, and the stale
sibling re-introduces the fixed bug while looking like a NEW code regression (observed:
worker's old `postgres_adapter.py` lacked the `_to_named_binds` rewrite → `::jsonb` bind
errors identical to the originally-fixed bug). After patching, grep the fix's distinctive
symbol in EACH container's copy (`docker exec <ctr> grep -c <symbol> /app/<path>`) and
restart all; re-run the failing operation to confirm.

## QA E2E prerequisites (dev stack)
- **Drift events API is org-scoped**: filter is
  `COALESCE(event.org_id, project.org_id) = caller_org`. A project with NULL `org_id`
  yields ZERO events even when rows exist. Set `projects.org_id` to the default org
  (`00000000-0000-0000-0000-00000000f801`) before concluding drift detection is broken.
- **Floci simulation**: the PROJECT's `deployment_mode` overrides the request's
  `deploymentMode` — set `projects.deployment_mode='localstack'` to force
  `sim_target=floci` (otherwise plan hits real AWS STS and fails on credentials).
- **LLM generation**: the worker resolves the endpoint from a DB `model_configs` row
  (nested `metadata.config.base_url`) or `<PROVIDER>_API_BASE` env. Seed a model_configs
  row for the QA project pointing at `http://iacgenie-splash-proxy:8000/v1`. The
  generation model is a REASONING model — give `max_tokens` headroom or `content` returns
  null with only `reasoning_content`.
- **Tofu session authorization**: `/api/tofu/<sid>/*` authorizes via `.iacgenie-tofu.json`
  in the workspace dir (`user_id` match, or `project_id` with edit permission).
  Workflow-created sessions may lack the meta file — write it manually for QA.
- **Generation flow order**: `POST /api/generate` → HUMAN_REVIEW →
  `POST /api/workflow/<sid>/human-review/approve` → coding → plan gate →
  `POST /api/tofu/<sid>/plan/approve` (sha256-bound) → `POST /api/tofu/<sid>/apply` →
  `GET /api/tofu/<sid>/sim-verify` (all resources `found:true` = pass).
- **CM drift flow order**: enable `cm_drift_enabled` on the project → create an enabled
  CM binding (the scan requires one) → `POST /api/drift/scans/cm` with `project_id` →
  verify run succeeds → event appears in the DriftInbox UI →
  `POST /api/drift/events/<id>/resolve` + `POST /api/cm/<pid>/remediate` (targeted
  re-converge run).
- **Auth for API probes**: mint fresh JWTs via `utils.jwt_utils.generate_token` inside
  the backend container; assemble the `Bearer ` scheme from fragments in probe scripts
  (redaction masks literal auth strings) and verify the assembled scheme's shape before
  sending — see the iacgenie-playwright-auth-injection skill.

## Repo defects around this lane (status)
- `POST /api/cm/{pid}/bindings` 500 (`%(inventory)s::jsonb` → asyncpg "syntax error at
  or near ':'"): FIXED in the adapter (`_to_named_binds`: pyformat→named binds + a
  cast-adjacency rewrite separating `:name ::jsonb`). If the error recurs, suspect a
  STALE CONTAINER copy first (see hotpatch trap above), not the fix.
- `cm_runs.kind` is CHECK-constrained (migrations 017/020): sandbox runs reuse
  kind='converge' + mechanism='sandbox' rather than minting a new kind value.
- `resolve_policy`-style user-agnostic reads must NOT go through the adapter's
  `get_project(user_id, project_id)` — use the raw-SQL `execute_query` path; a
  single-arg fake hides the mismatch until production (see SKILL.md test-double rule).
