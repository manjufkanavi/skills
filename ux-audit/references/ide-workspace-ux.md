# Domain UX Doctrine: Editor / IDE Workspace Pages

Criteria for auditing code-editor-centric surfaces: Monaco/CodeMirror viewer + pipeline stage tracks + deploy/apply controls + AI assistant rail (cloud-IDE class: Codespaces, Gitpod, HCP Terraform run UI, Vercel/Netlify deploys). Apply from `references/domain-ux-patterns.md`'s approval/stage doctrine PLUS these editor-specific checks.

## The criteria (each = a checkable finding)

1. **Salience must track consequence.** Find the only filled/brand-color button in the shell; if it is not the terminal lifecycle verb (approve/apply/deploy), that is P0. Map every lifecycle verb (deploy, apply, approve, run-pipeline, push) and its location — one flow split across N surfaces with N vocabularies is the same "one object, N screens" root cause as drift products. Fix: one persistent pipeline ribbon with a single CTA; secondary verbs (push to GitHub, download) demote to an overflow menu.
2. **Save state must be visible.** Debounced auto-save with no indicator (dot, "Saved ✓", save-failure surface, ⌘S) is a trust-killer: silent input failure reads as "is it broken or is it me?". Offline paths that funnel all files into ONE storage key lose data silently — per-file keys or no offline editing.
3. **Diff needs a real baseline.** A "Show Diff" toggle whose original falls back to the modified content renders two identical panes — a labeled lie. Baseline = last generated/server-saved version; label it ("Changes since generation").
4. **Counters must be severity-aware.** A merged problems badge summing errors+warnings+info trains click-through autopilot. Segmented badge (`3⚠ 1✕`) or severity-sorted groups with clickable filters.
5. **Never steal the viewport.** Dock/pane auto-switching on state transitions rips the user out of mid-task reading. Status is persistent (pulsing tab badge + one-line toast); attention is invited, not commanded. Category leaders (GitHub Actions, HCP Terraform) never hijack focus.
6. **Editor lock needs a face.** `readOnly` during a run with no visible reason = silent input failure. Show a lock chip naming the running stage + elapsed time, cleared on completion.
7. **Locked/disabled controls explain inline.** Tooltip-only reasons are invisible on touch and screen readers, and no-ops feel broken. Inline muted reason under the control + a link that runs the prerequisite. Avoid emoji glyphs mixed with an icon set — inconsistent rendering across OSes.
8. **One fix concept, one vocabulary.** When "Fix with AI" exists via multiple entry points (chip button, problem row, code action, chat) each with its own state machine and phase words, users cannot predict which loop fires or where the proposal lands. One card component, one status vocabulary; escape hatches live inside the card.
9. **Dismiss ≠ decision.** Esc/backdrop-close on a proposal modal must not log an audited REJECT — an accidental Escape becomes a recorded decision. Reject requires the explicit button; close keeps the proposal pending.
10. **The assistant rail must show its own outputs.** An AI rail mirroring the logs pane (same stream twice) plus a composer whose replies appear nowhere is a receiver off the hook. Rail = conversation + actionable artifacts (proposals, plan summary, "apply this hunk"); raw logs stay in the dock.
11. **Budget the hero surface.** Sum fixed region widths (sidebar + rail + dock + bars) against a 1440×900 laptop; if the editor gets <60% width or ~half the height, regions must be collapsible to icon rails and the dock default smaller. The editor is the product; docks are news tickers.
12. **Keyboard model is table stakes for IDE-class tools.** Command palette, ⌘S, j/k navigation, discoverable shortcuts — a DevOps audience expects them; absence is a finding even when mouse paths work.
13. **Two indicators of the same subsystem must share one source.** Connection pills in topbar and status bar fed from different props can disagree — badge-vs-badge contradiction is itself a P-level finding (see domain-ux-patterns.md rule on self-contradicting widgets).

## Research shortcuts that worked

- HCP Terraform docs double as competitor benchmarks for run lifecycle: `developer.hashicorp.com/terraform/cloud-docs/workspaces/run/states` (stage vocabulary, Needs-Confirmation gate) and the "Terraform Cloud UX Journey" talk ("what do I manage today?" mental-model framing; structured apply view replacing scrolling CLI text).
- Destructive-action friction ladder: Vercel Geist destructive-action-modal (type-to-confirm only for catastrophic; reversible keeps the gate, drops the red band) and GitLab Pajamas severity guidelines (high/medium/low friction tiers).
- Log-streaming expectations: Netlify changelog + Vercel Academy logs pages define steady-stream, filterable, line-shareable as the baseline.
- IDE UX-smell taxonomy: arXiv 2602.22020 (LLM-detected VS Code UX smells) — informativeness/clarity/intuitiveness cluster; useful vocabulary for classifying findings.
