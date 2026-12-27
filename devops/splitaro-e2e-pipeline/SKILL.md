---
name: splitaro-e2e-pipeline
description: Use for Splitaro daily E2E runs, reports, CI triggers.
---

# Splitaro E2E Pipeline

## Architecture (as of 2026-12-25)
- Suite: `automation/e2e/` in Splitaro repo — pytest-bdd, 104 scenarios (88 API + 16 UI/Appium), Allure reports.
- **Trigger: Gitea native schedule (1.24.7), 10:00 IST** — see "Trigger" section. Fallback: homeserver cron (commented) runs `automation/e2e/daily_run.sh`; log `~/logs/splitaro-e2e-daily.log`.
- Chain: git pull → compose build → appium up (profile ui) → **app reset (`pm clear com.splitaro.app`, host-side)** → adb gate (socat relays emulator :5556) → pytest (rc captured) → allure generate → archive `~/reports-host/runs/<IST-stamp>/` + `latest/` → index → email → appium down → exit pytest rc.
- Public reports: https://android.iacgenie.com/reports/ (homeserver kokoro tunnel → android-nginx :8080, bind-mount reports-host ro).
- App stack (`splitaro-db/api/web-1`) needs `restart: unless-stopped` in its compose or a reboot leaves it dark (fixed 2026-12-25, commit eb49af9).

## Repo topology (NO mirror sync — dual-push manually)
- GitHub `manjufkanavi/Splitaro` (origin; homeserver clone pulls from it; homeserver has `gh` authed).
- Gitea (newvm) `manjufkanavi/splitaro` — push separately: pipe token from OpenBao (`secret/gitea/e2e_dispatch_token`) into homeserver `/tmp/.gtok` (umask 077) + GIT_ASKPASS script; shred after. Do NOT `read -r` before `cat >` (consumes stdin, empty file).
- After any repo change: push GitHub, then Gitea, keep all three (GitHub/Gitea/homeserver clone) aligned.

## Trigger (since 2026-12-25: Gitea 1.24.7 native schedule)
- Gitea upgraded 1.23.4 -> **1.24.7-rootless** (deployed compose + Ansible template both bumped; backups in ~/backups/gitea/ before upgrade: pg_dump -Fc + data-dir tar).
- **Primary trigger: Gitea native `schedule: cron '30 4 * * *'`** (= 10:00 IST; gitea container TZ is UTC). Registered in `action_schedule_spec` table (repo_id=2, workflow daily-e2e.yml). Verified: next_exec = next day 10:00 IST.
- Actions API now exists on 1.24: GET `/api/v1/repos/manjufkanavi/splitaro/actions/workflows` + POST `.../dispatches` (HTTP 204 = accepted). Dispatch credential: OpenBao `secret/gitea/e2e_dispatch_token`.
- Workflow = thin trigger: runner (newvm) SSHes into homeserver, runs inline chain (pull->build->appium->pytest->allure->archive->email). `daily_run.sh` (in-repo) is the homeserver-cron equivalent — cron entry COMMENTED OUT on homeserver (fallback only, marked SUPERSEDED-BY-GITEA-SCHEDULE). Don't enable both (double run).
- Pre-upgrade limitation (for history): 1.23.4 had NO Actions API and NO scheduled-task support — `schedule:` blocks silently ignored; that's why nothing fired until the upgrade.
- Upgrade pitfalls: DB is POSTGRES (`gitea` db in iacgenie_postgres), NOT the 0-byte sqlite file in data dir; `~/backups/gitea` may be root-owned (chown first); migrate-on-start is automatic, watch `docker logs iacgenie_gitea` for errors; action_run.status 1 = completed/success.

