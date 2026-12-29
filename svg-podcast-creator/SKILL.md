---
name: svg-podcast-creator
description: Use when asked to make an SVG podcast video. Topic -> script -> SVG scenes -> Kokoro -> MP4.
---

# SVG Podcast Creator

Turn a topic into a ~2-minute narrated podcast video: researched script, hand-authored SVG
scene cards, Kokoro TTS narration, and one MP4 where each scene displays for exactly the
duration of its narration (crossfades between scenes). This skill orchestrates existing
skills plus the bundled `scripts/build_podcast.py`.

## End-to-end workflow (agent steps)

### 1. Topic intake

The user gives either a **direct topic** or a **category** ("something about AI", "tech").

- If a category is given: run the whats-trending fetcher or equivalent Google
  Trends/News RSS search:
  ```bash
  python3 ~/.hermes/skills/whats-trending/scripts/trending.py --output <dir>
  ```
- Curate the raw results down to **3-4 podcast-worthy angles**: drop accidents, deaths,
  political fights, and price/gold-rate items; recast the rest as explainer framings
  ("X ranks #3 in Y — what's driving it"). Raw headlines are news, not story arcs.
- Present the curated options via `clarify` (single-select — renders as tappable
  buttons on Telegram) and **WAIT for the user to pick one**.
  Never auto-pick a topic on the user's behalf.
- Note: the fetcher writes per-category files (e.g. `karnataka_trends.json`,
  `<category>_dork_trends.json`); parse each file's `trends[].title` list.
- If a direct topic was given, proceed to step 2.

### 2. Deep research

Follow the `deep-research` skill's **lean path** on the chosen topic: batched
web_search/web_extract calls, or its `run_lean_fetch.py` runner. Goal: grounded facts,
numbers, and quotes — enough material for a 2-minute script. Keep it proportionate:
~4-8 searches total, not a full 80-page research run.

### 3. Script authoring

Write a ~2-minute podcast script: **280-320 words** at Kokoro speed 0.95 (~140-150 wpm).

Structure:
1. **Hook** — 1-2 sentences that grab attention.
2. **3-5 content beats** — each beat = one fact/story/argument.
3. **Takeaway/close** — one clear closing line.

Conversational spoken tone: short sentences, commas and ellipses for pauses.
Write what a host would *say*, not what an article would *read*.
Spell out numbers in words ("eight hundred thirty thousand", "nineteen percent") —
TTS reads digit strings inconsistently; keep digits only for the SVG on-screen text.

### 4. Cinematographer + prompt-engineer pass (MANDATORY, before any SVG)

