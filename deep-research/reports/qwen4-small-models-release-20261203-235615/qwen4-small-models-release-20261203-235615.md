---
topic: Qwen 4 smaller models — release date and expected sizes
source: deep-research (web_search + web_extract)
date: 2026-12-03
---

# Qwen 4 smaller models: what is known, what is expected, what is unconfirmed

## Executive summary
Alibaba's Qwen 4 family has exactly one released model: Qwen4-Max (16 Nov 2026, API-only, 2.4T total / 71B active params). The four named tiers are Max, Plus, Flash and 27B — only Max is live. Open-weight smaller Qwen 4 models have NOT been released; Alibaba's only official statement is that smaller models "will be released" open-sourced, with no names, licence or date. Community-reported names for the small/open tier are 4B, 27B, and 35B-A3B — none of which is an official announcement.

## Official timeline (confirmed)
- 22 Sep 2026 — Apsara Conference: Alibaba announces Qwen 4 in training; four tier names shown on stage: Qwen4-Max, Qwen4-Plus, Qwen4-Flash, Qwen4-27B. No specs.
- 26 Aug 2026 — Qwen3.8-Flash-Next released (open weights): "an early preview of the architecture used in Qwen4" (125B total / 6B active, 51B n-gram embedding, Qwen Community License 1.0).
- 11 Nov 2026 — qwen4-max-preview opens through Token Plan.
- 16 Nov 2026 — Qwen4-Max launches as qwen4-max: 2.4T backbone, 71B active, 1M context, native vision, $1.50 in / $4.50 out per 1M tokens.
- 21 Nov 2026 — Qoder retires preview, lists Qwen4-Max at 0.4× Qoder Credits.
- 25 Nov 2026 — qwen4-max-preview retired; old ID forwards to qwen4-max.
- Open-weight Qwen 4 models: NO date announced. Qwen's HF org shows no Qwen4 repos. Ollama qwen4 tag: 404.

## What is expected (community-reported, unconfirmed)
- Qwen4-4B: dense 4B, tied embeddings, day-0 support in engine PRs (llama.cpp/SGLang/OpenVINO/ROCm aiter). Est ~3.3 GB at 4-bit.
- Qwen4-27B: dense 27B, untied embeddings; the tier Alibaba named on stage as the open-weights tier. Est ~18 GB at 4-bit. Still NOT released (HF repos are third-party placeholders).
- Qwen4-35B-A3B: MoE 35B total / 3B active (256 experts, 8 kept + 1 shared, PLE, MTP). Est ~22–23 GB at 4-bit.
- Qwen4-Plus / Qwen4-Flash: announced as tiers only; likely hosted-only middle/efficient tiers. Flash is the high-throughput tier (Flash-Next lineage: ~125B total / 6B active). 27B is the open-weights/local-deployment tier.

## Why the timing is fuzzy
- Qwen 4 is architecturally previewed by Qwen3.8-Flash-Next (released 26 Aug 2026, itself called a preview of the Qwen4 architecture) — so the small models have not needed a surprise for weeks.
- Engine teams got the private preview (llama.cpp issue 31072, transformers PR 51596, flyx PR #119), which is where the 4B/27B/35B-A3B names came from.
- Qwen's own materials name only the four tiers, not individual sizes, and the launch post still says "smaller models coming to open source."

## Estimated release timing (inference, not official)
- Community estimate shortly after Max (1–3 days / mid-December 2026), but no official date.
- Realistic bound: days-to-weeks after the 16 Nov Max launch; do not treat any date other than 16 Nov 2026 as confirmed.

## Architecture notes (what to expect)
- Multi-stream hyper-connections (mHC, 4 streams), QSA (Qwen Sparse Attention), Gated DeltaNet, gated residual, N-gram embedding, PLE (layer-wise embeddings) and MTP (multi-token prediction) on the MoE variants.

## References (top 30)
- Alibaba Cloud press release, 16 Nov 2026
- Yotta Labs — Max vs Plus vs Flash vs 27B (24 Nov 2026)
- Stealth Models — Qwen 4 release radar & estimates (24 Nov 2026)
- BetterClaw — Qwen 4 vs Qwen 3.8 status (23 Nov 2026)
- Traictory — Qwen4 open-weight leak analysis (2 Dec 2026)
- flyx PR #119 — day-0 loader (1 Dec 2026)
- OmniaKey — timeline (29 Nov 2026)
- reddit r/LocalLLaMA — compilation (Nov 30, 2026)
- Qwen LM GitHub / Alibaba Cloud docs / Hugging Face Qwen org
- Daily.dev / AI Engineering timeline entry
