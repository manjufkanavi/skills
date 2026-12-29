---
name: agy-harness
description: Full harness for Google Antigravity CLI (agy) — execute complex coding tasks, image generation, visual UI mockups, usage/quota checks, research, and multi-agent workflows using agy targeted at /Users/manjunathkanavi/.nanobot/workspace/git_clone_dir.
metadata:
  nanobot:
    requires:
      bins:
        - agy
---

# Google Antigravity CLI (`agy`) Full Harness

This skill teaches the agent how to harness the full power of `agy` (Google Antigravity CLI) to delegate complex coding tasks, image generation, visual asset creation, usage/quota checking, and system operations directly through `agy`.

---

## 📍 Primary Target Workspace

All `agy` execution, code generation, git operations, and image output must default to or target:
**`/Users/manjunathkanavi/.nanobot/workspace/git_clone_dir`**

Always pass `--add-dir /Users/manjunathkanavi/.nanobot/workspace/git_clone_dir` or set the working directory (`cwd`) to `/Users/manjunathkanavi/.nanobot/workspace/git_clone_dir` when executing `agy` commands.

---

## 1. When to Use `agy` Harness

Use `agy` when:
1. **Coding Tasks**: You need high-speed code generation, refactoring, building whole projects, running unit tests, or multi-file edits powered by Antigravity's Gemini engine without consuming external API quotas.
2. **Image & Asset Generation**: You need to generate visual UI mockups, graphics, icons, or design assets using Antigravity's `generate_image` tool inside the target workspace.
3. **Usage & Quota Checking**: You need to check the active model, quota usage, rate limits, or account status for Antigravity/Gemini.
4. **Complex Multi-Step Operations**: You want to execute interactive or planned developer workflows using `--mode accept-edits` or `--mode plan`.
5. **Offline / Free Tier Offloading**: Offloading heavy reasoning or generation tasks to `agy` using the user's active Google AI Pro / Google Account authentication.

---

## 2. Command Execution Patterns

### A. Usage & Quota Check (`agy -p "/usage"`)
Query `agy` to report current usage limits, quota, and model status:
```bash
/Users/manjunathkanavi/.local/bin/agy -p "/usage"
```

### B. Default Non-Interactive Prompt in Workspace
Run a prompt targeting the primary workspace directory:
```bash
cd /Users/manjunathkanavi/.nanobot/workspace/git_clone_dir && /Users/manjunathkanavi/.local/bin/agy --add-dir /Users/manjunathkanavi/.nanobot/workspace/git_clone_dir -p "Create a modern React landing page with dark mode"
```

### C. Specifying Reasoning Effort (`--effort`)
Prefer the model name: the high-effort variants bake effort into the model name.
```bash
# Correct: effort is part of the model name
agy --model gemini-4-hydrogen-high -p "Refactor authentication system to use JWT refresh tokens"
```
Never pass `--effort high` together with a model whose name already encodes effort (e.g. `gemini-4-hydrogen-high`) — agy rejects it: `error: invalid model selection (--model "..." --effort "high"): --effort is not supported for model "..."`. Also never use stale `gemini-3.1-pro-high` — it no longer exists and is rejected with the same error. Check available models with `agy models`; current valid names: `gemini-4-hydrogen-high|xhigh|medium|low`, `gemini-3.8-flash-high|medium|low`, `claude-sonnet-4-6`, `claude-opus-4-6-thinking`, `gpt-oss-120b-medium`. Use `--effort` only with a plain model name (e.g. `--model claude-sonnet-4-6 --effort high`).

### D. Specifying Execution Mode (`--mode`)
- `accept-edits`: Direct execution and file modification mode.
- `plan`: Research and strategic planning mode (generates `implementation_plan.md`).
```bash
/Users/manjunathkanavi/.local/bin/agy --add-dir /Users/manjunathkanavi/.nanobot/workspace/git_clone_dir --mode plan -p "Plan migration from SQLite to PostgreSQL"
```

