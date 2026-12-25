# Qwen4-35B-A3B Provider Prompt Cache Hit Rate Analysis

**Checked:** December 26, 2026 (`2026-12-26`) | **Model:** `Qwen/Qwen4-35B-A3B` (`qwen/qwen4-35b-a3b`) | **Primary Telemetry Window:** December 18–25, 2026 (OpenRouter), November–December 2026 (Artificial Analysis, Requesty, PathGuided)

## Executive Summary

Across live multi-provider telemetry and controlled multi-turn benchmarks, **there is no single universal "winner" without separating OpenRouter production telemetry from controlled apples-to-apples benchmarks and native explicit-cache APIs**:

1. **Highest Measured Cache Hit Rate on OpenRouter (Production Traffic):** **Pearl Research (`pearl-research/fp8`)** ranks **#1** among all 19 standard OpenRouter endpoints at **96.04%** across **18.142B tokens**, achieving the lowest effective input price on the market at **$0.00446/M tokens** (`$0.04/M` list input, `$0.003/M` cache read). **Nextbit (`nextbit/fp4`)** is #2 at **92.48%** (**15.879B tokens**, `$0.00728/M` effective input, 330 ms p50 latency), and **Modal (`modal/fp8`)** is #3 at **90.58%** (**13.023B tokens**, `$0.00836/M` effective input).
2. **Highest Measured Cache Hit Rate in Controlled Multi-Turn Benchmarks (Artificial Analysis):** Among the 4 direct/major providers evaluated on identical multi-turn agentic workloads, **CoreWeave (BF16)** ranks **#1** at **81.46%** (`$0.5676`–`$0.58` cost per Intelligence Index task), ahead of **Alibaba Cloud (75.00%)**, **Bitdeer AI (72.49%)**, and **DeepInfra (61.28%)**. Notably, CoreWeave's OpenRouter production cache hit rate (**82.56%** across 40.158B tokens) closely matches its controlled benchmark (**81.46%**).
3. **Highest Measured Cache Hit Rate on Direct/Pinned Single-Provider Setups:** **Requesty Gateway** measures **TensorX (EU, BF16)** at **86%** over 7-day production traffic (`$0.0136/M` effective rate), while **Alibaba Cloud Model Studio** natively supports **deterministic Explicit Cache** (`prompt_cache_breakpoint` / automatic caching with 5-minute or 1-hour TTL, ≥1,024 tokens) — and workload-pinned runs on OpenRouter's Alibaba endpoint achieved **95.91%** Build cache hit rate across 302.77M tokens in PathGuided's 102-run Spec Gym study.
4. **Biggest Cost Trap to Avoid:** **Venice (`venice/fp8`)** advertises the lowest list input price (`$0.020/M`) on OpenRouter, but `supports_implicit_caching` is `false` and its observed cache hit rate is **0.00%**, making its effective input price (**$0.01993/M**) **4.47× higher** than Pearl Research (**$0.00446/M**) and **2.83× higher** than Prime Intellect Flex (**$0.00705/M**) for cache-heavy agentic loops.

---

## 1. Model Architecture & Why Prompt Caching Is Critical for Qwen4-35B-A3B

Alibaba released `Qwen/Qwen4-35B-A3B` on **December 4, 2026** under the **Apache 2.0** license (`1,048,576`-token native context window, multimodal text + image + video input, reasoning efforts `none`/`low`/`high`/`xhigh`). Its internal architecture creates unusual serving and caching requirements:

* **Sparse MoE + Large Embedding Footprint:** 35B total routed/shared parameters with ~3B active per token (256 experts: 8 routed + 1 shared), plus ~20.5B per-layer n-gram embedding (PLE) parameters and 2B MTP parameters.
* **Hybrid Attention (Gated DeltaNet + Qwen Sparse Attention):** Rather than uniform causal attention across all layers, Qwen4-35B-A3B interleaves linear/recurrent state layers (**Gated DeltaNet / GDN**) with sparse full-attention layers (**Qwen Sparse Attention / QSA**).
* **Serving Consequence:** Standard prefix-caching implementations that only snapshot uniform transformer KV blocks cannot safely slice or reuse prefix state across Qwen4 layers. Providers must run hybrid-aware KV/state managers (such as vLLM's Hybrid KV Cache Manager or LMCache's `LMCacheMPConnector` with `--separate-object-groups`) and maintain **prefix-aware sticky routing** so consecutive agent turns hit the same GPU worker or shared L2/L3 KV tier.

