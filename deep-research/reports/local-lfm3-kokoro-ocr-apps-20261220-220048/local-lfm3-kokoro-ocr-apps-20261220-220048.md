---
topic: App ideas and reference architecture for local LFM3-1.7B-QAD-Q4_0, Kokoro-82M TTS, OCR, and a custom-domain web app on a Linux VM
date: 2026-12-20
source: Deep Research (Liquid AI docs, LFM3 Technical Report, LLMBits & sybil-solutions CPU benchmarks, Kokoro-FastAPI & arXiv 2610.00063, PaddleOCR/Docling/RapidOCR CPU benchmarks, Reddit & GitHub demand signals)
criteria: Linux CPU VM running LFM3-1.7B-QAD-Q4_0 (993.1 MiB, 32K ctx, 113.78 tok/s prefill, 17.78 tok/s decode) + Kokoro-82M TTS + CPU OCR + Web App + Custom Domain
---

# Cool & Viable Web Apps to Build with `LFM3-1.7B` + Kokoro TTS + OCR on a Custom Domain

**Research date:** 20 December 2026 · **Sources:** 56 fetched pages (`pages.json`) plus targeted product/streaming lookups across official model cards, CPU benchmarks, arXiv papers, GitHub repos, and Reddit communities.

---

## Executive Summary & Stack Reality Check

Your measured Linux VM profile — **`LFM3-1.7B-QAD-Q4_0` (993.1 MiB)** at **32K context**, **113.78 tok/s prompt processing** (288.00 s for a full 32K prompt), and **17.78 tok/s decode** (7.20 s for ~128 tokens) — combined with **Kokoro-82M** (82M params, Apache 2.0) and a **CPU OCR engine** on a **custom-domain Linux VM**, lands in a sweet spot that almost no commercial cloud product serves well: **zero-cloud, privacy-guaranteed document-to-voice intelligence**.

Three critical hardware truths dictate which apps feel magical versus sluggish on this exact stack:

1. **Never stuff 32K tokens into a live interactive turn.** At `113.78 tok/s` prefill, a 32K prompt stalls for **288 seconds (~4.8 minutes)** before the first token decodes. Keep live RAG/page prompts to **1,000–3,000 tokens** (**9–26 seconds** prefill, or **1–3 seconds** with `llama.cpp` KV prompt-prefix caching across follow-up turns) and reserve 16K–32K ingestion for **background job queues** (e.g., email/webhook/upload workers).
2. **Your `17.78 tok/s` decode (~13 words/s) is ~4–5× faster than human speech (~2.5–3 words/s).** Paired with **Kokoro-82M ONNX** (~0.47–0.51 RTF on a 4-core CPU, ~2× real-time) and **sentence/clause chunking over WebSockets or SSE**, the LLM produces text faster than Kokoro needs to speak it. Once the first short sentence (~1.8–2.0 s CPU TTS synthesis) starts playing, playback is **gapless**.
3. **Never run full-page OCR when a PDF already has a text layer, and avoid PaddleOCR 3.x's PaddlePaddle CPU runtime.** Docling's measured CPU benchmarks show `--no-ocr` runs in **1.30 s/page** vs. **~15 s/page** for forced full-page OCR on 4 vCPUs, and PaddleOCR 3.4.1 CPU has a documented 43 GB OOM bug (`#17955`). Use **`pypdfium2`/`pdfplumber` first**, falling back to **RapidOCR (`PP-OCRv6 small` on ONNX Runtime: 0.45 s/page, ~1.5–1.7 GB peak RAM, 0.17% CER)** or **`PP-OCRv6 tiny` (0.22 s/page, ~395 MB–1.3 GB peak RAM)** for camera photos and scanned pages.

> **Important LFM3-1.7B Operating Rules:**
> - **Disable or cap `<think>` tokens for live voice apps.** `LFM3-1.7B` enables reasoning (`<think>`) by default; for interactive audio or JSON formatting, set `enable_thinking=False` (or `--reasoning-budget` / token caps) so a simple 1-sentence answer doesn't burn 30 seconds thinking first.
> - **Play to LFM3's strengths:** Liquid AI explicitly recommends `LFM3-1.7B` for **structured JSON extraction, tool calling (BFCL v4 `71.39` vendor-reported), instruction following (`96.66%` IFEval), and retrieval-grounded summarization** — *not* open-book trivia or heavy coding.
> - **License check:** `LFM3-1.7B` uses **LFM Open License v1.0** (free for personal use, research, and commercial entities under **\$10M annual revenue**; commercial license required at or above \$10M). Kokoro-82M and RapidOCR/ONNX Runtime are **Apache 2.0**.

