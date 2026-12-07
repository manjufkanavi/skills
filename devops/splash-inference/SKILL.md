---
name: splash-inference
description: Use when working with the local Splash inference server.
version: '1.0.0'
author: manjunathkanavi
license: MIT
metadata:
  hermes:
    tags: [splash, inference, metrics, local-llm]
    related_skills: []
---

# Splash — Local Inference Server

Splash is an Apple-Silicon-tuned inference engine (GGUF/safetensors + DFlash2 draft) running on this machine via a launchd service (`ai.inco.splash`). The CLI is `/opt/homebrew/bin/splash` (`which splash`), served on `127.0.0.1:8000`. Check `splash --version` for the installed version.

## When to use
- Checking cumulative token usage/throughput, serving status, cache, memory, or disk pressure for Splash.
- Troubleshooting a local Splash service (log paths, port conflicts, service state).
- Diagnosing model behavior issues on a locally served model: repetition loops, endless/overlong thinking, verbose output, refusal to conclude.

## Procedure
1. CLI shape: `splash {serve,claude,opencode,codex,hermes,pi}`; `splash serve --model OWNER/REPO[:VARIANT]` loads a model (GGUF variant after colon, e.g. `unsloth/Qwen3.8-27B-GGUF:UD-Q4_K_M`). `splash opencode` / `splash hermes` connect an installed agent to the running server; pass `--` before agent args. `splash serve --help` for all flags (server settings, memory caps, context, cache).
2. While the server is running, introspect with `curl -s http://127.0.0.1:8000/metrics`. Useful counters:
   - `splash_prefill_input_tokens_total` — new input tokens (uncached).
   - `splash_decode_output_tokens_total` — output tokens.
   - `splash_requests_submitted_total` / `splash_requests_completed_total` / `splash_requests_cancelled_total` — request counts (completed+cancelled is not necessarily equal to submitted mid-flight).
   - `splash_cache_reused_tokens_total` — prompt tokens served from prefix cache (separate from new prefill; high values mean many requests reused prefixes).
   - `splash_disk_used_bytes`, `splash_memory_current_bytes`, `splash_memory_limit_bytes`, `splash_state_entries`, `splash_decode_tokens_per_second` — disk/RAM context.
3. Numerically read cumulative counters from /metrics; they accumulate since service launch, NOT per day. There is no `splash stats` subcommand — /metrics is the only introspection surface. Webui endpoints for `/usage` or `/stats` return 404.
4. For the live log: `~/Library/Logs/splash/splash.log` (stdout → tokens, prefill/decode speed), `splash.err` (stderr).
5. Process/service state: `lsof -i :8000`, `launchctl list | grep splash`, `pgrep splash`.

## Diagnosing repetition / thinking loops

The source of truth for effective settings is the launchd plist `~/Library/LaunchAgents/ai.inco.splash.plist` — read its `--sampling-default`, `--default-reasoning-effort`, `--thinking-token-budget`, `--max-context` args before quoting values; /metrics does not expose sampling settings. Model-side controls live in the model dir (e.g. `~/.lmstudio/models/<name>/`): `config.json`, `generation_config.json`, and `chat_template.jinja` — the template defines which thinking controls the model actually supports (`enable_thinking` bool, `reasoning_effort` levels, `/no_think` markers); read it before suggesting per-request kwargs.

Community-validated fix hierarchy (r/LocalLLaMA, Qwen official docs, llama.cpp issues):
1. **Sampling parameters.** Official Qwen thinking-mode guidance: `temperature=0.6, top_p=0.95, top_k=20, min_p=0`; never greedy decoding. temperature=1.0+ is a leading cause of endless repetitions — lower it first.
2. **Repetition penalty.** Default 1.0 = off. 1.05–1.15 breaks loops without hurting quality; Qwen docs allow raising `presence_penalty` up to 2.0 for endless generation. Keep both modest — too high degrades quality.
3. **Cut the thinking phase.** A thinking-token-budget only truncates a loop mid-flight; the real fix is not entering a long think phase. Per-request `chat_template_kwargs` `{"enable_thinking": false}` or `{"reasoning_effort": "low"}` (template-supported levels only), or `/no_think` per message.

Loop-onset factors: long accumulated contexts (~40K+ tokens) and low-quant MoE weights (4-bit, small active-param count) are loop-prone; keep concurrency low (≤2) — parallel multi-request serving was reported to trigger infinite repeated tokens on some MoE backends.

## Reasoning models: budget exhaustion → empty output (NOT a loop)

Thinking/reasoning models (Qwen4, DeepSeek-R1 family) served with thinking ENABLED can spend their ENTIRE `max_tokens` budget on hidden reasoning and return `content=""`/`null` with `finish_reason="length"` — the real answer is stranded in `reasoning_content`. Downstream symptom: parsers find zero files/JSON and the job fails with "no parsable content", yet the model is alive and /metrics shows normal decode activity. This is silent STARVATION, not a repetition loop (tokens advance fine), so the loop fixes above don't apply.

Diagnostic signature: `finish_reason=length` + `content_len=0` + `reasoning_content` tens of KB + `usage.completion_tokens == max_tokens`.

Fixes (in order):
1. **Disable thinking for deterministic-output tasks** (codegen, extraction, JSON): pass `chat_template_kwargs={"enable_thinking": false}` — via litellm `extra_body`, or the raw OpenAI-compatible body. Templates ignore unsupported keys harmlessly. Verified to flip `finish_reason` to `stop` and return full content in seconds.
2. **Salvage `reasoning_content`** when `content` is null/empty — some servers put the answer there; parse it as a fallback before declaring failure.
3. Keep thinking ENABLED only for tasks that genuinely benefit (multi-step planning), and give those a generous budget.

litellm note: even against a local server that needs no auth, `litellm.acompletion(...)` raises "The api_key client option must be set" unless you pass `api_key="***"` (any non-empty dummy) alongside `api_base`.

## Pitfalls
- Counters reset on launchd service restart. State this to the user before quoting totals ("since service start").
- `splash serve` runs in the foreground — do not attempt to background it in the execution sandbox; it lives under launchd. To start/restart, launchctl load/unload only after the user confirms.
- Requests may still be in flight mid-check; completed + cancelled + pending != submitted at an instant.
- Background launchd service keeps bound to 8000; killing with `killall -9 splash` fights the launchd plist — prefer launchctl for unload.
- Sampling/thinking settings live only in the plist args — there is no runtime API to read them back; verify changes by re-reading the plist after editing.
