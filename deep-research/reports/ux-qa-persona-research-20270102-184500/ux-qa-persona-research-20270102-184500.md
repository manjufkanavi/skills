# Deep Research Report: Engineering a Visual UX QA Agent Role (`ux-qa`) for Web & Android

**Research Date:** 2027-01-02 · **Corpus:** 265 unique, substantive websites (`≥ 500` chars each; 0 malformed URLs) scraped via serialized TinyFish Search & Fetch across **5 targeted UX QA queries** (52–54 unique sites per query).

| Query ID | UX QA Expectation / Dimension | Unique Sites | Unique Domains |
|---|---|---:|---:|
| `q1_app_screen_purpose_ux_qa` | 1–2. App & screen purpose comprehension, heuristics, IA | 53 | 49 |
| `q2_screenshot_pixel_visual_testing` | 3a. Android & Web screenshot capture and pixel-level inspection | 54 | 47 |
| `q3_color_theme_contrast_alignment_bugs` | 3b. Color, dark/light theme, alignment, and contrast defects | 52 | 46 |
| `q4_vlm_screenshot_critique_prompting` | 3c. Multimodal VLM / CLI (`agy`) screenshot critique prompting | 54 | 33 |
| `q5_ux_qa_json_feedback_handoff` | 4. Structured JSON defect handoff & severity triage to UX Designer | 52 | 46 |
| **Total** | **5 Queries (≥50 unique sites each)** | **265** | — |

---

## Executive Synthesis: Why Standard Functional QA Misses Visual & UX Defects

Synthesizing 265 QA engineering studies, academic VLM benchmarks (`ScreenProof` `arXiv:2611.10234`, `CATTest` `arXiv:2609.00081`, `VisualRepair` `arXiv:2607.14075`, `HTML5 Canvas VLM Bugs` `arXiv:2501.09236`), open-source visual QA agents (`MartinCastroAlvarez/ui-review-agent`, `atelier-ws/prompt-kit/ux-review`, `neil-ji/spark-e2e`, `PramodDutta/dark-mode-bug-finder`, `auxi-qa-ux`), and practitioner guides (`OverlayQA`, `Drizz Labs`, `Haze UI`, `NN/g`, `Baymard`, `Inferensys`) reveals four critical lessons for designing an autonomous **UX QA Engineer** persona:

1. **Functional E2E Tests Are Blind to Rendered UX (`OverlayQA`, `Delta-QA`, `ScriptsHub`):** A button can exist in the DOM/view tree and trigger `onClick` while overlapping sticky nav, rendering dark text on a dark surface, truncating critical labels, or violating the screen's primary job. Users form aesthetic and trust impressions in **50 ms** (`Lindgaard et al.`) and cite visual design in **46.1%** of credibility comments (`Stanford`).
2. **Pure VLM Vision Critics Hallucinate Without Grounding (`ScreenProof`, `aidriventesting`, `MartinCastroAlvarez`):** Across `ScreenProof`, frontier VLM judges flagged **18–62% false alarms** on clean real mobile screenshots and caught isolated foreign icons only **5–19%** of the time. Reliable UX QA must pair **deterministic checks first** (DOM bounds / `uiautomator` / PIL contrast & pixel-diff) → **image-first context-anchored VLM critique** (`agy` CLI) → **pixel/DOM adjudication** before flagging regressions.
3. **VLM Prompt Ordering & Context Matter Measurably (`GoPenAI`, `agy-vision`, `Inferensys`):** Placing the screenshot **before** prompt text improves VLM visual accuracy by **13–18% (`p < 0.01`)** (`GoPenAI`). Supplying explicit screen context (app name, screen purpose, theme, viewport width/dp, locale, data state) eliminates generic filler and unlocks concrete dp/px and WCAG judgments.
4. **Handoff Delays Come From Unstructured Bug Prose (`OverlayQA`, `Julia Pottinger`, `Inferensys`):** Incomplete visual bug reports burn **25–40 minutes** per defect in back-and-forth clarification. Enforcing a strict, machine-validated **JSON feedback schema** separating **severity (`P0–P3`)** from **priority**, binding **bounding boxes + expected vs actual specs**, and guarding against fabricated repro steps (`[INFERRED]` + confidence score) lets the UX Designer act immediately.

---

## Pillar-by-Pillar Concrete Findings

### 1. Understanding the App & Screen Purpose (`q1`, 53 sites)
- **Ground Before Screenshotting (`atelier-ws/ux-review`, `auxi-qa-ux.md`):** Before touching pixels, load the app's design-token source of truth, router/screen inventory, target user job (JTBD), primary CTA (<2s focal clarity), and frozen selector/copy contracts. Confirm build/APK freshness so stale builds are never audited.
- **Multi-Pass Heuristic & Purpose Audit (`nngroup.com`, `baymard.com`, `productrubric`):** Because a single unstructured pass misses ~65% of usability issues (`NN/g`), run dedicated passes:
  1. *Screen Purpose & Use-Case Fit:* Does layout hierarchy, CTA wording, empty/error state, and interaction weight match what the user came to this screen to do?
  2. *Nielsen's 10 + Mobile Ergonomics:* System status visibility, error prevention on destructive actions, thumb-zone reachability, dead controls (missing tap handlers), and exit/back continuity.
  3. *State Matrix Coverage:* Verify Populated, Empty, Loading, Error, Permission-Denied/Offline, and Extreme-Text states—never audit happy path alone.

