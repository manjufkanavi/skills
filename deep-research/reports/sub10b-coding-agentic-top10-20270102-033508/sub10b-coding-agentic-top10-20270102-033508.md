# Top 10 Coding & Agentic Models Under 10B Parameters (Jan 2027)

**Research run:** 2027-01-02 · **Corpus:** 324 unique websites scraped via TinyFish search+fetch (41 queries) · Sources include HuggingFace, arXiv, GitHub, BenchLM, Artificial Analysis aggregators, OpenWeightsBench, labellerr, betterclaw, n1n.ai, qualiteg journal, aider.chat, plus vendor model cards.

**Scope:** open-weight models with **<10B total parameters**, ranked on *coding* (LiveCodeBench, SWE-bench Verified/Pro, HumanEval+, MBPP+, BigCodeBench, EvalPlus, Aider polyglot) and *agentic* (BFCL v4, τ²-Bench, Terminal-Bench, "Works With Agents") benchmarks. Evidence tiers: ✅ CONFIRMED (model card/paper), 🔶 community/independent harness, ⚠️ vendor self-reported only.

---

## The Top 10

### 1. Qwen3.5-9B (Alibaba, Apache 2.0) — the sub-10B class king
- MMLU-Pro **82.5%**, GPQA Diamond **81.7%** — top-tier of ALL open models a year ago; beats previous-gen Qwen3-30B on most benchmarks at ⅓ the size ✅ (model card, labellerr roundup)
- **BFCL-V4 66.1**, **τ²-Bench 79.1** — best-in-class agentic tool use at this size ✅ (Qwen card)
- Qualiteg ECI small category: 0.7485, reasoning-enabled 🔶
- Gated DeltaNet hybrid, natively multimodal, 128K–262K ctx, ~6 GB at Q4. Best all-rounder; weakest area is raw SWE-bench (53.2) unless fine-tuned.

### 2. Ornith 1.5 9B (Ornith AI, MIT) — best sub-10B coding AGENT
- Qwen3.5-9B base, RL fine-tuned for agentic coding ⚠️ vendor runs (5-run averaged): **SWE-bench Verified 70.6** (vs 53.2 base), **Terminal-Bench 2.1 46.2** (vs 21.3 base)
- Independent benchgap estimate 73.4% 🔶; Qualiteg small cat #4 (0.6909) 🔶
- Community consensus pick for local coding agents on 8 GB VRAM (`ornith-1.5:9b`, 6.55 GB, MIT). Thinking-before-answer model.

### 3. Qwen3.5-4B (Alibaba, Apache 2.0) — small-category ECI leader
- **Qualiteg small category #1: 0.7352** 🔶 — ahead of every other sub-10B model on that independent board
- OpenWeightsBench coding composite **82.1/100** 🔶; same architecture family as the 9B (multimodal, thinking mode)
- Fits 8 GB cards whole even at 64K context (~5.5 GB with cache). The efficiency champion.

### 4. MiniCPM5-2B (OpenBMB, Apache 2.0) — absurd capability per byte
- **LiveCodeBench v6 69.1**, **SWE-bench Verified 46.4**, AIME 2026 86.5 ✅ (model card) — frontier-adjacent numbers from a **2.5B** model in ~1.5 GB
- Training data released (UltraData). Terminal-Bench only 8.6% ⚠️ — strong single-shot code, weaker long-horizon terminal agents.

### 5. Seed-Coder-8B (ByteDance) — strongest pure code-completion 8B
- Paper (arXiv 2506.03268): leads the ~8B family across EvalPlus/HumanEval+/MBPP+/BigCodeBench; Instruct scores 84.8/78.7/85.2 on its headline suites ✅ (paper tables)
- Data-curation-at-scale recipe ("let the code model curate data for itself"). Best pick for completion/refactor workloads; not an agent specialist.

