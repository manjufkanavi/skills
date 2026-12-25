# OpenRouter Inference Provider Prompt Cache Hit Rate Ranking (High to Low)

**Check date:** December 26, 2026 | **FX Rate:** INR 92.8311 / USD (FBIL/RBI Dec 24, 2026)  
**Target Workload (`~/.hermes/state.db`):** 5,879,421,794 (`5.8794 B`) gross input + 25,261,128 (`0.0253 B`) output tokens across 264 Hermes/Splash sessions (`32,794` calls; `98.58%` local prefix reuse rate)

---

## Executive Summary

Your intuition is backed by hard live telemetry: **leaving OpenRouter on default load-balanced or lowest-sticker-price routing nearly doubles to triples your actual bill** because backend inference providers vary from **96.04%** prompt cache hit rate down to **0.00%**.

Two separate **Top 5 High-to-Low Rankings** matter for your decision:

1. **For your exact model (`qwen/qwen4-35b-a3b`, 19 live endpoints, weighted average 80.82%):**
   - **#1 Pearl Research** (`pearl-research/fp8`) — **96.04%** cache hit rate -> **$33.80 / INR 3,137.54** for your lifetime workload
   - **#2 Nextbit** (`nextbit/fp4`) — **92.48%** -> **$51.62 / INR 4,791.72**
   - **#3 Modal** (`modal/fp8`) — **90.58%** -> **$58.24 / INR 5,406.77**
   - **#4 Inworld** (`inworld/us`) — **89.11%** -> **$63.13 / INR 5,860.57**
   - **#5 Chutes** (`chutes/fp4`) — **84.25%** -> **$47.75 / INR 4,432.85** *(2nd cheapest overall due to lower FP4 base pricing)*

2. **Across OpenRouter platform-wide open-weight models (`>= 3` models & `>= 5B` tokens audited across 8 models):**
   - **#1 Parasail** — **93.44%** token-weighted cache hit rate across `33.55B` tokens / 5 models (confirmed by Parasail's OpenRouter 2026 mixed-GPU engineering study reporting ~90% agent cache rates)
   - **#2 Morph** — **93.15%** across `43.09B` tokens / 3 models
   - **#3 inference.net** — **93.04%** across `203.92B` tokens / 3 models
   - **#4 Modal** — **92.27%** across `68.42B` tokens / 5 models
   - **#5 River** — **91.37%** across `110.43B` tokens / 3 models

By contrast, `qwen/qwen4-35b-a3b`'s cheapest uncached sticker route (**Venice** at `$0.0200/M` list) has `supports_implicit_caching = False` and **0.00%** cache hits, costing **$120.97 / INR 11,229.39** for the same Splash workload—**3.58x more expensive** than **Pearl Research**.

---

## 1. Top 5 Providers on `qwen/qwen4-35b-a3b` (High to Low)

Data extracted live on `2026-12-26` from `openrouter.ai/qwen/qwen4-35b-a3b` (`providerSummaries`) and `/api/v1/models/qwen/qwen4-35b-a3b/endpoints`. Effective prices already incorporate OpenRouter's live observed cache hits and misses; workload costs apply those effective rates directly to `5.879421794 B` input and `0.025261128 B` output tokens at `INR 92.8311 / USD`.

| Rank | Provider (`tag`) | Cache Hit Rate | Quant / Ctx | Implicit Cache | List In / Cache Read / Out (USD/M) | Effective In / Out (USD/M) | Volume Tracked | Your Lifetime Cost (USD / INR) |
|---:|---|---:|---|---|---|---:|---:|---:|
| **1** | **Pearl Research** (`pearl-research/fp8`) | **96.04%** | `fp8` / 1,048,576 | `True` | `$0.0400` / `$0.0030` / `$0.3000` | `$0.00446` / `$0.29970` | 18.14B | **$33.80 / INR 3,137.54** |
| **2** | **Nextbit** (`nextbit/fp4`) | **92.48%** | `fp4` / 1,048,576 | `True` | `$0.0600` / `$0.0030` / `$0.3500` | `$0.00728` / `$0.34966` | 15.88B | **$51.62 / INR 4,791.72** |
| **3** | **Modal** (`modal/fp8`) | **90.58%** | `fp8` / 1,048,576 | `True` | `$0.0600` / `$0.0030` / `$0.3600` | `$0.00836` / `$0.35962` | 13.02B | **$58.24 / INR 5,406.77** |
| **4** | **Inworld** (`inworld/us`) | **89.11%** | `unknown` / 983,040 | `True` | `$0.0600` / `$0.0030` / `$0.3600` | `$0.00919` / `$0.35965` | 14.47B | **$63.13 / INR 5,860.57** |
| **5** | **Chutes** (`chutes/fp4`) | **84.25%** | `fp4` / 1,048,576 | `True` | `$0.0360` / `$0.0018` / `$0.2200` | `$0.00718` / `$0.21925` | 1.19B | **$47.75 / INR 4,432.85** |

