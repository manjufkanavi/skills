# Dashboard server + static UI

Per-class recipe for the "local dashboard" deliverable in a local-prototype-build.

## Shape

`dashboard/` with `server.py` (stdlib `http.server`), `index.html`, `styles.css`, `app.js`.
- `server.py` serves files from `dashboard/` and JSON endpoints from the data store.
- Endpoints: `GET /health` (`{"ok": true}`), `GET /api/incidents`, `GET /api/stats`, `GET /api/templates`; optional `POST /api/scrape`.
- `app.js` renders via `fetch('/api/...')`; HTML/CSS is served by the same server (no build step).
- Serve on `127.0.0.1` — never expose externally.

## Sample / seed data

Files under `data/` are labeled `"note": "Sample/seed data..."` and the UI shows a SAMPLE DATA badge. Never let sample rows look like real verified incidents.

## Optional scraper trigger (POST /api/scrape)

- `do_POST` on `/api/scrape`: import `workflow/scrape.py` via `importlib.util.spec_from_file_location`, call its `main()`, return `{ok, new, updated, total}` — HTTP 500 with the error if it fails.
- Dashboard "Refresh" button toggles disabled state while the POST runs, then re-fetches `/api/stats` + `/api/incidents`.

## Smoke test without leaving a server running

The execution sandbox blocks persistent servers — do NOT background the server. Instead, spawn it inside the same Python script, probe, then terminate:

```python
import json, subprocess, sys, time, urllib.request
proc = subprocess.Popen([sys.executable, "server.py"],
                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
try:
    time.sleep(1.2)
    def get(path):
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}{path}", timeout=10) as r:
            return r.status, r.read().decode()
    assert get("/health")[0] == 200
    body = get("/")[1]
    assert "your-app-title" in body
    print("smoke test passed")
finally:
    proc.terminate()
    try: proc.wait(timeout=5)
    except Exception: proc.kill()
```

Then also POST the scraper trigger and confirm the response + the re-fetched counts.

## Verification gates before marking done

- `/health` 200 with `{"ok": true}`
- `/api/stats` (or incidents) 200 and reflects the current dataset
- `/` 200 and contains the app title
- POST /api/scrape (if implemented) returns ok
