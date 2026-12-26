#!/usr/bin/env python3
"""Top-up fetch for missing subtopics of android-app-ideas-1m-downloads.

Appends to existing pages.json (serialized TinyFish, 0.8s/1s pacing, 60s on 403).
Key passed as argv[1] at runtime (never hardcode secrets in source).
"""
import json, sys, time, urllib.parse, urllib.request
from pathlib import Path

KEY = sys.argv[1] if len(sys.argv) > 1 else ""
if not KEY:
    sys.exit("FATAL: missing credential argument (argv[1])")
SEARCH_URL = "https://api.search.tinyfish.ai"
FETCH_URL = "https://api.fetch.tinyfish.ai"
BASE = Path(__file__).resolve().parent.parent
SLUG = "android-app-ideas-1m-downloads"
PAGES_FILE = BASE / "data" / "raw" / SLUG / "pages.json"
MAX_PER_QUERY = 3

QUERIES = [
    ("on-device AI", "on-device AI android apps opportunities 2026 gemini nano"),
    ("android platform", "android 16 developer new features APIs 2026"),
    ("AI product trends", "AI mobile app trends 2026 real products beyond wrappers"),
    ("gen-z audience", "gen z mobile app usage trends 2026"),
    ("seniors audience", "smartphone apps elderly seniors unmet needs 2026"),
    ("india market", "india mobile app market 2026 vernacular apps downloads growth"),
    ("health-fintech growth", "health wellness fintech apps growth 2026 emerging markets"),
]


def search(q):
    url = SEARCH_URL + "?query=" + urllib.parse.quote(q)
    req = urllib.request.Request(url, headers={"X-API-Key": KEY})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode()).get("results", [])
        except Exception as e:
            if attempt < 2 and "403" in str(e):
                print(f"  403, wait 60s ({q[:40]})", flush=True)
                time.sleep(60)
                continue
            print(f"  search fail: {e}", flush=True)
            return []
    return []


def fetch(u):
    data = json.dumps({"urls": [u], "format": "markdown"}).encode()
    req = urllib.request.Request(FETCH_URL, data=data, headers={
        "X-API-Key": KEY, "Content-Type": "application/json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                res = json.loads(r.read().decode())
                pr = res.get("results") or []
                p = pr[0] if pr else {}
                return (p.get("text") or p.get("content") or ""), (p.get("title") or "")
        except Exception as e:
            if attempt < 2 and "403" in str(e):
                print(f"  403, wait 60s ({u[:50]})", flush=True)
                time.sleep(60)
                continue
            print(f"  fetch fail: {e}", flush=True)
            return None, ""
    return None, ""


def main():
    pages = json.loads(PAGES_FILE.read_text(encoding="utf-8"))
    seen = {p["url"] for p in pages}
    added = 0
    for label, q in QUERIES:
        t1 = time.time()
        res = search(q)
        time.sleep(0.8)
        got = 0
        for r in res:
            u = r.get("url")
            if not u or u in seen or got >= MAX_PER_QUERY:
                continue
            content, title = fetch(u)
            time.sleep(1.0)
            if content and len(content.strip()) > 200:
                pages.append({"title": title or u, "content": content[:60000],
                              "url": u, "query": f"[topup:{label}] {q}"})
                seen.add(u)
                added += 1
                got += 1
                print(f"  + ok {len(content):6d}c [{label}] {u[:70]}", flush=True)
            else:
                print(f"  - skip [{label}] {u[:70]}", flush=True)
        print(f"[topup {label}] done, +{got} ({time.time()-t1:.0f}s)", flush=True)

    PAGES_FILE.write_text(json.dumps(pages, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"DONE — {added} pages appended, total {len(pages)}", flush=True)


if __name__ == "__main__":
    main()