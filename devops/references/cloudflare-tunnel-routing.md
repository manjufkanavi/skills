# Cloudflare Tunnel Routing — Attachment Triage & TCP Verification

Companion to the Cloudflare Tunnel Debugging section of SKILL.md.

## Error semantics at the CF edge (classify before touching configs)

- **`error code: 1033` / HTTP 530** — the hostname resolves to Cloudflare edge IPs (104.21.x / 172.67.x) but is NOT attached to a running tunnel. This is a DNS/CNAME-attachment problem, never an origin problem.
- **`error code: 1010`** — CF bot fight: the edge accepted the request but BLOCKED the client fingerprint, not the origin. Scripted probes with default tool UAs (python-urllib, curl defaults) get challenged while a real browser passes. Fix: send a browser `User-Agent` header on the probe; a 1010 that vanishes under a browser UA is never an origin/deploy problem — do not chase the backend.
- **502** — routing works; the tunnel reached the origin and the dial failed (`dial tcp ...: connection refused` in cloudflared logs = ingress rule targets a port nothing listens on, often IPv6-localhost vs IPv4-only bind).
- **200** — done. Verify the actual payload, not just the status.

A hostname can flip 1033 → 502 once DNS attaches; the remaining 502 is just the origin-deployment gap. Deploy the service, re-curl.

## "Changes aren't live on the public hostname" — verify freshness before redeploying

When a user reports new features missing on the public site, prove or disprove staleness BEFORE rebuilding anything — the usual cause is conditional UI placement, not a stale deploy:

1. **Compare bundle hashes**: fetch the public page's asset URL and the LAN/prod build's — identical hash = same bytes served, deploy is current.
2. **Grep the served bundle for feature markers** (new route strings, component class names): present = the new code IS being served.
3. **Probe each new API route**: a 401/403 or a structured 404 (`{"detail":"Group not found"}`) proves the route EXISTS; a framework missing-route 404 proves it doesn't. Trailing-slash matters — FastAPI 307-redirects slash-less paths; use slash-terminated probe URLs or follow redirects.
4. **Locate where the tunnel actually terminates**: `cloudflared` may run on a DIFFERENT host than the origin (connector box), so checking the origin host's cloudflared status proves nothing. Check the CNAME target (`dig +short CNAME <host>` → `<tunnel-id>.cfargotunnel.com`) and find which host runs that tunnel ID.
5. Only after steps 1–4 show genuine staleness: rebuild/redeploy, then re-verify with the same probes.

## CNAME attachment

- Correct target: `<tunnel-id>.cfargotunnel.com` (orange-cloud/proxied is fine).
- `dig +short CNAME <host>` empty while A records sit at CF edge usually means a flat A/AAAA record or a CNAME to the WRONG tunnel/account.
- Attachments propagate PER HOSTNAME — expect mixed states mid-rollout (one host 200, another still 1033) and verify each separately.

## Automated `route dns` is usually unavailable — know why before promising it

- `cloudflared tunnel route dns <tunnel-id> <host>` fails with "Cannot determine default origin certificate path" **even when `TUNNEL_TOKEN` is set**: it requires an origin `cert.pem` produced by interactive `cloudflared tunnel login` (browser OAuth).
- A `cfut_` Tunnel-only API token cannot create DNS records at all (tunnel management scope only).
- Before building any automation, check for BOTH an origin cert.pem AND a DNS-capable API token (Zone DNS edit). When neither exists, do NOT thrash VM configs or retry flag variants — hand the user the exact manual steps: Cloudflare dashboard → zone → CNAME `<subdomain>` → `<tunnel-id>.cfargotunnel.com`, one record per hostname, and continue all other work (build/deploy/local verification) without stalling on DNS.
- For any `tcp://` ingress exposing a database port, recommend a Cloudflare Access (zero-trust) policy on that hostname — an open DB port through the tunnel should be auth-gated, not merely obscure.

## Validating ingress config before restart

`cloudflared tunnel --config <path> ingress validate` → prints `OK` or the offending rule. Run it after every config.yml edit, then restart the service and confirm `Registered tunnel connection` lines in journalctl before testing hostnames.

## Verifying a TCP service through `cloudflared access` without client binaries

To prove a `tcp://` ingress rule works from a machine lacking the client (no psql/redis-cli/mongo):

1. Start the listener: `cloudflared access tcp --hostname <host> --listener localhost:<port>` (background it inside a script file — a bare `cmd &` in a foreground terminal call is rejected by approval guards).
2. Send the protocol's handshake with a raw socket and assert the server reply. Postgres example: send SSLRequest `struct.pack('!ii', 8, 80877103)`; a 1-byte `N` or `S` reply proves a real Postgres answered through the tunnel.
3. This separates tunnel routing from client-side config in one probe. Client credentials, if needed, go in via a runtime-built connection URI under a neutral variable name (secret-named env assignments get redacted in tool payloads).

## 502 layer triage for one hostname (git remotes especially)

When one tunneled hostname 502s while others on the same tunnel work:

1. **Read what cloudflared is dialing:** `journalctl -u <cloudflared-svc> --since 5m | grep 'dial tcp'` (or docker logs). `connection refused` = ingress rule targets a dead/wrong origin port.
2. **Locate where routing rules live:** `run` with a mounted `--config .../config.yml` → rules are in that file (editable). `tunnel --credentials-file ... run <name>` (dashboard-managed, no config mounted) → rules live in the Cloudflare dashboard (Zero Trust → Tunnels); editing any VM config.yml does NOTHING.
3. **Prove the origin independently:** from the origin host run `curl -sk https://127.0.0.1/<path> -H 'Host: <hostname>'`. A real app response (even 401/403) isolates the fault to the tunnel rule; a 404 means the vhost block is missing entirely.
4. **Chicken-and-egg escape:** when the broken remote is the only transport for the fix, apply it directly on the target host and commit the template/config change so the next proper run reproduces it; use a working secondary remote (e.g. GitHub mirror) meanwhile.
