# RSS scraping without keys

Use real, key-less public RSS feeds for the data layer of a monitoring prototype — no paid scraping services.

## Which feeds to use

Pick feeds that actually return HTTP 200 from the host. Known-good right now (Dec 2026):
- The Hindu national: `https://www.thehindu.com/news/national/feeder/default.rss` (200)
- BBC technology: `https://feeds.bbci.co.uk/news/technology/rss.xml` (200)
- NPR: `https://feeds.npr.org/1001/rss.xml` (200)

Google News RSS rate-limits (HTTP 429) — do not depend on it. Test every feed with `curl -o /dev/null -w "%{http_code}"` before wiring it in; a feed that returns 429/403 mid-session is a non-starter.

## Classification

1. Fetch with a descriptive `User-Agent`, dedupe by `source_url` (never append duplicate incident rows).
2. Filter with word-boundary regex (`\b` + `re.escape(keyword)` + `(?:s|ed|ing|er)?\b`) — plain `in` substring matching over-fires ("kill" inside "killed", "ban" inside "banned").
3. Score three axes 0-5 each (likelihood / impact / legal exposure) → severity bands: 13-15 P0, 9-12 P1, 5-8 P2, else P3. Keep this aligned with the skill's severity rubric so the same incident scores the same everywhere.
4. Only keep items matching critical/regulatory/safety/Rapido-related keywords — else mark them out (do not fill the board with pure noise).
5. Confidence: base 0.5, +0.2 if recent (<72h), +0.2 if Rapido-related, clamp at 0.95.

## Merge semantics

- Scraped rows refresh in place by `source_url` (title/text/severity/scores/category/confidence/timestamp updated, **verification state preserved** — human verification must never be silently reset).
- New URLs are appended. Sample seed rows (different source_urls) are never overwritten.
- Id is a stable hash of the source_url, not a volatile timestamp.

## What this is NOT

- This is public news, not verified incidents. The dashboard must label scraped rows "not yet verified". CSD verification remains a human gate; never call scraped rows confirmed/approved.
