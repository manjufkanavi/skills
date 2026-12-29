#!/usr/bin/env python3
"""learning-forge production runner.

Inputs (project dir):
  script.json   engagement script (scenes -> lines with prosody + visual specs)
  scenes.tsx    Remotion scene components (export names MUST equal scene ids
                in script.json; each takes {timings} props — line start/end/text)

Pipeline: TTS(prosody) -> music bed -> remotion render -> align(no-freeze) -> stitch
          -> mix(ducked music) + loudnorm -> SRT + scene_offsets.json
Outputs (project/out/): final.mp4, subtitles.srt, scene_offsets.json, full_narration.wav

produce.py scaffolds a throwaway Remotion app in work/remotion-app/ from
templates/remotion-app/, injects a manifest with exact per-scene frame counts
(from TTS durations) + per-line timings as defaultProps, and renders one
composition per scene via `npx remotion render`.

Interpreter auto-detection:
  prefers the skill-local .venv (built by scripts/setup.sh) when it has
  kokoro_onnx; otherwise falls back to system python3. Rendering needs node/npx.
"""
import argparse, json, math, os, re, subprocess, time, wave, array, sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
ASSETS = SKILL / "assets" / "kokoro"
LL = ["-loglevel", "error"]

def progress(msg): print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

def run(args, **kw):
    subprocess.run([str(a) for a in args], check=True, **kw)

def ffmpeg(args):
    run(["ffmpeg", *LL, "-y", *args])

def probe_dur(path):
    out = subprocess.check_output(["ffprobe", *LL, "-show_entries", "format=duration",
                                   "-of", "default=noprint_wrappers=1:nokey=1", str(path)])
    return float(out.decode().strip())

def pick_interpreters():
    """Return (tts_python). Rendering uses node/npx from PATH."""
    cands = [SKILL / ".venv" / "bin" / "python", Path(sys.executable)]
    tts_py = None
    for c in cands:
        if not c.exists():
            continue
        ok_k = subprocess.run([str(c), "-c", "import kokoro_onnx"], capture_output=True).returncode == 0
        if ok_k:
            tts_py = str(c)
            break
    if tts_py is None:
        # fall back to plain python3 (system python may have kokoro_onnx)
        if subprocess.run(["python3", "-c", "import kokoro_onnx"], capture_output=True).returncode == 0:
            tts_py = "python3"
    if tts_py is None:
        sys.exit("ERROR: no interpreter with kokoro_onnx — run scripts/setup.sh")
    if subprocess.run(["npx", "--version"], capture_output=True).returncode != 0:
        sys.exit("ERROR: npx not found — install Node.js (brew install node)")
    progress(f"interpreters: tts={tts_py}  render=npx(remotion)")
    return tts_py

def split_sentences(text, maxchars=300):
    if len(text) <= maxchars: return [text]
    parts = re.split(r'(?<=[.!?])\s+', text)
    out, cur = [], ""
    for p in parts:
        if len(cur) + len(p) + 1 > maxchars and cur:
            out.append(cur); cur = p
        else:
            cur = f"{cur} {p}".strip()
        if len(p) > maxchars:            # single giant sentence: hard-split on words
            words = p.split()
            for w in words:
                if len(cur) + len(w) + 1 > maxchars and cur: out.append(cur); cur = ""
                cur = f"{cur} {w}".strip()
    if cur: out.append(cur)
    return [x for x in out if x]

def write_wav(path, samples, sr):
    a = array.array("h", [int(max(-1.0, min(1.0, float(v))) * 32767) for v in samples])
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(a.tobytes())

def to_np(x):
    import numpy as np
    out = []
    def rec(o):
        try: it = iter(o)
        except TypeError: out.append(float(o)); return
        for e in it: rec(e)
    rec(x); return np.asarray(out, dtype=np.float32)

