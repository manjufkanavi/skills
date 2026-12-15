# IacGenie Platform — UX/UI Critique & Modernization Report

**Auditor persona:** Senior UX designer (20 yrs) · **Date:** 2026-12-15
**Method:** Full source read of `platform/frontend` (~21.7K lines, 30+ page/component files) + live DOM/style audits of the running app at 127.0.0.1:3002 across 1440px / 820px / 390px viewports, light & dark themes + WCAG contrast math on every recurring color pair.

---

## Executive Verdict

IacGenie has something most products never get: a **real design-token system** (1,019-line `tokens.css` with dark overrides, reduced-motion coverage, semantic status/agent/DAG/console tokens), a disciplined motion policy (framer-motion + `MotionConfig reducedMotion="user"`), honest empty/error states, and an accessibility-aware UI kit. The engineering craftsmanship is visible in the code comments (UX-R2…R10, U1.x audit markers).

But the product is being held back by **four systemic failures**:

1. **Two parallel color systems.** `tokens.css` defines the brand; meanwhile `GeneratorUI.tsx` (106 hex literals), `InlineReviewPanel` (69), `DesignReviewPanel` (69), `ConversationalClarifyAgent` (44), `PromptCanvas` (26) hardcode raw hex with hand-rolled `dark:` pairs. The token system is a suggestion, not a law.
2. **Dark mode is ~85% done.** 25+ components ship **zero** `dark:` variants — including chrome users touch every session: `OrgSwitcher`, `ProjectDropdown`, `NotificationBell` (top bar), `SocialLogin` (sign-in page), `DiffViewer`, billing tables, `StateMachineVisualizer`, `Pagination`, `SwaggerPage` (entirely light), plus landing's `HowItWorksSection` and `TrustLogoGrid`. Live audit confirms white islands inside dark pages.
3. **WCAG contrast failures on brand-critical elements.** `slate-400` uppercase labels on white = **2.56:1** (AA needs 4.5). White text on the brand-orange primary button = **2.80:1** — *the main CTA of the entire product fails accessibility*. 10px body text appears on Dashboard/Deployments/Usage Analytics.
4. **Touch targets.** On a 390px phone, **62–74% of interactive elements are under 44px**: Settings 19/27, Runs 15/24, Landing 20/27. Breadcrumb "Home" link is 15px tall; the ⌘K trigger is 38×30; org/project switchers are 34px.

**Overall: 6.8/10** — an engineering-grade foundation wearing a mid-tier visual skin. The fixes below are mostly *enforcement and richness*, not reinvention.

### Scorecard

| Surface | Score | One-line verdict |
|---|---|---|
| Global shell (sidebar/topbar/mobile nav) | 8.0 | Best surface in the product; chrome widgets break dark mode |
| Drift Inbox | 7.5 | Strong triage logic; needs master-detail density |
| Usage Analytics | 7.5 | Real charts with draw-in motion; palette & drill-down missing |
| Recipe Gallery | 7.5 | Good a11y care; cards need previews & hover affordance |
| Import Wizard | 7.5 | Excellent 5-step flow; needs sticky rail + celebration |
| Runs Board | 7.0 | Honest rules documented; visually flat table |
| Pipeline Detail | 7.0 | Robust; monolithic file, hex-literal panels |
| Deployments | 7.0 | Permission-gated, copy-honest; no provider identity |
| Settings | 7.0 | URL-addressable tabs; mobile targets fail |
| Sign In / Auth | 7.0 | Rate-limit countdown is lovely; labels fail contrast |
| Generator | 6.5 | Feature-rich but vertically stacked scroll fatigue |
| Landing / Marketing | 6.5 | Dead CTAs, misused trust logos, light-only sections |
| Dashboard | 6.0 | Two KPI tiles is thin for a "dashboard" |
| Architect | 6.0 | Thinnest surface; feels unfinished vs siblings |
| Docs / API / Legal | 5.5 | Swagger 100% light, inline #333 styles, dup h1s |