### 2. Android & Web Screenshot Capture & Pixel Verification (`q2`, 54 sites)
- **Matrix Coverage (`ui-review-agent`, `developer.android.com`, `ScriptsHub`):** Capture across Web breakpoints (`360/390px` mobile, `768px` tablet, `1280/1440px` desktop) and Android device profiles (`360dp` / `412dp` density passes), across **light + dark + custom themes**, **200% zoom / 320px reflow**, and **locales/RTL**.
- **Deterministic Integrity & Geometry Gates (`jarvis_vision.py`, `RevylAI`, `ScriptsHub`):**
  - Reject 0-byte or blank/solid captures (`stddev < 2.0`) before invoking `agy` CLI.
  - Run deterministic DOM/uiautomator checks first (`scrollWidth > clientWidth` overflow, clipped text boxes, overlapping rects, `<24×24px` web / `<48×48dp` Android touch targets, IME/safe-area overlap).
  - Use zoomed crops (`3×` nearest-neighbor on small controls like icons, badges, OTP boxes) when sending fine geometry to `agy` CLI so downscaling does not hide pixel defects (`jarvis_vision.py`).
  - Use PIL `ImageChops.difference` + region sampling to adjudicate before/after changes instead of trusting raw pixel-diff percentages (which false-positive on font antialiasing) or ungrounded VLM regression claims (`webdriverio` pixelmatch 8 OKLab HyAB notes; `android-flutter-ui-audit-campaign`).

### 3. Defect Taxonomy: Color, Theme, Alignment & Use-Case Mismatch (`q3`, 52 sites)
- **Color & Contrast Defects (`Haze UI`, `mgifford/color-contrast`, `OverlayQA`):**
  - WCAG 2.2 AA floors: `≥4.5:1` body/placeholder text (`1.4.3`), `≥3:1` large text (`≥24px` / `≥18.66px bold`), UI controls, borders, and `:focus-visible` outlines (`1.4.11`).
  - Alpha-composited pill/badge washouts (e.g., `/22` tint dropping contrast to `4.11:1` against cards—`Haze UI` keeps chip tints ≤`/14` and alert panels ≤`/10`).
  - Color-only status indicators missing icon/text redundancy; off-token hardcoded hex drift (`#666` vs semantic token).
- **Theme Defects (`drizz.dev` 12 mobile dark-mode categories, `PramodDutta/dark-mode-bug-finder`, `qapractices.com`):**
  - Hardcoded hex/color literals leaking light surfaces/dark text (`#333` on dark background), invisible placeholders, disabled-state contrast collapse, un-themed third-party/payment/dialog views, PNG white-halo transparency artifacts, status-bar icon non-inversion, muddy chart palettes, vibrating oversaturated red/green alerts on dark surfaces, white-flash FOUC on load, and OS-vs-app theme override conflicts.
- **Alignment & Pixel Geometry Defects (`OverlayQA`, `ScreenProof`, `developerux.com`):**
  - 4px/4dp grid drift, unequal sibling card padding, label-to-input baseline offset, z-index collisions (dropdowns/menus clipped behind sticky bars), text truncation (`...`) or mid-word breaks, horizontal overflow, border-radius drift across sibling components, mixed/foreign icon styles, blurry `1×` raster assets, and IME/navigation-bar overlap.
- **App Use-Case Mismatch Defects (`auxi-qa-ux.md`, `ux-audit`):**
  - Misleading or buried primary CTA (`"Settle Up"` routing to generic list), celebratory/bouncy motion on serious payment handoffs, destructive confirms lacking guardrails or wrongly styled as primary action, empty states lacking next-step guidance, raw exceptions leaked to users, wrong currency/locale formatting (e.g., missing Indian grouping or tabular figures), and dead clickable affordances.

