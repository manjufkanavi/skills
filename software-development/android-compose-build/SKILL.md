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