---

## Verified Component Budget (Fitting Everything on One Linux VM)

| Layer | Recommended Runtime / Model | Disk / Weights | Measured CPU Speed | Peak RAM Budget | Key Gotcha |
|---|---|---|---|---|---|
| **Local LLM** | `LFM3-1.7B-QAD-Q4_0` via `llama.cpp` server (`b12124+`) | 993.1 MiB (`~1.05 GB`) | **113.78 tok/s** prefill · **17.78 tok/s** decode (user VM); 384 MiB KV @ 32K | **~1.6–1.7 GB** @ 32K ctx | Ollama Linux stable lacks LFM3 on older builds (`412` error); compile/use `llama.cpp` directly |
| **TTS Engine** | `Kokoro-82M v1.0` (`kokoro-onnx` fp32/q8 or `Kokoro-FastAPI` CPU) | 86–326 MB + 28 MB voices | **0.47–0.51 RTF** (~2× real-time on 4 cores; ~1.8 s first short sentence) | **~0.8–1.5 GB** (bound ONNX threads!) | 54 fixed voices across 9 languages (EN, ES, FR, HI, IT, JA, PT-BR, ZH); **no voice cloning**, no German/Kannada |
| **OCR / PDF** | `pypdfium2`/`pdfplumber` + **RapidOCR (`PP-OCRv6 small` ONNX)** | 31.6 MB (`small`) / 6.6 MB (`tiny`) | **0.45 s/page** (`small`) · **0.22 s/page** (`tiny`) on 4 vCPU | **~0.4–1.7 GB** (run in single worker) | Avoid PaddleOCR 3.x PaddlePaddle CPU backend (memory leaks & 43 GB OOM `#17955`) |
| **Web + Queue** | FastAPI + WebSocket/SSE + SQLite/Redis + Caddy (TLS on your domain) | <100 MB | Real-time streaming | **~200 MB** | Run heavy OCR + 32K batch jobs in a 1-worker background queue so interactive TTS stays responsive |

Total resident footprint with careful thread/worker limits (`OMP_NUM_THREADS` / bounded ONNX intra-op threads + 1 background OCR worker): **~3.5–5.0 GB RAM**, fitting comfortably on an **8 GB–16 GB Linux VM**.

---

## Demand Signals: Why Users Want Apps Built on This Exact Stack

Research across `r/selfhosted`, `r/LocalLLM`, `r/audiobooks`, `r/iosapps`, and indie-hacker analyses surfaces four consistent pain points that your stack solves natively:

1. **Speechify Subscription & Dark-Pattern Fatigue:** Reddit users routinely criticize Speechify's **\$139/year (\$29/mo)** pricing, credit-card-walled trials, and auto-renewals. Indie willingness-to-pay clusters around **\$4–\$6/month**, **\$19–\$49 one-time/lifetime licenses**, or **pay-as-you-go packs** with a **no-CC free tier** (e.g., 5–10 pages free).
2. **Academic & Messy PDFs Read Verbatim:** The #1 complaint with generic TTS readers is reading page numbers, running headers, `[12]` citations, tables, and raw LaTeX/OCR garbage out loud. An LLM between OCR and TTS that **rewrites tables/math into spoken prose and strips boilerplate** (like *Yapit*'s pitch, but truly 100% local) is a huge differentiator.
3. **Privacy Anxiety on Cloud "Audio Overview" Tools:** Tools like Google NotebookLM (Gemini Notebook) and many "open-source" clones (e.g., *Open NotebookLM* defaulting to Fireworks AI Llama-3.3-70B) send sensitive PDFs to third-party APIs. Users refuse to upload medical bills, tax forms, NDAs, contracts, or proprietary research to cloud servers.
4. **Incomplete Self-Hosted Tools:** `Kokoro-FastAPI` only handles raw pasted text (no PDF library, OCR, or reading progress); `OpenWebTTS` and `VOCODEX` are early-stage or rely on cloud `edge-tts`/Gemini batch tiers.

---

## Top 8 Cool Things to Build (Ranked by Fit, Uniqueness & Domain Potential)