### Why Sticker Price Lies: All 19 `qwen/qwen4-35b-a3b` Endpoints Ranked

Comparing the full 19-endpoint spread exposes why price-sorting routers fail agent workloads:

| Rank | Endpoint | Hit Rate | List Input /M | Effective Input /M | Tracked Vol | Takeaway |
|---:|---|---:|---:|---:|---:|---|
| 1 | `Pearl Research` (`fp8`) | **96.04%** | `$0.0400` | **`$0.00446`** | 18.14B | Highest hit rate AND lowest cost (`$33.80`) |
| 2 | `Nextbit` (`fp4`) | **92.48%** | `$0.0600` | `$0.00728` | 15.88B | Reliable FP4 cache retention |
| 3 | `Modal` (`fp8`) | **90.58%** | `$0.0600` | `$0.00836` | 13.02B | Top-tier FP8 consistency across models |
| 4 | `Inworld` (`us`) | **89.11%** | `$0.0600` | `$0.00919` | 14.47B | 983K ctx limit |
| 5 | `Chutes` (`fp4`) | **84.25%** | `$0.0360` | `$0.00718` | 1.19B | Lower volume, very cheap cached FP4 |
| 6 | `Morph` (`fp8`) | 83.82% | `$0.0600` | `$0.01219` | 2.20B | 95%+ on GLM-5.4, solid here |
| 7 | `CoreWeave` (`bf16`) | 82.56% | `$0.0600` | `$0.01293` | 40.16B | Full BF16 weights, large traffic |
| 8 | `Prime Intellect (2)` (`fp8`) | 82.25% | `$0.0600` | `$0.01310` | 16.54B | Standard tier |
| 9 | `DeepInfra` (`fp4`) | 81.82% | `$0.0600` | `$0.01335` | 13.15B | `$87.55 / INR 8,126.92` |
| 10 | `Prime Intellect (1)` (`flex`) | 80.50% | `$0.0300` | `$0.00705` | 119.83B | Dominant volume leader (`$45.97 / INR 4,267.47`) |
| 11 | `DekaLLM` | 73.06% | `$0.0600` | `$0.01827` | 0.03B | Tiny volume |
| 12 | `Prime Intellect (3)` (`fast`) | 71.81% | `$0.1200` | `$0.03810` | 0.68B | Double base price for speed |
| 13 | `Featherless` (`bf16`) | 71.32% | `$0.0450` | `$0.01448` | 3.31B | Mid-pack BF16 |
| 14 | `Alibaba Cloud Int.` (`alibaba`) | 69.49% | `$0.0600` | `$0.02040` | 5.19B | `impl=False`, `cw=$0.075/M` (`$129.03 / INR 11,977.96`) |
| 15 | `Wafer` (`fp8`) | 66.45% | `$0.0300` | `$0.01200` | 3.82B | Only 262K ctx |
| 16 | `io.net` (`fp8`) | 58.21% | `$0.0450` | `$0.02004` | 0.63B | Only 262K ctx |
| 17 | `AkashML` (`fp8`) | 57.49% | `$0.0600` | `$0.02720` | 4.83B | Weak KV cache retention |
| 18 | `Darkbloom` (`int4`) | 42.59% | `$0.0240` | `$0.01423` | 6.23B | `$87.27 / INR 8,101.34` |
| 19 | `Venice` (`fp8`) | **0.00%** | **`$0.0200`** | **`$0.01993`** | 4.30B | **No cache discount (`impl=False`): `$120.97 / INR 11,229.39`** |
| -- | **OpenRouter Weighted Avg** | **80.82%** | -- | **`$0.00974`** | -- | **`$63.59 / INR 5,903.29`** |

