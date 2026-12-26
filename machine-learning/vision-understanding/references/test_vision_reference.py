#!/usr/bin/env python3
"""Reference client: send screenshots to LFM3-VL-2B on homeserver via SSH tunnel.

Prereq (see SKILL.md): server running on homeserver:8879, tunnel open on the Mac:
  ssh -N -L 8879:127.0.0.1:8879 homeserver   (background=true)

Usage: edit SHOTS (path -> prompt) and run `python3 test_vision_reference.py`.
Streaming is required — full-res image prefill takes ~50 s per shot.
Downscale images first (sips -Z 768 in.png --out small.png) for speed.
"""
import base64, json, time, urllib.request

SERVER = "http://127.0.0.1:8879"
SHOTS = {
    "/tmp/shot1.png": "What do you see in this screenshot?",
}

def ask(path, prompt):
    b64 = base64.b64encode(open(path, "rb").read()).decode()
    payload = {
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
        ]}],
        "max_tokens": 300, "stream": True,
    }
    req = urllib.request.Request(SERVER + "/v1/chat/completions",
                                 data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    t0, n_tok, parts = time.time(), 0, []
    with urllib.request.urlopen(req, timeout=300) as r:
        for raw in r:
            line = raw.decode().strip()
            if not line.startswith("data:"): continue
            data = line[5:].strip()
            if data == "[DONE]": break
            try: j = json.loads(data)
            except Exception: continue
            delta = j.get("choices", [{}])[0].get("delta", {})
            if delta.get("content"):
                parts.append(delta["content"]); n_tok += 1
    dt = time.time() - t0
    print(f"== {path}: {n_tok} tok in {dt:.1f}s ({n_tok/dt:.1f} tok/s)")
    print("".join(parts))

for path, prompt in SHOTS.items():
    ask(path, prompt)
