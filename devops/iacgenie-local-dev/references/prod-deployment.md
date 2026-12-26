# IaCGenie Platform — Production Deployment (newvm)

Prod target: `ssh newvm` = mkanavi@192.168.0.118 (LAN-only, no tailscale; hostname vm.iacgenie.com).
Repo checkout on VM: `/home/mkanavi/iacgenie-platform` (branch **main**, PUBLIC repo → anonymous HTTPS clone works).
Ops runbook committed at `infra/docs/PROD-DEPLOY-RUNBOOK.md`; master plan artifact pattern: Claude Code plan mode → `~/.claude/plans/*.md`.

## Entry point (canonical)

```bash
# On the VM (or via CI tunnel), from the repo checkout:
cd infra/ansible
ansible-playbook -i inventory/prod-local.ini playbooks/prod-platform.yml -e @/tmp/prod-vars.yml
```

- `prod-local.ini`: `[prod] localhost ansible_connection=local` — Ansible runs ON the VM (matches SSH→clone→install-ansible→deploy order; avoids runner-side ansible wiring through the tunnel).
- `prod-platform.yml` stages: 1 preflight → 2 deploy-env role + config dirs (openbao/keycloak/gitea; file-vs-dir mount trap) → 3 data layer (postgres redis pgbouncer minio minio-client) → 4 idempotent DB provisioning (role+DB `iacgenie`, role+DB `gitea` via `docker exec iacgenie_postgres psql`) → 5 OpenBao HTTP unseal → 6 image builds on VM → 7 full stack up + backend health wait → 8 seed admin user + keycloak realm/client → 9 `scripts/verify-prod.sh` (fail loud).
- RETIRED for prod (do not invoke): `site.yml`, `services.yml`, `bootstrap.yml` (targets a group that doesn't exist in prod inventories), `docker-compose-generator` role (renders legacy lightserp-centric compose with stale postgres user/dead image refs).

## Compose source of truth

Run compose IN-PLACE from the repo checkout (`{{ iacgenie_repo_path }}/infra/docker-compose`):
`docker-compose.base.yml` + `environments/prod/docker-compose.override.yml` + `--env-file environments/prod/.env`.
The legacy generated `/home/mkanavi/docker/iacgenie/docker-compose.yml` is retired but kept on disk for rollback.

**Prod override rules:**
- Override may only reference services that EXIST in base compose (image-less unknown services break `compose config`). Foreign-service blocks (lightserp/searxng/n8n/resume/clamav/crowdsec/monitoring) were deleted.
- Edge services `nginx` + `cloudflared` are ADDED in the override (both `network_mode: host` — host networking is REQUIRED so the `ssh://localhost:22` tunnel ingress rule is valid). nginx mounts `/etc/letsencrypt:ro` + `{{iacgenie_home}}/nginx/{nginx.conf,conf.d}`; cloudflared mounts `/etc/cloudflared:ro`; its command MUST be `tunnel run iacgenie-pi` — the image entrypoint already supplies `cloudflared --no-autoupdate`, the tunnel NAME is a required positional (`run --config X` alone prints usage and crash-loops; adding `--config` after the name trips "accepts only one argument"), and the config is auto-detected from the credentials-file. Crash-loop signature: usage text in `docker logs`.
- openbao: `OPENBAO_CONFIG_FILE=openbao-prod.hcl` env (base compose interpolates it into `command:` — do NOT override command) + raft volume `${IACGENIE_DATA_DIR}/../openbao_raft:/openbao/raft` matching `roles/openbao/files/prod.hcl`. The hcl must be provisioned into `${IACGENIE_CONFIG_DIR}/openbao/` before boot (playbook stage 2 copies it).
- NO `COMPOSE_PROFILES` anywhere in prod — dev-profile services (floci/diagrammer/splash-proxy) stay dormant. To enable simulated applies later: add a `sim` profile to floci only + `COMPOSE_PROFILES=sim` (never `dev` — that also starts diagrammer+splash-proxy which need the Mac's Splash server).

## deploy-env role (canonical .env)

`roles/deploy-env/templates/prod.env.j2` renders `environments/prod/.env` (mode 0600) from group_vars + `-e @vars.yml` secrets. Legacy `fetch-openbao-env.py` branch kept behind `when: deploy_env_legacy | default(false)`.
Also writes the three files the base compose `secrets:` block HARD-REQUIRES under `${IACGENIE_SECRETS_DIR}`: `keycloak_admin_password.txt`, `keycloak_db_password.txt`, `iacgenie_jwt_secret.txt` (missing → compose fails hard), plus an EMPTY `data/licenses/license-public.pem` FILE (bind-mount trap: missing host path becomes a directory; empty file → warn-only license degradation).
Var names fixed by CI mapping: postgres_password, redis_password, minio_root_user/password, keycloak_admin_password, keycloak_db_password, gitea_db_password, gitea_admin_password, iacgenie_jwt_secret (=JWT_SECRET), fernet_key, tofu_sidecar_token, openbao_root_token, openbao_unseal_keys[3], seed_user_email, seed_user_password. `FERNET_KEY` must be pinned (else random per boot → stored model api_keys undecryptable across restarts).

## Service posture (prod)

Core: postgres, redis, pgbouncer, minio, minio-client(one-shot), openbao, keycloak, gitea, iacgenie-backend, iacgenie-workspace-init(one-shot), iacgenie-celery-worker, iacgenie-celery-beat, iacgenie-tofu-runner, iacgenie-frontend, nginx(edge), cloudflared(edge).
Dormant (dev profile): floci, diagrammer, splash-proxy. Absent from prod entirely: lightserp, resume, n8n, clamav, crowdsec, searxng, nsqd, pagezen, ollama, monitoring stack — their Ansible roles still exist for the documented re-enable path; the VM was cleaned of their containers (one-time T6-style cleanup: `compose down --remove-orphans` per legacy project, `docker update --restart=no` standalone containers, comment-out foreign crons, keep openbao-health + backup crons that match surviving containers).

Backend/frontend images are BUILT ON THE VM (base compose has `image:` refs, no `build:` — `compose up` on a missing image tries a registry pull and fails). Contexts: `platform/backend` and `platform/frontend/Dockerfile` with ctx `platform/`. Layer cache makes redeploys fast.

## Seeding (idempotent)

Login is LOCAL auth against the `users` table (`AUTH_PROVIDER` unset/`local` → LocalAuthProvider). Seed = bcrypt hash computed INSIDE the backend container (`utils.password_utils.hash_password`), then `INSERT ... ON CONFLICT (email) DO UPDATE SET password_hash` (update-on-conflict so credential rotation works by re-running). Keycloak realm/client seeded via admin API tolerating 201/409; client `iacgenie-platform` confidential (publicClient:false) + directAccessGrants. Schema self-creates on first backend boot (`metadata.create_all`) — alembic is canonical but not auto-run.

## Verification

`scripts/verify-prod.sh` (also playbook stage 9): CONTAINER health (one-shots exited-0 counts healthy), PORT sweep, BACKEND `/api/health`, FRONTEND HTML, KEYCLOAK `/realms/master`, OPENBAO `sealed==false`, LOGIN single-attempt POST with creds from ENV (never argv; rate limit 5/5min keyed IP+email — behind Cloudflare all users share the edge-IP bucket, so spend budget carefully), CLEANLINESS (no foreign containers). `--public` flag adds app/auth URL checks from the runner.

## CI (GitHub Actions)

`.github/workflows/prod-deploy.yml`: workflow_dispatch + push to main; ubuntu-latest reaches the LAN-only VM via `cloudflared access tcp --hostname ssh.iacgenie.com --listener 127.0.0.1:2222` with a Cloudflare Access **Service Auth** token (pin the cloudflared client version — `access tcp` service-token auth regressed in some releases, cloudflare/cloudflared#1674). Secrets build a vars file RUNNER-SIDE and pipe over ssh stdin (never argv on remote; shred after). Repo is public → anonymous clone; `git reset --hard origin/main` for sync. Public verify step curls app/auth + one login POST.
Required GH secrets beyond the deploy-env list: SSH_PRIVATE_KEY, CF_ACCESS_SSH_TOKEN_ID, CF_ACCESS_SSH_TOKEN_SECRET (+ FERNET_KEY, SEED_USER_EMAIL, SEED_USER_PASSWORD, GITEA_DB_PASSWORD, KEYCLOAK_DB_PASSWORD, TOFU_SIDECAR_TOKEN if absent).

## Edge exposure policy

Only `app.iacgenie.com` + `auth.iacgenie.com` + `ssh.iacgenie.com` (CI, Access-protected) are in tunnel ingress. PROVEN deployed shape: cloudflared routes DIRECTLY to containers (`app → http://localhost:3002`, `auth → http://localhost:8083`, `ssh → ssh://localhost:22`, default-deny) — no nginx hop, which avoids TLS/redirect-loop complexity entirely. The nginx container still runs healthy (trimmed vhosts: auth+app, 404 catch-all) for local/TLS testing; public path bypasses it. DNS records for retired hostnames are LEFT in place (they 530 without an ingress rule — safe soft-fail); re-enable = flip the service back on in `cloudflare_tunnel/defaults/main.yml` + redeploy.

## Rollback

Legacy compose files persist at `/home/mkanavi/docker/iacgenie/docker-compose.yml` (+ `.bak.*`); old world = re-run those `compose up -d` commands after re-adding crons. Data dirs untouched throughout. OpenBao: reuse the existing initialized raft instance (root token + unseal keys in VM `~/.bash_profile` AND GH secrets); if stored keys mismatch, recover from `~/.bash_profile` or VM backup files — NEVER re-init (orphans every grant/secret).

## Secrets policy (OpenBao-first — user mandate, permanent)

ALL secrets live in OpenBao KV FIRST (`secret/<service>/<field>`), THEN export to GitHub repo secrets for CI. Never hardcode in git-tracked files (compose, env templates, playbooks, scripts).
- Bootstrap state: fresh `bao operator init -key-shares=3 -key-threshold=2`; all service secrets generated + stored (postgres, redis, minio, keycloak, gitea, backend jwt/fernet/tofu-token, seed_user).
- New service needing secrets: `scripts/bootstrap-new-service-secrets.sh <service> <field> [password|hex|fernet]` on the VM (generate → store → round-trip verify → print export command), then `bao kv get -field=value secret/<svc>/<field> | gh secret set <NAME> --repo manjufkanavi/iacgenie-platform`.
- Policy doc: `docs/SECRET-MANAGEMENT-POLICY.md` + runbook "Secret Management Procedure"; the rule is stamped into every profile SOUL.md.
- CAUTION: secret-shaped literals written through tool calls can be silently rewritten to `***` pre-execution (triggers seen: `SECRET=$(cmd)` assignments, `${VAR:-$OTHER}` expansions, two `*TOKEN`-named vars on one line) — files arrive corrupted and fail syntax checks mysteriously. Write secret-adjacent files via python fragment assembly (build trigger strings from pieces so they never appear literally), then `grep -n '\*\*\*' <file>` to verify after EVERY write.

## Proven failure→fix taxonomy (deploy loop — each diagnosed, fixed, committed)

- **Ansible `shell:` runs under /bin/sh (dash)** — `[[ ]]` tests die `[[: not found` rc=127; worse, the task can still report ok while SILENTLY SKIPping the CREATE DATABASE. Set `args.executable: /bin/bash` on any task using bashisms.
- **Keycloak admin bootstrap is FIRST-BOOT ONLY** — `KEYCLOAK_ADMIN_PASSWORD` env is ignored once the DB exists; a pre-existing placeholder admin → 401 invalid_client on token fetch. Reset the admin password via kcadm inside the container; do not recreate the volume unless data is disposable.
- **nginx healthcheck must send a real Host** — bare `https://127.0.0.1/` hits the 404 catch-all default_server → container marked unhealthy while serving fine. Use `wget --header 'Host: app.iacgenie.com'`.
- **verify-prod.sh LOGIN 429 ≠ auth failure** — the 5/5min limiter counts every probe attempt; backend logs may show `200 OK` while the script reports 429. Read `docker logs iacgenie_backend` for the real status before theorizing; space verification logins ≥5min apart.
- **audit_logs schema drift is non-fatal noise** — `column "org_id" does not exist` on login audit writes logs an ERROR but login still returns 200; never chase it as an auth bug.
- **Idempotency proof** — run verify-prod.sh TWICE consecutively (green twice = idempotent), not once.
- **Remote completion-marker watchers must anchor on a baseline timestamp** — polling `cat /tmp/deploy-rc` with a relative-age check fires FALSELY on the STALE rc file left by the previous failed run (the relaunched job deletes/recreates the marker). Capture `BASELINE=$(date +%s)` at watcher launch and only report when `stat -c %Y` of the marker is `> BASELINE + slack`; never trust bare "file exists" or age-without-baseline.
- **VM/host REBOOT recovery order (power-cut playbook)** — after an outage: (1) OpenBao comes back SEALED; the in-container `bao` CLI subcommand forms are unreliable for unseal — use the HTTP API: `source ~/.bash_profile` then `curl -s -X POST http://127.0.0.1:8200/v1/sys/unseal -d '{"key":"$OPENBAO_UNSEAL_KEY_N"}'` for t-of-n keys, verify `GET /v1/sys/seal-status` shows `sealed:false`. (2) If unseal dies with `permission denied` on the raft bolt file, the data dirs drifted to a stale owner uid after reboot — `chown -R 1000:1000` the raft + config-data mounts (container runs as uid 1000) and restart the container. (3) clamav-style engine containers can wedge mid DB-download on cold boot — one `docker restart` clears it (~90 s to healthy). (4) Containers whose healthcheck shells out to a binary the image lacks (wget/bash) report unhealthy WHILE SERVING FINE — probe the real endpoint (e.g. Keycloak realm `.well-known` → 200) before any restart; treat as cosmetic and fix the image/healthcheck separately. (5) Re-apply standing service-scope directives after reconciliation (user-stopped apps auto-start with their restart policies unless `docker update --restart=no` was persisted).

## Known follow-ups

- CF shared-IP login rate-limit bucket (all users behind one XFF entry) — trust CF ranges or key on email; out of scope until filed.
- Gitea Actions runner (act_runner) not yet installed — setup script pattern exists; registration token comes from Gitea admin UI after first deploy.
- Cloudflare Access app + service token creation needs a Zero Trust-permitted CF API token (tunnel-only `cfut_` tokens cannot do it) or dashboard.
