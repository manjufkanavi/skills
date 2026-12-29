#!/usr/bin/env python3
"""
SVG Podcast Creator — hand-authored SVG scenes + Kokoro narration -> MP4.

Takes a scene JSON where each scene references a HAND-AUTHORED SVG file plus
narration text, renders everything, generates Kokoro TTS per scene, and
stitches one MP4 where each SVG scene is displayed for exactly the duration
of its narration audio (+ optional padding), with crossfade transitions
between scenes.

Usage:
    python3 build_podcast.py --scenes scenes.json --output podcast.mp4 \
        [--work-dir DIR] [--keep-work]

Scene JSON schema:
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
    {"svg": "relative/or/absolute/path/scene_01.svg", "narration": "Text spoken."},
    {"svg": "scene_02.svg"}
  ]
}

A scene without narration (or with an empty string) shows for
`duration_per_scene` seconds (default 4.0) in silence.

Dependencies: python3.10+, cairosvg, numpy, soundfile, kokoro-onnx, ffmpeg.
No network access required.
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# ---------------------------------------------------------------------------
# Defaults
# ---------------------------------------------------------------------------
DEFAULT_VOICE = "af_bella"
DEFAULT_SPEED = 0.95
DEFAULT_WIDTH = 1920
DEFAULT_HEIGHT = 1080
DEFAULT_TRANSITION = 0.6
DEFAULT_PADDING = 0.4
DEFAULT_DURATION_PER_SCENE = 4.0
MAX_CHARS_PER_SEGMENT = 380  # safety margin below Kokoro's 510-phoneme limit

VOICE_BRIDGE_ASSETS = Path.home() / ".hermes" / "skills" / "voice-bridge" / "assets"
MODEL_PATH = VOICE_BRIDGE_ASSETS / "kokoro" / "model.onnx"
VOICES_PATH = VOICE_BRIDGE_ASSETS / "voices-v1.0.bin"


def die(msg: str, code: int = 1):
    print(f"ERROR: {msg}", file=sys.stderr, flush=True)
    sys.exit(code)


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------
def validate_scenes(data: dict, scenes_json_path: Path):
    """Validate top-level structure and per-scene fields. Exit non-zero on problems."""
    if not isinstance(data, dict):
        die("scenes JSON must be an object.")
    scenes = data.get("scenes")
    if not isinstance(scenes, list) or len(scenes) == 0:
        die("'scenes' must be a non-empty array.")
    base = scenes_json_path.parent.resolve()
    for i, scene in enumerate(scenes):
        if not isinstance(scene, dict):
            die(f"Scene {i + 1}: must be an object.")
        svg = scene.get("svg")
        if not isinstance(svg, str) or not svg.strip():
            die(f"Scene {i + 1}: missing 'svg' path.")
        svg_path = Path(svg)
        if not svg_path.is_absolute():
            svg_path = base / svg_path
        if not svg_path.is_file():
            die(f"Scene {i + 1}: SVG file not found: {svg_path}")
        narration = scene.get("narration", "")
        if narration is not None and not isinstance(narration, str):
            die(f"Scene {i + 1}: 'narration' must be a string.")
        scene["_svg_path"] = str(svg_path.resolve())
    return scenes


# ---------------------------------------------------------------------------
# SVG -> PNG
# ---------------------------------------------------------------------------
def render_svg_to_png(svg_path: str, png_path: str, width: int, height: int):
    """Render an SVG file to PNG at exactly width x height via cairosvg."""
    try:
        import cairosvg
    except ImportError:
        die("cairosvg is not installed (pip install cairosvg).")
    try:
        cairosvg.svg2png(url=svg_path, write_to=png_path,
                         output_width=width, output_height=height)
    except Exception as e:
        die(f"Failed to render SVG '{svg_path}': {e}")


# ---------------------------------------------------------------------------
# Kokoro TTS
# ---------------------------------------------------------------------------
def split_sentences(text: str, max_chars: int = MAX_CHARS_PER_SEGMENT) -> list:
    """Split narration into segments <= max_chars, preferring sentence boundaries."""
    raw_segments = re.split(r'(?<=[.!?])\s+', text.strip())
    segments = []
    for seg in raw_segments:
        if len(seg) <= max_chars:
            segments.append(seg)
        else:
            words = seg.split()
            current = []
            current_len = 0
            for w in words:
                if current_len + len(w) + 1 > max_chars and current:
                    segments.append(" ".join(current))
                    current = [w]
                    current_len = len(w)
                else:
                    current.append(w)
                    current_len += len(w) + 1
            if current:
                segments.append(" ".join(current))
    return [s for s in segments if s]


def synthesize_scene(kokoro, narration: str, voice: str, speed: float):
    """Synthesize one scene's narration. Returns (samples_flat_float32, sample_rate)."""
    import numpy as np
    if not narration or not narration.strip():
        return np.array([], dtype=np.float32), 24000
    parts = []
    sr = 24000
    for seg in split_sentences(narration):
        audio, sr = kokoro.create(seg, voice=voice, speed=speed)
        parts.append(audio.flatten().astype(np.float32))
    if not parts:
        return np.array([], dtype=np.float32), sr
    return np.concatenate(parts), sr


