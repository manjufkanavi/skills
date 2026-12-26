# Runtime-Version Compatibility Fencing

When the production runtime targets an OLDER language/interpreter version than the
dev/test host, stdlib APIs added after that pin **pass unit tests green on the host**
but crash with `AttributeError`/`SyntaxError` inside the real container. The suite
cannot see the defect — you must fence it at the SOURCE level.

## Why unit tests miss it

- Host venv runs e.g. Python 3.14; the Docker image pins `python:3.11-slim`.
- A call like `Path(root).walk()` is valid on 3.12+ and raises `AttributeError` on 3.11.
- pytest on the host imports the newer stdlib, so the test passes. Only the deployed
  image (older interpreter) fails — typically discovered in live E2E, not in CI unit runs.
- Same class of bug: any stdlib/API introduced after the pinned version (match statements,
  `datetime.UTC`, `typing.Self`, walrus-in-comprehension edge cases, etc.).

## The rule

1. **Know the floor.** Read the interpreter/runtime version the DEPLOYMENT pins
   (`Dockerfile` `FROM python:X.Y`, `pyproject.toml` `requires-python`, CI matrix).
   That is the compatibility floor every committed line must respect — not the host version.
2. **Prefer universally-available APIs in shared/prod code.** When an older stdlib
   equivalent is behaviorally identical, use it (`os.walk` over `Path.walk`; avoid
   brand-new stdlib sugar in library code). Add a comment naming the floor and why.
3. **Fence it with a source-scan test** so the bad pattern can never silently return:
   - A regex scan over the production sources for the forbidden pattern; fail loudly
     with the offending `file:line` list. Skip comment lines (documentation of the
     hazard is fine).
   - An `ast.parse(..., feature_version=(3, N))` grammar check over every module in the
     package — catches syntax newer than the floor even when no regex matches.
4. **RED-CHECK the fence before trusting it.** Prove the fence regex actually catches the
   bad pattern AND does not false-positive on the good replacement:
   ```python
   rx = re.compile(r"...(forbidden pattern)...")
   assert rx.search("root.walk()")          # must match (bad)
   assert rx.search("Path(root).walk()")    # must match (bad)
   assert not rx.search("os.walk(str(root))")  # must NOT match (good)
   ```
   A fence that matches nothing is worse than no fence — it reports green while the
   defect walks back in.

## Fence template (pytest)

```python
# SPDX-License-Identifier: <project-license>
"""Runtime-version compatibility fence.

Production image pins <X.Y>; stdlib APIs newer than that pass host unit tests but
crash in the container. This test scans sources for the forbidden pattern and parses
every module under the pinned grammar.
"""
import ast, re
from pathlib import Path

PKG = Path(__file__).resolve().parents[2] / "services" / "gates"  # adjust
FLOOR = (3, 11)  # adjust to the deployment pin
FORBIDDEN = re.compile(r"(?<!os\.)\.walk\(\)")  # adjust; red-check this!

def test_no_forbidden_api_in_sources():
    offenders = []
    for py in sorted(PKG.glob("*.py")):
        for lineno, line in enumerate(py.read_text().splitlines(), 1):
            if line.strip().startswith("#"): continue
            if FORBIDDEN.search(line): offenders.append(f"{py.name}:{lineno}")
    assert not offenders, "Forbidden API reappeared: " + ", ".join(offenders)

def test_modules_parse_under_floor_grammar():
    for py in sorted(PKG.glob("*.py")):
        ast.parse(py.read_text(), filename=str(py), feature_version=FLOOR)
```

## Detection shortcut (when a live call already crashed)

If a container error names the missing attribute/function, grep the whole production
tree for the SAME pattern immediately — one occurrence is rarely the only one. Fix all
instances in one commit, attributing pre-existing ones honestly (they predate your change
but share the defect class), and add the fence in the same commit.
