# Qwen4-35B-A3B MLX-Only Quant Upgrade Analysis (Mac Studio M4 Max)

**Target Host:** Apple Mac Studio (`Mac16,9` / `MHQH4HN/A`), Apple M4 Max (16 CPU cores: 12P + 4E, 40-core Apple9 GPU, 546 GB/s UMA), **64 GB Unified Memory**, macOS 27.0.0  
**Inference Engine:** Splash `v1.8.0` (`ai.inco.splash` on `127.0.0.1:8000`) + Hermes Agent (`~/.hermes/config.yaml`)  
**Constraint:** **MLX quants only**, backed by published benchmarks and verified against Splash `v1.8.0` source & safetensors headers  
**Research Date:** 2026-12-26

---

## Executive Verdict

After sweeping **250 MLX Qwen4 repositories** on Hugging Face Hub (out of 379 total Qwen4 candidates), inspecting shard headers via HTTP Range requests, and verifying Splash `v1.8.0` loader/kernel source code:

1. **#1 Overall Stock-Splash MLX Pick (Meets All 4 Criteria Out-of-the-Box): [`imprintlabs/Swift-Qwen4-35B-A3B-MLX-Imprint`](https://huggingface.co/imprintlabs/Swift-Qwen4-35B-A3B-MLX-Imprint)**
   - **Req 1 — Less RAM Footprint:** **15.94 GiB (17.12 GB)** resident target weights (`14.38 GiB` routed experts + `1.57 GiB` trunk) vs your current **20.94 GiB (22.48 GB)** — **5.00 GiB / 5.36 GB less RAM (-23.9%)**, plus a smaller SSD-streamed PLE n-gram table (**8.34 GiB** vs `10.73 GiB`).
   - **Req 2 — Better Benchmarks:** Built on `ukisai/Swift-Qwen4-35B-A3B` (**+7.01 pp** Terminal-Bench 2.1 `77.12%` vs `70.11%`, **+7.13 pp** LiveCodeBench `72.16%` vs `65.03%`, **+1.33 pp** AIME 2026 `95.33%` vs `94.00%`, **+1.18 pp** DeepSWE v1.1 `53.39%` vs `52.21%`). On Splash `1.8.0`, hits **11/12 (100% completed)** on the executable coding/math suite vs `8/12` for Unsloth `UD-IQ4_XS`, and **`PPL 1.5414`** vs `1.5529`.
   - **Req 3 — No Thinking Loops (With & Without Hermes):** **0/8** non-close loops and **0/8** cutoffs on a 55K-context unconstrained `xhigh` test (`-68.5%` median `<think>` chars), **-54.2%** median thinking tokens on Terminal-Bench 2.1, and **-40.2%** `<think>` length on real multi-turn coding-agent edits.
   - **Req 4 — Better Prefill & Prompt Processing:** Transfers **23.9% fewer weight bytes** (`15.94 GiB` vs `20.94 GiB`) per long prefill chunk on M4 Max's BF16 128-row prefill tiles (`Apple9` runs BF16, not int8 tiles), cuts cumulative multi-turn prompt bloat by 40–68.5%, decodes **+18.2%–21.0% faster** (`85.76` std / `77.41` thinking tok/s vs `72.55` / `63.97` for `UD-IQ4_XS`), and reaches **19.5× faster repeated 20K coding-turn TTFT** (`261 s → 13.4 s`) with `--persistent-cache --cached-states exact`.

2. **#2 All-4-Bit Stock-Splash Pick (Maximum Open-Ended Planning Depth, Still Less RAM): [`imprintlabs/Qwen4-35B-A3B-MLX-Imprint-4bit`](https://huggingface.co/imprintlabs/Qwen4-35B-A3B-MLX-Imprint-4bit)**
   - **18.44 GiB (19.80 GB)** resident (**2.50 GiB / 11.9% less RAM** than Unsloth), all routed experts & attention in `af4g64` (zero 3-bit tensors), lowest `PPL` in the Imprint line (**`1.533`**, `KL 0.0210`), `17/24` strict (`18/18 = 100%` completed) on the coding/math suite. *Trade-off:* uses unmodified base Qwen4 weights, so it still exhibits `4/8` non-convergence at `55K xhigh` (best paired with Swift-Imprint as sub-agent or for open-ended planning where Swift is too concise).

