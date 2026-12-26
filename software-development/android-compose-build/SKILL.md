---
name: android-compose-build
description: Use when building, fixing, or delivering an Android APK.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
tags: [android, compose, gradle, apk, kotlin, telegram]
metadata:
  hermes:
    tags: [android, compose, gradle, apk, kotlin, telegram]
    related_skills: [dev-workflow, local-prototype-build]
updated: 2026-12-04
---

# Android Compose Build & Delivery

Build a Jetpack Compose Android app into an APK and deliver it to the user (Telegram `MEDIA:` line, or a file path).

## When to Use

- "Build the APK", "rebuild the app with the new design", "send me the APK"
- Fixing Kotlin/Compose compile errors in an Android repo
- Refactoring an Android app's design system / theme / components
- Building a **Flutter** app's APK (see "Flutter variant" below — the gradle/M3 rules above do NOT apply)

Scope note: the procedure and hard rules below are for Jetpack Compose/Kotlin repos built with `./gradlew`. Flutter repos take the Flutter variant section.

## Flutter variant (verified on a Linux dev VM)

Build, install, and launch-verify a Flutter APK end to end:

```bash
cd mobile
export ANDROID_HOME=/opt/android-sdk JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
flutter build apk --debug     # -> build/app/outputs/flutter-apk/app-debug.apk
adb connect 127.0.0.1:5555    # Docker-emulator relay port
adb -s 127.0.0.1:5555 install -r build/app/outputs/flutter-apk/app-debug.apk
adb -s 127.0.0.1:5555 shell monkey -p <applicationId> -c android.intent.category.LAUNCHER 1
```

**Launch verification chain** (all three must pass before claiming "installs and launches clean"):
1. `shell pidof <applicationId>` → non-empty PID
2. `shell dumpsys activity activities | grep topResumedActivity` → shows `<appId>/.MainActivity`
3. `logcat -d -b crash -t 30` → no FATAL entries for the app

**Pitfalls:**
- `pubspec.yaml` asset warnings (`unable to find directory entry ... assets/images/`) are NON-FATAL noise — the build succeeds anyway; do not chase them.
- Flutter DOES publish a tree to uiautomator, but only the nodes the app gave semantics to (`Semantics(...)`, `identifier:`, `content-desc`) — unlabelled widgets contribute nothing, so a dump can come back near-empty on a perfectly rendered screen. Always dump and look first: `resource-id`s and `content-desc`s are the cheapest reliable tap-target source (a form screen exposing `login_email`/`login_submit` beats guessing coordinates). Only when the dump is empty/partial fall back to pidof/topResumedActivity/crash-buffer/`exec-out screencap -p` — never conclude "app is broken" from an empty dump.
- Right after launch or an emulator restart, adb may report `device offline`; recover with `adb disconnect && adb connect`, and gate checks on `shell getprop sys.boot_completed` = 1.
- Warm Gradle cache builds in ~45 s; a cold cache downloads dependencies (allow ~10 min).
- If the emulator container crash-loops, first check `coredumpctl list` — `RestartCount` and `docker events` can read zero while qemu SIGSEGVs repeatedly, because the entrypoint respawns the crashed child inside the still-running container; the host core-dump index is the ground truth: `qemu-system-x86_64-headless` SIGSEGV inside `lib64/gles_swiftshader/libGLESv2.so` is the legacy SwiftShader GLES JIT bug (deprecated `-gpu swiftshader_indirect`; Flutter Impeller workloads trigger it, takes down the whole host qemu). Fix: symlink `$ANDROID_HOME/emulator/lib64/gles_swangle -> gles_angle` (Linux SDK ships no gles_swangle, so swangle silently falls through to the broken translator), launch with `-gpu swangle`, add `io.flutter.embedding.android.EnableImpeller=false` meta-data to the *debug* manifest, and verify the log line shows `ANGLE`, not `SwiftShader 4.0.0.1` (the emulator logs its selection explicitly as `gles_mode_selected:<mode>` — grep that line first). Add a Docker HEALTHCHECK (`adb shell getprop sys.boot_completed`) + systemd-timer watchdog — Docker never restarts unhealthy containers by itself. Stale `*.lock` AVD files are a different crash-loop pattern — see docker-troubleshooting §7. Reference implementation: homeserver:/home/mkanavi/docker/android-emulator/hardening/ (entrypoint + Dockerfile + README, plus scripts/android-safe-install.sh: install -r -d with pidof/topResumedActivity/crash-buffer/screencap verification, last-known-good APK retention, volume backup).
- `adb install` of iterative debug builds on a test device often hits INSTALL_FAILED_VERSION_DOWNGRADE (installed build has a higher versionCode); use `install -r -d`. A DIFFERENT failure, INSTALL_FAILED_UPDATE_INCOMPATIBLE ("signatures do not match newer version"), means the installed APK was signed with another key — `-r -d` cannot fix it; `adb uninstall <pkg>` first, then install (this wipes app data/session, so plan for re-login).
- After installing over an existing session, verify with `pm clear <pkg>` + relaunch when you need a clean first-run state; otherwise stale navigation/session state makes UI verification ambiguous.

