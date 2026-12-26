---
name: openbao-secrets-pipeline
description: Centralized secrets management with OpenBao as source of truth. Zero hardcoded passwords. Covers Ansible-first, GitHub-sync, and direct script patterns.
---

# OpenBao Secrets Pipeline

## Trigger
When deploying new infrastructure services or migrating existing services to use centralized secrets management.

## Standing Policy (non-negotiable)

- **OpenBao FIRST, always.** Every secret is generated and stored in OpenBao KV
  (`secret/<service>/<field>`) BEFORE it is exported anywhere else (GitHub repo
  secrets, rendered `.env`, CI). GitHub secrets are a distribution mechanism for
  runners, never a source of truth. Never hardcode a secret in a git-tracked file,
  compose file, or playbook.
- **Never re-initialize an already-initialized OpenBao.** Re-init orphans every
  stored secret and invalidates all downstream consumers. On lost/mismatched unseal
  keys, RECOVER from custody (VM `~/.bash_profile`, GH `OPENBAO_*` secrets, VM
  backup files) — recovery, not recreation, is the only fix.
- **New-service bootstrap flow:** generate from `/dev/urandom` → `bao kv put`
  → round-trip verify (`bao kv get -field=value` must equal the input) → export to
  GitHub. Helper: `scripts/bootstrap-new-service-secrets.sh <service> <field>
  [password|hex|fernet]` in the iacgenie-platform repo (stores, verifies, prints
  the gh export command; never echoes the value).

## Deployment Patterns

### Pattern A: Ansible-First (Preferred for Production)

See `infra/ansible/roles/openbao-secrets/` and `infra/ansible/roles/deploy-env/` in the `iacgenie-platform` repo.

**Playbook ordering (must be exact):**
1. `openbao` — starts container, creates init_keys.json
2. `openbao-secrets` — unseals, seeds KV mount, creates admin token
3. `deploy-env` — runs `fetch-openbao-env.py` on VM, writes unified `.env`
4. `docker-compose-generator` — renders `docker-compose.yml` from `.env`
5. Remaining roles (`keycloak`, `lightserp`, etc.)

Do NOT run `docker-compose-generator` before `deploy-env` — the `.env` must exist.

### Pattern B: GitHub-Sync (GitOps, Read-Only Secrets)

1. Fetch secrets from OpenBao KV
2. Push to GitHub repository secrets (for CI/CD consumption)
3. Ansible fetches from GitHub API during deploy

### Pattern C: Script (Manual/Quick)

Run `fetch-openbao-env.py` on the VM directly:
```bash
python3 /tmp/fetch-openbao-env.py
# Outputs: /home/mkanavi/docker/iacgenie/.env
```

## Prerequisites
- OpenBao 2.6.0+ running with KV v2 mounted at `iacgenie/kv/`
- SSH access to VM
- All services use `${VAR_NAME}` references in docker-compose, never hardcoded values

## Secrets Naming Convention

KV keys (e.g., `postgres`) + KV value keys (e.g., `root_password`) → `.env` name: `{KV_KEY}_{KV_VALUE_KEY}` uppercased.

Standard env var names:
- `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` → PostgreSQL
- `REDIS_PASSWORD` → Redis
- `MINIO_ROOT_USER` / `MINIO_ROOT_PASSWORD` → MinIO
- `KEYCLOAK_ADMIN_USER` / `KEYCLOAK_ADMIN_PASSWORD` → Keycloak admin
- `KC_DB_PASSWORD` → Keycloak database
- `JWT_SECRET` → JWT signing key
- `LIGHTSERP_API_SECRET` → LightSerp API auth
- `CLOUDFLARE_TUNNEL_TOKEN` → Cloudflare tunnel
- `SEARXNG_SECRET_KEY` → SearXNG
- `GRAFANA_ADMIN_PASSWORD` / `GRAFANA_ADMIN_USER` → Grafana
- `GITEA_ADMIN_PASSWORD` / `GITEA_ADMIN_USERNAME` → Gitea
- `AUTH_WRAPPER_KC_SECRET` / `AUTH_WRAPPER_SESSION_SECRET` → Auth wrapper
- `LIGHTSERP_DATABASE_URL` → LightSerp (constructed from PG vars if missing)

## docker-compose.yml Patterns
Every env var must use `${ENV_VAR_NAME}` syntax. Never hardcode.

```yaml
# Database
POSTGRES_USER: "${POSTGRES_USER}"
POSTGRES_PASSWORD: "${POSTGRES_PASSWORD}"
POSTGRES_DB: "${POSTGRES_DB}"

# Redis in connection strings
REDIS_URL: "redis://:${REDIS_PASSWORD}@redis:6379/0"

# MinIO
MINIO_ROOT_USER: "${MINIO_ROOT_USER}"
MINIO_ROOT_PASSWORD: "${MINIO_ROOT_PASSWORD}"

# Services referencing other services
MINIO_ACCESS_KEY: "${MINIO_ROOT_USER}"
MINIO_SECRET_KEY: "${MINIO_ROOT_PASSWORD}"
```

