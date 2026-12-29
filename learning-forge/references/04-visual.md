# Stage 4 — Visual direction (Remotion)

## Stack rules
- One file `projects/<slug>/scenes.tsx`; one exported React component per
  scene, export name == scene id in script.json. produce.py copies it into
  the scaffolded app and renders each scene as its own composition.
- Each component signature: `export const Scene01_Hook: React.FC<SceneProps> =
  ({timings}) => ...` — `timings` is `[{start, end, text}]` in SECONDS,
  measured from the actual TTS audio. Animate against `useSec()`, never
  against hardcoded guesses.
- Import the shared kit from `./theme`: palette `C`, `MONO`, `SceneShell`,
  `Card`, `Chip`, `CodeCard`, `Heading`, `useSec`, `reveal`, `usePop`,
  `lineStart`. SceneShell already provides the dark bg + ambient drift
  (satisfies the no-dead-zone rule for free).
- Text-only scenes. No external fonts/images/network — system monospace only.
  Keep every line <= ~48 chars so CodeCard never wraps.

## Palette (shared constants in theme.tsx)
| role | color | use |
|---|---|---|
| BG | #1C1C1C | every scene (SceneShell) |
| CYAN | #58C4DD | primary / structure |
| GREEN | #83C167 | correct / working state |
| YELLOW | #FFFF00 | the hero / aha element |
| RED | #FF6B6B | errors, breaks, traps |
| LIGHT | #EEEEEE | code text |
| MIDGRAY | #BBBBBB | captions, secondary labels |
| DIM | #555555 | structural elements at low opacity |

**One accent per idea.** When a beat introduces a new concept, it gets the
accent color; previous concepts drop to MIDGRAY/DIM. This is how the eye knows
what just changed.

## Typography
- Monospace ONLY (Menlo via theme.MONO). Sizes at 720p: Title 56 BOLD ·
  Heading 40 · Body 28 · Code 26 · Label 22 · Caption 18. Floor: 16.
- Scale sizes with composition height if you support qh (theme defaults are
  tuned for 720p; multiply by 1.5 for 1080p60 masters).

## Timing model (the important part)
- `const t = useSec()` — seconds since scene start.
- `reveal(t, lineStart(props, i))` → 0..1 fade/slide for line i's visual.
- `usePop(t0)` → spring scale-in for chips/badges/stamps.
- Stagger within a line: `reveal(t, t0 + k*0.4)` for the k-th sub-element.
- Line visuals should ENTER on their line's `start` and stay visible until
  replaced — narration drives the pacing, not the other way round.

## Opacity layering (directs attention)
- primary elements 1.0 · contextual 0.4 · structure 0.15
- never show everything at full brightness; the brightest thing on screen is
  always the thing being spoken about. Use inline `opacity={...}` multipliers.

## Containment (never clip)
- Text lives in flex containers with generous padding; CodeCard uses
  `whiteSpace: pre` — so keep lines short instead of letting them wrap.
- Long lists: constrain with `maxWidth` + centered flex column.
- Edge text: >= 48px from screen edge (SceneShell content is centered; add
  your own padding wrappers when absolutely positioning).

## Remotion gotchas (these WILL bite you)
- Never use CSS transitions/keyframes or `Date.now()`/`Math.random()` —
  rendering must be a pure function of the frame. Use `interpolate`, `spring`,
  `useCurrentFrame`, `useVideoConfig`.
- `transitionSpring`/`Sequence` from a parent are NOT available inside a
  scene composition; each scene owns its full timeline from frame 0.
- Props validation: keep `SceneProps` loose (`timings?`) — produce.py injects
  `defaultProps={{timings}}`; missing timings must fall back gracefully
  (`lineStart` does).
- Emoji/special glyphs may miss in headless Chrome — prefer ASCII + the
  palette colors for emphasis (✓ ✗ → render as colored text, fine; exotic
  emoji → not).
- Deterministic only: no network fetches at render time (fonts, images).

## Per-scene variation (boring = same layout twice)
Vary across scenes: dominant color, layout (left/right/center/triadic),
entry animation (pop / slide-up / fade / stamp-slam), density. Two consecutive
scenes with the same layout AND same dominant color is a FAIL.

## Staging the aha moment
- The hero element enters with `usePop` in the ACCENT color, then holds —
  the viewer needs ~2 s of stillness after a reveal. Never cut the aha.
  (SceneShell's ambient drift keeps the frame alive during the hold.)
- Morph between related states by cross-fading two absolutely-positioned
  cards (`reveal` out + `reveal` in, overlapped ~0.4 s). Morphs sell
  "this IS that".
- Errors: RED burst = quick scale pulse (`1 + 0.08*sin` over 0.5 s) + the
  error text in a red Card. Recovery: the same card flips to GREEN. Color
  state is semantic.

## Transitions
Scenes are separate compositions stitched by produce.py — hard cuts between
scenes are the norm and pass the critic (scene-change events). Within a
scene, keep element exits fast (~0.3 s fades).

## Subtitles in-video
produce.py emits the full SRT next to final.mp4; in-video captions are an
optional second safety net. If you add them, render `timings[i].text` in a
bottom band keyed to the same `useSec()` clock.