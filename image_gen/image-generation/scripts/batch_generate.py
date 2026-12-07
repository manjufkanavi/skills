#!/usr/bin/env python3
"""Batch-generate images for a list of items via mflux FLUX.2 Klein 4B.

Reads a prompts file (one `Name|prompt` per line), slugifies each name, and
generates one PNG per item using the mflux CLI. Intended for long runs —
best started with `terminal(background=true, notify=true)` so you are not
blocked waiting for every image.

Usage:
    python3 scripts/batch_generate.py --prompts prompts.txt --outdir ./out \
        --width 1024 --height 768 --steps 4 --seed 42 --quantize 8
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path


def slugify(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]", "_", name.strip())


def parse_prompts(path: Path) -> list[tuple[str, str]]:
    items = []
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "|" not in line:
            print(f"skip (no '|'): {line}", file=sys.stderr)
            continue
        name, prompt = line.split("|", 1)
        name, prompt = name.strip(), prompt.strip()
        if name and prompt:
            items.append((name, prompt))
    return items


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompts", required=True, help="Path to prompts file (Name|prompt per line)")
    ap.add_argument("--outdir", required=True, help="Output directory (created if missing)")
    ap.add_argument("--width", type=int, default=1024)
    ap.add_argument("--height", type=int, default=768)
    ap.add_argument("--steps", type=int, default=4)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--quantize", type=int, default=8)
    ap.add_argument("--model", default="flux2-klein-4b")
    args = ap.parse_args()

    prompts_path = Path(args.prompts)
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    items = parse_prompts(prompts_path)
    if not items:
        print("No usable prompts found in", prompts_path, file=sys.stderr)
        return 1

    failed = []
    for i, (name, prompt) in enumerate(items, 1):
        slug = slugify(name)
        out = outdir / f"{slug}.png"
        print(f"[{i}/{len(items)}] generating {name} -> {out.name}", flush=True)
        cmd = [
            "mflux-generate-flux2",
            "--model", args.model,
            "--prompt", prompt,
            "--steps", str(args.steps),
            "--seed", str(args.seed),
            "--width", str(args.width),
            "--height", str(args.height),
            "--quantize", str(args.quantize),
            "--output", str(out),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        tail = (result.stdout + "\n" + result.stderr).strip().splitlines()[-3:]
        print("\n".join(tail), flush=True)
        ok = result.returncode == 0 and out.exists() and out.stat().st_size > 0
        if not ok:
            print(f"  FAIL: {name} (exit={result.returncode})", file=sys.stderr)
            failed.append(name)

    done = len(items) - len(failed)
    print(f"\nDONE: {done}/{len(items)} succeeded")
    if failed:
        print("FAILED:", ", ".join(failed), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
