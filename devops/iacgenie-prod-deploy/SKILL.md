---
name: iacgenie-prod-deploy
description: Use when deploying or recovering IaCGenie prod on newvm.
---

# IaCGenie Prod Deploy (newvm) — Workflow & Pitfalls

## Pipeline shape

- Prod CI = **Gitea Actions** (`.gitea/workflows/prod-deploy.yml`), triggered on push to `main` **on Gitea**. The GitHub `prod-deploy.yml` is DEPRECATED (dispatch-only, fails — cloudflared-access chain deleted). A push that only lands on GitHub triggers NOTHING.
- Dual-remote repo: `origin`=GitHub (primary), `gitea`=mirror; pre-push hook mirrors automatically (`✓ Mirrored to gitea`). Verify with `git ls-remote gitea main` == `origin/main` before trusting CI.
- Job runs on the VM's own runner (`gitea-runner` systemd unit, labels `ubuntu-latest`+`prod-vm`, host-context execution with sudo). Steps: sync `~/iacgenie-platform` → `scripts/gitea-ci-vars.sh` builds vars YAML **from OpenBao KV** → `ansible-playbook -i inventory/prod-local.ini playbooks/prod-platform.yml` (stages: preflight → env → data-layer → db-provision → openbao-unseal → image-builds-on-VM → full-stack → seed admin/realm) → public curl verification of app+auth.
- **Gitea upgraded to 1.24.7-rootless (2026-12-25, was 1.23.4)** — Actions API now live: GET `/api/v1/repos/<o>/<r>/actions/workflows` (200), POST `.../workflows/<id>/dispatches` (204=accepted), native `schedule:` cron engine works (`action_schedule_spec` table populated). Image tag bumped in BOTH `~/docker/iacgenie/docker-compose.yml` and the ansible template `docker-compose.yml.j2`. Gitea's real DB is **Postgres** (db `gitea` in iacgenie_postgres) — the 0-byte `gitea.db` in the data dir is a decoy. Pre-upgrade backups: `~/backups/gitea/` (dir may be root-owned — chown first). Dispatch credential: OpenBao `secret/gitea/e2e_dispatch_token`; Splitaro E2E details in skill splitaro-e2e-pipeline.
- Logs on disk: `~/docker/iacgenie/data/gitea/actions_log/<owner>/<repo>/<2-hex-shard>/<task_id>.log.zst` (zstd). Task status API: `/api/v1/repos/<o>/<r>/actions/tasks?limit=N` — token MUST be generated with `--scopes read:repository` (default token has none).

## Two stacks, one project name

Historic legacy monolith compose lives at `/home/mkanavi/docker/iacgenie/docker-compose.yml` (project label `iacgenie`, includes foreign services n8n/lightserp/clamav/etc). Canonical Ansible stack (`infra/docker-compose/docker-compose.base.yml`, top-level `name: iacgenie`) shares project name + container_names + data dirs (`~/docker/iacgenie/{data,config}`, `openbao_raft` sibling) → deploys **reconcile/recreate in place**, no name collision. Legacy-only extras (n8n etc.) are orphans — stop crash-loopers with `docker update --restart=no` + `docker stop`.

## OpenBao recovery (the #1 post-reboot blocker)

