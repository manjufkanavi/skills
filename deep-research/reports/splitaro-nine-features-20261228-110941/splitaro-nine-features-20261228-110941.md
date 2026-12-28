---
topic: splitaro-nine-features
source: deep-research lean manual fallback (web_search + web_extract), 2026-12-28
---

# Splitaro Nine New Features — Research Synthesis

Research run for the Splitaro 9-feature campaign (itemized splitting, tax/tip
allocation, recurring bills, guest links, audit trail, settlement confirmation,
inline calculator, kitty/weights/incomes, auth OTP + sessions). Method: batched
web searches across competitive + standards sources, authoritative doc extractions
(SMTP2GO API v3, OWASP Session Management), exact-algorithm source reading
(Betterment), plus a first-party audit of the iacgenie-platform reference repo.
Distilled architecture specs live in `splitaro/docs/research/` (commit efe2e70).

## 1. Itemized dish-level splitting (F1)

Splitwise shipped "Itemize" (Oct 2026): scan a receipt, tap what you had, and
shared items can be assigned to multiple people with the item split evenly
between them; tax and tip are apportioned proportionally to item subtotals.
Participants can join without installing the app (QR flow) — the same no-signup
mechanic Splitaro builds as F3B guest links. Splitwise's KB confirms the split
mode family (equally / exact / percentage / shares / adjustment / itemized) and
that grocery-run partial itemization is a first-class use case.

**Design takeaway:** assignment UI must make "shared dish → N people → each owes
price/N, paise-exact" obvious, with per-person running totals visible during
editing. Integer-paise arithmetic with largest-remainder distribution is the
only safe storage path (see §2).

## 2. Penny-precise proportional allocation (F2 core math)