### 4. Prompting `agy` CLI for Pixel-Level Critique (`q4`, 54 sites)
- **Image-First + Rich Context (`GoPenAI`, `agy-vision/batch-ui-audit.md`):** Place `@/abs/path/screen.png` (and zoomed crop if applicable) with explicit `CONTEXT:` (`app`, `screen`, `purpose`, `theme`, `width`, `locale`, `data_state`).
- **Four Fixed Inspection Lenses + Severity Gate:** Prompt `agy` across (1) *Color & Contrast*, (2) *Theme Integrity*, (3) *Alignment, Spacing & Pixel Geometry*, (4) *App Use-Case & Hierarchy Fit*, plus Accessibility/State completeness.
- **Anti-Hallucination & Convergence Guardrails (`jarvis_vision.py`, `agy-vision`, `ScreenProof`):**
  - Never describe an expected defect in the prompt ("check if button is still misaligned") — ask neutral, measurable questions.
  - Enforce `--json-schema` (or unwrapped strict JSON output) with explicit P0–P3 definitions so findings don't suffer severity inflation or open-ended nitpick loops.
  - Verify every VLM-flagged defect against PIL pixel measurements or DOM/uiautomator bounds (`adjudication_status`) before emitting it to the UX Designer.
  - On `agy` quota exhaustion (429), fall back transparently to Darkbloom vision (`qwen4-35b-a3b`, resized `≤768px` JPEG, system-role JSON enforcement) paired with PIL adjudication.

### 5. Structured JSON Feedback Handoff to UX Designer (`q5`, 52 sites)
- **Actionable 8+ Field Defect Record (`OverlayQA`, `Julia Pottinger`, `Inferensys`):** Every JSON defect object delivers: `id`, `category`, `severity` (`P0–P3`), `priority` (`immediate|high|medium|low`), `screen_element` (`component`, `selector_or_semantics_id`, `bbox_px`), `heuristic_or_wcag`, `expected_spec`, `actual_observed`, `evidence` (`screenshot_path`, `crop_path`, `adjudication_status`, `measured_values`), `confidence`, `reproduction_steps` (with `[INFERRED]` marker if reconstructed), and `ux_designer_recommendation` (exact `before -> after` token/layout/flow change).
- **Schema Validation Gate:** Validate JSON structure and enum constraints before handing off to `senior-ux-designer` / `splitaro-ux`.

---

## Authoritative References (Selected from 265-Site Corpus)

1. `ScreenProof` — *Target-Free UI Screenshot Critique & False-Alarm Calibration* (`arxiv.org/html/2611.10234`)
2. `CATTest` & `VisualRepair` — *Agentic GUI Testing & Region Focusing* (`arxiv.org/html/2609.00081v1`, `arxiv.org/pdf/2607.14075`)
3. `GoPenAI` — *Image-First vs Text-First VLM Prompting Benchmark (+13–18%)* (`blog.gopenai.com/why-your-vlm-prompts-are-backwards-and-how-to-fix-it-4ad0c8fad429`)
4. `MartinCastroAlvarez/ui-review-agent` — *Deterministic Layout/Axe/Pixel Checks + VLM Second* (`github.com/MartinCastroAlvarez/ui-review-agent`)
5. `atelier-ws/prompt-kit/ux-review` — *5-Gate Grounded UX Review & JSON Verdict* (`github.com/atelier-ws/prompt-kit/blob/main/ux-review/SKILL.md`)
6. `Drizz Labs` — *12 Categories of Dark Mode Mobile Bugs* (`drizz.dev/post/dark-mode-testing-mobile-apps`)
7. `OverlayQA` — *12 Common Visual Bugs & 8-Field Developer/Designer Bug Schema* (`overlayqa.com/blog/visual-bugs/`, `overlayqa.com/blog/bug-report-template/`)
8. `Haze UI` — *WCAG 2.2 AA Contrast & Alpha-Compositing Guards in Dark Mode* (`hazeui.com/guides/wcag-22-aa-contrast-dark-mode-ui-checklist/`)
9. `PramodDutta/qaskills` — *Dark Mode Bug Finder Skill* (`github.com/PramodDutta/qaskills/blob/main/seed-skills/dark-mode-bug-finder/SKILL.md`)
10. `auxi-wardrobe/auxi-qa-ux` — *Mobile Heuristic & State-Coverage QA Playbook* (`github.com/auxi-wardrobe/auxi-all-in/blob/main/.claude/skills/auxi-qa-ux.md`)
11. `Inferensys` — *Structured Output Bug Report Guardrails (Severity & Repro Fabrication)* (`inferensys.com/prompts/context-engineering-and-prompt-assembly/output-format-and-schema-constraint-embedding/bug-report-structured-output-prompt`)
12. `Android Developers` — *Screenshot Testing & Compose Preview Testing* (`developer.android.com/training/testing/ui-tests/screenshot`, `.../compose-screenshot-testing`)
13. `Nielsen Norman Group` & `Baymard Institute` — *Heuristic Evaluation Methodology & Severity* (`nngroup.com/articles/how-to-conduct-a-heuristic-evaluation/`, `baymard.com/blog/heuristic-evaluation-find-ux-issues`)
14. `Accessible Data Interfaces` — *Testing Dark Mode Contrast & Text Spacing in CI* (`accessible-data-interfaces.com/.../testing-dark-mode-contrast-in-ci/`)
15. `BrowserStack`, `Julia Pottinger`, `Ardura Consulting` — *Bug Severity vs Priority Triage & Reproduction* (`browserstack.com/guide/bug-severity-vs-priority`, `juliapottinger.com/how-to-write-bug-reports-and-triage-defects/`)
