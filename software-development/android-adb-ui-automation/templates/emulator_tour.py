#!/usr/bin/env python3
"""Generic Android emulator UI tour driver — runs ON the host with adb access.

Plan = list of steps; every primitive re-dumps before acting so coordinates
are never stale. Adapt SERIAL/PKG, define PLANS, then:  python3 tour.py <plan>

Steps: ("wait", s) | ("wait_for", marker[, tries]) | ("shot", name)
     | ("tap_text", label) | ("tap_nav", label) | ("restart"[, pkg])
"""
import subprocess, re, time, sys, os, html

SERIAL = os.environ.get("ADB_SERIAL", "emulator-5554")
SHOTS = os.environ.get("SHOTS_DIR", "/tmp/shots")
PKG = os.environ.get("APP_PKG", "com.example.app")
NAV_MIN_Y = 1900          # bottom-nav region threshold; adjust to device height
os.makedirs(SHOTS, exist_ok=True)
LOG = open(f"{SHOTS}/_tour.log", "a")

def log(msg):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True); LOG.write(line + "\n"); LOG.flush()

def adb(*a, t=60):
    return subprocess.run(["adb", "-s", SERIAL] + list(a),
                          capture_output=True, text=True, timeout=t).stdout

def dump():
    adb("shell", "uiautomator", "dump", "/sdcard/ud.xml")
    return adb("shell", "cat", "/sdcard/ud.xml")

def nodes(xml):
    """Parse nodes -> {label, clickable, cx, cy}. label = text + content-desc."""
    out = []
    for m in re.finditer(r'<node[^>]*?/?>', xml):
        n = m.group(0)
        b = re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', n)
        if not b:
            continue
        x1, y1, x2, y2 = map(int, b.groups())
        lbl = html.unescape(((re.search(r'text="([^"]*)"', n) or [None, ""])[1] + " " +
                             (re.search(r'content-desc="([^"]*)"', n) or [None, ""])[1]))
        out.append({"label": re.sub(r"\s+", " ", lbl).strip(),
                    "clickable": 'clickable="true"' in n,
                    "cx": (x1 + x2) // 2, "cy": (y1 + y2) // 2})
    return out

def wait_for(marker, tries=15):
    """Poll for a label before acting — replaces fixed sleeps."""
    for _ in range(tries):
        if marker.lower() in dump().lower():
            return True
        time.sleep(1)
    log(f"wait_for MISS {marker!r}")
    return False

def tap_text(substr, nav_only=False, timeout=10):
    """Scored label match: exact > clickable > doc order. nav_only restricts
    to the bottom-nav region (prevents body-text collisions)."""
    deadline = time.time() + timeout; sub = substr.lower(); hit = None
    while time.time() < deadline:
        hits = []
        for i, n in enumerate(nodes(dump())):
            lbl = n["label"].lower()
            if sub not in lbl:
                continue
            if nav_only and n["cy"] < NAV_MIN_Y:
                continue
            score = (2 if lbl.strip() == sub else 0) + (1 if n["clickable"] else 0)
            hits.append((score, i, n))
        if hits:
            hits.sort(key=lambda t: (-t[0], t[1])); hit = hits[0][2]; break
        time.sleep(0.8)
    if not hit:
        log(f"tap MISS {substr!r}"); return False
    log(f"tap {substr!r} -> ({hit['cx']},{hit['cy']}) {hit['label'][:50]!r}")
    adb("shell", "input", "tap", str(hit["cx"]), str(hit["cy"])); time.sleep(1.5)
    return True

def shot(name):
    adb("shell", "screencap", "-p", "/sdcard/shot.png")
    adb("pull", "/sdcard/shot.png", f"{SHOTS}/{name}.png", t=120)
    p = f"{SHOTS}/{name}.png"
    ok = os.path.exists(p) and os.path.getsize(p) > 10000
    log(f"shot {name} {'OK' if ok else 'FAIL(<10KB=blank?)'}")
    return ok

def restart(pkg=PKG):
    adb("shell", "am", "force-stop", pkg); time.sleep(1)
    adb("shell", "monkey", "-p", pkg, "-c", "android.intent.category.LAUNCHER", "1")
    time.sleep(5); log("app restarted")

PLANS = {
    "example": [
        ("restart",),
        ("wait_for", "HomeMarker", 20),
        ("shot", "home__light"),
        ("tap_nav", "Settings"),
        ("wait_for", "SettingsHeader", 10),
        ("shot", "settings__light"),
    ],
}

if __name__ == "__main__":
    plan = sys.argv[1] if len(sys.argv) > 1 else "example"
    log(f"=== PLAN {plan} START ===")
    for st in PLANS[plan]:
        k = st[0]
        if k == "wait":     time.sleep(st[1])
        elif k == "wait_for": wait_for(st[1], st[2] if len(st) > 2 else 15)
        elif k == "shot":   shot(st[1])
        elif k == "tap_text": tap_text(st[1])
        elif k == "tap_nav":  tap_text(st[1], nav_only=True)
        elif k == "restart":  restart(st[1] if len(st) > 1 else PKG)
    log(f"=== PLAN {plan} END ===")