def synth_scenes(script, out_dir):
    """Per-line Kokoro synthesis with prosody. Returns {scene_id: (wav_path, line_offsets, line_texts)}"""
    import numpy as np
    from kokoro_onnx import Kokoro
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    model, voices = ASSETS / "model.onnx", ASSETS / "voices-v1.0.bin"
    if not model.exists():
        sys.exit("ERROR: Kokoro weights missing — run scripts/setup.sh")
    t0 = time.time()
    k = Kokoro(str(model), str(voices))
    progress(f"Kokoro loaded in {time.time()-t0:.1f}s")
    sr = 24000
    LINE_GAP = int(0.35 * sr)      # breath between lines
    results = {}
    total_words = 0
    for sc in script["scenes"]:
        sid = sc["id"]
        roles = script.get("voice", {"main": "af_bella"})
        def _resolve(v, default=None):
            v = v or default or roles.get("main", "af_bella")
            v = roles.get(v, v)  # role name -> real voice; pass through if already real
            if v not in k.voices:
                progress(f"  WARN: voice {v} unavailable, falling back to af_bella")
                v = "af_bella"
            return v
        voice = _resolve(sc.get("voice"))
        segs, line_info = [], []
        for ln in sc["lines"]:
            text = ln["text"].strip()
            total_words += len(text.split())
            t0 = time.time()
            pieces = []
            for chunk in split_sentences(text):
                a, s = k.create(chunk, voice=_resolve(ln.get("voice"), voice), speed=float(ln.get("speed", 1.0)))
                pieces.append(to_np(a))
            a = np.concatenate(pieces)
            pb = int(ln.get("pause_before_ms", 0) / 1000 * sr)
            a = np.concatenate([np.zeros(pb, np.float32), a, np.zeros(int(0.15 * sr), np.float32)])
            wpath = out_dir / f"{sid}_s{len(segs):02d}.wav"
            write_wav(wpath, a, s)
            segs.append(wpath)
            line_info.append({"text": text, "dur": len(a) / s})
            progress(f"  {sc['role']:<9} {a.shape[0]/s:5.2f}s  {len(pieces)}seg {time.time()-t0:4.1f}x  {text[:48]}")
        # concat scene lines with gaps; last scene gets a short tail, others 0.6s
        is_last = sc is script["scenes"][-1]
        tail = int((0.15 if is_last else 0.6) * sr)
        import wave as _w
        audio = []
        for i, (wpath, li) in enumerate(zip(segs, line_info)):
            with _w.open(str(wpath)) as wf:
                raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype="int16").astype(np.float32) / 32767
            if i > 0: audio.append(np.zeros(LINE_GAP, np.float32))
            audio.append(raw)
        audio.append(np.zeros(tail, np.float32))
        scene_audio = np.concatenate(audio)
        swav = out_dir / f"{sid}_audio.wav"
        write_wav(swav, scene_audio, sr)
        # line offsets within scene (for SRT)
        off, offs = 0.0, []
        for i, (wpath, li) in enumerate(zip(segs, line_info)):
            if i > 0: off += LINE_GAP / sr
            offs.append({"start": off, "end": off + li["dur"]})
            off += li["dur"]
        results[sid] = {"wav": swav, "dur": len(scene_audio) / sr, "lines": line_info, "offsets": offs}
    progress(f"TTS done: {total_words} words, {sum(r['dur'] for r in results.values()):.0f}s narration")
    return results

def make_music(total_dur, out_dir):
    out_dir = Path(out_dir)
    p = out_dir / "music.wav"
    if p.exists(): return p
    # soft ambient pad: A2-E3-A3-D4, lowpassed, slow tremolo, very quiet
    ffmpeg(["-f", "lavfi", "-i", "sine=f=110", "-f", "lavfi", "-i", "sine=f=164.81",
            "-f", "lavfi", "-i", "sine=f=220", "-f", "lavfi", "-i", "sine=f=293.66",
            "-filter_complex",
            "[0][1][2][3]amix=inputs=4:normalize=0,lowpass=f=650,tremolo=f=0.1:d=0.35,volume=0.055[a]",
            "-t", f"{total_dur:.2f}", "-map", "[a]", "-ar", "24000", "-ac", "1", str(p)])
    progress(f"music bed generated ({total_dur:.0f}s)")
    return p

