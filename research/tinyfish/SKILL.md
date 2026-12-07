---
name: tinyfish
description: Search the web and scrape web pages using Tiny Fish AI API.
---

# Tiny Fish

Search the web and scrape web pages using the Tiny Fish AI API.

## When to use (trigger phrases)

Use this skill immediately when the user asks any of:
- "search the web"
- "search online"
- "look this up"
- "scrape this page"
- "fetch this URL"
- "get content from"
- "what's on this page"
- "tiny fish search"
- "tiny fish scrape"
- "tiny fish fetch"

## API Key

**⚠️ KEY RULE:** The `sk-tin...` display form is a redacted placeholder, never a usable key — sending it literally (curl, subprocess, variable) returns HTTP 401 `INVALID_API_KEY`. The real 44-char key lives in `~/.bash_profile` and must be read from there at call time. Reading it via regex inside the runner is the only pattern that never gets truncated.

```python
import re, os
val = None
for line in open(os.path.expanduser("~/.bash_profile")):
    m = re.match(r"\s*export\s+TINYFISH_API_KEY=['\"]?([^'\"]+)['\"]?\s*$", line)
    if m:
        val = m.group(1).strip()
assert val and len(val) == 44
```

For the full troubleshooting guide, see `references/tinyfish-key-truncation.md`.

## Search

Search the web and get structured results with snippets:

```bash
curl -s "https://api.search.tinyfish.ai?query=your+search+query" \
  -H "X-API-Key: $TINYFISH_API_KEY"
```

Response includes:
- `query` — the search query
- `results` — array of results with `position`, `site_name`, `title`, `snippet`, `url`, `date`
- `total_results` — total number of results
- `page` — current page

## Scrape / Fetch

Fetch and extract content from any URL in markdown format:

```bash
curl -s -X POST https://api.fetch.tinyfish.ai \
  -H "X-API-Key: $TINYFISH_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"urls": ["https://example.com"], "format": "markdown"}'
```

Response includes:
- `results` — array with `url`, `final_url`, `title`, `text` (markdown), `latency_ms`
- `errors` — any errors encountered

## Workflow

1. **Search first** — Use the search endpoint to find relevant URLs
2. **Then scrape** — Use the fetch endpoint on the most relevant URLs to get full content
3. **Summarize** — Present the results concisely to the user

## Tips

- URL-encode spaces in search queries: `best+ramen+in+nyc`
- The fetch endpoint supports multiple URLs in one request
- Response format defaults to markdown — great for summarization
- The API is fast (~300ms for fetch), so it's suitable for real-time use

## Pairing with gh CLI (ranking open-source tools)

When the user asks for the "top N open source X tools": TinyFish for discovery, gh for verification.
1. `gh search repos "<query>" --json fullName,description,stargazersCount --sort stars --order desc --limit 15` — the field is `stargazersCount` (a wrong name fails the whole call); run a few query variants and try `--topic` for taxonomy.
2. Verify candidates in a `gh api repos/<owner>/<repo>` loop: `stargazers_count`, `archived`, `license.spdx_id` (null = public code but legally all-rights-reserved — flag it), `language`, `description`.
3. Confirm features from the README, not the repo name (fetch `/readme`, base64-decode, grep the feature). High-star repos drift from the niche their name suggests — rank by stars within true category fit and state why near-misses were excluded.

## Known Issues

- **API key truncation:** The platform masks any key containing `sk-tin...` — the displayed form is a placeholder, and sending it returns 401. Read the real key from `~/.bash_profile` via regex inside the runner. See `references/tinyfish-key-truncation.md` for the full workaround guide.
- **`$TINYFISH_API_KEY` is unreliable across contexts** (empty in `execute_code`, mangled by non-interactive shells) — always regex-parse the `~/.bash_profile` export line inside the runner script instead of relying on the env var. Never echo the key or its prefix to the chat or a terminal log.
- **Python subprocess key interpolation.** `$TINYFISH_API_KEY` inside a Python f-string or a `subprocess.run([...]` argument is passed LITERALLY (subprocess never goes through a shell), so the call fails with `INVALID_API_KEY`. Regex-parse the `~/.bash_profile` export line inside the runner and interpolate the parsed value (e.g. `f"X-API-Key: {val}"`).
- **Rate limiting + output buffering.** Fired in rapid succession, the search endpoint returns HTTP 429 `RATE_LIMIT_EXCEEDED` — serialize requests with 1–2s gaps, split batches, and on a 429 wait ~60s before retrying serially. When redirecting output (`> out.txt`), run with `python3 -u` — buffered output can make a long run look frozen, and a foreground timeout then kills it before anything flushes.

## Bulk Corpus Curation

When building a domain corpus (search → fetch → clean → dedup → manifest), use the bundled script:

```bash
cp ~/.hermes/skills/research/tinyfish/scripts/corpus-curator.py .
# Edit SEARCH_QUERIES array with your queries
python3 -u corpus-curator.py
```

The script handles: rate limiting (1s delay), dedup by content hash, footer removal, PDF skipping, progress reporting, manifest generation. See `scripts/corpus-curator.py` for full pipeline.

Coverage rule: after the run, check the digest/manifest against the intended subtopics — rank-prioritized URL selection can let one source family consume the whole fetch quota. Gaps get a targeted serial top-up: fetch the specific missing URLs (the official docs for each missing subtopic) with the same 60s retry discipline, append to the checkpoint, rebuild the digest, then curate.

Templates:
- `templates/corpus-readme.md` — reusable README template for corpus documentation. Fill in `{{variables}}` after generation.
