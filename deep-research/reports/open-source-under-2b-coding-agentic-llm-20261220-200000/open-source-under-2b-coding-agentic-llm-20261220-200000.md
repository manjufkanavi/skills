---
topic: Most capable open-source models under 2B parameters for coding and agentic purposes
date: 2026-12-20
source: Deep Research (Hugging Face official model cards, vendor technical blogs, BenchLM, LLMBenchmark, MacPaw & Apple Silicon evaluations)
criteria: Open-weight and OSI-open-source language models strictly under 2.0B total parameters (with borderline >2B total models audited separately), evaluated on function calling, agentic harnesses, and coding benchmarks
---

# Most Capable Open-Source Models Under 2B Parameters for Coding and Agentic Workloads (Dec 2026)

**Research date:** 20 December 2026 · **Sources:** 61 primary model cards, technical blogs, and independent benchmark pages collected via serialized deep-research fetch (`pages.json`).

---

## Executive Summary & Verdict

Evaluating "open source under 2B parameters" in late 2026 requires separating **two strict boundary definitions**—**open-weights vs. OSI-approved open source (Apache 2.0 / MIT)** and **total parameters vs. non-embedding/effective parameters**—because several popular "2B" models actually exceed 2.0B total weights:

1. **Overall Capability Leader (Open Weights, Strictly < 2.0B Total): [`LiquidAI/LFM3-1.7B`](https://huggingface.co/LiquidAI/LFM3-1.7B)** (**1.73B total parameters**, 256K context, tri-hybrid architecture, ~1 GB at 4-bit).
   - **Why it wins:** Post-trained explicitly inside real agent harnesses (`Hermes Agent`, `Pi`, `OpenClaw`) with multi-domain on-policy distillation (MOPD) and agentic RL, plus deferred `search_tools` support for large tool catalogs.
   - **Published scores (`VENDOR-REPORTED`):** **BFCL v4 `71.39`**, **ToolSandbox `80.36`**, **$\tau^3$-bench `68.01`**, **SWE-bench Verified `43.40%`** (OpenCode harness, up to 250 turns), **Terminal-Bench 2.1 `12.92%`**, **LiveCodeBench v6 `73.46%`**, **IFEval `96.66%`**.
   - **Independent & real-world evidence (`PARTIAL / MIXED`):** MacPaw's 65-task macOS agent evaluation reported **64% task success** vs. `Qwen3.5-2B`'s 48% (using 58% fewer tokens and <1% stuck rate vs. 15%). However, BenchLM and LLMBenchmark note **0 independent BFCL/SWE-bench replications** as of Dec 2026, and Artificial Analysis recorded `0.0%` on FrontierCode 2.0 and Terminal-Bench 4.0.
   - **License caveat:** Uses **LFM Open License v1.0** (not OSI-approved: free for research, non-profits, and commercial entities under **\$10M annual revenue**; paid license required at or above \$10M).
2. **Best Strictly OSI-Open-Source (< 2.0B Total, Apache 2.0): Split by Workload**
   - **Best Apache-2.0 Coding + Tool-Calling All-Rounder:** **[`ibm-granite/granite-4.0-1b`](https://huggingface.co/ibm-granite/granite-4.0-1b)** (**1.6B total**, 128K context, Apache 2.0) — **HumanEval `74%`**, **HumanEval+ `69%`**, **BigCodeBench `30.18%`**, **BFCL v3 `54.82%`**, native FIM + OpenAI-schema tool calling. Its Mamba-2 hybrid sibling **[`ibm-granite/granite-4.0-h-1b`](https://huggingface.co/ibm-granite/granite-4.0-h-1b)** (**1.5B**, Apache 2.0) trades slight BFCL/HumanEval points (**`50.21%`** / **`73%`**) for higher **MBPP (`69%`)** / **MBPP+ (`60%`)** and faster long-context throughput.
   - **Best Apache-2.0 Hybrid-Thinking & Ecosystem Integration:** **[`Qwen/Qwen3-1.7B`](https://huggingface.co/Qwen/Qwen3-1.7B)** (**1.7B total / 1.4B non-embedding**, 32K context, Apache 2.0) — **HumanEval `67.68%`**, **BFCL v3 `46.30%`** (Liquid eval) / **`28.41%`** (official FC), strong Qwen-Agent / MCP / vLLM / SGLang tooling.
   - **Best Apache-2.0 Pure Single-Function Code Completion:** **[`Qwen/Qwen2.5-Coder-1.5B-Instruct`](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct)** (**1.54B total / 1.31B non-embedding**, 32K context, Apache 2.0) — **HumanEval `70.7%`**, **HumanEval+ `66.5%`**, **MBPP `69.2%`**, **MBPP+ `59.4%`**, 8-language average `56.7%`, though weaker on competitive algorithmic problems (LiveCodeBench `~6.1%–6.8%`) and lacks modern agentic RL.
   - **Best Ultra-Compact (~1B) Long-Context Apache-2.0 Model:** **[`openbmb/MiniCPM5-1B`](https://huggingface.co/openbmb/MiniCPM5-1B)** (**1.08B total / 680M non-embedding**, 131K context, Apache 2.0, standard `LlamaForCausalLM`) — **LiveCodeBench v6 `33.5%`**, **BFCL `25.1%`**.
   - **Best Ultra-Low-Memory (0.25 GB) Apache-2.0 Tool Caller:** **[`prism-ml/Bonsai-1.7B`](https://huggingface.co/prism-ml/Bonsai-1.7B-gguf)** (**1.7B, Q1_0 1-bit GGUF**, Apache 2.0) — independent Apple Silicon M4 benchmark scored **BFCL `55.3%`** and **NexusRaven `54.2%`** at **0.4s/query** (requires PrismML `llama.cpp` fork or MLX).
3. **Parameter-Boundary Disqualifications (> 2.0B Total Marketing Traps):**
   - **[`openbmb/MiniCPM5-2B`](https://huggingface.co/openbmb/MiniCPM5-2B)** (**2.52B total**, **1.98B non-embedding**, Apache 2.0): Strictly exceeds 2.0B total parameters, though under 2.0B non-embedding. If your constraint is `< 2B non-embedding`, it is a standout Apache-2.0 alternative (**BFCL v4 `66.6%`**, **LiveCodeBench v6 `69.1%`**, **SWE-bench Verified `46.4%`**).
   - **[`Qwen/Qwen3.5-2B`](https://huggingface.co/Qwen/Qwen3.5-2B)** (**~2.27B total** including vision encoder, Apache 2.0): Exceeds 2.0B total; scores **BFCL v4 `43.6%`**, **TAU2-Bench `48.8%`**, **LiveCodeBench v6 `20.2%`**, **SWE-bench Verified `5.0%`** (per OpenBMB eval), and its card explicitly warns of thinking loops.
   - **[`google/gemma-4-E2B-it`](https://huggingface.co/google/gemma-4-E2B-it)** (**5.1B total** / **2.3B effective** via Per-Layer Embeddings, Apache 2.0): Disqualified on both total and active/effective parameter counts (**LiveCodeBench v6 `44.0%`**, **Tau2 `24.5%`**).

---

## Master Comparison Table: Verified Sub-2B Models (< 2.0B Total Parameters)

| Model | Total Params | Architecture | Context | License (OSI?) | Coding Highlights | Agentic / Tool Highlights | Evidence Tier |
|---|---|---|---|---|---|---|---|
| **`LiquidAI/LFM3-1.7B`** | **1.73B** | Tri-hybrid (13 conv, 5 SWA, 6 global attn) | 256K | LFM Open v1.0 (**No**: <\$10M rev free) | **LCB v6 `73.46%`**, SWE-Verified **`43.40%`**, Terminal-Bench 2.1 **`12.92%`** | **BFCL v4 `71.39`**, ToolSandbox **`80.36`**, MacPaw macOS **`64%`** | Vendor-reported + MacPaw; 0 indie BFCL/SWE runs |
| **`ibm-granite/granite-4.0-1b`** | **1.6B** | Dense Transformer (GQA, RoPE) | 128K | Apache 2.0 (**Yes**) | **HumanEval `74%`**, HE+ **`69%`**, BigCodeBench **`30.18%`**, FIM | **BFCL v3 `54.82`**, IFEval **`77.38%`** | Official IBM eval |
| **`ibm-granite/granite-4.0-h-1b`** | **1.5B** | Hybrid (36 Mamba-2 + 4 attn) | 128K | Apache 2.0 (**Yes**) | **HumanEval `73%`**, HE+ **`68%`**, **MBPP `69%`**, MBPP+ **`60%`**, FIM | **BFCL v3 `50.21`**, IFEval **`78.53%`** | Official IBM eval |
| **`Qwen/Qwen3-1.7B`** | **1.7B** (1.4B non-emb) | Dense Transformer (Think / No-Think) | 32K | Apache 2.0 (**Yes**) | HumanEval **`67.68%`**, HE+ **`60.96%`**, LCB **`14.87%`** (up to ~31% thinking) | BFCL v3 **`46.30`** (Liquid eval) / **`28.41%`** (FC) | Official + cross-vendor evals |
| **`tiiuae/Falcon-H1-1.5B-Deep-Instruct`** | **~1.55B** | Hybrid (Parallel Attention + Mamba-2) | 256K | Falcon-LLM License (**No**: custom terms) | **HumanEval `73.78%`**, HE+ **`68.9%`**, **LCB `23.87%`**, CRUXEval **`52.32%`** | IFEval **`83.5%`**, MT-Bench **`8.53`** (no BFCL score published) | Official TII eval |
| **`Qwen/Qwen2.5-Coder-1.5B-Instruct`** | **1.54B** (1.31B non-emb) | Dense Transformer (Code-specialized) | 32K | Apache 2.0 (**Yes**) | **HumanEval `70.7%`**, HE+ **`66.5%`**, **MBPP `69.2%`**, LCB **`~6.1%–6.8%`** | General coding / FIM focus; minimal native agentic RL | Official Qwen2.5-Coder paper |
| **`infly/OpenCoder-1.5B-Instruct`** | **1.5B** | Dense Transformer (Code-specialized) | 4K | `inf` License (**No**: permissive custom) | **HumanEval `72.5%`**, HE+ **`67.7%`**, **BigCodeBench `33.3%`**, LCB **`12.8%`** | Code generation only; 4K context limits agent loops | Official OpenCoder paper |
| **`katanemo/Arch-Function-1.5B`** | **1.5B** | Fine-tuned from Qwen2.5-Coder-1.5B | 32K | Katanemo Research (**No**: non-commercial) | Inherits Qwen2.5-Coder-1.5B base | **BFCL `56.20%`** (Oct 2024 board; Multi-turn `15.88%`) | Official Katanemo eval |
| **`prism-ml/Bonsai-1.7B`** | **1.7B** (0.25 GB Q1_0) | 1-bit / 1.58-bit Qwen3-1.7B arch | 32K–64K | Apache 2.0 (**Yes**) | Lightweight local coding / reasoning | **BFCL `55.3%`**, **NexusRaven `54.2%`** (0.4s/query on M4) | Independent Mac Mini M4 bench (`Manojb`) |
| **`openbmb/MiniCPM5-1B`** | **1.08B** (680M non-emb) | Dense `LlamaForCausalLM` (Think/No-Think) | 131K | Apache 2.0 (**Yes**) | **LCB v6 `33.5%`**, HumanEval+ **`78.7%`** (variant/reported) | **BFCL `25.1%`**, SGLang `minicpm5` XML parser | Official + `eval.cards` |
| **`LiquidAI/LFM2.5-1.2B-Instruct`** | **1.17B** | Hybrid (10 conv + 6 GQA) | 32K | LFM Open v1.0 (**No**: <\$10M rev free) | Explicitly **not recommended for programming** | **BFCL v3 `49.12`**, IFEval **`86.23%`**, IFBench **`47.33%`** | Official Liquid card |
| **`HuggingFaceTB/SmolLM2-1.7B-Instruct`** | **1.7B** | Dense Transformer | 8K | Apache 2.0 (**Yes**) | Older baseline (trails Qwen2.5-Coder & Granite 4.0) | **BFCL `27%`**, IFEval **`56.7%`** | Official HF card |
| **`facebook/MobileLLM-R1-950M`** | **0.95B** | Compact CoT Reasoning Decoder | — | FAIR Noncommercial (**No**: research-only) | **LCB v6 `19.9%`** | Reasoning-focused; not an agentic tool-caller | Official Meta / community eval |

---

## Deep Dive: Architectures, Benchmarks & Agentic Trade-Offs

### 1. LiquidAI `LFM3-1.7B` — The Tri-Hybrid Agentic Breakthrough (With Verification Caveats)

Released on **October 27, 2026**, [`LiquidAI/LFM3-1.7B`](https://huggingface.co/LiquidAI/LFM3-1.7B) is the only strictly sub-2B model post-trained end-to-end inside modern agentic harnesses (**Hermes Agent**, **Pi**, **OpenClaw**).

- **Architecture (`config.json`-verified):** 24 layers alternating **13 gated short convolutions** (kernel size 7), **5 sliding-window attention** layers (256-token window), and **6 global attention** layers (262,144-token context), using head-wise gated attention, partial RoPE, and sandwich normalization. Because convolutions dominate decode and keep rolling state tiny (~24 KB/layer in BF16), a full **128K context requires only 1.6 GB of KV cache** (vs. 4.3 GB for `Qwen3.5-4B` and 5.6 GB for `MiniCPM5-2B`).
- **Training & Agentic Tooling:** Pre-trained on 22T tokens (3.5T agentic/tool-call mid-training) followed by 1.75T SFT, mixed RL with length penalties, **Multi-domain On-Policy Distillation (MOPD)** from six specialist RL teachers (code, math, tool use, long context, agentic, enterprise), and **Agentic RL**. It uses XML-style tool calls and supports **deferred tool loading (`defer_loading=True` + `search_tools`)**, enabling a 1.7B model to navigate thousands of tool schemas without blowing its prompt budget.
- **What to trust vs. verify:** Liquid AI's model card reports `71.39` on BFCL v4, `80.36` on ToolSandbox, `43.40%` on SWE-bench Verified (OpenCode, 250 turns), and `73.46%` on LiveCodeBench v6. While MacPaw's external 65-task macOS evaluation (`64%` vs. `Qwen3.5-2B`'s `48%`, 58% fewer tokens) corroborates strong practical tool execution, **BenchLM (Dec 13, 2026) and LLMBenchmark confirm zero independent third-party BFCL or SWE-bench runs yet**, and Artificial Analysis recorded `0.0%` on harder zero-scaffold coding suites (`FrontierCode 2.0`, `Terminal-Bench 4.0`). Furthermore, Liquid's own README cautions: *"It is not recommended for agentic coding or complex multi-step reasoning due to its small size"*—meaning it excels at bounded harness tasks and tool routing, not open-ended multi-file architecture work.

### 2. Strictly OSI-Open-Source Leaders (Apache 2.0)

If your organization requires **OSI-compliant Apache 2.0** weights without Liquid AI's \$10M revenue cap:

- **IBM `Granite 4.0 Nano` (`granite-4.0-1b` at 1.6B & `granite-4.0-h-1b` at 1.5B):** Released Oct 28, 2025 under **Apache 2.0**, both support **128K context**, **Fill-in-the-Middle (FIM)** code completion, and OpenAI-schema tool calling. In IBM's evaluation suite, `granite-4.0-1b` leads Apache-2.0 sub-2B peers on **HumanEval (`74%`)**, **HumanEval+ (`69%`)**, and **BFCL v3 (`54.82%`)**, while the Mamba-2 hybrid `granite-4.0-h-1b` leads on **MBPP (`69%`)** and **MBPP+ (`60%`)** with lower long-context memory overhead.
- **Alibaba `Qwen3-1.7B` (1.7B total / 1.4B non-emb, Apache 2.0):** Offers seamless `enable_thinking` switching, 32K context, and unmatched inference ecosystem maturity (`Qwen-Agent`, `vLLM`, `SGLang`, `Ollama`, `llama.cpp`). Baseline BFCL v3 sits at `46.30` (Liquid eval) / `28.41%` (official FC), while community RL/SFT fine-tunes push function-calling accuracy substantially higher.
- **Alibaba `Qwen2.5-Coder-1.5B-Instruct` (1.54B total, Apache 2.0):** Still the cleanest Apache-2.0 choice for **pure single-function code generation, FIM IDE autocomplete, and multilingual syntax** (`70.7%` HumanEval, `66.5%` HumanEval+, `56.7%` across 8 languages), though weak at competitive algorithmic reasoning (`~6.1%–6.8%` LiveCodeBench) and multi-turn agent loops.
- **OpenBMB `MiniCPM5-1B` (1.08B total / 680M non-emb, Apache 2.0):** Uses standard `LlamaForCausalLM` (zero custom kernels), supports **131K context** and hybrid Think/No-Think mode, and natively integrates with SGLang's `minicpm5` XML tool parser. Its `33.5%` LiveCodeBench v6 score is strong for a true ~1B model, though its `25.1%` BFCL score trails `LFM3-1.7B` and `Granite 4.0-1B`.
- **PrismML `Bonsai-1.7B` (1.7B, Q1_0 1-bit GGUF, Apache 2.0):** Built on the Qwen3-1.7B architecture with 1-bit quantization-aware training. In `Manojb/small-llm-tool-use-bench` on an Apple M4 Mac Mini, it achieved **`55.3%` on BFCL** and **`54.2%` on NexusRaven** in **0.25 GB RAM** at **0.4s/query**—demonstrating that format-compliant tool calling survives extreme 1-bit compression, provided you use PrismML's `llama.cpp` fork or MLX.

### 3. Borderline "> 2B Total" Models Frequently Confused as Sub-2B

When strict parameter limits matter (hardware RAM, licensing/competition rules, or edge memory budgets), watch out for three models marketed in the "2B" tier that actually exceed **2.0B total parameters**:

| Model | Marketed As | Actual Total Params | Non-Emb / Active Params | License | Key Coding & Agentic Scores |
|---|---|---|---|---|---|
| **`openbmb/MiniCPM5-2B`** | "2B" | **2,516,756,480 (2.52B)** | 1.98B non-embedding | Apache 2.0 | **BFCL v4 `66.6%`**, **LiveCodeBench v6 `69.1%`**, **SWE-bench Verified `46.4%`**, Terminal-Bench v2.1 `8.6%`, $\tau^2$-Telecom `97.1%` |
| **`Qwen/Qwen3.5-2B`** | "2B" | **~2.27B** (incl. vision encoder) | ~2B class | Apache 2.0 | **BFCL v4 `43.6%`**, TAU2-Bench `48.8%`, LiveCodeBench v6 `20.2%`, SWE-bench Verified `5.0%` (OpenBMB eval); thinking-loop caveat |
| **`google/gemma-4-E2B-it`** | "E2B" | **5.1B** (with PLE embeddings) | **2.3B effective** | Apache 2.0 | **LiveCodeBench v6 `44.0%`**, Tau2 `24.5%`, Codeforces ELO `633`; BFCL `62.0%` / NexusRaven `47.9%` (M4 Q4_K_M eval) |

> **Practical takeaway:** If your threshold is **1.98B non-embedding** (or ~1.5 GB Q4_K_M memory) rather than 2.0B total weights, **`openbmb/MiniCPM5-2B`** (Apache 2.0, standard `LlamaForCausalLM`, 131K context) dramatically outperforms `Qwen3.5-2B` and `Gemma-4-E2B-it` on coding and agentic benchmarks.

---

## Practical Deployment Recommendations

1. **Local Mac / Mobile / Startup (< \$10M revenue) Agent & Coding Harness:** Choose **`LiquidAI/LFM3-1.7B`** (GGUF `Q4_0`/`Q4_K_M` or MLX 4-bit, ~1 GB RAM). Use `temperature=0.1, top_k=50, repetition_penalty=1.1`, enable XML tool parsing (`vLLM`/`SGLang`/`llama.cpp` with its chat template), and use deferred `search_tools` when exposing large MCP/API catalogs.
2. **Enterprise / Uncapped Commercial / Strict Apache-2.0 Agent + Code:** Choose **`ibm-granite/granite-4.0-1b`** (1.6B, best Apache-2.0 BFCL v3 + HumanEval) or **`ibm-granite/granite-4.0-h-1b`** (1.5B, if you need Mamba-2 speed at 128K context), or **`Qwen/Qwen3-1.7B`** if you rely heavily on `Qwen-Agent` / MLX / Ollama ecosystems and plan task-specific SFT/LoRA.
3. **Pure Local IDE Autocomplete / FIM (< 2B, Apache 2.0):** Choose **`Qwen/Qwen2.5-Coder-1.5B-Instruct`** (or `granite-4.0-h-1b` for 128K repo-level FIM).
4. **Hard Reality Check for Sub-2B Coding Agents:** Independent evaluations (`Manojb`, Artificial Analysis, Liquid AI's own card) confirm that while sub-2B models now handle **structured function calling, CLI routing, and single-function code generation** reliably when paired with strict schemas and tool parsers, they still hit sharp ceilings on complex API semantics (NexusRaven) and unassisted repository-scale software engineering compared with 4B–32B models.

---

## References (Primary Sources)

1. [LiquidAI/LFM3-1.7B Model Card (Hugging Face)](https://huggingface.co/LiquidAI/LFM3-1.7B)
2. [Introducing LFM3: Every Modality for Specialized Intelligence (Liquid AI Blog, Oct 27, 2026)](https://www.liquid.ai/blog/lfm3)
3. [LFM3: Technical Deep Dive into Liquid AI's Tri-Hybrid Multimodal Family (Local AI Zone)](https://local-ai-zone.github.io/blog/lfm3-deep-dive.html)
4. [LFM3-1.7B Benchmarks & Speed (BenchLM, Dec 13, 2026)](https://benchlm.ai/models/lfm3-1-7b)
5. [LFM3-1.7B Benchmarks, Pricing & Specs (LLMBenchmark, Dec 2026)](https://llmbenchmark.ai/models/liquid-lfm-3-1-7b)
6. [LiquidAI/LFM2.5-1.2B-Instruct Model Card (Hugging Face)](https://huggingface.co/LiquidAI/LFM2.5-1.2B-Instruct)
7. [LiquidAI/LFM2-1.2B-Tool Model Card (Hugging Face)](https://huggingface.co/LiquidAI/LFM2-1.2B-Tool)
8. [ibm-granite/granite-4.0-1b Model Card (Hugging Face)](https://huggingface.co/ibm-granite/granite-4.0-1b)
9. [ibm-granite/granite-4.0-h-1b Model Card (Hugging Face)](https://huggingface.co/ibm-granite/granite-4.0-h-1b)
10. [Qwen/Qwen3-1.7B Model Card (Hugging Face)](https://huggingface.co/Qwen/Qwen3-1.7B)
11. [Qwen/Qwen2.5-Coder-1.5B-Instruct Model Card (Hugging Face)](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct)
12. [Qwen/Qwen3.5-2B Model Card (Hugging Face)](https://huggingface.co/Qwen/Qwen3.5-2B)
13. [Qwen/Qwen3.5-0.8B Model Card (Hugging Face)](https://huggingface.co/Qwen/Qwen3.5-0.8B)
14. [openbmb/MiniCPM5-1B Model Card (Hugging Face)](https://huggingface.co/openbmb/MiniCPM5-1B)
15. [openbmb/MiniCPM5-2B Model Card (Hugging Face)](https://huggingface.co/openbmb/MiniCPM5-2B)
16. [tiiuae/Falcon-H1-1.5B-Deep-Instruct Model Card (Hugging Face)](https://huggingface.co/tiiuae/Falcon-H1-1.5B-Deep-Instruct)
17. [infly/OpenCoder-1.5B-Instruct Model Card (Hugging Face)](https://huggingface.co/infly/OpenCoder-1.5B-Instruct)
18. [katanemo/Arch-Function-1.5B Model Card (Hugging Face)](https://huggingface.co/katanemo/Arch-Function-1.5B)
19. [google/gemma-4-E2B-it Model Card (Hugging Face)](https://huggingface.co/google/gemma-4-E2B-it)
20. [HuggingFaceTB/SmolLM2-1.7B-Instruct Model Card (Hugging Face)](https://huggingface.co/HuggingFaceTB/SmolLM2-1.7B-Instruct)
21. [Manojb/small-llm-tool-use-bench (Apple Silicon M4 Benchmark)](https://huggingface.co/Manojb/small-llm-tool-use-bench)
22. [prism-ml/Bonsai-1.7B-gguf Model Card (Hugging Face)](https://huggingface.co/prism-ml/Bonsai-1.7B-gguf)
23. [facebook/MobileLLM-R1-950M Model Card (Hugging Face)](https://huggingface.co/facebook/MobileLLM-R1-950M)
24. [State of Open Source on Hugging Face: Fall 2026 (Nov 30, 2026)](https://huggingface.co/blog/huggingface/state-of-os-hf-fall-2026)
25. [LiquidAI/LFM3-1.7B Evaluation Results PR (Hugging Face Discussions #6)](https://huggingface.co/LiquidAI/LFM3-1.7B/discussions/6)
