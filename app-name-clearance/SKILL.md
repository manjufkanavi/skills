---
name: app-name-clearance
description: Use when naming or vetting an app/product name.
---

# App Name Clearance

## When to Use
User asks to brainstorm/rename an app or product, asks "is this name free/taken", or needs store/GitHub/domain/trademark clearance before branding.

Brainstorm candidate names for an app/product, then vet each for collisions (stores, repos, products, registries, trademarks) before the user commits to branding. Never hand over a name unscreened.

## Workflow

1. **Understand the product intent first** — read the repo/design docs so names fit the actual feature set and market (e.g. India-first expense splitting implies Hindi-root words, UPI culture).
2. **Landscape scan before ideation** — 2–3 `web_search` rounds on "best <category> apps <market>" to map incumbent names. Identify SATURATED MORPHEMES (recurring word-parts competitors use, e.g. for Indian fintech: hisab/khata/kharcha/paisa/split/settle) and AVOID them entirely — those namespaces are provably crowded and trademark-heavy.
3. **Generate ~20 candidates** mixing Hindi-root words with strong meanings (share, equal, clear, coin) and coined/brandable names. Deliver as a NUMBERED list with a one-line meaning hook each, flagging known risks inline (⚠️), plus a top-3 recommendation. Numbered list because the user picks by number.
   - **When the user narrows intent** (e.g. "only bill-splitting", not general expense tracking), generate names that encode that exact ACTION — imperative/verb forms ("split it now"), turn-taking culture words, receipt/meal/hangout metaphors — not generic money words. A name that only fits the broad category loses to one that names the specific job.
   - **The user iterates in themed batches** ("20 more Indian", "20 more Japanese/Kannada"). Each new round MUST exclude every previously-proposed AND screened name and reuse none of the same saturated morphemes; open a fresh root/language each round. Never re-surface a name already in the dead/risky ledger below.
4. **Per-candidate screening, in this order** (batch independent `web_search` calls, ~2 per turn):
   a. Exact name on both stores: `"<name>" site:play.google.com OR site:apps.apple.com`
   b. Open-source/product collisions: `github "<name>" <domain keywords>` and plain `"<name>" app <category>`
   c. Company-registry check for the target market (India: search `"<name>" pvt ltd OR LLP zaubacorp instafinancials`) — an active financial-services company is a direct Class 36 conflict even with zero apps.
   d. Pre-screen the whole shortlist's top tier proactively in the same turn as answering "check X", so the user can re-pick without another round-trip.
5. **Trademark check (final gate, after user picks)** — India: https://tmrsearch.ipindia.gov.in/tmrpublicsearch/ , search Classes **9, 42, 36** (software, SaaS/services, financial). The portal requires a mobile OTP — enter the user's number, then STOP and ask the user for the OTP via clarify/chat; never guess it. Verify results against both word marks and phonetic variants.

## Screening rules (pitfalls)

