---
name: android-emulator-e2e
description: "Verify Android apps on headless emulators via adb."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [android, emulator, adb, e2e, verification, headless]
    related_skills: [android-compose-build, testing, docker-troubleshooting]
updated: 2026-12-24
---

# Android Emulator E2E Verification (headless)

Verifying that an app launches, renders, and responds on a headless emulator (docker/KVM, scrcpy-less) using only adb + logcat + screenshots. Use for E2E evidence, launch checks, and regression bisects when there is no UI-automation harness and no vision model.

## The signal hierarchy (use in this order)

Flutter (and many apps) expose NOTHING to `uiautomator dump` — an empty hierarchy proves nothing. Escalate through signals; each is stronger:

1. **Process alive:** `adb shell pidof <pkg>` — non-empty PID. If empty, the app crashed at startup or was never launched; go to logcat immediately.
2. **Engine/framework logs:** `adb logcat -d -s flutter` (or the framework tag). Distinguish *engine-level* failures (`Could not prepare isolate`, `Could not create root isolate`, `Could not launch engine with configuration` = the Dart/JS kernel was rejected before ANY app code ran — app bugs cannot cause these) from *app-level* ones (exceptions, stack traces).
3. **Rendered content:** `adb exec-out screencap -p > shot.png` then compute luminance mean/stddev + coarse color count with `scripts/png-stats.py` (pure stdlib, no PIL needed on the target). Signatures:
   - lum≈0, colors≤3 → black/frozen screen (engine dead or window never drew)
   - high lum, low std, few colors → blank placeholder window (white screen of death)
   - high std, many colors → real UI rendered
   - IDENTICAL stats before and after a tap → UI is not responding (dead window); differing stats → interactive.
4. **Input responsiveness (correlation test):** tap a coordinate, then compare `dumpsys input_method | grep mFocusedWindowClient` PID against `pidof`. Focus landing on the APP's pid after a tap = the UI tree is live and receiving input. This is the strongest cheap liveness proof available without semantics.
5. **Activity state:** `dumpsys activity activities | grep topResumedActivity` and `dumpsys package <pkg> | grep enabled=` — catches disabled packages (`enabled=0` makes monkey report "No activities found" even though the APK is installed; fix with `pm enable <pkg>`).

## Reliable installs on unstable guests

- **Never stream-install large APKs.** A 200MB+ `adb install` over a socat-relayed or KVM guest frequently drops the connection mid-transfer (`error: closed`, `device offline`) and can crash the guest itself. Build per-ABI splits (`flutter build apk --debug --split-per-abi` → ~50-90MB x86_64 APK), then `adb push` the file to `/data/local/tmp/` and `adb shell pm install -r -g <path>`. Push is far more reliable than streaming install.
- **Reconnect between steps.** Guests drop adb often under load. Wrap every adb sequence: `adb disconnect; sleep 2; adb connect <ip:port>` then poll `getprop sys.boot_completed` until `1` before trusting any command. Treat a single failed observation as suspect until re-confirmed after reconnect.
- **Uninstall before reinstall** when a package is in a half-installed state (present in `pm list` but "No activities found") — `pm enable` may not recover it; `uninstall` + fresh `pm install` does.
- **Seed SharedPreferences before first launch** for debug builds via base64-encoded XML through `run-as` (quoting-safe): `run-as <pkg> sh -c 'echo <b64> | base64 -d > shared_prefs/<file>.xml'`. Verify the seed landed by cat-ing it back before launching.

## Emulator stack health

- **Crash-loop signature:** container logs ending in `FATAL | Running multiple emulators with the same AVD` = stale `*.lock` files left by an abnormal exit. Fix: clear `/root/.android/avd/<avd>.avd/*.lock` in the image ENTRYPOINT before boot (survives volume persistence), rebuild the derived image, recreate the container. Prove the fix by injecting a dummy lock file then restarting — clean boot, no FATAL, = hardened.
- **Fresh-AVD recipe** when guest state is corrupt: stop container → `docker rm` it → `docker volume rm <vol>` (the volume stays pinned by the exited container until you remove the container FIRST) → `compose up -d`. First boot recreates the AVD (~30-60s cold).
- **Guest RAM:** bump `-memory` in the emulator flags if MemFree inside the guest is low; but rule out memory BEFORE assuming it fixes kernel/isolate errors — a debug kernel rejection is a content problem, not a RAM problem.

## Bisecting device-only failures

When host tests pass but the device shows a dead window / engine error:

1. **Discriminate first:** host `flutter test` (or equivalent) passing + device failing = the defect is in the device pipeline (kernel format, engine, ABI), NOT app logic. Do not hunt app bugs.
2. **Per-commit harness:** `templates/apk-bisect-harness.sh` — checks out a commit, builds, installs (push+pm), launches, and reports pid/isolate-errors/focus/pixel-stats in one line. Run it across the suspect commit range; the ALIVE→DEAD transition localizes the culprit.
3. **Minimal probe app:** a fresh `flutter create` project carrying the suspect dependency set (copy pubspec + gradle desugaring/multidex settings) isolates dependency-vs-code triggers. If the probe renders, the dependency alone is innocent.
4. **Single-file revert experiments:** revert ONE file (e.g. `git checkout <good> -- path/to/main.dart`) on the bad commit, rebuild, retest. Confirms the exact trigger surface.
5. **Watch for contaminated results:** a guest reboot mid-test produces fake DEAD verdicts (no pid, black capture, zero framework logs). Re-run any DEAD whose logcat shows boot churn before believing it.

## Known anomaly: kernel-combination isolate rejection

On some VM-hosted emulator stacks, a debug kernel that combines a large app's code with a dependency's generated tables (observed with `flutter_localizations`) is rejected by the device Dart VM at isolate-prepare — white screen, `Could not prepare isolate` — while the identical code passes host tests and a minimal probe with the same dependency renders fine. Neither side alone is toxic; the combination in one kernel is. Workaround that keeps functionality: drop the dependency's runtime registration (e.g. Global* localization delegates) and document in-code why, pending retest on a second device/CI. When bisecting lands here, do NOT keep fighting the emulator — ship the device-safe configuration and record the constraint honestly in the verification report.

## Evidence discipline for verification reports

- State the evidence LEVEL per claim: UT (host tests) / API (live curl) / CODE (committed diff) / DEV (observed on device) / HOST (host widget test). Never let a lower level imply a higher one.
- Device-evidence gaps (unstable emulator, no semantics) belong in the report as explicit PENDING items with the re-run path — papering over them with host-test proxies is how fake-success reports happen.
- Cite commit SHAs and `git ls-remote` output for anything claimed pushed.
