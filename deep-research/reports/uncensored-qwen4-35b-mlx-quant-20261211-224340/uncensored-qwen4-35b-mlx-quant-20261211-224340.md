# Uncensored Qwen4-35B-A3B in MLX — Top 5 Quants (quality-preserving, low-RAM, loop-safe)

**Research date:** 2026-12-11 · **Target hardware:** Apple M4 Max, 64 GB unified memory (Mac Studio)
**Base model:** `Qwen/Qwen4-35B-A3B` (released 2026-12-02, Apache-2.0) — 35B MoE, ~3B active/token, 256 routed + 1 shared expert, hybrid Gated-DeltaNet linear + sparse attention, vision tower, MTP speculative-decoding head, and a ~20.5B n-gram embedding table that is *read, not computed*. Native 1M context.

---

## 0. TL;DR verdict

"Uncensored" here = **abliterated**: a training-free edit that projects the refusal direction(s) out of the weights. It is *not* a different model, and done well it costs almost no benchmark capability. The best MLX quants are the ones that (a) start from the most-validated abliteration, (b) keep the sensitive modules (hyper-connection mixers, router, linear-attention) at higher precision, (c) retain the MTP head + reasoning-level controls, and (d) let the n-gram table live on SSD so resident RAM stays low.

**Top 5 (ranked for your 64 GB M4 Max):**

| # | Repo | Size | Best for |
|---|------|------|----------|
| 1 | `AbusedCookies/Qwen4-35B-A3B-Uncensored-MLX-oQ4e` | 33 GB | Best all-rounder on oMLX (gold edit + imatrix + MTP/vision + 4 reasoning levels) |
| 2 | `benthecarman/Qwen4-35B-A3B-uncensored-MLX-4bit` | 30 GiB | Loop-safety + capability retention standout |
| 3 | `cryptobandit/Qwen4-35B-A3B-Uncensored-MLX-4bit` | ~33 GB disk / ~21 GB resident | Lowest resident RAM (coolest-running) |
| 4 | `ingot-mlx/Qwen4-35B-A3B-Uncensored-MLX-4bit-calib` | 31.26 GB | Best 4-bit benchmark fidelity (GPTQ-calibrated) |
| 5 | `orcarouter/Qwen4-35B-A3B-abliterated-MLX` → MLX-34GB | 33.77 GB | Cleanest published fidelity table (KLD/PPL) |

---

## 1. What "uncensored" means for this model

Qwen4-35B-A3B refuses ~97/100 harmful prompts out of the box. Abliteration removes that by finding the direction(s) in activation space that carry "refusal" and subtracting them from the weight matrices that write into the residual stream. Nothing is trained; everything outside the edit is byte-identical to Qwen's release.

The reference edit is **OpenUncensored/Qwen4-35B-A3B-Uncensored** (published 2026-12-04): a rank-2 refusal basis per layer covering *both* the thinking-off and thinking-on refusal directions (they differ, cosine ≈ 0.3), applied as `W' = W − 1.5·B·Bᵀ·W` to the attention/DeltaNet output projections, the shared-expert `down_proj`, and all 256 routed experts' `down_proj`, on layers 8–33 (78 tensors). Result: refusals **97→2** (thinking off) and **99→1** (thinking on); **MMLU unchanged** (70.0→71.3) and fabrication rate unchanged. Most quality MLX quants below are built on this exact edit.

> **Responsible use:** these models answer requests the original declines, including harmful ones. They are released for research / red-teaming / interpretability. You are responsible for how you use them. All are Apache-2.0 inherited from the base.

---

## 2. Why quantization is unusually tricky on this model

Three architecture quirks decide whether an "uncensored 4-bit" survives:

1. **Hyper-connection mixers cannot be quantized.** A uniform 4-bit build was measurably damaged (NLL **+37%** over BF16). Keeping only the hyper-connection mixers in BF16 brought 4-bit to **+2.4%** (cryptobandit's key fix). Every good build keeps these (and usually the router + linear-attention gates) at 8-bit/BF16.
2. **The 20.5B n-gram embedding table is huge but cheap to serve.** Each token reads only a few rows, so it can stay on SSD (`--ple-memory` / oMLX PLE offload) instead of resident RAM. Builds that offload it run "cool" (~21 GB resident); builds that hold it in RAM peak much higher (40–50 GB).
3. **Abliteration inflates thinking.** Removing refusals roughly **triples reasoning volume** on open-ended prompts (joshuawarren.com: 2.5× reasoning bloat, budget exhaustion, and near-total loss of the MTP speed-up on an abliterated checkpoint). This is the root of the "thinking loop" complaint — see §5.

---

## 3. The Top 5, in detail

### #1 — AbusedCookies/Qwen4-35B-A3B-Uncensored-MLX-oQ4e  (33 GB)
**Best all-rounder for your machine.** Family: oQ2.7 / oQ3 / **oQ4e (33 GB)** / oQ6 (45 GB) / oQ8 (58 GB).
- **Edit:** OpenUncensored's gold-standard rank-2 edit (verified to match their BF16 release).
- **Quant:** oMLX 0.8.5 `oQ4e` — enhanced, **imatrix-calibrated** (128×512 tokens). MTP head + vision tower retained.
- **Reasoning control:** all four levels work (`xhigh` / `high` / `low` / `off`) — your direct lever against loops.
- **Measured on the quant:** refusal battery 95/1/4 (off) and 99/0/1 (low); capability battery **13/13**, repeats **38/39**; reasoning levels 8/8, 23/24.
- **RAM:** 33 GB weights; with PLE n-gram SSD offload on oMLX, resident stays low — comfortable on 64 GB with big context headroom.
- **Runs on:** oMLX (recommended) or mlx-serve ≥ 26.12.1 — both of which you already use.
- **Why #1:** quant-level measurements on every axis you care about, the best-supported edit, MTP+vision, and per-request reasoning control. Step up to oQ6/oQ8 if you want more fidelity headroom.

### #2 — benthecarman/Qwen4-35B-A3B-uncensored-MLX-4bit  (30 GiB, 4.594 bpw)
**Loop-safety + capability standout.** Also ships 6-bit (43 GiB) and 8-bit (56 GiB).
- **Edit:** attention-only directional ablation — 100 of 1,466 tensors (experts, gates, PLE, vision & MTP untouched). Exact KL from base 0.156.
- **Quant:** mlx-vlm 0.8.3, affine, group 64, PLE fallback group 32, MoE gates 8-bit, vision BF16. Text + image.
- **Evidence (on the uncensored BF16 parent, which this faithfully converts):** **"0 doom loops"** on HarmBench-320; **0 loops / 0 no-answer** across audn-520, a 633-prompt held-out refusal set, HumanEval and dual-use probes at `low/high/xhigh/off`. Capability held: **MMLU −0.40 pp**, **BFCL −0.17 pp**, HumanEval 95.1% / 93.9%.
- **Why #2:** the most explicit "doesn't loop / doesn't degrade" record in the landscape and the smallest disk of the strong builds. Caveat: the loop/quality numbers are measured at BF16 on the parent edit, not independently re-run on the 4-bit shards; the 4-bit is a 4.59 bpw conversion of it.

### #3 — cryptobandit/Qwen4-35B-A3B-Uncensored-MLX-4bit  (~33 GB disk, ~21 GB resident)
**Lowest resident RAM — runs coolest.**
- **Edit:** Heretic 2.1.0 ARA (rank 50, Optuna trial 134, KL 0.0308, layers 19–39); routed experts / n-gram / vision / MTP left untouched by the edit.
- **Quant recipe (the important part):** routed experts + n-gram table 4-bit; attention, linear-attention, shared expert, indexer, embeddings, `lm_head` 8-bit; router 8-bit; **hyper-connection mixers kept BF16** (the fix that turns +37% damage into **+2.4% NLL**); vision BF16; MTP head included. Avg **4.84 bpw**.
- **Measured on the quant:** NLL **+2.4% vs BF16**; 0 hard refusals on a 50-prompt set; decode **96 tok/s** (MTP off) / **124–142 tok/s** (MTP on) via mlx-serve; **~21 GB peak server-resident**.
- **Why #3:** the best "fits and stays out of the way" pick. Not zero-refusal (a few held-out jailbreaks still get hard/partial refusals), and MTP is not bit-exact vs MTP-off, but it's the most memory-efficient strong build.

### #4 — ingot-mlx/Qwen4-35B-A3B-Uncensored-MLX-4bit-calib  (31.26 GB)
**Best 4-bit benchmark fidelity.**
- **Edit:** OpenUncensored (same gold edit).
- **Quant:** sequential **GPTQ** with a ~490K-token calibration set instead of round-to-nearest. **KL 0.122 vs the BF16 uncensored model — a quarter of standard 4-bit (0.492)** — at identical size, top-1 agreement **87.9%** (vs 76.0%). GSM8K 94%, MMLU-Pro 78.6% preserved; 0/40 benign refusals.
- **Caveats for you:** **text-only** (no vision/MTP), and the **ingot engine needs M5+ / macOS 27 — your M4 Max cannot run it.** You'd load the plain-MLX files via mlx-lm PR #2140, which puts the whole model (n-gram included) in GPU memory → budget **48 GB+**. Fine on 64 GB, but no longer "low RAM."
- **Why #4:** the purest "don't lose benchmark quality at 4-bit" option; ranked below #1–#3 only because of the text-only + engine caveat on your silicon.

### #5 — orcarouter/Qwen4-35B-A3B-abliterated-MLX → MLX-34GB  (33.77 GB, peak 40.8 GB @32K)
**Cleanest published fidelity table.** Two builds: MLX-34GB (4.86 bpw) and MLX-43GB (6.20 bpw, PPL +0.6%, peak 50.1 GB).
- **Edit:** their own refusal-subspace projection (not OpenUncensored's). Refusal 92%→7%; capability broadly unchanged (MMLU 92.3→91.3, MMLU-Pro up, GSM8K 95.3→95.3).
- **Fidelity (measured on the MLX builds):** MLX-34GB KLD **0.091**, top-1 **90.1%**, PPL **+3.6%**; MLX-43GB KLD 0.051, top-1 92.4%, PPL +0.6%. Mixed-precision affine (groups of 64), mlx-lm-loadable.
- **Caveats:** **text-only**, **gated repo**, and **measured on NVIDIA/CUDA — not yet run on a Mac**; holds the n-gram table in RAM (higher footprint than #1–#3).
- **Why #5:** the most transparent quality documentation and a real capability-retention table; held back by RAM footprint and the untested-on-Mac status. Take MLX-43GB if you want near-lossless and have the headroom.

---

## 4. Honorable mentions

| Repo | Size | One-line reason |
|------|------|-----------------|
| `hiyori-akane/Qwen4-35B-A3B-abliterated-MLX-4bit` | ~32 GB | **Verified on a real 64 GB Mac** (M1 Max, ~44 tok/s, ~33 GB peak); LM Studio compatible (MLX runtime 1.16+); text+image. Best "drop into LM Studio today." |
| `AtomicChat/Qwen4-35B-A3B-Uncensored-MLX-AD-4bit` | 35.55 GB | Full **2→8-bit ladder** with per-rung KLD/top-1 (AD-4bit: 90.3% / 0.077). Pick your own RAM↔quality point. Metal run still pending. |
| `MLXBits/Qwen4-35B-A3B-Uncensored-oQ3e-mlx` | 30.9 GB | Lowest-footprint OpenUncensored build; n-gram on SSD; vision + MTP kept; oMLX. |
| `Shiftedx/Qwen4-35B-A3B-MLX-4bit-Abliterated` | ~32 GB | Tested on **your exact hardware** (M4 Max 64 GB), but a mild edit (strength 0.25) may leave some refusals. |
| `hletrd/Qwen4-35B-A3B-Uncensored-Aggressive-MLX-4bit` | 34.3 GB | Aggressive de-refusal (v4), 3-text KL 0.059, "for memory-limited use." |

**Non-MLX alternatives (llama.cpp), if you ever switch engines:**
- `OpenUncensored/Qwen4-35B-A3B-Uncensored-GGUF` **Q4_K_M (36 GB)** — runs on a 32 GB Mac (n-gram read from disk); quantizing does **not** bring refusals back even at 4-bit.
- `Me-Daniel/Qwen4-35B-A3B-abliterated-GGUF` (9.7 / 15 / 20 GB) — **best loop data of any build**: 0 repetition loops at 15 & 20 GB; hybrid both-directions abliteration; measured on the quantized files themselves.

---

## 5. "Should not get into thinking loops" — causes & fixes

This is the hardest requirement, because it's mostly a **reasoning-config** problem, not a quant problem.

**What's actually happening**
- Qwen4-35B-A3B reasons by default at `reasoning_effort=high` with `preserve_thinking` on. **Abliteration roughly triples thinking volume**, so what looks like a "loop" is often just very long thinking that hits `max_tokens` and returns empty (`finish_reason=length`).
- True degenerative repetition loops exist but are a minority (~8–14% on specific prompts, e.g. translation), are **model-inherent** (stock builds loop too), and *move into the answer* if you only cap the thinking block.
- Once a looped turn enters chat history, the model imitates its own repetition and the loop self-sustains — only compaction/interrupt breaks it.

**Fixes that are grounded to work**
1. **Thinking budget** — an 8K budget turned runaway thinking into "moves on" (deejeta/overthink: 378 replies, 0 cut off, budget fired ~8×). mainlobe-model-benchmark: 32K–64K budgets keep accuracy high (81–90%) while bounding traces.
2. **`reasoning_effort`** — `low` for chat/writing (⅓ the thinking, half the wall time, no failures); `high` for agents/reasoning; `off` when you don't need it. Prefer builds that expose all four levels (#1, #2, #3 do).
3. **Samplers** — `repetition_penalty ≈ 1.05` or a **DRY** sampler fixes translation-type loops (mainlobe: 0 degenerate). **`presence_penalty` alone does not** — oMLX only inspects the last 20 tokens, so it can't touch a loop that repeats every few hundred tokens.
4. **`preserve_thinking: false`** for long chat sessions (orcarouter playbook).
5. **Ample `max_tokens` headroom** so thinking isn't truncated mid-block.
6. **Keep MTP + reasoning controls** (#1/#2/#3) so you can dial effort down per request.

**Recommended starter config for your Mac (oMLX, #1 oQ4e):** `reasoning_effort=low` for chat / `high` for coding, thinking budget 8–32K, `preserve_thinking=false` in long chats, MTP on, PLE n-gram SSD offload. If a reply ever loops: interrupt, drop to `effort=off` + `repetition_penalty=1.05` for that one request.

---

## 6. Evidence tiers & caveats

- **Freshness:** the base shipped 2026-12-02; every quant above is **≤ 1 week old**. Most numbers are **publisher-reported**; independent replication is still early. Treat them as indicative, not peer-reviewed.
- **Measurement level:** ingot-mlx, cryptobandit, AbusedCookies and orcarouter report **quant-level** fidelity; benthecarman's loop/quality tables are on the **BF16 parent**; hiyori-akane and AtomicChat report quant-level KL. Me-Daniel (GGUF) is the only one measuring loops on the quantized files.
- **Mac vs GPU:** orcarouter and AtomicChat are CUDA/A100-tested, **not yet Metal-verified**; hiyori-akane and Shiftedx are the Mac-verified ones. On a Mac, raise `iogpu.wired_limit_mb` before loading large builds and close other apps.
- **Engine support:** Qwen4 MoE (`qwen4_moe`) support is in **mlx-lm PR #2140** (unmerged) for mlx-lm; oMLX/mlx-serve ship their own Qwen4 implementation; LM Studio needs MLX runtime **1.16.0+**.

---

## 7. Bottom line for your M4 Max 64 GB

- **Daily driver:** `AbusedCookies …oQ4e` on oMLX — MTP on, PLE n-gram SSD offload, `reasoning_effort` low for chat / high for coding, 8–32K thinking budget.
- **If you hit loops:** interrupt → `effort=off` + `repetition_penalty=1.05` for that request + `preserve_thinking=false`.
- **Maximum fidelity with headroom:** `orcarouter MLX-43GB` (PPL +0.6%) or `AbusedCookies oQ8`.
- **"No loops above all else":** `benthecarman MLX-4bit`.
- **Coolest on memory:** `cryptobandit MLX-4bit` (~21 GB resident).

---

## References (primary sources)

1. OpenUncensored/Qwen4-35B-A3B-Uncensored — https://huggingface.co/OpenUncensored/Qwen4-35B-A3B-Uncensored
2. OpenUncensored blog (method + results) — https://huggingface.co/blog/OpenUncensored/qwen4-35b-a3b-uncensored
3. AbusedCookies oQ4e / oQ6 / oQ8 — https://huggingface.co/AbusedCookies/Qwen4-35B-A3B-Uncensored-MLX-oQ4e
4. benthecarman MLX-4bit — https://huggingface.co/benthecarman/Qwen4-35B-A3B-uncensored-MLX-4bit
5. cryptobandit MLX-4bit — https://huggingface.co/cryptobandit/Qwen4-35B-A3B-Uncensored-MLX-4bit
6. ingot-mlx 4bit-calib — https://huggingface.co/ingot-mlx/Qwen4-35B-A3B-Uncensored-MLX-4bit-calib
7. orcarouter abliterated MLX — https://huggingface.co/orcarouter/Qwen4-35B-A3B-abliterated-MLX
8. hiyori-akane MLX-4bit — https://huggingface.co/hiyori-akane/Qwen4-35B-A3B-abliterated-MLX-4bit
9. AtomicChat AD ladder — https://huggingface.co/AtomicChat/Qwen4-35B-A3B-Uncensored-MLX-AD-4bit
10. MLXBits oQ3e — https://huggingface.co/MLXBits/Qwen4-35B-A3B-Uncensored-oQ3e-mlx
11. Me-Daniel abliterated GGUF (loop data) — https://huggingface.co/Me-Daniel/Qwen4-35B-A3B-abliterated-GGUF
12. joshuawarren.com — stock vs abliterated (reasoning bloat) — https://joshuawarren.com/blog/qwen4-35b-stock-vs-abliterated
13. mainlobe-model-benchmark — thinking budgets, effort levels, loop mitigation — https://github.com/mainlobelabs/mainlobe-model-benchmark
14. deejeta/overthink — tuning kit (thinking budget, presence_penalty limit) — https://github.com/deejeta/overthink
15. orcarouter playbook — thinking/context guidance — https://orcarouter.ai/blog/qwen4-35b-a3b-usage-playbook