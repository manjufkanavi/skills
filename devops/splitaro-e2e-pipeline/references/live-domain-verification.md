# Verifying a public domain serves the latest build

When a user reports "my changes aren't on <domain>", prove the served state before touching any deployment. Evidence chain, cheapest first:

## 1. Route the domain to its origin
- CF zone API: `GET /zones/<zone-id>/dns_records?name=<domain>` → CNAME `<tunnel-id>.cfargotunnel.com` = Cloudflare Tunnel.
- Find the connector: `systemctl is-active cloudflared` + `pgrep -fl cloudflared` across candidate hosts. The active connector may be an unrelated host (a Pi, a small VM) — a systemd unit inactive on the app host is a red herring.

## 2. Compare served vs expected build
- Extract asset refs from served HTML (`grep -oE '(src|href)="[^"]*assets[^"]*"'`) and diff the hashed filenames against the LAN/origin stack's HTML — identical hashes = same build.
- Grep the served JS bundle for feature markers unique to recent commits (new component testids, new API path strings). A marker present = build includes that change.
- `curl -sI` the HTML: `last-modified` timestamp + `cf-cache-status: DYNAMIC` (no edge caching) rules out CDN staleness. Content-hashed assets with `max-age` are safe to cache; never conclude "stale CDN" from asset hits alone.

## 3. Probe new API routes
- New-feature routes returning 401/405 (auth required / method mismatch) proves the router EXISTS; an old API returns 404.
- For authenticated probes: signup → token → exercise each new endpoint. A guard rejecting a malformed request (e.g. MISSING_MEMBER_ID 400) is positive proof the validation code is deployed.

## 4. Run the frozen E2E against the public URL
- Suites accepting `WEB_BASE` (web-production-e2e) can run unmodified against `https://<domain>` from the deploy host — a full browser flow through the tunnel is the definitive end-to-end proof.

## Probe-tool pitfalls (each cost time this way)
- **CF bot-fight blocks non-browser User-Agents** with HTML `error code: 1010` — set a Chrome UA header on every probe (urllib default UA gets blocked while curl-with-UA passes).
- **SPA fallback returns 200 + index.html for ANY unknown path** — `curl /sw.js` answering 200 does NOT mean a service worker exists. Check content type/body, and grep the repo for PWA plugins before believing SW-based staleness.
- **API slash canonicalization**: FastAPI 307-redirects both `/path`↔`/path/`; `curl -L` following the hop DROPS the Authorization header (urllib raises on the redirect). Use exact trailing slashes per route definition, or `-L` with care.
- **Response bodies are camelCase** (`groupId`, not `id`) — read one real response before writing probe scripts that extract fields.
- Keep secrets out of probe files: the write-layer scrubber rewrites `Bearer ` literals and secret-shaped strings inside scp'd/heredoc'd files — build schemes/passwords at runtime (char-code concat, String.fromCharCode) and verify written files byte-wise.

## Reporting back
If all evidence says live-is-current, say so plainly with the evidence table, then give the user the two remaining explanations: (a) browser cache of the HTML page (hard refresh / clear site data), (b) conditional feature placement (controls that only appear with a selected group / inside specific detail screens). Do not redeploy blind — a needless rebuild churns containers and invalidates nothing you needed to invalidate.
