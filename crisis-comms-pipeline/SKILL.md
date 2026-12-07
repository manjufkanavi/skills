---
name: crisis-comms-pipeline
description: "Use when building a monitoring pipeline end-to-end."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [crisis-comms, triage, dashboard, rss, monitoring]
    related_skills: [deep-research, kanban]
---

# Crisis Comms Pipeline — Search, Scrape, Triage, HTML Dashboard

## Purpose

Build a local-first incident-monitoring pipeline that:

1. **Discovers** candidate incidents (web search + source feeds),
2. **Scrapes** the raw evidence,
3. **Triages** each candidate into a severity class,
4. **Routes** it to stakeholders (Slack/email/dashboard), and
5. **Renders** a live HTML dashboard so humans can see the queue at a glance.

This is a **local prototype pattern**. Nothing in it publishes externally — every external action (statement, post, alert) stays behind a human gate.

Reference implementation (this pattern): `~/rapido-crisis-comms/` with `workflow/scrape.py`, `dashboard/server.py`, `dashboard/index.html|styles.css|app.js`, `data/incidents.json`, `data/templates.json`.

## Architecture

```
[sources: RSS feeds / web search]
        |
        v
[scraper.py]  --dedupe by source_url-->  [data/incidents.json]
        |
        v
[classifier: severity rubric -> structured JSON]
        |
        v
[server: /api/incidents, /api/stats, /health]
        |
        v
[dashboard: HTML/CSS/JS + stats cards + incident board + template library]
```

## Inputs

- A domain/brand to monitor (e.g., "Rapido")
- A list of RSS feeds / web sources to poll (see "Choosing sources" below)
- A severity rubric (see "Triage rubric" below)
- An output directory for the project

## Stage 1 — Discovery (search strategy)

- Start with a small set of seeds, not an exhaustive crawl. Seeds that work well:
  - Official brand / newsroom feeds
  - Major local/national press RSS (e.g., The Hindu, BBC, NPR, Reuters/AP news RSS)
  - Regulatory/announcement pages (court orders, bans, licenses)
- **Do not scrape social platforms you don't have API access to.** Use public RSS/news feeds instead. If you must use social data, use a proper API with permission.
- Keep a keyword seed list (see next stage) and generate 2-4 queries per category:
  - `<brand> accident`
  - `<brand> safety`
  - `<brand> harassment`
  - `<brand> ban` / `<brand> ordinance`

## Stage 2 — Scrape

Keep it stdlib-only and resilient. The reference pattern uses `urllib` + `xml.etree`:

- Fetch each feed with a real `User-Agent` and a 25s timeout.
- Parse RSS `<item>` / Atom `<entry>` with a tolerant extractor for title/link/description/pubDate.
- Normalize the date with `email.utils.parsedate_to_datetime`, falling back to `datetime.fromisoformat`.
- **Fail soft per-feed:** if one feed 404s or returns non-XML, log it and continue with the others. Never let one bad feed abort the pipeline.

Minimal skeleton:

```python
import json, urllib.request
from pathlib import Path
import xml.etree.ElementTree as ET

FEEDS = {
    "the-hindu-national": "https://www.thehindu.com/news/national/feeder/default.rss",
    "bbc-technology":    "https://feeds.bbci.co.uk/news/technology/rss.xml",
    "npr":               "https://feeds.npr.org/1001/rss.xml",
}

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "name-scraper/1.0"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        return resp.read().decode("utf-8", "replace")

def parse_items(xml_text):
    root = ET.fromstring(xml_text)
    for it in root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry"):
        # title, link, description, pubDate
        ...
```

## Stage 3 — Triage (severity rubric)

Classify every scraped item deterministically. Do **not** hand-wave severity.

**Scoring:** three axes, 0–5 each:

| Axis | Signal |
|------|--------|
| Likelihood | How likely it's real and spreads (recent + corroborating signals) |
| Impact   | Safety/regulatory/brand/customer impact |
| Legal exposure | Harassment / injury / regulatory exposure |

**Class mapping:**

| Total | Class | Action |
|-------|-------|--------|
| 13–15 | P0 | escalate_now |
| 9–12  | P1 | escalate_same_day |
| 5–8   | P2 | queue |
| 0–4   | P3 | log |

**Keyword sets (case-insensitive, word boundaries):**

- `CRITICAL`: accident, crash, fatal, death, deaths, deceased, killed, killing, injured, injury, harassment, rape, murder, murdered, violence, explosion, fire, stampede, suicide, arson, blast
- `REGULATORY`: ban on, banned, ordinance, injunction, court order, crackdown, shutdown, clampdown, suspension, licensing, regulatory, regulator
- `SAFETY`: safety, warning, alert, investigation, inquiry, collapse, hazard, wildfire, rescue, evacuation
- `BRAND/brand`: your brand terms (e.g., `rapido`, `bike taxi`)

**Category detection (priority order):**

1. harassment (`harass`/`harassment`/`rape`/`sexual violence`)
2. accidents/safety events (`accident`/`crash`/`wildfire`/`fire`/`explosion`/`blast`/`stampede`)
3. violence (`murder`/`killed`/`killing`/`violence`/`suicide`/`arson`)
4. regulatory (`ban`/`court`/`injunction`/`licensing`/`shutdown`/`suspension`)
5. safety (`safety`/`alert`/`warning`/`hazard`/`rescue`)
6. other

Confidence = base 0.5, +0.2 if recent (<72h), +0.2 if the brand is mentioned, clamp to 0.95.

