---
name: bytesized-learning
description: "Manim CE animations with Kokoro TTS narration: 3Blue1Brown math/algo videos."
version: 3.0.0
platforms: [linux, macos, windows]
---

# Manim Video Production Pipeline

## When to use

Use when users request: animated explanations, math animations, concept visualizations, algorithm walkthroughs, technical explainers, 3Blue1Brown style videos, or any programmatic animation with geometric/mathematical content. Creates 3Blue1Brown-style explainer videos with Kokoro TTS narration, algorithm visualizations, equation derivations, architecture diagrams, and data stories using Manim Community Edition.

## Creative Standard

This is educational cinema. Every frame teaches. Every animation reveals structure.

**Before writing a single line of code**, articulate the narrative arc. What misconception does this correct? What is the "aha moment"? What visual story takes the viewer from confusion to understanding? The user's prompt is a starting point — interpret it with pedagogical ambition.

**Geometry before algebra.** Show the shape first, the equation second. Visual memory encodes faster than symbolic memory. When the viewer sees the geometric pattern before the formula, the equation feels earned.

**First-render excellence is non-negotiable.** The output must be visually clear and aesthetically cohesive without revision rounds. If something looks cluttered, poorly timed, or like "AI-generated slides," it is wrong.

**Opacity layering directs attention.** Never show everything at full brightness. Primary elements at 1.0, contextual elements at 0.4, structural elements (axes, grids) at 0.15. The brain processes visual salience in layers.

**Breathing room.** Every animation needs `self.wait()` after it. The viewer needs time to absorb what just appeared. Never rush from one animation to the next. A 2-second pause after a key reveal is never wasted.

**Cohesive visual language.** All scenes share a color palette, consistent typography sizing, matching animation speeds. A technically correct video where every scene uses random different colors is an aesthetic failure.

**Proper Introduction is Mandatory.** Every explainer must open with an engaging Introduction scene (Scene 1) introducing the topic name, why it matters, and the core mental model. Never jump cold into raw code syntax or error traces without establishing context first.

**Strict Bounding Box Containment.** Text, code strings, and badges must NEVER spill or clip outside their surrounding rectangles, cards, or boxes. Always derive box widths dynamically from the text (`box = SurroundingRectangle(content, buff=0.25)` or `width=max(min_w, content.width + 0.6)`), or scale down long text lines (`content.scale_to_fit_width(max_w)`). Use `helpers.components` primitives (`auto_card`, `chip_badge`, `slot_box`) for automated containment.

---

## Formats (pick ONE — the 60s standard is one option, not the law)

> **Building learning-platform content (courses, lessons, series)? Use the
> `learning-forge` skill.** It adds the format ladder, engagement engine
> (hooks / re-hooks / open loops), vocal prosody, music bed, no-freeze
> alignment, SRT/chapters/quiz/metadata pack, and the research→pedagogy bridge.
> This skill remains the Manim render engine for quick concept clips.

| Format | Duration | Use |
|---|---|---|
| **Pulse** (the 60-Second Blueprint below) | 60 s ±2 | one idea, one aha, social distribution |
| **Lesson** | 3–6 min | course units → use learning-forge |
| **Deep dive** | 10–20 min | flagship content → use learning-forge |

The fixed blueprint applies to **Pulse only**. Never force 5×12 s scenes and a
135–145 word budget onto a 4-minute lesson — uniform tempo is what makes longer
videos boring (variable pacing, re-hooks, and open loops are required; see
learning-forge `references/03-engagement.md`).

### 1. Timing & Word Budget (Pulse format)
- **Speaking Rate (Kokoro `af_bella`):** ~2.4 words per second (145 WPM).
- **Total Duration Target:** Exactly **60 seconds ($\pm 2\text{s}$)**.
- **Strict Word Budget:** **135 to 145 words total**, divided across 5 scenes (~27 words per scene).
- **Rule:** Never start coding until the narration script meets the word budget.

