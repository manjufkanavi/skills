---
name: bank-statement-analysis
description: Use when converting bank statement PDFs into debit reports.
---

# Bank Statement Analysis

Class-level procedure for turning an Indian bank statement PDF into a classified, branded PDF report — the workflow behind IT-filing / tax-review prep.

## When to use
- The user provides a downloaded statement zip (e.g. under `~/.hermes/it_returns/`, or "the bank statement" from a zip) and asks to filter/classify/report debits — typically "filter debits above ₹5,000", "keep personal transfers only", "build a PDF report".

## Rules (never violate)
- Report only real, verified amounts — never fabricate or estimate.
- Personal transfers to a person → KEEP. Credit-card, fintech/payments (CRED, BOBCARD), e-commerce/marketplace purchases, vendors with GSTIN, forex service providers, financial-company/finance recovery payments → DISCARD.
- If unsure whether a receiver is a person or a business → search the receiver name with tinyfish BEFORE deciding. Business names show up in search results; people show person-shaped results (LinkedIn/academic/profile pages).
- Still unsure after searching → KEEP the row but APPEND it to the last section, explicitly flagged as unclear. Never silently discard a row.
- Keep the final report professional: branded cover, summary cards, dated table(s), discarded appendix, grand total at the bottom, Indian lakh-grouping numbering (₹9,65,214.00).

## Procedure
1. **Extract.** `unzip -o "<zip>"` in place (creates e.g. `FY 2025-2026/`). The statement PDF lives under `*/bank_statement/*.pdf`.
2. **Parse transactions** with pdfplumber, never by splitting raw text lines — see `references/bank-statement-parsing.md`.
3. **Filter** debits > threshold (default ₹5,000). Expect ~50–150 rows.
4. **Extract the receiver** from Particulars with the regexes in the reference — never `particulars.split('/')[N]`.
5. **Classify** per the rules, searching ambiguous receivers with tinyfish first (key handling: `os.environ.get("TINYFISH_API_KEY")` — see the tinyfish skill).
6. **Assemble**: personal rows sorted by date → unclear rows appended last → discarded appendix; compute per-list and grand totals.
7. **Generate the PDF** with the html-to-pdf skill (playwright Chromium preferred — see that skill's pitfall #10). Start from `templates/report-skeleton.html`, fill placeholders, render into `pdf_reports/<slug>.pdf` inside the working directory.
8. **Verify** programmatically with pymupdf (page count + A4, totals match, no text past right margin).
9. **Deliver** via Telegram by ending the response with `MEDIA:/absolute/path/to/file.pdf`.

## Pitfalls
- pdfplumber `extract_tables()` handles word-wrapped Particulars; raw-text parsing does not — don't parse `.get_text()` lines.
- M/s receiver names contain `/` (e.g. `M/S.AUTO PULSE BAJAJ`) — a naive `split('/')` breaks the receiver field.
- Write the generator as a file and run it via terminal — complex Python passed via `-c` breaks shell quoting.
- Indian lakh grouping for money (₹9,31,914.00), not 1,000-grouping.
- Verify totals in the rendered PDF; a report that doesn't reconcile is worse than none.
- `pdf_reports/` is created only when the report is built — don't assume it exists.