## Hard rules

### 1. Pin the JDK before building

The host default JDK (Homebrew, currently 26.x) is too new for AGP/Gradle and fails the build in ~1s with a bare version string as the error (`What went wrong: 26.0.1`). Always:

```bash
export JAVA_HOME=$(/usr/libexec/java_home -v 17)
./gradlew assembleDebug
```

Also verify `app/build.gradle.kts` declares `sourceCompatibility/targetCompatibility = JavaVersion.VERSION_17` and `jvmTarget = "17"`.

### 2. A sub-2-second Gradle failure with a version string is a JDK mismatch, not code

Real compile errors (`e: file:///...kt:line:col Unresolved reference ...`) only appear once the correct JDK runs the build. Don't debug the code until JAVA_HOME is pinned.

### 3. Verify Compose M3 API shapes against the repo, not memory

M3 APIs changed shape between BOM versions. Before writing a new component, grep the repo for existing usages and copy the exact signature. Two observed traps:

- Progress components take `progress` as a **lambda** (`progress = { fraction }`), not a plain float.
- `Card` variants take `colors = CardDefaults.cardColors(containerColor = ..., contentColor = ...)`, not a bare `containerColor` parameter. There is no `ElevatedCard` with a `containerColor` parameter.

Wildcard imports (`androidx.compose.material3.*`, `androidx.compose.foundation.layout.*`, `androidx.compose.animation.core.*`) resolve most `Unresolved reference` errors in one shot.

### 4. Read the build output, not just the exit code

On failure, Kotlin errors appear as `e:` lines under the failed task (`compileDebugKotlin FAILED`). Capture both stdout and stderr with a generous timeout — first build with a new JDK downloads dependencies (allow ~10 minutes).

### 5. Verify the artifact before claiming success

The APK lands at `app/build/outputs/apk/debug/app-debug.apk` (debug) or `release/`. Confirm existence and report size. On Telegram, deliver via a `MEDIA:<absolute path>` line — don't just report the path.

**A fast exit-0 build is not proof the artifact contains your change.** Gradle's up-to-date check can finish `assembleDebug` in ~2 s and emit a byte-identical stale APK (watch for a suspiciously short task time, or an unchanged file size/mtime older than your edits). Before deploying:

```bash
# 1. is the APK newer than every source file it should contain?
find lib -name '*.dart' -newer build/app/outputs/flutter-apk/app-debug.apk   # any hit = STALE
# 2. does the binary actually carry a symbol unique to this change? (Flutter)
unzip -oq app-debug.apk "assets/flutter_assets/kernel_blob.bin" -d /tmp/apkx
strings /tmp/apkx/assets/flutter_assets/kernel_blob.bin | grep -c '<NewClassName>'
```

If stale, `flutter clean && flutter pub get && flutter build apk --debug` and re-check both signals. Report the symbol count (or equivalent) as the evidence that the deployed artifact is the one you built.

## Procedure

1. **Identify the canonical repo.** Projects often have multiple copies/variants (e.g., a nested scratch directory without a remote). Check `git remote -v` and `git branch --show-current`; the one with a remote is canonical.
2. **Read the repo's design docs before refactoring** (`ux_design/`, `docs/`, ADRs) — they are the source of truth for tokens, components, and IA. Archive (don't delete) superseded docs: `git mv` old docs to `archive/` with a version suffix. When the change alters the design system, update those docs first — the user expects the revised spec written before the code, and treats the docs as the contract the refactor must satisfy.
3. **Pin JAVA_HOME, run `./gradlew clean assembleDebug`.** On failure: fix the `e:` errors, re-run.
4. **On success:** verify APK path + size, `git add -A && git commit && git push`, then deliver the APK via `MEDIA:` line.

## Pitfalls

- `write_file` refuses to overwrite a file you've only read partially (paginated). Read the whole file first, or — better — use `patch` for targeted edits; it also preserves unrelated changes.
- `git add -A` in an Android repo stages build artifacts if `.gitignore` is incomplete — verify `build/`, `.gradle/`, `*.apk`, `local.properties` are ignored before committing.
- A `debug` build type with `isMinifyEnabled = true` produces a warning (`All code optimizations ... disabled for debuggable builds`) — that's informational, not an error; don't "fix" it unless asked.
- Commit messages should record the version bump and what changed, matching the repo's existing `vN.M.P: ...` convention — check `git log --oneline` first.
- Version strings are often hardcoded in the UI (headers, about screens). When bumping a version, grep the source for the old version string and update it alongside `versionCode`/`versionName` in build.gradle.kts — otherwise the UI keeps displaying the stale version after rebuild.
