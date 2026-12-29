---
name: remotion-video
description: Create rendered MP4 videos with Remotion (create-video CLI).
---

# Remotion Video Workflow

Programmatic video creation with React. Free for individuals/teams ≤3, no API token.

## Workflow
1. Scaffold (from ~/, NOT inside a git repo — `--yes` fails there):
   `npx create-video@latest --yes --blank <dir>`
2. Replace `src/Composition.tsx` (must export a `<Composition id=... component=... durationInFrames fps width height>` wrapper) and point `src/Root.tsx` at it.
3. Verify compile + list comps: `npx remotion compositions src/index.ts` (first run downloads Headless Shell automatically).
4. Render: `npx remotion render src/index.ts <CompId> out/name.mp4` (1080p30, ~1800 frames ≈ a few minutes on Apple Silicon; set terminal timeout 600).
5. Verify: `ffprobe -show_entries format=duration`, extract frames (`ffmpeg -ss T -i out.mp4 -frames:v 1 f.png`), QA legibility via agy vision (vision_analyze's default model may be text-only — see agy-vision skill).

## Pitfalls
- Scene timing: use `<Sequence from={sec*FPS} durationInFrames={...}>`; keep per-scene frame counters local.
- System fonts only (Menlo/-apple-system) — avoids network font loads during render.
- Typing effect: interpolate revealed-char count over total chars, slice lines by budget.
- write_file refuses to overwrite scaffolded Composition.tsx until read_file'd once.
- Project lives at ~/local-llm-demo (reusable); outputs in out/.
