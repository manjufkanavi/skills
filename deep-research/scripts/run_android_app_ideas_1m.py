#!/usr/bin/env python3
"""Adapted deep-research runner: 20 Android app ideas with 1M-download potential (Dec 2026).

Serialized TinyFish search+fetch per references/runner-adaptation.md
(never parallel; 0.8s between searches, 1s between fetches, 60s wait on 403).
Research-site phase intentionally skipped — app-market topic, not academic.
"""
import os, json, time, sys, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path

KEY = sys.argv[1] if len(sys.argv) > 1 else ""
if not KEY:
    print("FATAL: pass the TinyFish API key as argv[1]", file=sys.stderr)
    sys.exit(1)
SEARCH_URL = "https://api.search.tinyfish.ai"
FETCH_URL = "https://api.fetch.tinyfish.ai"

SLUG = "android-app-ideas-1m-downloads"
MAX_PAGES = 34

QUERIES = [
    # --- download benchmarks & category growth (what actually reaches 1M+) ---
    "most downloaded apps google play store 2025 2026 statistics",
    "fastest growing app categories 2026 download growth report",
    "app market report 2026 sensor tower downloads revenue by category",
    # --- proven indie/small-team hits (1M+ case studies) ---
    "indie developer app reached 1 million downloads case study",
    "solo developer app millions of users success story 2025 2026",
    "small app team 1 million downloads google play story",
    # --- gaps, pain points, unmet needs ---
    "underserved app niches 2026 market gaps mobile",
    "apps people wish existed reddit unmet needs",
    "most common complaints about popular apps opportunities",
    # --- tech & platform openings ---
    "on-device AI android apps opportunity 2026 gemini nano",
    "android 16 new APIs features app developers 2026",
    "AI wrapper apps vs real AI products android 2026 trends",
    # --- demographics & regional markets ---
    "india mobile app market opportunities 2026 downloads growth",
    "gen z app usage trends 2026 popular apps young users",
    "elderly seniors smartphone app gap unmet needs 2026",
    "health wellness fintech app growth emerging markets 2026",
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
                print(f"  403 rate limit, waiting 60s ({q[:40]})", flush=True)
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
                print(f"  403 rate limit, waiting 60s ({u[:50]})", flush=True)
                time.sleep(60)
                continue
            print(f"  fetch fail: {e}", flush=True)
            return None, ""
    return None, ""


def main():
    base = Path(__file__).resolve().parent.parent
    raw_dir = base / "data" / "raw" / SLUG
    raw_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    print(f"Phase 1: {len(QUERIES)} serialized searches, target {MAX_PAGES} pages", flush=True)

    urls, seen = [], set()
    query_of_url = {}
    for i, q in enumerate(QUERIES, 1):
        t1 = time.time()
        res = search(q)
        new = [r.get("url") for r in res if r.get("url") and r["url"] not in seen]
        for u in new:
            seen.add(u)
            query_of_url[u] = q
        urls.extend(new)
        print(f"[search {i:2d}/{len(QUERIES)}] {q[:58]!r} -> {len(res)} ({len(new)} new) {time.time()-t1:.1f}s", flush=True)
        time.sleep(0.8)

    # rank-prioritized selection, but keep per-query diversity (max 4 per query)
    target_urls, per_q = [], {}
    for u in urls:
        q = query_of_url[u]
        if per_q.get(q, 0) >= 4:
            continue
        per_q[q] = per_q.get(q, 0) + 1
        target_urls.append(u)
        if len(target_urls) >= MAX_PAGES:
            break

    print(f"Unique URLs: {len(urls)} — fetching {len(target_urls)} serially", flush=True)
    pages = []
    for j, u in enumerate(target_urls, 1):
        t1 = time.time()
        content, title = fetch(u)
        if content and len(content.strip()) > 200:
            pages.append({"title": title or u, "content": content[:60000],
                          "url": u, "query": query_of_url.get(u, "")})
            print(f"[fetch {j:2d}/{len(target_urls)}] ok {len(content):6d}c {time.time()-t1:.1f}s {u[:70]}", flush=True)
        else:
            print(f"[fetch {j:2d}/{len(target_urls)}] skip (empty/short) {u[:70]}", flush=True)
        time.sleep(1.0)

    (raw_dir / "pages.json").write_text(json.dumps(pages, indent=2, ensure_ascii=False), encoding="utf-8")
    (raw_dir / "pdfs.json").write_text("[]", encoding="utf-8")
    (raw_dir / "research.json").write_text(
        json.dumps({"note": "academic research-site phase skipped — app-market topic, not academic"}),
        encoding="utf-8")

    index_path = base / "data" / "index.json"
    index = json.loads(index_path.read_text(encoding="utf-8")) if index_path.exists() else {}
    index[SLUG] = {
        "raw_path": str(raw_dir),
        "synthesized_path": str(base / "data" / "synthesized" / SLUG),
        "pages_count": len(pages),
        "pdfs_count": 0,
        "research_count": 0,
        "total_queries": len(QUERIES),
        "rounds": 1,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    index_path.write_text(json.dumps(index, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"DONE in {time.time()-t0:.0f}s — {len(pages)} pages saved to {raw_dir}", flush=True)


if __name__ == "__main__":
    main()