# Pixel-Perfect SVG Generation — Research-Backed Techniques

What makes LLM-authored SVGs land pixel-perfect, distilled from the 2026 literature
(IntroSVG CVPR'26, Render-in-the-Loop arXiv 2604.20730, RefineSVG arXiv 2607.27699,
GeoSVG-RL arXiv 2605.25447) plus field practice. Apply ALL five.

## 1. Plan-first: the layout is a geometric contract

Before writing any element, emit an explicit layout plan (in `scene-prompts.md` or a
comment block at the top of the generator function):

```yaml
# scene_04 layout plan (1080x1920)
grid:      12-col, margins 60px; letterbox 44px top/bottom
anchors:
  title:    center x=540, baseline y=330, size 56
  subject:  midground band y=900..1400
  figure:   feet y=1740, scale 1.6, x=300 (fg crop left edge)
  caption:  scrim x=60..680, y=1756..1820
occlusion:  sky < skyline < towers < lamps < figures < caption < vignette < bars
```

Why: coordinate drift accumulates when elements are placed ad-hoc. A written plan is
the contract every element is checked against — GeoSVG-RL's biggest measured win was
"text-in-box" and "anchor placement" rates from plan-first generation.

## 2. Generate → Critique → Refine, with a score gate

Never ship a first draft. Per scene (or per contact-sheet batch):

1. GENERATE the SVG.
2. RENDER to PNG (cairosvg).
3. CRITIQUE with a vision model using a weighted rubric — demand a numeric score:
   - Technical correctness (40%): valid geometry, no broken refs (`url(#id)` defined),
     no missing glyphs, nothing clipped by letterbox/canvas.
   - Adherence (30%): matches the scene prompt's shot/subjects/lighting.
   - Composition & beauty (30%): depth layers read, contrast legible at phone size,
     palette consistent.
4. THRESHOLD: score >= 8/10 AND no critical defect → accept; else feed the critique
   back as a correction prompt and re-render. Max 3 rounds (IntroSVG uses exactly this;
   beyond 3 rounds returns diminish).

Prompt the critic for a structured verdict, one line per scene: `N OK` or
`N <defect>`, ending with `PASSING: [...] FAILING: [...]`. Batch scenes on a contact
sheet for speed, then re-check fixes individually.

## 3. Mechanical geometry checks (cheap, catch most defects)

Run these BEFORE asking a vision model — they catch the failure modes papers report
as dominant (off-canvas drawing, text overflow, floating elements):

- **Canvas fit**: every element bbox inside [0,W]x[0,H]; foreground crops intentional.
- **Text containment**: estimate text width = len * fontsize * 0.62 (bold +0.05);
  flag any `<text>` whose estimated span exceeds its container or the canvas.
- **Anchor alignment**: centered items share exact cx/x=center; stacked baselines use
  a constant line-height (1.35-1.45x font size).
- **Grounding**: silhouettes/buildings must terminate ON a ground plane — no element
  floating over a bright band (add 1-2px overlap to kill anti-alias hairlines).
- **Def refs**: every `url(#id)` has a matching `id=` in defs; no `&#8594;`-style arrows
  (cairosvg font gaps → tofu boxes); prefer plain words.

## 4. Render-and-Verify: keep only elements that earn pixels

After a fix round, prune: any element whose removal doesn't visibly change the frame
(redundant glows, duplicate shapes) gets deleted. Fewer, stronger primitives render
cleaner and score higher on composition. Target <= ~40 visible elements per scene.

## 5. Deterministic generators beat hand-typed coordinates

Emit SVGs from a Python generator with helpers (person/starfield/window_grid/skyline)
and seeded `random.Random(seed)`. Coordinates come from named constants (CX, GROUND,
BAR, margins), never magic numbers sprinkled inline — one constant change re-flows the
whole scene consistently. This is the practical equivalent of the papers' "semantic
vocabulary": compressed, reviewable, diff-able.

## Beauty checklist (cinematic polish)

- 3 value groups max per layer (dark/mid/light) — flat poster-realism, not fake photo.
- One key-light direction per scene; rim lights only on that side.
- Atmospheric perspective: distant layers desaturated + lower contrast.
- Grain of life: birds, stars, mist bands, light pools — 2-3 ambient details, no clutter.
- Palette continuity across scenes (same accent amber/green family per arc of the story).