QMAP = {"ql": (15, 854, 480), "qm": (30, 1280, 720), "qh": (60, 1920, 1080)}

REMOTION_TEMPLATE = SKILL / "templates" / "remotion-app"

ROOT_TSX = """import React from "react";
import {Composition} from "remotion";
import manifest from "./manifest.json";
import * as scenes from "./scenes";
import {FPS, WIDTH, HEIGHT} from "./config";

export const RemotionRoot: React.FC = () => (
  <>
    {manifest.map((m) => {
      const Comp = (scenes as Record<string, React.FC<any>>)[m.id];
      if (!Comp) throw new Error(`scenes.tsx is missing export: ${m.id}`);
      return (
        <Composition
          key={m.comp}
          id={m.comp}
          component={Comp}
          durationInFrames={m.frames}
          fps={FPS}
          width={WIDTH}
          height={HEIGHT}
          defaultProps={{timings: m.timings}}
        />
      );
    })}
  </>
);
"""

INDEX_TS = """import {registerRoot} from "remotion";
import {RemotionRoot} from "./Root";

registerRoot(RemotionRoot);
"""

def scaffold_remotion_app(proj, work_dir, scenes_tsx):
    """Create work/remotion-app from the skill template + project scenes.tsx."""
    app = Path(work_dir) / "remotion-app"
    src = app / "src"
    src.mkdir(parents=True, exist_ok=True)
    for f in ["package.json", "tsconfig.json"]:
        dst = app / f
        if not dst.exists():
            dst.write_text((REMOTION_TEMPLATE / f).read_text())
    theme_dst = src / "theme.tsx"
    if not theme_dst.exists():
        theme_dst.write_text((REMOTION_TEMPLATE / "src" / "theme.tsx").read_text())
    if not scenes_tsx.exists():
        sys.exit(f"ERROR: {scenes_tsx} missing — author Remotion scene components "
                 "(export names MUST equal scene ids in script.json)")
    (src / "scenes.tsx").write_text(scenes_tsx.read_text())
    if not (app / "node_modules").exists():
        progress("npm install (remotion scaffold)...")
        run(["npm", "install", "--no-audit", "--no-fund", "--loglevel=error"], cwd=app)
    return app

def render_scenes(tts_py, proj, script, scene_results, quality, work_dir):
    """Render one Remotion composition per scene at EXACT narration length.

    Frame counts come from measured TTS durations, so clips match the audio
    by construction (align step is a ~no-op safety net). Per-line timings are
    injected as defaultProps so scenes can animate on the voice.
    """
    fps, w, h = QMAP[quality]
    scenes_tsx = proj / "scenes.tsx"
    app = scaffold_remotion_app(proj, work_dir, scenes_tsx)
    src = app / "src"

    # manifest: exact frames + line timings per scene
    manifest = []
    for sc in script["scenes"]:
        sid = sc["id"]
        r = scene_results[sid]
        manifest.append({
            "id": sid,
            "comp": sid.replace("_", "-"),  # Remotion ids allow only a-z A-Z 0-9 CJK -
            "frames": max(1, math.ceil(r["dur"] * fps)),
            "timings": [{"start": round(o["start"], 3), "end": round(o["end"], 3),
                         "text": ln["text"]} for ln, o in zip(r["lines"], r["offsets"])],
        })
    (src / "manifest.json").write_text(json.dumps(manifest, indent=1))
    (src / "config.ts").write_text(
        f"export const FPS = {fps};\nexport const WIDTH = {w};\nexport const HEIGHT = {h};\n")
    (src / "Root.tsx").write_text(ROOT_TSX)
    (src / "index.ts").write_text(INDEX_TS)

    out_dir = Path(work_dir) / "rem"
    out_dir.mkdir(exist_ok=True)
    clips = []
    t0 = time.time()
    for m in manifest:
        sid = m["id"]
        clip = out_dir / f"{sid}.mp4"
        if not clip.exists():
            progress(f"rendering {sid} ({quality}, {m['frames']} frames)...")
            run(["npx", "remotion", "render", "src/index.ts", m["comp"], str(clip),
                 "--log=error", "--codec=h264"], cwd=app, timeout=1800)
        clips.append((next(sc for sc in script["scenes"] if sc["id"] == sid), clip))
        progress(f"  {sid} done ({time.time()-t0:.0f}s elapsed total)")
    return clips

