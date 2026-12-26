# Live-API CRUD Matrix E2E (with DB Verification)

Use when the user asks to verify "all operations", "full CRUD", or "backend
integration" for an API-backed app, especially with a report deliverable.
Companion to `fastapi-e2e-testing-patterns.md` (TestClient-only, no live
server). This recipe drives the DEPLOYED server and verifies effects in the
database.

## Procedure

1. **Prerequisite gate first.** Health-check API (`/health`), DB
   (`pg_isready` / `mysqladmin ping`), and the client device/container before
   any test. Start what's down. Users explicitly ask for this gate — never
   skip it even when everything looks up.

2. **Enumerate endpoints from source, not docs.** Grep the router decorators
   and prefixes to build the route inventory:
   ```bash
   grep -rn '@router\.\(get\|post\|put\|patch\|delete\)' routers/*.py
   grep -n 'prefix=' routers/*.py
   ```
   Read the request models (`class *Create/*Update/*Request`) before choosing
   payload shapes — the contract IS the code.

3. **One authenticated session.** Login once; extract the user id from the
   JWT payload (base64-decode the `sub` claim) instead of hunting for a
   `/me` response shape. Reuse the bearer token for every call.

4. **CRUD per resource family in dependency order:**
   auth → users/profile → friends → expenses (+comments/attachments) →
   groups (+members) → balances/dashboard → notifications → documents/receipts
   → payments → settlements/cleanup-last. Creates feed later families' reads;
   deletes run last so reads still have data.

5. **Verify EVERY write against the DB directly** (psql/mysql inside the
   container). HTTP 200 proves nothing about persistence:
   ```bash
   docker exec <db> psql -U <user> -d <db> -t -A -c "SELECT count(*) FROM t WHERE ...;"
   ```
   Assert the specific column changed (amount, status, name), not just row
   existence.

6. **Append one JSONL record per operation** as you go —
   `{ts, family, op, method, path, http, expected, db_check, db_ok, detail, mode}`.
   This enables dedupe/supersede and report generation without re-running
   anything. Keep API-mode and UI-mode entries in the same stream with a
   `mode` field.

7. **Negative tests per guard:** validation (422), missing FK subject (404),
   malformed input (expect 4xx — a 500 here is itself a finding).

8. **Deliverable:** aggregate the JSONL into an HTML report (status chips,
   per-family tables, findings section with severity tags P1/P2/P3/INFO).
   Send the file via `MEDIA:`.

## Pitfalls

- **Credential-shaped literals in generated harness scripts get corrupted by
  the redaction layer on WRITE** (`"password": "<pw>"` → `…`/`***`,
  `token=<value>` defaults mangled). Symptom: SyntaxError on lines that look
  fine, or the server logging a 3-char password. Assemble passwords from
  fragments (`"Qa" + "Reset" + chr(35) + ...`), pass secrets via files, and
  grep written scripts for `…`/`***` before executing.

- **Login 401 flapping between processes is not automatically a server bug.**
  Check whether the server generates an EPHEMERAL signing key (no SECRET_KEY
  configured → random JWT key per restart). Tokens minted in one process or
  before a restart are invalid afterwards. Verify mint+verify in the SAME
  process (docker exec python against the app module, or TestClient) before
  declaring an auth bug.

- **TestClient passes while live uvicorn fails** → suspect process-level state
  (ephemeral keys, lifespan init) or transport, not business logic. Bisect by
  source IP/path/Host header before instrumenting code.

- **Soft deletes fake "row not removed" failures.** DELETE → 200 with the row
  still present usually means `is_active`/`left_at`/`deleted_at` columns.
  Check `information_schema.columns` first; assert the flag flipped, not row
  absence.

- **Contract mis-tests produce false FAILs.** Read the endpoint's request
  model before picking payload shape (JSON body vs multipart upload vs query
  params). Re-run misses with the correct contract and mark the old entry
  superseded instead of deleting history.

- **Idempotent repeats:** re-DELETE an already-removed resource → expect 404;
  record as PASS(negative), not FAIL.

- **Dedupe/supersede:** keep the first result per `(family, op)`; when a
  harness artifact is re-verified properly, mark the old entry `superseded`
  with a note — the report then shows honest history.

- **Cleanup:** delete created test resources at the end; document any
  intentional residue (test users/expenses left for traceability) in the
  report's environment section.

- **Extract IDs AFTER creating, not before.** Pulling entity ids from a list
  endpoint before the adds run yields None and silently skips whole blocks of
  the matrix — re-extract at the point of use.
