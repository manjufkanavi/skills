# Multi-Environment Separation Planning

Workflow for planning separate dev and prod environments that mirror all backend services.
The deliverable is a plan (inventory → gaps → design → phases → decisions), not code changes.

## Step 0: Identify the authoritative clone

Repos often exist as multiple clones on the controller machine, sometimes at different commits.
User-specified paths may be stale or wrong.

1. Verify the user-specified path exists: `ls <path>` — if missing, search:
   `find ~ -maxdepth 4 -type d -name '*<repo-name>*' 2>/dev/null | grep -v Library`
2. Compare git state across all clones before reading code:
   `git -C <clone> remote -v; git -C <clone> log --oneline -3; git -C <clone> status -sb`
3. Declare the authoritative clone (latest commit matching origin/main) in the plan;
   recommend archiving or syncing stale clones as Phase 0 of the plan.

## Step 1: Inventory what exists

- All compose files: `grep -E '^  [a-z0-9_-]+:' <compose>.yml` per file → service list
- All ansible roles/playbooks/inventories
- All CI/CD workflows (.github/workflows, .gitea/workflows)
- All deploy scripts and their remote targets (hardcoded IPs, usernames, paths)
- Secrets management (OpenBao/Vault/.env templates, injector scripts)

## Step 2: Gap analysis

Check each of these; each is a typical gap:

- No `environments/{dev,prod}/` directory structure
- Hardcoded host paths in compose volumes (e.g., `/home/<user>/...`) — must be parameterized
- Single ansible inventory (no per-environment inventory/group_vars)
- No per-environment `.env` files (only `.env.example`)
- Referenced-but-missing files (cross-reference ALL file paths mentioned in scripts against the actual tree — e.g., a `run_local.sh` pointing at a `docker-compose-local.yml` that was never created)
- No dev-mode secrets story (prod uses OpenBao; dev needs `.env` or local vault)
- No image registry/tagging strategy for per-environment promotion
- Duplicate/conflicting role trees (e.g., `infra/ansible/roles` vs `infra/roles`)
- Overlapping compose files with no single source of truth

## Step 3: Design the environment abstraction

Target structure:

```
environments/
  dev/
    docker-compose.override.yml   # local paths, reduced resources, no edge exposure
    .env.example
    vars.yml                    # ansible group_vars for dev
  prod/
    docker-compose.override.yml
    .env.example
    vars.yml
```

Rules:
- One base compose schema + per-environment overrides — never duplicate the base.
- Parameterize all host paths via `${DATA_DIR}` etc. — no hardcoded `/home/<user>`.
- Per-environment ansible inventory (`inventory/dev.ini` → localhost, `inventory/prod.ini` → VM).
- Dev mirrors all *backend* services from prod, but skips edge/exposure services
  (cloudflared, nginx edge, tunnel) unless the user explicitly wants a dev tunnel for preview.
- Per-environment resource limits: dev gets lower CPU/memory caps than prod.

## Step 4: Phase the plan

Standard phase breakdown with timeline estimates:

| Phase | Scope |
|-------|-------|
| 0 | Repo hygiene (dedupe role trees, consolidate compose files, fix broken references, sync clones) |
| 1 | Environment abstraction (environments/ directory, parameterized paths, inventory split) |
| 2 | Dev stack (compose + .env + seed data + verification scripts) |
| 3 | Prod hardening (parameterize existing compose, verify secrets wiring, drift detection) |
| 4 | CI/CD per environment (build → registry → deploy; per-environment workflows) |
| 5 | Verification and parity (same tests against both environments) |
| 6 | Rollout (dev first, then prod, update docs) |

## Step 5: Present decisions to confirm

Always close the plan with open decisions. Typical ones:
- Registry choice (ghcr.io vs Gitea Packages vs Harbor)
- Dev secrets strategy (.env file only vs local OpenBao dev-mode)
- Dev exposure (localhost-only vs tunnel for preview)
- K8s manifests: keep as aspirational or delete since compose is the real deploy target
- Target host reachability (verify SSH/ping before committing to a prod phase)

The user prefers plan-first with scope/timeline/output. Never start executing before
the plan is presented and decisions are confirmed.