## UI tier / Appium (Phase 0 done 2026-12-25; plan in repo docs/e2e-ui-tier-plan.md)
- **Flutter semantics: labels via content-desc; controls need explicit Semantics.** Static labels appear as `content-desc` ('Welcome back', ...). Interactive controls were absent until `Semantics(identifier:)` was added to login_screen.dart (commit afb32c8) — Flutter maps `Semantics(identifier:)` to Android **`resource-id`**, so target with `xpath //*[@resource-id="login_email"]`. The `accessibility id` and `id` strategies throw NoSuchElementException on this stack — never use them.
- **Runner container has NO adb** (python:3.12-slim, only on `default` network). All emulator control goes through Appium HTTP (`APPIUM_URL=http://appium:4723`); appium joins external net `android-emulator_default`. No `pm clear`/force-stop from runner — state reset must go via Appium or a helper on the emulator network.
- **`noReset:true` leaks app state across runs** (login persists) => non-deterministic screen at session start. Any UI test asserting post-login state must WITNESS the login->home transition (record on-login-screen before attempt, check after) and SKIP if not witnessed — never assert vacuously.
- **Appium readiness gate required:** adb-device-visible != Appium listening. Poll `http://appium:4723/status` before pytest (daily_run.sh currently only gates adb — add the /status poll; connection-refused race observed).
- **False-positive traps fixed in steps/ui_steps.py:** F-3 old check `"invalid" in src.lower()` matched the `content-invalid="false"` XML attr on every node (now matches only real text=/content-desc= label content -> honest XFAIL). F-1 old `"ErrorWidget" not in src` was vacuous when login never completes (now skips unless transition witnessed).
- **Baseline after Phase 0 (commit 6fee885): 86 passed, 4 xfailed, 1 skipped = 91, rc=0, ~52s.** xfailed = F-2 x2 + F-4 (API) + F-3 (UI); skipped = F-1. Locator bug fixed: button text is 'Sign In' (login_screen.dart:494), tests used to match 'Sign in'.
- Phase 1 unblocks F-1 + tappable-control automation: add Semantics ids to key controls, an app_reset fixture (guarantee logged-out start), page-object layer, then replicate API scenarios to UI (~45-55 curated), one combined Allure report (tier=api|ui labels).

## History (Phase 0 close-out)
- Phase 0 landed at `6fee885`: "Sign In" locator fix (3 spots), F-3 false-positive XPASS -> honest XFAIL, F-1 false-positive XPASS -> honest SKIP (witnessed-transition gate), pytest-timeout+rerunfailures, README cron reconciled. Plan doc `docs/e2e-ui-tier-plan.md` (§ Phase 0 RESULTS); PO decisions all = recommended.

