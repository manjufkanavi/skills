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
- Present the resulting topic list to the user and **WAIT for them to pick one**.
  Never auto-pick a topic on the user's behalf.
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

### 4. Cinematography pass

Act as a visual storyteller. Split the script into **6-10 scenes** (for 2 minutes).
For EACH scene, write a row in a scene-plan table:

| Scene # | Visual type | On-screen text vs spoken narration | Timing |
|---------|-------------|-------------------------------------|--------|
| 1 | title card | headline only / hook sentence | 0:00-0:12 |
| 2 | big stat | "4.2x" + label / beat 1 opening | 0:12-0:30 |

Visual types: hero illustration / big stat / comparison / timeline / quote card /
point card / title / closing.

Rules:
- The visual must **MATCH the narration beat playing at that moment**.
- Sequence so visuals advance the story; **never repeat the same layout twice in a row**.
- Keep on-screen text minimal (the narration carries the detail).

### 5. SVG generation

Hand-author one SVG file per scene (`scene_01.svg` ... ) in a work dir, e.g.:
```bash
mkdir -p ~/.hermes/cache/scratch/svg-podcast-<slug>/
```

Follow `references/svg-design-guide.md` for palettes, layout recipes, and a worked example.

Critical rules:
- `viewBox="0 0 1920 1080"` on every SVG.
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
  All overridable at top level.

## Voices

See the `kokoro-tts` skill for the full voice table (`--list-voices`). Safe recommendations:
`af_bella` (warm female, default), `af_heart` (soft female), `am_adam` (steady male).

## Pacing tips

- Speed 0.95 ≈ 140-150 wpm; budget ~7.5s per 18-19 spoken words.
- Target 6-10 scenes for 2 minutes → ~12-20s per scene → ~45-65 words of narration per scene.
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
- **Scene count**: keep total scenes 6-10 for a 2-minute video. Fewer = static-feeling;
  more = frantic and each scene gets too short.
- **Missing assets**: if the MP4 comes out silent, check that Kokoro assets exist under
  `~/.hermes/skills/voice-bridge/assets/` (model.onnx + voices-v1.0.bin).