- Treat PHONETIC TWINS as collisions, not just exact matches — a same-sounding local competitor creates real confusion and opposition risk (e.g. "Baanto" nearly identical to an existing split-expenses app "Baटो"). Weak even without an exact hit.
- A visible ™/® on ANY enterprise or SaaS platform using the name (even different vertical) kills it — mark-to-date opposition risk. Check `<name> startup OR platform` before proposing.
- Same name in an UNRELATED consumer vertical (calorie counter, astrology) still matters: crowded names invite objections and make SEO/store search hopeless; count them as crowd evidence, not as clean.
- Store listing existence beats web presence: a live Play Store or App Store app with the SAME INTENT is an instant kill regardless of size or age.
- Surname-only usage (a person named X) does not block, but note it — it means zero distinctiveness protection.
- Domain availability is NOT part of web_search screening — check .com/.in/.app explicitly once a name survives the above, before the TM step. Procedure that works: `whois <domain>` and grep for "No match" / "available for registration" (= free) vs "Domain Name:" (= taken). rdap.org curl gets rate-limited/blocked mid-batch (HTTP 302 then error 1015) — don't rely on it; use terminal whois with a few seconds between lookups. A taken domain showing Hostinger `DNS-PARKING` nameservers means parked-but-registered (buyable via aftermarket), not in active use — note it as such.
- When the user asks for "names that are already clean" or "generate, check, then list", do NOT deliver an unverified batch — screen every candidate first (stores + web + domain) and list ONLY survivors with their evidence, plus the kill list of what died and why.
- Deliver verdicts as ✅ clean / ⚠️ risky (with reason) / ❌ dead (with the specific colliding artifact named: package id, store id, URL) — the user wants the evidence, not adjectives.
- Check FILM/ENTERTAINMENT title collisions too — common Indian phrases are movie titles and producers file Class 9 TMs around them ("Splitaro Barabar": ZEE5 film + SP Cinecorp TM app 5638807; "Batwara": 1989 film + upcoming 2026 release). A famous-title phrase is dead even with zero apps.
- Screened-and-dead ledger (don't re-check; propose alternatives): Hanchike (DEAD 2026-12: hanchike.com = live SaaS 'Event Hospitality & Operations Platform' by TechieTech IT Services LLP, ©2026, brands itself 'Hanchike is Kannada for allocation and sharing'; also descriptive-common-noun risk for split apps), Hissa, LenDen, Karzo, Tulya, Sootra (TM'd by Medhya), Splitra, Equito, Wari, Kulki, Batwara, Osame, Splitzo, Splitzen, Splitzy (THREE apps), Splitlo, SplitMitra, Splitzee, Splittio, Splitaro Barabar (film title + TM app 5638807). Clean so far: Nikkam, Splitaro (splitaro.in/.app free; .com parked). Risky: Splitqo (no exact hit + splitqo.com/.in free, BUT live iOS 'Spliqo' expense-splitter one letter off + Devpost 'Splitq' bill-splitter + SPLIWO Class-9 TM in India), SplitKlub/SplitClub (DEAD 2026-12: SPLITCLUB USPTO 99919496 pending class 9/39, live iOS SplitClub cost-split app, github kishanhitk/splitclub RN clone — K↔C phonetic twin), Baanto, Rupaka, Tumba, Sumase (Spanish insurance broker owns exact word), SplitYaar (splityaar.in in development), SplitDost (splitdost.in registered), Splitnex (.com taken + Splitnet/SplitNeat/SplitEx neighbors), Spliqa (Spliq one letter off). SplitMadi/SplitMaadi (DEAD 2026-12: live 'Split Maadi' expense-splitter — Play com.splitmaadi.app + App Store id6760179743 + splitmaadi.com SaaS, India dev Gaurav Thakur, UPI-focused; Splitmadi = one-vowel phonetic twin, same intent = instant kill). Split Sutra (DEAD 2026-12: Devfolio 'Sutra — Split payments like never before' hackathon product same intent; India TM #7245932 Class 35 advertised Feb 2026 + 'SUTRA Computer Software' app Feb 2026; SUTRA AI Pvt Ltd + 4 more registered companies; SutraLabs/SutraAI + TwoResearch SUTRA OSS saturation; Karam/Aam/Karma Sutra films + Kama Sutra association; splitsutra.com/.in were free but irrelevant). Clean so far:
- Coined "Split*" names screen fast because the Split- prefix space is heavily farmed (Splitwise clones): expect most coins dead, but unusual suffixes (-qo, -ro) can survive. Japanese coins get claimed quickly too (Wari, Osame both taken) — same coined/low-frequency rule applies.
- Every real Hindi/money-space word is claimed (hisab/kharcha/paisa/split/settle/rupee/batwara/udhaar namespaces all crowded); best survival odds are coined or low-frequency words (Kannada/Japanese/Sanskrit-coined tier). User is receptive to Japanese and Kannada roots.

## User context

- User's prior app name "Splitaro" is taken/trademark registered — expect renames, and expect the chosen name to need full clearance before any store/branding spend.
- Deliver concisely (bullets/numbered lists); user selects by number and expects autonomous continuation through all screening steps without being asked at each one.