Because Qwen4-35B-A3B defaults to `reasoning_effort="high"` and supports 1M context, agentic coding loops routinely send 40K–100K+ repeated prefix tokens per turn. Standard cache-read pricing (`$0.003/M` vs `$0.06/M` base input) represents a **95% discount**, meaning **cache hit rate + cache read price dominate total bill** far more than base input price.

---

## 2. OpenRouter Production Telemetry (19 Standard + 2 TEE Endpoints)

Live telemetry extracted from `https://openrouter.ai/qwen/qwen4-35b-a3b` and `https://openrouter.ai/api/v1/models/qwen/qwen4-35b-a3b/endpoints` (checked December 26, 2026; chart window December 18–25, 2026). OpenRouter's volume-weighted average across all standard endpoints is **80.82% cache hit rate**, **$0.009739/M** effective input, and **$0.250619/M** effective output.

> **Methodology caveat:** OpenRouter's `cacheHitRate` measures actual production traffic served by each endpoint. High hit rates reflect **both** provider KV-cache retention/sticky routing **and** the workload mix hitting that endpoint (e.g., coding agents vs. one-shot prompts).

| Rank | Provider (OpenRouter Tag) | Quant | Cache Hit Rate | Volume (Tokens) | List Input /M | Cache Read /M | Effective Input /M | List Output /M | p50 Latency | p50 Speed (t/s) | ZDR |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| 1 | **Pearl Research** (`pearl-research/fp8`) | FP8 | **96.04%** | 18.142B | $0.0400 | $0.0030 | **$0.00446** | $0.3000 | 787 ms | 163 | Yes |
| 2 | **Nextbit** (`nextbit/fp4`) | FP4 | **92.48%** | 15.879B | $0.0600 | $0.0030 | **$0.00728** | $0.3500 | 330 ms | 194 | Yes |
| 3 | **Modal** (`modal/fp8`) | FP8 | **90.58%** | 13.023B | $0.0600 | $0.0030 | **$0.00836** | $0.3600 | 386 ms | 175 | Yes |
| 4 | **Inworld** (`inworld/us`) | Unstated | **89.11%** | 14.469B | $0.0600 | $0.0030 | **$0.00919** | $0.3600 | 366 ms | 227 | Yes |
| 5 | **Chutes** (`chutes/fp4`) | FP4 | **84.25%** | 1.189B | $0.0360 | $0.0018 | **$0.00718** | $0.2200 | 2,353 ms | 49 | No |
| 6 | **Morph** (`morph/fp8`) | FP8 | **83.82%** | 2.200B | $0.0600 | $0.0030 | $0.01219 | $0.3600 | 235.5 ms | 164 | Yes |
| 7 | **CoreWeave** (`coreweave/bf16`) | BF16 | **82.56%** | 40.158B | $0.0600 | $0.0030 | $0.01293 | $0.3600 | 314 ms | 183 | Yes |
| 8 | **Prime Intellect** (`primeintellect/fp8`) | FP8 | **82.25%** | 16.542B | $0.0600 | $0.0030 | $0.01310 | $0.3600 | 339 ms | 289 | Yes |
| 9 | **DeepInfra** (`deepinfra/fp4`) | FP4 | **81.82%** | 13.150B | $0.0600 | $0.0030 | $0.01335 | $0.3600 | 380 ms | 198 | Yes |
| 10 | **Prime Intellect** (`primeintellect/flex`) | FP8 | **80.50%** | 119.825B | $0.0300 | $0.0015 | **$0.00705** | $0.1800 | 368.5 ms | 261.5 | Yes |
| 11 | **DekaLLM** (`dekallm`) | Unstated | **73.06%** | 0.031B | $0.0600 | $0.0030 | $0.01827 | $0.3600 | 863 ms | 127.5 | Yes |
| 12 | **Prime Intellect** (`primeintellect/fast`) | FP8 | **71.81%** | 0.675B | $0.1200 | $0.0060 | $0.03810 | $0.7200 | 459.5 ms | 361 | Yes |
| 13 | **Featherless** (`featherless/bf16`) | BF16 | **71.32%** | 3.314B | $0.0450 | $0.0022 | $0.01448 | $0.2700 | 899 ms | 93 | Yes |
| 14 | **Alibaba Cloud Int.** (`alibaba`) | Unstated | **69.49%** | 5.186B | $0.0600 | $0.0030 | $0.02040 | $0.3600 | 944 ms | 80 | No |
| 15 | **Wafer** (`wafer/fp8`) | FP8 | **66.45%** | 3.819B | $0.0300 | $0.0030 | $0.01200 | $0.1800 | 256 ms | 146 | Yes |
| 16 | **io.net** (`io-net/fp8`) | FP8 | **58.21%** | 0.634B | $0.0450 | $0.0023 | $0.02004 | $0.2680 | 537 ms | 135 | Yes |
| 17 | **AkashML** (`akashml/fp8`) | FP8 | **57.49%** | 4.827B | $0.0600 | $0.0030 | $0.02720 | $0.3600 | 573 ms | 94 | No |
| 18 | **Darkbloom** (`darkbloom/int4`) | INT4 | **42.59%** | 6.232B | $0.0240 | $0.0012 | $0.01423 | $0.1440 | 471 ms | 123 | No |
| 19 | **Venice** (`venice/fp8`) | FP8 | **0.00%** | 4.297B | $0.0200 | None | $0.01993 | $0.1500 | 793 ms | 125 | Yes |