### E. Image & Asset Generation via `agy`
Ask `agy` explicitly to generate images, UI designs, or visual assets inside the workspace:
```bash
cd /Users/manjunathkanavi/.nanobot/workspace/git_clone_dir && /Users/manjunathkanavi/.local/bin/agy -p "Generate a high quality dark-mode dashboard mockup image for a cloud analytics platform and save it as cloud_dashboard.png"
```

---

### F. Supervised two-phase pattern (plan → approve → execute) — PROVEN
For non-trivial coding missions run agy in TWO phases so a supervisor reviews the plan before edits land:
1. **Plan phase**: write the mission/prompt to a FILE (never inline `-p '...'` — shell mangles quotes and truncates), then run via a Python runner (`subprocess.run([AGY, '-p', prompt_text, '--model', m, '--mode', 'plan', '--dangerously-skip-permissions', '--add-dir', worktree])`) with a timeout cap and stdout markers (`AGY_EXIT=`, elapsed). Plan mode writes `implementation_plan.md` under `~/.gemini/antigravity-cli/brain/<id>/` and ENDS BY ASKING approval of its design decisions — that question is the handoff point, not a stall.
2. **Supervisor review**: read the plan tail; adjudicate every design decision it raises (chaining/ordering/semantics); write an approval prompt file that APPROVES each decision explicitly, adds any scope corrections, restates the hard rules (worktree-only, commit-via-`git commit -F <file>`, never push, no secret literals, frozen-contract list), and demands a structured final report (STATUS/SHA/files/test results/deferred items).
3. **Execute phase**: same runner with `--mode accept-edits` PLUS `--continue` (resumes the project-scoped conversation so the plan context carries over — verified working across phases).
4. **Harvest by repo state, never by narrative**: judge completion with `git log --oneline -2` + `git status --porcelain` in the worktree; verify the worker's claims independently (py_compile / build / targeted tests / grep for redaction-corruption markers) before merging. Worker summaries are self-reports.
Typical timings on gemini-4-hydrogen-high: plan ~130-170s, accept-edits implementation ~200-400s for a full backend or UI task — budget runner timeouts ≥3300s and run as a background job with completion notification.

---

### G. Parallel lanes with a local subagent + surgical fast path

agy runs on Google's CLOUD Gemini models, so it consumes ZERO local GPU/memory. That makes it the ideal second lane whenever a local Splash/Ollama subagent is already busy with a heavy task: run agy in its OWN separate git worktree (`--add-dir <worktree>`) concurrently with the local child and you get true parallelism with no contention. The coordinator still merges serially (one worktree → main at a time) and verifies each lane independently.

For SMALL surgical changes (single-line removals, a locator/type swap, a config tweak), SKIP plan mode entirely: write a fully-specified prompt FILE containing (a) the exact file + line anchor, (b) what must be preserved intact (routes, i18n keys, sibling links), (c) the exact verification commands with their expected baselines, and (d) an explicit "do NOT commit — leave the change uncommitted; the coordinator owns git". Then run `--mode accept-edits` directly. Verified: a sidebar-item removal completed in ~42s with agy self-running build/lint/vitest/key-parity and returning structured JSON gate results.

agy's JSON self-report is still a self-report — audit the actual `git diff` (scope + the one intended line) and re-run the stated gates yourself before merging. Never merge on agy's narrative alone.

---

## 3. Recommended Workflows for Nanobot

1. **Target Workspace**: Always execute `agy` commands with `cwd=/Users/manjunathkanavi/.nanobot/workspace/git_clone_dir` or with `--add-dir /Users/manjunathkanavi/.nanobot/workspace/git_clone_dir`.
2. **Usage Checks**: When the user asks about Gemini/Antigravity quota or usage, run `/Users/manjunathkanavi/.local/bin/agy -p "/usage"` and parse the response.
3. **Delegate Heavy Coding**: When a Telegram or channel request requires deep coding, execute `agy -p "<detailed instructions>"`.
4. **Image Generation**: When requested to create mockups, diagrams, or visual assets, invoke `agy -p "generate an image for..."` inside the target workspace.
5. **Capture Outputs & Status**: Inspect standard output and check generated files/artifacts upon command completion to report back to the user.
