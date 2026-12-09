---
name: mini-swe-agent-harness
description: "Default coding harness for coding tasks: mini-swe-agent (mini CLI) on local Qwen4-35B."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [macos]
metadata:
  hermes:
    tags: [coding, harness, mini-swe-agent, swe-agent, qwen4, splash, local-llm, delegation]
---

# mini-swe-agent — Default Coding Harness (MANDATORY)

The default coding harness on this machine is **mini-swe-agent** (`mini` CLI, installed via `uv tool install mini-swe-agent`, binaries in `~/.local/bin`). For any non-trivial coding task — feature implementation, refactoring, bug fixing, multi-file changes, code generation — the work MUST be executed through `mini`. The Hermes profile supervises: scopes the task, runs it, verifies the result, commits.

Global configuration (already set up, do not recreate):

- **Model:** `unsloth/Qwen4-35B-A3B-MLX-4bit` served by the local **Splash** inference server
- **Endpoint:** `http://127.0.0.1:8000/v1` (OpenAI-compatible, dummy key `local-n…auth`)
- **Context:** 1,048,576 tokens (1M), declared in the litellm model registry
- **Agent mode:** `yolo` (no per-action confirmation prompts)

## Canonical invocation (one-shot, supervised)

```bash
export PATH="$HOME/.local/bin:$PATH"
cd <target-repo-root>   # mini acts on the cwd; it only has bash
mini --exit-immediately -t "<precise, self-contained task description>"
```

- `--exit-immediately` is REQUIRED for non-interactive runs — without it mini drops into an interactive REPL and aborts on EOF (exit 1) even after finishing the task.
- The agent submits by emitting `echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT` and cannot continue afterwards — make the task precise and complete up front.
- Trajectories are saved under `~/Library/Application Support/mini-swe-agent/` by default; override with `-o /path/trajectory.json`.
- Per-run overrides: `-m <model>` (swap model), `--cost-limit 0` (disable cost cap), `-c key=value` (merge extra config).

## Config file locations

| File | Purpose |
|---|---|
| `~/Library/Application Support/mini-swe-agent/.env` | Global env: `MSWEA_MODEL_NAME`, `MSWEA_CONFIGURED=true`, registry + config paths |
| `~/Library/Application Support/mini-swe-agent/mini.yaml` | Prompts, `model_kwargs` (api_base, custom_llm_provider), `mode: yolo` |
| `~/Library/Application Support/mini-swe-agent/qwen4_registry.json` | litellm registry: 1M `max_tokens`, zero cost, provider `openai` |

## Preconditions & pitfalls

- **Splash must be running.** Check: `curl -s http://127.0.0.1:8000/v1/models` must list the Qwen4 model. Service is launchd `ai.inco.splash`; never start/kill it ad hoc (see splash-inference skill).
- **Never remove `MSWEA_CONFIGURED=true`** from the `.env` — without it mini launches an interactive setup wizard and aborts in non-TTY runs.
- **Thinking-model starvation:** Qwen4 with thinking enabled can spend the whole output budget on reasoning and return empty content (`finish_reason=length`). If a run produces nothing, tighten the task, check `~/Library/Logs/splash/splash.log`, and retry.
- **Dummy api_key is intentional:** litellm refuses local calls without a non-empty `api_key`.
- **Verify before reporting done:** mini's success is not trustworthy on its own — run the project's tests / inspect `git diff` after every mini run, then commit.
- **Cosmetic submit failure ≠ failed run:** mini's final action can error (`action was not executed`, returncode -1) AFTER the work, commit, and push have all landed. Judge the run by repo state (`git log`, `git ls-remote`, tests), never by the exit status or the narrative — and never re-run blindly, which would duplicate the work.
- **Node version split on this Mac:** the agent/subprocess PATH leads with hermes `node-26.12.1`, but the user's login shell (and the project baseline) uses Homebrew `node v22` at `/opt/homebrew/bin`. Node 26's experimental built-in `localStorage` global breaks vitest+jsdom (`window.localStorage` undefined → suites fail at import with `Cannot read properties of undefined (reading 'getItem')`). ALWAYS run frontend verification with `export PATH="/opt/homebrew/bin:$PATH"` first; if FE tests fail mysteriously en masse, check `node --version` before blaming the code.
- Trivial single-line edits may be done directly; anything multi-step or multi-file goes through `mini`.

## Maintenance & redistribution

- **Validate before trusting:** run `scripts/smoke_test.sh` (in this skill's directory) after any change to the config files, the Splash service, or the `mini` package — it checks the server and model, runs a one-shot task, and verifies the output file. Allow a few minutes; model cold-load dominates.
- **Upgrade path:** `uv tool upgrade mini-swe-agent`. All configuration lives outside the tool venv (`~/Library/Application Support/mini-swe-agent/`), so upgrades never touch it.
- **Edits must be redistributed:** the canonical copy is `~/.hermes/skills/mini-swe-agent-harness/SKILL.md` (mirrored in the skills git repo). Every Hermes profile carries its own snapshot under `~/.hermes/profiles/<name>/skills/mini-swe-agent-harness/SKILL.md` — after editing the canonical copy, re-copy it to every profile and commit/push the skills repo, otherwise profiles keep running stale instructions.