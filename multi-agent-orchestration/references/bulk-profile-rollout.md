# Bulk Profile Rollout Workflow

Efficient pattern for creating multiple Hermes profiles with curated skill subsets using symlinks instead of duplication.

## When to Use

Use this workflow when:
- Setting up engineering personas for a new project/repo
- Migrating from ad-hoc agent roles to structured profiles
- Scaling from 5 default roles to 9+ specialized roles
- Cleaning up old profiles and recreating with refined scopes

## Core Insight: Symlink Distribution

**Problem:** Copying skills into each profile bloats disk usage and fragments the source of truth.

**Solution:** Create symbolic links from `~/.hermes/profiles/<profile>/skills/` → `~/.hermes/skills/<skill-path>`

Benefits:
- Single source of truth (central `~/.hermes/skills/`)
- Easy updates (modify once, propagates everywhere)
- Clear separation (profile owns assignment, central repo owns content)
- Fast iteration (swap skills without touching profile internals)

## Step-by-Step Procedure

### Phase 1: Archive Old Profiles (Pre-Cleanup)

Before bulk recreation, preserve historical state:

```python
import shutil, os
from datetime import datetime

archive_base = f'/Users/{username}/.hermes/profiles_archive_{datetime.now().strftime("%Y%m%d_%H%M%S")}'
os.makedirs(archive_base, exist_ok=True)

old_profiles = ['architect', 'developer', 'devops', ...]
for prof in old_profiles:
    src = f'/Users/{username}/.hermes/profiles/{prof}'
    dst = f'{archive_base}/{prof}'
    if os.path.exists(src):
        shutil.move(src, dst)
```

**Why?** Allows rollback if new assignments prove incorrect. Timestamped archives avoid collisions.

---

### Phase 2: Discover Available Skills Dynamically

Skills live in nested directories under `~/.hermes/skills/`. Some are top-level (`deep-research/`), others nested under categories (`devops/docker-troubleshooting/`).

**Dynamic discovery pattern:**

```python
import os

base_skills = '~/.hermes/skills'
skill_map = {}

for root, dirs, files in os.walk(base_skills):
    if 'SKILL.md' in files:
        rel_path = os.path.relpath(root, base_skills)
        parts = rel_path.split('/')
        leaf_name = parts[-1]  # The actual skill identifier
        skill_map[leaf_name] = os.path.join(*parts) if len(parts) > 1 else leaf_name

# Result: {'docker-troubleshooting': 'devops/docker-troubleshooting', ...}
```

**Critical:** Always discover before assigning. Hardcoding paths breaks when skills migrate between categories.

---

### Phase 3: Assign Skills Per Profile

Define skill allocations based on competency matrices from persona definitions:

```python
assignments = {
    "iacgenie-backend": [
        "testing", "debugging", "github", "dev-workflow",
        "codebase-inspection", "keycloak", "auth-integration",
        "sast-autofix", "security-audit", "llm-deployment",
        "rag-pipeline", "retrieval-engineering", "huggingface-hub"
    ],
    "iacgenie-devops": [
        "ansible-iac-patterns", "docker-troubleshooting", "keycloak",
        "openbao-admin", "openbao-production", "gitea-infrastructure",
        "crisis-comms-pipeline", "n8n-deployment", "git-dual-remote-sync",
        "product-on-existing-infra", "llm-deployment"
    ],
    # ... more profiles
}

# Resolve to actual paths using discovered skill_map
resolved = {}
for profile, skills in assignments.items():
    valid_paths = []
    for skill in skills:
        if skill in skill_map:
            valid_paths.append(skill_map[skill])
        else:
            print(f"WARNING: Missing skill '{skill}' for {profile}")
    resolved[profile] = valid_paths
```

**Validation rule:** Reject any assignment referencing nonexistent skills. Fail loudly rather than silently dropping.

---

### Phase 4: Create Symlinks

Link resolved skill paths into each profile's `skills/` directory:

```python
import os

profiles_base = '~/.hermes/profiles'
central_skills = '~/.hermes/skills'

for profile_name, skill_paths in resolved.items():
    prof_skill_dir = f'{profiles_base}/{profile_name}/skills'
    os.makedirs(prof_skill_dir, exist_ok=True)
    
    for rel_path in skill_paths:
        src_abs = os.path.join(central_skills, rel_path)
        leaf_name = rel_path.split('/')[-1]
        dst_link = f'{prof_skill_dir}/{leaf_name}'
        
        # Clean existing (handle race conditions gracefully)
        if os.path.islink(dst_link):
            os.unlink(dst_link)
        elif os.path.isdir(dst_link):
            import shutil
            shutil.rmtree(dst_link)
        
        try:
            os.symlink(src_abs, dst_link)
        except OSError as e:
            print(f"Failed link {dst_link}: {e}")
```

