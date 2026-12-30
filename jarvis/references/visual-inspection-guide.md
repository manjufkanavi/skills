# Jarvis Visual & Pixel-Level Inspection Guide

For any task that modifies UI, produces mockups/screenshots, or requires deep screen understanding (contrast, alignment, centering, overlap, overflow, rendering artifacts), Jarvis pairs **multimodal vision models** (`agy` CLI or Darkbloom API via `homeserver:~/.bash_profile`) with **deterministic PIL pixel analysis**.

---

## 1. Backend Selection & Authentication

### Option A — `agy` CLI (Local Mac)
- Uses Antigravity's multimodal Gemini models (`gemini-helium-high`, `gemini-helium-low`, `gemini-4-hydrogen-high`).
- Pass absolute image path(s) via `@/abs/path/to/image.png`:
  ```bash
  agy --dangerously-skip-permissions --model gemini-helium-high \
    -p "Inspect @/abs/path/screen.png and list every visible button, label, and alignment defect."
  ```
- Remember `agy` output quirk: strip wrapping single quotes `'...'` and unescape `\\n` / `\\\"` before JSON parsing.

### Option B — Darkbloom API (`homeserver:~/.bash_profile`)
- Local Splash Qwen4 is text-only (`image input is not supported`). Darkbloom (`https://api.darkbloom.dev/v1`) serves multimodal vision models:
  - `qwen4-35b-a3b` (`['text', 'image', 'video']` — primary workhorse)
  - `qwen3.6-35b-a3b-vl-mtp-mxfp8` (`['text', 'image']` — strong VLM fallback)
  - `gemma-4-26b` (`['text', 'image', 'video']`)
  - `glm-5.3-flash` (`['text', 'image', 'video']`)
- **Credentials policy:** `DARK_BLOOM_BASE_URL` and `DARKBLOOK_API_KEY` live in `homeserver:~/.bash_profile`. **Never** hardcode them in scripts, skill files, or commits. `scripts/jarvis_vision.py` either reads them from local env (if exported) or securely executes the Darkbloom request on `homeserver` after sourcing `~/.bash_profile` over SSH (or fetches env values in memory at runtime).

---

## 2. Anti-Hallucination Prompting Rules (Hard-Won)

1. **Never anchor on expected defects.**
   - *Bad:* `"Verify whether the OTP digit boxes still look half-empty or misaligned."` (vision models frequently confirm the defect described in the prompt even after it is fixed).
   - *Good (Neutral):* `"Describe each box in the middle row: background fill uniformity, border visibility on all 4 sides, digit centering, and text clarity."`
2. **One targeted question per call.** Multi-claim batch prompts degrade accuracy; split layout, typography, and contrast questions or inspect zoomed crops per element.
3. **Include Screen Context.** Provide app name, screen identity, theme (`light`/`dark`), data state (`empty`/`rich`), logical width (e.g., `390dp` or `1440px`), and locale (`en`/`hi`/`ar`).
4. **Before/After Regression Verdict Gate.** Pass both `@before.png` and `@after.png` with verbatim acceptance criteria and require a strict final line:
   `VERDICT: PASS` or `VERDICT: FAIL: <exact remaining issues>` so Jarvis can branch mechanically.

---

## 3. Deep Pixel-Level Screen Understanding (`--pixel-audit`)

When tasks require exact pixel-level accuracy (box centering, WCAG contrast, overflow clipping, blank screens, unintended diffs), `jarvis_vision.py` runs PIL/NumPy analysis alongside or ahead of vision LLM calls:

1. **Image Integrity Check:** Reject `0`-byte or `<10KB` captures (`adb exec-out screencap` under load can emit empty PNGs — retry capture).
2. **Crop-and-Zoom Regions (`--crop x,y,w,h` or grid quadrants):** Extract high-DPI zoomed crops of small UI controls (OTP boxes, badges, icons, nav bars) and pass the zoomed crop to `agy` / Darkbloom so fine pixel defects aren't blurred by full-screen downscaling.
3. **Pixel-Level Metrics:**
   - **Fill Uniformity & Border Check:** Sample interior scanlines & edge pixels in a region; detect split/gradient backgrounds or missing borders.
   - **WCAG Contrast Ratio:** Compute exact relative luminance contrast between foreground glyph pixels and surrounding background pixels (`>= 4.5:1` normal text, `>= 3.0:1` large text / UI icons).
   - **Bounding-Box Centering:** Find non-background ink bounding box inside a control container and measure horizontal/vertical pixel offset (`dx`, `dy`) from container center.
   - **Before/After Pixel Diff:** Compute changed-pixel percentage and bounding box of visual changes (`--diff-with before.png`) to confirm a fix actually changed the target region without collateral regressions.
4. **DOM / UI-Tree Adjudication:** Whenever a vision LLM reports a layout/clipping failure on web or Android, verify it against Playwright bounding rects (`getBoundingClientRect()`) or `uiautomator dump` bounds before rejecting a card.