### 1. **"ReadClean" — Anti-Speechify Clean-Audio Reader & Private Podcast Studio**
* **What it is:** A sleek web app on your domain (`read.<yourdomain>`) where you drop any **scanned PDF, photo of book pages, EPUB, or article URL**. RapidOCR + `pdfplumber` extracts text + layout; `LFM3-1.7B` strips headers/footers/footnotes, converts tables and formulas into natural spoken narration (or generates a **2-host Kokoro dialogue podcast** using two preset voices like `af_heart` + `am_adam`), and streams audio sentence-by-sentence with synchronized word/paragraph highlighting and saved playback position.
* **Why it shines on your stack:** Directly attacks the #1 Reddit complaint about Speechify (\$139/yr) and `Kokoro-FastAPI` (copy-paste only). LFM3's **96.66% IFEval** makes it reliable at rewriting messy OCR chunks into clean spoken English when chunked page-by-page (~800–1,500 tokens/chunk = ~7–13s prefill per page in a background prefetch queue while you listen to page 1!).
* **Monetization / Domain angle:** Host a public demo capped at 5 pages (no credit card), sell **\$19–\$39 lifetime self-host/BYO-URL licenses** or **\$5/mo** hosted privacy tier for students & researchers.

### 2. **"BillGuard / ClauseCast" — Private Medical Bill, EOB, Lease & Legal Explainer + Audio Brief**
* **What it is:** Snap a photo or upload a multi-page **hospital bill, insurance EOB, rental lease, tax notice, or employment contract**. RapidOCR extracts line items and clauses; `LFM3-1.7B` (using JSON structured output + deterministic Python arithmetic checks!) extracts **dates, dollar totals, hidden fees, cancellation deadlines, and suspicious line items**, flags math mismatches in Python, and reads a **90-second plain-English audio brief** via Kokoro while letting you tap any clause to hear it explained.
* **Why it shines on your stack:** Medical/legal documents are the single category where users **refuse cloud AI** (HIPAA/privacy). LFM3's **tool calling + structured JSON** strength pairs cleanly with deterministic Python validation (so the 1.7B model never hallucinates arithmetic!).
* **Domain angle:** Very strong SEO/sharing hook (`"Zero-retention private bill & lease audio reviewer — runs on bare-metal local weights, nothing leaves our EU/local VM, auto-wiped on close"`).

### 3. **"SnapTutor" — Physical Book & Manga Photo-to-Audio Language Immersion Reader**
* **What it is:** Point your phone browser at a page from a **physical foreign-language textbook, newspaper, menu, or novel** (Spanish, French, Japanese, Mandarin, Italian, Portuguese, Hindi, or English — all 8+ languages Kokoro-82M supports!). RapidOCR (`PP-OCRv6`) extracts the text; `LFM3-1.7B` (which supports all 16 major languages) generates **context-aware word/idiom explanations** (never 10 dictionary definitions!), creates a bilingual breakdown, and Kokoro reads each sentence aloud at adjustable speed (`0.75×` slow learner mode vs `1.0×` native) and exports **Anki audio flashcards**.
* **Why it shines on your stack:** Matches **9 of Kokoro-82M's supported languages** (`en`, `es`, `fr`, `hi`, `it`, `ja`, `pt-br`, `zh`) and LFM3's 16-language coverage! Even better: camera photos of 1 book page are tiny (~300–600 tokens), meaning prefill takes **only 3–5 seconds** on your VM!
* **Domain angle:** Viral mobile-first PWA on your domain; instant utility for travelers, language learners, and Anki power users.

