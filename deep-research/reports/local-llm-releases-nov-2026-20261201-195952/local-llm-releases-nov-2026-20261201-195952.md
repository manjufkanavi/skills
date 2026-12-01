---
topic: Local LLM releases — November 2026
source: web_search + web_extract (lean runner)
timestamp: 2026-12-01
---

# Local LLM Releases — November 2026

**Scope:** open-weight models released in the last month (roughly October 1 – December 1, 2026) that run locally or on consumer/local hardware — GGUF / MLX / llama.cpp / Ollama / transformers. Vendor figures are marked *(self-reported)*.

## Executive summary

November's local-LLM story is "small, fast, and deployable": the headline release is **Inkling 2 Mini** (Thinking Machines Lab, Nov 20), a 26.4B/3.4B-active looped MoE that runs on a laptop at ~20 GB, followed by a wave of small/edge releases (KRAFTON, NVIDIA, JetBrains, OVHcloud, PrismML) and a handful of large ones (inclusionAI,Tencent, Danish Foundation Models) that need serious machines. The supporting toolchain also shipped: **llama.cpp v1.0.0** (Nov 13) with semantic versioning and Nov 15 builds adding Inkling 2 support.

## At a glance

| Model | Maker | Total / active | Context | License | Smallest artifact | Released |
|---|---|---|---|---|---|---|
| Inkling 2 Mini | Thinking Machines Lab | 26.4B / 3.4B | 1M | Custom (open weights) | ~20 GB NVFP4; GGUF IQ4_NL (~32 GB RAM) | Nov 20 |
| Nemotron 3.5 Bolt E4B 4GB | NVIDIA | ~4B-class | — | NVIDIA Nemotron Open | ~4 GB GGUF (Q4_K_M) + BF16 | Nov 2026 |
| Mellum2.1 Instruct | JetBrains | 12B / 2.5B | 262K | Apache 2.0 | GGUF (12B) + MTP head | Nov 25 |
| Drex Max v1 | Nace AI | 27B dense | 262K | Apache 2.0 (per model card) | 14.45 GB affine Q4 | Nov 1 |
| Munin 2.0 | Danish Foundation Models | 120B / 12B | 256K | NVIDIA Nemotron Open | 80 GB NVFP4 (single 96 GB Blackwell) | Nov 18 |
| Olala mini 7A1B | OVHcloud | 6.8B / ~1B | 32K (128K coming) | Apache 2.0 | GGUF 5.58 GiB (Q5_K_M) | Nov 19 |
| DaisyRose-27B | RadixArk | 27B | 262K | Apache 2.0 | GGUF Q3_K_M 12.41 GiB | Nov 18 |
| Hy4 flash | Tencent | 220B (64B Engram) / 12B | 1M | Tencent Hy License | GGUF IQ2_AH 125.73 GiB | Nov 17–18 |
| Ternary Bonsai 2.5 27B | PrismML | 27B dense | 262K | Apache 2.0 | 5.93 GB PTQ1_0 (fork) | Nov 24 |
| Ling-3.2-air | inclusionAI | 124B / 5.5B | — | MIT | GGUF IQ2_M 47.05 GB | Nov 23 |
| Raon-1 nano | KRAFTON AI | 3.1B (1.5B effective) | 262K | Apache 2.0 | 4-bit MLX ~1.98 GB | Nov 11 |
| WeMM-Ecom | Tencent | 0.8B–35B-A3B | 262K | Apache 2.0 | Q4_K_M GGUF 0.53 GB (0.8B) | Nov 18/23 |

## Per-model details

### 1. Inkling 2 Mini (Nov 20) — best "runs on a laptop" release
Looped transformer MoE: middle layers run 3× per token. 26.4B total / 3.4B active / 5.4B weight activations per token. ~20 GB footprint, NVFP4-native (last 4 layers MXFP8). 1M-token context, image + text input. Benchmark leaders under 100B total params *(self-reported)*: DeepSWE v1.1 48.2%, Vals Index v2.2 46.5%. GGUF via Llama App: IQ4_NL (recommended, fits 32 GB) and Q8_0 (near-lossless). llama.cpp b12406 (Nov 15) supports it; also SGLang, vLLM, Ollama, Unsloth, NVIDIA Dynamo, TokenSpeed. First-of-its-kind looped architecture open weights; a variable-loop research variant ships alongside.

