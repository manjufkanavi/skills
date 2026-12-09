---
topic: Optimizing Splash Inference Config for Qwen4-35B-A3B on 64 GB M4 Max
source: deep-research (Splash 1.8.0 source/docs/PRs + local Mac Studio M4 Max audit)
date: 2026-12-09
---

# Optimizing Splash Inference Config for Qwen4-35B-A3B on 64 GB M4 Max

## Executive Summary

Auditing your **Mac Studio M4 Max** (`Mac16,9`, 40-core Apple9 GPU, 546 GB/s UMA, **64 GB RAM**, macOS 27.0) against **Splash 1.8.0** (released 2026-12-09) reveals substantial untapped prefill throughput, decode throughput, memory efficiency, and loop stability compared to your current **Splash 1.7.6** service configuration (`ai.inco.splash.plist`).

### High-Impact Gains Available Immediately
1. **Upgrade Splash `1.7.6` → `1.8.0` + Switch to `incoai/Qwen4-35B-A3B-DFlash2`:**
   - **+16.5% faster Qwen4 agent decode** (`PR #1103`, +26.3% draft acceptance on tool calls).
   - **5.2× fewer prefilled tokens & 54 ms median TTFT** (down from 129 ms) on multi-turn agent follow-ups via reply-boundary state folding (`PR #988`, Splash 1.7.7+).
   - **0 lost cache junctions** (down from 58) & **-20% mean TTFT** in long chats (`PR #1105`).
   - **Apple9 (M4 Max) prefill tile boost** (`PR #1095`: -7% to -72% projection time at 65–128 rows) + fused hyper-connection prefill (`PR #1094`: -2.9% to -4.5% prefill time).
2. **Add `--ple-file-cache on` (Splash 1.8.0, `PR #1111`):**
   - Cuts MLX PLE decode stage latency by **-57%** (1.70 ms → 0.73 ms) and boosts overall wall-clock decode by **+6.2%** by caching MLX PLE scales/biases (~1.3–2.6 GB) in macOS clean file cache outside `--max-memory`.
3. **Add `--kv-format nvfp4` (Splash 1.8.0, `PR #1098`):**
   - Uses Qwen4-35B-A3B's native QAT 4-bit KV cache (**6,400 B/tok** vs INT8 11,040 B/tok = **1.71× more KV capacity** in the same RAM) with matching decode speed.
4. **Reclaim ~3.3 GiB of Over-Allocated Fixed Memory (`--ple-memory` & `--sparse-kv-memory`):**
   - Your current plist forces `--ple-memory 1536M` and `--sparse-kv-memory 2G`. Splash docs prove 256 MiB (`auto`: ~199–256 MiB) achieves identical PLE hit rates, and `--sparse-kv-memory auto` only allocates hot-block cache when KV actually spills to SSD.
5. **Fix Anti-Loop Config Mismatches (`--strict-thinking`, `presence_penalty`, Hermes `preserve_thinking`):**
   - Enable `--strict-thinking` (`PR #1020`), raise `presence_penalty=1.0` (from `0.15`), drop `repetition_penalty=1.0` (from `1.15`), raise `temperature=0.8`–`1.0` (from `0.6`), and fix `agent.preserve_thinking: false` in `~/.hermes/config.yaml` (currently `true` at top level!).

---

## Audit of Your Current Configuration (`ai.inco.splash.plist` & `config.yaml`)

| Setting | Current Value (Splash 1.7.6) | Optimal Value (Splash 1.8.0) | Impact |
|---|---|---|---|
| Splash Binary | `1.7.6` | **`1.8.0`** (`brew upgrade splash`) | Apple9 prefill tiles, NVFP4 KV, reply state fold, `--ple-file-cache`, `--strict-thinking` |
| Draft Model | Local `RadixArk/Qwen4-35B-A3B-Dflash2` | **`incoai/Qwen4-35B-A3B-DFlash2`** | +16.5% agent decode, +26.3% tool-call acceptance (`PR #1103`) |
| `--ple-memory` | `1536M` | **`auto`** (~199–256 MiB) | Reclaims **~1.3 GiB** fixed RAM with identical hit rate (`docs/server.md`) |
| `--ple-file-cache` | *(not available in 1.7.6)* | **`on`** | **-57%** MLX PLE stage latency, **+6.2%** wall-clock decode (`PR #1111`) |
| `--kv-format` | `int8` (11,040 B/tok) | **`nvfp4`** (6,400 B/tok) | **+71% KV capacity** in RAM, native Qwen4 QAT precision (`PR #1098`) |
| `--sparse-kv-memory` | `2G` | **`auto`** | Avoids 2 GiB static reservation when requests stay resident |
| `--state-format` | `fp32` (64 MiB/lane) | `bf16` (32 MiB/lane) or `fp32` | `bf16` halves GDN state RAM/bandwidth (`PR #988` KL `6.0e-3` vs `1.36e-2`) |
| `--max-concurrent-requests` | `4` | `3` (or `4` for heavy crons) | Matches Hermes `max_concurrent_children: 2` + main agent |
| `--strict-thinking` | *(off)* | **`--strict-thinking`** | Prevents premature `<|endoftext|>` inside `<think>` (`PR #1020`) |
| Sampling (`--sampling-default`) | `temp=0.6`, `pres=0.15`, `rep=1.15` | `temp=0.8`–`1.0`, `pres=1.0`, `rep=1.0` | Stronger anti-loop penalty without `rep_penalty` code/JSON distortion |
| Hermes `agent.preserve_thinking` | `true` (top-level!) | **`false`** | Eliminates replayed reasoning, the #1 multi-turn loop trigger |

