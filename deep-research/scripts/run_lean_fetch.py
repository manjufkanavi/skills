#!/usr/bin/env python3
"""Lean serialized TinyFish runner for deep-research.

One query at a time -> dedupe URLs -> fetch in small serial batches.
Never prints the API key — it is only read from $TINYFISH_API_KEY.

Usage:
  python3 scripts/run_lean_fetch.py queries.txt out/pages.json [--limit 6] [--batch 5] [--max-pages 45]

queries.txt: one query per line; lines starting with '#' are ignored.
Output: {"queries": [...], "pages": [{url, final_url, title, query, text}]}
"""
import argparse, json, os, time, urllib.request, urllib.error, urllib.parse

API_KEY = os.environ.get("TINYFISH_API_KEY", "")
SEARCH = "https://api.search.tinyfish.ai"
FETCH = "https://api.fetch.tinyfish.ai"


def _request(url, payload=None, retries=4):
    for attempt in range(retries):
        try:
            data = json.dumps(payload).encode() if payload else None
            req = urllib.request.Request(url, data=data, method="POST" if payload else "GET",
                                         headers={"X-API-Key": API_KEY, "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code == 403:
                print(f"  403 rate-limited; waiting 60s (attempt {attempt+1}/{retries})...", flush=True)
                time.sleep(60)
                continue
            print(f"  HTTP {e.code}: {(e.read() or b'').decode()[:160]}", flush=True)
            return None
        except Exception as e:
            print(f"  error: {e}", flush=True)
            time.sleep(5)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("queries_file")
    ap.add_argument("out")
    ap.add_argument("--limit", type=int, default=6, help="results kept per query")
    ap.add_argument("--batch", type=int, default=5, help="URLs per fetch request")
    ap.add_argument("--max-pages", type=int, default=45, help="cap on unique URLs to fetch")
    ap.add_argument("--gap", type=float, default=1.5, help="seconds between serial calls")
    args = ap.parse_args()

    with open(args.queries_file) as f:
        queries = [l.strip() for l in f if l.strip() and not l.strip().startswith("#")]
    print(f"{len(queries)} queries, target {args.max_pages} pages", flush=True)

    urls = []
    for q in queries:
        print(f"SEARCH: {q}", flush=True)
        res = _request(f"{SEARCH}?query={urllib.parse.quote(q)}&limit={args.limit}")
        if not res:
            continue
        data = res.get("results") or res.get("data") or []
        if isinstance(data, dict):
            data = data.get("results") or []
        for item in data:
            u = item.get("url")
            if u and all(u != x["url"] for x in urls):
                urls.append({"url": u, "title": item.get("title", ""), "query": q, "snippet": item.get("snippet", "")})
        time.sleep(args.gap)

    urls = urls[:args.max_pages]
    print(f"\nCollected {len(urls)} unique URLs", flush=True)

    fetched = {}
    for i in range(0, len(urls), args.batch):
        batch = urls[i:i + args.batch]
        print(f"\nFETCH batch {i // args.batch + 1}: {len(batch)} URLs", flush=True)
        res = _request(FETCH, {"urls": [x["url"] for x in batch], "format": "markdown"})
        if res:
            for item in (res.get("results") or []):
                orig_url = next((x for x in batch if x["url"] == item.get("url")), None)
                final_url = item.get("final_url") or item.get("url") or ""
                if final_url and final_url not in fetched:
                    fetched[final_url] = {
                        "url": final_url,
                        "original_url": item.get("url") or "",
                        "title": item.get("title") or (orig_url["title"] if orig_url else ""),
                        "query": orig_url["query"] if orig_url else "",
                        "text": (item.get("text") or "")[:12000],
                    }
        time.sleep(args.gap)

    pages = list(fetched.values())
    print(f"\nFetched {len(pages)} pages", flush=True)
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w") as f:
        json.dump({"queries": queries, "pages": pages}, f, indent=2)
    print("Saved:", args.out, flush=True)


if __name__ == "__main__":
    main()