### 2. Mellum2.1 Instruct (Nov 25) — fastest coding-agent sibling
JetBrains' non-reasoning sibling of Mellum2.1 Thinking: 12B MoE, 2.5B active, same architecture/training. Answers without chain-of-thought — about 45% fewer tokens per task, 73% fewer without tool calls. SWE-bench Verified 40.4 (vs 47.0 Thinking), LiveCodeBench v6 53.7 (vs 82.0), BFCL v4 46.5 (vs 62.3), AIME 61.1 (vs 83.3). ~1.4× faster than Qwen3.5-9B single-request, ~1.8× under load. Ships GGUF + MTP head (up to 1.8× faster generation). Apache 2.0.

### 3. Ternary Bonsai 2.5 27B (Nov 24) — 5.9 GB agentic coding
PrismML ternary compression of Qwen3.8-27B: ~1.76 bits/weight, PTQ1_0 at 5.93 GB vs 53.8 GB FP16. Q2_0 runs stock llama.cpp from b11556 (older builds silently produce garbage). PQ2_0 / PTQ1_0 need the PrismML fork (upstream review pending). 2-bit MLX (~2–3 GB) reproduces llama.cpp closely. Agentic coding avg 54.2 *(self-reported; vs 37.9 Bonsai 2, 60.5 full model)*. 262K context. H200 decode 194–296 tok/s; RTX 4090 111–204; M4 Pro only 1.1× gain. Apache 2.0.

### 4. Ling-3.2-air (Nov 23) — mid-size MoE with vision
inclusionAI MIT-licensed 124B MoE (5.5B active), text + images. GGUF: Q4_K_M 80.4 GB, Q3_K_M 61.5 GB, IQ2_M 47.05 GB, Q6_K 111.4 GB, Q8_0 135.6 GB. Mainline llama.cpp (incl. vision encoder); MTP layer usable via `--spec-type draft-mtp`. Needs ~96–128 GB RAM for 4-bit. Community MLX build (~73 GB, 4-bit text-only, unofficial). Not yet in Ollama.

### 5. Munin 2.0 (Nov 18) — Danish-built, RL-tuned
Danish Foundation Models' 120B (12B active) Danish/English model, agentic SWE. Post-trained <5 days from NVIDIA Nemotron 3 Super Base (2.5d SFT on 128 LUMI GPUs + 2d RL on 128 Gefion GPUs). RL: SWE-bench Verified 58→66, Terminal-Bench 48→64 — on par with NVIDIA's Qwen3.5-122B-A10B (66.4). BF16 247 GB; NVFP4 80 GB (fits single 96 GB RTX PRO 6000 Blackwell). NVIDIA Nemotron Open License (commercial OK). 3rd of 16 on harmful-action avoidance.

### 6. Drex Max v1 (Nov 1) — local decision/routing model
Nace AI dense 27B (48 Gated DeltaNet linear-attention + 16 full-attention every 4th layer, non-causal). Not generative: returns a probability for each of up to 255 options in one pass — routing, classification, policy checks on your own machine. 262K-token window (16,384 default). bf16 ~49 GB; 8-bit ~26 GB; Q8_0 GGUF 27.25 GB (48 GB Mac); affine Q4 14.45 GB (24 GB+ Mac); MLX + Kapitsa + llama.cpp/Ollama forks. *(self-reported)*: Decision Index 0.4 = 67.52 (v2.0: 61.25, Jev 1.13.0: 57.96); InfographicVQA 97.3; Tools area 81.9; AA Decision Index 64 (4th of 18).

### 7. Olala mini 7A1B (Nov 19) — European small MoE, fork needed
OVHcloud's first LLM family: 6.8B total, ~1B active, 29 Mamba-3 + 7 attention layers. Apache 2.0, 32K context (128K coming). GGUF 5.58–12.66 GiB (Q5_K_M 5.58, Q6_K 5.87). **No 4-bit** (Q4_K_M withdrawn — measured worse). Needs OVHAI's llama.cpp fork; upstream llama.cpp/Ollama/LM Studio don't load `olala` yet. 160 tok/s on RTX A4500 (8 GB); ~50 tok/s CPU; 6-bit fits 16 GB M5 Air at ~70 tok/s.

