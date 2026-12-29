# SVG Design Guide — Podcast Scene Cards

Practical rules for hand-authoring 1920x1080 podcast scene SVGs that render cleanly
through cairosvg and read instantly on a phone screen.

## Canvas & palettes

Every scene SVG starts with:

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1920 1080" width="1920" height="1080">
```

Use a dark background gradient plus one accent color per theme. Three named palettes:

| Palette | bg gradient (top -> bottom) | Accent | Accent light | Secondary text |
|---------|------------------------------|--------|--------------|----------------|
| **midnight/ocean** | `#0c2340` -> `#1a5276` | `#2980b9` | `#5dade2` | `#bdc3c7` |
| **sunset** | `#2d1b4e` -> `#6b2fa0` | `#e74c3c` | `#f1948a` | `#d5b8ff` |
| **forest** | `#1a2e1a` -> `#22553d` | `#27ae60` | `#82e0aa` | `#a3c9b6` |

Text is always white (`#ffffff`) or the palette's secondary text color. High contrast,
always. Declare gradients in `<defs>`:

```xml
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#0c2340"/>
    <stop offset="1" stop-color="#1a5276"/>
  </linearGradient>
</defs>
<rect width="1920" height="1080" fill="url(#bg)"/>
```

## Layout recipes

### (a) TITLE card — big headline + subtitle + accent bar

```xml
<rect x="810" y="470" width="300" height="8" rx="4" fill="#2980b9"/>
<text x="960" y="430" font-family="Helvetica, Arial, sans-serif" font-size="96"
      font-weight="bold" fill="#ffffff" text-anchor="middle" letter-spacing="2">Episode Title</text>
<text x="960" y="560" font-family="Helvetica, Arial, sans-serif" font-size="40"
      fill="#bdc3c7" text-anchor="middle">A short explainer</text>
```

### (b) BIG STAT — huge number center, label below

```xml
<text x="960" y="560" font-family="Helvetica, Arial, sans-serif" font-size="240"
      font-weight="bold" fill="#5dade2" text-anchor="middle">87%</text>
<text x="960" y="660" font-family="Helvetica, Arial, sans-serif" font-size="44"
      fill="#ffffff" text-anchor="middle">of developers already ship with AI</text>
```

### (c) POINT card — geometric shape + heading + 2-3 short lines

```xml
<circle cx="960" cy="250" r="48" fill="none" stroke="#2980b9" stroke-width="6"/>
<circle cx="960" cy="250" r="18" fill="#5dade2"/>
<text x="960" y="420" font-family="Helvetica, Arial, sans-serif" font-size="64"
      font-weight="bold" fill="#ffffff" text-anchor="middle">Faster iteration</text>
<text x="960" y="510" font-family="Helvetica, Arial, sans-serif" font-size="38"
      fill="#bdc3c7" text-anchor="middle">Ship small, learn fast</text>
<text x="960" y="575" font-family="Helvetica, Arial, sans-serif" font-size="38"
      fill="#bdc3c7" text-anchor="middle">Cut review loops in half</text>
```

(Other shapes that read well: `<rect>` with `rx`, `<polygon>` triangles, thick `<line>`.)

### (d) QUOTE — large quote glyph + quote text + attribution

```xml
<text x="960" y="300" font-family="Helvetica, Arial, sans-serif" font-size="200"
      fill="#2980b9" text-anchor="middle">&#8220;</text>
<text x="960" y="480" font-family="Helvetica, Arial, sans-serif" font-size="52"
      fill="#ffffff" text-anchor="middle">The best tool is the one you finish with.</text>
<text x="960" y="600" font-family="Helvetica, Arial, sans-serif" font-size="34"
      fill="#bdc3c7" text-anchor="middle">&#8212; Jane Doe</text>
```

### (e) COMPARISON — two columns

