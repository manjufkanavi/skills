---
name: hermes-configuration
description: "Hermes configuration and troubleshooting — auxiliary providers, config paths, model routing, and common setup patterns."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
---

# Hermes Configuration

Common configuration patterns, troubleshooting steps, and setup procedures for Hermes Agent.

## Auxiliary Providers (Vision, Compression, Session Search)

Auxiliary tasks (vision, compression, session_search) use the `auto` provider by default. When `auto` can't find a backend, tasks fail silently.

### Symptoms

```
Error: No LLM provider configured for task=vision provider=auto.
```

### Fix

Explicitly configure the provider and model:

```bash
hermes config set auxiliary.vision.provider <provider_name>
hermes config set auxiliary.vision.model <model_name>
```

### Provider Options

| Provider | Requirement | Example |
|----------|-------------|---------|
| `omlx` (local) | Model running on 127.0.0.1:1234 | `Qwen3-VL-4B-Instruct-MLX-4bit` |
| `openrouter` | `OPENROUTER_API_KEY` in `.env` | `anthropic/claude-sonnet-4` |
| `google` | `GOOGLE_API_KEY` in `.env` | `gemini-2.0-flash` |

### Config Location

```yaml
# ~/.hermes/config.yaml
auxiliary:
  vision:
    provider: omlx
    model: Qwen3-VL-4B-Instruct-MLX-4bit
```

### Verification

```bash
grep -A3 auxiliary ~/.hermes/config.yaml
```

### After Changes

Config changes take effect on a new session:
- **CLI**: exit and relaunch
- **Gateway**: `/restart` or `/new`

## Config Quick Reference

| Command | Purpose |
|---------|---------|
| `hermes config show` | Display current config |
| `hermes config edit` | Open config.yaml in $EDITOR |
| `hermes config set KEY VAL` | Set a config value |
| `hermes config path` | Print config.yaml path |
| `hermes auth list` | List stored credentials |
| `hermes doctor` | Check dependencies and config |

## Common Config Paths

| Setting | Config Key |
|---------|-----------|
| Model | `model.default`, `model.provider` |
| Vision provider | `auxiliary.vision.provider` |
| Vision model | `auxiliary.vision.model` |
| Compression enabled | `compression.enabled` |
| Compression threshold | `compression.threshold` |
| STT enabled | `stt.enabled` |
| TTS provider | `tts.provider` |

## Troubleshooting

### Vision fails after model change

The auxiliary config may still point to an old model. Update both provider and model:

```bash
hermes config set auxiliary.vision.provider <new_provider>
hermes config set auxiliary.vision.model <new_model>
```

### Auxiliary tasks fail silently

Check if `auto` can find a backend. Set `auxiliary.vision.provider` explicitly (see above).

### Config changes not taking effect

- Tools/skills: `/reset` starts a new session
- Config changes: gateway `/restart`, CLI exit and relaunch
- MCP servers: `/reload-mcp`

## Telegram Bot Configuration

### Token validation
Always validate Telegram bot tokens before use:

```bash
# Test token validity
curl -s "https://api.telegram.org/bot<YOUR_TOKEN>/getMe"
```

A valid response returns `{"ok":true,"result":{...}}`. Invalid tokens return `{"ok":false,"error_code":404,"description":"Not Found"}`.

### Common configuration issues
1. **Token truncated in logs**: Always test token validity with `getMe` before using it
2. **Environment variable conflicts**: Check `echo $TELEGRAM_BOT_TOKEN` vs config file
3. **Token expication**: Bot tokens can be revoked by re-creating the bot in @BotFather

### Security best practices
1. **Never expose tokens in logs**: Never echo full tokens in terminal output
2. **Use environment variables**: Store tokens in `~/.bash_profile` or `.env`
3. **Restrict file permissions**: Config files should be `600` (owner only)
4. **Validate before use**: Always test token validity with Telegram API before using it
5. **Regularly rotate**: If in doubt, revoke and re-create the token in @BotFather

### Token placement in config
Telegram bot token can be placed in:
- `~/.nanobot/config.json` under `channels.telegram.token`
- Environment variable `TELEGRAM_BOT_TOKEN` (higher precedence)
- Command line argument (least secure, avoid)

## Local Model Server Management

When running local model servers (e.g., Splash, LM Studio), avoid reloading models when an instance is already active.

### Reuse existing instance
If a model server is already running on a port, configure clients to use that existing instance instead of starting a new one.

**Pattern:**
```yaml
providers:
  local:
    apiBase: "http://127.0.0.1:1234/v1"  # Existing instance
    apiKey: "***"          # Not required for localhost
```