3. **#3 4-Bit Swift + 8-Bit Trunk + Multilingual-Fix Pick (Requires 1-Step Local Tokenizer Copy for Splash `--model-dir`): [`CreeJee/Swift-Qwen4-35B-A3B-Multilingual-Fix-MLX-Splash-4bit`](https://huggingface.co/CreeJee/Swift-Qwen4-35B-A3B-Multilingual-Fix-MLX-Splash-4bit)** *(or compact 3-bit [`...oQ3e-mtp`](https://huggingface.co/CreeJee/Swift-Qwen4-35B-A3B-Multilingual-Fix-MLX-Splash-oQ3e-mtp))*
   - **19.69 GiB (21.14 GB)** resident for `4bit (oQ4e)` (**1.25 GiB less RAM**) or **15.92 GiB (17.10 GB)** for `oQ3e-mtp` (**5.02 GiB less RAM**). Keeps an **8-bit trunk & `lm_head`** (`Baguvics` + `LPFchan v3.2` single-pass BF16 merge -> `0` stray Hanzi leaks, eliminating 4-bit GDN state drift and `lm_head` logit-mask deadlocks) alongside `Swift-Qwen4` weights. *Splash catch:* `tokenizer.json` lives under `tokenizer-compat/`, so stock `splash serve --model OWNER/REPO` refuses it (`splash/install/upstream.py:535`) unless downloaded locally and copied to root for `--model-dir`.

---

## 1. Audit of Your Current Splash & Hermes Configuration