### Variant Endpoints (`:tee` and `:batch`)

* **`qwen/qwen4-35b-a3b:tee`:** **Chutes** posts **72.09%** cache hit rate (227.8M tokens, `$0.01134/M` effective input), outperforming **Cohere** at **50.36%** (1.648B tokens, `$0.01506/M` effective input).
* **`qwen/qwen4-35b-a3b:batch`:** No prompt-cache telemetry published in OpenRouter's `providerSummaries`.

---

## 3. Controlled Multi-Turn Benchmarks (Artificial Analysis, Requesty, PathGuided)

To separate provider caching efficiency from OpenRouter traffic-mix bias, independent harnesses evaluate identical multi-turn agentic workloads:

### A. Artificial Analysis (`Qwen4 35B A3B (Xhigh)`, Controlled Multi-Turn Agentic Sessions)

Source: `https://artificialanalysis.ai/models/qwen4-35b-a3b/providers` (4 direct API providers benchmarked on identical workloads; median cache hit rate over 4-week window):

| Rank | Provider | Controlled Cache Hit Rate | List Input /M | Cache Hit Price /M | Cache Discount | Cost / Intelligence Index Task | Time / Task |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | **CoreWeave** | **81.46%** | $0.06 | $0.003 | 95% | **$0.5676** (~$0.58) | 18.2 min |
| 2 | **Alibaba Cloud** | **75.00%** | $0.06 | $0.003 | 95% | **$0.6882** (~$0.71) | 46.0 min |
| 3 | **Bitdeer AI** | **72.49%** | $0.06 | **$0.030** | **50%** | **$1.3759** (~$1.42) | **12.8 min** |
| 4 | **DeepInfra** | **61.28%** | $0.06 | $0.003 | 95% | **$0.9442** (~$0.97) | 19.0 min |

**Key takeaway from Artificial Analysis:** **CoreWeave** achieves both the highest controlled cache hit rate (**81.46%**) and the lowest cost per task (**$0.5676**), while serving full **BF16** weights. **Bitdeer AI** is the fastest (**12.8 min/task**), but its weak 50% cache discount (`$0.03/M` cache hit vs `$0.003/M` everywhere else) makes it **2.4× more expensive per task** than CoreWeave.

### B. Requesty Gateway & PathGuided Spec Gym

* **Requesty Gateway (`tensorx/qwen4-35b-a3b`):** Across 7-day production traffic (average 80,776 tokens/request), **TensorX (EU, BF16, ZDR)** achieved an **86% cache hit rate**, cutting effective blended token cost by 78% (from `$0.0623/M` uncached to `$0.0136/M`), with 703 ms TTFT, 276 tok/s, and 99.7% success rate.
* **PathGuided Spec Gym (102-run isolated coding harness, Dec 6–11, 2026):** Pinned to OpenRouter's Alibaba endpoint (`openrouter-alibaba/qwen/qwen4-35b-a3b:xhigh`), sequential multi-turn coding sessions (`1,333` turns, `302.77M` Build tokens, `80.1%` >100K context) sustained **95.91%** Build cache hit rate and **88.83%** Review cache hit rate.

---

## 4. Why Hit Rates Diverge: Explicit vs. Implicit Caching & Sticky Routing