**Key takeaway:** A naive cost-sorting router prioritizes **Venice** (`$0.0200/M`) and **Darkbloom** (`$0.0240/M`), yet **Venice** delivers `0.00%` cache savings (`INR 11,229.39` total) and **Darkbloom** loses over half the prefix (`42.59%` hits -> `INR 8,101.34`), whereas **Pearl Research** (`$0.0400/M` sticker) hits `96.04%` caching and cuts the effective input rate to **`$0.00446/M`** (`INR 3,137.54`). Note also that **Alibaba Cloud Int.** sits at #14 (`69.49%`) on `qwen4-35b-a3b` ONLY because it sets `supports_implicit_caching = false`: clients that do not attach explicit `cache_control: {"type": "ephemeral"}` blocks get zero cache reuse while paying normal input rates, whereas on `qwen/qwen4-max` (where Anthropic/OpenAI-style callers or Alibaba's flagship workflow attach `cache_control`), Alibaba Cloud Int. achieves **86.60%–91.08%**.

---

## 2. Platform-Wide OpenRouter Cache Ranking (Cross-Model Audit)

Because providers deploy different hardware and KV-cache architectures depending on model demand, we audited live `providerSummaries` across **8 active open-weight models** (`qwen/qwen4-35b-a3b`, `qwen/qwen3.6-35b-a3b`, `qwen/qwen4-max`, `qwen/qwen3.8-27b`, `z-ai/glm-5.4`, `moonshotai/kimi-k3.1-pro`, `deepseek/deepseek-v4.1-flash`, `deepseek/deepseek-v3.2`).

### Top 5 Multi-Model Providers (`>= 3` audited models and `>= 5B` tracked tokens)