### 4. **"Paperless-Voice" / Inbox-to-Briefing Personal Knowledge & Snail-Mail Butler**
* **What it is:** Connect a private subdomain (`vault.<yourdomain>`) or email-in address / Telegram bot / mobile shortcut. Whenever you snap physical **letters, receipts, school circulars, utility bills, or long PDFs**, a background worker runs RapidOCR + `LFM3-1.7B` (here, long **32K context** & **288 s background prefill** don't matter at all because it runs asynchronously!), auto-tags/renames/files the document into SQLite + FTS5/vector search, and generates a **morning 3-minute Kokoro audio digest** ("You have 2 bills due Friday totaling \$184, plus 1 school permission slip...").
* **Why it shines on your stack:** Turns your `288 s` 32K prefill latency from a bug into a **non-issue** via overnight/background batching, and solves the exact `r/selfhosted` Paperless/Evernote workflow wish ("OCR + rule-based tagging + mobile upload + spoken summary").

### 5. **"CalmRead" — Dyslexia, ADHD & Low-Vision Accessible Web & Document Companion**
* **What it is:** A distraction-free web app (and optional bookmarklet/PWA on your domain) built specifically for **dyslexia, ADHD, and eye strain**: OpenDyslexic typography, bionic/focus-line highlighting, AI **Reading-Level Simplifier** (Grade 5 / Plain English / Bullet TL;DR via `LFM3-1.7B`), and **synchronized Kokoro TTS** with warm natural voices (`af_heart`, `bf_emma`). Supports uploading scanned handouts/worksheets (via RapidOCR) that standard browser extensions cannot read!
* **Why it shines on your stack:** Browser extensions like *Elu* and *ClearPath* struggle with **scanned image PDFs** and require client WebGPU. Your VM handles OCR + LFM3 simplification + Kokoro voice on the server so it works on **any cheap Chromebook, iPad, or phone**!

### 6. **"CommuteCast" — Custom Private RSS Podcast Feed from Anything (PDFs, Papers, Newsletters)**
* **What it is:** Paste an arXiv/article URL, forward a newsletter, or upload a scanned PDF on your domain. Your server extracts & cleans text, uses `LFM3-1.7B` to write a crisp **single-narrator or 2-host podcast script** (skipping references and boilerplate), renders an MP3/Opus via Kokoro-82M, and publishes it to a **secret tokenized RSS podcast feed** (`https://<yourdomain>/feed/<token>.xml`) that you subscribe to in **Apple Podcasts, Pocket Casts, or AntennaPod**!
* **Why it shines on your stack:** Zero real-time latency pressure! Because you listen in your normal podcast app during a commute, 1–4 minutes of background LFM3 + Kokoro rendering is completely invisible. Your custom domain makes private authenticated RSS feeds work seamlessly in every podcast player.

### 7. **"QuizCast / FlashVoice" — Hands-Free Oral Exam & Study-Guide Coach**
* **What it is:** Upload lecture slides, scanned textbook chapters, or handwritten-note PDFs. Background job extracts pages via RapidOCR and uses `LFM3-1.7B` (JSON mode) to generate structured **concept cards, Socratic questions, and model answers**. In "Walk & Study" mode on your phone, Kokoro asks you a question aloud, waits for your answer (via browser Web Speech API / Whisper, or quick tap self-grade), gives **concise 1–2 sentence LFM3 feedback** (~4–6 s prefill + ~1.8 s Kokoro TTFA), and tracks spaced repetition (FSRS).
* **Why it shines on your stack:** Ideal match for `LFM3-1.7B`'s short-turn strengths (structured JSON card generation in background + short 2-sentence grading prompts in real time).

### 8. **"StorySnap" — Kids' Picture-Book & Bedtime Moral Story Reader (Zero-Screen Audio)**
* **What it is:** Parents snap photos of pages from a physical kids' book (or enter a prompt + child's name/characters), and the app OCRs the page or drafts a short interactive branching story using `LFM3-1.7B` with **distinct Kokoro character voices** (e.g., narrator `af_bella` + character `am_michael` / `bf_isabella`), streaming cozy bedtime audio to a phone or smart speaker with a lock-screen media player.
* **Why it shines on your stack:** Kids' books have short text per page (~50–200 tokens -> **<2 seconds** LFM3 prefill!), and Kokoro's 54 distinct voices let you assign multi-character narration out of the box without voice cloning.

---

## Reference Architecture for Your Linux VM + Custom Domain

```text
[Browser / Mobile PWA on https://app.yourdomain.com]
   │  ├── HTTPS + WebSocket/SSE (Caddy reverse proxy, auto-TLS)
   │  └── Media Session API (lock-screen play/pause/scrub)
   ▼
[FastAPI Orchestrator + Job Queue (SQLite + Huey/ARQ)]
   │
   ├──► Path A (Born-Digital PDF / URL): pypdfium2 / trafilatura (~0.1–1.3s/page)
   ├──► Path B (Scanned PDF / Camera Photo): RapidOCR PP-OCRv6-small ONNX (~0.45s/page, 1 worker)
   │
   ├──► [Interactive Queue — Short Prompts 1K–3K tok (9–26s prefill, KV-cached)]
   │       └── llama-server (LFM3-1.7B-QAD-Q4_0, enable_thinking=False for voice)
   │             └── Token Stream ──► Sentence/Clause Chunker (., ?, !, 15-word cap)
   │                                    └──► Kokoro-82M ONNX (bounded CPU threads, ~0.5 RTF)
   │                                           └──► Raw PCM/Opus over WebSocket (~1.8s TTFA)
   │
   └──► [Background Queue — 8K–32K Docs / Podcast Episodes / RSS Feeds]
           └── Batch OCR + LFM3 Map-Reduce Summaries + Full MP3/Opus + Private RSS XML
```

