---
name: deep-research
description: Deep research skill that generates search queries, scrapes web pages and research sites, extracts PDF content, and produces a PhD-level synthesized research report.
---

# Deep Research

## When to use

Use when the user asks for:
- "deep research on [topic]"
- "comprehensive research on [topic]"
- "research report about [topic]"
- "deep dive into [topic]"
- "thorough analysis of [topic]"

### Artifact-deliverable variant (files, not a report)

When the user says "deep research" but the deliverable is **files** (books, PDFs, datasets) rather than a report: apply the Phase 1 search discipline (multiple query variants, official-source vetting), but skip the runner, report, slideshow, and skills-repo commit. "Free" sources must be officially free (publisher/university/government/CC-licensed) — never document-scraping aggregators. Then hand off to the `free-resource-curation` skill for download → verify → store → commit.

## How to run

For a new topic, prefer a **lean serialized runner** over the bundled script. The bundled `deep_research.py` parallelizes its search/fetch (5 queries per batch, 8 workers), which can trip TinyFish rate limits, has a 26×3 = 78-query / 100-page surface that is slow for a single turn, and never synthesizes the report itself — its `md_report` is always `None`, so the "Report synthesis skipped" warning is expected, the `.md` must be authored by the agent, and its `git add -A` commit block is dead code (the script returns before it). A lean runner that does one query → collect URLs → serialized fetch with 1s gaps works well and completes inside the latency budget. The bundled `scripts/run_lean_fetch.py` does exactly this: pass a queries file (one query per line, `#` comments ignored) and an output JSON path, and it reads the key from `$TINYFISH_API_KEY`, serializes every call, retries on HTTP 403 after ~60s, dedupes URLs, and caps at ~45 pages. `python3 scripts/run_lean_fetch.py queries.txt data/raw/<slug>/pages.json --limit 6 --batch 5 --max-pages 45`.