1. After reboot/recreate the vault is **SEALED**; raft dir ownership may drift (`dhcpcd`/uid 100 vs container uid) → `permission denied /openbao/raft/vault.db` crash loop. `sudo chown -R <container-uid>:<gid> ~/docker/iacgenie/openbao_raft` to match the RUNNING container user (legacy def: 1000:1000; canonical def: 100:1000), restart, unseal.
2. **`bao operator unseal` does NOT read keys from piped stdin** (silently stays sealed — tested 2026-12-22). Non-interactive: `docker exec -e BAO_ADDR=http://127.0.0.1:8200 -e K=<key> iacgenie_openbao sh -c 'bao write sys/unseal key="$K"'` (×2 keys). Seal check: `bao read -field=sealed sys/seal-status`.
3. Keys + root token: VM `~/.bash_profile` (`OPENBAO_UNSEAL_KEY_[123]`, `OPENBAO_ROOT_TOKEN`) and GitHub repo secrets. NEVER re-init OpenBao.
4. **Chicken-and-egg**: `gitea-ci-vars.sh` reads KV BEFORE the playbook's unseal stage → sealed vault = `MISSING` abort at "Build vars file". Fixed 2026-12-22 (F5 block): script self-heals (seal-status check + 2-key unseal + re-check) before reads. If you see MISSING on a fresh deploy, suspect sealed vault first.
5. KV layout: kv-v2 seeded one field per path → read with `bao kv get -field=value secret/<svc>/<field>`; `BAO_ADDR=http://...` must be explicit (CLI defaults HTTPS).

## Tunnel & endpoints

- All `*.iacgenie.com` 530/error 1033 = no live connector on tunnel `iacgenie-pi`. Canonical connector = **systemd** `cloudflared` unit; legacy compose's `iacgenie_cloudflared` container duplicates it → flapping/502s (keep systemd, disable the container).
- VM unreachable at L2 from multiple LAN hosts = VM-side network/power (Realtek RTL8821CU USB Wi-Fi dongle is the documented suspect — `infra/docs/WIFI-5G-MIGRATION-GUIDE.md`). GitHub still accepts pushes; Gitea mirror push fails → silently no deploy.
- **Origin-down triage order for a "site is down" report** (curl → 530/1033 means tunnel/origin, never app code):
  1. Rule out your OWN uplink first: ping the default gateway + `nslookup` the domain — a healthy Mac/Pi network prevents blaming servers wrongly.
  2. SSH directly to each origin host (homeserver .116, newvm .118): connect timeout = dead at L2.
  3. Corroborate from a SECOND vantage point (`ssh raspberry` → ping the dead IPs, `ip neigh` shows FAILED/INCOMPLETE) before declaring hardware down.
  4. TCP-probe known service ports (`nc -z -G 3 host 22/8001/8200`) — ICMP-only checks can mislead.
  5. LAN sweep for DHCP relocation: `seq 1 254 | xargs -P 60 -I{} sh -c 'ping -c1 -W1 192.168.0.{} >/dev/null 2>&1 && echo UP'` — then port-probe every live neighbor on the service ports (8001/3000/8200/8080) before concluding the server vanished; a machine that rebooted may hold a new IP.
  6. All fail → physical power-off with no remote path (no WoL MACs recorded, no VPN/Tailscale) — report plainly and hand the user the post-power-on recovery list: unseal OpenBao on newvm → verify cloudflared systemd unit → verify Splitaro containers (`restart: unless-stopped`) → `docker compose restart web` (nginx upstream-IP cache) → probe the public domain until 200.
- Health checks: `app.iacgenie.com/` (200), `auth.iacgenie.com/realms/iacgenie/.well-known/openid-configuration` (200), `gitea.iacgenie.com/` (200). Ingress: ssh→:22, auth→:8083, app→:3002, gitea→:3000 (live `/etc/cloudflared/config.yml`). Also routed: `android.iacgenie.com` → `http://192.168.0.116:8080` (Android emulator + Playwright stack on homeserver — cross-host origin, so homeserver being down breaks it independently of newvm).
- Keycloak "unhealthy" on the LEGACY container is cosmetic (healthcheck uses `wget`, absent in KC 26 image); canonical base compose uses bash `/dev/tcp` and reports healthy after reconcile.

## Shell traps on this infra

- `ssh host 'bash -s' <<EOF` + inner `docker exec -i` → the `-i` steals the outer stdin, truncating output silently. Write the remote script to a file first, then `ssh -n host 'bash /tmp/x.sh'`.
- Redaction hazard: never put two `*TOKEN`/`*KEY`-named expansions on one line in tool calls; one secret-ish var per line, verify written files with `grep '\*\*\*'`.
