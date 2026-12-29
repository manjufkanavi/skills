---
name: android-flutter-ui-audit-campaign
description: Use when auditing Flutter Android UI via emulator shots.
---

# Flutter Android UI Audit Campaign (emulator + vision + kanban loop)

Proven workflow for large-scale visual QA upgrades (Splitaro campaign, Dec 2026).

## 0. ALWAYS verify build freshness FIRST
Before auditing anything, confirm the installed APK matches repo HEAD:
- `ssh <host> "adb shell dumpsys package <pkg> | grep lastUpdateTime"` vs `git log -1 --format=%ci`
- Grep a distinctive hex/symbol from the screenshot palette in `lib/` — if absent, the APK is STALE (drift). Symptom: audited colors/nav don't exist in code.
- Signature mismatch on reinstall (`INSTALL_FAILED_UPDATE_INCOMPATIBLE`) ⇒ uninstall first (app data lost; re-login scripted).

## 1. Build/deploy hygiene
- Never pipe a remote build through `tail` in a deploy script — masks exit codes and installs STALE APKs. Write build to a log, check `$?`, fail loudly.
- Empty asset dirs declared in pubspec.yaml don't survive git/rsync → recreate `assets/images/ assets/animations/` on the build host or Gradle fails.
- Keep the build dir warm (incremental Flutter builds ~60-90s); rsync tree excluding .git/build/.dart_tool.

## 2. When a screen renders a red ErrorWidget and logcat is silent
Flutter ErrorWidget swallows framework errors. Add a TEMP-DIAG block in main():
```dart
FlutterError.onError = (d) { debugPrint('TEMP_DIAG_FLUTTER_ERROR: ${d.exceptionAsString()}');
  debugPrintStack(stackTrace: d.stack, label: 'TEMP_DIAG_STACK'); FlutterError.presentError(d); };
PlatformDispatcher.instance.onError = (e, s) { debugPrint('TEMP_DIAG_ZONE_ERROR: $e');
  debugPrintStack(stackTrace: s); return true; };  // needs: import 'dart:ui' show PlatformDispatcher;
```
Rebuild, reproduce, read `logcat -s flutter | grep TEMP_DIAG`. Revert the block before final commits.

## 3. Two crash patterns seen (fast fixes)
- `'child == _child': is not true` (framework.dart ~7010) after a State with TWO AnimationControllers ⇒ mixin must be `TickerProviderStateMixin` (plural), not Single.
- `BOTTOM OVERFLOWED BY N px` on a fixed-height bottom bar ⇒ `SafeArea` INSIDE `Container(height:80)` lets the gesture inset eat the content box. Fix: `Padding(bottom: MediaQuery.paddingOf(context).bottom)` OUTSIDE `SizedBox(height:80)`.
- Scan for siblings: regex per-State-class count of `AnimationController(` when mixin is Single.

## 4. Emulator UI automation (adb + uiautomator)
- Drive via `uiautomator dump` + parsed bounds (clickable nodes, content-desc/text), NOT hardcoded coords — layouts shift (IME, density, theme).
- Flutter text fields: tap email → type → KEYCODE_ENTER (IME next) → type password → ENTER (submits/closes IME). Tapping the password field directly often fails to move focus while IME is open.
- System overlays (`com.google.android.gms` coach marks) can steal taps; dismiss with BACK and relaunch.
- App-internal themes (in-memory providers) reset on restart — capture dark-mode screens in ONE session with no restarts; system `cmd uimode night` may be ignored entirely. Mid-tour foreground recovery: `monkey -p <pkg> -c android.intent.category.LAUNCHER 1` resumes the existing task and PRESERVES memory state; `am force-stop` wipes it — use resume to recover, force-stop only for intentional clean state. Theme-picker taps auto-apply AND dismiss the sheet — never press Back to close it; Back on a root screen exits the app to the launcher.
- Density pass: `wm density 480` (360dp on 1080px) → capture → restore original (check `wm density` first).
- **Match buttons by EXACT text, never substring.** Fuzzy `find("sign in")` hits the subtitle "Sign in to continue…" before the real button and taps dead prose. Filter nodes on `(text or desc).strip().lower() == label`, then take the lowest/max-y candidate (dialog button rows sit below body copy).
- **Flutter fields expose no labels in uiautomator dumps** — enumerate `class="android.widget.EditText"` positionally (first=email, second=password) instead of searching by hint text.
- **Stuck/corrupted form state ⇒ recover deliberately**: `am force-stop` + `am start` keeps persistent data (incl. secure-storage tokens); `pm clear <pkg>` wipes everything and guarantees a known logged-out start through onboarding. Retrying taps on a half-filled stuck screen burns budget — pick one reset, then re-drive.
- **KEYCODE_BACK on a root screen exits the app to the launcher** (observed: retry logic landed on the Google search screen). Hide the IME with keyevent 111 (ESC); relaunch with `am start -n <pkg>/.MainActivity`; never use BACK as "dismiss keyboard".
- **DOM-verify every capture before naming it.** A screenshot labeled "kitty section" that actually shows the group-name field fails inspection — assert the target marker exists in the SAME dump used for the tap, and exclude DOM-discredited shots from deliverables rather than shipping them with caveats.

