# Memory- and CPU-Efficient Alternatives to Hermes Agent

> **Research Date:** December 21, 2026  
> **Host Baseline Verified:** Apple Mac Studio (`Mac16,9`, Apple M4 Max 16-core, 64 GB unified memory), where local **Hermes Agent v0.23.6** (`Python 3.14.9`) gateway (`PID 1233`) was measured at **334,016 KB (~326 MiB / 334 MB) RSS** and **8.7% active CPU** (`33m09s` cumulative CPU time), backed by **5.8 GB** in `~/.hermes/hermes-agent` and **1.8 GB** in `~/.hermes/tools`.  
> **Target Optimization Scope:** Low-RAM / low-CPU deployments across `$5` Linux VPS instances (512 MB–1 GB RAM), single-board computers (Raspberry Pi / RISC-V), microcontrollers (`$5`–`$10` ESP32-S3), and lean macOS/Linux workstations.

---

## 1. Executive Verdict

If you want **maximum memory and CPU efficiency** while keeping Hermes Agent's core pattern — multi-channel chat gateway, MCP tools, cron scheduling, Markdown skills, and persistent memory — **compile-native Rust, Go, and Zig agents cut idle RAM by 15x–300x** compared to Python (`Hermes Agent`: ~334 MB RSS) and TypeScript/Node.js (`OpenClaw`: ~394 MB–3.1+ GB).

