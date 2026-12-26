# FastAPI Trailing-Slash Redirect Behind a Reverse Proxy

**Class:** SPA frontend (axios/fetch) → nginx reverse proxy → FastAPI backend, all in docker compose.

## Symptom

Frontend service calls to collection endpoints (`/friends`, `/groups`, `/expenses`, `/settlements`) return EMPTY responses or CORS console errors through the proxy, while the SAME calls with a trailing slash (`/friends/`) work — and direct calls to the backend port (bypassing the proxy) also work. Browser devtools show a 307 whose `Location` points at the wrong host/port.

## Mechanism

FastAPI routes declared as `@router.get("/")` under a prefix make the CANONICAL path the one WITH the trailing slash. A request without it triggers FastAPI's automatic `redirect_slashes` 307. The `Location` header is built from the request's `Host` header. Behind nginx with `proxy_set_header Host $host;`, `$host` carries NO port, so the redirect becomes `http://localhost/api/friends/` — the published port (e.g. 3000) is lost. The browser follows the redirect to the wrong origin: empty response, CORS error, or silent failure. curl with `-L` may even "work" by landing on a different vhost, masking the bug.

## Diagnosis

```bash
# Compare with and without trailing slash THROUGH the proxy:
curl -sv http://localhost:<proxy-port>/api/<collection> 2>&1 | grep -iE 'HTTP/|location'
curl -s  http://localhost:<proxy-port>/api/<collection>/ -H "Authorization: Bearer $TOKEN"
```

If the no-slash call returns `307` with a `Location:` missing the port → this is the bug.

## Fix (pick one, prefer the first)

1. **Client-side canonical paths** — make every frontend service call the exact canonical URL including the trailing slash (`api.get('/friends/')`). Zero infra change, survives any proxy config. Apply to ALL collection endpoints in the service layer, not just the one that errored.
2. **Proxy-side Host preservation** — `proxy_set_header Host $host:$server_port;` in the nginx location block so redirects keep the port.
3. **Disable the redirect** — `FastAPI(redirect_slashes=False)` makes non-canonical paths 404 instead of redirecting (forces clients to be correct, but breaks any caller relying on the redirect).

## Related pitfall

After fixing frontend service code, the fix only lands after REBUILDING the web image (`docker compose build web && docker compose up -d web`) — a plain restart serves the stale bundle.
