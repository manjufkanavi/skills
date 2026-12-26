---
name: vision-understanding
description: Use when a coding task needs image/vision analysis.
version: '1.0.0'
author: manjunathkanavi
license: MIT
metadata:
  hermes:
    tags: [vision, vlm, llama-cpp, homeserver, screenshots]
    related_skills: [hf-fast-download, splash-inference]
---

# Vision Understanding — LFM3-VL-2B on homeserver

## When to use

A coding task needs **image understanding**: screenshot analysis, UI inspection, reading text/menus/icons/errors from an image. Runs **LFM3-VL-2B** (2B vision-language model) on **homeserver** (192.168.0.116, i7-6700K, 8 cores, CPU-only) — a free local VLM instead of a vision-capable main model.

## Already deployed — do NOT re-download

Everything below already exists on homeserver. Never run hfdl/aria2/curl downloads for this model again unless files are missing or corrupted:

- Model: `~/models/lfm3vl/LFM3-VL-2B-Q4_K_M.gguf` (1.1 GB) + `~/models/lfm3vl/mmproj-LFM3-VL-2B-Q8_0.gguf` (203 MB)
- Engine: `~/llama.cpp/llama-server` (b13722, Ubuntu x64 CPU build — llama.cpp ≥ b13722 required; lfm3 vision support landed in PR #31252, Oct 2026)
- Start script: `~/start-llama.sh` (executable)

Quant rationale (validated by research): Q4_K_M is the accuracy-neutral 4-bit sweet spot for VLMs; the vision encoder must stay at Q8_0 (quantizing mmproj below Q8 hurts more than quantizing the LM). Don't downgrade to Q4_0/IQ4_XS/Q2/Q3.

## Procedure

### 1. Check if the server is running

```bash
ssh homeserver 'curl -s http://127.0.0.1:8879/health'
```

Expect `{"status":"ok"}`. If connection refused / no output → start it (step 2).

### 2. Start the server (only if not running)

```bash
ssh homeserver 'nohup bash -c "~/start-llama.sh > ~/llama-server.log 2>&1" </dev/null >/dev/null 2>&1 &' 
# then wait ~25s and re-check /health
```

The `</dev/null` is mandatory or the SSH session hangs. Startup takes ~20–25 s (model load).

Server config (in `~/start-llama.sh`): port **8879**, bound to **127.0.0.1 only**, `-c 8192 -t 6 --no-mmproj-offload`, sampling `--temp 0.1 --top-k 50 --top-p 1.0 --repeat-penalty 1.1 --jinja` (Liquid AI's official recommendations for this model). Keep it loopback-bound — never expose beyond the VM.

### 3. Tunnel to your Mac

The server binds loopback on the VM, so the Mac cannot reach it directly. Open a tracked background tunnel:

- terminal tool: `background=true`, command: `ssh -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 -N -L 8879:127.0.0.1:8879 homeserver`
- Verify: `curl -s http://127.0.0.1:8879/health`

Kill the tunnel process when done with the task.

### 4. Send an image (OpenAI-compatible API)

Base64 data URL in `image_url`, streaming recommended (prefill is slow). Write the client to a file and run it — never inline `python3 -c`. Minimal shape:

```python
payload = {
  "messages": [{"role": "user", "content": [
    {"type": "text", "text": PROMPT},
    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
  ]}],
  "max_tokens": 300, "stream": True,
}
# POST http://127.0.0.1:8879/v1/chat/completions, Content-Type: application/json
```

Working reference client: `references/test_vision_reference.py`.

### 5. Capture screenshots when the source is an Android emulator

```bash
adb exec-out screencap -p > shot.png        # one command, no pull needed
adb shell am start -a android.settings.SETTINGS   # navigate between shots
```

## Performance expectations & pitfalls

- **Downscale images first.** Full-res phone screenshots (1440×3120) take ~50 s vision prefill each. Resize to ≤768px wide (e.g. `sips -Z 768 in.png --out small.png` on macOS) before sending — several-fold faster with no practical accuracy loss for UI analysis.
- **Speed:** ~0.4–2.3 tok/s decode, 55–62 s per full-res request on the i7-6700K. Budget minutes per image, not seconds. Run batches as tracked background processes with notify, never foreground >600 s.
- **RAM/CPU footprint:** ~2.9 GB RSS, 2–4 of 8 cores. Fine alongside normal loads; VM has 32 GB.
- **Known weaknesses:** mislabels platforms (called Android screenshots "iPhone"), can hallucinate brand context. Good at: icon identification, menu/text OCR, layout description. For code-relevant UI questions ("what does this error dialog say") it is reliable; for fine print prefer cropping + zooming the region of interest first.
- **Don't use this model for vision via vision_analyze()** — that routes to the main Splash model which serves without vision. This skill's endpoint is separate.
- Counters/state reset if the server is restarted; `~/llama-server.log` has startup details.

## Rebuild-from-scratch (only if files are gone)

1. Download the two GGUF files: `https://huggingface.co/LiquidAI/LFM3-VL-2B-GGUF/resolve/main/{LFM3-VL-2B-Q4_K_M.gguf,mmproj-LFM3-VL-2B-Q8_0.gguf}` (parallel curl or aria2c -x16).
2. Get engine: `https://github.com/ggml-org/llama.cpp/releases/download/b13722/llama-b13722-bin-ubuntu-x64.tar.gz`, extract to `~/llama.cpp`.
3. Recreate `~/start-llama.sh` with the config above, `chmod +x`.