## Pitfalls
1. **Ansible vault is unnecessary with OpenBao-first architecture.** Templates only use `{{ defaults }}` (unencrypted, from `defaults/main.yml`) and `${ENV_VAR}` (from `.env` file at runtime, sourced from OpenBao). The Ansible vault was found to be a placeholder that never matched the encryption password. All service credentials should come from OpenBao KV via `.env` — never hardcode passwords in Ansible vault or templates. Remove `vault_password_file` from `ansible.cfg` if using this pattern.
2. **OpenBao KV key names**: `{service}_{field}` → `{SERVICE_FIELD}` (uppercase). Service names in KV (e.g., `postgres`, `keycloak`) map to env vars with uppercase prefixes.
2. **GitHub secret naming**: Never use `GITHUB_` prefix — use `GH_OAUTH_*` or service-specific names.
3. **Password special chars**: Docker Compose handles `$` in passwords when wrapped in quotes. If passwords contain `{`, use double quotes: `"${VAR}"`.
4. **Missing env vars**: All docker-compose `${VAR}` references must exist in `.env` or Docker Compose will substitute empty strings.
5. **OpenBao userpass plugin**: May be missing in container image — use root token for admin operations.
6. **Redis URL format**: Must include password with `@` separator: `redis://:${PASSWORD}@host:port/0`.
7. **Ansible ordering**: `openbao-secrets` MUST run before `deploy-env`; `deploy-env` MUST run before `docker-compose-generator`. Wrong order = missing secrets.
8. **env-merge is deprecated**: The old `env-merge.yml` step that merged per-service `.env.<service>` files is disabled. Use the unified `.env` from `deploy-env` instead.
9. **Missing env vars in `.env`**: The playbook references `DATABASE_URL`, `REDIS_URL` — but the actual `.env` on the VM may only have `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, and `REDIS_PASSWORD`. The pipeline must construct `DATABASE_URL` and `REDIS_URL` from these components before storing in OpenBao. See `references/constructed-env-vars-pattern.md`.
10. **KV v1 vs v2 mismatch**: The ansible init playbook sometimes enables KV v1 (`kv`) instead of KV v2 (`kv-v2`). KV v1 uses paths like `iacgenie/data/key` while KV v2 requires `iacgenie/data/data/key`. Injector configs expect KV v2 paths. Always verify with `bao secrets list` — look for `type=kv-v2`. If wrong, see `references/openbao-kv-v2-migration-pattern.md`. Raw-HTTP symptom pair when writing via REST: PUT to `/v1/secret/<path>` (missing the `/data/` segment) → **404**; PUT with a FLAT body (missing the `{"data": {...}}` envelope) → **400**. Correct KV v2 form: PUT `/v1/secret/data/<path>` with the envelope; reads return the value nested under `data.data`; list keys via `/v1/secret/metadata/<path>?list=true`.
11. **First-boot credential baking**: services that initialize credentials into their database on FIRST start (Keycloak's bootstrap admin user is the canonical case) ignore later changes to the password env vars — the stored hash wins, and admin auth fails with 401/invalid_client even though `.env` is correct. Symptom signature: container healthy, realm endpoints respond, but the admin-token request with the freshly-set password returns 401. Fix: reset the credential through the service's admin API/CLI against the EXISTING database; only wipe the data volume when a fresh init is genuinely intended (then re-run the full seed chain).
12. **Post-reboot crash loop — raft bolt `permission denied`:** after a VM reboot OpenBao can crash-loop with `error initializing storage of type raft: failed to open bolt file: ... permission denied` — the container runs as uid 1000 and the bind-mounted raft dir reverted to root/other ownership. Find the REAL bind source via `docker inspect <container> --format '{{range .Mounts}}{{.Source}} -> {{.Destination}}{{end}}'` — do NOT guess from the data-directory layout (similarly-named decoy dirs exist; fixing the wrong one changes nothing); `chown -R 1000:1000` the actual source, restart the container, then unseal with the threshold keys from `~/.bash_profile` (OPENBAO_UNSEAL_KEY_1..3; t=2/n=3 typical). Stored data survives — NEVER re-init.
13. **Locating the REAL value of a secret:** GitHub repo secrets are WRITE-ONLY (`gh secret list` shows names, never values). When the actual value is needed, inspect the deployed service's runtime state on the server: `docker inspect <c>` Config.Env, service `.env` files, deploy-backup dirs. Sanity-check the LENGTH before trusting — placeholder/stale copies are common (empty strings, 3-char stubs, rotated creds that now fail auth). Verify with an AUTH-ONLY probe before storing (smtplib login with no send for SMTP creds; a `/api/v1/user`-style call for tokens), then store in OpenBao as source of truth and refresh every consumer.

## Files
- `infra/ansible/roles/openbao-secrets/` — Unseal + seed KV (Ansible role)
- `infra/ansible/roles/deploy-env/` — Fetch KV → write `.env` (Ansible role)
- `scripts/fetch-openbao-env.py` — Self-contained script to run on VM
- `infra/ansible/roles/docker-compose-generator/tasks/env-merge.yml` — Disabled (see pitfalls)

## References
- `references/ansible-vault-unnecessary-with-openbao.md` — Why Ansible vault is unnecessary when templates use `${ENV}` (from .env/OpenBao) and `{{ defaults }}` (unencrypted)