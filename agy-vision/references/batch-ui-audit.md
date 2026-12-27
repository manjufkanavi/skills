# Batch UI Audits & Before/After Verdict Gates

## When
Multi-screen visual QA: auditing every screen of an app (state matrix: light/dark/small-width/empty/rich/form/auth), or regression-gating a fix by comparing before/after screenshots of the same screen.

## Audit rubric template (produced flagship-grade, actionable findings)
One agy call per screen. Structure that works:
- Role line: "You are a Principal Android UX Design Engineer (20+ yrs) crafting flagship Material 3 UIs. Inspect @<abs/path> with extreme precision."
- CONTEXT line (per screen!): app name, screen identity, theme, data state (empty vs rich), logical width, physical resolution. With context the model computes actual contrast ratios and dp values; without it findings stay generic.
- Six fixed categories: 1 Visual Hierarchy (primary CTA <2s scan, focal competition) · 2 4dp/8dp Grid & Alignment (margins, clipping, overflow banners) · 3 Typography (scale contrast, tabular numerals on prices, truncation) · 4 Color/Surface/Elevation (compute WCAG ratios from sampled colors; <4.5:1 body, <3:1 icons/large text) · 5 Component Craft & Ergonomics (<48x48dp targets, mixed icon styles, corner-radius drift, insets/IME overlap) · 6 Aesthetic Elevation (specific mid/low-tier tells vs flagship).
- Output contract: markdown tables "Location | Severity (P0-P3) | Visual Defect | Target Before->After Spec"; "Never give generic advice"; end with TIER VERDICT (flagship/mid/low) + TOP 3 highest-impact fixes.

## Driver pattern (resumable, parallel)
- `ThreadPoolExecutor(max_workers=3)` — each detailed-rubric run takes ~2–3 min; 3-way parallelism keeps a 40–50 screen matrix under an hour. Higher concurrency risks rate limits without meaningful speedup.
- RESUMABILITY is mandatory: skip any screen whose output .md already exists (>500 bytes). Long campaigns get interrupted; a driver that restarts from zero wastes hours.
- One output file per screen (`vision/<screen>.md`) + append a progress log line (timestamp, screen, elapsed, chars) — the log distinguishes "slow" from "stalled" (zero completions in >2× expected per-run time = investigate before waiting more).
- Unwrap agy's single-quote wrapping before saving (see SKILL.md pitfalls). Per-call timeout: 600s.
- Launch the driver as a persistent background job with notify-on-complete; resume turns read the progress log, not chat history.

## Before/after verdict gate (regression check)
One call, TWO images + the task's acceptance criteria verbatim:
"Compare @before.png (BEFORE) vs @after.png (AFTER) of the same screen against these TASK ACCEPTANCE CRITERIA: <criteria>. Verify every target defect is fixed; check for regressions (clipping, misalignment, contrast failures, inset/IME overlaps, overflow banners, radius/spacing inconsistency). End with exactly one line: VERDICT: PASS or VERDICT: FAIL with the exact remaining issues."
Machine-branch on the literal `VERDICT: PASS` / `VERDICT: FAIL` substring; FAIL feeds the exact remaining-issues text into a narrow fix-forward run. Save the comparison output beside the screenshots for the audit trail.

## Vision backend note
Confirm the serving model's modalities before routing image analysis to it (an OpenAI-compatible `/v1/models` response lists `vision` / `input_modalities`). When the local chat model is text-only, `vision_analyze`-style calls against it fail with HTTP 400 — route ALL image work through agy (this skill) or another vision-capable backend instead of retrying.
