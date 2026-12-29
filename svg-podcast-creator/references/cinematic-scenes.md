# Cinematic Scene Guide — Realistic Illustrated Movie Frames

How to turn a cinematography prompt into an SVG that reads as a film still, not a slide.
Canvas: `viewBox="0 0 1920 1080"` (landscape) or `viewBox="0 0 1080 1920"` (Instagram vertical).

**Portrait adaptations** (W=1080, H=1920): center x=540; ground line ≈ y=1700-1800; sky gets
the upper half; letterbox bars thinner (40-50px); caption scrim near y≈1740; font sizes ~0.75x
landscape (headline 60-72, body 30-36, big stat 150-200); stack compositions VERTICALLY
(sky→midground subject→foreground figure at frame bottom) instead of spreading horizontally;
multi-item layouts (boards, podiums) become narrow stacked lists, not wide rows. All hard rendering rules (self-contained SVG,
real `<text>`, generic fonts, escaping) still apply — see `svg-design-guide.md`.

## The frame anatomy (every scene)

1. **Letterbox bars** — black rects top & bottom (`height=70`) sell "movie" instantly.
2. **Sky / environment gradient** — sets time of day and mood (see palettes below).
3. **Background layer** — skyline, mountains, distant landmark; desaturated, low contrast.
4. **Midground layer** — the story subject: building, vehicle, crowd, monument.
5. **Foreground layer** — near-black silhouette shapes (figure shoulder, railing, foliage)
   cropped by frame edge → parallax depth.
6. **Light sources** — radial-gradient glows (sun, lamps, landing lights).
7. **Optional caption** — ONE small stat or sign line, bottom-left, ~34px, muted color.

## Atmospheric palettes (bg gradient top→bottom + key light)

| Mood | gradient | glow/key light |
|------|----------|----------------|
| dawn arrival | `#2c3e50` → `#f5b041` horizon band | warm sun `#ffd9a0` low right |
| night city | `#0b1026` → `#1c2b4a` | amber windows `#f5b041`, cool moon `#aeb6bf` |
| dusk tech | `#1a1a2e` → `#6b2fa0` → `#e74c3c` band | cyan screens `#5dade2` |
| golden heritage | `#7b241c` → `#f39c12` | deep orange sun `#e67e22` |
| misty morning hills | `#d5dbdb` → `#aeb6bf` | soft white haze bands |
| monsoon green | `#145a32` → `#82e0aa` | diffused daylight |

## Silhouette characters (the workhorse)

Dark figures with a thin rim-light stroke read as people without uncanny detail.
Feet at local origin, ~150px tall before scaling; place with `transform`:

```xml
<g transform="translate(500,930) scale(1.1)">
  <circle cx="0" cy="-148" r="15" fill="#0b1622"/>
  <!-- standing torso+legs -->
  <path d="M -13,-128 Q 0,-138 13,-128 L 11,-64 L 18,0 L 7,0 L 1,-52 L -5,0 L -16,0 L -11,-64 Z" fill="#0b1622"/>
</g>
```

Walking variant (stride): legs split —
`<path d="M -13,-128 Q 0,-138 13,-128 L 12,-60 L 26,-4 L 15,-2 L 4,-50 L -8,-2 L -19,-6 L -11,-64 Z"/>`

Rim light: duplicate the shape offset 3px toward the key light in a lighter color BEHIND
the dark fill, or add `stroke="#f5b041" stroke-width="2" opacity="0.6"` on lit side.

Props: rolling luggage = `<rect x="28" y="-42" width="26" height="42" rx="4">` + handle line;
backpack = small rounded rect on torso; child figure = scaled copy.
Crowds: same figure at scales 0.5-1.0, darker as they near camera, overlapping baselines.

## Landmark & object silhouettes

Compose from primitives; readability > accuracy. Examples that work well:

- **Airliner (side view)**: fuselage `<rect x="-160" y="-11" width="330" height="22" rx="11">`,
  tail fin polygon up-rear, swept wing polygon down-mid, engine rounded-rect under wing,
  landing lights = 2-3 tiny glowing circles on nose/wing.