**Lean manual fallback.** When the TinyFish search/fetch tools are not loaded, or the task is a single compact data question (e.g. "top 20 attacks in India"), or the research only FEEDS another deliverable (a UX critique, decision doc, code change) rather than being a report artifact itself, skip the runner entirely: call the direct `web_search` / `web_extract` tool calls (they return structured results) — do NOT route search through the `execute_code` hermes_tools wrapper; it can return malformed/empty JSON and abort the batch mid-run. Use multiple query variants across years/locales for the same event so figures get cross-checked, and author `.md` + `.html` by hand. Still create the fresh `<slug>-<ts>/` report dir, one minimal `data/index.json` entry (absolute paths mirroring the most recent existing entry's root), and stage-only + commit + push. The entry's `raw_path`/`synthesized_path` must point at directories that really exist — create them with a minimal payload (`data/raw/<slug>/pages.json` with a title/url list; `data/synthesized/<slug>/themes.json` with theme clusters), since downstream consumers (e.g. the learning-forge pipeline) re-derive from these paths. Don't invent a collector where it isn't needed.
- Before committing either JSON file, parse and validate it: every URL in `pages.json` must be well-formed (no stray leading spaces, no typos). A silently malformed URL passes JSON validation but corrupts every downstream consumer that re-derives from `raw_path`.

**Source-code-grounded hybrid.** When the user asks some questions "from source code" of their own repo and others via research ("answer Q1 from source, deep-research Q2–Q4"), split the run: ground the source questions by reading actual implementation — migrations, routers, services, agent code, design docs in the repo — and cite file paths + symbols per claim; answer the rest with batched `web_search` rounds (official/vendor docs preferred); synthesize both into ONE report with a dedicated source-grounded section up front, and record the repo paths as evidence entries inside `pages.json` so the raw-data dir reflects everything the synthesis drew on. When scanning the repo for relevant files, always pass `-not -path "*/.venv/*" -not -path "*/node_modules/*" -not -path "*/.git/*" -not -path "*/__pycache__/*" -not -path "*/.mypy_cache/*"` to `find`/`grep` — unfiltered scans over a full-stack repo return thousands of vendored hits and drown the real pipeline files. If the run's deliverable is a PRODUCT DESIGN doc rather than a research report, commit the doc itself to the product repo's `docs/` (see capability-gap-audit → 'audit → product design document'); the skills-repo traceability artifacts still follow the git flow above.

**Multi-area fan-out under a delegation cap.** When one task spans many independent research areas and `delegate_task` rejects the fan-out (concurrency cap, commonly 2 children), do not grind through sequential delegate rounds — run the areas inline: batch 4-5 independent `web_search` queries per turn spread across the areas (independent calls in one block), favor official/vendor docs among the ranked results, then synthesize per area before writing. The cap constrains throughput, not coverage; inline batching keeps every area in flight at once.

```bash
# quickstart (legacy, works but slow + rate-limit-prone):
python3 skills/deep-research/deep_research.py "your query here"
```

When writing a lean runner or adapting the bundled one, keep this shape:
- Queries grouped by planned subtopic (not generic "overview/trends/future" templates — those over-cluster).
- Dedupe URLs; classify each scraped page into its subtopic by the **query string that produced it**, not by keyword-matching the title/URL (keyword matching over-counts: an "AI" keyword matches almost everything).
- Fetch with 1s gaps; cap ~40–45 pages; store raw data to `data/raw/<slug>/` (pages.json, pdfs.json, research.json); synthesize lightly to `data/synthesized/<slug>/` (deduped.json, themes.json, report_data.json); add an `index.json` entry.
- Do NOT use `python3 -c` inline scripts for this — write the runner to a file and run it.

## Git commit flow (skills repo)

Work in the **skills repo** at `~/.hermes/git_clone_dir/skills` (remote `skills.git`), NOT `~/.nanobot/workspace` (personal_bot) — the latter tracks the symlinked `skills/` tree plus its own loose `deep-research/reports/*.html` files and is NOT where reports live.

- Stage ONLY the new files: the report dir (`deep-research/reports/<slug>-<ts>/`), the raw data dir (`deep-research/data/raw/<slug>/`), the synthesized data dir (`deep-research/data/synthesized/<slug>/`), and the tracked `deep-research/data/index.json`.
- Never `git add -A` or `git commit -a` — the repo routinely carries unrelated dirty changes (many modified/deleted skills). Stage only your paths; then `git commit -m "Add deep research report: <topic>"` and `git push origin HEAD`.
- The `data/index.json` entry uses absolute paths mirroring the path root of the MOST RECENT existing entry in the file — the workspace root moved over time (`~/.nanobot/workspace` → `~/.hermes/git_clone_dir`, same tree via symlink); internal consistency within index.json matters more than either specific root.
- The authored `.html` report is written directly into the skills repo's report dir (not copied from a workspace root) — the lean runner does not write to the workspace root, so the plain flow is author-then-stage.

## Workflow

### Phase 1: General Search
1. Generates ~26 diverse search queries (overview, history, technical, comparisons, use cases, market, challenges, future)
2. Executes queries via Tiny Fish Search API
3. Deduplicates URLs from results
4. Scrapes content via Tiny Fish Fetch API in batches of 10
5. Iterative deepening: if fewer than 80 unique pages, generates follow-up queries from discovered content (up to 3 rounds)

### Phase 2: Research Site Searches
Searches 8 research sites: arXiv, Google Scholar, PubMed, Semantic Scholar, Nature, Science, IEEE Xplore, ACM Digital Library

### Phase 3: PDF Extraction
Discovers PDF URLs and extracts text using pypdf → pdfplumber → pdftotext (fallback chain)

### Phase 4: Report Generation
Compiles a **concise report** (~8K chars, 5-10 pages, 5-10 min read) with thematic synthesis and deduplication, plus a **beautiful HTML slideshow** presentation. Both are committed to git.

## Output

Each research run creates:

### Reports (under `skills/deep-research/reports/`)

A **new subdirectory** named `<topic-slug>-<timestamp>` containing:
- **Markdown report**: `<topic-slug>-<timestamp>.md`
- **HTML slideshow**: `<topic-slug>-<timestamp>.html`

Example:
```
reports/
  loop-engineering-ci-cd-20260710-053000/
    loop-engineering-ci-cd-20260710-053000.md
    loop-engineering-ci-cd-20260710-053000.html
```

### Raw Data (under `skills/deep-research/data/raw/<topic-slug>/`)

- **`pages.json`** — All scraped web pages with full content, URL, title, timestamp
- **`pdfs.json`** — All extracted PDF content with source URLs
- **`research.json`** — Research site search results (arXiv, Scholar, etc.)

### Synthesized Data (under `skills/deep-research/data/synthesized/<topic-slug>/`)

- **`deduped.json`** — Deduplicated content items (title, content, url)
- **`themes.json`** — Theme clusters with evidence and source references
- **`report_data.json`** — Structured payload for LLM synthesis (same as `research_data.json`)

### Global Index

- **`data/index.json`** — Maps topic slug to data paths, page counts, query counts, and timestamps for all past runs

### Other

- **`research_data.json`** — Structured JSON at `skills/deep-research/research_data.json` (kept for backward compatibility)

### Mandatory post-generation steps
After generating both files:
0. **The authored `.html` report is written directly into the skills repo's report dir** (see Git commit flow below). If instead you used the bundled runner, its `.html` slideshow lands in `~/.nanobot/workspace/personal_bot/deep-research/reports/` — `cp` it into `reports/<topic-slug>-<timestamp>/` next to the authored `.md`, and remove the loose copy when a newer run supersedes it. The "Report synthesis skipped" warning is expected either way — the script never synthesizes; the agent authors the `.md` from the synthesized data.
1. **Commit and push** — stage ONLY the new report directory plus the new raw/synthesized data dirs plus `deep-research/data/index.json` (see Git commit flow). Never `git add -A` or `git commit -a`. Commit (`git commit -m "Add deep research report: <topic>"`) then `git push origin HEAD`, and confirm the staged set with `git diff --cached --stat` + `git log --oneline -1`. `git status` alone shows the whole dirty working tree (the repo routinely carries unrelated modified/deleted files) — it cannot verify what was actually staged.
2. **Delete old iterations** — remove previous report directories for the same topic (keep only the latest).
3. **Verify** — confirm both `.md` and `.html` exist in the new directory and the push succeeded.
4. **Deliver over Telegram** — when the user asks for the report by Telegram, send the `.html` file as an attachment in the final message (absolute path with a `MEDIA:` line on its own line). Telegram renders no HTML in chat — the file itself is the artifact. Never end a turn with "sending now…" without actually sending it. Sequence before the final message: (a) write the `.html`, (b) commit + push, (c) confirm the file exists via `search_files (target='files')` or an equivalent file-read tool (never `ls`), (d) the final message contains ONLY a one-line summary plus the `MEDIA:/absolute/path.html` line — no repeated "sending now…" filler. If the file is missing or the push failed, don't claim delivery — state what is actually wrong.

## Report Structure (Markdown)

Generic — adapt the headings to the topic, never ship another topic's structure:
1. Definition (what it is)
2. Evolution (why it emerged)
3. Mechanics (how it works)
4. Challenges & common problems
5. Real-world applications
6. Future outlook
7. References (top 30 sources)

When the user asks for an **HTML report** (rather than a slideshow presentation), author a polished single-page HTML report instead of a slide deck — same dark-theme constraints apply, but the structure is a continuous document (sections, tables, verdicts), not a slide sequence. The HTML must be a **self-contained single file** — no external CSS/JS/fonts, no external images — because Telegram cannot render it in chat and will deliver it as a document attachment; it must open standalone with no network.

### App-idea / product-concept research

When the user pitches an app/product idea and asks for research, differentiation, and monetization analysis, decompose it into fixed subtopics and research them in order (batch independent `web_search` calls per turn across subtopics): **(1) current landscape** — who already ships it, what each incumbent does/charges/ignores; **(2) platform & policy constraints** — store policies, permission gates, OS capabilities; **(3) integration friction** — OAuth/API verification tiers and their launch caps; **(4) monetization evidence** — willingness-to-pay studies, retention/churn data, price elasticity, pricing ladders; **(5) demand signals** — community threads (Reddit et al.) quoting exact wants and pains; **(6) architecture blueprint** — how to combine the available APIs/models to actually deliver the promise. Synthesize into a verdict + phased launch path + explicit kill criterion. For mobile app ideas the policy layer is mandatory research, not optional depth: store-policy bans and privilege gates (e.g. Play's prohibition on autonomous Accessibility-API agents, default-handler requirements for SMS) routinely reshape the whole strategy — research them BEFORE the feature layer, and let the compliant execution pattern become the differentiator.

## Slideshow Features

- Beautiful dark-themed HTML/CSS presentation
- Gradient accents, smooth CSS transitions
- Keyboard navigation (← → arrows, Home/End, Space)
- Progress dots and slide counter
- Responsive design for mobile/desktop
- Key takeaways summary slide

## Constraints

- **Timeout**: 600s hard limit
- **Target**: ~80 unique pages per run
- **Report quality**: Concise, readable, 5-10 pages max (~8K chars) — never merge raw scraped sources
- **Deduplication**: Use `` tags during generation to facilitate duplicate removal
- **Text cleaning**: Aggressively strips YouTube metadata, Instagram boilerplate, Reddit headers, and creator names
- **PDF extraction**: IEEE Xplore and Semantic Scholar return HTML wrappers — extraction will fail on these sources
- **Retention**: Keep only the latest *report* per topic; **never delete raw data** (`data/raw/<slug>/pages.json`, `pdfs.json`) — downstream consumers (e.g. the learning-forge video pipeline) re-derive scenes from it on later runs
- **Synthesis**: Use the agent's own LLM for report synthesis, NOT Tiny Fish API
- **New directory per run**: Every research creates a fresh `<topic-slug>-<timestamp>` subdirectory — never reuse or overwrite
- **Keep the topic string short.** The topic is slugified (lowercase, spaces → dashes) and used as a single directory path component — an over-long topic string exceeds the 255-byte per-component path limit and the run crashes with `OSError: [Errno 63] File name too long` at save time, *after* all the scraping (the data is lost with it). Pass a compact topic (~10 words, key terms only); the nuance belongs in the generated queries, not the topic string
- **Both files mandatory**: Every run must produce both `.md` and `.html` — no exceptions. Render the `.html` programmatically from the authored `.md` (`python3 -c` with the `markdown` package, `extensions=["tables", "fenced_code"]`) wrapped in a self-contained dark-theme template (GitHub-dark palette: `#0d1117` bg, `#58a6ff`/`#3fb950` accents, styled tables/pre/code) — hand-writing the HTML duplicates the markdown and drifts from it.
- **Git commit + push mandatory**: After generating files, commit and push with `git push origin HEAD` (the skills repo default branch is `main` — never origin/master)

## Synthesis Pitfalls (grounded content)

- **Tag every claim by evidence tier when the topic is forward-looking (release dates, roadmaps, pricing, unannounced models).** Separate: confirmed by official sources (press releases, product docs) vs community-reported (engine PRs, Reddit, third-party repos). Never present community estimates as confirmed — put the tier next to each claim in the report (e.g. a CONFIRMED / UNCONFIRMED tag in the table). Check that the vendor's own Hugging Face org / blog has no repos or dates; confirm whether third-party repos carrying the name are placeholders (0 downloads, README-only) before citing them.
- **Confirm the collector persisted full text before synthesizing.** Length-limited scrapers and custom collectors often store only a preview length, metadata, or URL — not the cleaned body. Before synthesizing grounded content, check that your collected data (e.g. `pages.json`) actually contains full text; if it stores only lengths/metadata, re-fetch the authoritative/official URLs (serialized and paced for Tiny Fish rate limits) and synthesize from that. Never author grounded content from thin air, and never paste raw scraped HTML into a report.
- **Benchmark/pricing comparisons: use two independent charts, not one.** A score board (e.g. SWE-bench Verified from an independent harness) and a separate price list (official API docs + OpenRouter/LiteLLM listings) — a model can rank #1 on score and #10 on price. Also check the cost/task column carefully: boards often report avg cost/task, not list price; keep list price and cost/task distinct. For cheaper third-party routes (OpenRouter/GMI/etc.) the "input price range $X–$Y across N providers" line is the reliable number, not the vendor's list price.
- **Pricing moves daily; cite the check date.** Prices on AI API pages change within weeks/months; a promo pricing reinstatement can reverse a cheap price. State the date each price was checked and quote the cheaper of listed routes, noting promo ends (e.g. an 80%-cut Luna pricing is permanent — verify). Convert in-chat rates to the user's currency at the current RBI reference mid-rate (~₹90+/USD) and say so; don't quote a stale rate.
- **Verify repo claims (license, stars, last-push, language) against the GitHub API per repo — and use authenticated `gh api repos/<owner>/<repo> --jq '...'`, never an unauthenticated curl loop.** The unauthenticated endpoint caps at 60 requests/hour per IP; once exhausted it returns null/empty fields instead of an error, so a whole verification table silently reads as "license: None" and you may wrongly exclude healthy repos. When a survey turns on licenses, treat the API check as mandatory before ranking, not optional garnish. Language-filtered surveys need one level deeper: GitHub's `.language` field is a primary-label heuristic that flips on rewrites (a Zig JS runtime became 79% Rust; a C monitoring agent became Go-majority), so confirm byte composition via `gh api repos/<owner>/<repo>/languages` before assigning or excluding a repo from a language bucket — never bucket by memory or description text. Drive discovery from `gh search/repositories 'q=language:<X>+stars:>N&sort=stars'` rather than a memory-compiled candidate list, which misses migrated projects and misremembers owners (404s mean wrong owner path — resolve via search, don't retry the guess). Full recipe: `references/github-repo-curation.md`.
- **For model-catalog tasks (filtered lists of open-weight models by param count / downloads / domain), drive discovery from the HF Hub API, not web search** — snippets can't enforce numeric gates and miss niche domain models; resolve params + license per model via `/api/models/<repo_id>` before including any row. Full recipe: `references/hf-hub-model-catalog-research.md`.
- **Code license ≠ asset license.** A permissively licensed tool that embeds vendor icon sets (e.g. AWS Architecture Icons are © Amazon under AWS's own terms; sprite packs may be CC-BY-ND) inherits the asset terms even when its code is MIT/Apache. In license-sensitive reports, state both layers explicitly and answer "what do I pay?" from the asset owner's published terms page.
- **Validate authored artifacts against the downstream consumer's parse format before committing.** A markdown compiler may require a specific shape — for example `---` frontmatter with `topic`/`source`, and non-empty `## Section` bodies. Mirror the consumer's parser in a small validation script (frontmatter-fence + `##`-split regex) and fix format errors before commit rather than shipping artifacts the consumer rejects.
- **Scan authored artifacts for stray mixed-language tokens before committing.** Long generated `.html`/`.md` can pick up stray characters from another language mid-generation; lint does not catch them and they ship silently. Grep the authored file for unexpected-script tokens and fix before staging.
- **Inventory-style research ("find all software/tools for X") needs a whole-domain matrix before searching, not topic-driven queries.** Topic queries cluster around whatever is most famous for the domain; less-famous categories get silently dropped. Enumerate the full lifecycle the deliverable implies first (for a software-startup stack: source control, CI/CD, test management, bug/issue tracking, API testing/mocking, code quality, error tracking, observability, secrets, feature flags, docs/wikis, communication, email, invoicing/CRM), then run at least one query per category and verify per-category coverage against the checklist before delivering. An "all software to run a startup" pass built from topic queries once skipped the entire QA/test-management category and needed a second full round.
- **For hardware-fit recommendations, check the host's own specs before ranking.** When the user qualifies a recommendation with their machine ("low RAM", "fits my Mac", "runs on my GPU"), run `sysctl -n hw.memsize` + `system_profiler SPHardwareDataType` (or the OS equivalent) early instead of ranking purely from published numbers. Engine/chip gating (inference engines restricted to newer silicon), disk size vs resident-memory footprint, and offload options (e.g. keeping large embedding tables on SSD) only matter relative to the actual unified memory and chip generation — and that single check can demote or disqualify an otherwise top-ranked candidate. State the host being optimized for at the top of the report.

## Output Format

### Phase 1–3 Output: `research_data.json`

Structured JSON at `skills/deep-research/research_data.json` containing:
- `topics`: array of researched topics
- `themes`: identified thematic clusters
- `sources`: deduplicated source URLs with metadata

### Phase 4 Output: Synthesized Report

Uses the agent's own LLM to produce:
1. Executive Summary
2. Theme Sections (with evidence from sources)
3. References (top 30 sources)

Then generates:
- A markdown report (`.md`) with full research findings
- An HTML slideshow (`.html`) with responsive, animated presentation

Both files go into a new `<topic-slug>-<timestamp>` directory under `skills/deep-research/reports/`, then are committed and pushed to git.

## Tool Access Notes

- **`web_search` can silently degrade to a weaker backend mid-run** (result metadata shows a fallback engine) and then return off-topic SEO junk for niche tooling queries — especially ones mixing proper nouns and hyphenated product names. Re-issue the same intent re-phrased with quoted exact phrases (e.g. `"puppet parser validate"`) before concluding the topic has no coverage; check the `served_by`/engine field in results to notice the degradation.
- **Do NOT use shell `exec` to read `research_data.json`** — safety guards block access to `skills/` directory from exec sandbox. Use the `read_file` tool instead.
- Exec sandbox is restricted to workspace directory only.
- **Run non-trivial Python from a file, not inline `python3 -c`** — shell mangling of f-strings/nested quotes wastes turns. Write the script to a file and run `python3 path.py`.
- **`TINYFISH_API_KEY` is only present in the shell/terminal context, not inside `execute_code`.** An `execute_code` call reading it gets an empty string and the API returns HTTP 401. Keep TinyFish work in `terminal()` (write the runner to a file first) and never print the key or its prefix — log redaction is not sufficient for keys with `sk-tin…`.
- **Never embed credential reads in authored runner-script source.** File-write pipelines can rewrite secret-looking tokens (e.g. `os.environ.get("…_API_KEY")`) to `***` before they land on disk, producing a SyntaxError at run time — and `read_file` may display clean code while the on-disk bytes are corrupted. Have the script take the key as `sys.argv[1]` and invoke it as `python3 runner.py "$TINYFISH_API_KEY"`. If lint flags a syntax error but the code shown looks valid, dump the suspect line with `od -c` to see what is actually on disk.

See `references/runner-adaptation.md` for adapting the bundled runners to rate limits and arbitrary topics. For real-estate research — Bangalore land micro-markets (BBMP/BMRDA approval framing, land-₹/sqft sorting, appreciation verdicts) AND residential-flat screening (ready-to-move buyer criteria: size + transit-distance filters, price ranking, RERA/OC due diligence) — see `references/real-estate-land-research.md`. For India personal-finance tasks (amount-parking briefs, post-tax yield comparisons, corporate-bond/NCD safety verdicts), see `references/india-personal-finance-research.md`. For India equity/IPO stock-screening reports ("which stocks will double", smallcap/midcap/largecap picks, IPO pipelines), see `references/india-equity-stock-screening.md`. For self-hosted open-source software stack selection (startup ops stacks, low-RAM tool choices by category), start from `references/self-hosted-lightweight-stack.md` and verify each candidate's current license/maturity before recommending.

## Bundled runners: legacy status

- `scripts/run_lean_fetch.py` is the **recommended** runner — serialized, rate-limit-safe, topic-agnostic (takes a queries file, not a hardcoded query list).
- `scripts/run_synthesize.py` is a **topic-hardcoded legacy example** (theme map, copy, and advice strings baked in from one prior topic). Do not run it on new topics — follow `references/runner-adaptation.md` and write a fresh synthesis per run.
- `synthesize_for_video.py` is a one-off Kannada news-video experiment (agy-based); reference only.

## Dependencies

- `pypdf`, `pdfplumber`, `pdftotext` (poppler)

## Known Issues

- IEEE Xplore and Semantic Scholar consistently return HTML instead of binary PDFs
- Report generation must support thematic synthesis, not just concatenation

## TinyFish API Rate Limits (operational)

- The TinyFish search/fetch APIs **rate-limit when calls are parallelized**. Never fire multiple `tinyfish_search` or `tinyfish_fetch` requests concurrently — **serialize** them (one at a time, with a small delay between queries).
- On an `403 Forbidden` from the Firecrawl-backed search endpoint, wait **~60 seconds**, then proceed (retry). Do not escalate it as a broken tool.
- Pacing pattern: one search query → collect URLs → fetch those pages (batched, but sequentially) → then the next query. This keeps you under the rate limit while still scraping in batches of ~10.
- **Never print the API key.** Quote it only inside headers (`X-API-Key`), never echo it to a terminal or chat message — an env value that lands in a log leaks the credential.
- **Check subtopic coverage before curating.** After a multi-subtopic collection, walk the digest against every planned subtopic — rank-prioritized URL selection can let one source family consume the entire fetch quota (a 12-page quota once produced 8 pages from a single service and zero from two other planned services). Cap the fetch-list selection at ~4 URLs per query, and verify coverage AFTER fetching, not only before curating: empty or short fetches can zero out entire subtopics even when selection was capped. For any gap found post-fetch, run a small top-up script that re-searches only the missing subtopics (≤3 pages each), serialized with the same 60s retry discipline, and APPENDS to the checkpoint `pages.json` (never overwrite); rebuild the digest before authoring.