### 8. DaisyRose-27B (Nov 18) — RL-only Qwen3.8-27B fine-tune
RadixArk's first release: no SFT/distillation, RL-only, Apache 2.0, BF16/FP8/NVFP4. Community GGUFs (Bartowski): IQ4_XS 14.32 GiB, Q3_K_M 12.41 GiB, Q4_K_M 16.14 GiB, Q8_0 27.05 GiB. Terminal Bench 4.1 pass@1 5.6→12.0 *(self-reported, 8-run average)*. 16 GB machines: start IQ4_XS or Q3_K_M.

### 9. Hy4 flash (Nov 17–18) — big open MoE, licensing caveat
Tencent 220B total (64B Engram) / 12B active, text + image, 1M context. License is **not Apache**: derived from Apache 2.0 with extra terms for large Model-as-a-Service businesses — separate license above $50 M revenue or 100 M MAU; internal use exempt. Smallest GGUF (AngelSlim): IQ2_AH 125.73 GiB, Q3_K 144.70 GiB, Q4_K_M 156.79 GiB. llama.cpp support pending PR #32517 (unmerged at check time).

### 10. Raon-1 nano (Nov 11) — on-device SLM (Korean/English)
KRAFTON AI: 3.1B total (1.5B effective + per-layer embedding table), hybrid 18 linear + 6 full-attention, 262K context. Apache 2.0. GGUF (Q4_K_M/Q6_K/Q8_0/F16), 4-bit MLX GPTQ ~1.98 GB, LiteRT-LM bundle, Korean+English tool calling.

### 11. WeMM-Ecom (Nov 18/23) — e-commerce vision-language family
Tencent, fine-tuned from Qwen3.5 bases: 0.8B / 2B / 4B / 9B dense + 35B-A3B MoE (~3B active). Apache 2.0, 262K context, text/image/multi-image/video, hybrid thinking. Official GGUF (Nov 23): 9B Q4_K_M 5.68 GB — fits a 16 GB Mac. 35B-A3B Q4_K_M ~21 GB. No MLX, no Ollama tag; Transformers path requires `transformers>=5.2.0` (CUDA servers).

### 12. Nemotron 3.5 Bolt E4B 4GB (Nov 2026) — the ~4 GB conversational agent
NVIDIA post-trained from Gemma-4-E4B-it. Q4_K_M GGUF targeting ~4 GB; also BF16 HF + DFlash drafter. *(self-reported)*: best average across 21 benchmarks with fewest output tokens; DFlash gives 2.74× per-user decode speed vs no speculative decoding (concurrency 1), 1.21× throughput vs Gemma-4-E4B-it with MTP at batch 1. Local NIM + llama.cpp.

### Infrastructure: llama.cpp v1.0.0 (Nov 13)
Semantic versioning for llama.cpp and ggml; deprecated public API removed; NextN/speculative API promoted to `llama.h`; OCP FP8 KV caches; host-memory MoE expert cache; external PLE shard loading; new architectures (Kimi-K3.1-Pro, Ripple, xing4_0); drama-3 TTS; MageVL-Cowork + Kimi-K3.1 vision; hardened `llama-server` (SSRF, CORS, DNS rebinding, MCP cancellation); `/v1/audio/speech` endpoint; redesigned web UI. b12406 (Nov 15) added Inkling 2 support.

## Who should run what (verdicts)

