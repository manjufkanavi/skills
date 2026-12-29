# Troubleshooting

## Setup / environment
- **Kokoro load error** → weights missing: `bash scripts/setup.sh` copies
  `assets/kokoro/*` from a local source or downloads voices from HF.
- **`kokoro_onnx` import error** → package name is `kokoro-onnx` (pip) /
  `kokoro_onnx` (import). On a machine without the skill .venv, produce.py
  falls back to system python3 if it has kokoro_onnx.
- **`npx not found`** → install Node.js (`brew install node`); Remotion
  rendering requires npx on PATH.

## TTS
- **510-phoneme limit** → lines >~400 chars must be split (produce.py does this
  at 300 chars). If you write custom TTS, split at sentence boundaries first.
- **chipmunk voice** → that is `speed < 0.9`. Keep 0.95–1.05.
- **wrong voice embedding rank** → pass voice NAME strings, not embeddings,
  unless you know the (1,256) shape rule.
- **monotone** → add prosody (speed 0.95 + pause_before_ms 250 on emphasis
  lines) or a second voice. Flat 1.0 everywhere = the old boring pipeline.

## Remotion
- **`scenes.tsx is missing export: X`** → an export name doesn't match a
  scene id in script.json (case-sensitive). Fix the export, re-run.
- **render hangs / first run slow** → `npx remotion render` downloads the
  headless browser once per app scaffold; subsequent runs are fast. npm
  install also runs once per project (work/remotion-app/node_modules).
- **text clips or wraps in CodeCard** → lines >~48 chars; split the line.
- **animation stutters or looks random between runs** → you used
  Math.random/Date.now/CSS transitions; everything must be a pure function
  of the frame (interpolate/spring/useCurrentFrame).
- **scene too short (black tail)** → shouldn't happen: produce.py sizes
  frames from measured TTS duration (ceil). If align logs a push-in tail,
  your scene content ended early — extend the last visual's hold.
- **qh too slow** → iterate at ql; render qm for delivery.

## ffmpeg
- **player freezes after scene 1** → you `-c copy`'d clips with mismatched
  SPS/PPS. Re-encode every concat (produce.py always does).
- **audio/video out of sync after padding** → use the push-in tail
  (produce.py); never mix `-shortest` with padded clips of different rates.
- **loudness spikes** → one-pass loudnorm can pump; if the critic's loudness
  check fails, re-run produce with `--no-music` and mix a flat pad at −28 dB.
- **403 from TinyFish** → rate limit: 60 s wait, one retry (research.py does
  this). Never parallelize.

## Critic failures (how to iterate)
- `hook_strength` FAIL → rewrite the hook from a DIFFERENT hook type (03-engagement).
- `pacing_variance` FAIL → change 2–3 duration_targets so no two adjacent match.
- `rehook_density` FAIL → add a question/twist line in the two longest scenes.
- `open_loops` FAIL → every opened loop needs a later scene that pays it off.
- `word_budget` FAIL → cut the longest lines first (they are usually the boring ones).
- `no_dead_zones` (media) FAIL → your scene had a long static window; add
  motion (SceneShell drift helps, but stagger element reveals across the
  whole scene so something changes every few seconds).
- Two consecutive FAIL rounds on the same check → relax deliberately: fix the
  two worst, document the rest in the run summary. Do not loop forever.

## Git / skills repo
The skills repo default branch is `main`. Push with `git push origin HEAD`
(NOT origin/master). Stage only the paths you changed — the working tree has
unrelated curator drift.