`recommended_action`: `escalate_now` for P0, `escalate_same_day` for P1, `queue` otherwise.

Write the **full structured JSON** to `data/incidents.json`:

```json
{
  "id": "INC-<hash10>",
  "title": "...",
  "source_url": "...",
  "timestamp": "ISO8601",
  "source_platform": "rss",
  "language": "en",
  "text": "first 500 chars",
  "category": "accident",
  "severity": "P0",
  "scores": {"likelihood": 5, "impact": 4, "legal_exposure": 4},
  "rapido_related": true,
  "confidence": 0.78,
  "status": "new",
  "verification": {"rapido_related_confirmed": false, "corroboration_count": 1, "notes": "..."},
  "recommended_action": "escalate_now",
  "evidence": ["source_url"],
  "notes": "..."
}
```

**Dedupe by `source_url`.** Update in place if the same URL is already present; otherwise append. Never create duplicates. The sample/curated incidents in the file are never deleted by the scraper.

## Stage 4 — Data model

Two files:

- `data/incidents.json`: `{version, note, incidents:[...]}`
- `data/templates.json`: `{version, note, templates:[...]}`

Templates are past approved P0 statements (id, category, title, date, tone, approved_outcome, statement, notes). They are the input RAG corpus for statement drafting — never fabricate template text.

**Important:** every scraped/copied incident is marked as **unverified** (`status: new|verifying`, `verification.rapido_related_confirmed: false`). Never mark data as verified without a human doing so. The CSD verification gate references the template/verification rules downstream.

## Stage 5 — Dashboard

Build a **single-file-ish local dashboard**:

- `dashboard/server.py` — stdlib-only `ThreadingHTTPServer` on `127.0.0.1:8787` (or the port you choose). Routes:
  - `GET /` → `index.html`
  - `GET /api/incidents` → `{incidents, stats}` (stats: total, by_severity, by_status, by_category, p0_open)
  - `GET /api/templates` → `{templates}`
  - `GET /api/stats` → `{...}`
  - `GET /health` → `{"ok": true}`
  - `POST /api/scrape` → runs the scraper in-process and returns `{ok, new, updated, total}`
- `dashboard/index.html` — stat cards (total / P0 open / P1 / P2), incident board (severity-sorted, filter chips for severity + rapido-related toggle), template library.
- `dashboard/styles.css` — dark, flat, card-based medical-SaaS aesthetic; CSS variables; severity colors (P0 red, P1 amber, P2 blue, P3 gray).
- `dashboard/app.js` — renders cards/board/templates, filter/sort, loads `/api/incidents` + `/api/templates` on `DOMContentLoaded`, re-renders on filter change.

**Standalone bundle** (no server, for sharing/review):

- Inline the CSS into `<style>` and the JS into `<script>`
- Replace the `/api/...` fetches with JSON literals from the local data files
- Remove the refresh button (server-only feature)
- JS must pass a `node --check` (syntax gate)

## Verification (do every time)

```bash
cd dashboard
# smoke test: health, stats, incidents, templates, HTML
python3 - <<'PY'
import urllib.request, json
print(json.load(urllib.request.urlopen("http://127.0.0.1:8787/health")))
print(json.load(urllib.request.urlopen("http://127.0.0.1:8787/api/stats")))
PY
# screenshot or curl the page
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8787/
```

Also test `POST /api/scrape` and confirm incidents are updated.

## Pitfalls

- **Keyword overreach** — `fire`, `collapse`, `kill` match too broadly. Use `\b<word>\b` regex, not substring `in`.
- **Stale incidents** — refresh in place rather than re-create; keep the sample data untouched.
- **Don't fabricate** — never invent template text, legal advice, or outcomes. Templates are past approved statements; adapt only factual details.
- **Verify-before-act** — dashboard shows scraped data as unverified. The pipeline's humans (CSD) verify first. Never publish externally from the dashboard; it is a local prototype.
- **Fair-keyword drift** — as the model ages, adjust the keyword sets; they are code, not config, but keep them in one place in the scraper.
- **Feed failures** — one broken feed must not abort the rest.
- **DNS/530s** — if the public edge is down (all hostnames 530), stop and fix the zone/edge — do NOT route around it. The tunnel connector's ingress cannot fix a zone-level DNS problem.
- **Standalone HTML** — must not reference `/api/` paths; the JS/CSS must be inlined so the file works offline.
- **Untrusted HTML** — always escape incident/template text with `textContent`/`escapeHTML` before injecting into the DOM.

## File layout (reference)

```
<project>/
  SKILL.md
  README.md
  docs/approach-note.md
  references/
    severity-rubric.md
    verification-rules.md
    statement-templates.md
  workflow/
    scrape.py
    crisis-comms-pipeline.json  # n8n definition (optional)
    README.md
  data/
    incidents.json
    templates.json
  dashboard/
    server.py
    index.html
    styles.css
    app.js
    standalone.html              # bundled, no server
```

## When to use this skill

- Building or extending an incident-monitoring / crisis-comms pipeline end-to-end
- Creating a dashboard from a news/RSS source
- The full pipeline needs human-gated triage (CSD/legal) — do NOT auto-publish, always leave the human gates explicit

## Iteration loop

1. Build the pipeline (this skill)
2. Run the scraper; check incidents land in the dashboard
3. Tune the keyword sets / rubric / categories based on what the scraper finds
4. Verify stats (`p0_open`, by_severity) match the raw file
5. Publish the standalone bundle for review