def align_scene(clip, scene_dur, fps, w, h, work_dir, sid):
    """Match clip to narration length WITHOUT freezing: slow push-in (zoompan) on last frame."""
    work_dir = Path(work_dir)
    d = probe_dur(clip)
    if d >= scene_dur + 0.10:
        # Beats outran the narration (dwell overshoot). Trim the trailing dwell
        # so the scene ends when the voice does — otherwise the -shortest final
        # cut silently amputates the video's tail.
        trimmed = work_dir / f"{sid}_trimmed.mp4"
        ffmpeg(["-i", str(clip), "-t", f"{scene_dur:.2f}",
                "-c:v", "libx264", "-preset", "fast", "-crf", "18",
                "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.2", str(trimmed)])
        progress(f"  {sid}: clip {d:.1f}s -> trimmed to {scene_dur:.1f}s (audio {scene_dur:.1f}s)")
        return trimmed, probe_dur(trimmed)
    if d >= scene_dur - 0.05:
        return clip, d
    extra = math.ceil((scene_dur - d) * 2) / 2.0
    last = work_dir / f"{sid}_last.png"
    ffmpeg(["-i", str(clip), "-vf", "reverse,select=eq(n\\,0)", "-vframes", "1", "-update", "1", str(last)])
    zoom = work_dir / f"{sid}_zoom.mp4"
    ffmpeg(["-loop", "1", "-t", f"{extra:.2f}", "-r", str(fps), "-i", str(last),
            "-vf", f"zoompan=z='min(zoom+0.0012,1.18)':d=1:s={w}x{h}:fps={fps},scale={w}:{h}",
            "-c:v", "libx264", "-preset", "fast", "-crf", "18",
            "-pix_fmt", "yuv420p", "-profile:v", "high", str(zoom)])
    padded = work_dir / f"{sid}_padded.mp4"
    ct = work_dir / f"{sid}_cc.txt"
    ct.write_text(f"file '{clip.resolve()}'\nfile '{zoom.resolve()}'\n")
    ffmpeg(["-f", "concat", "-safe", "0", "-i", str(ct), "-c:v", "libx264",
            "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
            "-profile:v", "high", "-level", "4.2", str(padded)])
    progress(f"  {sid}: clip {d:.1f}s + {extra:.1f}s push-in tail -> {d+extra:.1f}s (audio {scene_dur:.1f}s)")
    return padded, probe_dur(padded)

def fmt_ts(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h:02d}:{m:02d}:{int(s):02d},{int(round((s % 1) * 1000)):03d}"