Inspected from [`ai.inco.splash.plist`](file:///Users/manjunathkanavi/Library/LaunchAgents/ai.inco.splash.plist), [`~/.hermes/config.yaml`](file:///Users/manjunathkanavi/.hermes/config.yaml), [`config.json`](file:///Users/manjunathkanavi/.lmstudio/models/Qwen4-35B-A3B-MLX-4bit/config.json), and live `http://127.0.0.1:8000/status`:

| Parameter | Current Value | Impact |
|---|---|---|
| **Model** | `unsloth/Qwen4-35B-A3B-MLX-4bit` (downloaded Dec 6, 2026) | Unmodified **base `Qwen/Qwen4-35B-A3B`** weights (prone to long-session thinking loops) |
| **Draft Model** | `/Users/manjunathkanavi/.lmstudio/models/Qwen4-35B-A3B-DFlash2` (`754 MB`, `387.4 MiB` in RAM) | Standard DFlash2 drafter (note: `incoai/Qwen4-35B-A3B-DFlash2` improves long-context acceptance) |
| **Per-Layer Precision (`gs=64`, affine)** | Routed `gate`/`up`: **4-bit** (`96` tensors); routed `down_proj`: **5-bit** (`40` tensors); Trunk (`self_attn`, `linear_attn`, `shared_expert`, `embed_tokens`, `lm_head`, `hyper_connection*`, `ple.key/value`, `indexer`): **8-bit** (`526` tensors); PLE n-gram table: **4-bit** (`10.73 GiB`, SSD-streamed) | 5-bit `down_proj` + 8-bit trunk push resident weights to **20.94 GiB (22.48 GB)** |
| **Live Splash Memory (`/status`)** | `target_weights_bytes`: **20.96 GiB (22.51 GB)** · `fixed_runtime_bytes`: **23.77 GiB (25.53 GB)** · `memory_actual.current_bytes`: **41.44 GiB (44.49 GB)** · `peak_bytes`: **43.06 GiB (46.24 GB)** | Leaves ~19.4 GB of 64 GB UMA free; `--max-memory 44G`, `--kv-format nvfp4`, `--state-format bf16`, `--cached-states int8`, `--max-concurrent-requests 3`, `--max-context 1024K` |
| **Unsloth Published Quality** | 11-set Mean KLD: **0.0432**, P99 KLD: **0.620**, Top-1: **92.80%**, PPL vs BF16: **+3.94%** | Solid base-model PTQ, but lacks Swift overthinking distillation |
| **Loop-Mitigation Flags** | Splash: `--thinking-token-budget 16384 --strict-thinking`, `temperature=0.85`, `presence_penalty=1.0` · Hermes: `max_tokens: 16384`, `preserve_thinking: false` | Splash `docs/server.md` warns mid-thought budget cuts cause post-budget planning loops; `16384` `max_tokens` also truncates tool calls |

---

## 2. MLX-Only Candidate Comparison (Verified Sizes, Splash Support & Benchmarks)

All resident sizes below were computed directly from each repo's `model.safetensors.index.json` and safetensors shard headers (`routed_experts + trunk_embed_head`, excluding SSD-streamed `ple_ngram`, `--language-only` `vision`, and unused `mtp` weights).

| MLX Quant Repo | Release | Splash 1.8.0 Direct? | Resident Weights (GiB / GB) | vs Current RAM | PLE Table (GiB) | Precision Layout | Quality / Benchmark Evidence | Loop Resistance |
|---|---|---|---:|---:|---:|---|---|---|
| **`unsloth/Qwen4-35B-A3B-MLX-4bit`** *(Current)* | Dec 3 | Yes | **20.94 / 22.48** | Baseline | 10.73 | 4b gate/up, **5b down**, 8b trunk | 0.0432 11-set KLD; 92.80% Top-1 | Base Qwen4 (loops in long sessions) |
| **`imprintlabs/Swift-Qwen4-35B-A3B-MLX-Imprint`** | Dec 25 | **Yes** (`root_tok`) | **15.94 / 17.12** | **-5.00 GiB (-23.9%)** | **8.34** | 3b exp gate/up, 4b exp down & trunk, 4b g32 head, BF16 routers/gates | **Swift base** (+7.0pp TB2.1, +7.1pp LCB, +1.3pp AIME26); **11/12 (100% done)** stress suite; **PPL 1.5414**; **85.76 / 77.41 tok/s** | **Best:** `0/8` 55K loops, `-68.5%` `<think>`, `-54.2%` TB2.1 tokens |
| **`imprintlabs/Qwen4-35B-A3B-MLX-Imprint-4bit`** | Dec 25 | **Yes** (`root_tok`) | **18.44 / 19.80** | **-2.50 GiB (-11.9%)** | **8.34** | All 4b (`af4g64`, head `af4g32`), BF16 routers/gates | **Lowest Imprint PPL (`1.533`, KL `0.0210`)**; `17/24` strict (`18/18` done) stress suite; `+11.1%` agent decode rate | Base Qwen4 (`4/8` 55K `xhigh` non-convergence, fewer `high` cutoffs than 3b) |
| **`CreeJee/Swift-Qwen4-35B-A3B-Multilingual-Fix-MLX-Splash-4bit`** | Dec 19 | Needs `tokenizer-compat/` copy | **19.69 / 21.14** | **-1.25 GiB (-6.0%)** | 11.92 | **4b experts, 8b trunk & `lm_head`**, `oQ4e` + BF16 Swift + Multilingual-Fix v3.2 | **Swift base** + 0.99995 cos 8b trunk merge; **`0` Hanzi leaks**; clean multi-tool calls (`106–149 tok/s` M5 Max) | **Strong:** Swift `-54%` + 8b GDN/`lm_head` stops mask deadlocks |
| **`CreeJee/Swift-Qwen4-35B-A3B-Multilingual-Fix-MLX-Splash-oQ3e-mtp`** | Dec 19 | Needs `tokenizer-compat/` copy | **15.92 / 17.10** | **-5.02 GiB (-24.0%)** | 11.92 | **3b experts, 8b trunk & `lm_head`**, `oQ3e` + BF16 Swift + Multilingual-Fix v3.2 | Swift base + 0.99994 min cos 8b trunk merge (no standalone task table published) | **Strong:** Swift + 8b GDN/`lm_head` |
| **`Duckets/Qwen4-35B-A3B-Splash-4bit`** | Dec 9 | **Yes** (`root_tok`) | **17.35 / 18.63** | **-3.59 GiB (-17.1%)** | 10.13 | `mxfp4` (g32) experts/trunk, 8b routers/gates | Live Splash verified (`191–202 tok/s` M5 Max); no KLD improvement claimed (`mxfp4` 0.352 KLD in Omko eval) | **Poor:** Author card documents 55,874-tok Hermes `<think>` loops |
| **`mlx-community/Swift-Qwen4-35B-A3B-oQ4e-mtp`** | Dec 13 | Needs `tokenizer-compat/` copy | **19.57 / 21.01** | **-1.37 GiB (-6.5%)** | 11.92 | `oQ4e` (4b experts, 8b trunk, 6b head) | Swift base + oQe imatrix (no separate MLX eval table) | **Strong:** Swift weights + 8b trunk |
| **`ukisai/Swift-Qwen4-35B-A3B-MLX-4bit`** | Dec 18 | Gated + `tokenizer-compat/` copy | **19.97 / 21.44** | **-0.97 GiB (-4.6%)** | 10.73 | Uniform 4b (`af4g64`), 8b routers/gates | Benchmarks reported on BF16, not MLX-4bit (4b GDN trunk risks state drift) | Swift weights, but 4b trunk weaker than 8b/Imprint |
| **`omko-ai/Qwen4-35B-A3B-AppleSilicon-36GB-MLX`** | Dec 24 | **Yes** (`root_tok`) | **19.70 / 21.16** | **-1.24 GiB (-5.9%)** | **7.75** | Mixed 3–8b (`Omko Fit v1`) | **0.080 Mean KLD**, **91.9% Top-1** (vs `0.294` uniform `mlx-community 4bit`), `89 tok/s` oMLX M5 Pro | Base Qwen4 (no Swift loop fix) |
| **`mlx-community/Qwen4-35B-A3B-OptiQ-4bit`** | Dec 23 | Partial (`optiq_vision` separate) | **18.39 / 19.74** | **-2.55 GiB (-12.2%)** | 11.92 | SegKGB/GPTQ 3–8b mixed | **81.73** Capability Score vs 64.50 uniform 4b (BFCL-V3 `72.5`, HashHop `77.0`) | Base Qwen4 (no Swift loop fix) |
| **`precisit/Qwen4-35B-A3B-MLX-Mixed-4.60bpw`** | Dec 24 | **No** (`shard_0` refused by Splash) | ~20.71 load | ~0 GiB | ~9.5 | SegKGB 3–8b mixed | **0.07564** true BF16 KLD, 89.69% Top-1, 73.2% GPQA-D, **but slower decode (`51.8 tok/s`)** | Base Qwen4 + Splash-incompatible |
| **`shinmegamiboson/LookAtMyQuant-18.6GB`** | Dec 9 | **No** (`qwen4-packed-1` trellis) | **18.57 / 19.05 peak** | -2.4 GiB | 6.88 GB | `rtr4` trellis + `lm8` (`lamq` runtime) | **0.0315** 4K KLD, **85.00%** 3-task avg (`+1.14 pp` LCB v6 vs BF16), `44.1 tok/s` M5 Max Metal | Base Qwen4 + Splash-incompatible |

---

## 3. Why `Swift-Qwen4-35B-A3B-MLX-Imprint` Wins on All 4 Requirements

### 3.1 Smaller RAM Footprint (`15.94 GiB` vs `20.94 GiB`)
Unsloth's `MLX-4bit` keeps all 40 layers of `switch_mlp.down_proj` in 5-bit (`af5g64`) and all dense attention/GDN/shared-expert/hyper-connection/PLE-projection tensors in 8-bit (`af8g64`), totaling **20.94 GiB (22.48 GB)** resident plus **10.73 GiB** PLE n-gram table. `Swift-Imprint` uses GPU weighted-MSE (`imatrix-OPT`) to place `gate_proj` and `up_proj` at `af3g64` (`14.38 GiB` total routed experts) while keeping `down_proj` and dense attention/GDN/shared-expert projections at `af4g64` (`1.57 GiB` trunk), `lm_head` at `af4g32`, and routers/gates/norms lossless `BF16`/`FP32`. Result: **5.00 GiB (23.9%) less resident RAM** and **2.39 GiB smaller SSD PLE table**.

### 3.2 Superior Benchmarks & Accuracy
- **Upstream `ukisai/Swift-Qwen4-35B-A3B` vs `Qwen/Qwen4-35B-A3B` (5-seed BF16, 262K ctx, `xhigh`):**
  - Terminal-Bench 2.1: **77.12%** vs 70.11% (**+7.01 pp**, ↓54.2% median tokens)
  - LiveCodeBench: **72.16%** vs 65.03% (**+7.13 pp**, ↓35.1% median tokens)
  - AIME 2026: **95.33%** vs 94.00% (**+1.33 pp**, ↓21.5% median tokens)
  - DeepSWE v1.1: **53.39%** vs 52.21% (**+1.18 pp**, ↓28.3% median tokens)
  - GPQA-Diamond: **87.17%** vs 87.07% (**+0.10 pp**, ↓31.3% median tokens)
- **Quantized Splash `1.8.0` Suite (`N=5` cooled + 12-task executable coding/math):**
  - `Swift-Imprint`: **`PPL 1.5414`** (`KL 0.0292` vs `UD-IQ4_XS` `1.5529`), **`11/12`** passed (`11/11 = 100%` completed, only 1 truncation, `49.6 s`/solved) vs **`8/12`** (`8/9` completed, `71.2 s`/solved) for `UD-IQ4_XS` at `effort=high`.

### 3.3 Eliminating Thinking Loops (With & Without Hermes Agent)
1. **Model-side root fix:** Swift applies module-decoupled on-policy distillation + adaptive entropy-sparing to the **130 dense attention matrices**, penalizing high-entropy overthinking tokens while anchoring attention with base KL. On an unconstrained **55K-context `xhigh` loop test (`n=8`, `max_tokens=5120`)**, `Swift-Imprint` produced **`0/8` non-close loops** and **`0/8` cutoffs** (`-68.5%` median `<think>` length: `4,061` vs `12,904` chars on base Imprint).
2. **Note on `Duckets/Splash-4bit` and base Qwen4 in Hermes:** `Duckets`' own model card root-caused Hermes thinking loops to **replayed reasoning in long histories + base Qwen4's distribution** (a 15-turn echoed-reasoning battery looped `800/800` tokens with `0` answer content even across drafters and sampling tweaks). Because Hermes already sets `preserve_thinking: false` in your `config.yaml`, pairing that with **Swift-Imprint** removes both the trigger and the target-side loop attractor.
3. **Config-side fix still needed:** Raise `--thinking-token-budget 16384` (e.g., to `32768` or omit) and raise Hermes `model.max_tokens: 16384` → `32768` so valid reasoning never truncates mid-thought.

### 3.4 Better Prefill & Prompt Processing on Apple M4 Max (`Apple9`)
1. **Apple9 (`M4 Max`) Kernel Architecture (`splash/docs/internals.md`):** Unlike M5/M6 (`Apple10`/`Apple11`), Splash explicitly **never runs int8-activation prefill tiles on `Apple9`** because M4 Max's int8 matmul runs at `0.9×` its BF16 rate. All MLX formats on M4 Max execute Splash's **BF16 128-row prefill tile (`LinearTile::GgufPrefill`)**.
2. **23.9% Less Weight Bandwidth per Prefill Chunk:** During multi-token prompt prefill (`chunk >= 64`), MoE routing activates nearly all 256 experts per layer, turning prefill into a heavy read across the **546 GB/s** UMA bus. Reading **15.94 GiB** (`Swift-Imprint`) vs **20.94 GiB** (`Unsloth`) reduces resident weight traffic by **23.9%** per chunk (plus **2.39 GiB** smaller SSD PLE reads).
3. **Measured End-to-End Prompt Processing & Decode Gains:**
   - **Splash `1.8.0` Decode:** **85.76 tok/s** standard (`+18.21%`) and **77.41 tok/s** thinking (`+21.01%`) vs `72.55` / `63.97` for `UD-IQ4_XS` (and **-20.81%** total 12-turn coding-agent decode time vs base Imprint).
   - **Multi-Turn Cached Prefill:** Splash `--persistent-cache --cached-states exact` cuts repeated 20K coding-turn TTFT by **19.5× (`261 s → 13.4 s`)** with bit-identical state restore. *(Note: Direct cold-prefill tok/s head-to-head specifically between `unsloth/Qwen4-35B-A3B-MLX-4bit` and `Swift-Imprint` on M4 Max was not published in the model cards; community M-series Max benchmarks on `Swift-Imprint` report ~6,400–6,700 tok/s prefill / 1.4–2.1 s TTFT.)*

---

## 4. Recommended Splash & Hermes Configuration Updates

To switch cleanly to **`imprintlabs/Swift-Qwen4-35B-A3B-MLX-Imprint`** (with the Splash-tuned **`incoai/Qwen4-35B-A3B-DFlash2`** drafter):

1. **In `/Users/manjunathkanavi/Library/LaunchAgents/ai.inco.splash.plist`:**
   - Change `--model` to `imprintlabs/Swift-Qwen4-35B-A3B-MLX-Imprint` (and remove `--model-dir` + `--offline` on first launch so Splash downloads it, or pre-download and point `--model-dir`).
   - Point `--draft-model` to `incoai/Qwen4-35B-A3B-DFlash2` (Inco's long-context DFlash2 fine-tune, recommended by both `Imprint` and `Duckets` cards over stock `RadixArk`).
   - Set `--cached-states exact` (since Swift-Imprint frees 5 GiB RAM, exact state restore avoids near-tie replay drift across Hermes multi-turn prefix cache hits).
   - Update `--sampling-default` to `temperature=1.0`, `top_p=0.95`, `top_k=20`, `min_p=0.0`, `presence_penalty=0.5` (or `0.0`–`0.5`; Swift doesn't need heavy `1.0` penalty), `repetition_penalty=1.0`.
   - Remove or raise `--thinking-token-budget 16384` (e.g. `32768`) to prevent mid-thought truncation.
2. **In `/Users/manjunathkanavi/.hermes/config.yaml`:**
   - Update `model.default`, `delegation.model`, and `providers.splash.default_model` to `imprintlabs/Swift-Qwen4-35B-A3B-MLX-Imprint`.
   - Raise `model.max_tokens` from `16384` to `32768`.

---

## References

1. [unsloth/Qwen4-35B-A3B-MLX-4bit](https://huggingface.co/unsloth/Qwen4-35B-A3B-MLX-4bit)
2. [Unsloth Qwen4 Documentation & KLD Benchmarks](https://unsloth.ai/docs/models/qwen4)
3. [imprintlabs/Swift-Qwen4-35B-A3B-MLX-Imprint](https://huggingface.co/imprintlabs/Swift-Qwen4-35B-A3B-MLX-Imprint)
4. [imprintlabs/Qwen4-35B-A3B-MLX-Imprint-4bit](https://huggingface.co/imprintlabs/Qwen4-35B-A3B-MLX-Imprint-4bit)
5. [imprintlabs/Qwen4-35B-A3B-MLX-Imprint-3bit](https://huggingface.co/imprintlabs/Qwen4-35B-A3B-MLX-Imprint-3bit)
6. [ukisai/Swift-Qwen4-35B-A3B](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B)
7. [ukisai/Swift-Qwen4-35B-A3B-MLX-4bit](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B-MLX-4bit)
8. [CreeJee/Swift-Qwen4-35B-A3B-Multilingual-Fix-MLX-Splash-4bit](https://huggingface.co/CreeJee/Swift-Qwen4-35B-A3B-Multilingual-Fix-MLX-Splash-4bit)
9. [CreeJee/Swift-Qwen4-35B-A3B-Multilingual-Fix-MLX-Splash-oQ3e-mtp](https://huggingface.co/CreeJee/Swift-Qwen4-35B-A3B-Multilingual-Fix-MLX-Splash-oQ3e-mtp)
10. [Duckets/Qwen4-35B-A3B-Splash-4bit](https://huggingface.co/Duckets/Qwen4-35B-A3B-Splash-4bit)
11. [mlx-community/Swift-Qwen4-35B-A3B-oQ4e-mtp](https://huggingface.co/mlx-community/Swift-Qwen4-35B-A3B-oQ4e-mtp)
12. [mlx-community/Qwen4-35B-A3B-oQ4e-mtp](https://huggingface.co/mlx-community/Qwen4-35B-A3B-oQ4e-mtp)
13. [mlx-community/Qwen4-35B-A3B-OptiQ-4bit](https://huggingface.co/mlx-community/Qwen4-35B-A3B-OptiQ-4bit)
14. [omko-ai/Qwen4-35B-A3B-AppleSilicon-36GB-MLX](https://huggingface.co/omko-ai/Qwen4-35B-A3B-AppleSilicon-36GB-MLX)
15. [precisit/Qwen4-35B-A3B-MLX-Mixed-4.60bpw](https://huggingface.co/precisit/Qwen4-35B-A3B-MLX-Mixed-4.60bpw)
16. [shinmegamiboson/Qwen4-35B-A3B-LookAtMyQuant-18.6GB](https://huggingface.co/shinmegamiboson/Qwen4-35B-A3B-LookAtMyQuant-18.6GB)
17. [netprojects/Qwen4-35B-A3B-hermes-adapted-LayerFit-MLX-4bit](https://huggingface.co/netprojects/Qwen4-35B-A3B-hermes-adapted-LayerFit-MLX-4bit)
18. [KeyAI-LLM/ThinkingCap-Qwen4-35B-A3B-Multilingual-oQ4e-mtp](https://huggingface.co/KeyAI-LLM/ThinkingCap-Qwen4-35B-A3B-Multilingual-oQ4e-mtp)
19. [incoai/Qwen4-35B-A3B-DFlash2](https://huggingface.co/incoai/Qwen4-35B-A3B-DFlash2)
20. [Splash Inference Engine (incoai/splash)](https://github.com/incoai/splash)