Consensus algorithm across Betterment engineering ("Penny-Precise Allocation"),
inletAP allocation-rounding docs, and the Wikipedia largest-remainder method
(Hamilton's method): work in integer cents/paise; for each bucket compute
`divmod(inflow * weight, total_weight)` → quotient + remainder; leftover =
inflow − Σquotients; hand out 1 paise each to buckets in descending remainder
order until exhausted. Betterment explicitly warns their Ruby sort was unstable
on equal remainders — Splitaro pins tie-break to stable original position.
Verified invariant for every implementation (Python/Dart/TS):
Σ(person payables) == grand_total EXACTLY, asserted by property tests.
GST convention: CGST+SGST arrive as two lines summing to one tax (sum them,
never double-count); IGST is one line; "round off" ±paise folds into the
leftover pool.

## 3. Recurring & scheduled bills (F3A)

Splitwise: repeat picker inside the expense date field (weekly/fortnightly/
monthly/yearly), repeats forever until stopped, posts within the same hour as
the original, optional per-recurrence email reminder; web lists all series in
one place, mobile only per-instance ("Repeats monthly | Next expense on July 1").
Editing the latest instance changes future repeats only. EvenOut adds the better
state vocabulary — Pause / Resume / Stop repeating with chips ("Next on Oct 30",
"Paused · Needs attention", "Ended") — adopted for Splitaro. Both leave gaps
Splitaro fills: interval_count (every N weeks/months), end_date, skip-one,
run-now, and an idempotent materializer guarded by UNIQUE(recurring_id,
occurrence_date) — double-posts are the classic failure mode and the ledger
makes restarts/crashes safe by construction. Month-end anchors clamp (Jan 31 →
Feb 28/29), never overflow.

## 4. Zero-signup guest web links (F3B)

Comparative evidence (dolio.org expense-app matrix): Settle Up's invite link
carries permission levels (30=owner, 20=read/write, 10=read-only) and an active
flag so it can be switched off — the good precedent. Tricount's link grants
read+write, is unique and can NEVER be rotated; their own terms warn strangers
can obtain it from browser history — the anti-pattern. Security baseline for
Splitaro: high-entropy CSPRNG tokens (secrets.token_urlsafe(32) ≥ 256-bit),
rate limiting, expiry, revocation, view counting, and a WHITELIST PII-safe
serializer (display names only — never emails/phones/UPI ids); unknown/revoked/
expired tokens return 404 (never 403, which leaks existence). v1 scope: read-only
links; write-access guest modes explicitly out.

## 5. Audit trail design (F4)

Strong cross-source consensus (dbplanner.io, zeroexp.dev table-design guides,
Pernix audit-trail library): ONE append-only table for all entities (per-model
history tables duplicate columns and break on parent schema changes); columns
actor + entity_type/entity_id + action + before/after JSONB; NO foreign keys
from audit rows to business tables so history outlives deleted rows; writes
commit atomically IN THE SAME TRANSACTION as the business change; keyset cursor
pagination on (created_at, id) — no OFFSET/COUNT(*) on large tables; app role
INSERT+SELECT only; diff computed at read time from snapshots; skip no-op
updates (empty diff → no row). Every row answers five questions: who, on whose
behalf, what, the change, and context (when + human summary).

## 6. Two-party settlement confirmation (F5)

Venmo's model clarifies the boundary: money sent to a VERIFIED account is final
immediately (no confirm step; disputes are post-hoc), while UNCLAIMED pending
payments have a take-back window with 30-day expiry. Splitaro settlements are
bookkeeping claims, not money movement — both-party confirmation is the trust
mechanism — but backward compatibility dominates: existing balances apply every
settlement row, and frozen E2E scripts assert instant-apply behavior. Decision
encoded in the spec: lifecycle pending_confirmation → confirmed|disputed|
cancelled, balance_service filters to confirmed (+legacy 'paid') only, and an
auto_confirm flag default preserves legacy semantics for existing clients so
frozen scripts stay green WITHOUT being edited. Idempotent transitions via
UPDATE ... WHERE status guard; remind throttled ≥1h.

## 7. Inline calculator + remaining helper (F6)

No mainstream splitter shows live inline-math evaluation or remaining-to-allocate
feedback during entry — a genuine differentiator at near-zero UX cost. Money
safety rules: evaluate in integer paise, commit only on Enter/blur/submit,
strip currency symbols and comma grouping before parsing, suppress evaluation
during IME composition, reject negative/oversized/deep expressions. The
"₹X left to split / left to settle" pill is semantic-state driven (amber
remaining/over, success balanced) using existing theme text tokens for WCAG AA
across all 7 themes; server re-validates sums (client math is UX, server math
is truth). Explicitly NOT a modal calculator.

## 8. Kitty, member weights & incomes (F7)

Kitty pattern (split-the-bill.app guide, Cashinator shared-fund guide, Splitty
build log): everyone pays INTO one pot; contributions recorded per member
(own-contribution-only enforcement); expenses drawn FROM the pot flagged
kitty-paid; live balance = Σcontributions − Σdraws; end-of-trip settlement
compares paid-in vs used and distributes/refunds the rest. Splitty's key
structural insight: track contributions and expenses SEPARATELY and classify
each expense (kitty-paid / person-reimbursed / personal). Default splits/weights
(Splitwise Pro, splitwyze guide): group-level saved default (None/Equally/
Percent/Shares) auto-seeds new expenses; shares ARE weights ("2/1/1" = first
person pays double) and scale to any bill total — exact-amount defaults make no
sense (documented rationale). Incomes/refunds/cashback must keep Analytics
"Spending" charts pure: separate ledger, credits never become fake
expense_splits rows, optional toggleable income view.

## 9. Auth validation, email OTP & sessions (F8/F9)

**Reference-repo audit (iacgenie-platform, read directly):** three bugs found
and excluded from the port — (1) routers/auth.py:1746 verifies password-reset
OTP by comparing a JWT-embedded `otp_hash` against `stored_otp_hash[:8]` with
verify_exp=False: the typed code is NEVER checked; (2) smtp2go_email_service.py:82
hardcodes an API key as a getenv default; (3) jwt_utils.py:445 logs `otp[:3]`
at generation. Good shapes to port: bcrypt rounds=12 hash_otp; SMTP2GO payload
{to[], sender, subject, html_body} with X-Smtp2go-Api-Key header; success =
HTTP 200 AND data.succeeded > 0; exponential-backoff retry ≤3; frontend
OTPInput/PasswordStrengthMeter/ResendTimer component shapes (all verified
present).

**Standards (OWASP MFA + Session Management cheat sheets, MDN OTP):** OTPs need
short TTL (10 min per spec), single-use invalidation on success, strict attempt
limits (5 strikes), regenerate-and-overwrite on resend (no multiple valid
codes), 60s cooldown, CSPRNG generation, never log any part of the code; hashing
is recommended despite the small keyspace because attempt limits + TTL bound
offline attack. Password-reset enumeration defense: identical response shape
whether or not the email exists. Sessions: users MUST be able to view active
sessions (device/IP/last-used), remotely terminate any session, and see an
activity logbook; session ids ≥64-bit entropy CSPRNG; revocation immediate
(killed session's next request → 401); last_used_at updates throttled to avoid
write amplification; mask IPs for non-current sessions.

**SMTP2GO API v3 (official docs):** POST https://api.smtp2go.com/v3/email/send,
header X-Smtp2go-Api-Key, JSON body; regional base URLs (us/eu/au) available,
global used; sender must be a verified SMTP2GO sender — verify on homeserver
during deploy with the real key from ~/.bash_profile (runtime-assembled, never
printed or committed).

## Verdict

All nine features have clear competitive precedent, settled algorithmic answers
(largest-remainder paise math), and standards-backed security designs. The two
highest-risk areas are (a) F5 backward compatibility with frozen E2E assertions
— mitigated by the auto_confirm flag decision, and (b) F8's reference-repo bugs
— mitigated by the explicit do-not-port audit above. Wave ordering (F1→F2,
F-features→F4 instrumentation, F6/F7→wiring pass) respects all dependency edges
found in the codebase anchors.

## References (primary)
1. splitwise.com/itemize — Itemize launch page (shared-item even split, tax/tip proportional)
2. kb.splitwise.com/balances-and-expenses/what-are-different-ways-i-can-split-an-expense
3. betterment.com/engineering/penny-precise-allocation-functions — LRM algorithm + stability warning
4. inlet-ap.com/docs/allocation-rounding — Hamilton's method for billing
5. en.wikipedia.org/wiki/Largest_remainder_method
6. kb.splitwise.com/balances-and-expenses/how-can-i-manage-recurring-expenses
7. evenoutapp.com/guides/splitwise-recurring-expenses — pause/resume/stop + status chips
8. dolio.org/compare/expense-apps-without-signup — Settle Up permission levels vs Tricount non-rotatable link
9. help.venmo.com Cancel Payment + Pending payment articles — claim-window vs final semantics
10. split-the-bill.app/use-cases/manage-a-group-kitty — contribution recording pattern
11. cashinator.net/shared-group-fund — pay-in/pay-out/settle bookkeeping
12. alizaabi.om/writing/projects/building-splitty — kitty-first architecture, three expense kinds
13. splitwyze.com/blog/group-default-split-roommates — shares-as-weights rationale
14. dbplanner.io/articles/audit-log-table-design + zeroexp.dev/library/audit-log-table-design
15. github.com/Pernix-Labs/pernix-audit-trail — atomic writes, read-time diff, keyset cursors
16. cheatsheetseries.owasp.org Multifactor_Authentication_Cheat_Sheet — OTP handling/storage
17. cheatsheetseries.owasp.org Session_Management_Cheat_Sheet — active-session visibility/termination
18. developer.mozilla.org Web/Security/Authentication/OTP — email OTP flows, TTL norms
19. developers.smtp2go.com docs (send-an-email, getting-started, authentication, general-api-resources)
20. iacgenie-platform (local, read-only audit): routers/auth.py:1746, utils/jwt_utils.py:435-484,
    services/smtp2go_email_service.py, frontend ui/{OTPInput,PasswordStrengthMeter,ResendTimer}.tsx