1. **Alibaba Native Explicit Cache vs. Implicit Cache (`69.49%` vs. `95.91%`):**
   * On Alibaba Cloud Model Studio directly (`qwen4-35b-a3b`), **Explicit Cache** (`prompt_cache_breakpoint` / `cache_control` or automatic caching with `5m` or `1h` TTL, minimum **1,024 tokens**, up to 20 content blocks) provides **deterministic cache hits** as long as the prefix matches and TTL has not expired (`$0.075/M` 5m write, `$0.12/M` 1h write, `$0.003/M` read).
   * **Implicit Cache** (used when no explicit cache parameters are passed, including via OpenRouter's `alibaba` adapter) is best-effort and non-deterministic across load-balanced nodes, explaining why OpenRouter's `alibaba` endpoint averages **69.49%** while sticky single-session builds hit **95.91%**.
2. **OpenRouter Sticky Routing & `session_id`:**
   * By default, OpenRouter hashes the first system/developer message and first non-system message to pin subsequent turns to the same endpoint for up to **60 minutes** of inactivity.
   * **Trap for agents:** If an agent mutates timestamps, dynamic repo state, or tool lists at the top of the prompt, automatic hashing breaks and OpenRouter may re-route or miss the provider's KV cache. Passing an explicit `session_id` (body) or `x-session-id` (header) preserves endpoint stickiness from turn 1.
   * Setting `provider.order` disables OpenRouter's automatic sticky fallback behavior if misconfigured; pin a single high-cache provider slug deliberately rather than rotating across multiple providers.
3. **Provider-Side Pricing & Quantization Trade-offs:**
   * **Pearl Research (`fp8`)** combines the highest hit rate (**96.04%**) with `$0.04/M` base input and `$0.003/M` cache read, giving the lowest effective input cost (**$0.00446/M**), though output is `$0.30/M` and p50 latency is higher (`787 ms`).
   * **Prime Intellect Flex (`primeintellect/flex`, FP8)** has a lower hit rate (**80.50%**) on 119.8B tokens—the highest volume on OpenRouter—yet its `$0.03/M` input, `$0.0015/M` cache read, and `$0.18/M` output yield **$0.00705/M** effective input and **$0.18/M** output (`261.5 t/s`), often beating higher-hit-rate `$0.36/M`-output hosts on total request cost when output tokens exceed ~10% of input.
   * **CoreWeave (`coreweave/bf16`)** is the top choice when **full BF16 precision** (no FP8/FP4 quantization loss) and **controlled-benchmark #1 caching (81.46% AA / 82.56% OR)** are both required.

---

## 5. Practical Recommendation Matrix

| Priority / Use Case | Best Provider / Route | Cache Hit Rate | Why It Wins |
|---|---|---|---|
| **Highest OpenRouter Hit Rate & Lowest Effective Input Cost** | **Pearl Research** (`pearl-research/fp8`) | **96.04%** (OpenRouter) | #1 hit rate across 18.14B tokens; `$0.00446/M` effective input, ZDR enabled. |
| **Best Overall Agentic Cost (Input + Output Combined) on OpenRouter** | **Prime Intellect Flex** (`primeintellect/flex`, FP8) | **80.50%** (OpenRouter, 119.8B toks) | Half-price cache read (`$0.0015/M`) + `$0.18/M` output + `261.5 t/s` speed. |
| **Best Controlled-Benchmark Hit Rate & Full BF16 Precision** | **CoreWeave** (`coreweave/bf16` or direct Forge) | **81.46%** (AA) / **82.56%** (OR) | #1 on Artificial Analysis multi-turn benchmark (`$0.5676/task`), unquantized BF16, 40.16B OR volume. |
| **Fastest High-Cache Low-Latency FP8/FP4 Endpoints** | **Nextbit** (`fp4`, 330 ms) / **Modal** (`fp8`, 386 ms) / **Inworld** (366 ms, 227 t/s) | **92.48%** / **90.58%** / **89.11%** | Top-4 OpenRouter cache hit rates with <400 ms p50 TTFT and ZDR. |
| **Deterministic SLA Caching (Explicit TTL Breakpoints)** | **Alibaba Cloud Model Studio (Direct)** | **75.00%** (AA) to **95.91%** (pinned) | Native `prompt_cache_breakpoint` / 5m & 1h TTL guarantees deterministic prefix reuse. |
| **EU ZDR Gateway Alternative** | **TensorX via Requesty** (`tensorx/qwen4-35b-a3b`, BF16) | **86%** (Requesty 7d) | Strong BF16 caching (`$0.003/M` read, `$0.0136/M` effective) with EU ZDR. |
| **Avoid for Multi-Turn / Agentic Loops** | **Venice** (`venice/fp8`) & **Darkbloom** (`darkbloom/int4`) | **0.00%** / **42.59%** | Venice disables caching entirely (`$0.01993/M` eff input = 4.47× Pearl Research). |

---

## References

1. OpenRouter — Qwen4 35B A3B Model Page & Live Provider Telemetry: https://openrouter.ai/qwen/qwen4-35b-a3b
2. OpenRouter — Qwen4 35B A3B Endpoints API: https://openrouter.ai/api/v1/models/qwen/qwen4-35b-a3b/endpoints
3. OpenRouter — Qwen4 35B A3B (TEE) Variant Telemetry: https://openrouter.ai/qwen/qwen4-35b-a3b:tee
4. OpenRouter — Qwen4 35B A3B (Batch) Variant: https://openrouter.ai/qwen/qwen4-35b-a3b:batch
5. OpenRouter Docs — Prompt Caching & Provider Sticky Routing (`session_id`): https://openrouter.ai/docs
6. Artificial Analysis — Qwen4 35B A3B API Provider Benchmarking & Cache Hit Rate: https://artificialanalysis.ai/models/qwen4-35b-a3b/providers
7. Artificial Analysis — Prompt Caching Cost & Performance Analysis Across Providers: https://artificialanalysis.ai/models/caching
8. Artificial Analysis — Qwen4 35B A3B Model Overview: https://artificialanalysis.ai/models/qwen4-35b-a3b
9. Requesty — Qwen4 35B A3B (TensorX EU BF16 7-Day Telemetry): https://www.requesty.ai/model/alibaba/qwen4-35b-a3b
10. Alibaba Cloud Model Studio — Explicit Cache (Qwen4 Series): https://www.alibabacloud.com/help/en/model-studio/explicit-cache-qwen4.md
11. Alibaba Cloud Model Studio — `qwen4-35b-a3b` Pricing, Context Limits & Capabilities: https://www.alibabacloud.com/help/en/model-studio/qwen4-35b-a3b
12. PathGuided — Qwen4 35B-A3B 102-Run Spec Gym Evaluation & OpenRouter Cache Trap: https://pathguided.com/models/updates/2026-12-06-qwen4-35b-a3b-era2
13. Routed — Qwen4 35B A3B, Where the Cache Price Matters More Than the Rate: https://routed.sh/models/qwen4-35b-a3b.md
14. Routed — Prompt Caching Discount Comparison (23 Models): https://routed.sh/data/cache-discounts
15. BroadRouter — Qwen4 35B A3B API Pricing Across Providers (Novita, Alibaba, CoreWeave, DeepInfra): https://broadrouter.com/llm-api-pricing/qwen4-35b-a3b/
16. InferenceIndex — Qwen4 35B A3B API Pricing (17 Providers & Self-Hosting Cost): https://inferenceindex.dev/models/qwen-qwen4-35b-a3b/
17. ModelFlare — Qwen4-35B-A3B API Pricing, vLLM & llama.cpp Setup: https://modelflare.dev/articles/qwen4-35b-a3b-api
18. Velobase — Qwen4 35B A3B Provider Catalog: https://velobase.io/models/qwen/qwen4-35b-a3b
19. ProviderBench — Fastest Qwen4 35B A3B Inference Providers: https://providerbench.ai/models/qwen/qwen4-35b-a3b/fastest
20. LMCache — Hybrid Attention & Prefix Caching with `LMCacheMPConnector` (`--separate-object-groups`): https://lmcache.ai
21. PathGuided — Qwen4 35B A3B Benchmarks: https://pathguided.com/models/qwen4-35b-a3b
22. LLM Pricing — Qwen4 35B-A3B Pricing: https://llmpricing.dev/m/alibaba/qwen4-35b-a3b/
23. Artificial Analysis — Alibaba Cloud Provider Profile: https://artificialanalysis.ai/providers/alibaba_cloud
24. GitHub (`anomalyco/models.dev`) — `qwen4-35b-a3b.toml`: https://github.com/anomalyco/models.dev/blob/dev/providers/alibaba/models/qwen4-35b-a3b.toml
25. OptimToken — Qwen4 35B A3B (TEE) API Pricing: https://optimtoken.optimnow.io/models/alibaba/qwen4-35b-a3b-tee
