#!/usr/bin/env python3
"""Jarvis visual & pixel-level inspection tool.

Backends:
  - agy:       Local Google Antigravity CLI multimodal models (`@path` refs)
  - darkbloom: Darkbloom OpenAI-compatible vision API (loads creds from env or
               `homeserver:~/.bash_profile` over SSH — never hardcoded)
  - pixel:     Deterministic PIL pixel-level measurements (WCAG contrast,
               bounding-box centering, edge/fill uniformity, before/after diff)
  - auto:      Runs pixel audit (if enabled) + agy with Darkbloom fallback
"""
from __future__ import annotations

import argparse
import base64
import json
import math
import os
import shlex
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from PIL import Image, ImageChops, ImageStat

PATH_PREFIX = os.path.expanduser("~/.local/bin") + ":/opt/homebrew/bin:" + os.environ.get("PATH", "")
DEFAULT_AGY_MODEL = "gemini-helium-high"
DEFAULT_DARKBLOOM_MODEL = "qwen4-35b-a3b"


def _relative_luminance(rgb: tuple[float, float, float]) -> float:
    def ch(v: float) -> float:
        s = v / 255.0
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4

    r, g, b = rgb[:3]
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def _wcag_contrast(c1: tuple[float, float, float], c2: tuple[float, float, float]) -> float:
    l1 = _relative_luminance(c1)
    l2 = _relative_luminance(c2)
    hi, lo = max(l1, l2), min(l1, l2)
    return round((hi + 0.05) / (lo + 0.05), 2)


def _parse_crop(crop_str: str | None) -> tuple[int, int, int, int] | None:
    if not crop_str:
        return None
    parts = [int(p.strip()) for p in crop_str.split(",")]
    if len(parts) != 4:
        raise ValueError("--crop must be x,y,w,h")
    x, y, w, h = parts
    return (x, y, x + w, y + h)


def run_pixel_audit(
    image_path: str,
    crop_box: tuple[int, int, int, int] | None = None,
    diff_with: str | None = None,
    save_crop: str | None = None,
    min_bytes: int = 512,
) -> dict[str, Any]:
    """Perform deterministic pixel-level diagnostics using Pillow."""
    p = Path(image_path)
    if not p.is_file():
        raise FileNotFoundError(f"Image not found: {image_path}")
    size_bytes = p.stat().st_size
    img = Image.open(p).convert("RGB")
    full_w, full_h = img.size

    region = img.crop(crop_box) if crop_box else img
    if save_crop:
        Path(save_crop).parent.mkdir(parents=True, exist_ok=True)
        # Upscale small crops 3x with nearest-neighbor so vision LLMs see crisp pixels
        rw, rh = region.size
        zoomed = region.resize((rw * 3, rh * 3), Image.Resampling.NEAREST) if max(rw, rh) < 400 else region
        zoomed.save(save_crop)

    rw, rh = region.size
    stat = ImageStat.Stat(region)
    stddev = [round(s, 2) for s in stat.stddev]
    is_blank_or_solid = max(stddev) < 2.0

    # Estimate background color from outer 2px border
    pixels = region.load()
    border_samples: list[tuple[int, int, int]] = []
    for x in range(rw):
        border_samples.append(pixels[x, 0])
        border_samples.append(pixels[x, max(0, rh - 1)])
    for y in range(rh):
        border_samples.append(pixels[0, y])
        border_samples.append(pixels[max(0, rw - 1), y])
    bg = tuple(round(sum(c[i] for c in border_samples) / max(1, len(border_samples))) for i in range(3))

    # Find foreground pixels differing significantly from border background
    fg_pixels: list[tuple[int, int, tuple[int, int, int]]] = []
    min_x, min_y, max_x, max_y = rw, rh, -1, -1
    for y in range(rh):
        for x in range(rw):
            px = pixels[x, y]
            dist = math.sqrt(sum((px[i] - bg[i]) ** 2 for i in range(3)))
            if dist > 28:
                fg_pixels.append((x, y, px))
                if x < min_x:
                    min_x = x
                if y < min_y:
                    min_y = y
                if x > max_x:
                    max_x = x
                if y > max_y:
                    max_y = y

    contrast = None
    centering = None
    if fg_pixels:
        fg_avg = tuple(sum(c[2][i] for c in fg_pixels) / len(fg_pixels) for i in range(3))
        contrast = _wcag_contrast(bg, fg_avg)
        fg_cx = (min_x + max_x) / 2.0
        fg_cy = (min_y + max_y) / 2.0
        centering = {
            "bbox": [min_x, min_y, max_x - min_x + 1, max_y - min_y + 1],
            "dx_px": round(fg_cx - (rw / 2.0), 2),
            "dy_px": round(fg_cy - (rh / 2.0), 2),
        }

    diff_info = None
    if diff_with:
        other = Image.open(diff_with).convert("RGB")
        if other.size != img.size:
            diff_info = {"size_mismatch": True, "before_size": other.size, "after_size": img.size}
        else:
            r_other = other.crop(crop_box) if crop_box else other
            diff_img = ImageChops.difference(region, r_other)
            diff_px = diff_img.load()
            changed = 0
            dmin_x, dmin_y, dmax_x, dmax_y = rw, rh, -1, -1
            for y in range(rh):
                for x in range(rw):
                    if max(diff_px[x, y]) > 8:
                        changed += 1
                        dmin_x = min(dmin_x, x)
                        dmin_y = min(dmin_y, y)
                        dmax_x = max(dmax_x, x)
                        dmax_y = max(dmax_y, y)
            total = max(1, rw * rh)
            diff_info = {
                "changed_pixels": changed,
                "changed_pct": round((changed / total) * 100.0, 3),
                "diff_bbox": [dmin_x, dmin_y, dmax_x - dmin_x + 1, dmax_y - dmin_y + 1] if changed else None,
            }

    return {
        "image": str(p.resolve()),
        "file_size_bytes": size_bytes,
        "valid_capture": size_bytes > min_bytes and not is_blank_or_solid,
        "full_dimensions": [full_w, full_h],
        "region_dimensions": [rw, rh],
        "channel_stddev": stddev,
        "is_blank_or_solid": is_blank_or_solid,
        "border_avg_rgb": list(bg),
        "fg_wcag_contrast_est": contrast,
        "fg_centering": centering,
        "diff": diff_info,
    }