### Memory constraint handling
When a model doesn't fit under the dynamic memory ceiling:
- **Close other apps** to free RAM
- **Raise memory_guard_tier** (safe → balanced → aggressive)
- **Use a smaller model** (e.g., 7B instead of 35B)

### Common issue: "Model X does not fit under dynamic memory ceiling"
This means the local server has insufficient RAM. Solutions:
1. Check what's using memory: `ps aux | sort -k3 -nr | head -10`
2. Close unnecessary applications
3. Use a smaller model that fits within available memory

## Environment Variable Pitfalls

Hermes may truncate or stale environment variables, causing silent failures when configuring services like Telegram bots.

### Critical pitfall: Hermes truncates tokens in commands
When you pass a token directly in a terminal command, Hermes may truncate it before execution (e.g., `9013796214:***` becomes `9013796214:***`). This is a security feature that prevents tokens from being exposed in logs.

**The fix**: Never pass tokens directly in terminal commands. Instead, use Python to read the token from a file or prompt, then update the config files programmatically.

```python
from hermes_tools import terminal
import json

# Store token securely (never in command line)
token = "9013796214:***"  # Get from user prompt, not command

# Update config files programmatically
config_path = '/Users/manjunathkanavi/.nanobot/config.json'
with open(config_path, 'r') as f:
    config = json.load(f)
config['channels']['telegram']['token'] = '9013796214:***'
with open(config_path, 'w') as f:
    json.dump(config, f, indent=2)
```

### Check for truncation
```bash
# Compare config file vs environment variable
echo $TELEGRAM_BOT_TOKEN
cat ~/.nanobot/config.json | grep -A5 "telegram.*token"

# If they differ, the environment variable is stale or truncated
```

### Update environment variables properly
When updating tokens in shell config files, use Python file operations instead of sed/terminal commands:

```python
# Update bash_profile with new token
bash_profile_path = '/Users/manjunathkanavi/.bash_profile'
with open(bash_profile_path, 'r') as f:
    content = f.read()
content = content.replace('OLD_TR', '9013796214:***')
with open(bash_profile_path, 'w') as f:
    f.write(content)
```

**Why this matters**: Environment variables override config files. If you update only the config file but an old or truncated token remains in the environment variable, services will fail to start with authentication errors. Hermes may also truncate tokens in terminal commands, so always use Python file operations for sensitive credentials.

## Local Model Server Configuration

When running local inference servers (Splash, Ollama, LM Studio), configure clients to reuse existing instances rather than loading models.

### Reuse existing instance
If a model server is already running on a port, configure clients to use that existing instance:

```yaml
providers:
  local:
    apiBase: "http://127.0.0.1:8000/v1"  # Existing instance on port 8000
    apiKey: "none"                        # Not required for localhost
```

### Don't reload models
When a model server is already running, **never** configure the client to start a new instance. This causes:
- Memory exhaustion (multiple copies of the same model)
- Port conflicts
- GPU RAM exhaustion

### Common issue: "Model X does not fit under dynamic memory ceiling"
This means the local server has insufficient RAM. Solutions:
1. Check what's using memory: `ps aux | sort -k3 -nr | head -10`
2. Close unnecessary applications
3. Use a smaller model that fits within available memory

## Telegram Bot Configuration

### Token validation
Always validate Telegram bot tokens before use:

```bash
# Test token validity
curl -s "https://api.telegram.org/bot<YOUR_TOKEN>/getMe"
```

A valid response returns `{"ok":true,"result":{...}}`. Invalid tokens return `{"ok":false,"error_code":404,"description":"Not Found"}`.

### Common configuration issues
1. **Token truncated in logs**: Always test token validity with `getMe` before using it
2. **Environment variable conflicts**: Check `echo $TELEGRAM_BOT_TOKEN` vs config file
3. **Token expication**: Bot tokens can be revoked by re-creating the bot in @BotFather

### Security best practices
1. **Never expose tokens in logs**: Never echo full tokens in terminal output
2. **Use environment variables**: Store tokens in `~/.bash_profile` or `.env`
3. **Restrict file permissions**: Config files should be `600` (owner only)
4. **Validate before use**: Always test token validity with Telegram API before using it
5. **Regularly rotate**: If in doubt, revoke and re-create the token in @BotFather

### Token placement in config
Telegram bot token can be placed in:
- `~/.nanobot/config.json` under `channels.telegram.token`
- Environment variable `TELEGRAM_BOT_TOKEN` (higher precedence)
- Command line argument (least secure, avoid)