- **16 GB MacBook Air M5**: Olala 6-bit (5.87 GiB, ~70 tok/s *(vendor figure)*) or WeMM-Ecom-9B Q4_K_M (5.68 GB); Raon-1 nano 4-bit (~1.98 GB) for on-device/edge.
- **32 GB machine**: Inkling 2 Mini IQ4_NL (~32 GB, the safest “small + strong” pick); Mellum2.1 Instruct GGUF; Ternary Bonsai Q2_0 (5.93 GB) if willing to use current llama.cpp ≥ b11556.
- **48 GB Mac**: Inkling 2 Q8_0; Drex Max affine Q4 (14.45 GB); DaisyRose Q4_K_M (16.14 GB, short context).
- **96–128 GB / single Blackwell**: Munin 2.0 NVFP4 (80 GB); Ling-3.2-air Q4_K_M (80 GB); Mellum2.1/Wuling-class on multi-GPU.
- **Serious server**: Inkling 2 Mini BF16/NVFP4; Hy4 flash (if licensing clears); Ling-3.2-air Q4_K_M.
- **Skip / wait**: Hy4 flash in llama.cpp (PR unmerged); Olala mini in upstream tooling (fork-only); DaisyRose beyond 16 GB headroom; wemm-ecom in MLX/Ollama (not yet).

## Caveats

- All vendor-quoted benchmarks are self-reported; file sizes from the HF API (GiB = bytes/1024³) were read directly.
- Licenses vary: Apache 2.0 for most; Tencent Hy License (both Hy4 flash and WeMM-Ecom-derived) and NVIDIA Nemotron Open License for Munin 2.0; MIT for Ling-3.2-air; custom for Inkling 2 Mini.
- Community GGUF builds (DaisyRose, Ling-3.2-air MLX, Ling Q4/IQ2) are unverified third-party; prefer official weights where available.
- "Last month" ≈ October 1 – December 1, 2026; some entries (e.g. Nemotron 3.5 Bolt) carry only a November date.

## References

1. Thinking Machines Lab — Inkling 2 Mini announcement (Nov 20, 2026) — https://thinkingmachines.ai/news/inkling-2-mini/
2. Hugging Face blog — Inkling 2 Mini (Nov 20, 2026) — https://huggingface.co/blog/inkling2mini
3. NVFIA / NVIDIA — Nemotron 3.5 Bolt E4B 4GB (arXiv 2611.20771) — https://arxiv.org/abs/2611.20771v1
4. JetBrains AI — Mellum2.1 Instruct (Nov 25, 2026) — https://blog.jetbrains.com/ai/2026/11/mellum2-1-instruct-is-out-bringing-faster-answers-for-coding-agents/
5. MarkTechPost — Nace AI opens-sources Drex Max v1 (Nov 1, 2026) — https://www.marktechpost.com/2026/11/01/nace-ai-open-sources-drex-max-v1-local-inference/
6. Danish Foundation Models — Munin 2.0 release note (Nov 18, 2026) — https://www.foundationmodels.dk/news/2026/11/18/munin-20-release-note.html
7. Toolhalla — This Week in Local AI (Nov 20, 2026) — https://toolhalla.ai/blog/this-week-in-local-ai-2026-11-20
8. llama.cpp v1.0.0 release — https://github.com/ggml-org/llama.cpp/releases/tag/v1.0.0
9. Corewire — Run Ling-3.2-air locally (Nov 2026) — https://corewire.ai/blog/ling-3-2-air-local
10. Hugging Face — KRAFTON/Raon-1-nano — https://huggingface.co/KRAFTON/Raon-1-nano
11. CuriousLM — Ternary Bonsai 2.5 27B (Nov 24, 2026) — https://curiouslm.com/blog/ternary-bonsai-2-5-27b-local-agentic-coding-5-9-gb
12. Rits.shanghai.nyu.edu — PrismML Bonsai 2.5 27B (Nov 25, 2026) — https://rits.shanghai.nyu.edu/ai/prismmls-bonsai-2-5-27b-closes-most-of-its-agentic-coding-gap
13. Modelfit — WeMM-Ecom (Nov 24, 2026) — https://modelfit.io/blog/wemm-ecom-open-weights-mac
14. Hugging Face — Ternary Bonsai 2.5 27B GGUF — https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF
15. geotoolbox — Best Open-Source LLMs November 2026 — https://geotoolbox.ai/blog/best-open-source-llms
16. ThunderCompute — Best Open-Source LLMs (November 2026) — https://www.thundercompute.com/blog/best-open-source-llms