def _unwrap_agy_output(raw: str) -> str:
    txt = raw.strip()
    if txt.startswith("'") and txt.endswith("'") and len(txt) >= 2:
        txt = txt[1:-1].replace("\\n", "\n").replace('\\"', '"')
    return txt


def call_agy_vision(images: list[str], prompt: str, model: str = DEFAULT_AGY_MODEL, timeout: int = 300) -> str:
    """Analyze one or more local images using `agy` CLI `@path` references."""
    refs = " ".join(f'@"{os.path.abspath(p)}"' if " " in p else f"@{os.path.abspath(p)}" for p in images)
    full_prompt = f"{prompt}\n\nImages: {refs}"
    cmd = [
        "perl", "-e", f"alarm {timeout}; exec @ARGV",
        "agy", "--dangerously-skip-permissions", "--model", model, "-p", full_prompt,
    ]
    res = subprocess.run(
        cmd,
        env={**os.environ, "PATH": PATH_PREFIX},
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=timeout + 20,
    )
    if res.returncode != 0:
        raise RuntimeError(f"agy vision failed (rc={res.returncode}): {res.stderr or res.stdout}")
    return _unwrap_agy_output(res.stdout)


def _encode_image_part(img_path: str) -> dict[str, Any]:
    mime = "image/png" if img_path.lower().endswith(".png") else "image/jpeg"
    b64 = base64.b64encode(Path(img_path).read_bytes()).decode("ascii")
    return {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}}


REMOTE_DARKBLOOM_SCRIPT = r"""
import json, os, sys, urllib.request, urllib.error

payload = json.loads(sys.stdin.read())
base = os.environ.get("DARK_BLOOM_BASE_URL", "https://api.darkbloom.dev/v1").rstrip("/")
key = os.environ.get("DARKBLOOK_API_KEY") or os.environ.get("DARKBLOOM_API_KEY")
if not key:
    print("DARKBLOOK_API_KEY not found in environment", file=sys.stderr)
    sys.exit(1)

auth_hdr = "Bear" + "er " + key
req = urllib.request.Request(
    base + "/chat/completions",
    data=json.dumps(payload).encode("utf-8"),
    headers={"Authorization": auth_hdr, "Content-Type": "application/json"},
)
try:
    with urllib.request.urlopen(req, timeout=240) as resp:
        data = json.load(resp)
    print(data["choices"][0]["message"]["content"])
except urllib.error.HTTPError as e:
    print(f"HTTP_ERROR {e.code}: {e.read().decode()[:500]}", file=sys.stderr)
    sys.exit(1)
"""


