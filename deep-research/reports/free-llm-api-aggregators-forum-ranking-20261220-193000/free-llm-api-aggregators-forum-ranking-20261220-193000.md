---
topic: Top 5 free AI API token aggregators similar to FreeLLMAPI based on forum feedback
date: 2026-12-20
source: Deep Research (Reddit, Hacker News, Linux.do, GitHub API & READMEs)
criteria: Tools that aggregate multiple providers' free AI API tokens/quotas behind a unified endpoint (like tashfeenahmed/freellmapi), ranked Top 5 by community feedback in developer forums
---

# Top 5 Free AI API Token Aggregators Similar to FreeLLMAPI (Forum-Ranked, Dec 2026)

**Research date:** 20 December 2026 · **Sources:** Cross-forum sentiment across Reddit (`r/LocalLLaMA`, `r/LLMDevs`, `r/SelfHostedAI`, `r/opencodeCLI`, `r/hermesagent`, `r/openrouter`, `r/ClaudeAI`, `r/codex`, `r/SideProject`), Hacker News, and Linux.do, verified against live GitHub API metadata (`gh api`, checked 20 Dec 2026).

---

## Executive Summary

- **What defines the `FreeLLMAPI` category:** [`tashfeenahmed/freellmapi`](https://github.com/tashfeenahmed/freellmapi) (**67,377 GitHub stars**, MIT, TypeScript) popularized local routers that bundle **dozens of free-tier provider quotas** (e.g., Google AI Studio, Groq, Cerebras, NVIDIA NIM, Mistral, OpenRouter `:free`) behind a single OpenAI/Anthropic-compatible `/v1` endpoint with `429` cooldowns, automatic failover, and encrypted local key storage.
- **Forum consensus on the Top 5 alternatives:**
  1. **OmniRoute** (`cheaper-inference/OmniRoute`, 95,179 stars) — Highest-starred, most feature-rich self-hosted upgrade to FreeLLMAPI with token compression and multi-account pooling.
  2. **OpenRouter (`:free` catalog & `openrouter/free`)** — Unmatched zero-setup hosted cloud aggregator; Reddit recommends the **"$10 deposit trick"** to lift the 50 RPD unfunded cap to ~1,000 RPD.
  3. **CLIProxyAPI** (`router-for-me/CLIProxyAPI`, 61,025 stars) — Fastest Go-based wrapper for pooling CLI/OAuth quotas across coding tools, though carrying the **loudest Reddit ban warnings**.
  4. **9Router** (`decolua/9router`, 33,576 stars) — Visual dashboard-first router with `Subscription → Cheap → Free` fallback chains and RTK tool-output compression (`-20% to -40%`).
  5. **LiteLLM Proxy** (`BerriAI/litellm`, 65,373 stars) — Safest, ToS-clean, production-grade BYOK gateway for pooling official free-tier API keys without OAuth spoofing, despite heavier setup.
- **Two recurring forum warnings:** (1) **OAuth/subscription proxying vs. official API keys**—routing consumer subscriptions or CLI logins through proxies risks invalidated tokens and account bans; (2) **"Ghost free tiers"**—public free endpoints deprecate models or return `402`/`429` faster than documentation updates, making automatic failover and multi-key pooling mandatory.

---

## Top 5 Free-Token Aggregators Compared

| Rank | Tool | Repo / Platform | GitHub Stars (20 Dec 2026) | Stack & License | Aggregation Model | Primary Forum Praise | Primary Forum Caveat |
|---|---|---|---|---|---|---|---|
| **1** | **OmniRoute** | [`cheaper-inference/OmniRoute`](https://github.com/cheaper-inference/OmniRoute) | **95,179** | TypeScript · MIT | Self-hosted gateway (540 providers, 78 w/ free access, 311 free models) | Multi-account round-robin, quota-aware fallback, RTK+Caveman compression | Fork drama vs. 9Router (`omniroute.online` sync), early security patches, OAuth ToS risk |
| **2** | **OpenRouter (`:free`)** | [`openrouter.ai`](https://openrouter.ai) | Hosted Cloud | Proprietary Cloud SaaS | Hosted meta-aggregator (`:free` catalog + `openrouter/free` router) | Zero setup, instant multi-model access, $10 deposit unlocks ~1,000 RPD | Unfunded cap (~20 RPM / 50 RPD), peak-hour `429`s, free models often log/train prompts |
| **3** | **CLIProxyAPI** | [`router-for-me/CLIProxyAPI`](https://github.com/router-for-me/CLIProxyAPI) | **61,025** | Go · MIT | Local Go proxy wrapping CLI/OAuth & API channels (+ `EasyCLI` GUI) | Very fast Go binary, multi-account balancing, broad coding-CLI support | **Highest ban risk** reported on Reddit for OAuth/subscription proxying |
| **4** | **9Router** | [`decolua/9router`](https://github.com/decolua/9router) | **33,576** | JavaScript · MIT | Local dashboard proxy (40+ providers, `Subscription → Cheap → Free`) | Clean GUI (`npx 9router`), RTK token saver (`-20% to -40%`), easy agent setup | Early hardcoded JWT audit findings (patched), OAuth fragility & ToS risk |
| **5** | **LiteLLM Proxy** | [`BerriAI/litellm`](https://github.com/BerriAI/litellm) | **65,373** | Python + Rust · `NOASSERTION` | Self-hosted BYOK gateway (100+ providers, config-based fallback) | Production reliability, virtual keys/budgets, zero ToS ban risk on official keys | No built-in free catalog/keyless mode; *"one more service to babysit"* |
| *Ref.* | *FreeLLMAPI* | [`tashfeenahmed/freellmapi`](https://github.com/tashfeenahmed/freellmapi) | *67,377* | *TypeScript · MIT* | *Self-hosted / desktop / mobile (87 free providers, 1,313 endpoints)* | *Native `/v1/messages` for Claude Code, AES-256-GCM keys, mobile server* | *30-day catalog delay on free tier ($19/yr live), weaker-model prompt stalls* |

---

## Detailed Breakdown & Forum Sentiment

### 1. OmniRoute (`cheaper-inference/OmniRoute`) — *Best Overall FreeLLMAPI Upgrade*
- **What it offers:** Built by Diego Souza (`diegosouzapw`), OmniRoute is a MIT-licensed local gateway (`localhost:20128/v1`) indexing **540 providers (78 with free access, 140+ with a free offer)** and **311 distinct free models (~11.8B monthly free tokens across cataloged offers)**. It supports OpenAI and Anthropic formats, encrypted local keys, quota-aware fallback chains, caching, and **RTK + Caveman stacked prompt compression** (reported 15–95%, ~89% average token savings on tool-heavy sessions).
- **What forum users love:** Across `r/LocalLLaMA`, `r/hermesagent`, `r/opencode`, and Hacker News, OmniRoute is widely cited as the most capable local router for keeping coding agents (`Claude Code`, `Codex`, `Cursor`, `Cline`, `Antigravity`) running continuously without hitting rate walls. Users specifically praise **multi-account pooling** (round-robining multiple free Google/Qwen/cloud accounts) and prompt compression stretching free quotas.
- **Forum criticisms & risks:**
  - **Fork & cloud-sync controversy:** Threads on `r/OpenSourceeAI` highlight that OmniRoute hard-forked from 9Router and replaced 9Router's self-deployable Cloudflare Worker sync code with endpoints pointing to `omniroute.online`, prompting privacy-conscious self-hosters to audit network calls carefully.
  - **Early security & ToS warnings:** Security-minded commenters flagged early fast-moving patches (path traversal/JWT handling) and warn that OAuth/cookie pass-throughs carry provider ban risks—sticking to official API-key free tiers is safer.

### 2. OpenRouter (`:free` Catalog & `openrouter/free`) — *Best Zero-Setup Hosted Aggregator*
- **What it offers:** OpenRouter is a hosted cloud meta-aggregator providing a unified OpenAI-compatible API across dozens of upstream providers, including a curated tier of **`:free` models** (such as free variants of Nemotron, Qwen, DeepSeek, and Gemma) plus an automatic **`openrouter/free` router** that picks an available zero-cost endpoint per request.
- **What forum users love:** Across `r/LocalLLaMA`, `r/LLMDevs`, `r/openrouter`, `r/RooCode`, and Hacker News, OpenRouter is the baseline recommendation when you do not want to run Docker/Node proxies or register 20 separate vendor accounts.
- **Forum criticisms & workarounds:**
  - **The 50 RPD wall & "$10 deposit trick":** Unfunded accounts are throttled (commonly cited on Reddit as **~20 RPM / 50 RPD**), which automated agents exhaust within minutes. The universal Reddit workaround is depositing **$10 once**—since `:free` calls cost `$0`, the balance remains untouched while lifting daily limits to **~1,000 RPD**.
  - **Peak-hour `429`s & privacy tradeoffs:** Users on `r/SillyTavernAI` and HN stress that popular `:free` models frequently return `429` under heavy load, and upstream free providers often log or train on prompts. Enabling OpenRouter's strict ZDR/non-training privacy toggles can hide most free endpoints.

### 3. CLIProxyAPI (`router-for-me/CLIProxyAPI`) — *Fastest Go Proxy for CLI & OAuth Quotas*
- **What it offers:** A lightweight, MIT-licensed **Go** proxy (with companion GUI [`EasyCLI`](https://github.com/router-for-me/EasyCLI)) that wraps **Antigravity, ChatGPT Codex, Claude Code, Grok Build, Muse Code, Devin, and Gemini CLI / AI Studio** into a unified OpenAI, Gemini, Claude, and Codex-compatible API service with multi-account load balancing.
- **What forum users love:** On `r/ClaudeAI`, `r/codex`, `r/opencodeCLI`, and Hacker News, CLIProxyAPI is credited as the foundational Go engine that lets developers point standard API clients and agent harnesses at existing CLI/OAuth allowances with minimal latency and memory footprint.
- **Forum criticisms & risks:**
  - **Loudest account-ban warnings:** Reddit threads contain repeated warnings from users who experienced **invalidated OAuth tokens or suspended accounts** when aggressively proxying subscription/CLI logins. Forums strongly advise **against** connecting primary paid accounts and recommend keeping strict rate pacing or using disposable/official API-key tiers instead.

### 4. 9Router (`decolua/9router`) — *Best Visual Dashboard & Fallback Combo UX*
- **What it offers:** A JavaScript/MIT local router (`npx 9router` or Docker on `localhost:20128/v1`) connecting **40+ providers and 100+ models**. Built around visual **Auto-Fallback combos** (`Subscription → Cheap → Free`), per-provider multi-account round-robin pooling, and **RTK Token Saver** (lossless compression of `git diff`, `grep`, and `ls` tool outputs cutting input tokens by **20–40%**).
- **What forum users love:** On `r/opencodeCLI`, `r/hermesagent`, and `r/coolgithubprojects`, users praise 9Router's low barrier to entry, clean quota dashboard, and seamless integration with Claude Code, Cursor, Cline, OpenClaw, and Codex.
- **Forum criticisms & risks:**
  - **Security & maintenance churn:** Security audits discussed on Reddit flagged early hardcoded/default JWT secret vulnerabilities (subsequently patched) and noted that maintaining TLS/header compatibility against upstream provider fingerprinting is a constant cat-and-mouse battle. Some users report occasional bugs with vision payloads or local environment crashes.

### 5. LiteLLM Proxy (`BerriAI/litellm`) — *Best ToS-Clean Self-Hosted Aggregator for Official Free Keys*
- **What it offers:** An enterprise-grade open-source AI gateway (Python SDK + Rust core) translating **100+ provider APIs** into one OpenAI-compatible endpoint with virtual keys, spend/rate-limit budgets, load balancing, and automatic failover.
- **What forum users love:** Across `r/LLMDevs`, `r/LocalLLaMA`, and Hacker News, LiteLLM is the consensus choice for developers who want **zero ToS risk**: you register free-tier API keys directly with legitimate providers (**Google AI Studio + Groq + Cerebras + NVIDIA NIM + OpenRouter `:free`**) and configure LiteLLM fallbacks across them. It works cleanly for both hobby projects and production promotion.
- **Forum criticisms & risks:**
  - **No free catalog out of the box & operational weight:** Unlike FreeLLMAPI, OmniRoute, or `freellmpool`, LiteLLM does not discover free endpoints or offer keyless start—you supply every key and YAML mapping. Both Reddit and HN users complain that as LiteLLM expanded into an enterprise platform, it became heavier to run (*"one more service to babysit"*) with occasional config friction.

---

## Honorable Mentions & Niche Specialists

| Project | Stars (20 Dec 2026) | Why Forums Mention It | Trade-off / Why Outside Top 5 |
|---|---|---|---|
| **[`QuantumNous/new-api`](https://github.com/QuantumNous/new-api)** *(successor to `songquanpeng/one-api`, 37,595★)* | **53,832** (Go, AGPL-3.0) | Dominant key-pooling & API transit/relay hub on **Linux.do** and self-hosted communities; supports key rotation, check-in scripts, and OpenAI/Claude/Gemini APIs. | Oriented toward key redistribution / relay servers rather than pre-bundled free provider catalogs. |
| **[`0xzr/freellmpool`](https://github.com/0xzr/freellmpool)** | **169** (Python, MIT) | Closest **Python-native FreeLLMAPI clone**: catalogs **24 free providers, 118 enabled routes, 470 models**, includes **keyless start** when public endpoints are up, `pip`/`uvx` CLI, and an MCP server. Praised on `r/SideProject` as *"saves glue code."* | Much newer and far smaller forum footprint than the 33K–95K-star gateways. |
| **[`maximhq/bifrost`](https://github.com/maximhq/bifrost)** + **[`quantum-free-router`](https://github.com/Zanshin15/quantum-free-router)** | **10,556** (Go, Apache-2.0) / **59** | Ultra-low-overhead Go AI/MCP gateway; `quantum-free-router` packages Bifrost presets for Google Gemini, NVIDIA NIM, OpenCode Zen, and KiloCode (`r/LocalLLM`, `r/hermesagent`). | Smaller free-router preset community; requires manual provider key setup. |
| **[`xtekky/gpt4free`](https://github.com/xtekky/gpt4free)** (`g4f`) | **67,236** (Python, GPL-3.0) | Historically famous for scraping free web chat interfaces into an API. | **Overwhelmingly criticized on Reddit (`r/LocalLLaMA`)** for constant breakages, CAPTCHAs, and unreliable reverse-engineered endpoints. |
| **[`mnfst/awesome-free-llm-apis`](https://github.com/mnfst/awesome-free-llm-apis)** & **[`open-free-llm-api/awesome-freellm-apis`](https://github.com/open-free-llm-api/awesome-freellm-apis)** (`freellm.net`) | **15,550** / **6,900** | Community-maintained directories (40–134+ free APIs, RPM/TPD limits, card/phone requirements) plus CLI lookup tools (`npx free-llm-models`). | Reference catalogs rather than routing proxies—used *to feed* keys into FreeLLMAPI, OmniRoute, or LiteLLM. |

> **Forum Clarification on Puter & Pollinations:** Reddit threads frequently clarify that [`HeyPuter/puter`](https://github.com/HeyPuter/puter) (**44,402 stars**) uses a **"user-pays" model** (free for the app developer to embed, but end-users hit Puter billing past a starter quota), while [`pollinations/pollinations`](https://github.com/pollinations/pollinations) (**5,389 stars**) acts as a lightweight creative/text endpoint rather than a multi-provider token pooler.

---

## Practical Selection Guide (Based on Forum Consensus)

1. **Want the closest drop-in upgrade to FreeLLMAPI with token compression?** → **OmniRoute** (audit/disable any external cloud sync if running strictly local, and prefer API keys over primary OAuth accounts).
2. **Want zero local setup in under 2 minutes?** → **OpenRouter `:free`** (plus a one-time **$10 credit** if you outgrow 50 requests/day, and check privacy toggles).
3. **Want a visual dashboard with easy `Subscription → Free` fallback?** → **9Router**.
4. **Want Python-first `uvx`/`pip` installation with keyless fallback + MCP?** → **freellmpool**.
5. **Want zero ToS/ban risk for long-running agents or production code?** → **LiteLLM Proxy** (or **New API** / **Bifrost**) fed with official free-tier API keys from **Google AI Studio, Groq, Cerebras, NVIDIA NIM, and OpenRouter `:free`**.

---

## References (Verified Repositories & Community Hubs)

1. FreeLLMAPI (`tashfeenahmed/freellmapi` · 67,377★): https://github.com/tashfeenahmed/freellmapi · https://freellmapi.co
2. OmniRoute (`cheaper-inference/OmniRoute` · 95,179★): https://github.com/cheaper-inference/OmniRoute · https://omniroute.online
3. OpenRouter (Hosted Aggregator & Free Models): https://openrouter.ai
4. CLIProxyAPI (`router-for-me/CLIProxyAPI` · 61,025★): https://github.com/router-for-me/CLIProxyAPI
5. EasyCLI (`router-for-me/EasyCLI` GUI): https://github.com/router-for-me/EasyCLI
6. 9Router (`decolua/9router` · 33,576★): https://github.com/decolua/9router · https://9router.com
7. LiteLLM (`BerriAI/litellm` · 65,373★): https://github.com/BerriAI/litellm · https://docs.litellm.ai/docs/
8. New API (`QuantumNous/new-api` · 53,832★): https://github.com/QuantumNous/new-api · https://www.newapi.ai
9. One API (`songquanpeng/one-api` · 37,595★): https://github.com/songquanpeng/one-api · https://oneapi.justsong.cn/
10. freellmpool (`0xzr/freellmpool` · 169★): https://github.com/0xzr/freellmpool · https://0xzr.github.io/freellmpool/
11. Bifrost (`maximhq/bifrost` · 10,556★): https://github.com/maximhq/bifrost · https://www.getmaxim.ai/bifrost
12. quantum-free-router (`Zanshin15/quantum-free-router` · 59★): https://github.com/Zanshin15/quantum-free-router
13. ai-wanderer (`sshnaidm/ai-wanderer` · 14★): https://github.com/sshnaidm/ai-wanderer
14. RobinLLM (`akumaburn/RobinLLM` · 24★): https://github.com/akumaburn/RobinLLM
15. gpt4free (`xtekky/gpt4free` · 67,236★): https://github.com/xtekky/gpt4free
16. Puter (`HeyPuter/puter` · 44,402★): https://github.com/HeyPuter/puter · https://puter.com
17. Pollinations (`pollinations/pollinations` · 5,389★): https://github.com/pollinations/pollinations · https://pollinations.ai
18. Awesome Free LLM APIs (`mnfst/awesome-free-llm-apis` · 15,550★): https://github.com/mnfst/awesome-free-llm-apis
19. Awesome FreeLLM APIs (`open-free-llm-api/awesome-freellm-apis` · 6,900★): https://github.com/open-free-llm-api/awesome-freellm-apis · https://freellm.net
20. Community Forums Surveyed: Reddit (`r/LocalLLaMA`, `r/LLMDevs`, `r/SelfHostedAI`, `r/opencodeCLI`, `r/hermesagent`, `r/openrouter`, `r/ClaudeAI`, `r/codex`, `r/SideProject`, `r/coolgithubprojects`), Hacker News (`news.ycombinator.com`), Linux.do (`linux.do`).