# ---------------------------------------------------------------------------
# FFmpeg assembly
# ---------------------------------------------------------------------------
def build_video(png_paths: list, durations: list, audio_wav: str,
                output_path: str, width: int, height: int, trans: float):
    """Join scene PNGs with xfade crossfades and mux the combined audio track.

    Timing contract: video scene i spans [start_i, start_i + durations[i]] with
    start_{i+1} = start_i + durations[i] - trans (crossfade overlap). The audio
    track MUST be assembled with the same start times, otherwise narration
    drifts ahead of the visuals by i * trans. Callers provide `audio_segments`
    whose lengths are durations[i] - trans (all but last) and durations[-1].
    """
    n = len(png_paths)
    cmd = ["ffmpeg", "-y"]
    for png, dur in zip(png_paths, durations):
        cmd.extend(["-loop", "1", "-t", f"{dur:.6f}", "-framerate", "30", "-i", str(png)])
    cmd.extend(["-i", str(audio_wav)])

    if n == 1:
        filter_complex = (
            f"[0:v]scale={width}:{height},setsar=1,setpts=PTS-STARTPTS[vout]"
        )
        video_label = "[vout]"
    else:
        parts = []
        offset = durations[0] - trans
        for i in range(1, n):
            out_label = f"[v{i}]"
            src_a = "[0:v]" if i == 1 else f"[v{i - 1}]"
            parts.append(
                f"{src_a}[{i}:v]xfade=transition=fade:duration={trans}:"
                f"offset={offset:.6f}{out_label}"
            )
            offset += durations[i] - trans
        filter_complex = "; ".join(parts)
        video_label = f"[v{n - 1}]"

    cmd.extend([
        "-filter_complex", filter_complex,
        "-map", video_label,
        "-map", f"{n}:a",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-r", "30",
        "-movflags", "+faststart",
        "-c:a", "aac",
        "-ar", "44100",
        str(output_path),
    ])

    result = subprocess.run(cmd, capture_output=True, timeout=1200)
    if result.returncode != 0:
        print(result.stderr.decode(errors="replace")[-2000:], file=sys.stderr, flush=True)
        die(f"ffmpeg failed while assembling {output_path}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Build an SVG podcast MP4 from a scene JSON.")
    parser.add_argument("--scenes", required=True, help="Path to scenes JSON file")
    parser.add_argument("--output", required=True, help="Output MP4 path")
    parser.add_argument("--work-dir", help="Working directory (kept and populated)")
    parser.add_argument("--keep-work", action="store_true",
                        help="Keep the auto-created temp work dir")
    args = parser.parse_args()

    scenes_json_path = Path(args.scenes).expanduser().resolve()
    if not scenes_json_path.is_file():
        die(f"Scenes file not found: {scenes_json_path}")
    try:
        data = json.loads(scenes_json_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        die(f"Invalid JSON in {scenes_json_path}: {e}")

    scenes = validate_scenes(data, scenes_json_path)

    voice = data.get("voice", DEFAULT_VOICE)
    speed = float(data.get("speed", DEFAULT_SPEED))
    width = int(data.get("width", DEFAULT_WIDTH))
    height = int(data.get("height", DEFAULT_HEIGHT))
    trans = float(data.get("transition_duration", DEFAULT_TRANSITION))
    padding = float(data.get("padding_per_scene", DEFAULT_PADDING))
    dur_per_scene = float(data.get("duration_per_scene", DEFAULT_DURATION_PER_SCENE))
    title = data.get("title", "Podcast")

    # Work dir handling
    cleanup = True
    if args.work_dir:
        work_dir = Path(args.work_dir).expanduser().resolve()
        work_dir.mkdir(parents=True, exist_ok=True)
        cleanup = False
    else:
        work_dir = Path(tempfile.mkdtemp(prefix="svg_podcast_"))
        if args.keep_work:
            cleanup = False

    total = len(scenes)
    print(f"=== Building podcast: {title} ({total} scenes, {width}x{height}) ===", flush=True)

    # TTS: load the model ONCE for all scenes
    try:
        import numpy as np
        import soundfile as sf
        from kokoro_onnx import Kokoro
    except ImportError as e:
        die(f"Missing dependency: {e}. Need numpy, soundfile, kokoro-onnx.")
    if not MODEL_PATH.is_file() or not VOICES_PATH.is_file():
        die(f"Kokoro assets not found under {VOICE_BRIDGE_ASSETS}")
    kokoro = Kokoro(str(MODEL_PATH), str(VOICES_PATH))

    # Per-scene: render SVG -> PNG, synthesize narration
    png_paths = []
    durations = []
    scene_samples = []  # per-scene audio samples (may be empty)
    sample_rate = 24000

    for i, scene in enumerate(scenes):
        idx = i + 1
        narration = (scene.get("narration") or "").strip()

        png_path = str(work_dir / f"scene_{idx:03d}.png")
        render_svg_to_png(scene["_svg_path"], png_path, width, height)
        line = f"[{idx}/{total}] {Path(scene['_svg_path']).name} -> rendered.png"

        samples, sr = synthesize_scene(kokoro, narration, voice, speed)
        sample_rate = sr
        audio_dur = len(samples) / sr if sr else 0.0

        if narration:
            line += f" -> tts {audio_dur:.1f}s"
            scene_dur = audio_dur + padding
        else:
            scene_dur = dur_per_scene
            line += " -> silence"

        durations.append(scene_dur)
        scene_samples.append(samples)
        png_paths.append(png_path)
        print(line + " -> done", flush=True)

    # Combined audio track aligned to VIDEO timing: xfade makes scene i start at
    # start_i = sum(durations[:i]) - i*trans, so narration must be placed at those
    # exact times, not concatenated back-to-back (that drifts by i*trans).
    starts = []
    off = 0.0
    for i, d in enumerate(durations):
        starts.append(off)
        off += d - trans if i < len(durations) - 1 else d
    combined_parts = []
    cursor = 0  # samples written so far
    for i, samples in enumerate(scene_samples):
        target = int(round(starts[i] * sample_rate))
        if target > cursor:
            combined_parts.append(np.zeros(target - cursor, dtype=np.float32))
            cursor = target
        if len(samples):
            combined_parts.append(samples)
            cursor += len(samples)
    total_video = off
    total_samples = int(round(total_video * sample_rate))
    if cursor < total_samples:
        combined_parts.append(np.zeros(total_samples - cursor, dtype=np.float32))
    combined = np.concatenate(combined_parts) if combined_parts else np.zeros(0, dtype=np.float32)
    audio_wav = str(work_dir / "combined_audio.wav")
    sf.write(audio_wav, combined, sample_rate)
    print(f"Combined audio: {len(combined) / sample_rate:.1}s (video-aligned)", flush=True)

    # Sanity: xfade requires every input longer than the transition
    for d in durations:
        if d <= trans:
            die(f"Scene duration {d:.2f}s <= transition {trans}s; increase narration/padding.")

    # Assemble video
    output_path = Path(args.output).expanduser().resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    build_video(png_paths, durations, audio_wav, str(output_path),
                width, height, trans)

    expected = sum(durations) - (len(durations) - 1) * trans
    print(f"Video written: {output_path} (expected ~{expected:.1f}s)", flush=True)

    if cleanup:
        shutil.rmtree(work_dir, ignore_errors=True)
    else:
        print(f"Work dir kept: {work_dir}", flush=True)


if __name__ == "__main__":
    main()