### 6. IBM Granite 4.1 8B (Apache 2.0) — enterprise codegen + tool calling
- **HumanEval 87.2%** — highest in every sub-10B roundup ✅/⚠️ (labellerr; IBM card lineage: granite-4.0-h-small scored 76–84 pass@1)
- Beats IBM's old 32B MoE on most production benchmarks; 131K ctx (512K ext.), 12 languages, RAG/tool-calling tuned
- Caveat: agentic weakness — Terminal-Bench 20.6% ⚠️ (IBM's own run). Generation ≠ agent.

### 7. Gemma 4 E4B (Google, Apache 2.0) — the agent/edge pick
- OpenWeightsBench coding **88.5/100** 🔶; tool-use category 85.0 on same backend vs Gemma 3 12B's 100 🔶
- Runs at ~5 GB at 4-bit, native audio input, 128K ctx; built for constrained-hardware agents
- Predecessor Gemma 3 4B IT still respected: HumanEval 71.3%, GSM8K 89.2% ✅.

### 8. SmolLM3 3B (Hugging Face, Apache 2.0) — agent-execution gold medalist
- **n1n.ai "Works With Agents" round 2: 93.3 — #1 overall**, beating Claude Sonnet 4 and GPT-5 variants on agentic coding execution 🔶 (independent 32-model benchmark)
- Best 3B model on HF's own suite; /think mode, 64K ctx, ~2 GB. Hypothesis: small models keep "tool-call purity" that over-reasoned big models lose.

### 9. Phi-4-mini (Microsoft, MIT) — reasoning-dense runner-up
- **Works With Agents: 90.0 — #2 overall** 🔶; ARC-Challenge **83.7%** (highest in size class), GSM8K 88.6% ✅
- 3.8B params, ~2.5 GB Q4, 128K ctx. The reasoning/edge all-rounder; Phi-4-mini-reasoning adds CoT.

### 10. Qwen3-8B (Alibaba, Apache 2.0) — proven legacy + RL-upgrade path
- LiveCodeBench ~40.6–46.7 🔶 (ultrabench/sota2); BenchGecko 37.6 — leads its small-model board
- RLVR fine-tune **X-Coder-RL-Qwen3-8B hits 64.0 on LiveCodeBench** ✅ — evidence the base rewards agentic post-training more than any new flagship refresh
- Huge fine-tune ecosystem; dual think/no-think mode; still the safe default if you can't take Qwen3.5.

---

## Honorable mentions
- **Qwen2.5-Coder-7B** — dated (2024, 32K ctx) but still the go-to for FIM editor autocomplete ✅
- **Yi-Coder-9B** — only sub-10B model >20% pass rate on its hard repo-level eval; 70.3% avg accuracy ✅ (HF blog)
- **GLM-4-9B** — HumanEval 71.8 ✅ but superseded two generations over
- **LFM2.5 8B-A1B** (Liquid) — fastest tool-call latency at this size, thin benchmark coverage
- **DeepSeek-R1-Distill-Qwen-7B** — best math CoT (GSM8K 92.8) but not a coder/agent

## Key findings
1. **The sub-10B ceiling moved up violently in 2026.** Qwen3.5-9B's GPQA 81.7 was top-5 open-source territory six months ago; MiniCPM5-2B posts LiveCodeBench 69.1 at 1.5 GB.
2. **Agentic ≠ generative.** Granite 4.1 8B tops HumanEval (87.2) yet scores 20.6 on Terminal-Bench; Ornith 1.5 9B and Qwen3.5 win agents via RL post-training, not pretraining scale.
3. **Independent harnesses disagree with vendor cards.** On n1n's agent benchmark a 3B model (SmolLM3) beat frontier API models; treat ⚠️ vendor SWE-bench numbers (Ornith 70.6) as directional until independently reproduced.
4. **RL fine-tunes beat model refreshes at this size.** X-Coder-RL (+23 pts LCB on Qwen3-8B) and OmniCoder-9B (+61% relative Terminal-Bench) show the biggest sub-10B gains come from trajectory/RLVR training on established bases.

## References (top sources)
huggingface.co blog/model cards (Qwen3.5, MiniCPM5, Ornith, X-Coder, Yi-Coder) · arxiv.org 2506.03268 (Seed-Coder), 2503.17793 (Ling-Coder-Lite evals) · benchlm.ai (Terminal-Bench, BFCL-v4, tau-bench boards) · openweightsbench.com · labellerr.com sub-10B roundup · awesomeagents.ai small-model leaderboard · betterclaw.io 8GB-VRAM guide · explore.n1n.ai Works-With-Agents round 2 · journal.qualiteg.com ECI rankings · ultrabench.ai · sota2.com · benchgap.net · aider.chat leaderboards · benchmarklist.com