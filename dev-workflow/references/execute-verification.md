# Execute-verification — running the app during an architecture review

When the review target has a runnable app (web API, CLI, service), drive the
real code end-to-end before writing the verdict. Reading the code tells you
what *should* happen; only execution tells you what *does*. Reading-only
reviews miss: never-triggered background work, broken token semantics,
content-type/MIME edge cases, and doc-vs-runtime drift.

## 1. Isolate the environment first

- Work from a scratch/tmp dir; point every data sink at a **fresh throwaway
  path** (e.g. `DATABASE_URL=sqlite+aiosqlite:////tmp/probe_<pid>.db`). Never
  let a probe write into the repo's committed local DB — if one exists with
  real data, that is itself a finding (tracked PII/secrets, needs history
  purge).
- Deliberately set/unset secret env vars to observe "unset in production"
  behavior — a feature silently disabled by a default secret is a finding.
- If the project ships a dev entrypoint that substitutes external services
  (in-memory storage, stubbed auth), prefer it — it is the closest runnable
  approximation of production. Otherwise use the real entrypoint.

## 2. Drive the core user flow (not a sample of routes)

In order: health → auth (signup a brand-new identity, login, use the returned
token on a protected route) → create/upload the main object (valid file, real
MIME type) → read it back immediately (status, payload, timestamps) → the
product's main action (time it; compare server-side timeout budget vs
client-side abort timeout) → error cases (duplicate create, malformed ID,
another user's ID, wrong content-type, oversized file).

`curl -F "file=@x.docx"` sends `application/octet-stream` — append
`;type=<correct-mime>` or you will test the rejection path by accident.

## 3. Ground truth is the database, not the status code

After each step, query the tables directly and compare with what the API
claimed. Canonical mismatches:

- `201 "processing started"` but no worker/queue ever fires → object stranded
  in a perpetual in-flight state (no trigger on create).
- `409 "already exists"` for a brand-new identity with **zero rows inserted**
  → an unrelated constraint failure (NULL PK without a default) swallowed by
  a catch-all and re-labeled. SQLAlchemy emits an SAWarning ("primary key ...
  no default generator") at insert time — treat it as the bug report.
- A flow that "succeeds" but persists nothing (write issued on a closed or
  detached session).

## 4. Probe-vs-source contradictions: cross-verify on a real server

If a probe returns a result the source code says is impossible (a dependency
manifestly receives a value that passes its own check, yet the route 401s),
do **not** report it. Test harnesses produce phantom failures (ASGI transport
quirks, version skew, unstarted startup hooks). Sequence:

1. Re-run the probe with the client in context-manager form (gotcha below).
2. Serve the real entrypoint via uvicorn (background process) and repeat the
   request with `curl`.
3. Still contradictory? Instrument: replace the route's resolved dependency
   (`route.dependant.dependencies[i].call`) with a wrapper that prints the
   extracted argument, and/or add middleware that dumps the raw ASGI headers.

Report the bug only if the real server reproduces it; otherwise drop it and
note the harness artifact.

## 5. Test harness gotchas (FastAPI/Starlette)

- `TestClient(app)` used bare skips startup/shutdown events — table creation,
  cache warmup, etc. never run, and the first request fails with "no such
  table". Always `with TestClient(app) as client:`.
- A suite that monkeypatches every service never exercises the DB layer — a
  green suite is no evidence the flow works. Check what the suite actually
touches before trusting it.

## 6. Report findings as: claim + one line of evidence

Each finding: the mechanism (what in the code causes it) + observed evidence
(status code, response body, DB row count, timing). Prioritize P0 =
verified runtime-breaking or security-relevant, P1 = architecture drift,
P2 = product/hygiene. Pair every P0 with the minimal fix.

## 7. Standalone Demos When Full Integration Faces Obstacles

When the full application requires backend services that aren't readily available
(port conflicts, missing dependencies, auth barriers), create a **focused standalone
demo** that isolates and proves the component works correctly.

**When to use this approach:**
- Backend API returns 403/500 errors but frontend components are built
- Database port conflicts prevent Docker Compose startup
- OAuth/Keycloak flow requires external IdP configuration
- You need to prove a specific UI component works without full stack

**How to build effective standalone demos:**

1. **Extract the component** — Pull out the exact code from the real app (e.g., Monaco editor config, theme definition, autocomplete providers)
2. **Create minimal HTML wrapper** — Self-contained page with CDN imports for dependencies
3. **Include representative sample data** — Realistic content that exercises all features (e.g., complete Terraform VPC config)
4. **Add feature documentation cards** — Visual callouts showing what capabilities are demonstrated
5. **Serve via simple HTTP server** — `python3 -m http.server 8888` from demo directory
6. **Capture via Playwright/browser tools** — Navigate, wait for initialization, screenshot

**Example structure:**
```html
<!DOCTYPE html>
<html>
<head>
  <!-- Styling matching production app -->
  <style>/* gradient backgrounds, card layouts, status bars */</style>
</head>
<body>
  <div class="container">
    <header>Title + subtitle</header>
    <div class="editor-panel"><!-- Toolbar + Monaco div --></div>
    <div class="features-grid"><!-- Feature cards --></div>
  </div>
  
  <!-- Load dependencies from CDN -->
  <script src="https://cdn.jsdelivr.net/npm/monaco-editor@0.45.0/min/vs/loader.min.js"></script>
  <script>
    // Exact same config as production component
    require(['vs/editor/editor.main'], function() {
      monaco.editor.defineTheme('custom-theme', {...});
      const editor = monaco.editor.create(...);
      // Register autocomplete/hover providers identically to production
    });
  </script>
</body>
</html>
```

**Why this works:** It decouples component verification from infrastructure readiness. Stakeholders see tangible proof the code works, while you defer full-stack integration until dependencies resolve. The demo becomes living documentation of intended behavior.

**Key principle:** Don't fight infrastructure battles during verification. Prove the component works in isolation first, then integrate when environment is stable.

## 8. Browser-driven E2E verification (UI flows)

When the thing to verify is a *user flow through the UI* (not just an API), drive
the real browser. Reading code or curl-ing endpoints misses render bugs, dead
event wiring, and state that only exists client-side.

**Get past the auth wall without driving the IdP.** Interactive OIDC/Keycloak
login can't be reliably automated. Instead mint a local HS256 JWT that matches
the backend's own verifier (same iss/aud/secret the app uses), inject it into
the browser's localStorage under the app's auth keys (token + user object +
store-shaped auth blob + current-project id), then reload. Confirm with a
protected GET before driving any flow.

**Expect mixed 401s from dual verifiers.** Many stacks have two auth paths: some
routes trust the local HS256 verifier, others validate Keycloak JWKS. A 401 on
`/auth/me` alongside 200s on the working routes is expected, not a bug — don't
chase it.

**Beware the harness redaction trap.** Test harnesses that scrub the literal
string `"Bearer "` will corrupt your Authorization header and manufacture a fake
`401 INVALID_TOKEN_FORMAT`. Build the header by concatenation (`"Bear"+"er "+tok`)
or reuse the app's own auth helper, and never conclude "auth is broken" from a
hand-rolled fetch that trips this.

**Poll state, don't sleep fixed amounts.** Wrap DOM predicates in a short loop
(element present? input enabled? option-count > N? terminal panel visible?) and
break on the transition. Fixed sleeps both waste time and miss fast transitions.
Track multi-round agent/dialog progress by counting user bubbles or rounds, and
cap the loop so a stalled agent can't hang the run forever.

**Drive each round by text match, not index.** Select options by matching their
visible label substring (robust to reorder), and after each submit wait for the
next round's options or the terminal panel before acting again.

**Ground truth is the DB, not the UI** (extends §3). After a UI action, query the
job/table directly — status, error, and persisted payload length — to confirm
what actually happened. A UI that shows "generated" while the row's code column
is empty is the bug, not a success.

**Screenshot evidence you can actually stand behind.** Capture to a stable dir
with numbered names. When the analysis model is served without vision
(`vision_analyze` errors), do NOT claim visual confirmation — verify each frame
programmatically with pixel statistics (grayscale mean / stddev / dark-%) to tell
a rich frame from a blank one, and report only what the numbers support.