---

## 64 GB Mac Studio M4 Max Unified Memory Budget

With `--max-memory 44G`, Splash reserves **20 GiB** for macOS 27.0, Hermes Agent, OS file cache (`vm.vm_page_filecache_min`), and `--ple-file-cache on` (~1.28–2.65 GiB clean file pages, auto-evicted under memory pressure):

| Component | `oQ4e-mtp` (20.9 GiB) | `oQ6e-mtp` (28.7 GiB) | Notes |
|---|---:|---:|---|
| Target Resident Weights (excl. PLE) | 20.40 GiB | 28.02 GiB | Vision included (~19.57 / 27.19 GiB w/ `--language-only`) |
| DFlash2 Draft (`incoai/Qwen4-35B-A3B-DFlash2`) | 0.79 GiB | 0.79 GiB | Never use patched `is_causal: false` draft config! |
| PLE Row Cache (`--ple-memory auto`) | ~0.25 GiB | ~0.25 GiB | 2M rows (128K prompt working set); 11.9–16.7 GiB stays on SSD |
| Runtime Arenas + 3 Lanes BF16 GDN State | ~0.95 GiB | ~0.95 GiB | ~32 MiB/lane GDN state (`bf16`) + prefill/verify arenas |
| **Available for Resident KV + Cached Prefixes** | **~21.6 GiB** | **~14.0 GiB** | Inside `44G` Metal budget |
| **Resident KV Capacity (`--kv-format nvfp4`)** | **~3.30M tokens** | **~2.15M tokens** | At 6,400 B/token (1.71× INT8 capacity) before SSD spill |
| **OS + Hermes + `--ple-file-cache` Headroom** | **20.0 GiB** | **20.0 GiB** | Clean file cache (~1.3–2.7 GiB) lives outside `44G` |

---

## Maximizing Prompt Processing (Prefill) & Decode Throughput on Apple9 (M4 Max)

### Prompt Processing (Prefill) Levers
1. **Apple9 Staged Decode Tiles (`PR #1095`, Splash 1.8.0):** Automatically uses decode tiles for 65–128 row chunks on M3/M4 GPUs, cutting narrow projection latency **7–72%** and short prompt prefill **4.6–9.4%**.
2. **Fused Hyper-Connection Prefill (`PR #1094` + `#1104`, Splash 1.8.0):** Fuses `up_proj` + `HyperMix` inside the prefill tile, cutting 162 dispatches per 2K chunk and **2.9–4.5% total prefill time**.
3. **Reply-Boundary State Folding + Junction Preservation (`PR #988` + `#1105`):** Eliminates redundant re-prefilling of prior assistant replies (cutting prefill tokens **5.2×** and follow-up TTFT from **129 ms → 54 ms**) and prevents state loss across 300+ turn sessions (**-20% mean TTFT**).
4. **Persistent Prefix Cache (`--persistent-cache --max-cache-disk 48G --cache-history-spacing 4K`):** Keep enabled! Retains conversation KV & int8 states across restarts and bounds edit recomputation to 4K tokens.
5. **Keep `--activations bf16`:** M4 Max (Apple9) does **not** have M5's 2× INT8 tensor rate; `--activations auto` yields zero speedup on M4 Max while adding 7.7e-3 KL drift.