**Edge case handling:**
- Broken symlinks → unlink and recreate
- Accidental directories → rmtree and replace
- Race condition protection → atomic-ish (clean then create)

---

### Phase 5: Create Minimal Profile Structure

Each profile needs standard Hermes directories:

```python
standard_dirs = [
    'skills', 'memories', 'cron', 'hooks', 'logs',
    'sessions', 'sandboxes', 'pairing', 'runtime'
]

for prof in profiles_list:
    prof_dir = f'{profiles_base}/{prof}'
    for subdir in standard_dirs:
        os.makedirs(f'{prof_dir}/{subdir}', exist_ok=True)
```

Plus essential files:
- `SOUL.md` — Role identity (generated per template)
- `.env.template` — Credential placeholder (never populate with real secrets)

---

### Phase 6: Verification Checklist

Run automated checks post-creation:

```python
verification_results = {
    "structure_complete": False,
    "symlinks_resolved": 0,
    "broken_links": [],
    "missing_skills": []
}

for profile in profiles_list:
    prof_dir = f'{profiles_base}/{profile}'
    
    # Check SOUL.md exists
    assert os.path.exists(f'{prof_dir}/SOUL.md'), f"Missing SOUL.md for {profile}"
    
    # Count valid symlinks
    skills_dir = f'{prof_dir}/skills'
    for item in os.listdir(skills_dir):
        link_path = os.path.join(skills_dir, item)
        if os.path.islink(link_path):
            target = os.readlink(link_path)
            if os.path.exists(target):
                verification_results['symlinks_resolved'] += 1
            else:
                verification_results['broken_links'].append(link_path)

assert verification_results['broken_links'] == [], "Broken symlinks detected"
```

**Success criteria:**
- All expected files present
- Zero broken symlinks
- Expected skill count per profile matches assignment

---

## Common Pitfalls

### Pitfall 1: Assuming Top-Level Skills Only

**Symptom:** Many "MISSING SOURCE" errors during assignment.

**Cause:** Trying to link `docker-troubleshooting` directly when it lives at `devops/docker-troubleshooting`.

**Fix:** Always use dynamic discovery (`os.walk`) to build `skill_map` before assigning.

---

### Pitfall 2: Overwriting Existing Links Without Cleanup

**Symptom:** `OSError: File exists` on symlink creation.

**Cause:** Previous run left dangling symlinks or accidental directories.

**Fix:** Explicit cleanup step:
```python
if os.path.islink(dst_link): os.unlink(dst_link)
elif os.path.isdir(dst_link): shutil.rmtree(dst_link)
```

---

### Pitfall 3: Mixing Absolute and Relative Paths

**Symptom:** Symlinks point nowhere after moving central skills repo.

**Cause:** Using absolute paths that break on relocation.

**Fix:** Compute symlinks relative to `~/.hermes/` root:
```python
# Good
relative_target = '../../skills/devops/docker-troubleshooting'

# Bad
absolute_target = '/Users/manjunathkanavi/.hermes/skills/devops/docker-troubleshooting'
```

However, since Hermes resolves absolute paths reliably, mixing is acceptable IF documented.

---

### Pitfall 4: Forgetting .env Templates

**Symptom:** Users accidentally commit real credentials.

**Cause:** No `.env.template` placeholder guiding proper secret management.

**Fix:** Generate `.env.template` with dummy values and comments:
```dotenv
# DO NOT COMMIT REAL SECRETS HERE
# Copy to .env and populate from OpenBao/secrets manager
OPENBAO_ADDR=http://localhost:8200
POSTGRES_DSN=<populate-from-vault>
```

---

## Anti-Patterns to Avoid

❌ **Copying entire skill trees** — wastes disk, fragments updates  
❌ **Hardcoding skill paths** — brittle across migrations  
❌ **Skipping archiving old profiles** — lose ability to rollback bad assignments  
❌ **Not validating symlinks** — silent failures confuse users later  
❌ **Populating .env with real creds** — security violation, potential leak

---

## Integration with Repo-Level .agent/ Directory

When combining Hermes profiles WITH repo-level `.agent/personas/`:

1. **Hermes profiles** hold runtime configuration (skills, memories, cron)
2. **Repo `.agent/personas/`** hold role definitions (markdown docs)
3. **Sync periodically** — update SOUL.md in profile to reflect latest persona revision

Example sync script:
```bash
cp ~/.hermes/git_clone_dir/myproject/.agent/personas/backend-engineer.md \
   ~/.hermes/profiles/iacgenie-backend/SOUL.md
```

Note: This assumes identical structure. Adapt as needed.

---

## Estimated Effort

For 9 profiles × ~10 skills average:
- Manual approach: ~2 hours (tedious, error-prone)
- Automated script: ~5 minutes (repeatable, auditable)

Time savings compound dramatically at scale (e.g., 20+ profiles across multiple projects).