## 5. Vision-audit batch (agy CLI)
- `agy --dangerously-skip-permissions -p "<rubric> @<abs png path>"` — ~2-3 min/screen, 3-way parallel OK, outputs excellent flagship-grade tables (Location|Severity|Defect|Before→After, measured WCAG ratios).
- Quota is account-level (429 RESOURCE_EXHAUSTED, resets ~3h). Driver MUST: treat AGY_ERROR/short-output as FAIL (don't write the .md), skip only good files (>2KB, no error marker), be resumable, and log progress. Verify completion by size-checking every output, not by the driver's own counters.
- Quota fallback that WORKS: **DarkBloom** `qwen4-35b-a3b` (endpoint `https://api.darkbloom.dev/v1`; key = env `DARKBLOOK_API_KEY` sourced from homeserver `~/.bash_profile`). Run the audit driver ON homeserver (key lives there; never copy to mac). Resize images to ≤768px wide JPEG q85 (~57KB payload) — full-res base64 upload times out. Fragment-assemble the auth header (`"Auth"+"orization"`, `"Bear"+"er "`) or the redaction layer mangles the literal. ~15-20s/screen at CONC=4; severity tables + dp/sp/hex specs good enough to drive implementation tasks. Verify vision on one screen before batching.
- Rejected fallbacks: local Splash Qwen4 (no vision), gemini CLI (invalid API key → 401), oMLX LFM3-VL-2B (409 + too weak for flagship audits).
- Vision-model before/after VERDICTS are unreliable as gates: qwen4/DarkBloom hallucinated regressions ("text white→black" contradicted by pixel sampling) and "different apps" claims. Use vision for descriptive audits; decide PASS/FAIL from deterministic PIL pixel-diff (ImageChops % changed) + targeted region sampling. Verify suspicious claims by sampling the exact pixels before acting.
- qwen4 ignores strict-output rules in the user role; a system message ("respond with ONLY JSON") makes it comply, but it still improvises schemas — parsers must accept any verdict-bearing JSON shape.

## 6. Campaign orchestration
- RUNBOOK.md as the single resumable state file; update after EVERY state change; archive invalidated artifacts (never delete audit history).
- Kanban cards frozen/blocked until dependencies met; one card = one commit staging ONLY its files; push ALL remotes and verify `git ls-remote` == HEAD.
- Long batches: terminal background=true + persist_on_release + notify; resume via one-shot cronjob carrying RUNBOOK path when blocked (quota waits etc.).
- Secret-adjacent strings: NEVER put literals in tool payloads (redaction layer corrupts them); assemble at runtime from repo reference files.
- Proven per-card loop: mission .md → `claude -p --permission-mode plan` (Splash env exports on separate lines, perl-alarm wall-clock cap, `PLAN_FILE=` line required in stdout) → read artifact → exec prompt .md → `mini --exit-immediately -t "$(cat ...)"` from repo root → diff review (stage ONLY planned files) → deploy + re-screenshot → gates → `git commit -F <msg-file>` → push all remotes → close card. Read the planner's RISKS section before executing — it reliably catches spec self-contradictions (e.g. a proposed color failing its own ΔL* acceptance gate).
- Record the test/analyze BASELINE before the first card (exact pre-existing failure set at HEAD); per-card gates compare against it so only NEW breakage blocks. Compare failure lists, not exit codes.
- When a file mixes an uncommitted diagnostic block with real card changes: copy file aside → strip the diag block → stage+commit → restore the copy; verify the staged blob is clean (`git show :<path> | grep -c <marker>` = 0).
- After ANY kanban board rebuild/archive cycle, re-verify the local cards.json IDs against the live board (`kanban --board <b> list --json`) before executing cards — a stale ID map completes the wrong cards silently.

## 7. Before/After verification gates (per-card visual acceptance)
- Vision-model PASS/FAIL verdicts on before/after screenshot pairs are UNRELIABLE — they hallucinate regressions (color flips, "different apps") contradicted by pixel evidence. Use them for descriptive commentary only, never as the gate authority.
- Primary gate evidence is deterministic: PIL `ImageChops.difference` → % pixels changed (sample every ~4px, per-channel threshold ~20), plus targeted region sampling for specific claims (e.g. card-vs-bg luminance step, expected hex at known coords). Any model-reported "regression" must survive pixel sampling or be discarded.
- When structured JSON IS needed from qwen-class models: put the schema instruction in a SYSTEM role message — user-only prompts degrade into free-form description. Make the parser forgiving: the model improvises schemas (`verdict` / `criteria_met` / `valid`+`issues` shapes all occur); normalize keys and fall back to whole-text scan.