def write_srt(script, scene_results, scene_starts, out_path):
    lines = []
    for i, sc in enumerate(script["scenes"]):
        r = scene_results[sc["id"]]
        for ln, off in zip(r["lines"], r["offsets"]):
            t0 = scene_starts[i] + off["start"]; t1 = scene_starts[i] + off["end"]
            lines.append(f"{len(lines)+1}\n{fmt_ts(max(0,t0))} --> {fmt_ts(max(t0+0.2,t1))}\n{ln['text']}\n")
    out_path.write_text("\n".join(lines))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True)
    ap.add_argument("--quality", default="qm", choices=["ql", "qm", "qh"])
    ap.add_argument("--no-music", action="store_true")
    a = ap.parse_args()
    proj = Path(a.project).resolve()
    script = json.loads((proj / "script.json").read_text())
    out = proj / "out"; work = proj / "work"; out.mkdir(exist_ok=True); work.mkdir(exist_ok=True)
    fps, w, h = QMAP[a.quality]

    tts_py = pick_interpreters()
    progress("STEP 1/6 TTS (Kokoro, per-line prosody)")
    t0 = time.time()
    scene_results = synth_scenes(script, work / "tts")
    progress(f"TTS total {time.time()-t0:.0f}s")

    progress("STEP 2/6 render Remotion scenes")
    (proj / "scene_targets.json").write_text(json.dumps(
        {sc["id"]: round(scene_results[sc["id"]]["dur"] + 0.30, 2) for sc in script["scenes"]}))
    clips = render_scenes(tts_py, proj, script, scene_results, a.quality, work)

    progress("STEP 3/6 align clips to narration (no-freeze push-in)")
    aligned, starts, cum = [], [], 0.0
    for sc, clip in clips:
        r = scene_results[sc["id"]]
        p, d = align_scene(clip, r["dur"], fps, w, h, work, sc["id"])
        aligned.append(p); starts.append(cum); cum += d
    total = cum
    progress(f"video total {total:.1f}s across {len(aligned)} scenes")

    progress("STEP 4/6 stitch")
    allc = work / "allc.txt"
    allc.write_text("\n".join(f"file '{p.resolve()}'" for p in aligned) + "\n")
    master = out / "master.mp4"
    ffmpeg(["-f", "concat", "-safe", "0", "-i", str(allc),
            "-c:v", "libx264", "-preset", "fast", "-crf", "18",
            "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.2",
            "-movflags", "+faststart", str(master)])

    progress("STEP 5/6 audio mix (narration + ducked music) + loudnorm")
    narr_concat = work / "narr_concat.txt"
    narr_concat.write_text("\n".join(f"file '{scene_results[s['id']]['wav'].resolve()}'" for s in script["scenes"]) + "\n")
    narr = work / "full_narration.wav"
    ffmpeg(["-f", "concat", "-safe", "0", "-i", str(narr_concat), "-c", "copy", str(narr)])
    music = None if a.no_music or not script.get("music", True) else make_music(total, work)
    final = out / "final.mp4"
    if music:
        ffmpeg(["-i", str(master), "-i", str(narr), "-i", str(music),
                "-filter_complex",
                "[1:a]aformat=sample_rates=24000,asplit=2[v1][v2];"
                "[2:a]aformat=sample_rates=24000[m1];"
                "[m1][v1]sidechaincompress=threshold=0.02:ratio=8:attack=20:release=350[m2];"
                "[v2][m2]amix=inputs=2:normalize=0,loudnorm=I=-16:TP=-1.5[a]",
                "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                "-movflags", "+faststart", "-shortest", str(final)])
    else:
        ffmpeg(["-i", str(master), "-i", str(narr),
                "-filter_complex", "[1:a]loudnorm=I=-16:TP=-1.5[a]",
                "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                "-movflags", "+faststart", "-shortest", str(final)])

    progress("STEP 6/6 SRT + scene offsets + manifest")
    write_srt(script, scene_results, starts, out / "subtitles.srt")
    offsets = {sc["id"]: {"role": sc.get("role"), "start": round(starts[i], 3),
                          "end": round(starts[i] + probe_dur(aligned[i]), 3)}
               for i, sc in enumerate(script["scenes"])}
    (out / "scene_offsets.json").write_text(json.dumps(offsets, indent=1))
    (out / "full_narration.wav")  # narr stays in work/; copy for reference
    import shutil; shutil.copy(narr, out / "full_narration.wav")
    d = probe_dur(final)
    progress(f"DONE: {final}  duration={d:.1f}s  size={final.stat().st_size/1e6:.1f}MB")

if __name__ == "__main__":
    main()
