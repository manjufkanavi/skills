---
name: wan22-ti2v-mlx
description: Use Wan2.2 TI2V-5B for T2V and I2V on Mac Studio MLX.
---

# Wan2.2 TI2V-5B on MLX (Mac Studio)

## When to use
Apple Silicon video generation: text-to-video and image-to-video in one 5B model.

## Prerequisites
- macOS Apple Silicon (M1+), 32 GB+ unified RAM (64 GB recommended).
- ffmpeg, uv.
- mlx-video: `source ~/wan22-runs/.venv/bin/activate && uv pip install git+https://github.com/Blaizzy/mlx-video.git`
- Weights (8-bit q8, Apache-2.0): `Anes1032/Wan2.2-TI2V-5B-mlx-q8` in `~/.lmstudio/models/Wan2.2-TI2V-5B-mlx-q8/` (≈19 GB).

## Where things live
- Working dir: `~/wan22-runs/` (venv + outputs + images/)
- Venv: `~/wan22-runs/.venv`
- Weights: `~/.lmstudio/models/Wan2.2-TI2V-5B-mlx-q8/`

## Quick start
```bash
source ~/wan22-runs/.venv/bin/activate

# T2V — 5 s at 24 fps (121 frames)
python -m mlx_video.models.wan_2.generate \
  --model-dir ~/.lmstudio/models/Wan2.2-TI2V-5B-mlx-q8 \
  --prompt "<scene description>" \
  --width 1280 --height 704 \
  --num-frames 121 \
  --steps 20 --guide-scale 5.0 --seed 42 \
  --output-path ~/wan22-runs/out_t2v.mp4

# I2V — same, with the input image
python -m mlx_video.models.wan_2.generate \
  --model-dir ~/.lmstudio/models/Wan2.2-TI2V-5B-mlx-q8 \
  --image ~/wan22-runs/images/cat.png \
  --prompt "<motion description>" \
  --width 1280 --height 704 \
  --num-frames 121 \
  --steps 20 --guide-scale 5.0 --seed 42 \
  --output-path ~/wan22-runs/out_i2v.mp4
```

## Rules / gotchas
- Frame count must be 4n+1 (121 = 5 s at 24 fps; config sample_fps=24). Width/height divisible by 32.
- Output is 24 fps MP4. Defaults: steps=40, guide-scale=5.0, shift=5.0; 20 steps ≈ 2× speed.
- Serialize generations; run in background (background=true + notify=true), expect ~30–60 min for 121-frame clips.
- Smoke test first (512×512, 5 frames, 2 steps, ~40 s) then the real clip.
- If OOM/stall: drop resolution, then frames, then steps. Do NOT use `--lowvram` (no effect on Apple Silicon).
- hf-fast-download: `~/.hermes/skills/machine-learning/hf-fast-download/scripts/hf_fast_download.sh Anes1032/Wan2.2-TI2V-5B-mlx-q8`

## 5-second recipe
T2V: 1280×704, 121 frames, 20 steps, guide 5.0, seed 42. I2V: same + `--image <start.png>`.

## Sources
- [Blaizzy/mlx-video](https://github.com/Blaizzy/mlx-video)
- [Anes1032/Wan2.2-TI2V-5B-mlx-q8](https://huggingface.co/Anes1032/Wan2.2-TI2V-5B-mlx-q8)
- [Wan-AI/Wan2.2-TI2V-5B](https://huggingface.co/Wan-AI/Wan2.2-TI2V-5B) (Apache-2.0)
