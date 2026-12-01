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

**⚠️ KEY TRUNCATION WARNING:** The API key displayed as `sk-tin...dIsE` is **not the full key** — the platform truncates strings containing `sk-tin...` across all tool contexts. 

The full key is stored in the user's environment variable `$TINYFISH_API_KEY`. The short display key (`sk-tin...dIsE`, 44 chars) works for API calls but you cannot read/verify it through tools.

For the full troubleshooting guide, see `references/tinyfish-key-truncation.md`.

## Search

Search the web and get structured results with snippets:

```bash
curl -s "https://api.search.tinyfish.ai?query=your+search+query" \
  -H "X-API-Key: $TINYFISH_API_KEY"
```

Alternatively, for testing with the known-working short key:
```bash
curl -s "https://api.search.tinyfish.ai?query=test" \
  -H "X-API-Key: sk-tin...dIsE"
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

Alternatively, for testing:
```bash
curl -s -X POST https://api.fetch.tinyfish.ai \
  -H "X-API-Key: sk-tin...dIsE" \
  -H "Content-Type: application/json" \
  -d '{"urls": ["https://news.ycombinator.com"], "format": "markdown"}'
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

- **API key truncation:** The platform strips the middle of any key containing `sk-tin...`. Use `$TINYFISH_API_KEY` from the environment. See `references/tinyfish-key-truncation.md` for the full truncation workaround guide.
- **`TINYFISH_API_KEY` is only in the shell/terminal context.** Inside `execute_code` the variable is empty and every call returns HTTP 401 — write the runner to a file and invoke it via `terminal()`. Serialize requests (1s gaps); on HTTP 403 wait ~60s. Never echo the key or its prefix to the chat or a terminal log.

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
