# Public exposure: one-off Cloudflare tunnel

Recipe for exposing the local dashboard at a zone hostname without touching the VM or Ansible (one-off per the user's request).

## Steps

1. Write `dashboard/cloudflared-config.yml`:

```yaml
ingress:
  - hostname: <subdomain>.<zone>.com
    service: http://127.0.0.1:<port>
  - service: http_status:404
```

The last rule is the catch-all — never route arbitrary hostnames to the local server.
2. Start the app server via `terminal(background=true)`. Persistent servers are NOT allowed via nohup/disown/setsid — the terminal tool rejects shell-level background wrappers.
3. Start the tunnel connector (`cloudflared`, needs to be on the machine):

```bash
cloudflared --config <config.yml> --credentials-file ~/.cloudflared/<tunnel-id>.json tunnel run <tunnel-id>
```

Flags (`--config`, `--credentials-file`, `--no-autoupdate`) go BEFORE the `tunnel` subcommand, not after the tunnel ID — otherwise cloudflared errors with "tunnel run accepts only one argument".
4. Wait ~10s for QUIC registration, then verify with a PUBLIC curl (e.g. `https://<hostname>/health` → 200). Local curl alone is not "live".

## Pitfalls

- macOS has NO GNU `timeout` (`timeout: command not found`) — use `perl -e 'alarm N; exec @ARGV' <cmd>` to time-limit a foreground command. `kill <pid>` works for cleanup.
- Shell-level background wrappers are rejected by the terminal tool ("Foreground command uses shell-level background wrappers") — `terminal(background=true)` is the only sanctioned path; it tracks the process (session_id, pid) and survives the tool call.
- `kill <pid>` does NOT stop a background process launched via `terminal(background=true)` if you kill the wrapper pid — kill the actual cloudflared/python pid (`ps aux | grep -i [c]loudflared`).
- If the whole zone returns 530 / error 1033 (Origin DNS error) — the edge is failing to reach the tunnel/origin. A local connector will NOT fix it; check the VM/zone state before debugging yours.
- The two tunnel credentials files in `~/.cloudflared/` are unlabeled locally; both connect fine — do not guess which one owns the hostname. A wrong credential doesn't route traffic (it either registers or fails loudly), but the public result will be unchanged.
- The `cfut_` token (env: `CLOUDFLARED_API_KEY`) is Cloudflare Tunnel-only — no zone/Access/DNS/Routes API access. The zone API token (`ck…`, needed for Access app creation / ingress config) is NOT present on this Mac — it lives on the VM/in OpenBao. Do not hunt for or read it locally unless the user explicitly asks.