Act as a movie cinematographer AND prompt engineer. First pick the **aspect ratio**:
default landscape `1920x1080`; for Instagram/TikTok/Reels use vertical `1080x1920` (ask if
ambiguous, else follow the user's platform mention). Then split the script into **10-50
scenes** — short cinematic beats, never a slideshow: landscape explainers run 6-10 scenes
(~12-20s each); vertical reels run 20-40 scenes (~3-8s each, one spoken sentence per scene).
Write `scene-prompts.md` in the work dir FIRST. For EACH scene write a full
cinematography prompt:

```
Scene N (MM:SS-MM:SS) — [scene title]
SHOT:      wide / medium / close-up / aerial / low-angle / over-the-shoulder
SUBJECTS:  who or what is in frame, and what they are DOING (action verbs)
SET:       location, era, weather, key props
LIGHTING:  time of day, key light direction, glow sources, shadow length
PALETTE:   2-3 dominant colors (atmospheric, e.g. dawn peach, night indigo)
DEPTH:     foreground / midground / background elements (min 3 layers)
ON-SCREEN: only if essential (sign text, one stat caption); narration carries detail
```

Default visual mode is **cinematic narrative illustration** — a realistic scene a viewer
could screenshot from a film (traveler in an airport arrival hall, crowd at a palace gate,
plane descending over city lights). Typography cards (title/stat/quote layouts from
`references/svg-design-guide.md`) are accents INSIDE scenes or last-resort fallback only —
never the whole video.

Rules:
- The visual must MATCH the narration beat playing at that moment.
- Vary shot type and location across scenes; never two same-composition scenes in a row.
- Every scene needs parallax depth: distinct foreground silhouette, midground subject,
  background sky/setting.
- Characters are dark silhouettes with rim light — readable, never uncanny.

### 5. SVG generation

Hand-author one SVG file per scene (`scene_01.svg` ... ) in a work dir, e.g.:
```bash
mkdir -p ~/.hermes/cache/scratch/svg-podcast-<slug>/
```

Build each scene as a layered movie frame per `references/cinematic-scenes.md` (letterbox
bars, sky gradient, skylines/landmarks, silhouette characters, glow lighting). Dense
repeated elements (windows, stars, crowds, light bulbs) are best emitted by a small Python
generator script rather than hand-typed.

After generating, run the **vision QA loop before building** (see "Verify before build" in
`references/cinematic-scenes.md` and the scored rubric + mechanical checks in
`references/pixel-perfect-svg.md`): render all SVGs to PNGs, montage into one contact sheet,
and have a vision-capable model critique every frame with a numeric score (accept >= 8/10,
no critical defect; max 3 critique-refine rounds); fix defects and re-verify. Check the
chat model's vision support first — if it is text-only, route QA through the `agy` CLI
(agy-vision skill); do not skip QA because the default tool errored.
Also follow `references/svg-design-guide.md` for the hard rendering rules:
- `viewBox` must match the chosen aspect on EVERY SVG: landscape `0 0 1920 1080`, Instagram
  vertical `0 0 1080 1920`. Set `width`/`height` in scenes.json to match the SVGs.
- **ALL text as real `<text>` elements** — never paths, never rasterized text.
- Simple, minimal compositions; high contrast.
- Escape `&`, `<`, `>` in text content (`&amp;`, `&lt;`, `&gt;`).
- Only generic font families: `font-family="Helvetica, Arial, sans-serif"`.
- **No external resources**: no remote images, no linked stylesheets, no `<image>` tags,
  no scripts. cairosvg renders fully self-contained SVGs only.

### 6. Build

Write `scenes.json` next to the SVGs (see schema below), then run:
```bash
python3 ~/.hermes/skills/svg-podcast-creator/scripts/build_podcast.py \
  --scenes scenes.json --output <slug>.mp4
```

Verify before delivery:
- The MP4 exists.
- `ffprobe` reports **both** video and audio streams, duration ~120s +/- 20%.
```bash
ffprobe -v error -show_entries stream=codec_type -of csv <slug>.mp4
ffprobe -v error -show_entries format=duration -of csv <slug>.mp4
```

### 7. Delivery

Send via Telegram. Final message = one-line summary + the media directive on its own line:
```
Here's your podcast: <one-line summary>
MEDIA:/absolute/path/to/<slug>.mp4
```

## Scenes JSON schema

```json
{
  "title": "Podcast Title",
  "voice": "af_bella",
  "speed": 0.95,
  "width": 1920,
  "height": 1080,
  "transition_duration": 0.6,
  "padding_per_scene": 0.4,
  "duration_per_scene": 4.0,
  "scenes": [
    {"svg": "scene_01.svg", "narration": "Text spoken during this scene."},
    {"svg": "scene_02.svg"}
  ]
}
```

- `svg` paths are resolved relative to the scenes.json location (absolute paths also work).
- A scene with missing/empty `narration` shows silently for `duration_per_scene` seconds
  (default 4.0) — use sparingly, e.g. a breathing-room visual break.
- Defaults: voice `af_bella`, speed 0.95, 1920x1080, transition 0.6s, padding 0.4s.
  All overridable at top level. For Instagram vertical set `"width": 1080, "height": 1920`
  and author every SVG with `viewBox="0 0 1080 1920"`. With 20-40 scenes consider
  `transition_duration: 0.4` and `padding_per_scene: 0.3` so cuts stay snappy.

## Voices

See the `kokoro-tts` skill for the full voice table (`--list-voices`). Safe recommendations:
`af_bella` (warm female, default), `af_heart` (soft female), `am_adam` (steady male).

## Pacing tips

- Speed 0.95 ≈ 140-150 wpm; budget ~7.5s per 18-19 spoken words.
- Landscape explainer: 6-10 scenes, ~45-65 words per scene. Vertical reel: 20-40 scenes,
  ONE short sentence (5-13 words) per scene — the script is written scene-by-scene from the start.
- Add `padding_per_scene` (0.3-0.6s) so scenes don't snap-cut off the last word.
- Longer sentences in the script = longer scenes automatically; the builder sizes each
  scene's video from measured audio duration.

## Pitfalls

- **Kokoro 510-phoneme segment limit**: long narration must be split; the builder splits at
  sentence boundaries with a 380-char safety margin. Don't feed single >380-char segments
  through other Kokoro tools without splitting.
- **cairosvg needs self-contained SVGs**: no CSS classes from external stylesheets, no
  `<image>` with remote URLs, no web fonts. Inline all styling; use generic families only.
- **xfade offset math**: each crossfade consumes overlap; total video duration =
  sum(scene durations) - (N-1) x transition_duration. The builder handles this; if you
  hand-roll ffmpeg, offsets accumulate prior transitions.
- **Text overflow in SVG**: keep lines <= ~60 chars and <= 8 lines per text block.
  Widen `letter-spacing` carefully on headlines — it pushes lines off-canvas.
- **Scene count**: 6-10 for a landscape 2-min video; 10-50 allowed overall — vertical reels
  shine at 20-40. Below ~6 feels static; above ~50 each scene becomes a flash frame.
- **Missing assets**: if the MP4 comes out silent, check that Kokoro assets exist under
  `~/.hermes/skills/voice-bridge/assets/` (model.onnx + voices-v1.0.bin).
- **Every SVG declares ALL gradients it references in its own `<defs>`**: a scene that fills
  `url(#dawn)` must define `dawn` in that file — a missing def renders a black/blank
  background. In generators, pass the needed gradient constants into every scene's defs.
- **No dark-on-dark**: silhouetted subjects over same-value backgrounds vanish (plane vs night
  sky, cyclist vs hill). Give dark subjects a rim-light stroke, a lighter fill value, or a
  bright backing shape; never place dark text on a dark gradient band.
- **Captions need a scrim**: bottom stat captions over figures/texture become unreadable —
  always back them with a dark rounded rect (`opacity≈0.6`).
- **Narration↔visual alignment drift**: when scenes get reordered or inserted, scenes.json
  narration silently misaligns with the visuals. Re-read the pairing (scene number → intended
  beat → narration) after ANY reorder, before building.
- **Audio/video timing drift**: xfade makes scene i's visual start at
  sum(durations[:i]) - i*trans. The builder places each narration at that exact time;
  if you hand-roll ffmpeg, NEVER concatenate TTS chunks back-to-back while crossfading
  video — visuals drift ahead of audio by i * transition_duration (the classic
  "image and voice don't match" bug). Verify by extracting a mid-video frame + audio
  snippet and confirming they correspond.
