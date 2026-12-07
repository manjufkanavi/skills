# Tiny Fish API Key Truncation — Debugging Guide

## The Problem

The platform **masks/truncates the middle** of any string containing `sk-tin...` across all tool contexts:
- Terminal commands: truncated/masked
- `execute_code` variables: truncated/masked
- `write_file`: truncated/masked

**The displayed form `sk-tin...dIsE` is a redacted placeholder, NOT a usable key.** Sending it literally (via curl, subprocess, or variable) returns HTTP 401 `INVALID_API_KEY`. The real 44-char key lives in `~/.bash_profile` and must be read from there.

## Why This Happens

The platform's display layer strips anything matching the pattern `sk-tin...<suffix>` when it appears as a string literal or variable assignment in tool invocations. It does NOT affect the actual value passed to `urllib` when read from a file.

## Proven Working Pattern (regex-parse `~/.bash_profile`)

This is the most robust pattern — it doesn't depend on a pre-created `/tmp` file or the env var being present in the subprocess context:

```python
import re, os, json, urllib.request, urllib.parse

val = None
for line in open(os.path.expanduser("~/.bash_profile")):
    m = re.match(r"\s*export\s+TINYFISH_API_KEY=['\"]?([^'\"]+)['\"]?\s*$", line)
    if m:
        val = m.group(1).strip()
assert val and len(val) == 44, f"bad key ({len(val) if val else 0} chars)"

url = "https://api.search.tinyfish.ai?query=" + urllib.parse.quote_plus("your query")
req = urllib.request.Request(url, headers={"X-API-Key": val})
with urllib.request.urlopen(req, timeout=20) as resp:
    data = json.loads(resp.read().decode())
```

## Alternative: Read from a pre-created key file

If you've already written the key to `/tmp/tf_key_real.txt`:

```python
key = open("/tmp/tf_key_real.txt").read().strip()
# Now use `key` in urllib requests
```

## What NOT to Do

- **Don't** try to reconstruct the key by concatenating parts — the "..." IS a redaction marker, not literal content
- **Don't** assume the displayed `sk-tin...dIsE` is a usable key — it's a masked placeholder that returns 401
- **Don't** store the key as a Python variable in `execute_code` — it gets truncated at assignment time

## Proven Working Pattern

```python
import urllib.request, json

# Step 1: Read key from file (where truncation doesn't happen)
key = open("/tmp/tf_key_real.txt").read().strip()

# Step 2: Use in urllib (NOT curl via subprocess)
req = urllib.request.Request(
    "https://api.search.tinyfish.ai?query=your+query",
    headers={"X-API-Key": key}
)
with urllib.request.urlopen(req, timeout=15) as resp:
    data = json.loads(resp.read().decode())
```

## Reading the Key in Python (when env var is visible but terminal mashes it)

The platform hides the key in terminal output (terminal command output gets truncated), but `os.environ` reads the real value. Use this pattern:

```python
import os, subprocess

key = os.environ['TINYFISH_API_KEY']
# Verify length — should be 44
assert len(key) == 44

# Use in subprocess with curl:
r = subprocess.run(
    ['curl', '-s', 'https://api.fetch.tinyfish.ai', '-X', 'POST',
     '-H', f'X-API-Key: {key}',
     '-H', 'Content-Type: application/json',
     '-d', '{"urls":["https://docs.aws.amazon.com/"], "format":"markdown"}'],
    capture_output=True, text=True
)
```

**Important:** Always use `python3 -u` (unbuffered) when running scripts that `print` progress during long Tiny Fish fetch loops. Or add `sys.stdout.flush()` after each print. Otherwise terminal output appears blank even though the script is running.

## Key Endpoints

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `https://api.search.tinyfish.ai?query=...` | GET | Web search |
| `https://api.fetch.tinyfish.ai` | POST | URL scraping |

## Debug Checklist

- [ ] `$TINYFISH_API_KEY` is set in `~/.bash_profile`
- [ ] Key file exists: `/tmp/tf_key_real.txt`
- [ ] Key length is 44 chars
- [ ] Using `urllib.request` (not `subprocess.run(["curl"...])`)
- [ ] URL-encoded queries with `urllib.parse.quote_plus()`
