# India Personal-Finance Research (investments, yields, bond-safety verdicts)

Use when the user asks where to park an amount ("₹X lakhs for N years", "safe + high yield"), or asks for a verdict on a specific instrument (corporate bond/NCD, FD scheme, small-savings scheme, fund).

## Core rules

1. **Tax-adjust before ranking.** Compare *post-tax* returns at the user's slab (+cess), never headline rates. Debt funds/FDs/govt schemes are taxed at slab (Sec 50AA for debt MFs); equity and arbitrage funds get LTCG 12.5% above ₹1.25L/yr after 12 months; PPF/EPF are exempt. Consequence: at the 30% slab, arbitrage funds (~7.3% pre-tax) beat every taxable fixed-income option (~8.2% pre-tax → ~5.6% post-tax) post-tax. State the assumed slab explicitly; the ranking flips at lower slabs.
2. **Match horizon to lock-in.** Flag mismatches loudly (e.g. RBI Floating Rate Bond's 7-year lock vs 3–5 yr money; PPF's 15-yr lock and ₹1.5L/yr cap can't deploy large lumps). Small-savings rates reset quarterly per MoF OM notifications (quarters start Jan/Apr/Jul/Oct) — verify the CURRENT quarter's OM, not aggregator pages that may lag; frozen-rate quarters mean govt schemes trail the market cycle.
3. **Safety hierarchy for a "safe" brief** (strongest first): sovereign (G-Sec/SDL/T-bills via RBI Retail Direct, min ₹10k) → AAA corporate/bank FDs (no DICGC — split ₹5–10L per issuer) → DICGC-insured bank/SFB FDs (cover is only ₹5L per bank — split across banks) → rated NCDs (satellite only, 5–10% of corpus) → REITs/hybrid/gold (market-linked units, hedge not core). Post repo-rate moves, banks/NBFCs re-price FDs within days — note the timing ("rates just hiked, may be cut later").
4. **Bond/NCD safety-verdict checklist — verify against primary sources:**
   - Rating agency rationale (CRISIL/ICRA site): current action, date, defined downgrade triggers, what the rating scale word means (A = "adequate safety", NOT AAA).
   - BSE/NSE GID or term sheet (bond.bseindia.com PPM files): security type, asset cover, debenture trustee, corporate/personal guarantees.
   - NSDL/BSE records: secured vs unsecured, listing venue, allotment date, default history (fpi.nsdl.co.in trade repository).
   - Exchange trade reports: actual traded price/YTM and volume — thin daily trade count = liquidity risk, plan to hold to maturity.
   - MCA charges (entiva.in etc.): open charges show bank exposure size.
   Aggregators (Groww, RightBonds, EZBond, RetailBonds, Livemint coverage) are fine for DISCOVERY and cross-checks; the rating rationale + GID are authoritative for terms.
5. **Verdict vocabulary: "legitimate" ≠ "safe".** Always separate: (a) fraud check — real CIN, SEBI-regulated issue, genuine operating business with named blue-chip clients; (b) credit risk — rating tier, acquisition-led vs organic growth, heavy capex, group notch-up dependence; (c) structural risks — no DICGC, no sovereign backing, thin secondary market. Give a concrete satellite cap (% of corpus), buy channel (only SEBI-regulated platforms/broker debt segments — never WhatsApp/tele-call offers), and exit trigger (rating outlook → Negative).
6. **Media-hype guard.** "Guaranteed X% fixed return" headlines on corporate bonds are marketing — nothing corporate is guaranteed; a double-digit YTM is the market pricing in credit risk. Say so explicitly in the report.
7. **Mandatory disclaimers:** educational research, not SEBI-registered advice; cite the check date on every rate/yield (they change with quarterly resets and auctions); past fund returns ≠ future.

## Report shape for these tasks

- Allocation brief: market-context section (rate cycle timing) → headline-vs-post-tax comparison table → ranked options with amounts/percentages → deliberately-excluded list with reasons → sample allocation table with blended pre/post-tax numbers → action checklist → dated references.
- Single-instrument verdict: verdict box up top (three badges: legitimacy / rating tier / insurance gap) → verified-facts table → strengths ✅ / risks ⚠️ → post-tax math → sized recommendation. Keep it compact (4 search rounds suffice); same repo flow as any deep-research run (fresh `<slug>-<ts>/` dir, md+html, raw/synthesized dirs, index.json entry, stage-only commit + push, MEDIA: delivery).