### 2. The 5-Phase Master Arc
| Phase | Time Window | Word Budget | Pedagogical Goal |
|---|---|---|---|
| **Phase 1: The Hook & Analogy** | 0:00 – 0:12 | ~28 words | Real-world physical comparison (stadium seats, duffel bag, pizza orders). Zero jargon. |
| **Phase 2: The Friction** | 0:12 – 0:24 | ~28 words | Show the rigid way and why it breaks when inputs vary. |
| **Phase 3: The Breakthrough Hero** | 0:24 – 0:36 | ~28 words | Reveal the syntax hero with visual packing animation. |
| **Phase 4: Real-World Power** | 0:36 – 0:48 | ~28 words | Practical developer scenario (custom options, unpacking, wrappers). |
| **Phase 5: The Golden Rule** | 0:48 – 1:00 | ~26 words | 1-line rule + clean summary cheat sheet card. |

### 3. Reusable Components & Automated Production
- **Component Primitives:** Use `helpers.components` for layout (`auto_card`, `chip_badge`, `slot_box`).
- **Analogy Catalog:** Consult `references/analogies.md` before scripting.
- **Automated Production & QA:** Use `python3 scripts/produce.py` to synthesize audio, measure durations, render Manim, re-encode with `libx264 high`, and run automated critic checks.


## Prerequisites

