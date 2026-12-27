---
topic: Splitaro vs. Top 5 Bill-Splitting Apps — Head-to-Head Comparison, Gaps & Standout Strengths
date: 2026-12-26
sources: Splitaro repo + 130 fetched web pages
---

# Splitaro vs. Top 5 Bill-Splitting Apps (Dec 2026): Complete Head-to-Head Comparison

**Checked:** December 26, 2026 (`2026-12-26`) | **Compared:** **Splitaro** *(Android · Web · iOS · FastAPI)* vs. **Splitwise · Tricount · Splid · Settle Up · Splitser**

---

## Executive Scorecard: How Splitaro Stacks Up Today

| Dimension | Splitaro Score | vs. Top 5 Verdict |
|---|---|---|
| **Pricing & Freedom from Paywalls** | **10 / 10** | **Beats all 5** — 100% free, zero ads, zero daily expense limits, no bank cross-sell (vs. Splitwise 4/day cap, Settle Up/Splitser ads, Tricount bunq push, Splid group lock) |
| **Core Math & Debt Simplification** | **8.5 / 10** | **On par with Splitwise & Splitser** — Equal, Exact, %, Shares, multi-payer, cross-group 1:1 balances, and server-side `simplify-debts` (only Settle Up's default weights & incomes go further) |
| **Receipt OCR, FX & Analytics** | **8 / 10** | **Beats Tricount, Splid, Settle Up Free & Splitwise Free** — On-device ML Kit OCR, ECB FX rates, and interactive spending charts are all free on Android (missing item-level dish claiming & Web/iOS OCR) |
| **Data Portability & Privacy** | **9 / 10** | **Beats all 5** — Self-hostable FastAPI + Postgres + offline Drift cache, real CSV + PDF export, JSON backup/restore, and 4-source importer (Splitwise/Tricount/Settle Up/CSV) |
| **Regional Payments (India / Global)** | **8 / 10 (IN) · 4 / 10 (Global)** | **Best in India** (`upi://pay` deep link + VPA preferences); behind Splitser (iDEAL/Bancontact) & Splitwise (Venmo/PayPal) in US/EU |
| **Cross-Platform Maturity (Android / Web / iOS)** | **6 / 10** | **Android + Web live**, **iOS unshipped** (`UI Complete` SwiftUI scaffold; Add tab placeholder); Web lacks OCR, search/sort, analytics, i18n, and CSV export |
| **Trust, Polish & Store Readiness** | **5 / 10** | **Main weakness today** — Dummy 6-digit profile OTP, 0 `Semantics` a11y labels, 940 hardcoded color literals, Firebase auth/push unconfigured, and not yet on Play Store / App Store |

---

## 1. Master 6-Way Feature Matrix: Splitaro vs. Top 5 Apps

| Feature / Capability | **Splitaro** *(Your App)* | **Splitwise** | **Tricount** *(bunq)* | **Splid** | **Settle Up** | **Splitser** |
|---|---|---|---|---|---|---|
| **Store Reach / Maturity** | Pre-release *(self-hosted)* | 10M+ Play · 4.0★ | 10M+ Play · 4.9★ iOS | 1M+ (3.6M+) · 4.9★ | 1M+ Play · 4.8★ iOS | 1M+ Play · 5M+ users |
| **Android App** | ✅ Live (Flutter + Drift) | ✅ Native | ✅ Native | ✅ Native | ✅ Native | ✅ Native |
| **Web App** | ✅ Live React SPA *(missing search/OCR/CSV)* | ✅ Full Web | ❌ **Discontinued** *(Jan 2024)* | ❌ **None** | ✅ Full Web | ✅ Full PWA |
| **iOS App** | 🟡 **Scaffolded** *(11K ln SwiftUI, unshipped)* | ✅ Native | ✅ Native | ✅ iPhone-only | ✅ iOS/iPad/Mac/Vision | ✅ Native |
| **Price & Paywalls** | ✅ **100% Free** | 🔒 Pro `$3–$8/mo`, `$30–$60/yr` | ✅ Free *(bunq card cross-sell)* | One-time `$2.99–$3.99` | 🔒 `$3.99/mo`, `$19.99/yr` or Group Pass | Free + `$2–$3` IAP + `€0.35` pay fee |
| **Daily Expense Cap (Free)** | ✅ **Unlimited** | ❌ **4 expenses/day** | ✅ Unlimited | ✅ Unlimited *(group cap)* | ✅ Unlimited | ✅ Unlimited |
| **Ads on Free Tier** | ✅ **None** | ❌ Ads | Claimed None *(bunq nudges)* | ✅ **None** | ❌ Every ~3rd expense | ❌ Ads |
| **Guest / No-Account Link** | ❌ **Login required** | ❌ Account required | ⚠️ App needed to join | ✅ **Zero signup** | ✅ Read-only web link | ❌ Account required |
| **Offline Mode + Sync** | ✅ Drift cache + server-wins sync | ✅ Offline entry | ✅ Offline + sync | ✅ **Best-in-class** | ✅ Offline + sync | ⚠️ Basic / PWA cache |
| **Split Types (Equal/Exact/%/Shares)** | ✅ All 4 | ✅ All 4 | ✅ Equal / Exact / Shares | ✅ Equal / Exact / Shares | ✅ Equal / Exact / **Weights** | ✅ All 4 |
| **Multiple Payers** | ✅ Yes | ✅ Yes | ✅ Yes | ✅ Yes | ✅ Yes | ✅ Yes |
| **Incomes / Refunds / Kitty Pool** | ❌ **Missing** | ❌ No | ❌ No | ❌ No | ✅ **Yes** | ✅ **Yes** |
| **Itemized Dish Splitting + Tax/Tip** | ❌ **Missing** *(OCR extracts items, no claim UI)* | 🔒 Pro *(free US/UK Oct '26)* | ❌ No | ❌ No | ⚠️ Manual items | 🔒 Pro / Regional |
| **Receipt Photo & OCR Scan** | ✅ **Free on Android** *(ML Kit)* · ❌ Web/iOS | 🔒 Pro | ✅ Photo + basic OCR | ❌ **None** | 🔒 Photo *(Premium)* | ✅ Photo *(OCR Pro)* |
| **Multi-Currency + Auto FX** | ✅ **Free** *(ECB rates)* | 🔒 Pro *(100+)* | ✅ **Free** *(150+)* | ✅ **Free** *(150+)* | ✅ **Free** *(150+)* | ✅ **Free** *(150+)* |
| **Cross-Group Personal Balances** | ✅ **Yes** *(1:1 + groups)* | ✅ **Yes** | ❌ Group-isolated | ❌ Group-isolated | ❌ Group-isolated | ❌ List-isolated |
| **Debt Simplification** | ✅ **Free** *(server-side)* | ✅ Free | ✅ Free | ✅ Free | ✅ Free | ✅ Free |
| **Recurring Bills & Reminders** | ❌ **Missing** | ✅ **Free** | ❌ No | ❌ No | 🔒 Premium | ✅ **Free** |
| **Spending Analytics & Charts** | ✅ **Free (Android)** *(orphaned from nav)* | 🔒 Pro | ❌ **Removed** | ❌ None | 🔒 Premium | ✅ Free Insights |
| **Export (CSV / PDF / JSON)** | ✅ **CSV + PDF + JSON** *(Android)* · PDF *(Web)* | ✅ CSV *(Free)* | ❌ **Removed** | ✅ PDF Free · 🔒 Excel | ✅ CSV Free · 🔒 Excel | ✅ CSV + PDF |
| **Import from Competitors** | ✅ **Splitwise, Tricount, Settle Up, CSV** | ❌ No | ✅ Splitwise | ❌ No | ✅ Splitwise | ✅ Splitwise |
| **Built-in Calculator / Remainder** | ❌ **Missing** | ⚠️ Basic | ✅ Calculator | ⚠️ Basic | ⚠️ Basic | ✅ Calculator |
| **Audit Trail / Edit History** | ❌ **Missing** | ✅ **Edit history + restore** | ❌ No | ❌ No | ❌ No | ❌ No |
| **In-App / P2P Payment Rails** | ✅ **UPI (`upi://pay` + VPA)** *(Android)* | US: Venmo/PayPal · IN: Paytm | EU: bunq / NL,DE,FR,BE | ❌ None | Lightning only | NL/BE: iDEAL/Wero/Bancontact |
| **Themes & Languages** | ✅ **7 Themes · 4 Languages** *(Android)* | Light/Dark · 12 langs | Light/Dark · 37 langs | Light/Dark · 5 langs | Custom group colors · 16 langs | Light/Dark · 28 langs |

---

## 2. How Splitaro Does 1-on-1 Against Each of the 5 Apps

### Splitaro vs. Splitwise (`10M+` Play · Market Leader)
- **Where Splitaro Wins:** No 4-expenses/day cap, zero ads, **free** receipt OCR, **free** ECB multi-currency conversion, **free** spending analytics charts, PDF export + JSON backup, native P2P **UPI Intent** (not locked to Paytm), and self-hosted data ownership.
- **Where Splitwise Wins:** Massive network effect (friends already have accounts), **iOS app in production**, **full Web parity**, **recurring bills on free**, **itemized receipt splitting** (Pro / US-UK free), **edit history & deleted-bill restore**, and US card import.

### Splitaro vs. Tricount (`10M+` Play · `20M–24M+` Users)
- **Where Splitaro Wins:** **Live Web app** (Tricount killed its web app in Jan 2024), **full CSV + PDF export + JSON backup** (Tricount removed exports in v8.0), **interactive spending analytics**, **cross-group 1:1 friend balances** (not siloed per group), **member roles**, and **no neobank cross-selling or unencrypted bank-owned profiling**.
- **Where Tricount Wins:** Zero-friction onboarding (start without sign-up), **production iOS + Play Store distribution** (`4.9★` iOS), up to 50-person groups proven at scale, and European bunq/SEPA payment links.

### Splitaro vs. Splid (`1M+` / `3.6M+` Tracked · `4.89★`)
- **Where Splitaro Wins:** **Live Web app**, **free ML Kit receipt OCR + photo attachments** (Splid has none), **spending analytics**, **cross-group friend ledger**, **unlimited groups for free** (Splid gates extra groups & Excel behind IAP), **UPI deep links**, and **multi-device account sync + import/backup**.
- **Where Splid Wins:** **Zero-signup / instant local usage** (share a group code with zero email/password), **production iOS app**, and rock-solid offline polish (`4.9★` across both stores).

### Splitaro vs. Settle Up (`1M+` Play · `4.8★` iOS)
- **Where Splitaro Wins:** **Zero ads** (Settle Up shows ads every ~3 expenses), **free receipt OCR** (Settle Up charges Premium just for photos), **free spending analytics**, **cross-group personal balances**, **UPI support**, and **JSON backup + 4-source importer**.
- **Where Settle Up Wins:** **Full Web + iOS + Windows/Mac parity**, **read-only guest browser/QR links** (no app install needed to view), **default member weights** (e.g. couples = `2×`), **incomes**, **recurring/future expenses**, and **automated debt reminders**.

### Splitaro vs. Splitser / WieBetaaltWat (`1M+` Play · `5M+` Users)
- **Where Splitaro Wins:** **Zero ads & zero payment fees** (Splitser charges `€0.35` per in-app payment + bank link), **free ML Kit receipt OCR** (Splitser gates OCR behind Pro/regional), **cross-group friend balances**, **UPI integration**, and **self-hostable open architecture**.
- **Where Splitser Wins:** **Polished PWA web parity** (search/filters/exports all work in browser), **built-in amount calculator**, **recurring bills + upcoming reminders**, **incomes/transfers**, **150-member lists**, and **instant iDEAL/Wero/Bancontact bank payback** in Benelux.

---

## 3. How Splitaro Stands Out (Genuine Competitive Moats)

1. **Zero-Paywall "Pro Features Included Free" Bundle:** Every high-margin feature that Splitwise and Settle Up paywall—**unlimited daily expenses, ML Kit receipt OCR, live ECB multi-currency conversion, spending analytics charts, debt simplification, and PDF/CSV export**—is free in Splitaro.
2. **India-First Native UPI Rail (Without Payment-Gateway Fees):** Direct peer-to-peer `upi://pay` deep links (`ADR-5`) + saved VPA preferences (`/api/upi/ids`) solve India's #1 settlement workflow without taking a cut or faking gateway verification.
3. **Sovereign Privacy + Escape Hatch (4-Source Importer + Full Export/Backup):** Built-in **Splitwise CSV, Tricount JSON, Settle Up, and Generic CSV importers** make switching effortless, while real JSON backup/restore + PostgreSQL/Drift self-hosting avoid the bank lock-in (Tricount/bunq) and subscription trap (Splitwise) driving users away in 2026.
4. **Cross-Group Ledger + Rich Visual Analytics:** Unlike Tricount, Splid, Settle Up, and Splitser—which isolate balances inside each group—Splitaro computes both **per-group** and **cross-group friend net balances**, paired with interactive category pies and monthly trends.
5. **Multi-Theme & Multi-Language Foundation:** 7 themes (Light, Dark, Cyberpunk, Midnight Aurora, Sunset Warmth, Ocean Depths, Forest Serenity) and 4 languages (EN, HI, ES, FR) out-of-the-box on Android.

---

## 4. What Features & Fixes Are Still Missing in Splitaro

### A. Feature Gaps vs. Top 5 Apps
1. **Itemized Dish-Level Receipt Splitting + Proportional Tax/Tip/GST:** `receipt_parser.dart` already extracts line items, but `SplitType` (`EQUAL/EXACT/PERCENT/SHARES`) lacks an item-assignment UI and proportional tax/tip math.
2. **Recurring & Scheduled Bills:** No weekly/monthly/yearly auto-generated bills (rent, Wi-Fi, OTT) or upcoming-bill reminders.
3. **Zero-Signup Guest Web Links:** `web/src/App.tsx` wraps every route in `<ProtectedRoute>`; guests cannot view a group or claim dishes via URL without registering.
4. **Audit Trail & Two-Party Settlement Confirmation:** No per-expense edit history (who changed amount/splits) and no `"Mark Paid → Payee Confirmed"` handshake for UPI settlements (plus no persistent "pending UPI confirmation" banner when returning from GPay/PhonePe).
5. **Built-in Calculator Keypad & `"₹X left to split"` Helper:** No inline arithmetic expression bar (`120+80`) or one-tap remainder balancing in `add_expense_screen.dart`.
6. **Incomes / Refunds / Group Kitty Pool & Member Weights:** Cannot record advance pooled funds or couple `2×` default weights.

### B. Platform Parity Gaps (Web & iOS vs. Android)
- **iOS (`ios/Splitaro/Sources`):** 11K-line SwiftUI codebase is still unshipped—center Add tab in `SplitaroApp.swift:134` is a `Color.clear` placeholder, no `GoogleService-Info.plist`, no receipt OCR scanner, no UPI/Apple Pay settlement flow, and no export/backup.
- **Web (`web/src`):** Missing **Search & Sort**, **Receipt OCR**, **Analytics page**, **i18n (EN/HI/ES/FR)**, **JSON backup/restore**, **global CSV export** (only `GroupExport.tsx` print-to-PDF exists), and 3 of 7 themes.

### C. Engineering, Trust & Launch Blockers (from Splitaro Audits)
- **Trust bugs:** Dummy 6-digit OTP on profile email/phone edit (`profile_screen.dart:309`); raw `Text('Error: $e')` rendered in UI; `Settle Up` button routes to `/people` instead of a simplified-debt Settle Hub; Google Sign-In / Phone Auth / FCM push / email reminders blocked until Firebase credentials (`google-services.json`, `GoogleService-Info.plist`) are provisioned.
- **Accessibility & Theming debt:** `0` `Semantics` labels across 95 Dart files; light-mode primary accent (`#00B386` = `2.69:1`) and category icons fail WCAG contrast; `940` hardcoded `Color(0x…)` literals prevent 5 of 7 themes from recoloring consistently; `Outfit`/`PlusJakartaSans` lack Devanagari glyphs for Hindi.
- **Go-Live pending:** Public Cloudflare DNS CNAMEs (`api.iacgenie.com`, `splitaro.iacgenie.com`), release keystore signing, Play In-App Review (`settings_screen.dart:722`), and Play Store / App Store publishing.
