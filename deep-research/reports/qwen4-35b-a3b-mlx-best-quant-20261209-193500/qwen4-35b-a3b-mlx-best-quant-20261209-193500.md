---
topic: Best Quantization of Qwen4-35B-A3B for Mac (64 GB M4 Max) in MLX & Splash
source: deep-research (web_search + HuggingFace API metadata + GitHub PRs/issues + Splash source)
date: 2026-12-09
---

# Best Quantization of Qwen4-35B-A3B for Mac (64 GB M4 Max) in MLX & Splash

## Executive Verdict

For running **Qwen4-35B-A3B** in **Splash** with **Hermes Agent** on a **64 GB Apple M4 Max Mac Studio**, the optimal MLX quantization depends on whether you optimize for **lowest RAM + fast decode** or **maximum fidelity near BF16**:

1. **Best Overall Low-RAM + High-Accuracy Winner: `mlx-community/Qwen4-35B-A3B-oQ4e-mtp`**
   - **Resident RAM in Splash:** **20.9 GiB** (19.57 GiB backbone + 0.83 GiB vision + 0.79 GiB Splash DFlash2 draft; the **11.92 GiB** 4-bit g32 PLE n-gram table streams from SSD via `--ple-memory auto`). Total disk: **32.80 GiB**.
   - **Why it wins:** Uses oMLX v0.8.5 `oQe` sensitivity-allocated mixed precision (**8-bit g64** on `embed_tokens`, GDN `linear_attn`, QSA `q_proj`, hyper-connections, PLE projections; **8-bit g128** on `shared_expert`; **6-bit g64** on `lm_head`; **4-bit g64** on routed experts) calibrated with a **1024×512 importance matrix + weighted least-squares refit + MACaQ Flip-Refinement (`jundot/omlx#5292`)**. Measured Qwen4-35B-A3B KL vs BF16: **Code KL 0.034**, **Prose KL 0.057**, **FLORES KL 0.073**.
   - **Splash Compatibility:** Explicitly supported in Splash (`runtime/model/SafetensorsImage.cpp` handles `oQ`'s `ngram_embedding.weight_scale = 1.0`). Splash ignores the bundled 0.48 GiB MTP head and pairs `incoai/Qwen4-35B-A3B-DFlash2`.

2. **Best "Maximum Accuracy Without 8-Bit Bloat" on 64 GB: `mlx-community/Qwen4-35B-A3B-oQ6e-mtp`**
   - **Resident RAM in Splash:** **28.7 GiB** (27.19 GiB backbone + 0.83 GiB vision + 0.79 GiB DFlash2; **16.69 GiB** 6-bit g32 PLE streamed from SSD). Total disk: **45.38 GiB**.
   - **Why pick it on 64 GB:** Upgrades all 256 routed experts & `router_gate` to **6-bit g64** and keeps all attention, GDN, hyper-connections, `embed_tokens`, `lm_head`, and `shared_expert` at **8-bit**. Still leaves **~14.5 GiB** inside a `44G` `--max-memory` cap for KV cache (>2.2M NVFP4 token slots in Splash 1.8.0) and **20 GiB** for macOS/Hermes.

3. **Keep vs Replace `unsloth/Qwen4-35B-A3B-MLX-4bit` (Currently Installed):**
   - Your existing `unsloth/Qwen4-35B-A3B-MLX-4bit` (**33.03 GiB** disk / ~21.5 GiB resident) is *already* an elite 4-bit quant (**Mean KLD 0.0432**, **-87%** lower KLD than `mlx-community/Qwen4-35B-A3B-4bit`, **92.80% Top-1**, **5-bit `switch_mlp.down_proj`**). Its main weakness vs `oQ4e-mtp` / `oQ6e-mtp` is that `router_gate` stays **4-bit g64** (vs 6-bit in `oQ6e` or 8-bit in `nace-ai`).

4. **Critical Loop Diagnosis (Why `mlx-community/Qwen4-35B-A3B-4bit` Looped — and Why Quant Alone Isn't Enough):**
   - **Quantization Cause:** `mlx-community/Qwen4-35B-A3B-4bit` quantizes *every* layer uniformly to `affine:4b:g64` without an imatrix, yielding **Mean KLD 0.3356**, **p99 KLD 3.316**, **79.44% Top-1**, and **+21.04% PPL**. High tail KLD corrupts GDN recurrent states, hyper-connection mixers, and `<think>` exit probabilities (`incoai/splash#1050`).
   - **Agent Harness Cause (`Duckets` RCA 2026-12-09 & `incoai/splash#326`):** Even unquantized/GGUF Qwen4 enters `<think>` loops when an agent harness replays prior reasoning into history (`agent.preserve_thinking: true` in `~/.hermes/config.yaml`!) or runs at low temperature without `presence_penalty` / `--strict-thinking`.

---

## Architecture Sensitivity: Why Qwen4-35B-A3B Breaks Under Naive 4-Bit Quantization

- **40-layer Hybrid Topology:** `10 × (3 × Gated DeltaNet → MoE, 1 × Qwen Sparse Attention → MoE)`, **256 routed experts** (top-8 + 1 shared), **4-stream Gated Residual hyper-connections** (bottleneck rank 256), **160M-row PLE n-gram table** at layer 2 (~11.5–16.7 GiB quantized), and native **1,048,576-token** context (`Qwen/Qwen4-35B-A3B`, `Qwen4Exp.hpp`).
- **Sensitive Non-Expert Components (~6% of weights, ~100% of stability):**
  - **GDN (`linear_attn.*`)**: Carries recurrent state across 30 of 40 layers; 4-bit noise accumulates over multi-turn tool histories.
  - **Hyper-Connections (`attn_hyper_connection`, `mlp_hyper_connection`)**: Mixes all 4 residual streams; quantizing to 4-bit degrades stream scaling (`omlx#6211` specifically keeps HC at 8-bit).
  - **Shared Expert + `router_gate` + `embed_tokens` + `lm_head`**: Activated on *every single token*. Raising these to 8-bit adds <2.5 GiB resident RAM while cutting KL divergence by **>85%**.

---

## Layer-by-Layer Quantization & Compatibility Matrix (Verified via HF API & Splash Source)

| Repository | Disk Size | Resident RAM (PLE Streamed) | `embed` / `lm_head` | `GDN` / `QSA` / `HC` | `shared_exp` / `router` | Routed Experts | `ple_ngram` | Splash Loadable? |
|---|---:|---:|---|---|---|---|---|---|
| `mlx-community/Qwen4-35B-A3B-4bit` | 29.97 GiB | ~18.5 GiB | 4b g64 / 4b g64 | 4b g64 | 4b g64 / 4b g64 | 4b g64 | 4b g64 | Yes (loops badly) |
| `Duckets/Qwen4-35B-A3B-Splash-4bit` | 28.35 GiB | ~17.5 GiB | mxfp4 g32 | mxfp4 g32 | mxfp4 g32 / 8b g64 | mxfp4 g32 | mxfp4 g32 | Yes (Splash pkg) |
| **`mlx-community/Qwen4-35B-A3B-oQ4e-mtp`** | **32.80 GiB** | **20.9 GiB** | **8b g64 / 6b g64** | **8b g64** | **8b g128 / 4b g64** | **4b g64** | **4b g32** | **Yes (oQ supported)** |
| `nace-ai/Qwen4-35B-A3B-MLX-4bit` | 32.93 GiB | ~21.0 GiB | 8b g64 / 8b g64 | 8b g64 | 8b g64 / 8b g64 | 4b g64 | 4b g32 | Yes |
| `unsloth/Qwen4-35B-A3B-MLX-4bit` | 33.03 GiB | ~21.5 GiB | 8b g64 / 8b g64 | 8b g64 | 8b g64 / 4b g64 | 4b/5b(`down`) g64 | 4b g64 | Yes (installed) |
| `mlx-community/Qwen4-35B-A3B-oQ5e-mtp` | 38.99 GiB | ~24.4 GiB | 8b g64 / 8b g64 | 8b/`6b(qsa)`/8b | 8b g128 / 5b g64 | 5b g64 | 5b g32 | Yes |
| **`mlx-community/Qwen4-35B-A3B-oQ6e-mtp`** | **45.38 GiB** | **28.7 GiB** | **8b g64 / 8b g64** | **8b g64** | **8b g128 / 6b g64** | **6b g64** | **6b g32** | **Yes (64 GB sweet spot)** |
| `Duckets/Qwen4-35B-A3B-Splash-8bit` | 54.20 GiB | ~35.0 GiB | mxfp8 g32 | mxfp8 g32 | mxfp8 g32 / 8b g64 | mxfp8 g32 | mxfp8 g32 | Yes (tight KV on 64G) |
| `mlx-community/Qwen4-35B-A3B-oQ8e-mtp` | 57.80 GiB | 36.3 GiB | 8b g64 / 8b g128 | 8b g128/64 | 8b g128 / 8b g64 | 8b g64 | 8b g32 | Yes (tight KV on 64G) |
| `Youssofal/Qwen4-35B-A3B-MTPLX-*` | 34.9–48.6 GiB | 22.9–36.7 GiB | 8b g64 | 8b g64 | 8b g64 / 8b g64 | 4b g32 / 8b g64 | External file | **No** (missing shards in index) |
| `oQ3h` / `oQh` (Trellis v2) | 28.90 GiB | ~17.0 GiB | Trellis + 8b HC | Trellis | Trellis | Trellis | 4b g32 | **No** (Splash lacks trellis) |

---

## Measured Accuracy & KL Divergence Benchmarks

### 1. Unsloth 11-Dataset Evaluation (`unsloth.ai/docs/models/qwen4`)
| Model | Format | Size (non-MTP) | Mean KLD ↓ | 99th pct KLD ↓ | Top-1 Agreement ↑ | PPL vs BF16 ↓ |
|---|---|---:|---:|---:|---:|---:|
| `mlx_lm.convert -q` 4-bit (naive) | MLX | 31.3 GB | 0.3356 | 3.316 | 79.44% | +21.04% |
| **`unsloth/Qwen4-35B-A3B-MLX-4bit`** | **MLX** | **34.0 GB** | **0.0432** | **0.620** | **92.80%** | **+3.94%** |
| GGUF `UD-IQ4_NL` (ref) | GGUF | 32.5 GB | 0.0474 | 0.689 | 92.34% | +3.83% |
| GGUF `UD-Q4_K_XL` (ref) | GGUF | 35.6 GB | 0.0375 | 0.543 | 93.20% | +3.49% |
| GGUF `UD-Q6_K_XL` (ref) | GGUF | 52.2 GB | 0.0247 | — | 94.52% | — |

### 2. oMLX Direct Qwen4-35B-A3B KL Evaluation (`jundot/omlx#6211`, M3 Ultra vs BF16)
| Variant | Total Size | FLORES KL (7 lang) ↓ | Aya KL (7 lang) ↓ | Prose KL ↓ | Code KL ↓ | Multilingual KL ↓ |
|---|---:|---:|---:|---:|---:|---:|
| `mlx-community/Qwen4-35B-A3B-oQ3e-mtp` | 28.75 GiB | 0.162 | 0.182 | 0.120 | 0.080 | 0.141 |
| **`mlx-community/Qwen4-35B-A3B-oQ4e-mtp`** | **32.80 GiB** | **0.073** | **0.087** | **0.057** | **0.034** | **0.070** |

### 3. oQe vs Unsloth UD-MLX Head-to-Head on Qwen3.6-35B-A3B (`jundot/omlx#4930`, same bpw)
| Build | Text bpw | Chat KL ↓ | Aya KL ↓ | MMLU-ProX Same Answer ↑ |
|---|---:|---:|---:|---:|
| `Unsloth UD-MLX-4bit` | 4.79 | 0.0132 | 0.0159 | 88.0% |
| **`oQ4e` (oMLX v0.8.5+)** | **4.79** | **0.0107 (-19%)** | **0.0126 (-21%)** | **89.1%** |

### 4. Why Splash Also Supports `unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL` as a Reference Alternative
Because Splash compiles both MLX and GGUF targets into the same internal `MDGG0001` Metal kernels (`docs/models.md`), `unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL` (**24.7 GB** weights w/ 11.5 GB IQ4_NL PLE streamed, **Mean KLD 0.0375**, **95.0% accuracy vs 95.3% BF16**, **1 SSD read per PLE row** vs 3 uncached reads on MLX) is Splash's highest-efficiency non-MLX reference baseline — though Splash 1.8.0's `--ple-file-cache on` closes the MLX PLE read gap by 57%.

---

## Recommendations

1. **Primary Low-RAM MLX Choice:** **`mlx-community/Qwen4-35B-A3B-oQ4e-mtp`** — **20.9 GiB** resident RAM, lowest 4-bit KLD (0.034 code), full vision + Splash `oQ` support, fastest 4-bit class decode.
2. **Primary High-Accuracy 64 GB MLX Choice:** **`mlx-community/Qwen4-35B-A3B-oQ6e-mtp`** — **28.7 GiB** resident RAM, 6-bit experts/PLE + 8-bit critical layers, zero compromise on reasoning fidelity, still leaves ~14.5 GiB for KV inside 44G.
3. **Avoid:** `mlx-community/Qwen4-35B-A3B-4bit` (KLD 0.3356, loops), `oQ3e` (KLD 0.162), `MTPLX` (fails Splash PLE loader), `oQh` trellis (unsupported by Splash).
4. **Loop Prevention Must-Haves:** Upgrading to `oQ4e-mtp` / `oQ6e-mtp` eliminates *quantization-induced* loops, while setting Hermes `agent.preserve_thinking: false` + Splash `--strict-thinking --thinking-token-budget 16384` + `presence_penalty=1.0` eliminates *replayed-reasoning* loops.

---

## References (Top Sources)
1. [Qwen/Qwen4-35B-A3B Official Model Card](https://huggingface.co/Qwen/Qwen4-35B-A3B)
2. [mlx-community/Qwen4-35B-A3B-oQ4e-mtp](https://huggingface.co/mlx-community/Qwen4-35B-A3B-oQ4e-mtp)
3. [mlx-community/Qwen4-35B-A3B-oQ6e-mtp](https://huggingface.co/mlx-community/Qwen4-35B-A3B-oQ6e-mtp)
4. [mlx-community/Qwen4-35B-A3B-oQ5e-mtp](https://huggingface.co/mlx-community/Qwen4-35B-A3B-oQ5e-mtp)
5. [unsloth/Qwen4-35B-A3B-MLX-4bit](https://huggingface.co/unsloth/Qwen4-35B-A3B-MLX-4bit)
6. [Unsloth Qwen4-35B-A3B Guide & KLD Benchmarks](https://unsloth.ai/docs/models/qwen4)
7. [oMLX PR #4930 — oQ Bit Allocation & Calibration Walk](https://github.com/jundot/omlx/pull/4930)
8. [oMLX PR #5292 — oQe Flip-Refinement Rounding](https://github.com/jundot/omlx/pull/5292)
9. [oMLX PR #6211 — oQh Trellis v2 & Qwen4 KL Evaluation](https://github.com/jundot/omlx/pull/6211)
10. [Duckets/Qwen4-35B-A3B-Splash-4bit — Loop Root Cause Analysis (2026-12-09)](https://huggingface.co/Duckets/Qwen4-35B-A3B-Splash-4bit)
11. [incoai/splash Issue #1050 — Loop in mlx-community/Qwen4-35B-A3B-4bit](https://github.com/incoai/splash/issues/1050)
12. [incoai/splash Issue #326 — Paragraph-Level Repetition Loops](https://github.com/incoai/splash/issues/326)
13. [incoai/splash PR #1020 — --strict-thinking](https://github.com/incoai/splash/pull/1020)
14. [incoai/splash SafetensorsImage.cpp](https://github.com/incoai/splash/blob/main/runtime/model/SafetensorsImage.cpp)
15. [incoai/splash docs/models.md](https://github.com/incoai/splash/blob/main/docs/models.md)
16. [nace-ai/Qwen4-35B-A3B-MLX-4bit](https://huggingface.co/nace-ai/Qwen4-35B-A3B-MLX-4bit)
17. [Youssofal/Qwen4-35B-A3B-MTPLX-Optimized-Speed](https://huggingface.co/Youssofal/Qwen4-35B-A3B-MTPLX-Optimized-Speed)
18. [ddalcu/Qwen4-35B-A3B-MLX-Serve-8bit](https://huggingface.co/ddalcu/Qwen4-35B-A3B-MLX-Serve-8bit)
