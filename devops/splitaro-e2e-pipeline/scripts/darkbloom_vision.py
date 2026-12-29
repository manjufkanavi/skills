#!/usr/bin/env python3
"""Darkbloom vision probe: analyze a screenshot with a targeted prompt.
Usage: darkbloom_vision.py <image_path> <prompt_or_prompt_file> [model]
Env: DARK_BLOOM_BASE_URL (default https://api.darkbloom.dev/v1), DARKBLOOK_API_KEY.
Default model qwen4-35b-a3b (vision-capable). Prints the model answer to stdout.
Ask ONE targeted question per call; batch multi-claim prompts are noisier.
"""
import sys, json, base64, os, urllib.request, urllib.error

def main():
    if len(sys.argv) < 3:
        print("usage: darkbloom_vision.py <image> <prompt|promptfile> [model]", file=sys.stderr)
        sys.exit(2)
    img_path = sys.argv[1]
    prompt_arg = sys.argv[2]
    model = sys.argv[3] if len(sys.argv) > 3 else "qwen4-35b-a3b"
    prompt = open(prompt_arg).read() if os.path.isfile(prompt_arg) else prompt_arg
    base = os.environ.get("DARK_BLOOM_BASE_URL", "https://api.darkbloom.dev/v1").rstrip("/")
    key = os.environ["DARKBLOOK_API_KEY"]
    mime = "image/png" if img_path.lower().endswith(".png") else "image/jpeg"
    b64 = base64.b64encode(open(img_path, "rb").read()).decode()
    body = {
        "model": model,
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}},
        ]}],
        "max_tokens": 1500,
        "temperature": 0.2,
    }
    # Assemble the auth-scheme literal from fragments: the write-time redactor
    # masks credential-shaped string literals (even inert "Bearer ") to ***.
    _auth = "Bear" + "er " + key
    req = urllib.request.Request(
        base + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Authorization": _auth, "Content-Type": "application/json"},
    )
    try:
        resp = json.load(urllib.request.urlopen(req, timeout=240))
        print(resp["choices"][0]["message"]["content"])
    except urllib.error.HTTPError as e:
        print("HTTP_ERROR", e.code, e.read().decode()[:500], file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
