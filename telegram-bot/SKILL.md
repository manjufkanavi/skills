---
name: telegram-bot
description: Telegram Bot development and management — polling getUpdates, webhooks, security monitoring, and integration patterns.
---

# telegram-bot

Telegram Bot development and management — building bots, polling getUpdates, webhooks, security monitoring, and integration patterns.

## When to use
- Building a new Telegram bot or adding functionality to an existing one
- Polling `getUpdates` (long-polling) or configuring webhooks
- Monitoring bot for unauthorized users, spam, or abuse
- Integrating a bot with an external service (database, API, chat platform)
- Debugging bot API issues (409 conflicts, rate limits, stuck offsets)

## Core concepts

### Token validation before deployment
Always validate the Telegram bot token works before deploying the bot:
```bash
curl -s "https://api.telegram.org/bot<TOKEN>/getMe"
```
Expected response: `{"ok":true,"result":{"id":...,"is_bot":true,...}}`

A **404** specifically means the **bot ID isn't registered** (bot deleted, revoked, or the @BotFather creation never completed) — it does NOT mean the token is malformed. A **401 Unauthorized** means the token is wrong/expired. Before editing any config, first confirm the bot exists: `curl -s https://api.telegram.org/bot<TOKEN>/getMe`. A `404` here is a Telegram-side fact no local file edit can fix; recreate the bot via @BotFather.

Valid token shape: `8-10 digits:35 alnum characters (plus - and _)`, i.e. 43-45 chars total. If the secret part after the colon is short (a few chars), the token you hold is truncated or was pasted wrong.

### Configuration precedence (critical)
Environment variables **override** config files. When updating a bot token, you must update BOTH:
1. The config file (`~/.nanobot/config.json` or equivalent)
2. Shell environment (`~/.bash_profile`, `~/.zshrc`, etc.)
3. Launch agent plist (macOS: `~/Library/LaunchAgents/com.nanobot.gateway.plist`)

**Why this matters**: If you update only the config file but an old token remains in `TELEGRAM_BOT_TOKEN` environment variable, the bot will silently fail to start with "Telegram bot token was rejected by the server" errors.

**Diagnostic pattern**:
```bash
# Check what token the running process actually sees
echo $TELEGRAM_BOT_TOKEN

# Check all places where tokens might be set
env | grep TELEGRAM_BOT_TOKEN
grep -r "TELEGRAM_BOT_TOKEN" ~/.bashrc ~/.zshrc ~/.bash_profile ~/.zprofile 2>/dev/null
```

### Two modes of receiving updates
1. **Long-polling (`getUpdates`)** — The bot polls `https://api.telegram.org/bot<TOKEN>/getUpdates`. Simple, no server needed. Only ONE instance can poll per bot token (409 Conflict on overlap).
2. **Webhook** — Telegram sends POST to your URL when new updates arrive. Requires a public HTTPS endpoint. Can coexist with other bots but not multiple long-pollers.

### Critical pitfall: `getUpdates` conflict
Two long-polling sessions on the same bot token will conflict. The Telegram API returns HTTP 409 with "Conflict: terminated by other getUpdates request". Resolution:
- **The Hermes gateway ITSELF is often the conflicting process** — it holds an active `getUpdates` session on the same bot token configured in `~/.hermes/.env` (`TELEGRAM_BOT_TOKEN`). Don't assume old scripts are the culprit if 409s persist after killing all monitoring processes.
- **Check the gateway logs** first: `grep "inbound message.*platform=telegram" ~/.hermes/logs/gateway.log | wc -l`. If > 0, the Hermes gateway is actively receiving messages and owns the poll session.
- **The Hermes gateway already enforces `TELEGRAM_ALLOWED_USERS`** (set in `.env`) and logs unauthorized attempts: `grep "Unauthorized user" ~/.hermes/logs/gateway.log`. A separate monitor is often redundant.
- Use only one long-polling process per bot token
- Switch to webhook mode if multiple consumers are needed
- Use a separate bot token for each independent service
- Poll with short `limit=1` and infrequent intervals to reduce overlap window

### Offset management
- `getUpdates` uses an `offset` parameter to resume from where you left off
- On success, the response includes a new `offset` — use `offset + 1` for next poll
- On 409 Conflict, reset to `offset=0` and process from scratch
- Always track seen `update_id`s to avoid duplicates after conflict resets

### Supported update types
The monitor script handles: `message`, `edited_message`, `channel_post`, `edited_channel_post`, `callback_query`, `inline_query`, `chosen_inline_result`, `shipping_query`, `pre_checkout_query`.

