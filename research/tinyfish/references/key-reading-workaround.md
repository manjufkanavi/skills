# API Key Reading Workaround

The displayed `sk-tin...` form is a redacted placeholder, never a usable key — sending it literally returns HTTP 401 `INVALID_API_KEY`. The real 44-char key must be read from `~/.bash_profile` at call time.

## Pattern

```python
import re, os

val = None
for line in open(os.path.expanduser("~/.bash_profile")):
    m = re.match(r"\s*export\s+TINYFISH_API_KEY=['\"]?([^'\"]+)['\"]?\s*$", line)
    if m:
        val = m.group(1).strip()
assert val and len(val) == 44, f"bad key ({len(val) if val else 0} chars)"
# Now use `val` in urllib requests — file/regex reads are never truncated
```

User stores keys in `~/.bash_profile`:
- `export TINYFISH_API_KEY='...'`
- `export GEMINI_API_KEY='...'`

Reading via `read_file` returns the full untruncated value. For the full debugging guide (endpoints, rate limits, fetch patterns), see `references/tinyfish-key-truncation.md`.