```xml
<line x1="960" y1="240" x2="960" y2="840" stroke="#ffffff30" stroke-width="2"/>
<text x="480" y="300" font-family="Helvetica, Arial, sans-serif" font-size="52"
      font-weight="bold" fill="#f1948a" text-anchor="middle">Before</text>
<text x="480" y="390" font-family="Helvetica, Arial, sans-serif" font-size="36"
      fill="#ffffff" text-anchor="middle">Weeks of setup</text>
<text x="1440" y="300" font-family="Helvetica, Arial, sans-serif" font-size="52"
      font-weight="bold" fill="#82e0aa" text-anchor="middle">After</text>
<text x="1440" y="390" font-family="Helvetica, Arial, sans-serif" font-size="36"
      fill="#ffffff" text-anchor="middle">Minutes to first draft</text>
```

### (f) CLOSING — thank you + handle

```xml
<rect x="810" y="480" width="300" height="8" rx="4" fill="#27ae60"/>
<text x="960" y="440" font-family="Helvetica, Arial, sans-serif" font-size="88"
      font-weight="bold" fill="#ffffff" text-anchor="middle">Thanks for listening</text>
<text x="960" y="570" font-family="Helvetica, Arial, sans-serif" font-size="40"
      fill="#a3c9b6" text-anchor="middle">@yourhandle</text>
```

## Text rules

- Font sizes: headlines **72-96px**, body **36-44px**, big stats **180-240px**.
- Line spacing: use ~1.4x font size between stacked `<text>` baselines (e.g. 40px body
  text -> 56-64px vertical gaps). One `<text>` element per line — no auto-wrapping in SVG.
- Max chars per line: **~60** at body size, fewer at headline size. Max **8 lines** on screen.
- Escape special characters: `&amp;` `&lt;` `&gt;` (and prefer numeric entities like
  `&#8220;` for curly quotes / em dashes).
- Use `text-anchor="middle"` at `x="960"` for centered layouts — it survives font
  metric differences gracefully.
- Headlines: `letter-spacing="2"` to `4` is fine; more than that risks overflow.
- Always set `font-family="Helvetica, Arial, sans-serif"` explicitly on every `<text>`.

## DO / DON'T

**DO**
- Simple geometric shapes (circles, rounded rects, lines, polygons).
- Gradients via `<defs><linearGradient>` referenced with `fill="url(#id)"`.
- Legible real `<text>` — crisp, selectable-quality rendering at any zoom.

**DON'T**
- Decorative clutter — every element should earn its pixels.
- Tiny text (under ~32px) — it disappears on mobile.
- More than ~40 words on screen total. The narration carries the detail.
- Emoji — cairosvg has font gaps and renders them as blank boxes or tofu. Also avoid arrows
  (`&#8594;`) — they render as missing-glyph boxes too. Safe: bullets (`&#8226;`), check marks
  (`&#10003;`), quotes (`&#8220; &#8221;`), em dash (`&#8212;`). For directional meaning use
  drawn polygons or the word "to" instead.

## Complete worked example — title card

```xml
<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1920 1080" width="1920" height="1080">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#0c2340"/>
      <stop offset="1" stop-color="#1a5276"/>
    </linearGradient>
  </defs>
  <rect width="1920" height="1080" fill="url(#bg)"/>
  <circle cx="960" cy="300" r="60" fill="none" stroke="#2980b9" stroke-width="6"/>
  <circle cx="960" cy="300" r="22" fill="#5dade2"/>
  <text x="960" y="520" font-family="Helvetica, Arial, sans-serif" font-size="92"
        font-weight="bold" fill="#ffffff" text-anchor="middle"
        letter-spacing="3">THE AI BUILD WEEK</text>
  <rect x="810" y="580" width="300" height="8" rx="4" fill="#2980b9"/>
  <text x="960" y="680" font-family="Helvetica, Arial, sans-serif" font-size="42"
        fill="#bdc3c7" text-anchor="middle">How small teams shipped in seven days</text>
  <text x="960" y="960" font-family="Helvetica, Arial, sans-serif" font-size="30"
        fill="#5dade2" text-anchor="middle" letter-spacing="6">EPISODE 12</text>
</svg>
```
