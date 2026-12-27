---
topic: What Is Still Missing in Bill-Splitting Apps & Splitaro — Gap Analysis (2026)
date: 2026-12-26
sources: 39 web + 8 Splitaro repo sources
---

# What Is Still Missing? Deep Gap Analysis for Splitaro & the Bill-Splitting Market (Dec 2026)

**Checked:** December 26, 2026 (`2026-12-26`) | **Scope:** (1) Source-code-grounded gap audit of **Splitaro** (`~/.hermes/git_clone_dir/Splitaro`) across Android, Web, iOS, and API; (2) Market-wide unmet user pain points across the Top 5 apps (Splitwise, Tricount, Splid, Settle Up, Splitser) | **Evidence Base:** 39 TinyFish-fetched web sources (Reddit, UX case studies, 2026 app reviews, fintech analyses) + direct inspection of Splitaro source code and docs

---

## Executive Summary

Evaluating what is "still missing" requires looking at two layers side-by-side:

1. **Inside Splitaro (Android / Web / iOS / FastAPI):** Splitaro has evolved from an offline-only prototype into a working online-first platform (`kOfflineMode = false`, FastAPI + PostgreSQL, JWT auth, server-side balance & debt-simplification math, Flutter mobile with ML Kit receipt OCR, Splitwise/Tricount/CSV import, CSV/PDF export, EN/HI/ES/FR i18n, and `upi://pay` deep links). However, **significant gaps remain** across three fronts:
   - **Feature parity vs. the Top 5:** No itemized dish-level bill splitting (with proportional tax/tip/GST), no recurring/scheduled bills, no zero-signup guest web links, no audit trail/edit history or two-party settlement confirmation, no built-in amount calculator or live split-remainder helper, no member weights/default splits, and no income/refund ("group kitty") transaction type.
   - **Platform parity & completeness:** **iOS** (`ios/Splitaro/Sources`, 11K lines SwiftUI) is unshipped/UI-stage with missing OCR/UPI/export and a placeholder Add tab; **Web** (`web/src`, 21 pages) lacks receipt scanning, search/sort, analytics, i18n, backup/restore, and global CSV export; **Android** still has credential-gated Firebase gaps (Google Sign-In, Phone Auth, FCM push), a dummy 6-digit OTP on profile edits, and 940 hardcoded color literals + 0 `Semantics` accessibility labels.
   - **Production readiness:** Public Cloudflare DNS CNAMEs (`api.iacgenie.com`, `splitaro.iacgenie.com`), release signing, and Play Store / App Store publishing remain unfinished.

2. **Across the Top 5 Market Leaders (White-Space Opportunity):** Even the 10M+ download incumbents leave six clear user frustrations unresolved in late 2026—**silent group edits without audit logs**, **budget-app double-counting** (paying for a group breaks personal budgets), **paywalled or platform-locked itemized receipt splitting**, **privacy/ad/paywall friction** (Splitwise's 4/day cap, Tricount's unencrypted data + bunq bank push + dropped web/exports, Settle Up/Splitser ads), **fragmented payment rails**, and **contextual splits** (mid-trip joiners, date-pro-rated stays, natural-language entry).

---

## Part 1 — What Is Still Missing in Splitaro (Source-Code-Grounded)

### 1.1 Product & Splitting Features Missing vs. Top 5 Leaders