| Rank | Provider | Token-Weighted Cache Hit | Endpoint Mean Hit | Audited Models / Endpoints | Volume Tracked | Per-Model Breakdown |
|---:|---|---:|---:|---:|---:|---|
| **1** | **Parasail** | **93.44%** | 80.46% | 5 / 6 | 33.55B | `kimi-k3.1-pro` 95.2%, `deepseek-v4.1-flash` 89.1%, `qwen3.6-35b-a3b` 80.8% (#1), `qwen3.8-27b` 71.5%, `glm-5.4` 58.4% |
| **2** | **Morph** | **93.15%** | 91.67% | 3 / 4 | 43.09B | `glm-5.4` 95.4%, `kimi-k3.1-pro` 92.4%, `qwen4-35b-a3b` 83.8% |
| **3** | **inference.net** | **93.04%** | 91.03% | 3 / 8 | 203.92B | `kimi-k3.1-pro` 95.9%, `deepseek-v4.1-flash` 91.6%, `glm-5.4` 89.2% |
| **4** | **Modal** | **92.27%** | 82.99% | 5 / 5 | 68.42B | `glm-5.4` 93.5%, `kimi-k3.1-pro` 92.1%, `qwen4-35b-a3b` 90.6%, `deepseek-v4.1-flash` 82.3%, `qwen3.8-27b` 56.4% |
| **5** | **River** | **91.37%** | 83.84% | 3 / 3 | 110.43B | `kimi-k3.1-pro` 94.3%, `deepseek-v4.1-flash` 91.7%, `qwen3.8-27b` 65.5% |

**Notable 6–14 cross-model contenders:** **Wafer** (`90.81%`, `231.62B`), **Alibaba Cloud Int.** (`89.83%`, `76.05B`, up to `93.15%` on `deepseek-v4.1-flash` & `92.41%` on `glm-5.4`), **CoreWeave** (`89.44%`, `339.48B`—strong on high-volume DeepSeek/Qwen4-35B, weak 12.5% on low-traffic Qwen3.6), **Crusoe** (`88.75%`), **Baseten** (`88.66%`), **DeepInfra** (`81.91%`, 7 models—`90.8%` kimi / `89.2%` glm / `86.7%` deepseek-v4.1 / `81.8%` qwen4-35b). By contrast, **Fireworks** (`55.38%–57.50%` on `kimi-k3.1-pro`), **AkashML** (`37.32%`), **Darkbloom** (`36.62%`), and **Venice** (`0.00%`) lag severely. Single-model specialists with extreme cache scores also appear on flagship endpoints (`Particle AI` 97.02% on `kimi-k3.1-pro`, `Inferact vLLM` 96.63% on `glm-5.4`, `Sail Research` 96.22% on `kimi-k3.1-pro`, `Friendli` 95.39% on `glm-5.4`, and `Pearl Research` 96.04% on `qwen4-35b-a3b`).

---

## 3. Forum, Community & Engineering Benchmark Consensus

1. **OpenRouter State of AI (2026):** Across 75 open-weight inference providers processing at least `5B` agentic prompt tokens, the **median agentic cache hit rate reached `91%`**; **61 of 75** exceeded `80%` and **41 of 75** exceeded `90%`. Agentic API keys now read **>90% of prompt tokens from KV cache**, making uncached load balancing the single biggest cost multiplier for coding agents.
2. **Parasail OpenRouter 2026 Mixed-GPU Study (`parasail.io`):** Parasail documented scaling its OpenRouter agentic cache hit rate from **~34% to ~90%** across heterogeneous GPU clusters using cache-aware routing and KV-cache management, noting that an uncached token costs **~8x** a cached prefix read on typical agent payloads. This independently matches our cross-model #1 live measurement (`93.44%`).
3. **Atakan Gul's OpenRouter Agent Benchmark (`atakangul.com`, 700 agent calls):** Demonstrates two critical traps on OpenRouter:
   - **Same cache hits, 1.7x price gap:** On DeepSeek, both **CoreWeave** and **DeepInfra** achieved strong cache hits, yet CoreWeave charged ~`1.7x` DeepInfra's effective token rate, and default routing split ~50% of calls to CoreWeave.
   - **One-field fix & invalidation bugs:** Pinning the provider (`provider.order`) raised savings from **27% to 43%**; placing a dynamic timestamp near the top of the system prompt broke prefix caching across *every* model (`0%` hits); and a 6-minute idle gap dropped Haiku from `91%` to `33%`.
4. **Reddit & GitHub Issue Consensus (`r/openrouter`, `r/SillyTavernAI`, `OpenClaw #9600`):**
   - *"Pocketing cache savings" (`r/SillyTavernAI` PSA):* Some upstream providers run KV caching internally to save compute while advertising zero or minimal `input_cache_read` discounts (`Venice` on `qwen/qwen4-35b-a3b` has `input_cache_read = None / $0.0000`).
   - *"10-32x more" & "cache rehits" (`r/openrouter`):* Users who leave routing unlocked bounce between nodes or hit providers that evict cold KV blocks under contention, resetting long 100K-token coding threads to full input price.
   - *Gateway benchmarks (`keln.ai`):* Independent AI-gateway tests show why prefix-preserving session stickiness separates ~90% cache efficiency from <40% churn.

---

## 4. OpenRouter Routing Mechanics You Must Configure Correctly

From OpenRouter's official Prompt Caching guide (`openrouter.ai/docs/guides/best-practices/prompt-caching`):

- **How Provider Sticky Routing works:** Once a request uses prompt caching, OpenRouter pins subsequent requests for that model to the **same provider endpoint** whenever `cache_read < prompt` pricing, keeping KV blocks warm across turns with a **60-minute inactivity timeout** (reset on every call) and automatic failover if the provider errors.
- **CRITICAL TRAP — `provider.order` disables automatic sticky routing:** OpenRouter explicitly warns that setting `provider.order` overrides sticky routing. If you list `[A, B, C]` with fallbacks enabled and `A` throttles once, traffic spills to `B` cleanly but breaks your prefix cache cleanly as well. Always pair a single-provider or cache-tested primary list with **`"allow_fallbacks": false`** for batch/overnight autonomous runs, or **`["Pearl Research", "Chutes"]`** if availability outranks maximum hit rate.
- **Session Routing Hints:** Pass `session_id` (body field or `x-session-id` header) or OpenAI's `prompt_cache_key` so OpenRouter hashes conversation affinity reliably even if suffixes mutate.
- **Explicit vs Implicit (`cache_control`):** `Pearl Research`, `Nextbit`, `Modal`, `Inworld`, `Chutes`, `DeepInfra`, and `Prime Intellect` all have `supports_implicit_caching: true` (zero `cache_control` markup needed—OpenAI chat format works out of the box!). `Alibaba Cloud Int.` has `supports_implicit_caching: false` and charges a `1.25x` write premium (`$0.075/M`), so leave Alibaba out unless your client explicitly injects `cache_control: {"type": "ephemeral"}` on system/tool blocks.
- **Keep Prefixes Deterministic:** Never interpolate changing timestamps, UUIDs, or dynamic tool lists at the top of Hermes's system prompt; put volatile runtime context at the tail of the system message or in a later user message.

---

## 5. Recommended Hermes + OpenRouter Configuration

If you route `qwen/qwen4-35b-a3b` through OpenRouter instead of local Splash (`http://127.0.0.1:8000/v1`):

```json
{
  "model": "qwen/qwen4-35b-a3b",
  "provider": {
    "order": ["Pearl Research", "Chutes"],
    "allow_fallbacks": false,
    "sort": "price"
  }
}
```

- **Primary choice (`Pearl Research`):** Highest observed cache hit rate on OpenRouter (**96.04%**), `fp8` precision, full `1,048,576` context, implicit prefix caching (`$0.003/M` cache read), and lowest lifetime cost (**$33.80 / INR 3,137.54** for `5.8794 B` in / `0.0253 B` out).
- **Backup / Budget FP4 (`Chutes` or `Prime Intellect` flex):** **84.25%** (`$47.75 / INR 4,432.85`) or **80.50%** at `119.8B` capacity (`$45.97 / INR 4,267.47`) if `Pearl Research` saturates.
- **Exclude explicitly (`ignore: ["Venice", "Darkbloom", "Alibaba"]`):** Prevents OpenRouter from routing to `0.00%` uncached `Venice`, `42.59%` `Darkbloom`, or explicit-only `Alibaba` (`69.49%` without `cache_control`).

---

## 6. References

1. [OpenRouter — `qwen/qwen4-35b-a3b` Live Provider Cache Hit Telemetry](https://openrouter.ai/qwen/qwen4-35b-a3b)
2. [OpenRouter API — `qwen/qwen4-35b-a3b` Endpoints & Pricing](https://openrouter.ai/api/v1/models/qwen/qwen4-35b-a3b/endpoints)
3. [OpenRouter Docs — Prompt Caching & Sticky Routing](https://openrouter.ai/docs/guides/best-practices/prompt-caching)
4. [OpenRouter Docs — Provider Selection & Routing](https://openrouter.ai/docs/guides/routing/provider-selection)
5. [OpenRouter — State of AI (2026)](https://openrouter.ai/state-of-ai)
6. [OpenRouter — `qwen/qwen3.6-35b-a3b` Live Telemetry](https://openrouter.ai/qwen/qwen3.6-35b-a3b)
7. [OpenRouter — `qwen/qwen4-max` Live Telemetry](https://openrouter.ai/qwen/qwen4-max)
8. [OpenRouter — `qwen/qwen3.8-27b` Live Telemetry](https://openrouter.ai/qwen/qwen3.8-27b)
9. [OpenRouter — `z-ai/glm-5.4` Live Telemetry](https://openrouter.ai/z-ai/glm-5.4)
10. [OpenRouter — `moonshotai/kimi-k3.1-pro` Live Telemetry](https://openrouter.ai/moonshotai/kimi-k3.1-pro)
11. [OpenRouter — `deepseek/deepseek-v4.1-flash` Live Telemetry](https://openrouter.ai/deepseek/deepseek-v4.1-flash)
12. [OpenRouter — `deepseek/deepseek-v3.2` Live Telemetry](https://openrouter.ai/deepseek/deepseek-v3.2)
13. [Parasail Blog — OpenRouter 2026 Report: ~90% Cache Hit Rate on Mixed GPUs](https://www.parasail.io/blog/openrouter-2026-report-parasail-cache-rate-mixed-gpus)
14. [Atakan Gul — Same Cache Hits, 1.7x the Price (OpenRouter Routing)](https://atakangul.com/blogs/prompt-caching-openrouter-routing/)
15. [Keln AI — Gateway Benchmark: DeepSeek V4.1 Flash](https://keln.ai/blog/ai-gateway-benchmark-deepseek-v4-1-flash)
16. [GitHub OpenClaw #9600 — OpenRouter Prompt Caching & `cache_control`](https://github.com/openclaw/openclaw/issues/9600)
17. [Reddit `r/openrouter` — Paying 10-32x More Without Caching](https://www.reddit.com/r/openrouter/comments/1uf3ij4/is_anyone_else_paying_1032x_more_on_openrouter/)
18. [Reddit `r/openrouter` — Low Cache Hit Rate Troubleshooting](https://www.reddit.com/r/openrouter/comments/1vj36de/low_cache_hit_rate_when_using_openrouter/)
19. [Reddit `r/openrouter` — Cache Rehit Struggles from Provider Switching](https://www.reddit.com/r/openrouter/comments/1vm07qs/struggling_with_cache_rehits_due_to_provider/)
20. [Reddit `r/SillyTavernAI` — PSA: Some OpenRouter Providers Pocket Cache Savings](https://www.reddit.com/r/SillyTavernAI/comments/1te5kj4/psa_some_openrouter_providers_are_pocketing_your/)