### Decode Throughput Levers
1. **Use `incoai/Qwen4-35B-A3B-DFlash2` (`PR #1103`):** Long-context fine-tuned drafter boosts agent decode **+16.5%** and tool-call acceptance **+26.3%**.
2. **Enable `--ple-file-cache on` (`PR #1111`):** Turns 3 uncached SSD reads per MLX PLE row into 1 SSD read (**-57% PLE stage, +6.2% decode tok/s**). Pairs with `PR #1107`'s aligned block reads and draft-parallel verify prefetch.
3. **Keep All 256 Experts Resident (`--expert-memory auto`):** Never constrain `--expert-memory` below ~18–26 GiB on 64 GB; both `oQ4e-mtp` and `oQ6e-mtp` fit 100% resident inside `44G`.
4. **Keep `--verify-rows auto` and `--state-format bf16`:** Adaptive verify row budgeting maximizes accepted tokens per ms; BF16 GDN states halve per-step state memory traffic while improving reply-state parity (`PR #988`).
5. **Tune `--decode-share 0.5` (or `0.75`):** When subagents run in parallel (`max_concurrent_children: 2`), `0.5`–`0.75` keeps interactive chat decoding fast while background prefill runs.

---

## Recommended Production `splash serve` Command (Splash 1.8.0)

```bash
/opt/homebrew/bin/splash serve \
  --model mlx-community/Qwen4-35B-A3B-oQ4e-mtp \
  --draft-model incoai/Qwen4-35B-A3B-DFlash2 \
  --max-context 1024K \
  --max-memory 44G \
  --max-concurrent-requests 3 \
  --queue-size 128 \
  --decode-share 0.5 \
  --default-reasoning-effort high \
  --state-format bf16 \
  --cached-states int8 \
  --kv-format nvfp4 \
  --ple-memory auto \
  --ple-file-cache on \
  --expert-memory auto \
  --sparse-kv-memory auto \
  --verify-rows auto \
  --activations bf16 \
  --persistent-cache \
  --max-cache-disk 48G \
  --cache-history-spacing 4K \
  --idle-release 30m \
  --thinking-token-budget 16384 \
  --strict-thinking \
  --sampling-default temperature=0.85 \
  --sampling-default top_p=0.95 \
  --sampling-default top_k=20 \
  --sampling-default min_p=0.0 \
  --sampling-default presence_penalty=1.0 \
  --sampling-default repetition_penalty=1.0 \
  --host 127.0.0.1 \
  --port 8000
```

*(Swap `--model` to `mlx-community/Qwen4-35B-A3B-oQ6e-mtp` if prioritizing maximum accuracy within the same `44G` budget; add `--language-only` only if vision/PDF inputs are never used.)*

---

## References (Top Sources)
1. [Splash 1.8.0 Release Notes](https://github.com/incoai/splash/releases/tag/1.8.0)
2. [Splash 1.7.8 Release Notes](https://github.com/incoai/splash/releases/tag/1.7.8)
3. [Splash 1.7.7 Release Notes](https://github.com/incoai/splash/releases/tag/1.7.7)
4. [Splash 1.8.0 Server Configuration Reference](https://github.com/incoai/splash/blob/1.8.0/docs/server.md)
5. [Splash PR #1103 — incoai/Qwen4-35B-A3B-DFlash2 (+16.5% agent decode)](https://github.com/incoai/splash/pull/1103)
6. [Splash PR #1098 — --kv-format nvfp4 (+71% KV capacity)](https://github.com/incoai/splash/pull/1098)
7. [Splash PR #1111 — --ple-file-cache on (-57% MLX PLE stage)](https://github.com/incoai/splash/pull/1111)
8. [Splash PR #1107 — Aligned MLX PLE reads & verify prefetch](https://github.com/incoai/splash/pull/1107)
9. [Splash PR #1095 — Apple9 (M3/M4) 65–128 row prefill decode tiles](https://github.com/incoai/splash/pull/1095)
10. [Splash PR #1094 — Fused hyper-connection prefill up-proj + mix](https://github.com/incoai/splash/pull/1094)
11. [Splash PR #1105 — Keep resumed junction state in long chats](https://github.com/incoai/splash/pull/1105)
12. [Splash PR #988 — Reply-boundary state fold for Qwen4](https://github.com/incoai/splash/pull/988)
13. [Splash PR #1020 — --strict-thinking](https://github.com/incoai/splash/pull/1020)
14. [Splash PR #1045 — KV Cache Tier 0 optimizations](https://github.com/incoai/splash/pull/1045)
15. [incoai/Qwen4-35B-A3B-DFlash2](https://huggingface.co/incoai/Qwen4-35B-A3B-DFlash2)
16. [splash-m4-max-deployment Architecture Docs](https://github.com/manjufkanavi/splash-m4-max-deployment)