---

## Systemic Themes (fix once, fix everywhere)

### T1 — Enforce the token system (P0)
- Codemod `pipeline/*` + `GeneratorUI.tsx`: replace hex literals with existing Tailwind aliases (`brand-primary`, `status-*`, `agent-*`, console tokens already exist in `tokens.css`).
- Add a lint rule (stylelint/no-restricted-syntax or a CI grep) banning `#xxxxxx` in `*.tsx` outside `monaco-themes.ts` and brand SVGs.
- Benefit: brand rethemes become one-file changes; dark-mode drift becomes impossible.

### T2 — Close the dark-mode gaps (P0)
Fix list (verified zero `dark:` variants): `CloudCredentialsSettings`, `GenerationDetailPanel`, `DeploymentPreviewModal`, `InvoiceHistoryTable`, `SocialLogin`, `DiffViewer`, `PaymentMethodsContainer`, `NotificationBell`, `ProjectDropdown`, `SwaggerPage`, `LogViewer`, `StateMachineVisualizer`, `GithubPushDropdown`, `OrgSwitcher`, `UnifiedAgentLog`, `PasswordStrengthMeter`, `SecurePasswordInput`, `ModelConfigItem`, `PlanCard`, `Pagination`, `CompleteSignupPage`, landing `HowItWorksSection` + `TrustLogoGrid`.
- Also fix: `AboutUsPage` has conflicting duplicate classes (`dark:text-slate-50 dark:text-white`); `HumanReviewQueuePage` has `<h2 className="text-white">` — invisible in light mode.
- CI check: flag any `.tsx` with >3 light-only background/text classes and 0 `dark:` variants.

### T3 — Contrast & type-scale repair (P0)
| Problem | Current | Fix | Result |
|---|---|---|---|
| Uppercase labels | `slate-400` on white = 2.56:1 | `slate-500` (4.76) or `slate-600` (7.58) | AA pass |
| Primary button | white on `#f97316` = 2.80:1 | bg `#c2410c` (orange-700) = 5.18:1, or keep orange-500 only for ≥18.7px bold text | AA pass |
| Dark sub-text | `slate-500` on `slate-900` = 3.75:1 | `slate-400` on `#0f172a` = 6.96:1 | AA pass |
| 10px text | Dashboard ×7, Deployments, Analytics | global floor: 12px (`text-xs`); kill `text-[10px]` | legibility |
- The "tiny uppercase bold tracking-wider slate-400 label" pattern is used on nearly every card header — it reads as *noise* more than hierarchy. Reserve uppercase micro-labels for ≤2 per viewport; use 13–14px `slate-600` sentence case elsewhere.

### T4 — Touch-target floor (P0 mobile)
- Global rule: every interactive element < `md` gets `min-h-[44px]` (the Button kit already does this for `sm` — extend to chips, breadcrumbs, switchers, table row actions, pagination, close buttons).
- Specifics: breadcrumb links (15px → 24px+ box with padding), ⌘K trigger (38×30 → 44), Org/Project switchers (34 → 44), severity/status chips (17–26px tall), pricing-card text links ("Try Interactive Demo →" 180×24).

### T5 — Layout richness: embrace CSS Grid (P1)
Live audit found almost **zero grid usage** on app pages (flex stacks everywhere). Modern dashboards earn "rich" through grid composition:
- Dashboard: 4-across KPI row + full-width chart band + 2/3–1/3 split (see per-page notes).
- Generator: split-pane workspace at `lg+` instead of one infinite vertical scroll.
- Drift/Runs: master-detail at `xl` instead of table→modal→table round-trips.
- Use `container queries` on cards so components adapt to their column, not the viewport.

