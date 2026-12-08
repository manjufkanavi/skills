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
- Trivial single-line edits may be done directly; anything multi-step or multi-file goes through `mini`.