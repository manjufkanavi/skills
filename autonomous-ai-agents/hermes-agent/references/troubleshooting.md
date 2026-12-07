# Troubleshooting

### Voice not working
1. Check `stt.enabled: true` in config.yaml
2. Verify provider: `python -c "import pm; pm.sync_venv(['stt-whisper'], explicit=True)"` or set API key
3. In gateway: `/restart`. In CLI: exit and relaunch.

### Tool not available
1. `hermes tools` — check if toolset is enabled for your platform
2. Some tools need env vars (check `.env`)
3. `/reset` after enabling tools

### Model/provider issues
1. `hermes doctor` — check config and dependencies
2. `hermes auth` — re-authenticate OAuth providers (or `hermes auth add <provider>`)
3. Check `.env` has the right API key
4. **Copilot 403**: `gh auth login` tokens do NOT work for Copilot API. You must use the Copilot-specific OAuth device code flow via `hermes model` → GitHub Copilot.

### Delegation children fail instantly (all 0.2s, "HTTP 404: model ... not found")
Every `delegate_task` child dies before its first tool call with `HTTP 404: model <name> not found` and `Model '<name>' isn't available on <provider>`. Root cause: the `delegation.model` in config.yaml names a model the provider doesn't serve. Do NOT retry — every child will fail the same way:
1. `hermes config get delegation` — check the model/provider.
2. List what the provider serves: `curl <base_url>/v1/models` (OpenAI-compatible) and confirm the model ID is present.
3. `hermes config set delegation.model <served-model-id>` then relaunch the fan-out.
Note: `delegation.model` is inherited by `orchestrator` children too; the main agent's own model is unchanged.

### Changes not taking effect
- **Tools/skills:** `/reset` starts a new session with updated toolset
- **Config changes:** In gateway: `/restart`. In CLI: exit and relaunch.
- **Code changes:** Restart the CLI or gateway process

### web_extract shows a stale page (result caching)
`web_search`/`web_extract` cache results for 20 minutes (PR #94618) — a
repeat fetch of the same URL within the TTL is served from cache, which
can look like "my website changes aren't showing up."

Automatic carveouts (always fetched live, never cached):
- localhost / 127.0.0.1 / `*.local` / `*.localhost` / single-label LAN
  hostnames / private + link-local IP ranges (dev servers, hot-reload
  builds, chat-GUI artifact previews)
- URLs matched by `security.website_blocklist`
- failed responses and keyless-rescue-served responses

Developing a site tested over the PUBLIC internet (Vercel/Netlify
preview, ngrok/cloudflared tunnel, staging domain)? Public DNS isn't
auto-carved-out — list the host in config.yaml:

```yaml
web:
  cache_exempt_hosts:      # always fetched live; effective immediately
    - mysite.vercel.app
    - "*.ngrok-free.app"
    - mysite.dev           # suffix match: also covers preview.mysite.dev
```

Blunt instruments: `web.cache_ttl_minutes: 1` (min) or
`web.cache_enabled: false` disables both caches entirely.

### Skills not showing
1. `hermes skills list` — verify installed
2. `hermes skills config` — check platform enablement
3. Load explicitly: `hermes -s name` (or the skill's own `/<name>` slash command)

### Gateway issues
Check logs first:
```bash
grep -i "failed to send\|error" ~/.hermes/logs/gateway.log | tail -20
```

Common gateway problems:
- **Gateway dies on SSH logout**: Enable linger: `sudo loginctl enable-linger $USER`
- **Gateway dies on WSL2 close**: WSL2 requires `systemd=true` in `/etc/wsl.conf` for systemd services to work. Without it, gateway falls back to `nohup` (dies when session closes).
- **Gateway crash loop**: Reset the failed state: `systemctl --user reset-failed hermes-gateway`

### Platform-specific issues
- **Discord bot silent**: Must enable **Message Content Intent** in Bot → Privileged Gateway Intents.
- **Slack bot only works in DMs**: Must subscribe to `message.channels` event. Without it, the bot ignores public channels.
- **Windows-specific issues** (`Alt+Enter` newline, WinError 10106, UTF-8 BOM config, line endings): see `references/windows-quirks.md`.

### Auxiliary models not working
If `auxiliary` tasks (vision, compression, session_search) fail silently, the `auto` provider can't find a backend. Either set `OPENROUTER_API_KEY` or `GOOGLE_API_KEY`, or explicitly configure each auxiliary task's provider:
```bash
hermes config set auxiliary.vision.provider <your_provider>
hermes config set auxiliary.vision.model <model_name>
```

### "Reset permissions" / auto-approving everything
See `references/security-privacy.md` — wipe the "Always allow" stores, don't touch yolo mode.

### Model repetition loops (local inference)

When a local model keeps generating degenerate repetition ("Response dominated by repeated text" events in gateway.log), the root cause is usually mismatched sampling parameters.

**Diagnostic workflow:**

1. **Confirm the loop signature:**
   ```bash
   grep -i 'repeated text\|repetition\|loop' ~/.hermes/logs/gateway.log | tail -20
   ```
   Look for: `🔁 Response dominated by repeated text — stopping the stream mid-loop.`

2. **Check the inference server's actual sampling parameters:**
   ```bash
   ps aux | grep <server_name>  # e.g., splash, ollama, vllm
   ```
   Or inspect the launchd plist / systemd service file for `--sampling-default` flags.

3. **Compare against the model card's official recommendations:**
   - Check HuggingFace model card or official docs for recommended temperature, top_p, top_k, min_p, presence_penalty, repetition_penalty.
   - **Pitfall:** Inference server defaults may differ from model card recommendations. Always check the actual running params rather than assuming defaults.

4. **Check Hermes tool_loop_guardrails:**
   ```bash
   hermes config get tool_loop_guardrails
   ```
   If `warnings_enabled: false` and `hard_stop_enabled: false`, the guard is disabled.

**Common causes:**

- **Temperature too low** (below model card recommendation) → deterministic sampling gets stuck in repetition loops. Official recommendation is usually 0.7–1.0 depending on mode.
- **min_p non-zero** when model card says 0.0 → truncates distribution tail, can increase loop risk.
- **thinking-token-budget too low** → model rushes through reasoning and produces degenerate output. Model cards often recommend 32K–64K for agentic tasks.
- **presence_penalty=0** in non-thinking mode when model card recommends >0 → presence penalty helps suppress endless repetition.

**Fix:**

1. Update inference server sampling params to match model card recommendations.
2. Enable Hermes tool_loop_guardrails:
   ```bash
   hermes config set tool_loop_guardrails.warnings_enabled true
   hermes config set tool_loop_guardrails.hard_stop_enabled true
   ```
3. Restart the inference server.
4. Restart Hermes gateway (`/restart` or `/new`).

**Pitfall:** `context_length` in Hermes config must match what the inference server actually supports. A mismatch (e.g., Hermes says 1M but server supports 262K) can cause the server to accept requests it can't handle well, leading to degenerate output.
