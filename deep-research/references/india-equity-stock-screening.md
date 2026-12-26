# India Equity & IPO Stock-Screening Research

Use when the user asks to identify stocks likely to double/compound — recent or upcoming IPOs, SME listings, or already-listed companies (smallcap/midcap/largecap) — backed by financials and demand trajectory. Distinct from `india-personal-finance-research.md` (amount-parking / bond verdicts).

## Mandatory gates (apply to every pick)

1. **Tag each name with its "doubling engine"**: (a) company-guided earnings doubling, (b) cyclical/structural inflection with re-rating headroom, (c) value unlocking, or (d) pure compounding. If none applies, say so — never present a compounder as a doubler. At largecap scale especially, honestly separate "realistic doublers" from "anchors".
2. **Show the doubling math explicitly**: the PAT CAGR needed to double market cap in 2–3 years at a broadly constant multiple, vs the CAGR actually delivered recently. Arithmetic that only works off a tiny base gets flagged as such.
3. **Include an explicit exclusions/watchlist table with reasons** — it is part of the deliverable's credibility, not optional. Quality gates that disqualify: profit existing only via exceptional items (promoter bonus waivers, one-offs); negative cumulative FCF with high leverage; merger-arithmetic revenue growth where PAT actually declined; shrinking order book despite thematic hype; P/E so rich that upside is pre-priced (say "skip or wait for a sane band").
4. **State macro headwinds against the picks** (rate-cycle direction, oil, index P/E vs historical median) and give kill-switches + exit triggers + position-sizing guidance. Base-rate honesty: quote dispersion stats (e.g. how many recent IPOs doubled vs halved) so the user sees selection matters more than participation.
5. **Mandatory disclaimer**: educational research, not SEBI-registered advice; prices are dated approximations — verify before acting.

## Source hierarchy

Company filings first (investor presentations, annual reports, earnings-call transcripts via NSE/BSE archives), then brokerage IPO notes (Anand Rathi / IDBI Capital / ICICI Direct / Axis PDFs often mirrored on moneycontrol/images.moneycontrol.com), then financial media (ET/Moneycontrol/LiveMint/CNBC-TV18/NDTV). Cross-check live price/mcap/P/E from dated quote sources (Alphave, Screener, OI Charts, StockAnalysis, Bajaj Finserv pages); mark unverified figures with "—" rather than guessing. Brokerage target prices are data points, not endorsements — cite them as such.

## Search batching pattern (~15–20 queries, 3 rounds)

Round 1 — discovery: sector themes for the outlook year, IPO calendar/pipeline (recent listings + DRHP filings), brokerage consensus lists (JPM/Nomura/CLSA usually publish annual stock lists — search "<bank> <year> India stock list"). Round 2 — candidate financials: batch 5–6 searches, one per shortlisted name (revenue/PAT/order book/mcap). Round 3 — gap-fill: current quotes, watchlist verifications, index/valuation context. Use the lean manual fallback (direct `web_search`, batched) unless TinyFish tools are loaded.

## Report shape

Market context (index levels + P/E, policy rate, GDP/oil, street targets) → methodology with conviction tiers (★★★/★★/★) → per-name cards (snapshot kv-grid, financials with FY CAGRs, demand trajectory with TAM/order-book numbers, doubling math box, risks) → exclusions table → portfolio approach (weights, staggering, kill-switches, exit triggers) → summary table → dated references. Deliver as self-contained dark-theme single-file HTML via `MEDIA:` (Telegram renders no HTML in chat); keep the `.md` as the archived copy in the report dir.

## Authoring pitfall

Long ₹-context reports authored in one pass can pick up stray CJK characters mid-sentence (e.g. 竞争/消费 appearing inside English text). After writing each `.md`/`.html`, grep for non-Latin script ranges before committing — the write_file linter does not catch these.