### Five Engineering Tricks That Make This Feel 10× Faster

1. **Map-Reduce Over 1.5K-Token Chunks Instead of One 32K Prompt:** Even though `LFM3-1.7B` supports 32K (and 256K), feeding 32K tokens in one shot costs **288 seconds** of prefill before token #1 appears. Instead, chunk a 32K doc into **2K-token pages**, run **page-by-page extraction/narration** so **Page 1 starts speaking in ~15–20 seconds** while Pages 2–16 render asynchronously in the background!
2. **Pre-Warm `llama-server` KV Prefix Cache:** Keep your fixed system prompt + JSON schema identical across requests so `llama.cpp`'s slot prompt-cache skips re-evaluating the system prompt on follow-up Q&A turns.
3. **Disable Thinking Mode for Voice Responses:** Pass `enable_thinking=False` (or an empty `<think></think>` prefill in the ChatML template) for real-time TTS replies so `LFM3-1.7B` starts speaking the answer immediately at `17.78 tok/s` instead of burning 10–30 seconds on internal monologue.
4. **Bound ONNX Runtime Intra-Op Threads (`OMP_NUM_THREADS` / `SessionOptions`):** Per arXiv `2610.00063`, letting ONNX Runtime grab all CPU cores causes severe contention when `llama-server`, RapidOCR, and Kokoro run concurrently. Pin Kokoro/OCR to 2–4 threads in a serialized worker and give `llama-server` dedicated threads.
5. **Hash & Cache Everything (`sha256(doc + voice + mode)`):** Once a PDF/page is OCR'd, cleaned by LFM3, and synthesized by Kokoro, serve cached Markdown + Opus audio + timestamps instantaneously on repeat plays or shared links.

---

## Suggested Launch Path & Explicit Kill Criteria

| Phase | Action | Validation / Kill Criterion |
|---|---|---|
| **Week 1 (Core Pipeline)** | Deploy `llama-server` (`LFM3-1.7B-QAD-Q4_0`), `Kokoro-82M` ONNX, and `RapidOCR PP-OCRv6 small` behind FastAPI + Caddy on a subdomain (`voice.<yourdomain>`). | **Gate:** End-to-end 1-page camera photo → OCR → LFM3 clean summary → first Kokoro audio chunk plays in **<15 s**, with total VM RAM < 6 GB under concurrent test. |
| **Week 2 (Pick 1 Flagship UX)** | Build **ReadClean** (anti-Speechify clean PDF/photo reader + private RSS podcast feed) or **BillGuard** (private bill/contract audio reviewer) with zero-login 5-page instant tryout. | **Gate:** 20 real documents (academic 2-col PDFs, phone camera photos, receipts) parse cleanly without reading headers/citations verbatim. |
| **Week 3–4 (Launch & Validate)** | Share on `r/selfhosted`, `r/LocalLLM`, Hacker News Show HN with transparent "zero cloud, local 1.7B + Kokoro + OCR" positioning. Add optional \$19–\$29 lifetime / supporter unlock or \$5/mo hosted quota if hosting public traffic. | **Kill Criterion:** If public VM CPU queue wait exceeds 60s at modest traffic or conversion/usage after 30 days is <2% active return users, pivot the same engine to **Personal Inbox-to-Briefing + Private RSS CommuteCast** for personal/family/B2B-niche use. |

---

## Top Sources & References