### Token rotation checklist
When rotating or updating a Telegram bot token:

1. **Validate the new token** before updating any files:
   ```bash
   curl -s "https://api.telegram.org/bot<NEW_TOKEN>/getMe"
   ```

2. **Update ALL three locations** (config, environment, launch agent):
   - Config file: `nanobot config set channels.telegram.token <NEW_TOKEN>`
   - Environment: `export TELEGRAM_BOT_TOKEN=<NEW_TOKEN>`
   - Launch agent (macOS): update plist in `~/Library/LaunchAgents/`

3. **Restart the gateway** (not just reload):
   ```bash
   nanobot gateway restart
   ```

4. **Verify token is accepted**:
   ```bash
   tail -30 ~/.nanobot/logs/gateway.log
   # Look for: "Telegram bot token was rejected by the server"
   ```

### Common errors and fixes

**"Telegram bot token was rejected by the server"**
- **Validate before anything else**: `curl -s https://api.telegram.org/bot<TOKEN>/getMe`. Read the error code before touching config:
  - `404` → the **bot ID doesn't exist** (deleted, revoked, or never finished @BotFather creation). No local file edit can fix this; recreate the bot.
  - `401` → the **token itself is wrong/expired** (bad secret, wrong bot).
  - `ok:true` → token is good; the rejection is elsewhere (stale process, wrong env, or the gateway not restarted).
- **Update ALL sources** so no stale copy lingers: config file, environment variable, and launch agent plist must all hold the same token, then restart (not reload) the gateway.

**"Context window exceeded"**
- Reduce `maxTokens` in the model preset (e.g., 4000 instead of 8000)
- Reduce `contextWindowTokens` (e.g., 80000 instead of 120000)

### Security monitors
The security monitor was obsoleted by the Hermes gateway's own gating. Use `nanobot` for Telegram now.

### Accessing @Userinfobot
@Userinfobot is a built-in Telegram bot that returns user details when messaged. To query it programmatically, send a message to @Userinfobot with the user's ID or username. This is a workaround since the Bot API has no direct "get user info" endpoint.

## Common patterns
- **Security monitor**: Poll getUpdates, filter by allowed user IDs, alert on unauthorized senders
- **Webhook handler**: HTTPS endpoint that receives POST updates, processes and acknowledges
- **Multi-bot architecture**: Separate bot token per service to avoid polling conflicts

## Common patterns
- **Security monitor**: Poll getUpdates, filter by allowed user IDs, alert on unauthorized senders
- **Webhook handler**: HTTPS endpoint that receives POST updates, processes and acknowledges
- **Multi-bot architecture**: Separate bot token per service to avoid polling conflicts

### Nano bot configuration

Nano bot uses a separate config at `~/.nanobot/config.json` with its own Telegram channel setup. Key patterns:

**Install service automatically:**
```bash
~/.nanobot/venv/bin/nanobot gateway install-service
```
This creates a LaunchAgent at `~/Library/LaunchAgents/ai.nanobot.gateway.plist` with `RunAtLoad` and `KeepAlive` set to true.

**Reuse existing local model instance:**
If a local model server (e.g., Splash) is already running, configure nano bot to use it instead of loading a new model:
```json
{
  "providers": {
    "local": {
      "apiBase": "http://127.0.0.1:8000/v1",
      "apiKey": "none"
    }
  }
}
```

**Memory constraint handling:**
When a model doesn't fit under the dynamic memory ceiling, nano bot suggests:
- Close other apps to free RAM
- Raise `memory_guard_tier` (safe → balanced → aggressive)
- Use a smaller model

**Restart after config changes:**
```bash
~/.nanobot/venv/bin/nanobot gateway restart
```

**Token configuration:** a token lives in three places that must all match after any change — config file, shell env var, and launch agent plist. See "Configuration precedence" above; a stale token in any one of them reproduces "token was rejected by the server" even when the other two are correct. Diagnose with `echo $TELEGRAM_BOT_TOKEN` and `grep -r "TELEGRAM_BOT_TOKEN" ~/.bash_profile ~/.zshrc 2>/dev/null`.

### Resources
- `references/getUpdates-conflict.md` — Detailed 409 conflict handling and recovery recipes
- `references/getUpdates-conflict-hermes-case-study.md` — Session case study: the Hermes gateway itself as the conflicting process, diagnostic patterns, and lessons learned
- `scripts/telegram_monitor.py` — Removed (could not run due to Hermes gateway 409 conflict; see case study for alternatives)