- **Tower/skyline**: stacked rects of varying width/height; windows = grid of 8x12px rects
  in amber, ~40% lit (vary opacity), generated programmatically.
- **Airport glass wall**: vertical mullion lines every ~160px + one horizontal transom;
  sky/tarmac visible between panes; floor = dark rect with elliptical light pools.
- **Palace/temple facade**: central dome (path arc) + flanking smaller domes, arched
  openings (rect + semicircle top), flag pole, floodlight glows at base.
- **Stone chariot (Hampi-style)**: platform rect, 4 column rects, hexagonal roof polygon,
  finial circle — pure silhouette against sunset sky.
- **Hills**: 2-3 overlapping quadratic-curve paths, lighter with distance; mist = white
  rects `opacity=0.15-0.3` banding across valleys.
- **Departure board (in-world object)**: dark rounded-rect bezel with corner screws,
  header row, city rows with values; highlight target row in amber + glow.

## Lighting recipes

- Sun/glow: `<radialGradient>` circle, e.g. stop0 `#ffd9a0` opacity .9 → stop1 transparent.
- Window glow at night: amber rects + one big soft radial behind the building.
- Long shadows: skewed dark polygons from figures toward camera-away from key light.
- Vignette: full-canvas rect with radial gradient transparent center → `#000` edges, opacity .35.

## Python generator pattern

Dense repetitive elements are painful to hand-type and error-prone. Write one script that
emits all scene SVGs with helpers:

```python
def person(x, y, s=1.0, fill="#0b1622", walking=False): ...
def starfield(n, seed=7): ...          # deterministic random dots
def window_grid(x, y, cols, rows, lit=0.4): ...
def bulb_string(x1, y1, x2, y2, n): ...  # catenary approx + glow circles
```

Use `random.Random(seed)` for reproducibility. Keep every scene function independent.

## Verify before build (MANDATORY)

Render all scenes, then montage them into ONE contact sheet — a single image is far cheaper
and more consistent for the vision model than N separate calls:

```bash
python3 -c "import cairosvg,glob; [cairosvg.svg2png(url=f, write_to=f.replace('.svg','.png'), output_width=270, output_height=480) for f in sorted(glob.glob('scene_*.svg'))]"
# PIL: paste PNGs into a cols x rows grid -> contact_sheet.png
```

Route the critique to a vision-capable model. If the chat model serving `vision_analyze` is
text-only, use the `agy` CLI (agy-vision skill). The image `@path` MUST go INSIDE the `-p`
prompt string — agy takes no positional args and rejects a trailing `@file`:
`agy --dangerously-skip-permissions -p "...critique each scene 1-N... @contact_sheet.png"`.
Ask for a per-scene one-line verdict restricted to CRITICAL defects only (unreadable/clipped/
overlapping text, invisible subject, blank or broken background, unrecognizable landmark,
floating/disconnected elements); minor style nits are noise. Fix flagged scenes, re-render
just those, then re-QA with a NARROWED prompt naming only the failed scenes and their
intended fixes (full-sheet re-QA wastes a round on already-passing frames). Repeat up to
3 rounds — expect seated-figure and grounding issues on the first pass. Re-check items the
fix touched: contrast against the local gradient band, glyph rendering (no tofu boxes),
and that every referenced gradient id is defined in that SVG's own `<defs>`.

## DO / DON'T

- DO keep ≤ 3 value groups per layer (dark silhouette / mid tone / light) — flat
  cinematic poster style beats fake photorealism in SVG.
- DO crop foreground elements at frame edges (figure half out of frame) for depth.
- DON'T put faces, teeth, or hands in detail — silhouettes only.
- DON'T exceed ~25 words of on-screen text per scene.
- DON'T let subjects float: every landmark base must meet the horizon/skyline, and every
  seated figure needs torso-into-seat + thigh + shin + foot with a floor shadow — disconnected
  shapes read as broken visuals in QA. Also keep directional light effects on ONE side only
  (e.g. a phone's screen glow cone belongs behind the dark back, on the owner's side only).
- DO author the generator so each scene is an independent function; when QA flags scene N,
  rewrite just that function in a small fix script importing the original helpers — don't
  regenerate everything.