Run `scripts/setup.sh` to verify all dependencies. Requires: Python 3.10+, Manim Community Edition v0.21+ (`pip install manim`), LaTeX (`texlive-full` on Linux, `mactex` on macOS), ffmpeg, and Kokoro TTS. Reference docs target Manim CE 0.22+; run everything in a Python <=3.12 venv (Manim's C deps do not build on 3.14+). See `references/troubleshooting.md` for 0.21 compatibility gotchas (`Number` removed, `Arrow` needs `Create()`, `dash_ratio` gone, `DOWN_LEFT` → `DOWN + LEFT`, background in `setup()`).

For 0.22 API changes (CENTER unexported, get_center_x removed, Create-on-Group, Triangle kwarg) plus the ffmpeg last-frame trick and audio pitfalls, see `references/manim-021-kokoro-fixes.md`.

## Modes

| Mode | Input | Output | Reference |
|------|-------|--------|-----------|
| **Concept explainer** | Topic/concept | Animated explanation with geometric intuition | `references/scene-planning.md` |
| **Equation derivation** | Math expressions | Step-by-step animated proof | `references/equations.md` |
| **Algorithm visualization** | Algorithm description | Step-by-step execution with data structures | `references/graphs-and-data.md` |
| **Data story** | Data/metrics | Animated charts, comparisons, counters | `references/graphs-and-data.md` |
| **Architecture diagram** | System description | Components building up with connections | `references/mobjects.md` |
| **Paper explainer** | Research paper | Key findings and methods animated | `references/scene-planning.md` |
| **3D visualization** | 3D concept | Rotating surfaces, parametric curves, spatial geometry | `references/camera-and-3d.md` |

## Stack

Single Python script per project. No browser, no Node.js, no GPU required.

| Layer | Tool | Purpose |
|-------|------|---------|
| Core | Manim Community Edition | Scene rendering, animation engine |
| Math | LaTeX (texlive/MiKTeX) | Equation rendering via `MathTex` |
| Video I/O | ffmpeg | Scene stitching, format conversion, audio muxing |
| TTS | **Kokoro** (local) | Narration voiceover — `af_bella` voice |

## Kokoro TTS Integration

Uses the same Kokoro model as the `voice-bridge` skill. Model files are external (exceed 5MB limit).

```python
from kokoro_onnx import Kokoro

k = Kokoro(
    "/Users/manjunathkanavi/.hermes/skills/voice-bridge/assets/kokoro/model.onnx",
    "/Users/manjunathkanavi/.hermes/skills/voice-bridge/assets/voices-v1.0.bin"
)

# Generate audio from text — use k.create(), NOT k.generate()
audio, sr = k.create("Hello world", voice="af_bella", speed=1.0)

# For custom voice style, pass the embedding as the voice parameter:
voice_emb = k.voices["af_bella"]
style = voice_emb.mean(axis=0).astype(np.float32)  # shape: (1, 256)
audio, sr = k.create("Hello world", voice=style, speed=1.0)
```

**Available voices:** `af_bella`, `af_heart`, `af_alloy`, `af_aoede`, `af_sarah`, `af_sky`, `am_adam`, `am_michael`
**Default voice:** `af_bella`
**Speed:** 1.0 (normal), 0.4 (fast with time-stretch)

**Critical quirks:**
- **Method is `k.create()`, NOT `k.generate()`** — `generate()` does not exist
- **Voice embedding as `voice` parameter**, not `style` — pass the numpy array directly as `voice=style`
- Voice embedding shape is `(510, 1, 256)` — collapse with `mean(axis=0)` which gives `(1, 256)` (already 2D, no extra reshape needed)
- ONNX model expects `input_ids` as `int64`, `speed` as `float32`
- Audio output is `(1, N)` — must flatten to `(N,)`
- 510-phoneme context limit (~400 chars per segment)

## Pipeline

```
PLAN --> CODE --> RENDER --> STITCH --> KOKORO AUDIO --> REVIEW
```

1. **PLAN** — Write `plan.md` with narrative arc, scene list, visual elements, color palette, voiceover script
2. **CODE** — Write `script.py` with one class per scene, each independently renderable
3. **RENDER** — `manim -ql script.py Scene1 Scene2 ...` for draft, `-qh` for production
4. **STITCH** — ffmpeg concat of scene clips into `final.mp4`
5. **KOKORO AUDIO** — Generate narration per scene with Kokoro TTS, concat, then mux with video
6. **REVIEW** — Render preview stills, verify against plan, adjust

## Project Structure

Build in your own workspace/scratch directory, never inside the skill directory — it is a git checkout, and project artifacts (wavs, clips, renders, final mp4) do not belong there.

```
project-name/
  plan.md                # Narrative arc, scene breakdown
  script.py              # All scenes in one file
  concat.txt             # ffmpeg scene list
  final.mp4              # Stitched output
  media/                 # Auto-generated by Manim
    videos/script/480p15/
```

## Creative Direction

### Color Palettes

| Palette | Background | Primary | Secondary | Accent | Use case |
|---------|-----------|---------|-----------|--------|----------|
| **Classic 3B1B** | `#1C1C1C` | `#58C4DD` (BLUE) | `#83C167` (GREEN) | `#FFFF00` (YELLOW) | General math/CS |
| **Warm academic** | `#2D2B55` | `#FF6B6B` | `#FFD93D` | `#6BCB77` | Approachable |
| **Neon tech** | `#0A0A0A` | `#00F5FF` | `#FF00FF` | `#39FF14` | Systems, architecture |
| **Monochrome** | `#1A1A2E` | `#EAEAEA` | `#888888` | `#FFFFFF` | Minimalist |

### Animation Speed

| Context | run_time | self.wait() after |
|---------|----------|-------------------|
| Title/intro appear | 1.5s | 1.0s |
| Key equation reveal | 2.0s | 2.0s |
| Transform/morph | 1.5s | 1.5s |
| Supporting label | 0.8s | 0.5s |
| FadeOut cleanup | 0.5s | 0.3s |
| "Aha moment" reveal | 2.5s | 3.0s |

**Size scenes to the narration.** After generating TTS wavs, measure each scene's duration; the scene's total animation (reveals + waits) should land within ~1s of the narration, so the freeze hold added by stitching stays short. Long static holds (>2–3s) read as "the video froze" — add reveals or waits to the scene script instead of letting the last frame hang.

### Typography Scale

| Role | Font size | Usage |
|------|-----------|-------|
| Title | 48 | Scene titles, opening text |
| Heading | 36 | Section headers within a scene |
| Body | 30 | Explanatory text |
| Label | 24 | Annotations, axis labels |
| Caption | 20 | Subtitles, fine print |

### Fonts

**Use monospace fonts for all text.** Manim's Pango renderer produces broken kerning with proportional fonts at all sizes. See `references/visual-design.md` for full recommendations.

```python
MONO = "Menlo"  # define once at top of file

Text("Fourier Series", font_size=48, font=MONO, weight=BOLD)  # titles
Text("n=1: sin(x)", font_size=20, font=MONO)                  # labels
MathTex(r"\nabla L")                                            # math (uses LaTeX)
```

Minimum `font_size=18` for readability.

### Per-Scene Variation

Never use identical config for all scenes. For each scene:
- **Different dominant color** from the palette
- **Different layout** — don't always center everything
- **Different animation entry** — vary between Write, FadeIn, GrowFromCenter, Create
- **Different visual weight** — some scenes dense, others sparse

## Workflow

### Step 1: Plan (plan.md)

Before any code, write `plan.md`. See `references/scene-planning.md` for the comprehensive template.

### Step 2: Code (script.py)

One class per scene. Every scene is independently renderable.

```python
from manim import *

BG = "#1C1C1C"
PRIMARY = "#58C4DD"
SECONDARY = "#83C167"
ACCENT = "#FFFF00"
MONO = "Menlo"

class Scene1_Introduction(Scene):
    def construct(self):
        self.camera.background_color = BG
        title = Text("Why Does This Work?", font_size=48, color=PRIMARY, weight=BOLD, font=MONO)
        self.add_subcaption("Why does this work?", duration=2)
        self.play(FadeIn(title), run_time=1.5)  # NOT Write() — Text is not a vectorized mobject
        self.wait(1.0)
        self.play(FadeOut(title), run_time=0.5)
```

Key patterns:
- **Subtitles** on every animation: `self.add_subcaption("text", duration=N)` or `subcaption="text"` on `self.play()`
- **Shared color constants** at file top for cross-scene consistency
- **`self.camera.background_color`** set in `setup()`, not `construct()` (Manim 0.21+)
- **Clean exits** — FadeOut all mobjects at scene end: `self.play(FadeOut(Group(*self.mobjects)))`
- **Use `FadeIn()` for Text and Code objects** — `Write()` only works on vectorized mobjects (shapes, paths). `Text` and `Code` are not vectorized.
- **For inline code display, use `Text()` not `Code()`** — the `Code` class expects a file path, not inline code. Use `Text('code here', font_size=22, font=MONO)` for inline code snippets.

### Step 3: Render

```bash
manim -ql script.py Scene1_Introduction Scene2_CoreConcept  # draft
manim -qh script.py Scene1_Introduction Scene2_CoreConcept  # production
```

### Step 4: Stitch & Synchronize

Always re-encode with `libx264` and `yuv420p` when stitching clips or padding last frames. Never use `-c copy` when combining synthetic or padded clips, as mismatched SPS/PPS or timestamp jumps will cause media players to freeze or break after the first scene.

```bash
cat > concat.txt << 'EOF'
file 'media/videos/script/1080p60/Scene1_Introduction.mp4'
file 'media/videos/script/1080p60/Scene2_CoreConcept.mp4'
EOF

# Stitch and re-encode to a seamless, standard H.264 stream
ffmpeg -y -f concat -safe 0 -i concat.txt \
  -c:v libx264 -pix_fmt yuv420p -profile:v high -level 4.2 \
  -movflags +faststart final.mp4
```

### Step 5: Kokoro Audio

```bash
# Generate per-scene narration with Kokoro
python3 -c "
from kokoro_onnx import Kokoro
k = Kokoro('model.onnx', 'voices-v1.0.bin')
audio, sr = k.create('Your narration text here', voice='af_bella', speed=1.0)
import scipy.io.wavfile as wav
wav.write('scene1.wav', sr, audio.flatten().astype('float32'))
"

# Concat all narration
cat > audio_concat.txt << 'EOF'
file 'scene1.wav'
file 'scene2.wav'
EOF
ffmpeg -y -f concat -safe 0 -i audio_concat.txt -c copy full_narration.wav

# Mux narration with video
ffmpeg -y -i final.mp4 -i full_narration.wav \
  -c:v copy -c:a aac -b:a 192k -movflags +faststart -shortest final_narrated.mp4
```

### Step 6: Review

```bash
manim -ql --format=png -s script.py Scene2_CoreConcept  # preview still
```

## Critical Implementation Notes

### Raw Strings for LaTeX
```python
# WRONG: MathTex("\frac{1}{2}")
# RIGHT:
MathTex(r"\frac{1}{2}")
```

### buff >= 0.5 for Edge Text
```python
label.to_edge(DOWN, buff=0.5)  # never < 0.5
```

### FadeOut Before Replacing Text
```python
self.play(ReplacementTransform(note1, note2))  # not Write(note2) on top
```

### Never Animate Non-Added Mobjects
```python
self.play(Create(circle))  # must add first
self.play(circle.animate.set_color(RED))  # then animate
```

## Performance Targets

| Quality | Resolution | FPS | Speed |
|---------|-----------|-----|-------|
| `-ql` (draft) | 854x480 | 15 | 5-15s/scene |
| `-qm` (medium) | 1280x720 | 30 | 15-60s/scene |
| `-qh` (production) | 1920x1080 | 60 | 30-120s/scene |

Always iterate at `-ql`. Only render `-qh` for final output.

For chat-platform delivery (Telegram/WhatsApp), 720p30 is sufficient and renders several times faster than 1080p60; reserve 1080p60 for platform uploads and flagship content.

## References

| File | Contents |
|------|----------|
| `references/animations.md` | Core animations, rate functions, composition, `.animate` syntax, timing patterns |
| `references/mobjects.md` | Text, shapes, VGroup/Group, positioning, styling, custom mobjects |
| `references/visual-design.md` | 12 design principles, opacity layering, layout templates, color palettes |
| `references/equations.md` | LaTeX in Manim, TransformMatchingTex, derivation patterns |
| `references/graphs-and-data.md` | Axes, plotting, BarChart, animated data, algorithm visualization |
| `references/camera-and-3d.md` | MovingCameraScene, ThreeDScene, 3D surfaces, camera control |
| `references/scene-planning.md` | Narrative arcs, layout templates, scene transitions, planning template |
| `references/rendering.md` | CLI reference, quality presets, ffmpeg, voiceover workflow, GIF export |
| `references/troubleshooting.md` | LaTeX errors, animation errors, common mistakes, debugging |
| `references/manim-021-kokoro-fixes.md` | Manim 0.21 Write/FadeIn, Code class, Kokoro create() API fixes |
| `references/animation-design-thinking.md` | When to animate vs show static, decomposition, pacing, narration sync |
| `references/updaters-and-trackers.md` | ValueTracker, add_updater, always_redraw, time-based updaters, patterns |
| `references/paper-explainer.md` | Turning research papers into animations — workflow, templates, domain patterns |
| `references/decorations.md` | SurroundingRectangle, Brace, arrows, DashedLine, Angle, annotation lifecycle |
| `references/production-quality.md` | Pre-code, pre-render, post-render checklists, spatial layout, color, tempo |

---

## Creative Divergence (use only when user requests experimental/creative/unique output)

If the user asks for creative, experimental, or unconventional explanatory approaches, select a strategy and reason through it BEFORE designing the animation.

- **SCAMPER** — when the user wants a fresh take on a standard explanation
- **Assumption Reversal** — when the user wants to challenge how something is typically taught

### SCAMPER Transformation
Take a standard mathematical/technical visualization and transform it:
- **Substitute**: replace the standard visual metaphor (number line → winding path, matrix → city grid)
- **Combine**: merge two explanation approaches (algebraic + geometric simultaneously)
- **Reverse**: derive backward — start from the result and deconstruct to axioms
- **Modify**: exaggerate a parameter to show why it matters (10x the learning rate, 1000x the sample size)
- **Eliminate**: remove all notation — explain purely through animation and spatial relationships

### Assumption Reversal
1. List what's "standard" about how this topic is visualized (left-to-right, 2D, discrete steps, formal notation)
2. Pick the most fundamental assumption
3. Reverse it (right-to-left derivation, 3D embedding of a 2D concept, continuous morphing instead of steps, zero notation)
4. Explore what the reversal reveals that the standard approach hides

## See Also

- **learning-forge** — Full learning-video pipeline (research → pedagogy → engagement → production → platform pack). Prefer it for platform content; this skill is its render-engine ancestor.
- **kokoro-tts** — Standalone text-to-speech: generate audio from any text with configurable voice, speed, and format
- **voice-bridge** — Voice-to-voice conversation pipeline (STT + TTS + LLM)