1. [Liquid AI Docs — LFM3-1.7B Model Overview & Prompting](https://docs.liquid.ai/lfm/models/lfm3-1.7b)
2. [LiquidAI/LFM3-1.7B-GGUF & LFM3-1.7B-QAD-Q4_0.gguf (Hugging Face)](https://huggingface.co/LiquidAI/LFM3-1.7B-GGUF/blob/main/LFM3-1.7B-QAD-Q4_0.gguf)
3. [LFM3 Technical Report (arXiv:2612.00514)](https://arxiv.org/html/2612.00514v1)
4. [LLMBits: LFM3-1.7B on a Linux CPU VM (llama.cpp vs Ollama 412, KV Cache & 5-Task Check)](https://www.llmbits.com/lfm3-1-7b-cpu-llama-cpp-ollama/)
5. [sybil-solutions/local-ai-registry: CPU Acceptance Run for LFM3-1.7B-QAD-Q4_0](https://github.com/sybil-solutions/local-ai-registry/blob/main/lab/runs/x86-64-avx2-cpu-lfm3-20261113.md)
6. [torridfish/lfm3-local: Offline LFM3 Quantisation & Runtime Notes](https://github.com/torridfish/lfm3-local)
7. [Kingy AI: How to Run LFM3-1.7B Locally (Memory & LFM Open License v1.0)](https://kingy.ai/blog/lfm3-1-7b-local-hardware-runtime-guide/)
8. [SnackOnAI: Kokoro-82M Architecture & Compute Deep Dive](https://www.snackonai.com/p/kokoro-proves-the-best-small-tts-model-is-not-a-language-model)
9. [arXiv:2610.00063 — Pushing CPU Speech Synthesis to the Wall (Kokoro-82M CPU Tuning)](https://arxiv.org/html/2610.00063v1)
10. [VoxRT: Small CPU TTS Models Compared (Piper, Kokoro, pocket-tts, Linnet)](https://huggingface.co/blog/VoxRT/small-cpu-text-to-speech-models-compared-piper-kok)
11. [r/TextToSpeech: Detailed CPU Benchmark for Kokoro-82M vs Supertonic 3](https://www.reddit.com/r/TextToSpeech/comments/1tgnzus/detailed_cpu_benchmark_for_kokoro_82m_and/)
12. [NexGPU: Kokoro-82M Deployment Specs, Languages & Limits](https://nexgpu.net/en/models/kokoro/)
13. [remsky/Kokoro-FastAPI ONNX CPU Inference](https://github.com/remsky/Kokoro-FastAPI/commit/fe114c3367bc2428d260d66b01dac894bcb33ae2)
14. [kokoro-pi: Clause-by-Clause Streaming & CPU Optimization](https://pypi.org/project/kokoro-pi/)
15. [PaddleOCR CPU Benchmark: PP-OCRv6 vs PP-OCRv5 (ONNX Runtime vs PaddlePaddle)](https://paddleocr.dev/benchmarks)
16. [Docling Performance Benchmarks: Born-Digital vs Scanned CPU OCR](https://docling.org/performance/)
17. [PaddleOCR Issue #17955: 43 GB RAM OOM on CPU Inference](https://github.com/PaddlePaddle/PaddleOCR/issues/17955)
18. [PaddleOCR Issue #11639: Memory Leak in Long-Running CPU Services](https://github.com/PaddlePaddle/PaddleOCR/issues/11639)
19. [rusto-rs OmniDocBench CPU Evaluation (RapidOCR vs PaddleOCR)](https://github.com/byrizki/rusto-rs/blob/main/benchmarks/omnidocbench/OMNIDOCBENCH_EVALUATION_REPORT.md)
20. [OCR Workbench: Multi-Engine Comparison](https://github.com/joneswack/ocr-workbench)
21. [OCR.CC: PDF to Markdown Benchmark (Browser vs Server vs Docling CPU)](https://ocr.cc/benchmarks/pdf-to-markdown)
22. [r/selfhosted: Yapit — Self-Hostable Speechify Alternative](https://www.reddit.com/r/selfhosted/comments/1s9j7ks/yapit_a_selfhostable_speechify_alternative/)
23. [r/LocalLLM: FreeReader — Kokoro + Supertonic Free Speechify Alternative](https://www.reddit.com/r/LocalLLM/comments/1wbvu4w/kokoro_supertronic_free_speechify/)
24. [Gyyyn/OpenWebTTS: Open-Source Speechify Alternative](https://github.com/Gyyyn/OpenWebTTS)
25. [mahmutsalman/book-reader: Context-Aware AI Dictionary + OCR + TTS for Language Learners](https://github.com/mahmutsalman/book-reader)
26. [istronaut/ReadEasy: Offline OCR + Translation + Dyslexia Readability](https://github.com/istronaut/ReadEasy)
27. [Sri-Krishna-V/Elu: Local LLM Accessible Reading Assistant](https://github.com/Sri-Krishna-V/Elu)
28. [clearpath-ext/clearpath-extension: Open-Source Accessibility Reading Tools](https://github.com/clearpath-ext/clearpath-extension)
29. [Open NotebookLM & Privacy Caveats (eztoolset / Together AI)](https://eztoolset.com/open-notebooklm-takes-an-open-source-approach-to-converting-pdfs-into-podcasts/)
30. [Zemith: Speechify Alternatives & 2026 Pricing Landscape (\$139/yr Benchmark)](https://www.zemith.com/en/contents/speechify-alternative)
