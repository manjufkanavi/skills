---
name: testing
description: >
  Class-level skill for running, orchestrating, and reporting on test suites
  across software projects. Covers nightly multi-project test runs, parallel
  test execution via background terminals, handling language-specific runners
  (pytest, npm test, cargo test), collecting results, structured reporting,
  and diagnosing common test infrastructure failures (missing test scripts,
  collection errors, dependency gaps, compilation errors).
version: 1.2.0
author: Hermes Agent
tags: [testing, test-orchestration, nightly-tests, pytest, npm-test, cargo-test,
       multi-project, test-reporting, test-infrastructure]
created: 2026-07-18
updated: 2026-07-31
---

# Testing — Test Suite Orchestration & Reporting

Patterns for running, orchestrating, and reporting on test suites across
multiple software projects — especially in a multi-project portfolio or
CI-like nightly batch context.

## Contents

| Section | Description |
|---------|-------------|
| [1. Nightly Multi-Project Test Suite](#1-nightly-multi-project-test-suite) | Parallel test execution across Python, JS/TS, Rust, etc. |
| [2. Result Collection & Reporting](#2-result-collection--reporting) | JSON report format, raw log archival, pass/fail taxonomy |
| [3. Common Test Infrastructure Failures](#3-common-test-infrastructure-failures) | Diagnosing missing scripts, Docker Compose integration failures, dependency gaps, compilation errors |
| [4. Docker Compose Integration Testing](#4-docker-compose-integration-testing) | Running tests inside Docker containers, health checks, service readiness, multi-tenant validation |

---

## 1. Nightly Multi-Project Test Suite

### When to Run This

- Scheduled cron job (e.g., "Nightly Tests" at 2:00 AM)
- Manual pre-merge check across the portfolio
- Post-deployment validation

### Core Method

```
discover projects → create output dir → launch parallel test commands →
wait for all → collect results → save structured report → deliver summary
```

### Step 1: Framework Detection & Discovery

Projects may live in different directories. Use a brute-force search:

```bash
for proj in ProjectA ProjectB ProjectC; do
  find /Users/$USER -maxdepth 4 -type d -name "$proj" 2>/dev/null | head -1
done
```

Common locations: `~/workspace/git_workspace/`, `~/.hermes/git_clone_dir/`,
`~/workspace/nanobot_workspace/`.

**Framework detection rules** — before choosing a test command, probe what actually exists:

| File/directory present | Implies test runner | Notes |
|------------------------|---------------------|-------|
| `pyproject.toml` | `pytest` | Most common for modern Python |
| `setup.py` | `pytest` | Legacy Python projects |
| `package.json` with `"test"` script | `npm test` | Node/JS/TS projects |
| `package.json` WITHOUT `"test"` | SKIP | May use vitest/jest directly |
| `Cargo.toml` | `cargo test` | Rust workspace |
| `tests/` or `test/` with `.ts` files | `npm test` (TypeScript) | User may ask for pytest but it's a TS project — use npm test |
| `.pytest_cache` but NO `.py` test files | SKIP (no tests) | Cache exists but no actual test code |

**Dual-stack projects** (e.g., LightSerp, iacgenie): These have BOTH `pyproject.toml` (or `setup.py`) AND `package.json`. For nightly runs, run **both** pytest and npm test if both have actual test files. If only one has tests, use only that runner.

**LightSerp gotcha:** Has TypeScript tests (`tests/*.ts`) but no Python test files. When the user asks for `pytest`, run pytest (it will collect 0 tests) but note: "TypeScript tests exist, run `npm test` instead for actual coverage."

**Python 3.14 warning noise:** Python 3.14 on Homebrew shows `RequestsDependencyWarning: urllib3 (2.7.0) or chardet (7.4.3)/charset_normalizer (3.4.2) doesn't match a supported version!` This is **benign** — it comes from the requests library's vendored urllib3 detection. It appears in every pytest/cargo/npm run on this machine. The warning can be ignored; it does not affect test results.

### Step 2: Create Output Directory

```bash
mkdir -p ~/.hermes/shared/test_results
```

### Step 3: Launch Parallel Test Commands

Use `background=true` with `notify_on_complete=true` for each project.
Different languages use different test runners:

| Language | Test Runner | Command Pattern |
|----------|------------|-----------------|
| Python (pytest) | `pytest` | `cd <path> && python3 -m pytest --tb=short --junitxml=/tmp/<project>.xml 2>&1 \| tee /tmp/<project>.txt; echo "EXIT:$?"` |
| Node.js/npm | `npm test` | `cd <path> && npm test 2>&1 \| tee /tmp/<project>.txt; echo "EXIT:$?"` |
| Rust/Cargo | `cargo test` | `cd <path> && cargo test 2>&1 \| tee /tmp/<project>.txt; echo "EXIT:$?"` |

**Important:** Always append `; echo "EXIT:$?"` to capture the actual exit code
since `tee` returns 0 even if the piped command fails.

### Step 4: Wait for Completion

Use `process(action='list')` to check if background processes finished, then
`process(action='log', session_id=...)` to read each one's output.

### Step 5: Collect & Save Results

Save both a structured JSON summary and raw logs to `~/.hermes/shared/test_results/`.

### Step 6: Deliver Summary

Produce a concise report showing project, type, status, key metrics.

### Handling Special Cases

- **No test script defined** (npm): Check `package.json` for `"test"` in scripts.
  If missing, report as SKIP (not FAIL).
- **Planning-stage projects** (no source code): Skip entirely.
- **Compilation failures** (cargo): Collect warnings, note which crates compiled vs. failed.
### Collection errors** (pytest): Note the error type (import error, conftest collision, etc.).
- **npm chain cascade** (e.g. LightSerp): Sub-tests chained with `&&` in the `npm test` script — the first failure blocks all subsequent sub-tests (it never reaches test:auth, test:cache, etc.). Consider running sub-tests in parallel (`npm run test:search & npm run test:scrape & ...; wait`) or in a wrapper script that reports per-test results individually instead of short-circuiting.
- **tee in project-local directories can fail**: Writing `tee test_results/output.txt` inside a project directory will silently fail if that project doesn't have a `test_results/` subdirectory. Always write to `~/.hermes/shared/test_results/` or `/tmp/` instead of relying on project-local directories.

### Example Cron Prompt

```
Run the nightly test suite. Execute pytest on all Python projects (list),
npm test on JavaScript/TypeScript projects, cargo test on Rust projects,
and skip projects that are in planning stage (no code). Save results to
~/.hermes/shared/test_results/ and deliver the summary.
```

---

## 2. Result Collection & Reporting

### JSON Report Format

Save to `~/.hermes/shared/test_results/nightly_YYYY-MM-DD.json`:

```json
{
  "report": "Nightly Test Suite — YYYY-MM-DD",
  "timestamp": "ISO-8601",
  "projects": {
    "ProjectName": {
      "type": "python|npm|cargo|node",
      "path": "absolute path",
      "test_command": "command used",
      "result": "short description",
      "passed": N, "failed": N, "errors": N, "skipped": N,
      "exit_code": N,
      "status": "PASS|FAIL|SKIP",
      "note": "optional context"
    }
  },
  "summary": {
    "total_projects": N,
    "passed": N, "failed": N, "skipped": N,
    "pass_rate": "XX.X%"
  }
}
```

### Raw Logs

Copy raw terminal output files for debugging:

```bash
for src in /tmp/<project>.txt; do
  name=$(basename "$src" .txt)
  cp "$src" ~/.hermes/shared/test_results/${name}_raw.txt
done
```

### Status Classifications

| Status | Meaning |
|--------|---------|
| PASS | Tests ran, all passed (or no tests, no errors) |
| FAIL | Tests ran and failed, or collection/compilation errors |
| SKIP | No test infrastructure (no test script, no code, planning stage) |

---

## 3. Common Test Infrastructure Failures

### A. No Tests Found (pytest: 0 collected)

**Symptom:** `collected 0 items` / `no tests ran`
**Diagnosis:** No `test_*.py` or `*_test.py` files exist in the project.
**Action:** PASS (no failures) but note the gap — project may need test coverage.

### B. Test Collection Error (ImportPathMismatchError)

**Symptom:** `ImportPathMismatchError: ('tests.conftest', '/path/a', '/path/b')`
**Cause:** Two `conftest.py` files share the same dotted module name but differ in
filesystem path. pytest refuses to collect both.
**Fix:** Rename one conftest (e.g., `backend_conftest.py`) or move them to
different packages so they have distinct module names.

### C. Missing Dependencies (ModuleNotFoundError)

**Symptom:** `ImportError: No module named 'qdrant_client'`
**Cause:** Test imports depend on optional/missing packages.
**Action:** Note which packages are missing; skip the affected test modules.
Consider adding a `pyproject.toml` or `requirements-test.txt` with test deps.

### D. No Test Script (npm)

**Symptom:** `npm error Missing script: "test"`
**Cause:** `package.json` has no `"test"` in the scripts section.
**Action:** SKIP — not a failure. The project may use a different tool (e.g.,
`vitest` via `vitest run`) or have no tests yet.

### E. Compilation Errors (cargo test)

**Symptom:** `error: could not compile <crate>`
**Cause:** Test modules import crates not properly linked in `Cargo.toml`
(e.g., using the crate's own name instead of the workspace member name).
**Action:** Document which crates compiled vs. failed. The ones that compiled
may have produced valid test results even if others failed.

### F. No `execute_code` Access (Cron Mode)

**Symptom:** `BLOCKED: execute_code runs arbitrary local Python... Cron jobs
run without a user present to approve it.`
**Cause:** In cron mode, `execute_code` is blocked unless `approvals.cron_mode`
is set to `approve`.
**Action:** Use `terminal()` instead — it works without approval in cron mode.

**Cron JSON parsing pitfall:** `cat file.json | python3` is blocked by the
`pipe_to_interpreter` security scanner in cron mode. Use `jq` instead:
```bash
jq '.status' package.json        # extract field
jq -r 'to_entries | map("\(.key)=\(.value)") | join("\n")' file.json
```
Or use `python3 -c` with explicit approval, or pre-configure `jq` aliases.

### G. PEP 668 Blocks `pip install` on System Python

**Symptom:** `ERROR: External Environment detected, refusing to install.`
**Cause:** macOS Homebrew Python (and many distro pythons) enforce PEP 668 —
`pip` refuses to install into the system prefix.
**Action:** Create a venv first:
```bash
cd <project_path>
uv venv .venv
source .venv/bin/activate
uv pip install pytest
pytest
```
See `references/pep668-venv-fix.md` for the full pattern.

### H. Test Discovery Pitfalls

See `references/test-discovery-pitfalls.md` for: recursive directory tripling,
missing fixtures, crate name mismatches, npm short-circuiting, and missing
plugin flags.

### I. Test Bootstrap File Calls sys.exit() During Collection

**Symptom:** `INTERNALERROR: mainloop: caught unexpected SystemExit!` — pytest
crashes before reporting any results, even though the exit code is 0 (or close).

**Cause:** A test file (often a bootstrap/validation script like `test_comprehensive.py`)
calls `sys.exit(1)` during module-level import. pytest treats this as an unexpected
exception and aborts the run, masking all test results.

**Fix:**
1. Replace `sys.exit(1)` in test files with `pytest.skip("reason")` or
   `pytest.fail("reason")` — these produce proper test results instead of crashing
   the runner.
2. If the file is meant to be a gate (fail the build if deps are missing), move it
   outside the test directory and run it as a pre-test check via CI, not inside pytest.
3. As a quick workaround, run with `-p no:cacheprovider` to reduce import-side effects.

### J. Correctly Parsing pytest Summary Lines for Pass Counts

**Suite-wide timeout under machine load is NOT a regression.** When a previously-fast
full suite suddenly exceeds its time cap, do not blame the newest change first:
(1) run the NEW test files alone — if they finish in seconds, they are not the culprit;
(2) re-run the suite with `--timeout=90 --timeout-method=thread` (pytest-timeout) to
surface which PRE-EXISTING file is crawling; (3) run that file in isolation — passing
slowly (e.g. 100s+ vs seconds at idle) confirms a timing-sensitive test under load,
an environmental condition, not breakage; (4) re-run the full suite in a background
process with notify-on-complete rather than fighting the foreground cap. Record the
load condition in the commit/summary so the next reader does not chase it.

When a pytest run produces `N failed, N skipped, N errors in Xs`, **do not guess** the
pass count. Use the formula:

```
passed = collected - failed - skipped - errors
```

Only if all four numbers appear in the output. If `passed` is shown explicitly, use it.
If `collected` isn't in the output, you can approximate: `passed ≈ sum(passed shown)`.

**Example:** Splitaro 2026-07-28
```
pytest output: "collected 232 items" ... "152 failed, 15 skipped, 66 errors in 13.15s"
calculation:   passed = 232 - 152 - 15 - 66 = 14 passed
```

**Verification step:** Always grep the raw pytest output for the summary line:
```bash
grep -E "^[0-9]+ (passed|failed|skipped|error)" <output_file> | tail -1
```
This gives you the ground-truth numbers. Never trust a subagent's first-guess summary
without verifying against the raw output.

### K. No Test Infrastructure Across Multiple Projects

**Pattern:** In a portfolio of 8+ projects, it is common for 40-60% of projects to
have no test files at all. This is the baseline for greenfield projects, not a bug.

**Expected distribution for a greenfield/young portfolio:**
- 1-2 projects with actual tests (the ones that mattered to the developer)
- 3-5 projects with no tests (right-sized for their importance)
- 1-2 projects with broken test infrastructure (collection errors, missing deps)

**When to act:** Only write tests for projects in the FAIL or COLLECTION_ERROR
categories if they are P0/P1 projects (actively used, critical infrastructure).
For P2 projects (side projects, prototypes), document the gap and move on.

### L. Missing `"test"` Script in package.json (npm)

**Symptom:** `npm error Missing script: "test"`

**Cause:** `package.json` has no `"test"` script in the scripts section. The project
may use a different runner (e.g., `vitest`, `jest`) or have no tests yet.

**Fix:** SKIP — not a failure. Check for alternative scripts:
### H. Tee in Project-Local Directories Fails Silently

When writing test output, writing to project-local `test_results/` directories
can fail silently if that directory doesn't exist. Always write to
`~/.hermes/shared/test_results/` or `/tmp/` instead.

### N. Destructive live-API tests must not share mutable fixtures with the suite

**Symptom:** one new test file lands and the FULL suite cascades failures (401s, KeyErrors, wrong counts) across unrelated files — settlements, upi, integration, e2e — that all pass in isolation.

**Cause:** session-scoped conftest fixtures hold SERVER-SIDE state (an auth token for a shared seeded user, whose sessions/rows persist). A new destructive or count-sensitive test (revoke-all-sessions, delete-everything, bulk update) mutates that shared state mid-suite; every downstream file using the fixture dies. The victims are simply the files that run AFTER the culprit alphabetically — never debug the victims.

**Rules:** (1) destructive/count-sensitive tests create DEDICATED runtime users at test start and never authenticate as the shared seeded account; (2) count-sensitive assertions CALIBRATE from observed pre-state instead of hardcoded numbers — setup steps often create state themselves (e.g. signup issues a session too), so read the list endpoint first and assert `killed == active_before - 1`; (3) when a massive cross-file failure wave appears, suspect state contamination from the newest file FIRST: run it alone (green), then culprit-then-one-victim (red reproduces the cascade); (4) tests that mint/verify JWTs locally need the server's signing key in the pytest process — guard with `pytest.mark.skipif(not os.environ.get('SECRET_KEY'), reason=...)` so offline runs skip cleanly instead of failing on signature mismatch, and have deploy/battery scripts export the key from the running container at runtime (never a literal); (5) live-API test files must DEGRADE to skip when no API server is reachable (probe `API_BASE_URL/health` once per module, `pytest.mark.skipif` the module) — a dev/worker machine may have the API port occupied by an unrelated service (e.g. a local model server answering 200 on :8000), and connection-refused/timeout failures there are environmental, not regressions.

### O. Wrapping frozen E2E suites in a batch gate runner

When driving pre-existing E2E scripts (Playwright etc.) from one gate battery:
1. **Read each script's header/env docs first — hardcoded BASE defaults are contracts.** Pointing a script that documents "vite dev :5199" at the prod bundle via env override can crash its dataset-build step (different fetch/redirect semantics); honor the documented target unless the header explicitly supports an override.
2. **Wrap every suite in `timeout N` inside the runner** and record exit 124 as TIMEOUT distinctly — one hung suite (cold server, locator retry loop) must not block the whole gate.
3. **Dev-server on-demand transform caches make first-visit routes slow.** Pre-warm by polling for HTTP 200 (not just TCP connect), and order suites so the heaviest full walk runs before locator-sensitive ones; a 30 s locator timeout on a first visit is a cold-transform artifact, not a regression.
4. **Mid-suite 429s mean shared rate-limit budget exhaustion.** Sequential runs from one IP can drain a per-IP limit sized for abuse protection; if a legitimate high-frequency endpoint (e.g. token validation fired on every protected-page mount) shares that bucket, it is a PRODUCT bug — exempt it to the general bucket and keep credential endpoints tight.

### P. Live-API gate batteries: pin TZ, reset in-process rate limiters, strip provider credentials

Three environmental sources of PHANTOM regressions (or phantom PRODUCTION side effects) when a pytest/battery gate runs against a live deployed server:

1. **Date-bucket assertions flip with host timezone.** Tests asserting "today's" bucket (weekly-spending series, daily aggregates) pass when host-local date == UTC date and fail in the overnight window when they diverge — income/record `created_at` lands in a different bucket than the UTC-computed "today". Symptom: a previously-green test fails only outside business hours, in isolation AND in batch. Fix: run every live-API gate with an explicit `TZ=UTC` prefix so results are reproducible at any wall-clock hour; a failure that disappears under `TZ=UTC` is environmental — record the rule, do not chase the code.
2. **In-process sliding-window rate limiters accumulate ACROSS runs.** An app whose request/verify rate limits live in process memory (per-IP + per-identifier windows) exhausts its budget over consecutive full-suite runs — the second battery run cascades 429s on signup-heavy tests although nothing changed and the first run was green. Fix: restart the API container (`docker restart <api>`) between full-suite battery runs, or space runs beyond the limiter window. A 429 cascade that clears after a restart is not a regression — diagnose with one isolated re-run before touching code.

Both failures present as "N failed vs baseline M" at the merge gate; the triage order is: isolated re-run → `TZ=UTC` re-run → service restart → only then suspect the diff.
3. **Provider credentials in the battery environment turn mock leaks into real sends.** Gate scripts that `source` provider keys (SMS/email/push APIs) into the pytest process create a latent leak path: per-test monkeypatch fixtures protect only the tests that declare them — any request-path test missing the fixture fires a REAL message through the live key, consuming paid quotas invisibly (providers bill queued attempts even when device delivery fails). Fix: run every offline/unit battery with provider keys explicitly UNSET (`env -u SMS_API_KEY -u EMAIL_API_KEY … pytest …`) — mocked tests pass identically (they never read the key) and unmocked leaks fail closed with a configuration error instead of texting users. Verify the suite still passes keys-unset once per wave; that pass IS the proof no test depends on a live credential. When a quota-burn report arrives, pull the provider's own message-records API first: recipient patterns (sequential/synthetic numbers), burst timestamps, and per-message status distinguish test-suite traffic from real-user traffic definitively.

### M. Docker Compose Integration Test Debugging
are editable without rebuilding.

```dockerfile
FROM python:3.11-slim
RUN pip install --no-cache-dir pytest psycopg2-binary redis boto3 requests nsq
COPY . /app
WORKDIR /app
```

Build from the docker-compose project root:
```bash
docker build -f docker-compose-unified/tests/Dockerfile \
  -t unified-test-runner .
docker run -d --name unified-test-runner --network docker-compose-unified_default \
  -v "$PWD:/app" unified-test-runner sleep infinity
```

**Important:** The test runner must join the same Docker network as the services.
Use `--network` to attach it to the compose network.

### Step 2: Write the conftest.py

Key patterns for Docker Compose integration tests:

```python
from pathlib import Path
import pytest

# ── Environment parsing ────────────────────────────────────────────
def _parse_env(path):
    """Parse .env file, handling single-quoted passwords with special chars."""
    path = Path(path)           # ← MUST convert string to Path first
    env = {}
    if not path.exists():
        return env
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, val = line.split('=', 1)
        val = val.strip().strip("'\"")   # ← Strip both single AND double quotes
        env[key.strip()] = val
    return env

# ── Hostname constants ─────────────────────────────────────────────
# Use Docker Compose service names as hostnames (DNS resolves automatically)
PG_HOST, REDIS_HOST, MINIO_HOST = "postgres", "redis", "minio"
# ... etc.

# ── Health check helper ────────────────────────────────────────────
def _healthy(hostname, port, timeout=5):
    """Check if a TCP port is reachable with retry."""
    import socket, time
    deadline = time.time() + timeout
    attempts = 0
    while time.time() < deadline:
        try:
            s = socket.create_connection((hostname, port), timeout=3)
            s.close()
            return True
        except (ConnectionRefusedError, TimeoutError, OSError):
            attempts += 1
            if time.time() >= deadline:
                return False
            time.sleep(0.5)
    return False

# ── Service availability fixture (session-scoped) ──────────────────
@pytest.fixture(scope="session")
def services_available(_healthy):
    """Check which services are reachable. Caches results for the session."""
    # Check services in order: 3 likely-up, 6 likely-down
    result = {}
    for name in ("postgres", "redis", "minio", "openbao", "keycloak",
                 "searxng", "nsqd", "prometheus", "grafana"):
        result[name] = _healthy(name, 80)  # adjust ports per service
    return result
```

### Step 3: Write Individual Test Files

```python
class TestHealthPostgres:
    def test_tcp_port_open(self, services_available):
        assert services_available.get("postgres"), "PostgreSQL not reachable"

    def test_accepts_connections(self, pg):
        cur = pg.cursor()
        cur.execute("SELECT 1")
        assert cur.fetchone()[0] == 1
        cur.close()

class TestHealthRedis:
    def test_set_get(self, redis_ia):
        key = "test_unified:health:ping"
        redis_ia.set(key, "pong", ex=10)
        assert redis_ia.get(key) == "pong"
        redis_ia.delete(key)

class TestHealthMinIO:
    def test_s3_list_buckets(self, s3):
        buckets = s3.list_buckets()
        names = {b["Name"] for b in buckets}
        assert len(names) > 0, "No buckets found"
```

### Step 4: Run Tests

```bash
docker exec unified-test-runner pytest /app/tests/ -v --tb=short
```

**Tip:** Add `-k "postgres or redis or minio"` to filter to specific service
tests. Use `--capture=no` for live output during debugging.

### Pitfalls & Gotchas

| Pitfall | Symptom | Fix |
|---------|---------|-----|
| `_parse_env` gets a string, not Path | `AttributeError: 'str' object has no attribute 'exists'` | Add `path = Path(path)` at function start |
| .env passwords have single quotes | `WRONGPASS` or auth failures | Strip with `.strip("'\"")` |
| Redis RESP3 auth error | `redis.exceptions.AuthenticationError: no password supplied` | Use `protocol=2` in `redis.Redis(...)` |
| MinIO `InvalidAccessKeyId` | `botocore.exceptions.ClientError` | Check if credentials come from env vars OR `*_FILE` env |
| PostgreSQL init scripts don't run | Tenant DBs missing after restart | Init scripts only run on first init; create DBs manually |
| Docker `CONFIG` disabled on Redis | `ERR unknown command 'CONFIG'` | Some Redis builds restrict admin commands |
| Health check times out per service | 30s+ setup time with 9 services at 5s each | Use 2s timeout for health checks to reduce setup time |
| `tee` in project-local dirs | Silent failure writing to non-existent dir | Write to `~/.hermes/shared/` or `/tmp/` instead |
| Init scripts don't re-run on restart | Tenant DBs disappear after `docker restart` | Init scripts only run on first data directory init |

See Also

| `references/test-infrastructure-troubleshooting.md` — Extended troubleshooting
  reference with specific error patterns from recent runs |
| `references/portfolio-test-status.md` — Project locations, test infrastructure
  state, known issues, and nightly command reference for the portfolio |
- `references/portfolio-test-status.md` — Project locations, test infrastructure
  state, known issues, and nightly command reference for the portfolio
- `references/test-discovery-pitfalls.md` — Test collection issues: recursive
  discovery tripling, missing fixtures, crate name mismatches, npm short-circuiting,
  and missing plugin flags
- `references/pep668-venv-fix.md` — PEP 668 system Python pitfall and uv venv
  workaround for cron/CI environments
- `references/cargo-test-discovery-failures.md` — Cargo workspace test crate name
  mismatch patterns and fixes
- `references/nightly-test-results-format.md` — Standard JSON report structure
  for nightly multi-project test suite results
- `templates/nightly-test-report.md` — Markdown template for nightly test reports
- `references/cron-workarounds.md` — pipe_to_interpreter blocked, execute_code blocked,
  tee output capture, jq as pipe alternative — cron-specific workarounds
- `references/fastapi-deterministic-core-testing.md` — Testing FastAPI apps without live Postgres/MinIO/Keycloak/Ollama: deterministic core + route-registration smoke test (import app registers routes but does not run startup)
- `references/fastapi-e2e-testing-patterns.md` — FastAPI E2E testing with TestClient: auth middleware ordering gotcha (401 before 422), file upload patterns, edge case testing, bug documentation in tests
- `references/tesseract-ocr-e2e-testing.md` — Real (non-mocked) OCR end-to-end test: generate a scanned PDF, run local tesseract through the pipeline, and the `parse_text_to_json` <60-char + body-line header heuristic gotcha
- `references/runtime-version-compat-fencing.md` — Fencing runtime-version drift: when the
  deployment pins an older interpreter than the host venv, stdlib APIs newer than the pin
  pass unit tests but crash in the container — source-scan fence + `ast.parse(feature_version)`
  grammar check + red-checking the fence regex
- `references/web-app-e2e-browser-testing.md` — Browser-driven E2E of a web app (Next.js/React) against a local mock-server: local mock-server mode, Next.js 16 async Client Component suspend gotcha, React file-input injection (DataTransfer/FileList mock), inspecting the DB directly when the API hides internal state, in-MinIO per-process caveat
- `references/live-api-crud-matrix-e2e.md` — Full CRUD matrix against a LIVE API with direct DB verification: route enumeration from router decorators, one-session JWT reuse, JSONL per-op records, soft-delete/schema-aware assertions, ephemeral-JWT-key and credential-redaction pitfalls, HTML report deliverable
- `references/android-emulator-ui-testing.md` — Driving an Android app in an adb emulator without a vision model: uiautomator-dump tap targeting, tesseract OCR screen reading, layout-shift/keyboard pitfalls, logcat + Flutter ErrorWidget capture, private-DB pull/push for data-layer checks
- `references/flutter-widget-test-pitfalls.md` — Flutter/flutter_test gating: `\r`-contaminated failure names desync baseline diffs, `testWidgets(skip:)` is `bool?` not a reason string, one hanging fake-async widget test (SnackBar timer, pumpAndSettle after a route push) poisons the whole suite runtime, "Failed to load" across many files = one shared-file compile break, harness-injected widgets pollute global `find.byType` counts (scope to subtree), lazy lists need a tall test surface for off-screen presence assertions, AnimatedSize view-swaps need a pump past the animation, and Riverpod `ref.read(streamProvider).valueOrNull` is null unless something watches the provider
- `production-readiness-audit` — Test strategy integration: when running a
  production readiness audit, the test strategy deliverable (unit, integration,
  security, load, E2E) is part of the role-assignment stage
  production readiness audit, the test strategy deliverable (unit, integration,
  security, load, E2E) is part of the role-assignment stage
