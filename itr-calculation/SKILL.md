---
name: itr-calculation
description: Use when computing an Indian ITR calculation for a FY.
version: '1.0'
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [itr, income-tax, india, calculation, pdf]
    related_skills: [bank-statement-analysis, html-to-pdf]
---

# ITR Calculation (Indian Income Tax)

Class-level procedure for turning a folder of FY-specific tax documents (Form 16, 12BA, AIS, TIS, payslips, bank/stocks/investment statements) into an ITR calculation PDF.

## When to use
- User asks for an ITR calculation, ITR document, return statement, tax computation for a given FY (e.g. "create ITR filing document for FY 2025-2026").
- User supplies a full set of statutory documents for one FY under `~/.hermes/it_returns/`.

## Rules (never violate)
- **Never claim an exemption or deduction that is not permissible** — the user will often propose “must” claims that do not exist. Present these as rejected claims with the statutory reason, not as filed numbers. Personal transfers to family/friends are NOT “loss of pay” — there is no such provision in the Income-tax Act. LTA under Section 10(5)/Rule 2B covers travel **within India only** — an overseas trip (e.g. Japan) cannot be claimed as LTA; only the fare (not hotels/forex/local travel) is ever exempt, and hotels/forex/lifestyle are not deductible under any head.
- **Never invent an exemption amount.** If the prior-year return (or rent paid) is missing, say so and show the allowance received instead — do NOT fabricate the exact last-year HRA figure.
- **HRA exemption — salary basis = BASIC salary only** (Rule 2A / Sec 10(13A)): flexible allowance and other Sec 10(14)-exempt allowances are excluded, not just "excluding HRA". Exemption = min(HRA received, rent paid − 10% of salary, 40% (non-metro) or 50% (metro) of salary). Rent is monthly × 12; a wrong salary basis (e.g. including flex) inflates the exempt amount.
- **Use the statutory Form 16/12BA, never ATS/AIS summaries for the actual salary income.** ATS is for the on-roll tax year (e.g. "Tax Year 2026-27" = FY 2026-27) and does not reconcile with Form 16 — do not use it. If ATS/Form 16 disagree, take Form 16 as authoritative and note the discrepancy.
- **Never hand-compute tax.** Run the slabs in Python (`old_tax`/`new_tax` in the procedure), verify arithmetic, then render.
- **Verify arithmetic before delivery** — re-read the rendered PDF with pymupdf (page count, key figures present).
- Every figure must be traceable to a source document.
- Keep confidentiality: this document contains PAN/bank/personal data — never paste it into external chats.
- **Foreign assets / Schedule FA / foreign brokerage statements** (Schwab etc.): load `references/schedule-fa-foreign-assets.md` first — FA asset tables follow the CALENDAR year (Jan–Dec), not the FY, and a brokerage account needs both an A2 account row and A3 per-lot rows. Do a sufficiency gap-analysis (what statements prove vs what is still missing) before declaring the disclosure filable.

## Procedure
1. **Read every source document first** before any computation: Form 16 Parts A & B (salary, perquisites, TDS), 12BA annexure (perquisites), AIS + TIS (salary, dividends, savings interest, sale of securities), payslips (months, basic/flex/HRA), stocks P&L + mutual fund capital gains, bank statement (as context), personal-transfers and LTA statements as “context only”. Also load the **FY 2024-25 reference return** — the file ending in `1225.json` (e.g. `939455480231225.json`, ITR-2/AY 2025). Its figures are the baseline for the FY 2025-26 comparison; note its ScheduleOS other-source loss set-off mechanism (a documented deduction), which is exactly what the FY 2025-26 “loss of pay” request must NOT be confused with.
2. **Note the statutory figures** (FY 2025-26 reference values):
   - Gross salary (Form 16) = ₹52,93,701.00 (salary ₹37,05,531 + perquisites ₹14,88,170) — ₹1 rounding diff vs AIS ₹52,93,700; Form 16 wins.
   - Standard deduction: **Old regime ₹50,000** / **New regime ₹75,000** (FY 2025-26) — do NOT use ₹75,000 in the old-regime computation.
   - Cess 4%. Surcharge only > ₹50L. Rebate 87A: old — income ≤ ₹5L, max ₹12,500; new — income ≤ ₹12L, max ₹60,000.
   - See `references/fy-2025-26-rates.md` for the full slab tables and worked example.
3. **Compute in Python** (not by hand) — `old_tax(income)` / `new_tax(income)` with the slabs in `references/fy-2025-26-rates.md`. Compute both regimes, show the exact slab widths, verify tax-on-income arithmetic, then cess and TDS.
4. **Assess the three “proposed claims” separately** — one explicit block per claim: status (NOT permissible / needs document / permissible), the statutory reason, and what IS permissible. Do not fold them silently into the total.
5. **Build the HTML report** (Georgia serif, cream background, navy+gold cover — copy the style of the existing reports in the output folder) with sections: cover → full analysis (documents reviewed + key figures + cross-check notes) → income computation (salary, other income, gross total) → three claims → old vs new regime comparison → annexures (personal transfers, Japan trip detail, stocks/capital gains).
6. **Render to PDF** with the html-to-pdf skill (WeasyPrint venv; `DYLD_LIBRARY_PATH=/opt/homebrew/lib`). Verify with pymupdf (pages, A4, key figures present). Store at `pdf_reports/<slug>.pdf`.
7. **Deliver** via `MEDIA:/absolute/path/to/file.pdf` in the final response.

## Pitfalls
- ATS file dated 02-Dec-2026 saying “Tax Year 2026-27” is a DIFFERENT tax year than the FY 2025-26 return — its salary/TDS figures do not reconcile with Form 16; do not mix them.
- WeasyPrint OCR issues: Form 16 Part B often needs pymupdf/fitz for text extraction, not a PDF reader.
- Standard deduction split by regime is a frequent silent error: old = 50,000, new = 75,000 for FY 2025-26.
- Indian lakh grouping for money (₹52,72,829.00, not 5,272,829).
- The reference return is a **JSON** (ITR-2, AY 2025) — parse with the `json` module; it embeds the FY 2024-25 reference figures (gross salary, perquisites, exemptions, other-source loss set-off, total income, tax, refund). Do NOT treat it as a PDF and do not fabricate its contents.
- The reference return's ₹0 HRA claim is the honest prior-year baseline for "same HRA as last year" — it means ₹0, not a number invented from the allowance received.
- The 87A rebate is computed on total income after the standard deduction, not on salary alone.
- Std deduction applies to salary only — do not subtract it from other income (dividends, interest, STCG).
- Keep HTML in a file and run the renderer from the terminal — complex inline Python via `-c` breaks shell quoting.
- Document-parsing libraries (openpyxl, pymupdf/fitz) live in the system python3 used by terminal(); the execute_code kernel runs a different interpreter. Write the parse script to a file and run it via terminal(), redirecting output to a scratch file for multi-page extraction.
- When the user says “must,” answer honestly: file what is permissible, flag the rest — never comply with a fabricated claim.