| Tier | Best Pick | Repo & Stars | Language (Bytes) | Claimed vs. Measured Idle RAM | Binary Size / Startup | Best Use Case |
|---|---|---|---|---|---|---|
| **Ultra-Minimalist (Edge / SBC)** | **NullClaw** | [nullclaw/nullclaw](https://github.com/nullclaw/nullclaw) · ⭐ 8,261 | Zig (99.9%) | **~1 MB peak RSS** (measured via `/usr/bin/time -l`) | **678 KB** / `<2 ms` (Apple Silicon), `<8 ms` (0.8 GHz) | Sub-10 MB servers, `$5` ARM/RISC-V boards, dense multi-agent hosting |
| **Best All-Round Low-Footprint Gateway** | **ZeroClaw** | [zeroclaw-labs/zeroclaw](https://github.com/zeroclaw-labs/zeroclaw) · ⭐ 33,840 | Rust (100.0%) | `<5 MB` claimed / **~5–10 MB QA idle** (grows w/ embeddings or browser sidecar) | **3.4–8.8 MB** / `<10 ms` | Always-on `$5` VPS, 30+ channels, SOP cron engine, supervised security |
| **Best Go / Cross-Arch Embedded** | **PicoClaw** | [sipeed/picoclaw](https://github.com/sipeed/picoclaw) · ⭐ 30,219 | Go (89.6%), TS (9.7%) | `<10 MB` core / **10–20 MB** disclosed on recent PR builds | **~8–15 MB** / `<1 s` (0.6–0.8 GHz core) | Raspberry Pi Zero 2 W, RISC-V/MIPS/ARM boards, native `SKILL.md` + MCP |
| **Best Feature-Parity Rust Server** | **Moltis** | [moltis-org/moltis](https://github.com/moltis-org/moltis) · ⭐ 3,027 | Rust (65.3%), HTML (9.1%), TS (8.5%), Swift (6.2%) | **~30–70 MB idle** (200–400 MB peak with local index/UI) | **~44–60 MB** single binary | Workstation/Mac Mini/VPS needing Web UI, Apple Containers, voice, FTS+vector |
| **Best Embeddable Rust SDK + Server** | **MicroClaw** | [microclaw/microclaw](https://github.com/microclaw/microclaw) · ⭐ 760 | Rust (91.7%), TS (4.1%) | **Low tens of MB** (SQLite WAL, no separate vector DB) | Single Rust binary / crate | Rust embedding or lightweight Telegram/Discord/Slack server with Seatbelt/Landlock |
| **Best Lean Python Alternative** | **NanoBot** | [HKUDS/nanobot](https://github.com/HKUDS/nanobot) · ⭐ 50,892 | Python (53.3%), TS (44.7%) | **~149 MiB** (8 live sessions, README) / **~100–189 MB** 3rd-party idle | Python package / `>30 s` on 0.8 GHz | Users who want Python hackability at ~2x lower RAM than Hermes |
| **Bare-Metal Microcontroller** | **MimiClaw** | [memovai/mimiclaw](https://github.com/memovai/mimiclaw) · ⭐ 5,865 | C (69.6%), Lua (20.8%) | **~1–5 MB PSRAM** (no Linux OS) | Firmware on 16 MB flash / 8 MB PSRAM | `$5`–`$10` ESP32-S3 chip running Telegram + cron + Lua skills 24/7 |

---

## 2. Why Hermes Agent Uses ~334 MB RSS and 5.8 GB on Disk

Hermes Agent (`NousResearch/hermes-agent`, ⭐ 274,809, `67.9% Python / 28.2% TypeScript`) is engineered as a **full-spectrum self-improving research & coding platform**, not a minimal message router. Inspecting the local installation (`v0.23.6`, `pyproject.toml`, `gateway/platforms/`, and `tools/`) explains its baseline footprint:

1. **Interpreter + Exact-Pinned Python Ecosystem:** Running on Python 3.14.9, every core session loads `openai==2.54.0`, `pydantic==2.14.1`, `cryptography==50.0.2`, `httpx[socks]`, `firecrawl-anydoc`, `prompt_toolkit`, `rich`, `ruamel.yaml`, `croniter`, and `snowballstemmer`.
2. **Disk Footprint (~7.6 GB Combined):** `~/.hermes/hermes-agent` (`5.8 GB`) plus `~/.hermes/tools` (`1.8 GB`) bundle local Python/Node runtimes, git history, skills hubs, and media/extraction helpers.
3. **Always-Loaded Feature Surface:** Multi-platform gateway (`api_server.py`, webhooks, OpenAI routes), 100+ built-in tool modules (`delegate_task_tool.py`, `session_search_tool.py` with FTS5, `skill_manager_tool.py`, `code_execution_tool.py`, `browser_tool.py`, `computer_use`, `tts_tool.py`, `vision_tools.py`), and 6 terminal backends (local, Docker, SSH, Modal, Daytona, Vercel Sandbox).

> **Important Nuance on CPU & LLM Inference:** When calling **cloud LLM APIs**, idle CPU across Hermes (`~0.4%` quiet, `~8.7%` active on M4 Max) and Rust/Go/Zig agents is low; compiled binaries mainly eliminate **interpreter startup latency (`<2–10 ms` vs seconds)**, **GC/allocator spikes**, and **300+ MB baseline RAM**. Conversely, if you run **local LLM weights or local embedding models** (e.g., Ollama / `llama.cpp`) on the same host, model weights and KV cache (`1–16+ GB`) dwarf the agent harness regardless of language.

---

## 3. Ranked Alternatives (Verified via GitHub API, Sorted by Stars)

All metrics below were verified directly via authenticated `gh api` queries (`repos/<owner>/<repo>` and `/languages` byte composition) and primary repository documentation on **December 21, 2026**.

### 3.1 `HKUDS/nanobot` — Lean Python + WebUI Gateway
- **Repository:** [HKUDS/nanobot](https://github.com/HKUDS/nanobot) · ⭐ **50,892** · **MIT** · Last push `2026-12-20`
- **Verified Languages:** `Python 53.3%`, `TypeScript 44.7%`, `CSS 0.8%`, `JavaScript 0.6%`
- **Footprint:** README documents **~149 MiB** on a single Python gateway running 8 concurrent live sessions across a 4-pane workbench; independent third-party tests report **~100–189 MB** baseline RSS (`>30 s` cold start on constrained 0.8 GHz edge hardware). Note that RSS scales upward with long conversation transcripts loaded into memory.
- **Purpose & Fit:** Roughly half the RAM of Hermes Agent while keeping Python extensibility, MCP (`Stdio` & `HTTP`), Markdown `skills/`, cron scheduling, "Memory & Dream", and Telegram/Discord/Slack/WeChat connectors. Best if you want Python code readability over ultra-low RAM.

### 3.2 `zeroclaw-labs/zeroclaw` — Production Rust Gateway & SOP Engine
- **Repository:** [zeroclaw-labs/zeroclaw](https://github.com/zeroclaw-labs/zeroclaw) · ⭐ **33,840** · **Apache-2.0** · Last push `2026-12-20`
- **Verified Languages:** `Rust 100.0%`
- **Footprint:** **3.4–8.8 MB** single static binary; `<5 MB` claimed base RAM, **~5–10 MB QA idle RSS** (with higher spikes if local embeddings or headless browser sidecars are enabled); `<10 ms` cold start.
- **Purpose & Fit:** Purpose-built Rust alternative with an official [Hermes Agent comparison](https://www.zeroclaw.com/compare/hermes-agent). Offers 30+ channel adapters (`crates/zeroclaw-channels/`), SQLite + embeddings memory, HTTP/WebSocket gateway + web dashboard, event-triggered SOP (Standard Operating Procedure) + cron engine, ACP (IDE JSON-RPC 2.0), and `supervised` default security with workspace sandboxing.

### 3.3 `sipeed/picoclaw` — Cross-Architecture Go Edge Agent
- **Repository:** [sipeed/picoclaw](https://github.com/sipeed/picoclaw) · ⭐ **30,219** · **MIT** · Last push `2026-11-26`
- **Verified Languages:** `Go 89.6%`, `TypeScript 9.7%`, `Makefile 0.3%`, `Shell 0.2%`
- **Footprint:** Single static binary (`~8–15 MB`) targeting RISC-V, ARM, MIPS, and x86; `<10 MB` original core footprint, with Sipeed **transparently disclosing `10–20 MB` RAM on recent builds** due to rapid feature PRs; `<1 s` boot on 0.6–0.8 GHz single-core CPUs.
- **Purpose & Fit:** Inspired by NanoBot and engineered for `$10` embedded Linux boards (Raspberry Pi Zero 2 W, Sipeed RISC-V). Supports native MCP (`picoclaw mcp add/list/show`), `SKILL.md` + ClawHub compatibility, natural-language cron, sub-agent status (`spawn_status`), WebUI launcher, and Telegram/Discord/Slack/Matrix/IRC/LINE/WeCom.

### 3.4 `nullclaw/nullclaw` — Minimalist Zig Infrastructure
- **Repository:** [nullclaw/nullclaw](https://github.com/nullclaw/nullclaw) · ⭐ **8,261** · **MIT** · Last push `2026-12-14`
- **Verified Languages:** `Zig 99.9%`
- **Footprint:** **678 KB** static `ReleaseSmall` binary (libc-only), **~1 MB peak RSS** (measured via `/usr/bin/time -l` on macOS arm64), `<2 ms` startup on Apple Silicon and `<8 ms` on a 0.8 GHz edge core.
- **Purpose & Fit:** The absolute floor for Linux/macOS RAM and CPU consumption. Ships a vtable-swappable architecture with 50+ providers, 19 channels (Telegram, Discord, Signal, etc.), 35+ tools, 10 memory engines, MCP, CLI cron management (`cron add/pause/resume`), `workspace/skills/`, and multi-layer sandboxing (Landlock, Firejail, Bubblewrap, Docker). Trade-off: Zig ecosystem maturity and steeper customization ergonomics.

### 3.5 `memovai/mimiclaw` — Bare-Metal C + Lua Firmware (`$5` Chip)
- **Repository:** [memovai/mimiclaw](https://github.com/memovai/mimiclaw) · ⭐ **5,865** · **MIT** · Last push `2026-12-19`
- **Verified Languages:** `C 69.6%`, `Lua 20.8%`, `Python 8.1%`, `Shell 0.7%`
- **Footprint:** Runs directly on FreeRTOS on an **ESP32-S3** (`16 MB flash`, `8 MB PSRAM`, `~$5–$10`) with **no Linux OS** (`~1–5 MB` RAM envelope).
- **Purpose & Fit:** Offloads an always-on Telegram/Feishu personal bot (`MEMORY.md`, `cron.json`, offline Lua skills, query-ranked L3 memory) onto dedicated microcontroller hardware instead of a VPS or workstation. Not a local shell/dev-workstation replacement for Hermes. *(Closely related: [espressif/esp-claw](https://github.com/espressif/esp-claw), ⭐ 2,463, Apache-2.0, `C 63.0% / Rust 16.9%`, official Espressif IoT agent firmware with MCP + Telegram/WeChat/Feishu/QQ.)*

### 3.6 `moltis-org/moltis` — Single-Binary Rust Server + Mac/Web UI
- **Repository:** [moltis-org/moltis](https://github.com/moltis-org/moltis) · ⭐ **3,027** · **MIT** · Last push `2026-12-20`
- **Verified Languages:** `Rust 65.3%`, `HTML 9.1%`, `TypeScript 8.5%`, `Swift 6.2%`
- **Footprint:** Single self-contained Rust binary (**~44–60 MB**), **~30–70 MB idle RSS** (`200–400 MB` peak with active local indexing/UI; zero Node.js/Python dependencies).
- **Purpose & Fit:** Closest **architectural & UX counterpart** to Hermes Agent among low-footprint systems. Includes an explicit comparison with Hermes in its README and delivers: SQLite + FTS + hybrid vector memory, MCP (`stdio` + `HTTP/SSE`), cron + CalDAV, Telegram/WhatsApp/Signal/Discord/Teams/Matrix/Slack/Nostr, voice, automatic edit checkpoints, encrypted secrets (`XChaCha20-Poly1305 + Argon2id`), Docker/Podman + **native Apple Containers** on macOS, plus a native macOS DMG client (`Moonframe`).

### 3.7 `microclaw/microclaw` — Embeddable Rust SDK & Server
- **Repository:** [microclaw/microclaw](https://github.com/microclaw/microclaw) · ⭐ **760** · **MIT** · Last push `2026-12-10`
- **Verified Languages:** `Rust 91.7%`, `TypeScript 4.1%`, `Shell 1.9%`, `CSS 0.8%`
- **Footprint:** Single Rust binary backed by embedded **SQLite WAL** (no mandatory external vector DB), low tens of MB idle RSS.
- **Purpose & Fit:** Dual product (standalone `MicroClaw Server` + `microclaw` crate SDK). Supports Anthropic-compatible skills, MCP, hooks, A2A, ACP, subagents, durable queued delivery, `AGENTS.md`/`SOUL.md` memory with optional `sqlite-vec`, and macOS Seatbelt / Linux Bubblewrap+Landlock / Docker sandboxing across Telegram, Discord, Slack, Web, and generic webhooks.

---

## 4. Hermes Agent Feature Parity Matrix

| Capability | Hermes Agent (Baseline) | ZeroClaw | PicoClaw | NullClaw | Moltis | MicroClaw | NanoBot |
|---|---|---|---|---|---|---|---|
| **Idle RSS (No Local LLM)** | ~334 MB (measured) | ~5–10 MB | ~10–20 MB | **~1 MB** | ~30–70 MB | ~15–40 MB | ~100–189 MB |
| **Multi-Channel Gateway** | TG, Discord, Slack, WA, Signal, Matrix, CLI | 30+ channels | TG, Discord, Slack, Matrix, IRC, LINE | 19 channels | TG, Signal, WA, Teams, Discord, Matrix, Slack, Web | TG, Discord, Slack, Web, Webhook | TG, Discord, Slack, WeChat, WebUI |
| **MCP Support** | Built-in client | Native (strict egress) | Native (`picoclaw mcp`) | Built-in | `stdio` + `HTTP/SSE` | Built-in | `Stdio` + `HTTP` |
| **Cron / Scheduling** | Built-in `croniter` | SOP engine + cron | NL cron tool | `cron` CLI | `moltis-cron` + CalDAV | Built-in scheduler | Cron service + WebUI |
| **Skills Format** | `SKILL.md` + **autonomous self-creation/improvement** | Modular + WASM | `SKILL.md` + ClawHub | `workspace/skills/` | Bundled/workspace + checkpoints | Anthropic-compatible skills | Markdown `skills/` |
| **Memory & Recall** | `MEMORY.md` / `USER.md` + **FTS5** + Honcho | SQLite + embeddings | File/workspace memory | 10 pluggable engines | SQLite + FTS + vector | SQLite WAL + optional `sqlite-vec` | Markdown + JSONL + Dream |
| **Subagents / Delegation** | `delegate_task` + Python RPC | ACP + SOP flows | `spawn_status` sub-agents | Multi-runtime | Session branching | Subagents + Local Workers | Multi-session workbench |
| **Terminal / Sandbox Backends** | Local, Docker, SSH, Modal, Daytona, Vercel | Supervised + workspace sandbox | Local / Docker | Landlock, Firejail, Bubblewrap, Docker | Docker, Podman, **Apple Containers** | Seatbelt, Bubblewrap, Landlock, Docker | Local / Docker |

> **Key Parity Gap:** Only Hermes Agent natively ships its **closed autonomous skill-creation/self-improvement loop**, **6 cloud/serverless sandbox backends (Modal/Daytona/Vercel)**, and **Python code-execution RPC**. If you rely heavily on those three, switching to a 1–60 MB binary trades away autonomous Python skill synthesis for predictability and low RAM.

---

## 5. Honourable Mentions

1. **`librefang/librefang`** ([GitHub](https://github.com/librefang/librefang) · ⭐ **401** · Rust `75.4%` / TS `14.8%` / Python `5.6%` · **MIT** · Pushed `2026-12-20`): Active open-source continuation of the archived `RightNow-AI/openfang` Agent OS. Ships static musl Linux builds, 45 channel adapters, 60 bundled skills (`HAND.toml` + `SKILL.md`), 25 MCP templates + A2A, SQLite + vector memory, and 16 security layers (WASM sandbox, Merkle audit, taint tracking). Worth watching as star count matures (`~32–40 MB` idle RSS heritage).
2. **`itsflownium/mercury-hermes-rust-rewrite`** ([GitHub](https://github.com/itsflownium/mercury-hermes-rust-rewrite) · ⭐ **229** · Rust `97.7%` · **MIT** · Pushed `2026-12-20`): Independent community **native Rust rewrite of Hermes Desktop**. Benchmarks against Stock Hermes Desktop 1.0.0 show **89% smaller macOS download** (`931 MB -> 99 MB`), **73% lower macOS idle CPU** (`4.5% -> 1.2%`), **77% lower Windows idle RAM** (`753 MiB -> 172 MiB`), and **96% smaller unpacked disk footprint** (`6.50 GB -> 275 MB`), while keeping `/learn` reviewable skill edits, Reliquary recall, embedded Herdr TUI, and Hermes Plugins v1 compatibility. Best for **desktop UX parity**, though heavier than CLI/daemon-only ZeroClaw/NullClaw.
3. **`ultraworkers/claw-code`** ([GitHub](https://github.com/ultraworkers/claw-code) · ⭐ **194,262** · Rust `96.0%` · **MIT** · Pushed `2026-12-20`): High-velocity Rust CLI coding harness. Included as an honourable mention for **interactive coding CLI** workloads only — it is not a 24/7 multi-channel/cron gateway like Hermes.

---

## 6. Considered but Filtered Out (With Reasons)

| Project | Stars | Language (Bytes) | Exclusion Reason |
|---|---|---|---|
| **OpenClaw** ([openclaw/openclaw](https://github.com/openclaw/openclaw)) | 396,524 | TypeScript (88.8%) | **Heavier than Hermes:** Node.js runtime consumes ~394 MB–3.1+ GB RAM and slow cold starts (`3–6 s` / `>500 s` on 0.8 GHz). |
| **NanoClaw** ([nanocoai/nanoclaw](https://github.com/nanocoai/nanoclaw)) | 31,325 | TypeScript (95.3%) | **Not low-RAM:** Spawns a Docker container per agent, requires Node + pnpm + Docker, and its own README warns below **4 GB RAM**. |
| **NVIDIA NemoClaw** ([NVIDIA/NemoClaw](https://github.com/NVIDIA/NemoClaw)) | 23,244 | Rust (94.4%) | **Not a replacement:** Enterprise OpenShell/Landlock/seccomp governance wrapper that runs *around* Hermes or OpenClaw, adding container overhead. |
| **OpenFang** ([RightNow-AI/openfang](https://github.com/RightNow-AI/openfang)) | 18,302 | Rust (88.6%) | **Archived (`2026-07-02`):** Superseded by active MIT fork `librefang/librefang`. |
| **IronClaw** ([nearai/ironclaw](https://github.com/nearai/ironclaw)) | 12,727 | Rust (83.1%), Py (8.1%), TS (7.2%) | **Heavy stack overhead:** Security-first WASM + Docker + **PostgreSQL** (`PostgreSQL vs SQLite`) design scales memory/CPU far above SQLite-backed peers under active tool workloads. |
| **TinyAGI / TinyClaw** ([TinyAGI/tinyagi](https://github.com/TinyAGI/tinyagi)) | 3,640 | TypeScript (85.9%) | **Node.js/TypeScript runtime:** Multi-agent orchestrator rather than a compiled low-footprint systems alternative. |
| **Name Collisions** (`matcornic/hermes`, `informalsystems/hermes`) | 3,047 / 505 | Go (100%) / Rust (95.5%) | **Unrelated software:** Go HTML email generator and Cosmos IBC blockchain relayer, respectively. |

---

## 7. Practical Selection Guide

- **Deploying on a `$5` VPS (512 MB–1 GB RAM) or dense multi-tenant containers:** Choose **ZeroClaw** (best balance of 30+ channels, SOP/cron, security, `<10 MB` RAM) or **NullClaw** (if you need `~1 MB` peak RSS and sub-10 ms cold starts).
- **Deploying on a Raspberry Pi, RISC-V board, or ARM SBC:** Choose **PicoClaw** (native Go cross-compilation, `<1 s` boot, `10–20 MB` RAM, WebUI + MCP).
- **Replacing Hermes on a Mac Studio / Mac Mini / Linux server with minimal feature loss:** Choose **Moltis** (`~30–70 MB` idle, single Rust binary, SQLite+FTS+vector, Apple Containers, Web UI + Moonframe macOS app, MCP `stdio`+`SSE`) — or **Mercury** if you specifically want Hermes Desktop UX and Plugins v1 compatibility at `~73%` lower idle CPU and `~89%` smaller macOS footprint.
- **Offloading an always-on Telegram + Cron bot to `$5` hardware with zero Linux overhead:** Choose **MimiClaw** (or **ESP-Claw**) on an ESP32-S3 dev board.

---

## 8. References

1. [NousResearch/hermes-agent](https://github.com/NousResearch/hermes-agent) — Upstream Hermes Agent repository and architecture docs (checked Dec 21, 2026)
2. [openclaw/openclaw](https://github.com/openclaw/openclaw) — Reference TypeScript/Node.js multi-channel assistant (checked Dec 21, 2026)
3. [HKUDS/nanobot](https://github.com/HKUDS/nanobot) — Lightweight Python + WebUI personal agent (`~149 MiB` 8-session gateway benchmark)
4. [zeroclaw-labs/zeroclaw](https://github.com/zeroclaw-labs/zeroclaw) — 100% Rust personal assistant infrastructure
5. [ZeroClaw vs Hermes Agent Comparison](https://www.zeroclaw.com/compare/hermes-agent) — Official architecture and runtime footprint comparison
6. [sipeed/picoclaw](https://github.com/sipeed/picoclaw) — Go ultra-lightweight edge agent (includes `10–20 MB` disclosure on recent PRs)
7. [nullclaw/nullclaw](https://github.com/nullclaw/nullclaw) — Zig static binary (`678 KB` / `~1 MB` RSS / `/usr/bin/time -l` benchmark)
8. [memovai/mimiclaw](https://github.com/memovai/mimiclaw) — Pure C + Lua FreeRTOS personal agent for ESP32-S3
9. [espressif/esp-claw](https://github.com/espressif/esp-claw) — Official Espressif C/Rust IoT agent framework
10. [moltis-org/moltis](https://github.com/moltis-org/moltis) — Single-binary Rust persistent agent server with Hermes/OpenClaw comparison table
11. [microclaw/microclaw](https://github.com/microclaw/microclaw) — Embeddable Rust Agent Engine SDK & SQLite WAL server
12. [librefang/librefang](https://github.com/librefang/librefang) — Active MIT Rust continuation of OpenFang Agent OS
13. [RightNow-AI/openfang](https://github.com/RightNow-AI/openfang) — Archived Rust Agent OS (`~32 MB` binary / `~40 MB` idle benchmarks)
14. [itsflownium/mercury-hermes-rust-rewrite](https://github.com/itsflownium/mercury-hermes-rust-rewrite) — Rust rewrite of Hermes Desktop with Stock Hermes 1.0.0 benchmarks
15. [nearai/ironclaw](https://github.com/nearai/ironclaw) — Rust WASM + PostgreSQL security-focused Agent OS
16. [nanocoai/nanoclaw](https://github.com/nanocoai/nanoclaw) — Container-per-agent TypeScript assistant (`4 GB RAM` warning)
17. [NVIDIA/NemoClaw](https://github.com/NVIDIA/NemoClaw) — NVIDIA OpenShell sandbox wrapper for Hermes and OpenClaw
18. [TinyAGI/tinyagi](https://github.com/TinyAGI/tinyagi) — TypeScript multi-agent orchestrator (fka TinyClaw)
19. [ultraworkers/claw-code](https://github.com/ultraworkers/claw-code) — Rust CLI coding harness
20. [suyoumo/ClawProBench](https://github.com/suyoumo/ClawProBench) — Live-first agent benchmark harness (`arXiv:2608.22510`)
21. [clawbench-dev/clawbench](https://github.com/clawbench-dev/clawbench) — Multi-device Go/TS AI workbench
22. [CanItRunOpenClaw Benchmarks](https://canitrunopenclaw.com/) — Hardware & RSS evaluation comparisons for Claw-family agents
