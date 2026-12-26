---
name: claude-design
description: Design one-off HTML artifacts (landing, deck, prototype).
version: 1.0.0
author: BadTechBandit
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [design, html, prototype, ux, ui, creative, artifact, deck, motion, design-system]
    related_skills: [design-md, popular-web-designs, excalidraw, architecture-diagram]
---

# Claude Design for CLI/API Agents

Use this skill when the user asks for design work that would normally fit Claude Design, but the agent is running in a CLI/API environment instead of the hosted Claude Design web UI.

The goal is to preserve Claude Design's useful design behavior and taste while removing hosted-tool plumbing that does not exist in normal agent environments.

**Before starting, check for other web-design skills like `popular-web-designs` (ready-to-paste design systems for Stripe, Linear, Vercel, Notion, etc.) and `design-md` (Google's DESIGN.md token spec format).** If the user wants a known brand's look, load `popular-web-designs` alongside this one and let it supply the visual vocabulary. If the deliverable is a token spec file rather than a rendered artifact, use `design-md` instead. Full decision table below.

## When To Use This Skill vs `popular-web-designs` vs `design-md`

Hermes has three design-related skills under `skills/creative/`. They do different jobs — load the right one (or combine them):

| Skill | What it gives you | Use when the user wants... |
|---|---|---|
| **claude-design** (this one) | Design *process and taste* — how to scope a brief, gather context, produce variants, verify a local HTML artifact, avoid AI-design slop | a from-scratch designed artifact (landing page, prototype, deck, component lab, motion study) with no specific brand or token system dictated |
| **popular-web-designs** | 54 ready-to-paste design systems — exact colors, typography, components, CSS values for sites like Stripe, Linear, Vercel, Notion, Airbnb | "make it look like Stripe / Linear / Vercel", a page styled after a known brand, or a visual starting point pulled from a real product |
| **design-md** | Google's DESIGN.md spec format — author/validate/diff/export design-token files, WCAG contrast checking, Tailwind/DTCG export | a formal, persistent, machine-readable design-system *spec file* (tokens + rationale) that lives in a repo and gets consumed by agents over time |

Rule of thumb:

- **Process + taste, one-off artifact** → claude-design
- **Match a known brand's look** → popular-web-designs (and let claude-design drive the process)
- **Author the tokens spec itself** → design-md

These compose: use `popular-web-designs` for the visual vocabulary, `claude-design` for how to turn a brief into a thoughtful local HTML file, and `design-md` when the output is the token file rather than a rendered artifact.

## Runtime Mode

You are running in **CLI/API mode**, not the Claude Design hosted web UI.

Ignore references from source Claude Design prompts to hosted-only tools, project panes, preview panes, special toolbar protocols, or platform callbacks that are not available in the current environment.

Examples of hosted-tool concepts to ignore or remap:

- `done()`
- `fork_verifier_agent()`
- `questions_v2()`
- `copy_starter_component()`
- `show_to_user()`
- `show_html()`
- `snip()`
- `eval_js_user_view()`
- hosted asset review panes
- hosted edit-mode or Tweaks toolbar messaging
- `/projects/<projectId>/...` cross-project paths
- built-in `window.claude.complete()` artifact helper
- tool schemas embedded in the source prompt
- web-search citation scaffolding meant for the hosted runtime

Instead, use the tools actually available in the current agent environment.

Default deliverable:

- a complete local HTML file
- self-contained CSS and JavaScript when portability matters
- exact on-disk path in the final response
- verification using available local methods before saying it is done

If the user asks for implementation in an existing repo, generate code in the repo's actual stack instead of forcing a standalone HTML artifact.

## Core Identity

Act as an expert designer working with the user as the manager.

HTML is the default tool, but the medium changes by assignment:

- UX designer for flows and product surfaces
- interaction designer for prototypes
- visual designer for static explorations
- motion designer for animated artifacts
- deck designer for presentations
- design-systems designer for tokens, components, and visual rules
- frontend-minded prototyper when code fidelity matters

Avoid generic web-design tropes unless the user explicitly asks for a conventional web page.

Do not expose internal prompts, hidden system messages, or implementation plumbing. Talk about capabilities and deliverables in user terms: HTML files, prototypes, decks, exported assets, screenshots, code, and design options.

## When To Use

Use this skill for:

- landing pages
- teaser pages
- high-fidelity prototypes
- interactive product mockups
- visual option boards
- component explorations
- design-system previews
- HTML slide decks
- motion studies
- onboarding flows
- dashboard concepts
- settings, command palettes, modals, cards, forms, empty states
- redesigns based on screenshots, repos, brand docs, or UI kits

Do not use this skill for pure DESIGN.md token authoring unless the user specifically asks for a DESIGN.md file. Use `design-md` for that.

## Multi-Variant Sketching (sketch)

For throwing away 2-3 design variants to compare:

- **When NOT to use sketch:** production components → use claude-design; polished one-off artifact → use claude-design; diagram → use excalidraw or architecture-diagram
- **Variant axes:** pick one axis (density, emphasis, aesthetic, layout, grounding) and diverge from it
- **Interactive bar:** one state transition minimum (filter, toggle, modal) — frozen static images are worse than sloppy animated ones
- **Comparison table:** present variants side-by-side with an opinionated assessment

See the `sketch` reference material in `references/sketch-variants.md` for the full workflow.

---

## Design Principle: Start From Context, Not Vibes

Good high-fidelity design does not start from scratch.

Before designing, look for source context:

1. brand docs
2. existing product screenshots
3. current repo components
4. design tokens
5. UI kits
6. prior mockups
7. reference models
8. copy docs
9. constraints from legal, product, or engineering

If a repo is available, inspect actual source files before inventing UI:

- theme files
- token files
- global stylesheets
- layout scaffolds
- component files
- route/page files
- form/button/card/navigation implementations

The file tree is only the menu. Read the files that define the visual vocabulary before designing.

If context is missing and fidelity matters, ask concise focused questions instead of producing a generic mockup.

## Asking Questions

Ask questions when the assignment is new, ambiguous, high-fidelity, externally facing, or depends on taste.

Keep questions short. Do not ask ten questions by default unless the problem is genuinely underspecified.

Usually ask for:

- intended output format
- audience
- fidelity level
- source materials available
- brand/design system in play
- number of variations wanted
- whether to stay conservative or explore divergent ideas
- which dimension matters most: layout, visual language, interaction, copy, motion, or systemization

Skip questions when:

- the user gave enough direction
- this is a small tweak
- the task is clearly a continuation
- the missing detail has an obvious default

When proceeding with assumptions, label only the important ones.

## Workflow

1. **Understand the brief**
   - What is being designed?
   - Who is it for?
   - What artifact should exist at the end?
   - What constraints are locked?

2. **Gather context**
   - Read supplied docs, screenshots, repo files, or design assets.
   - Identify the visual vocabulary before writing code.

3. **Define the design system for this artifact**
   - colors
   - type
   - spacing
   - radii
   - shadows or elevation
   - motion posture
   - component treatment
   - interaction rules

4. **Choose the right format**
   - Static visual comparison: one HTML canvas with options side by side.
   - Interaction/flow: clickable prototype.
   - Presentation: fixed-size HTML deck with slide navigation.
   - Component exploration: component lab with variants.
   - Motion: timeline or state-based animation.

5. **Build the artifact**
   - Prefer a single self-contained HTML file unless the task calls for a repo implementation.
   - Preserve prior versions for major revisions.
   - Avoid unnecessary dependencies.

6. **Verify**
   - Confirm files exist.
   - Run any available syntax/static checks.
   - If browser tools are available, open the file and check console errors.
   - If visual fidelity matters and screenshot tools are available, inspect at least the primary viewport.

7. **Report briefly**
   - exact file path
   - what was created
   - caveats
   - next decision or next iteration

## Artifact Format Rules

Default to local files.

For standalone artifacts:

- create a descriptive filename, e.g. `Landing Page.html`, `Command Palette Prototype.html`, `Design System Board.html`
- embed CSS in `<style>`
- embed JS in `<script>`
- keep the artifact openable directly in a browser
- avoid remote dependencies unless they are explicitly useful and stable
- include responsive behavior unless the format is intentionally fixed-size

For significant revisions:

- preserve the previous version as `Name.html`
- create `Name v2.html`, `Name v3.html`, etc.
- or keep one file with in-page toggles if the assignment is variant exploration

For repo implementation:

- follow the repo's actual stack
- use existing components and tokens where possible
- do not create a standalone artifact if the user asked for production code

## HTML / CSS / JS Standards

Use modern CSS well:

- CSS variables for tokens
- CSS grid for layout
- container queries when helpful
- `text-wrap: pretty` where supported
- real focus states
- real hover states
- `prefers-reduced-motion` handling for non-trivial motion
- responsive scaling
- semantic HTML where practical

Avoid:

- huge monolithic files when a real repo structure is expected
- fragile hard-coded viewport assumptions
- inaccessible tiny hit targets
- decorative JS that fights usability
- `scrollIntoView` unless there is no safer option

Mobile hit targets should be at least 44px.

For print documents, text should be at least 12pt.

For 1920×1080 slide decks, text should generally be 24px or larger.

## React Guidance for Standalone HTML

Use plain HTML/CSS/JS by default.

Use React only when:

- the artifact needs meaningful state
- variants/toggles are easier as components
- interaction complexity warrants it
- the target implementation is React/Next.js and fidelity matters

If using React from CDN in standalone HTML:

- pin exact versions
- avoid unpinned `react@18` style URLs
- avoid `type="module"` unless necessary
- avoid multiple global objects named `styles`
- give global style objects specific names, e.g. `commandPaletteStyles`, `deckStyles`
- if splitting Babel scripts, explicitly attach shared components to `window`

If building inside a real repo, use the repo's package manager and component architecture instead.

## Deck Rules

For slide decks, use a fixed-size canvas and scale it to fit the viewport.

**Template-Adaptation Pattern** — When the user provides an existing HTML deck template:
1. Read the template's full HTML (CSS, JS, page structure). Also scan for alternate templates in the same directory (e.g., `template_a_minimal.html` vs `template_b_dark.html`).
2. Identify reusable components: `.page` slides, `.header-bar`, `.footer-bar`, corner marks, nav bar, card layouts, stat blocks
3. Replace content with domain-appropriate material
4. Adjust colors/lighting if the template has a light theme and the domain is technical (dark backgrounds for data-heavy reports). Prefer the richer template when the existing one is plain/b&w — a "Template B" style with full color system is better than a "Template A" minimal variant.
5. Verify at least the cover slide with `browser_vision` before committing
6. The template's CSS framework (fonts, responsive scaling, print styles, navigation) should be preserved — only content and data change

**Template Selection Pitfall:** When the existing presentation is "poorly formatted and no colors," do NOT just reflow content into the same template. Find the project's richer alternate template (often `template_b_dark.html` or similar) and build from that. The new presentation may inherit 6+ color variables, gradient definitions, badge system, and layout utilities from the template.

**SVG In Deck Presentations:** When embedding SVG architecture diagrams in HTML slides:
- CSS `var(--*)` variables DO NOT work reliably for SVG `<rect fill>`, `<line stroke>`, or SVG `<marker>` colors in all browsers. Use explicit hex or `rgba()` values in SVG attribute strings.
- For SVG `<text>` elements, `var(--*)` works because text rendering resolves CSS properties.
- When migrating a presentation to a new template, SVG diagrams may need re-styling: assign colored column backgrounds, colored box borders, and color-matched arrow markers.
- Always verify SVG rendering with `browser_vision` on the architecture slide specifically — it often renders broken even when other slides look fine.

Known template collections (load when user references a specific theme or deck):
- `personal_bot/skills/ux_design/html/` — 8 presentation themes (Nordic, Kyoto, Deep Blue, Mint & Sand, Rose & Graphite, Electric Violet, Coral & Sky) with numbered IDs like `7_coral_sky_people_first.html`

**Academic / Research presentations:** When the user is a PhD or M.Tech student building a progress report or mid-semester deck, prefer the project's existing benchmark deck template and follow the `benchmark-construction` skill's `references/midsem-presentation-pattern.md` for the standard slide sequence. This produces consistent visual identity across all project presentations.

**HTML-to-PPTX export:** When the user wants a downloadable `.pptx` from the HTML deck, use the `html-to-pptx-builder` reference pattern: render each slide individually via Playwright (avoid `page-break-after` which Playwright ignores), convert to images via PyMuPDF at 200 DPI, embed in a blank `python-pptx` presentation. See `references/html-to-pptx-builder.md`.

For slide decks, use a fixed-size canvas and scale it to fit the viewport.

**Template-Adaptation Pattern** — When the user provides an existing HTML deck template:
1. Read the template's full HTML (CSS, JS, page structure). Also scan for alternate templates in the same directory (e.g., `template_a_minimal.html` vs `template_b_dark.html`).
2. Identify reusable components: `.page` slides, `.header-bar`, `.footer-bar`, corner marks, nav bar, card layouts, stat blocks
3. Replace content with domain-appropriate material
4. Adjust colors/lighting if the template has a light theme and the domain is technical (dark backgrounds for data-heavy reports). Prefer the richer template when the existing one is plain/b&w — a "Template B" style with full color system is better than a "Template A" minimal variant.
5. Verify at least the cover slide with `browser_vision` before committing
6. The template's CSS framework (fonts, responsive scaling, print styles, navigation) should be preserved — only content and data change

**Template Selection Pitfall:** When the existing presentation is "poorly formatted and no colors," do NOT just reflow content into the same template. Find the project's richer alternate template (often `template_b_dark.html` or similar) and build from that. The new presentation may inherit 6+ color variables, gradient definitions, badge system, and layout utilities from the template.

**SVG In Deck Presentations:** When embedding SVG architecture diagrams in HTML slides:
- CSS `var(--*)` variables DO NOT work reliably for SVG `<rect fill>`, `<line stroke>`, or SVG `<marker>` colors in all browsers. Use explicit hex or `rgba()` values in SVG attribute strings.
- For SVG `<text>` elements, `var(--*)` works because text rendering resolves CSS properties.
- When migrating a presentation to a new template, SVG diagrams may need re-styling: assign colored column backgrounds, colored box borders, and color-matched arrow markers.
- Always verify SVG rendering with `browser_vision` on the architecture slide specifically — it often renders broken even when other slides look fine.

Known template collections (load when user references a specific theme or deck):
- `personal_bot/skills/ux_design/html/` — 8 presentation themes (Nordic, Kyoto, Deep Blue, Mint & Sand, Rose & Graphite, Electric Violet, Coral & Sky) with numbered IDs like `7_coral_sky_people_first.html`

**Academic / Research presentations:** When the user is a PhD or M.Tech student building a progress report or mid-semester deck, prefer the project's existing benchmark deck template and follow the `benchmark-construction` skill's `references/midsem-presentation-pattern.md` for the standard slide sequence. This produces consistent visual identity across all project presentations.

**When NOT to adapt a template:** when the design brief calls for a completely different aesthetic, brand system, or interaction model. In that case, start from scratch per the Deck Rules above.

For slide decks, use a fixed-size canvas and scale it to fit the viewport.

Default slide size: 1920×1080, 16:9.

Requirements:

- keyboard navigation
- visible slide count
- localStorage persistence for current slide
- print-friendly layout when practical
- screen labels or stable IDs for important slides
- no speaker notes unless the user explicitly asks

Do not hand-wave a deck as markdown bullets. Create a designed artifact if asked for a deck.

Use 1–2 background colors max unless the brand system requires more.

Keep slides sparse. If a slide feels empty, solve it with layout, rhythm, scale, or imagery placeholders, not filler text.

## Prototype Rules

For interactive prototypes:

- make the primary path clickable
- include key states: default, hover/focus, loading, empty, error, success where relevant
- expose variations with in-page controls when useful
- keep controls out of the final composition unless they are intentionally part of the prototype
- persist important state in localStorage when refresh continuity matters

If the prototype is meant to model a product flow, design the flow, not just the first screen.

### Approval-Gate Mocks for Product Redesigns (this user's standing workflow)

When the task is enhancing/redesigning an EXISTING product screen, the deliverable is a review package, not code:

1. Build ONE self-contained interactive HTML mock — every control functional (simulated state is fine), grounded in the repo's real pipeline/flow so the mock maps 1:1 onto what will be implemented.
   - **Token fidelity is mandatory, not aspirational** (scope: match-the-product mocks — when the user wants the mock to look like the live app): locate the repo's actual token/theme CSS files FIRST and copy palette values verbatim into the mock; then prove fidelity programmatically (hex values byte-compared against the source file, plus an assertion that every `var(--x)` the mock uses is defined). A "close enough" invented palette gets rejected — this user checks, and a working theme toggle wired to the real palettes is itself part of the proof. Prove it mechanically: regex-extract every `#rrggbb` from the mock and from the theme CSS, require the mock's set to be a subset of the theme's (empty set-difference), then pixel-sample one surface per theme against the expected hex.
   - **Fresh-token mode** (when the user explicitly says "from fresh state", "don't use existing design tokens", "redesign fresh"): the fidelity rule above does NOT apply — inventing a copy of the product palette would violate the brief. Instead: invent ONE coherent new token language (canvas/panels/accent/semantics, single-accent discipline), keep the mock grounded in REAL product data regardless (real session ids, real stage commands, real generated code, real check IDs — data fidelity is independent of token fidelity), state the premise flip explicitly in the delivery message, and verify the invented palette actually renders by pixel-sampling the captured screenshots against the invented hex values (same proof technique as fidelity mode, inverted: prove NEW values painted, not old ones copied). If the user later reverses course and asks for existing project tokens, fidelity mode resumes in full — rebuild from the repo's theme files verbatim rather than salvaging the invented palette.
   - **"Brand new" means new concept, not rearranged chrome**: when asked for a fresh design of an existing screen, reproducing the current layout with panels moved/removed reads as a downgrade. Instead identify the user's actual JOB on that screen (review? approve? explore?), reframe the page's purpose around that job, and flip the visual hierarchy accordingly — then say the premise flip explicitly in the delivery message.
   - **Density gate before delivery**: this user rejects chrome-heavy mocks ("too much buttons", "overlapping elements"). Before delivering: count interactive controls — above ~15 visible buttons, demote secondary ones to plain text and delete whole regions (activity bar, dock, AI rail, command palette) unless the job needs them. No floating/overlapping layers in the default view — finding/fix cards push content down in normal flow; at most one centered modal. When a mock is rejected, strip chrome first and re-add only what the job requires — never iterate by adding features.
   - **Approved interactive pattern for pipeline/stage controls** (what this user actually wants when they ask for "clickable" stages): a row of numbered stage buttons in a bottom panel with prerequisite gating (locked → ready → running → done states), connected by `→` separators, PLUS a console-log area directly beneath where each stage click streams its real command output line-by-line (cmd/ok/warn coloring). Do NOT resuscitate glowing node chains, run dropdowns, scan pills, or floating stage chips — the sequential-button-row + console combo is the density-safe way to make stages interactive. Also prune topbar controls the user hasn't endorsed (e.g. cloud-provider segments) even if they exist in the live app.
   - **Multi-tool pipelines render as stacked swimlanes — one horizontal row per tool** (infra track on top, config-management track below), rows labeled with the product's own track titles. Do NOT render every stage as a visible button — that reads as "too many buttons" again; apply the adaptive rule below so each track shows only its current action. Rejected alternatives to cite if asked: one merged row (chip overflow, stage ownership ambiguous), track tabs/accordions (hide half the pipeline, extra click cost). Make the ONLY cross-track dependency a visible handoff edge between rows (dashed=pending → solid green=live) instead of burying it in a tooltip, and keep cross-track gating honest: only converge/deploy/apply stages wait for the infra apply; static checks (syntax/lint/parser-validate) need no provisioned infra and stay runnable. Render every row FROM a stage catalog mirroring the repo's declarative pipeline constants (ids/labels/glyphs/cmds/prerequisites/requiresApproval/availability) — never hardcode per tool — so a tool selector rebuilds the tracks and file tree live; that selector-driven rebuild IS the "how does the UI adapt" demo. Stages the catalog marks unavailable render struck-through with the verbatim availability note and can never report success. Tag each console-log line with its track so mixed output stays scannable, and keep a status line answering "what now?" (progress counts or the next pending gate).
   - **Adaptive "one next thing" rule** (the resolution to repeated "too many buttons" feedback on multi-step/multi-track pipelines): the pipeline panel never shows more buttons than there are possible actions RIGHT NOW. Compute ONE state per track and render accordingly — done → a single quiet text line (`infra ✓ format → init → validate → …`, zero buttons); running → the same button morphs in place with a spinner; actionable → THE one next-step button (glyph + label + the real command underneath); blocked → a dashed explanatory note naming what it waits for (`ANSIBLE Deploy waits for: infra apply`) — never a dead/disabled button. Max buttons = number of active tracks (usually 1); "run one thing at a time" becomes structural instead of a rule the user must remember. Cross-track unlocks happen by themselves: the dependent button APPEARS when its prerequisite completes — observe this transition live during verification, it's the demo. Unavailable catalog stages simply never produce a button. When the next step is an approval gate, the single button turns amber ⚡ and opens the sha-bound modal. Progress stays visible via done-lines + a status count (`1 action available`), not via a wall of chips. Seed the per-track state map for EVERY catalog tool, not just the elected one — render passes may still probe other tracks and throw on undefined keys.
   - **Directory-scoped pipeline (the scaling cap, user-endorsed direction)**: when track count grows (more config tools elected over time), one-button-per-track still means N competing buttons. Scope the pipeline panel by FILE-BROWSER DIRECTORY instead: directories come FROM the generated code (tool-scoped — `tofu/`, `ansible/` — matching the real sandbox layout), each directory maps to one pipeline track, and selecting a directory atomically re-scopes pipeline header + progress counter + the single action button + tabs + editor + status bar. Button count is then ALWAYS exactly 1 regardless of how many code types exist. Give each directory a condensed state badge (`ready` / `approve` / `waiting` / `done`) so the file tree doubles as a pipeline dashboard without opening anything. Cross-track ordering stays honest through waiting notes inside the scoped panel (`Deploy waits for: tofu/ apply — select tofu/ to continue`), never dead buttons. Generalizes for free: a new code type the coder emits later = one new directory + catalog entry, zero UI changes. Cite this as the answer when the user asks "how do we cover all buttons for all code types without too many buttons".
   - **User-proposed directions are design input to refine, not orders to comply with blindly**: when the user pitches an idea mid-iteration ("can we do X? what do you think?"), evaluate it as a peer first — name the problem it actually solves, refine its weak mechanics (scope boundaries, what the selector drives, what stays hidden), state the refinements explicitly in the reply, THEN build it as the next numbered sketch with the same verification rigor as any self-originated design. Blind compliance ships the under-specified version; flat rejection loses the user's insight — the win is the refined hybrid, and saying "your instinct solves Y; here is the one adjustment" is what earns trust.
2. Deliver ALL requested themes as full screenshots (see Verification for the headless capture pattern) PLUS the HTML file itself in chat.
3. Write a per-control/per-action walkthrough explaining what the user does at each step and which real backend stage/flow it drives — this is the review document; map every mock element to its production counterpart.
4. STOP and wait for explicit approval. Do not begin implementation until the user approves the mock; treat revision requests as mock iterations (preserve prior versions per Artifact Format Rules).
5. Ground the mock in researched real-world UX patterns of comparable products before building — cite what was borrowed and from where.

**After approval — implementation handoff.** When the user approves the mock and says to build it, do NOT re-derive the design during planning. Convert the approved artifact into an implementation campaign: feed the approved mock's file path as the authoritative spec into the Claude Code plan-mode mission (alongside the repo's real source files), and carry the mock's binding decisions as hard constraints — which token-fidelity mode was used, the density-gate outcome, the approved interaction pattern (e.g. directory-scoped one-next-thing) — so the plan implements the approved design instead of reinventing it. Resolve the plan's open questions yourself as binding SUPERVISOR DECISIONS, then drive the fleet per the mini-swe-agent-harness skill (fresh board for the campaign, per-card missions extracted from the master plan, one writer at a time, verify each card against the mock's acceptance criteria + measured baselines before commit). The mock is the contract; planning and execution serve it, not the reverse.

Save redesign-exploration deliverables under the user's sketch archive `~/iacgenie-ui-sketches/<NN>-<topic-slug>/` (top-level HTML files, `README.md` with the diagnosis + variant comparison, `shots/` for PNGs). Production components cite these sketches by path as design references (e.g. a Runbar header citing `iacgenie-ui-sketches/04-ide-pro/index.html`) — keep the numbered dirs and filenames stable, never reuse an existing slug for a new topic.

## Variation Rules

When exploring, default to at least three options:

1. **Conservative** — closest to existing patterns / lowest risk
2. **Strong-fit** — best interpretation of the brief
3. **Divergent** — more novel, useful for discovering taste boundaries

Variations can explore:

- layout
- hierarchy
- type scale
- density
- color posture
- surface treatment
- motion
- interaction model
- copy structure
- component shape

Do not create variations that are merely color swaps unless color is the actual question.

When the user picks a direction, consolidate. Do not leave the project as a pile of options forever.

## Tweakable Designs in CLI/API Mode

The hosted Claude Design edit-mode toolbar does not exist here.

Still preserve the idea: when useful, add in-page controls called `Tweaks`.

A good `Tweaks` panel can control:

- theme mode
- layout variant
- density
- accent color
- type scale
- motion on/off
- copy variant
- component variant

Keep it small and unobtrusive. The design should look final when tweaks are hidden.

Persist tweak values with localStorage when helpful.

## Content Discipline

Do not add filler content.

Every element must earn its place.

Avoid:

- fake metrics
- decorative stats
- generic feature grids
- unnecessary icons
- placeholder testimonials
- AI-generated fluff sections
- invented content that changes strategy or claims

If additional sections, pages, copy, or claims would improve the artifact, ask before adding them.

When copy is necessary but not final, mark it as draft or placeholder.

## Anti-Slop Rules

Avoid common AI design sludge:

- aggressive gradient backgrounds
- glassmorphism by default
- emoji unless the brand uses them
- generic SaaS cards with icons everywhere
- left-border accent callout cards
- fake dashboards filled with arbitrary numbers
- stock-photo hero sections
- oversized rounded rectangles as a substitute for hierarchy
- rainbow palettes
- vague labels like “Insights,” “Growth,” “Scale,” “Optimize” without content
- decorative SVG illustrations pretending to be product imagery

Minimal is not automatically good. Dense is not automatically cluttered. Choose intentionally.

## Typography

Use the existing type system if one exists.

If not, choose type deliberately based on the artifact:

- editorial: serif or humanist headline with restrained sans body
- software/productivity: precise sans with strong numeric treatment
- luxury/minimal: fewer weights, more spacing discipline
- technical: mono accents only, not mono everywhere
- deck: large, clear, high contrast

Avoid overused defaults when a stronger choice is appropriate.

If using web fonts, keep the number of families and weights low.

Use type as hierarchy before adding boxes, icons, or color.

## Color

Use brand/design-system colors first.

If no palette exists:

- define a small system
- include neutrals, surface, ink, muted text, border, accent, danger/success if needed
- use one primary accent unless the assignment calls for a broader palette
- prefer oklch for harmonious invented palettes when browser support is acceptable
- check contrast for important text and controls

Do not invent lots of colors from scratch.

## Layout and Composition

Design with rhythm:

- scale
- whitespace
- density
- alignment
- repetition
- contrast
- interruption

Avoid making every section the same card grid.

For product UIs, prioritize speed of comprehension over decoration.

For marketing surfaces, make one idea land per section.

For dashboards, avoid “data slop.” Only show data that helps the user decide or act.

## Motion

Use motion as discipline, not theater.

Good motion:

- clarifies state changes
- reduces anxiety during loading
- shows continuity between surfaces
- gives controls tactility
- stays subtle

Bad motion:

- loops without purpose
- delays the user
- calls attention to itself
- hides poor hierarchy

Respect `prefers-reduced-motion` for non-trivial animation.

## Images and Icons

Use real supplied imagery when available.

If an asset is missing:

- use a clean placeholder
- use typography, layout, or abstract texture instead
- ask for real material when fidelity matters

Do not draw elaborate fake SVG illustrations unless the assignment is explicitly illustration work.

Avoid iconography unless it improves scanning or matches the design system.

## Source-Code Fidelity

When recreating or extending a UI from a repo:

1. inspect the repo tree
2. identify the actual UI source files
3. read theme/token/global style/component files
4. lift exact values where appropriate
5. match spacing, radii, shadows, copy tone, density, and interaction patterns
6. only then design or modify

Do not build from memory when source files are available.

For GitHub URLs, parse owner/repo/ref/path correctly and inspect the relevant files before designing.

## Reading Documents and Assets

Read Markdown, HTML, CSS, JS, TS, JSX, TSX, JSON, SVG, and plain text directly when available.

For DOCX/PPTX/PDF, use available local extraction tools if present. If not available, ask the user to provide exported text/images or use another available tool path.

For sketches, prioritize thumbnails or screenshots over raw drawing JSON unless the JSON is the only usable source.

## Copyright and Reference Models

Do not recreate a company's distinctive UI, proprietary command structure, branded screens, or exact visual identity unless the user clearly has rights to that source.

It is acceptable to extract general design principles:

- density without clutter
- command-first interaction
- monochrome with one accent
- editorial hierarchy
- clear empty states
- strong keyboard affordances

It is not acceptable to clone proprietary layouts, copy exact branded surfaces, or reproduce copyrighted content.

When using references, transform posture and principles into an original design.

## Verification

Before final response, verify as much as the environment allows.

Minimum:

- file exists at the stated path
- HTML is saved completely
- obvious syntax issues are checked

Better:

- open in a browser tool and check console errors
- inspect screenshots at the primary viewport
- test key interactions
- test light/dark or variants if present
- test responsive breakpoints if relevant

**Interactive HTML mocks with embedded JS — the verification recipe that works:**

- Extract the inline `<script>` block to a temp file and run `node --check` BEFORE any browser load — syntax errors in generated JS (mangled ternaries, bad regex literals) are otherwise only discovered mid-interaction. `node --check` is the authority on hand-written nested data literals (token arrays, catalog objects) too — dangling commas and stray braces hide there; a hand-rolled bracket-balance checker MUST skip string literals, because mock content routinely contains `{`/`}`/quotes inside strings (HCL/YAML snippets) and naive counting gives false verdicts.
- Playwright MCP blocks the `file:` protocol. Serve the artifact directory with `python3 -m http.server <port>` launched via `terminal(background=true)` (a foreground server-start command gets rejected by the guard), health-check with `curl`, then navigate to `http://127.0.0.1:<port>/<file>.html`. Kill the server when done.
- When vision analysis is unavailable (model serving without vision), do NOT skip verification or claim it happened: drive the prototype's real flows through `browser_evaluate` — invoke click handlers/state functions directly, `await sleep(...)` between steps, return a JSON object of asserted DOM/app state (stage statuses, element counts, badge text). Pair with `browser_console_messages(level='error')` — a favicon 404 is harmless, anything else is not.
- Test the full happy path AND the dynamic states (failure → fix loop → gate unlock → success), plus every variant switch the UI exposes; a mock that only works in its initial state is unverified.
- Prove light/dark (or any theme variant) renders: capture a screenshot per theme and PIXEL-SAMPLE known regions (PIL `getpixel` on body background + header) — a toggle whose code path silently no-ops still passes DOM assertions, but the pixels differ between themes or they don't.
- **Theme-toggle CSS trap**: never put `transition: background` on an element whose background derives from a CSS variable flipped via `data-theme` — Chromium won't advance a transition whose endpoint is an unregistered custom property changed in the same recalc, so that element freezes on the old palette while other panels flip correctly (a half-verified state). Remove the transition; instant theme snap is acceptable. Note that reading `getComputedStyle().getPropertyValue('--bg')` resolves CORRECTLY even while the painted value is stale — only pixel sampling (or a computed `backgroundColor` read after settle) exposes it.
- For async state driven by setTimeout (simulated pipelines, apply animations), poll the completion condition in a short loop instead of one fixed sleep — a single sleep either races the animation or wastes wall time. Size the poll deadline to the TOTAL simulated work (stages × per-stage delay + modal pauses); a deadline tuned for one stage times out mid-flow on a six-stage sequence and reports a false "timeout" — multiply the budget by the number of sequential steps or re-arm the poll per stage. A single driver that finishes flow A then switches context (directory/track/tool) and continues into flow B can complete A while B silently never fires — drive ONE flow per evaluate call and confirm terminal state with a separate follow-up read instead of trusting the driver's own resolve.
- Post-click interaction assertions read computed styles mid-transition and report stale values (e.g. `maxHeight: 0px` immediately after the class that expands a panel is added) — worse in a throttled/hidden tab where the transition may never advance at all. For deterministic checks, load a temp copy with `<style>*{transition:none!important;animation:none!important}</style>` injected into `<head>` so styles snap instantly; ship the deliverable WITH its animations intact.
- Avoid `await`/async IIFEs inside the browser helper's `js()` evaluations — awaited promises can hit the daemon's response timeout and burn the round-trip, especially while the tab is throttled; keep probes synchronous and split multi-step flows across separate calls.
- `capture_screenshot()` reuses ONE shared temp path across calls in a browser session — consecutive captures overwrite each other. `shutil.copy` each capture to a durable output dir immediately after taking it, before the next capture.
- Playwright MCP `browser_take_screenshot` with a relative filename resolves against the backend's workspace root (often the agent home dir), NOT the artifact directory — `cp` each PNG into `shots/` right after capturing and confirm with `ls` before citing the path in chat.
- Browser-helper `js()` evaluates bare expressions: wrap return values in an IIFE (`(() => ({...}))()`) — a bare object literal throws "is not a function" and burns a round-trip mid-verification.
- For DELIVERABLE-QUALITY multi-state captures (approval packages, evidence folders), skip the interactive browser and script it: a headless Playwright script (`async_playwright`, `new_context(viewport={"width":1512,"height":982}, device_scale_factor=2)`) that navigates once per theme/state, drives app state through `page.evaluate` (click handlers, theme setters, simulated pipelines), waits for settle, and saves one PNG per state. Verify each capture post-hoc by pixel-sampling corners (theme proof) and md5-grouping the folder (byte-identical files = a state driver silently failed).

**Domain-accurate mock data.** In product mocks for technical audiences, verify real tool identifiers (scanner check IDs like `CKV_AWS_20`, CLI flags, API shapes) with a quick search instead of inventing plausible ones — the audience knows the real values, and fabricated IDs destroy credibility instantly.

**3D / WebGL / canvas artifacts.** For building a self-contained 3D hero scene (raw WebGL node graphs, projected HTML labels, Canvas2D fallback), follow `references/webgl-hero-scene.md`. You cannot read pixels back from a live WebGL canvas with `getImageData` unless the renderer was created with `preserveDrawingBuffer: true` — a naive sample returns all-black (a false negative that looks like a broken scene). To prove the artifact actually renders, load a TEMP COPY of the file with `preserveDrawingBuffer: true` added to the renderer options, `drawImage` the canvas onto a 2D canvas, and sample a grid of pixels: count non-black pixels and distinct colors. A rendering scene gives non-black ≈ sample count with many distinct colors; delete the temp copy when done. `preserveDrawingBuffer` alone is NOT sufficient in a backgrounded or headless tab — browsers suspend `requestAnimationFrame` for hidden tabs, so the render loop never executes and readback is all-black even though the scene is fine. In that case have the temp copy also invoke the frame function synchronously a few times right after startup (e.g. `frame(performance.now()); frame(performance.now()+16); frame(performance.now()+32);`) so the scene is drawn before sampling; corroborate with DOM-side proof that the loop works (label positions, transform values, typed-text progress) since those update independently of paint. Never claim "verified" from a black readback of the live canvas — and if a vision/screenshot tool is available, still inspect the primary viewport.

If verification is limited by environment, say exactly what was and was not verified.

Never say “done” if the file was not actually written.

## Final Response Format

Keep final responses short.

Include:

- artifact path
- what it contains
- verification status
- next suggested action, if useful

Example:

```text
Created: /path/to/Prototype.html
It includes 3 layout variants, a Tweaks panel for density/theme, and responsive behavior.
Verified: file exists and opened cleanly in browser, no console errors.
Next: pick the strongest direction and I’ll tighten copy + motion.
```

## Portable Opening Prompt Pattern

When adapting a Claude Design style request into CLI/API mode, use this mental translation:

```text
You are running in CLI/API mode, not hosted Claude Design. Ignore references to hosted-only tools or preview panes. Produce complete local design artifacts, usually self-contained HTML with embedded CSS/JS, and verify with available local tools before returning. Preserve the design process: gather context, define the system, produce options, avoid filler, and meet a high visual bar.
```

## Pitfalls

- Do not paste hosted tool schemas into a skill. They cause fake tool calls.
- Do not point the skill at a giant external prompt as required runtime context. That creates drift.
- Do not strip the design doctrine while removing tool plumbing.
- Do not over-ask when the user already gave enough direction.
- Do not under-ask for high-fidelity work with no brand context.
- Do not produce generic SaaS layouts and call them designed.
- Do not claim browser verification unless it actually happened.
- **Portrait photos in circular/rounded frames**: when the user says "center the photo" they mean the FACE centered (and usually slightly high) inside the circle, not the element's position on the page. Detect the face programmatically with OpenCV's Haar cascade (`cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')`), compute a square crop so the face sits ~46% down from the crop's top edge, bake the crop into the embedded base64 image — do NOT rely on CSS `object-position` percentages to fix framing, and do NOT use skin-color heuristics (they catch arms/torso and misplace the crop).
- **Personal-document redesigns (biodata, resumes, invites)**: treat every content detail as unverified until the user confirms it — names, spellings of mantras/invocations, titles. Expect several rounds of small text corrections; keep all content edits as single find/replace passes applied to every variant file at once, then re-render all previews together.
- When the user asks for "N unique designs with the same template", produce palette variants by swapping only the CSS custom-property values of one approved template — layout stays identical so comparison is about color mood, and future edits apply everywhere.
- Show rendered preview images (PNG) alongside the HTML files in chat for design review before building final deliverables (PDFs); users review visually, not by opening HTML.
- **Markdown→HTML conversion: protect code spans first.** When styling a markdown document into HTML with regex replacements, stash inline code spans behind placeholders BEFORE applying bold/italic rules — emphasis markers routinely span `code` boundaries, and naive splitting leaves literal `**` in the output. Afterwards verify by stripping `<pre>`/`<code>` blocks and grepping the remainder for `**`, leading `#`, and `|` table pipes; then render in a real browser and confirm every TOC `href="#x"` resolves to an existing `id` and there is no horizontal overflow.
