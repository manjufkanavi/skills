# Python Dependency Resolution — Pinning Transitive Dependencies

## Symptom

`docker compose up --build` fails with:
```
ERROR: ResolutionImpossible
The conflict is caused by:
    The user requested pydantic-core==<version>
    pydantic depends on pydantic-core==<version>
```

**Root cause:** When you pin a transitive dependency (a dependency of a dependency) by an exact version that doesn't exist on PyPI, pip can't resolve the dependency graph and fails with `ResolutionImpossible`.

## Common Pattern That Fails

```txt
# WRONG: exact version that may not exist or may conflict
pydantic==2.12.5
pydantic-core==2.18.2
```

If `pydantic-core==2.18.2` doesn't exist on PyPI, or if `pydantic==2.12.5` requires a different version of pydantic-core, the resolution fails.

## Diagnosis

```bash
# Check which version was requested and which doesn't exist
docker compose logs | grep -A5 "ResolutionImpossible\|No matching distribution\|not a valid version"

# Verify the version exists on PyPI
pip index versions <package> | grep <version>

# Or check manually via PyPI JSON API
curl -s "https://pypi.org/pypi/<package>/json" | jq '.releases | keys'
```

## Fix Options (in order of preference)

### Option 1: Remove exact pins for transitive dependencies

Let the dependency resolver pick compatible versions:

```txt
# BETTER: use version ranges
pydantic>=2.10.0,<2.11.0
# Don't pin pydantic-core at all — let pydantic handle it
```

### Option 2: Pin to a version that actually exists

```txt
# Use a known-good version
pydantic==2.10.6
pydantic-core==2.27.2
```

**Verify first:**
```bash
# Before committing, verify the version exists
pip install --dry-run pydantic==2.10.6 pydantic-core==2.27.2
# If this fails, the version doesn't exist
```

### Option 3: Use a constraints file

For complex dependency graphs, use a constraints file to ensure compatibility:

```txt
# constraints.txt
pydantic==2.10.6
pydantic-core==2.27.2
```

Then: `pip install -r requirements.txt -c constraints.txt`

## Prevention

When updating requirements.txt, always verify the pinned version exists before committing:

```bash
# Dry-run the install to catch resolution issues
pip install --dry-run -r requirements.txt
# If this fails with "No matching distribution", the version doesn't exist

# Or check specific packages
pip index versions pydantic
pip index versions pydantic-core
```

## Common Mistake

**Don't pin transitive dependencies unless necessary.** When you pin `package==1.2.3`, you're saying "I need exactly this version, even if the maintainer of the parent package wants a different version." This often causes resolution failures.

**Better pattern:** Pin the top-level dependency to a range, let it pull in compatible transitive dependencies:

```txt
# Good
fastapi>=0.104.0,<0.105.0
# fastapi will pull in the correct pydantic version it needs

# Avoid (unless you have a specific reason)
pydantic-core==2.27.2
```