| Capability | Top 5 Market Benchmark | Current State in Splitaro *(Verified in Source)* | Gap Severity |
|---|---|---|---|
| **Itemized Receipt Splitting + Tax/Tip/GST** | Splitwise Pro (free US/UK Oct '26), Tab, Splitr, EvenRound | ML Kit OCR (`receipt_parser.dart`) extracts merchant/total/line-items into `/api/receipts`, **but** `SplitType` (`api/models/expense.py`, `expense.dart`) only supports `EQUAL`, `EXACT`, `PERCENT`, `SHARES` — **no item-claiming UI** or proportional tax/tip/GST distribution | **Critical** |
| **Recurring & Future Bills** | Splitwise (Free), Splitser (Free), Settle Up (Premium) | **0 implementations** in `api/models/expense.py`, `mobile/lib/`, `web/src/`, `ios/` (rent/Wi-Fi/subscriptions must be entered manually each month) | **High** |
| **Zero-Signup Guest Web Link** | Splid (code), Settle Up (read-only link), Kittysplit, Splitr | Web app (`web/src/App.tsx`) wraps all routes in `<ProtectedRoute>`; friends cannot view balances or claim items in a browser without creating an account | **High** |
| **Audit Trail & Two-Party Settlement Confirmation** | Splitwise (edit history + restore), Squara (creator-only edits + dual confirm) | No per-expense field diff/history log; anyone in a group can edit/delete, and UPI settlement relies on honor-system `"Yes — I have paid"` without payee verification | **High** |
| **Built-in Calculator & Split Remainder Helper** | Splitser, Tricount (`120+80` inline), Envelopes patterns | System numeric keyboard only (`SPLITARO_UX_AUDIT_AND_REDESIGN.md`); no inline expression bar and no `"₹X left to split"` auto-balance helper | **Medium** |
| **Default Member Weights & Saved Splits** | Settle Up (couple = `2×` weight), Splitwise Pro (default splits) | Groups do not store default per-member weights or reusable split presets | **Medium** |
| **Incomes, Refunds & Shared Kitty Pools** | Settle Up & Splitser (`incomes` + `transfers`) | Models only expenses and settlements (`isSettlement` boolean); cannot track pooled advance deposits ("trip kitty") or refunds cleanly | **Medium** |
| **Personal Budget Integration** | Cuzo ("only your share lands in your budget") | Analytics tracks user share (`₹3,975` in demo data), but there are no category budgets, monthly limits, or personal-only expense tracking | **Medium** |
| **Auto Bank / SMS / Card Parsing** | Splitwise Pro (US card import), Loopcut (on-device iOS SMS), Splitkaro | Manual entry, OCR photo scan, and Splitwise/Tricount/CSV file import only; no on-device UPI/bank SMS parser | **Low–Med** |

### 1.2 Cross-Platform Parity Gaps (Android vs. Web vs. iOS)

| Area | Android (`mobile/lib`, 41.7K ln Dart) | Web (`web/src`, 6.8K ln TSX) | iOS (`ios/Splitaro/Sources`, 11K ln SwiftUI) |
|---|---|---|---|
| **Overall Maturity** | Online-first + Drift offline cache (`FINAL-STATUS.md`) | Live SPA against FastAPI (`docker-compose.yml`) | UI + SwiftData/SyncEngine scaffold; **unshipped** (`documentation/README.md`: `🟡 UI Complete`) |
| **Add Expense Entry** | Full form + ML Kit OCR scanner | Form (`AddExpense.tsx`), **no OCR scan** | `AddExpenseScreen.swift`, **no OCR**, `SplitaroApp.swift:134` center tab is a `Color.clear` placeholder |
| **Search & Sort** | Implemented across Expenses/Groups/People | **Missing** (`documentation/README.md`) | Basic search bar in `GroupsScreen` / `PeopleScreen`; no sort/filter parity |
| **Exports & Backup** | Real CSV + PDF + JSON backup/restore (Google Drive blocked on Firebase) | Group print-to-PDF (`GroupExport.tsx`) only; **no CSV, no JSON backup/restore** | **Missing** |
| **Analytics & Charts** | Dedicated `analytics_screen.dart` (currently orphaned from bottom nav) + expense charts | Basic dashboard chart only; **no Analytics view** | **Missing** |
| **i18n & Themes** | EN/HI/ES/FR localized; 7 themes defined (5 broken by hardcoded colors) | English only; 4 themes (`neon/violet/blue/orange`) | English only; theme stubs |
| **UPI Payments** | `upi://pay` deep link + `upi_ids` preferences | UPI/Cash selection (`SettleUp.tsx`), **no mobile UPI Intent handoff** on desktop | **No UPI Intent / Apple Pay / regional rail integration** |

### 1.3 Engineering, Trust, Accessibility & Release Blockers in Splitaro

From `SPLITARO_UX_AUDIT_AND_REDESIGN.md`, `FINAL-STATUS.md`, `e2e-ui-tier-plan.md`, and `features_to_implement.txt`:

1. **Firebase & Auth Gaps (`ADR-4` / `P3.9`):** No `google-services.json`, `GoogleService-Info.plist`, or `firebase_options.dart`. Consequently, **Google Sign-In**, **Phone Auth** (`phone_auth_screen.dart` is a 16-line `"Coming soon"` stub), **FCM remote push notifications**, and **real reminder emails** (currently dev-stubbed) are non-functional.
2. **Trust-Breaking Artifacts:**
   - `profile_screen.dart:309–312` accepts **any 6-digit OTP** (`"123456"`) as valid email/phone verification.
   - Raw exception strings (`Text('Error: $e')`) render directly in `group_detail_screen.dart`.
   - `Settle Up` quick action on Home routes to `/people` rather than a dedicated simplified-debt Settle Hub; no persistent "pending UPI confirmation" state if the user switches apps to pay and returns.
3. **Accessibility & Theme Integrity Failures:**
   - **0 `Semantics` / `semanticLabel` tags** across 95 Dart files (breaks TalkBack/VoiceOver and makes Appium UI E2E brittle, documented in `e2e-ui-tier-plan.md`).
   - Light-mode brand accent (`#00B386` = **2.69:1**, AppBar `#00E5A0` = **1.65:1**) and all 9 category icon colors (**1.19:1–2.78:1**) fail WCAG AA contrast.
   - **940 hardcoded `Color(0x…)` literals** across 29 files prevent 5 of the 7 themes from actually recoloring screens; `Outfit`/`PlusJakartaSans` lack Devanagari glyphs, causing mixed-font rendering in Hindi.
   - `elasticOut` bounce + count-up from `₹0` on every Home visit; `SizedBox.shrink()` loaders cause layout jumps.
4. **Release & Distribution Pending (`features_to_implement.txt` & `FINAL-STATUS.md`):**
   - Public Cloudflare DNS CNAMEs (`api.iacgenie.com`, `splitaro.iacgenie.com`) not yet created.
   - No Play Store release keystore, store listing, Play In-App Review integration (`settings_screen.dart:722`), or App Store / TestFlight pipeline.
   - 3 open E2E `@known_issue` gaps (`F-1` post-login ErrorWidget check, `F-4` binary attachment API 500, `F-2`/`F-3` auth/reset edge cases).

---

## Part 2 — What Is Still Missing Across the Top 5 Market Apps (Industry White-Space)

Analyzing 39 community threads (Reddit `r/apps`, `r/BuyFromEU`, `r/SideProject`, `r/iosapps`), UX teardowns, and 2026 challenger apps reveals six recurring gaps that **none of the Top 5 incumbents solve well together**:

1. **Verifiable Trust: Edit Audit Trails, Permissions & Mutual Settlement Confirmations**
   - *User pain:* In Splitwise, Tricount, Splid, and Settle Up, any group member can silently edit or delete expenses (even bills they weren't part of), and Splitser's `"Offset all balances"` settlement is irreversible.
   - *Missing standard:* Creator/payer-locked edits (or change-request approvals), immutable per-field before/after audit logs, and two-party `"Mark Paid → Counterparty Confirmed"` states.
2. **True Itemized Dining UX (Photo → Tap Items → Proportional Tax/Tip/Service Charge) Without Paywalls or App Installs**
   - *User pain:* At restaurants, parsing 15+ lines plus service charge, GST/sales tax, and tip by hand is so slow that groups give up and split evenly. Splitwise locked itemization behind Pro (only opening US/UK *Itemize* in Oct 2026); Tricount, Splid, and Settle Up don't do AI line-item extraction; Tab is US-only and mobile-only.
   - *Missing standard:* Instant AI receipt OCR on any phone/browser + live guest QR link where table-mates tap their own dishes and tax/tip/discounts split proportionally.
3. **Zero-Friction Guest Participation + Full Cross-Platform Parity**
   - *User pain:* Tricount dropped its web app in Jan 2024; Splid has no web app; Splitwise forces every participant to create an account and limits free users to 4 expenses/day; Settle Up guests only get read-only web views.
   - *Missing standard:* Full web + iOS + Android parity where guests can view, claim items, and add expenses via a link without mandatory registration.
4. **Pro-Rated & Dynamic Group Membership ("Joined 2 Days Late")**
   - *User pain:* On multi-day trips or house-shares, someone arrives late, leaves early, or joins the group after expenses were already logged. Every top-5 app forces manual retroactive edits across dozens of bills.
   - *Missing standard:* Date-range stay/attendance rules per member and one-click `"Re-split past group expenses"` on join (pioneered by niche challengers like SplitterUp/Tabello).
5. **Personal Budget Sync + Cross-Group Global Netting Without Bank Lock-In**
   - *User pain:* Paying for a group dinner inflates your personal expense tracker, while Tricount/Splitser/Splitwise treat personal budgeting and group splitting as separate silos (or cross-sell neobank accounts like bunq). Meanwhile, Tricount, Splid, Settle Up, and Splitser isolate balances per group instead of netting across groups like Splitwise.
   - *Missing standard:* Personal "true-share" budget ledger + opt-in cross-group debt netting + E2E encryption / local-first ownership with clean CSV/JSON portability.
6. **Multi-Rail Borderless Payback + Natural-Language Input**
   - *User pain:* In-app payments are siloed (Venmo in US, iDEAL/Bancontact in Benelux, UPI in India). And entering expenses still requires 6–8 form taps instead of typing or speaking `"Paid 1200 for cab, split with Amit and Priya"`.

---

## Part 3 — Prioritized Roadmap Recommendation for Splitaro

| Priority | Action Item | Closes Gap In |
|---|---|---|
| **P0 (Trust & Store Readiness)** | Fix dummy OTP (`profile_screen.dart`), ban `Error: $e`, wire real Firebase config (`google-services.json`, `GoogleService-Info.plist`), create Cloudflare DNS CNAMEs, fix WCAG contrast + add `Semantics` labels, ship Play release build | Splitaro Release & Store Trust |
| **P1 (Core Splitting Differentiators)** | Add **Itemized Receipt Splitting** (extend existing ML Kit OCR line-items with dish-claiming + proportional GST/tax/tip), add **Recurring Bills**, build **Settle Hub** with pending-UPI confirmation state, add **Inline Calculator + Split Remainder Helper** | Parity w/ Splitwise & Splitser + Beats Tricount/Splid |
| **P2 (Growth & Cross-Platform Parity)** | Add **Zero-Signup Guest Web Links** (view/claim/add via token URL), bring **Search/Sort + Analytics + CSV/JSON Export + i18n** to Web, complete **iOS** core flows (Add tab, OCR, TestFlight) | True Android + iOS + Web Triad |
| **P3 (Market White-Space Moat)** | Add **Immutable Edit Audit Log + Two-Party Settle Confirm**, **Pro-Rated Trip Dates / Re-split on Join**, **True-Share Personal Budgets**, and **Natural-Language / On-Device SMS Quick Split** | Solves what *none* of the Top 5 nail |

---

## References

### Web Research Sources (Fetched Dec 2026)
1. [Every expense-splitting app compared (2026) — EvenRound](https://evenround.com/blog/every-expense-splitter-compared-2026)
2. [Spleven, Splitwise, Tricount, Splid & Settle Up Compared (2026)](https://spleven.com/compare/)
3. [Best Free Splitwise Alternatives — Donget (Dec 2026)](https://donget.com/en/blog/best-free-splitwise-alternatives/)
4. [Best Tricount Alternatives 2026 — GoodShare (v8.0 removal analysis)](https://goodshare.app/blog/tricount-alternatives/)
5. [The 11 Best Splitwise Alternatives in 2026 — SplitterUp](https://splitterup.app/blog/splitwise-alternative)
6. [The Best Bill-Splitting Apps in 2026 — Splitt](https://splitt.cash/blog/best-bill-splitting-apps)
7. [Best Splitwise Alternatives in 2026 — Splitwin](https://splitwin.app/blog/best-splitwise-alternatives/)
8. [The 7 Best Bill Splitting Apps of 2026 — Splitty](https://splittyapp.com/learn/best-bill-splitting-apps/)
9. [Why I Built Squara (Trust, Audit Trails & Confirmation)](https://squara.app/learn/behind-squara/why-i-built-squara)
10. [Tab Case Study: Line-by-Line Receipt, Tax & Tip UX — Nishh.dev (2026)](https://www.nishh.dev/work/tab)
11. [A Budgeting App That Also Splits Bills — Cuzo](https://cuzo.app/guides/budget-app-that-splits-bills)
12. [Loopcut: Split, Spend, AutoPay (On-Device SMS & E2EE) — App Store](https://apps.apple.com/us/app/loopcut-split-spend-autopay/id6831005107?ct=get-link&pt=129745941)
13. [UPI Bill Split - QR & Pay — Google Play](https://play.google.com/store/apps/details?id=cce.guru.upibillsplit&hl=en_US)
14. [Reddit r/apps — "I'm tired of Splitwise!"](https://www.reddit.com/r/apps/comments/1izw2zx/im_tired_of_splitwise_any_other_suggestions_for/)
15. [Reddit r/apps — Best Splitwise Alternative Poll](https://www.reddit.com/r/apps/comments/1815m9j/best_splitwise_alternative/)
16. [Reddit r/BuyFromEU — Recommended Alternatives for Splitwise](https://www.reddit.com/r/BuyFromEU/comments/1n0m646/recommended_alternatives_for_splitwise/)
17. [Reddit r/SideProject — Building a 100% Free Splitwise Alternative](https://www.reddit.com/r/SideProject/comments/1uc8itf/i_spent_two_years_building_a_100_free_alternative/)
18. [Splitwise Alternative: 8 Apps Compared — Alpacto (Nov 2026)](https://alpacto.com/apps/splitwise-alternatives/)
19. [Fintech Bites: "Split the Bill" Functionality — FinTech Insights](https://www.fintechinsights.io/blog/fintech-bites-split-the-bill-functionality-usa)
20. [Billbox UX Design Case Study — Kaiwen Liu](https://www.kaiwenliu.com/billbox)

### Splitaro Source-Code & Documentation Evidence (`~/.hermes/git_clone_dir/Splitaro`)
21. `docs/FINAL-STATUS.md` — Online-first architecture, ADR-1–ADR-5, test status, DNS/Firebase gaps
22. `docs/SPLITARO_UX_AUDIT_AND_REDESIGN.md` — 940 color literals, 0 `Semantics`, contrast ratios, dummy OTP, stub inventory
23. `docs/e2e-ui-tier-plan.md` — 91 E2E scenarios, Appium semantics gap, `@known_issue` F1–F5
24. `features_to_implement.txt` — Pending feature checklist (Play Store publishing, Firebase, auth, support)
25. `api/models/expense.py` & `mobile/lib/core/models/expense.dart` — SplitType enum (`EQUAL/EXACT/PERCENT/SHARES`), ECB FX fields
26. `web/src/App.tsx` — React 21-page router, `<ProtectedRoute>` auth requirement, missing web parity items
27. `ios/Splitaro/Sources/App/SplitaroApp.swift` — SwiftUI shell, placeholder Add tab (`Color.clear`)
28. `documentation/README.md` — Cross-platform feature matrix (Android vs. Web vs. iOS vs. API)