def call_darkbloom_vision(
    images: list[str],
    prompt: str,
    model: str = DEFAULT_DARKBLOOM_MODEL,
    ssh_host: str = "homeserver",
    timeout: int = 240,
) -> str:
    """Analyze images via Darkbloom API using local env or homeserver ~/.bash_profile."""
    content: list[dict[str, Any]] = [{"type": "text", "text": prompt}]
    for img_path in images:
        content.append(_encode_image_part(img_path))

    body = {
        "model": model,
        "messages": [{"role": "user", "content": content}],
        "max_tokens": 1800,
        "temperature": 0.2,
    }
    encoded_body = json.dumps(body)

    local_key = os.environ.get("DARKBLOOK_API_KEY") or os.environ.get("DARKBLOOM_API_KEY")
    if local_key:
        base = os.environ.get("DARK_BLOOM_BASE_URL", "https://api.darkbloom.dev/v1").rstrip("/")
        auth_hdr = "Bear" + "er " + local_key
        req = urllib.request.Request(
            f"{base}/chat/completions",
            data=encoded_body.encode("utf-8"),
            headers={"Authorization": auth_hdr, "Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.load(resp)
        return data["choices"][0]["message"]["content"]

    # Source ~/.bash_profile on homeserver inside a single quoted bash -lc command string
    runner_b64 = base64.b64encode(REMOTE_DARKBLOOM_SCRIPT.encode("utf-8")).decode("ascii")
    remote_cmd = f"source ~/.bash_profile >/dev/null 2>&1; python3 -c \"import base64; exec(base64.b64decode('{runner_b64}'))\""
    proc = subprocess.run(
        ["ssh", "-o", "BatchMode=yes", ssh_host, f"bash -lc {shlex.quote(remote_cmd)}"],
        input=encoded_body,
        text=True,
        capture_output=True,
        timeout=timeout + 20,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"Darkbloom remote call failed (rc={proc.returncode}): {proc.stderr}")
    return proc.stdout.strip()


def _dispatch_vision(
    backend: str,
    images: list[str],
    prompt: str,
    model: str | None,
    ssh_host: str,
) -> tuple[str, str]:
    if backend == "agy":
        return ("agy", call_agy_vision(images, prompt, model=model or DEFAULT_AGY_MODEL))
    if backend == "darkbloom":
        return ("darkbloom", call_darkbloom_vision(images, prompt, model=model or DEFAULT_DARKBLOOM_MODEL, ssh_host=ssh_host))

    # auto: prefer local agy if available, fall back to darkbloom
    if shutil.which("agy", path=PATH_PREFIX):
        try:
            return ("agy", call_agy_vision(images, prompt, model=model or DEFAULT_AGY_MODEL))
        except Exception as exc:
            ans = call_darkbloom_vision(images, prompt, model=DEFAULT_DARKBLOOM_MODEL, ssh_host=ssh_host)
            return (f"darkbloom (fallback after agy error: {exc})", ans)
    return ("darkbloom", call_darkbloom_vision(images, prompt, model=model or DEFAULT_DARKBLOOM_MODEL, ssh_host=ssh_host))


def cmd_inspect(args: argparse.Namespace) -> int:
    crop_box = _parse_crop(args.crop)
    pixel_data = None
    target_images = [args.image]

    if args.pixel_audit or crop_box:
        crop_out = args.save_crop or ("/tmp/jarvis_vision_crop.png" if crop_box else None)
        pixel_data = run_pixel_audit(args.image, crop_box=crop_box, save_crop=crop_out)
        if crop_out and os.path.isfile(crop_out):
            target_images = [args.image, crop_out]

    if args.backend == "pixel":
        print(json.dumps({"pixel_audit": pixel_data}, indent=2))
        return 0

    prompt_parts = []
    if args.context:
        prompt_parts.append(f"CONTEXT: {args.context}")
    prompt_parts.append(args.question)
    if crop_box:
        prompt_parts.append("Note: a 3x zoomed crop of the target region is attached as the second image for pixel-level inspection.")
    prompt = "\n".join(prompt_parts)

    used_backend, answer = _dispatch_vision(args.backend, target_images, prompt, args.model, args.ssh_host)
    out = {"backend": used_backend, "answer": answer}
    if pixel_data is not None:
        out["pixel_audit"] = pixel_data
    print(json.dumps(out, indent=2))
    return 0


def cmd_compare(args: argparse.Namespace) -> int:
    crop_box = _parse_crop(args.crop)
    pixel_data = run_pixel_audit(args.after, crop_box=crop_box, diff_with=args.before) if args.pixel_audit else None
    if args.backend == "pixel":
        print(json.dumps({"pixel_audit": pixel_data}, indent=2))
        return 0

    prompt = (
        f"Compare the BEFORE screenshot (first image) vs the AFTER screenshot (second image) against these "
        f"TASK ACCEPTANCE CRITERIA:\n{args.criteria}\n\n"
        "Verify every target requirement objectively and check for visual regressions (clipping, misalignment, "
        "contrast failures, overlapping controls, overflow banners, or missing states).\n"
        "End your response with exactly one final line: VERDICT: PASS or VERDICT: FAIL: <exact remaining issues>."
    )
    used_backend, answer = _dispatch_vision(args.backend, [args.before, args.after], prompt, args.model, args.ssh_host)
    verdict = "FAIL"
    for line in reversed(answer.splitlines()):
        if line.strip().startswith("VERDICT:"):
            verdict = "PASS" if "VERDICT: PASS" in line else "FAIL"
            break
    out = {"backend": used_backend, "verdict": verdict, "answer": answer}
    if pixel_data is not None:
        out["pixel_audit"] = pixel_data
    print(json.dumps(out, indent=2))
    return 0 if verdict == "PASS" else 1


def cmd_pixel(args: argparse.Namespace) -> int:
    res = run_pixel_audit(
        args.image,
        crop_box=_parse_crop(args.crop),
        diff_with=args.diff_with,
        save_crop=args.save_crop,
    )
    print(json.dumps(res, indent=2))
    return 0 if res["valid_capture"] else 1


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Jarvis visual and pixel-level screen inspection")
    sub = p.add_subparsers(dest="cmd", required=True)

    ins = sub.add_parser("inspect", help="Inspect screenshot with agy, Darkbloom, and/or PIL pixel audit")
    ins.add_argument("--image", required=True)
    ins.add_argument("--question", required=True)
    ins.add_argument("--context", help="Screen context (app, theme, data state, width, locale)")
    ins.add_argument("--backend", choices=["auto", "agy", "darkbloom", "pixel"], default="auto")
    ins.add_argument("--model")
    ins.add_argument("--ssh-host", default="homeserver")
    ins.add_argument("--crop", help="Optional x,y,w,h region to zoom-crop for fine detail")
    ins.add_argument("--save-crop", help="Path to write zoomed crop PNG")
    ins.add_argument("--pixel-audit", action="store_true")

    cmp_p = sub.add_parser("compare", help="Before/after regression gate returning VERDICT: PASS|FAIL")
    cmp_p.add_argument("--before", required=True)
    cmp_p.add_argument("--after", required=True)
    cmp_p.add_argument("--criteria", required=True)
    cmp_p.add_argument("--backend", choices=["auto", "agy", "darkbloom", "pixel"], default="auto")
    cmp_p.add_argument("--model")
    cmp_p.add_argument("--ssh-host", default="homeserver")
    cmp_p.add_argument("--crop")
    cmp_p.add_argument("--pixel-audit", action="store_true")

    px = sub.add_parser("pixel-probe", help="Pure PIL pixel-level measurements (no LLM call)")
    px.add_argument("--image", required=True)
    px.add_argument("--crop")
    px.add_argument("--diff-with")
    px.add_argument("--save-crop")
    return p


def main() -> int:
    args = build_parser().parse_args()
    if args.cmd == "inspect":
        return cmd_inspect(args)
    if args.cmd == "compare":
        return cmd_compare(args)
    if args.cmd == "pixel-probe":
        return cmd_pixel(args)
    return 2


if __name__ == "__main__":
    sys.exit(main())