### T6 — Visual identity beyond orange (P1)
The brand is one hue. Rich products build a **supporting cast**: provider colors (AWS orange-amber vs GCP blue vs Azure azure — tokens already define `--color-env-aws/localstack/offline` but pages don't use them for identity), agent-state colors (already tokenized!), severity heat scales. Use them: provider chips, DAG edges, chart series, recipe tags. One accent + a semantic supporting palette = "designed"; one accent alone = "template".

### T7 — Motion is good; extend it deliberately (P2)
`Reveal` staggers, count-up KPIs, chart draw-in, sliding sidebar indicator (`layoutId`) — all tasteful, all reduced-motion aware. Missing: shared-element transitions between list→detail (drift triage, run rows), skeleton shimmer consistency (some pages pulse gray blocks, others spinner), page-transition continuity for the generator's panel stack.

---

## Per-Page Critique

### 1. Landing / Marketing (`LandingPage` + 8 section components) — 6.5/10
**What works:** AnimatedCodeBlock typewriter demo (with proper reduced-motion gate), brand-mesh radial gradients in hero + final CTA, Reveal stagger rhythm, recommended-tier pricing card with scale-105 emphasis, honest "no fake demo" CTA routing.
**What hurts:**
- **Dead CTAs:** "Compare Plans →" and "Try Interactive Demo →" fire a *"Coming soon"* warning toast; FinalCTA's "Schedule Demo →" has `onClick={() => {}}` — a completely dead button; "Talk to Sales" uses a raw `href` (full reload, breaks SPA).
- **TrustLogoGrid misuses the pattern:** it shows cloud-vendor logos (AWS/GCP/Azure/K8s/Docker) where customers should be — vendor logos say "we integrate with", not "trust us". The Kubernetes mark uses Python blue `#306988` (wrong brand), SVG sizes are inconsistent (48×18, 48×24, 48×48), and grayscale-hover on already-multicolor logos looks broken.
- `HowItWorksSection` + `TrustLogoGrid` have **no dark variants** (white bands between dark sections) and use `gray-*` while everything else uses `slate-*`.
- Section monotony: five consecutive `py-20 bg-white border-y` bands — no rhythm, no surprise.
- Hero is centered-generic SaaS; H1 "at the Speed of Thought" is a cliché; no real product screenshot anywhere above the fold.
**Make it modern & rich:**
- Split hero: headline+CTAs left, AnimatedCodeBlock (or a real 20s product video loop) right; move trust strip under it as "Generates for" with correct brand assets.
- Replace dead CTAs: "Compare Plans" → anchor to a real comparison table (the ComparisonSection data already exists — render it as a table); "Try Interactive Demo" → deep-link to `/generator` with a starter prompt pre-filled (the first-run hand-off machinery already exists!); "Schedule Demo" → real Calendly/contact route or delete.
- Add pricing monthly/annual toggle + feature-comparison matrix; add one dark "band" section (e.g., ComparisonSection on slate-950 with orange glow) to break the white run.
- Fix `AboutUsPage` duplicate dark classes; give legal pages a shared template with sticky TOC.

### 2. Sign In / Sign Up / Forgot / Reset (`SignInPage` et al.) — 7.0/10
**What works:** Rate-limit countdown banner (mm:ss), SSO domain modal, social login row, remember-me, focus-visible rings, Reveal entrance, `AuthLayout` brand mesh.
**What hurts:**
- The lock-icon-in-orange-square "logo" is not the BrandMark — brand inconsistency at the most-seen moment.
- Labels: `text-xs font-bold uppercase tracking-wider text-slate-400` = 2.56:1 contrast, fails AA (see T3).
- `SocialLogin` component: 20 light classes, **0 dark variants** — white block in dark mode on the auth page.
- Single narrow `max-w-md` column wastes ≥1280px screens; no product proof beside the form.
- Error banners are `bg-red-50 border-red-200 text-red-600` hardcoded (no dark variants; token `status-failed-*` exists).
**Fixes:** BrandMark in hero slot; labels → `slate-600`; dark-fix SocialLogin + error banners via tokens; split-screen auth at `lg` (form left, mesh + 3 proof points/testimonial right); consider WebAuthn/passkey row above social buttons (2026 baseline); password strength meter already exists — surface it on reset too.

### 3. Dashboard (`DashboardPage`, 908 lines) — 6.0/10
**What works:** This is the most *honest* dashboard I've reviewed in a while: totals computed from full lists (never the 5-row slice), "Needs attention" strip with deep-links whose counts equal landing-page rows, count-up KPI animation with raw-value aria-labels, ghost-row empty state ("Yours will look like this"), mobile card list replacing the table, freshness line + in-progress pulse, billing 404 swallowed as "not set up" (calm, not red).
**What hurts:**
- **Two KPI tiles** (Runs, Deployments) on a 1440px screen — the page reads half-empty. No Drift count tile, no time-to-generate, no sparklines despite `UsageAnalyticsPage` already having chart machinery.
- No chart anywhere on the dashboard — "Dashboard" without a trend line feels 2018.
- Recent Runs card: 5 rows, **no "View all →"** header link; table headers use the failing 2.56:1 label style; truncated mono IDs (`a1b2c3d4...`) are noise without a copy affordance.
- Right rail = three same-weight stacked cards (billing, upsell, deployments) — flat hierarchy; the upsell card's orange-on-orange competes with the attention strip's amber.
- Metadata lines (`Last activity`, `Updated 2 min ago`) are `text-xs slate-400` — contrast fail + easily missed.
- 10px text instances (audit: 7 nodes) — likely the KPI sub-lines.
**Make it rich:**
- KPI row of **4 tiles**: Runs (+7d delta), Deployments (+last), Open drift (→ /drift-inbox), Avg generation time — each with a 14-day sparkline (reuse the analytics polyline component).
- Full-width **"Runs over time"** chart band under the KPIs (the exact chart from Usage Analytics, compressed).
- Card headers get "View all →" links; attention strip becomes collapsible/sticky when count > 0.
- Deployments card: provider-colored status dots + relative time ("2h ago") instead of raw stamps.
- Grid: `lg:grid-cols-12` with chart spanning 12, recent runs 8, rail 4 — instead of today's 2/3–1/3 with two lonely tiles.

### 4. Generator (`GeneratorUI`, 1,522 lines + pipeline family) — 6.5/10
**What works:** Entry-mode pill group (Prompt / Recipes / Architect / Import) with `aria-current` — excellent wayfinding for four build paths; live WS indicator with elapsed timer; reload-continuity (reattaches to live sessions after tab recycle — rare and loved); REST fallback for missed WS frames; success banner with file/provider/model/token/latency chips; AI chat prompt bar for iteration; "Fix with AI" pre-fill carrying stage context.
**What hurts:**
- **Vertical stack fatigue:** banner strips + rail + clarify/review panels + editor (`h-[calc(100vh-240px)]`) + chat bar + unified log + success banner all stack in one scrolling column. On a laptop the editor ends up below the fold the moment a rail appears.
- 106 hardcoded hex literals — the worst token-system offender; `PipelineRail`, `PromptCanvas`, `GeneratingPlaceholder`, `InlineReviewPanel`, `DesignReviewPanel`, `ConversationalClarifyAgent` all do the same (22–69 each).
- **"Deploy Now" navigates to `/deployments`** — a list page. The CTA promises an action and delivers navigation; the create-deployment modal exists but isn't opened with this run pre-selected.
- Centered `h1` + centered pill row + centered banners push the actual prompt input below ~400px of vertical chrome.
- Git-suggestion strip and model-config strip can stack (two banners above the fold on a fresh account).
**Make it modern:**
- **Split-pane workspace at `lg+`:** editor left (60–70%), right column = PipelineRail (vertical) + UnifiedAgentLog + review/clarify panels as an activity feed. This is the Cursor/v0 posture and it kills the scroll stack.
- Tokenize the whole family (T1); the agent-state tokens (`--color-agent-thinking/executing/waiting/done`) already exist — the rail should consume them.
- "Deploy Now" → open the deployment creation modal with this session's artifacts pre-filled; secondary "View in Deployments".
- Merge the two banner strips into one dismissible context bar (model config takes priority; git suggestion demotes to a ⌘K suggestion or settings nudge).
- Sticky compact rail: when scrolled past the rail, pin a 32px phase-progress bar under the top bar.

### 5. Runs Board (`PipelineDashboardPage`) — 7.0/10
**What works:** The four documented honesty rules (sentence-like row labels, rows navigate, client-side filtering because the API 400s on the UI's vocabulary, retry *disabled with an explanation* instead of fake) — this integrity is a UX feature. Status-bucket chips deep-link from the dashboard strip with matching predicates.
**What hurts:**
- Pure table: no distribution overview ("3 awaiting you · 2 running · 1 failed this week") — the eye gets a wall of rows, not a picture.
- Running rows show no inline progress (phase name, elapsed) — the most time-sensitive rows look identical to finished ones.
- 10px/12px text density; status chips measured 22×17px (tap-target fail); filter chips + `<select>` duplicate the same vocabulary in two widgets.
- No bulk actions, no per-row quick menu (approve/stop live only in detail view).
**Fixes:** Summary stat-chip header (clickable = filter); inline progress bar + current-phase label on running rows; merge chip/select into one filter row; row hover reveals quick actions (kebab); 13px minimum row text; relative timestamps ("4m ago") with absolute on hover.

### 6. Pipeline Detail (`PipelineDetailView`, 983 lines) — 7.0/10
**What works:** URL-synced tabs (`?tab=`), honest "No run selected" (never mints a fake session id), defensive guards documented against a real crash history, manual reconnect counter, permission-derived UI, six stage routes (generate/static-analysis/plan-review/apply-review/escalation/sessions) sharing one view.
**What hurts:**
- Monolith: 983 lines with hook-order landmines already documented in comments — the next audit will find more.
- Stage panels are the hex-literal family (`InlineReviewPanel` 69, `DesignReviewPanel` 69, `ConversationalClarifyAgent` 44 hexes).
- Human review approval is a panel among many — for the product's money moment ("approve infra changes"), it deserves PR-review gravity: diff-first, approve/request-changes buttons in a sticky bar.
- `HumanReviewQueuePage` `<h2 className="text-white">` — invisible heading in light mode.
**Fixes:** Split into per-tab components (route-level code splitting also shrinks bundle); tokenize panels; review tab → GitHub-PR-style layout (file tree left, diff center, comment/approve right, sticky approve bar); fix the white h2.

### 7. Deployments (`DeploymentsPage`, 625 lines) — 7.0/10
**What works:** Permission-gated actions from the abilities endpoint ("the UI merely obeys"), filter chips mirroring select copy verbatim, ID truncation at 16 chars with copy that *fails loudly* off-HTTPS instead of pretending, in-page teardown confirm (native `confirm()` gone), dual-density empty state, single house `<h1>` across every branch (U1.10 discipline).
**What hurts:**
- No provider/environment visual identity: AWS vs LocalStack vs offline are tokens waiting to be used (`--color-env-*` exist); rows are text-only.
- Deployment history is a flat list — no per-deployment timeline (planned → applied → verified → drifted).
- Create-deployment is a modal containing a `md:grid-cols-3` form — cramped for region/provider/generation selection; slide-over would breathe.
- Audit found 10px-bold sample text on this page; table relies on `overflow-x-auto` on phones (acceptable but the mobile card pattern from Dashboard should be reused).
**Fixes:** Provider-colored leading chip per row (AWS amber, GCP blue, LocalStack teal — tokens exist); status timeline mini-component per row expand; slide-over create flow; reuse Dashboard's mobile card list; "View logs" → inline expandable log drawer instead of navigation.

### 8. Drift Inbox (`DriftInboxPage`, 925 lines) — 7.5/10
**What works:** Server-side filters with debounced address search, severity ranking mirroring backend vocab, snooze presets bounded by server rules, triage statuses with 409-conflict handling ("somebody else settled it while you looked" — beautiful honesty), `?event=<id>` deep link from the notification bell, sandbox-name field labelled honestly (not "project").
**What hurts:**
- Table-first triage: each event costs a navigation to see the diff, then back. Triage velocity dies here.
- Severity chips measured 67×26 / 53×26 (below 44 target); no severity *heat* visualization (a sparkline or bar of open-vs-resolved by severity would make the inbox feel alive).
- One `grid-cols-2` region feels cramped at 925 lines of density.
**Fixes:** Master-detail at `xl`: event list left (severity dot, address, age, status), diff viewer + triage actions right — keyboard j/k navigation, "next unresolved" auto-advance after triage (the fastest inbox in any mail client works this way); severity heat strip in header; bulk "snooze all low" action.

### 9. Settings (`SettingsPage` + 12 tab panels) — 7.0/10
**What works:** Tabs ARE the URL (`/settings/<tab>`, legacy `?tab=`/hash resolution, unknown-tab bounce with `replace`), one nav source shared by sidebar + mobile strip, tab bodies reused whole from retired pages (no double h1s — suppression logic documented), permission notice single-sourced in EditableProjectInfo.
**What hurts:**
- `md:grid-cols-[224px_1fr]`: at 768–1024px the fixed 224px rail + content squeezes forms; tablet audit showed the desktop sidebar eating 31% of an 820px viewport *before* settings even loads.
- **19 of 27 tap targets under 44px on mobile** — worst page in the product (tab strip items 15px tall, row actions, toggles).
- `CloudCredentialsSettings` (27 light classes, 0 dark) and `DangerZonePanel` sit in the same visual language as dark-fixed panels — credentials page glares white in dark mode.
- Tab strip is a horizontal list with no overflow affordance on phones (scroll shadows/chevrons missing).
- No settings search — ⌘K exists globally but doesn't index settings actions.
**Fixes:** Below `lg`, tabs become a sticky top segmented control with scroll-snap; 44px floors on every row/toggle/chip (T4); dark-fix credentials + CM panels; index settings entries into CommandPalette ("type 'webhook' → jump to Integrations"); DangerZone gets a typed-confirmation pattern (type project name to enable destroy — industry standard for destructive zones).

### 10. Usage Analytics (`UsageAnalyticsPage`, 659 lines) — 7.5/10
**What works:** Hand-rolled SVG charts with pathLength-normalized draw-in animation (reduced-motion resolved instantly), rolling default bounds (never a hardcoded month), value bubbles clamped inside the plot for 1-point series, per-panel empty notes, honest "Usage analytics unavailable" error state, cost summary + forecast panels, KPI row `sm:grid-cols-3`.
**What hurts:**
- Chart palette doesn't visibly use the brand/status token cast — series likely monochrome-ish; provider distribution chart should carry provider colors (T6).
- No period control surfaced as a segmented option (7d/30d/90d/custom) — bounds are "rolling default" but users can't *choose*.
- No export (CSV/PNG) — analytics pages live or die by export.
- KPIs don't drill: clicking "Generations: 42" should land on /pipelines filtered to the period.
- 10px-bold sample text detected in audit.
**Fixes:** Segmented period control; token-driven series palette + legend; export button per chart card; KPI→filtered-route drill-downs; hover crosshair with synchronized values across charts (cheap with the existing SVG machinery).

### 11. Recipe Gallery (`RecipeGalleryPage`, 677 lines) — 7.5/10
**What works:** Category facet chips styled consistently with deployments filters, responsive 1/2/3 card grid, rating rendered as display-only spans inside a clickable card (correct a11y — nested buttons avoided), submit-for-review modal with validation placeholders, moderation Approve flow, instantiate hand-off to generator.
**What hurts:**
- Cards are text-only: a recipe IS an infrastructure shape — a generated diagram thumbnail (the DesignReviewPanel's diagram machinery exists!) would make this gallery *sell itself*.
- Whole-card-as-button makes hover/focus affordance ambiguous (no elevation/lift cue noted); rating stars are small.
- Search + category facets + tabs (browse/submit/moderate) — three filtering metaphors on one page; moderate risk of "where am I?" confusion.
- No curated/featured row — a marketplace with no spotlight feels like a database dump.
**Fixes:** Diagram thumbnails per card (cached artifact renders); hover lift + clear "Instantiate →" cue on card footer; featured row (top-rated 3) above the grid; provider/tag color coding consistent with T6; keep tabs but move moderation behind a role-gated icon button.

### 12. Architect (`ArchitectPage`, 130 lines) — 6.0/10
**What works:** Priced design proposals compared *before* anything reaches the Generator (F3.5 gating is good product thinking); project selector with honest lookup; sessions persisted backend-side.
**What hurts:**
- At 130 lines it's the thinnest surface — reads unfinished next to its 600–1300-line siblings.
- Its `<h1>` is `text-xl font-black` — smaller and heavier than the house PageHeader (`text-2xl/3xl font-bold`); inconsistent title rhythm.
- Proposal comparison presumably text/price-based; architecture decisions are *visual* — no diagram side-by-side.
- No cost-delta highlighting between proposals (the priced-comparison promise needs a "this saves $X/mo vs option B" moment).
**Fixes:** Diagram-first compare cards (render each proposal's architecture, price under it); delta badges vs cheapest/best; "Send to Generator" pre-fills the prompt with the selected design (hand-off machinery exists); adopt house PageHeader; empty state should show a sample proposal, not a bare prompt.

### 13. Import Wizard (`ImportWizardPage`, 1,338 lines) — 7.5/10
**What works:** Five-step rail (Connect → Discover → Generate → Review → Adopt) with Check marks on finished steps and inert future steps; per-step error panels that "always offer a way forward"; best-effort persistence so a lost selection write never strands the journey; async `review_ready` hand-off straight to the diff; residual-diff review step.
**What hurts:**
- Step bodies use `sm:grid-cols-2` density without a sticky rail on desktop — long forms scroll away from their step context.
- No time estimates per step ("Discover ~30s") — wizard anxiety is real when steps poll the backend.
- Adopt step ends… quietly? Brownfield adoption is a *win moment*; it deserves a success celebration + next-actions (open in workspace, deploy, connect git).
- Discovery results (inventoried resources) presumably tabular — resource-type icons/colors would make a scary scan feel managed.
**Fixes:** Sticky step rail at `lg` (progress always visible); per-step ETA + indeterminate progress during polls; adoption-success celebratory state with confetti-free brand moment (check-mark draw-in + next steps); resource-type iconography in discovery table.

### 14. Docs / API Reference / Legal / Misc — 5.5/10
**What works:** `DocsPage` is genuinely dark-mode complete (89 `dark:` variants) with a card grid; legal pages share a template; Swagger embeds real OpenAPI.
**What hurts:**
- `SwaggerPage`: **0 dark variants** — the API reference is a white island; API docs are read by developers, many of whom live in dark mode. This is the most ironic gap in the product.
- `ContactUsPage`: inline `style={{color:'#333'}}` + 3 dark variants total; form fields unthemed.
- `PrivacyPolicyPage`: 7 dark variants — weak; long legal text without a sticky TOC is unreadable past §3.
- `AboutUsPage`: conflicting duplicate classes (`dark:text-slate-50 dark:text-white` — one wins arbitrarily).
- `AuditLogPage`: **two `<h1>` elements** on one page (heading-hierarchy violation); `md:grid-cols-4` stat row is fine.
- `TeamManagementPage`, `HumanReviewQueuePage`: no grids; review queue's white h2 bug (see §6).
**Fixes:** Theme the Swagger iframe (swagger-ui theme + dark wrapper) or replace with a branded Stoplight/Redoc-style render; shared `LegalLayout` (sticky TOC, last-updated stamp, print stylesheet); one h1 per page; contact form themed via house Input component.

### 15. Global Shell — Sidebar / TopBar / MobileNav / Footer — 8.0/10
**What works:** The best surface in the product. Collapsible sidebar with a sliding `layoutId` indicator (scoped per-instance via `useId` — a detail most teams miss); flat 6-item IA with retired surfaces surviving as redirects; ⌘K CommandPalette mounted once globally with a *visible* trigger button; org-before-project switcher ordering (tenant-first reasoning documented); mobile drawer + bottom nav with safe-area insets and 44px targets; ModelHealthPill that hides when healthy; profile menu absorbing Docs/API/theme/sign-out.
**What hurts:**
- `OrgSwitcher` (13 light classes), `ProjectDropdown` (16), `NotificationBell` (18) — **all zero dark variants**: the top bar's centerpiece switcher group renders as a white pill cluster in dark mode (confirmed in live audit).
- Switcher buttons measure 34px tall (T4 fail); ⌘K trigger 38×30.
- Breadcrumb "Home" link: 49×15px.
- Docs/API Reference live only in the profile dropdown — discoverability risk for a product whose docs are a feature.
- TopBar carries `shadow-sm` permanently; sidebar collapse state persists in localStorage (good) but has no keyboard shortcut.
**Fixes:** Dark-fix the three chrome widgets (biggest single visual win — they're *always* on screen); 44px switchers; breadcrumb link boxes ≥24px; add Docs to ⌘K results (it probably already is — verify) and consider a sidebar footer "?" slot; optional `[` shortcut for sidebar collapse.

---

## Prioritized Roadmap

**P0 — Trust & access (1–2 sprints)**
1. Contrast repair: labels slate-400→slate-600, primary button → orange-700 bg (5.18:1), kill 10px text (T3 table).
2. Dark-mode completion wave 1: top-bar trio (OrgSwitcher, ProjectDropdown, NotificationBell), SocialLogin, error banners, landing HowItWorks/TrustLogoGrid.
3. Touch-target floor 44px below `md` on chips/breadcrumbs/switchers/table actions (T4).
4. Landing: remove or wire the three dead CTAs; fix Kubernetes logo color; AboutUs duplicate-class bug; HumanReviewQueue white h2.
5. Token enforcement codemod for `pipeline/*` + GeneratorUI (T1) — do this before any visual redesign so the redesign lands on one system.

**P1 — Richness (2–4 sprints)**
6. Dashboard v2: 4 KPI tiles + sparklines + full-width runs chart + View-all links (grid 12-col).
7. Generator split-pane workspace at lg+; Deploy Now → pre-filled modal; sticky mini-rail.
8. Drift master-detail triage with keyboard nav; Runs board summary chips + inline progress.
9. Recipe gallery diagram thumbnails + featured row; Architect diagram-compare + PageHeader adoption.
10. Dark-mode wave 2: credentials, billing, DiffViewer, Swagger theme, legal TOC layout.

**P2 — Delight (ongoing)**
11. Shared-element list→detail transitions; provider color language everywhere (T6); settings search in ⌘K; typed-confirmation DangerZone; wizard celebration moments; chart crosshair sync.

---

## What NOT to change
- The honesty philosophy (no fabricated numbers, disabled-not-fake buttons, calm 404s) — it's a genuine differentiator; keep it sacred.
- Reduced-motion discipline and `MotionConfig` policy.
- The flat 6-item sidebar IA and URL-addressable settings tabs.
- EmptyState dual-density component, count-up KPIs, ghost-row empty states.
- MobileNav's safe-area + 44px implementation (extend the pattern, don't rebuild it).

*Report generated from source audit of `iacgenie-platform@main` (frontend, Dec 15 2026 build) + live DOM probes. Screenshots embedded in the HTML edition.*