## History (Phase 1 login-slice build-up)
- **Phase 0 COMPLETE** = `6fee885`.
  - App: `Semantics(identifier:)` on login_email/login_password/login_submit in login_screen.dart (`afb32c8`). APK rebuilt (`flutter build apk --debug`, flutter ~/tools/flutter/bin) + **fresh-installed** (uninstall+install; `-r -d` alone left a STALE apk — always uninstall first or verify kernel_blob has the id).
  - **LOCATOR STRATEGY (validated):** this Appium/uiautomator2 stack does NOT support `accessibility id` or `id` strategies (NoSuchElementException). Flutter `Semantics(identifier:)` maps to Android **`resource-id`**. USE `xpath //*[@resource-id="login_email"]` (or `-android uiautomator` UiSelector). ui_steps.py updated accordingly (`aee838f`).
  - **TYPING (validated):** bare clear()+send_keys() leaves Flutter fields EMPTY (form validation rejects). Must **click-to-focus first**, then clear, then send_keys, then verify get_attribute('text'). Added `focus_and_type()` helper in ui_steps.py.
  - **ONBOARDING GATE:** fresh install shows onboarding (Skip/Next/Get Started content-desc) BEFORE login. UI login steps must tap through onboarding first (probe pattern: loop tapping Skip/Next until 'Welcome back' content-desc appears).
  - **KEYBOARD/SUBMIT TAPPABILITY — SOLVED (committed `c75e0cf`):** the soft keyboard drops `login_submit` from the tappable tree after typing. Committed fix: `driver.hide_keyboard()` + sleep before locating/clicking submit (in `ui_logged_in`, ui_steps.py). Probe-only alternative that also worked: set emulator IME to `io.appium.settings/.EmptyIME` before the session (fields still accept send_keys after focus-click); emulator IME has since been RESTORED to LatinIME — do not assume EmptyIME is active.
  - **STATE RESET — host-side only:** `noReset:true` leaks app state. Reset = `sudo docker compose exec -T appium adb shell pm clear com.splitaro.app` placed in **daily_run.sh** (runs on the host, 88ddbb5). Two pytest-fixture attempts FAILED: the runner container has no sudo and no docker socket, so any fixture shelling `sudo docker exec`/`docker compose` is a silent no-op behind try/except. Host-level orchestration (reset, appium lifecycle) belongs in daily_run.sh, never in an in-container pytest fixture.
  - **ONBOARDING IS CODED:** `_handle_onboarding()` in ui_steps.py taps Skip/Next/Get Started (content-desc match) until 'Welcome back' appears; called at the start of `ui_logged_in`. After `pm clear` every session starts at onboarding — steps must pass through it.
  - **APK install path:** host adb `-s emulator-5554` (NOT safe-install's stale 127.0.0.1:5555). good-apks = rollback store. safe-install.sh --backup needs sudo.
  - Committed (GitHub): afb32c8 (app semantics), 5bf9899 (superseded), aee838f (resource-id + focus_and_type), 0b427d6/e63fede/06b5924 (app_reset fixture attempts — dead ends, superseded by host-side reset), 88ddbb5 (reset in daily_run.sh), 8896877 (_handle_onboarding), c75e0cf (hide_keyboard before submit). HEAD = c75e0cf. A `gitea` remote is configured on the homeserver clone but push FAILS (no Gitea credential there; homeserver can't resolve `newvm`) — Gitea is behind at aee838f; sync from a host that can reach newvm via the OpenBao-token pattern.

## CURRENT STATE (checkpoint: Phase 4 reporting polish landed)
- **Suite 104 scenarios (88 API + 16 UI), VERIFIED GREEN end-to-end:** 86 passed, 1 skipped, 14 xfailed, 3 xpassed, rc=0. **Runtime ~19 min (1163s)** — UI scenarios dominate; the old ~6 min estimate is dead. Phase 5 soak must budget for ~20 min.
- Phase 4 (ee55a38, GitHub HEAD): conftest `pytest_configure` writes `environment.properties` (python/platform/timestamp/Tier=api+ui) into the alluredir; `pages/base_page.py` gained attach_screenshot/attach_page_source/attach_failure_context allure helpers; report_email.py KNOWN_BUGS synced with conftest (F-6, F-7 added).
- **Allure report navigation (user-visible gotcha):** pytest-bdd binds EVERY scenario to `features/test_bdd_suite.py`, so Behaviors/Suites/Packages views show all 104 tests flat under one node — API and UI look mixed/absent. UI tests ARE in the report with `tag: ui`; verify via `data/packages.json` tags or filter by tag in the Allure UI. `environment.properties` Tier=api+ui does NOT create an Allure group. If tier separation is required, add per-scenario allure labels (e.g. `@allure.label("tier", "ui")` in step hooks), not env properties.
- 3 xpassed: change-password (F-1 placeholder steps — weak evidence) + 2 family placeholders that happened to pass their trivial navigation assertion. XPASS on placeholders proves nothing; do not untag F-1/F-7 on this evidence.
- Phase 2 facts still stand: pages/ layer (base_page.py, login_page.py); auth.feature signup/logout XFAIL as **F-6** (they run after the login scenarios so the app is already authenticated — real fix = per-scenario state handling, logout-first or reset between UI scenarios); change-password XPASS is weak evidence (placeholder When/Then steps).
- The 1 skipped = F-1 post-login-render: app already logged in from an earlier UI scenario, so the witnessed-transition gate correctly skipped. F-1 "appears fixed" — verify stability across repeat runs, then verify-fix-then-untag.
- **Next:** Phase 5 (pipeline integration: workflow delegates to daily_run.sh, UI_ENABLED toggle, soak at ~20 min budget) or the real quality work: F-1 untag path (needs stable repeat runs), F-6 state fixture, F-7 real per-family scenarios replacing placeholders. Phase 3 family scaffolding: users family (90f8c23) + 9 templated families (5721a35), each an isolated feature/steps/page triple bound in features/test_bdd_suite.py + conftest pytest_plugins — all PLACEHOLDERS tagged `@known_issue @F7`; real work = curated scenarios mirroring the API tier (~45-55 total per plan).
- **Phase 3 execution (started, in progress):** kanban board `splitaro` holds one task per UI scenario derived from the API tier (79 tasks after filtering negative/internal-only scenarios). Per-task loop: `hermes kanban claim <id> --ttl 3600` → implement (feature + page object + steps) → `pytest -k "<scenario-key>"` on homeserver → commit+push GitHub → `hermes kanban complete <id> --result "..."`. Done so far: change-password (pages/profile_page.py created, d1fbae4, F-1 xfail), login-after-reset (17d29e7, F-2), login-after-revert (a03b103, passes). Suite now ~106 (18 UI); full-suite re-verification pending. Kanban CLI: `claim` takes only task_id + --ttl (no --assignee flag); `show` has no --json — use `list --json` and filter.
- Emulator state: IME = LatinIME, app data cleared, logged-out at onboarding. Appium container left running (profile ui).
- Conftest still carries the dead `app_reset_before_session` fixture (silent no-op in-container) — remove when touching conftest; the real reset lives in daily_run.sh.
- Gitea remote on the homeserver clone push FAILS (no credential; homeserver can't resolve newvm) — Gitea behind at aee838f; sync from a host that can reach newvm via the OpenBao-token pattern.

## OpenBao access patterns (newvm)
- Env in `~/.bash_profile`: OPENBAO_ADDR (http://127.0.0.1:8200 — set BAO_ADDR explicitly, bao defaults to https and fails), OPENBAO_TOKEN (restricted policy — 403 on sys/mounts), OPENBAO_ROOT_TOKEN (needed), 3 unseal keys.
- After VM reboot OpenBao is SEALED; unseal: `for k in "$OPENBAO_UNSEAL_KEY_1..3"; do bao operator unseal "$k"; done` (with BAO_ADDR exported). Never re-init.
- KV reads: `bao kv get -format=json secret/<svc>/<leaf>` → value at `.data.data.value` (some leaves are whole config dicts, e.g. secret/smtp2go/api_key holds api_key/api_url/from_address/...). Helper pattern: scp a tiny python fetcher (path + optional field arg) to newvm instead of fighting nested ssh quoting.

## Email reporting
- `report_email.py --results-dir <ABSOLUTE path>` — default is CWD-relative `reports/allure-results`, breaks when run from automation/e2e/.
- Cred resolution: OpenBao HTTP (loopback-only on newvm, unreachable from homeserver) → env `SMTP2GO_API_KEY`. Homeserver cron gets it from `~/.config/splitaro-e2e.env` (chmod 600, exported from OpenBao secret/smtp2go). Recipient manjufkanavi@gmail.com, sender noreply@iacgenie.com.
- **2026-12-25: stored SMTP2GO API key DISABLED by provider ("suspicious activity", ENDPOINT_PERMISSION_DENIED)** — user must regenerate; then update OpenBao secret/smtp2go AND homeserver ~/.config/splitaro-e2e.env.

## Pitfalls
- Redactor clobbers `token=None`/`pw=None` style signatures in written files — use neutral param names, grep '\*\*\*' before shipping scripts.
- `git clean -fd` in daily_run.sh deletes untracked backups in the repo — don't leave .bak files there.
- Emulator (qemu ~4.7 GB RAM) kept alive by android-emulator-watchdog.timer; appium container is on-demand (profile ui), stopped after each run.
- Appium container has node but NO python3/curl/wget — health-check it with `docker exec <appium> node -e "fetch('http://localhost:4723/status')..."`.
- Homeserver cannot resolve the `newvm` hostname over ssh — use its IP or run newvm-side commands from a host that can.
- Runner container (python:3.12-slim) has no sudo and no docker socket — never put host-level orchestration (`sudo docker ...`, `adb`, pm clear) in an in-container pytest fixture; it fails silently behind try/except and produces vacuous test results. Put it in daily_run.sh (host) instead.
- Best-effort fixtures wrapped in bare try/except hide their own failure — after adding any setup fixture, verify it actually ran (check side effects, e.g. app shows onboarding after reset) before trusting downstream test outcomes.
- Never redefine an existing Gherkin step text in a new step module (e.g. `@given("the login screen is displayed")` present in BOTH ui_steps.py and ui_auth_steps.py) — pytest-bdd step resolution across plugins is registration-order dependent and silently shadows the original; import/reuse the step or give the new one distinct wording. Bulk-generated per-family step modules are the worst offender: every generated file re-declares the same shared Given/fixture boilerplate — generate shared steps ONCE and have family modules import them.
- Appium Python WebElement has no `.bounds` attribute — use `.location` + `.size`.
- When driving long multi-step ssh investigations, vary the command each round; repeating an identical failing call wastes the whole budget.
- To check whether a long suite run is progressing vs stuck: `sudo docker logs $(sudo docker ps -q --filter ancestor=splitaro-e2e-runner | head -1) | tail -1` — pytest prints dot/x progress; a moving percentage after several minutes means healthy, not hung (UI scenarios make the run ~20 min).
- For remote file edits, write the patch script locally then scp + execute it — inline ssh heredocs break on nested quotes/regex and oversized or deeply nested heredoc payloads get blocked by the command guard outright.
- "Complete phase/epic N" means implementing REAL scenarios with business assertions — never bulk-generate navigation-only placeholder templates tagged xfail and call it done. Placeholders inflate scenario counts without adding coverage, and the user audits the Allure report and catches it. Before declaring any phase complete, read the actual step implementations and verify each scenario asserts something meaningful — a green suite and a test count are not evidence of coverage. When scope is ambiguous (MVP scaffold vs full rollout), state the interpretation explicitly before generating dozens of artifacts.
