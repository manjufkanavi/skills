---
name: android-adb-ui-automation
description: "Use when automating Android emulator UI through adb."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [macos, linux]
metadata:
  hermes:
    tags: [android, adb, uiautomator, emulator, screenshots, ui-testing, flutter]
---

# Android Emulator UI Automation via adb/uiautomator

## When to Use
- Capturing a screenshot state matrix (light/dark/small-width/empty/rich/form/auth) for visual audits or regression baselines
- Driving tap-based UI flows (login, forms, navigation) without Appium/espresso
- Deploying a rebuilt APK to an emulator and capturing before/after states
- Any scripted interaction with an Android emulator whose UI has no deep links or test hooks

Drive an Android emulator's UI without Appium: screenshot matrices for visual audits, tap-driven form/navigation flows, theme/density state passes, and deploy-and-capture loops for app changes. Runs the driver script ON the host that has adb (often a remote server reached via ssh).

## Core loop: dump → parse → act → verify

- `adb shell uiautomator dump /sdcard/ud.xml` + `cat` → parse `<node>` attrs: `text`, `content-desc`, `bounds="[x1,y1][x2,y2]"`, `clickable`, `focused`, `class`, `password`. Bounds give tap centers; `content-desc` often carries the real label (Flutter exposes semantics there, `&#10;`-joined — HTML-unescape it).
- Tap via `adb shell input tap X Y` at node center. ALWAYS re-dump after anything that changes layout (IME opening, sheet sliding, navigation landing) — coordinates go stale the instant the screen animates.
- Screenshot: `screencap -p /sdcard/shot.png` → `pull`; sanity-check file size (>10KB) — a tiny file means a blank/failed capture, not a dark screen.
- Wait-for-state instead of fixed sleeps: poll `dump | grep <marker-label>` in a loop (bounded tries) before acting. Cold starts and post-login redirects vary in duration; fixed sleeps race them and taps land on the launcher.

## Text input & focus pitfalls (Flutter especially)

- `input text` spaces: pass `%s` for a space inside a single-quoted device-shell arg (`input text 'foo%sbar'`); `%20` gets mangled (the `%2` is eaten by the device shell).
- Tapping a SECOND text field often does NOT move focus while the IME is open — Flutter resizes/scrolls the form and reported bounds go stale, so the tap lands on the old layout. Proven traversal: tap first field → type → `input keyevent 66` (ENTER = IME "next") moves focus to the next field → type → ENTER again ("done", closes IME). Verify focus moved by re-dumping and checking `focused="true"` on the expected node BEFORE typing.
- `keyevent 111` (ESC) hides the IME but can ALSO dismiss bottom sheets/dialogs — never use it as a neutral "hide keyboard" when a sheet is open. On plain screens (no sheet) it is the safe way to close the keyboard before dumping/submitting.
- A submit tap that appears to do nothing: don't re-tap blindly — check the SERVER side first (`docker logs <api>` for the request + status code). A 200 with the UI still on the same screen means a client-side validation/guard rejected the form, not a dead button; and a missing request means your tap never reached the button (stale coords or wrong node).
- Submit-on-ENTER forms: after ENTER submits, the submit button no longer exists — treat a "Sign In button MISS" following ENTER as possible SUCCESS and verify by resulting screen state, not by the tap result.
- Password fields carry `password="true"`; their text reads back masked/empty — verify by focus + post-submit screen state, never by field content.
- **Login/submit loops: prove credentials server-side FIRST, then reset state — don't re-tap.** If a submit appears dead, curl the auth endpoint directly with the same credentials (a 200 proves the account side is fine). Correct credentials + repeated silent submit failures = corrupted client/form state (stale focus, half-filled fields from earlier attempts): recover deterministically with `pm clear <pkg>` → onboarding walk-through → fresh entry, instead of burning iterations on tap variants. Fields pre-filled from a previous attempt are a strong corruption tell.
- **Exact-match finder returns zero candidates → grep the RAW dumped XML for the label** before rewriting the matcher: the text may live in `text`, `content-desc`, or `resource-id` differently than assumed (Flutter often exposes the button label only via semantics, doubled or nested inside a parent node). Inspect the actual node attrs, then adjust the match source.

## Targeting rules

- Label matching collides with body text ("No expenses yet — tap + to add" vs the "Expenses" nav tab). Score candidates: exact-label match > clickable > document order; for bottom navigation, restrict matches to nodes whose center-y is in the bottom ~15% of the screen.
- Substring matching on short action labels hits SUBTITLE/body text first (searching "sign in" matches "Sign in to continue splitting expenses" above the button). When a page contains both a descriptive sentence and a same-word button, filter to EXACT equality on `(text || content-desc).strip().lower()` and pick the intended instance (usually the lowest/largest); log all exact-match candidates before tapping so a miss is diagnosable.
- Flutter nav/semantics labels often arrive DOUBLED (text + content-desc concatenated: "Home Home", "Profile Profile") — exact-equality matching against the visible label then misses everything. Match nav tabs by SUBSTRING within the bottom-nav band, and reserve exact matching for single-source labels (picker options like "Dark").
- Unlabeled icon buttons (bell, gear, avatar) expose empty text AND content-desc — locate by corner-position anchors or by dumping the clickable-node list and matching geometry.
- Flutter text fields often carry EMPTY text/content-desc while exposing `resource-id="..."` (from `Semantics(identifier:)`) and a `hint="..."` attribute — match form fields on those BEFORE falling back to positional EditText ordering (index among `class="android.widget.EditText"` nodes); searching only text/desc makes every labeled-field lookup miss and burns iterations.
- Dump AFTER sheet/dialog animations settle (~1.5s post-tap) or you parse the page underneath the scrim.

## App state management

- Fresh/auth-flow captures: `pm clear <pkg>` resets to first-run (splash/onboarding/login); re-login via the form flow afterwards.
- Between flow groups, hard-restart instead of trusting Back stacks: `am force-stop <pkg>` + `monkey -p <pkg> -c android.intent.category.LAUNCHER 1` + ~5s wait. Back from a camera/scan screen can EXIT the app entirely, stranding subsequent steps on the launcher (symptom: dumps show Gmail/Chrome/YouTube labels — detect and restart, don't tap ahead).
- To RECOVER foreground mid-flow without losing in-memory app state (themes, unsaved form state), use bare `monkey -p <pkg> -c android.intent.category.LAUNCHER 1` (no force-stop): it resumes the existing task. Reserve force-stop for intentional clean-state resets — it wipes memory-only state.

## Theme & density state passes

- Determine whether the app honors SYSTEM dark mode (`adb shell cmd uimode night yes`) or carries an IN-APP theme picker (Settings → Theme). Apps with their own ThemeMode provider frequently ignore system mode — and that state may be memory-only, resetting to default on every restart. In-app-theme screens must then be captured in ONE session with NO restarts between them; verify persistence before designing the tour.
- Theme/radio picker options typically AUTO-APPLY and dismiss their sheet on tap — do NOT press Back afterward; on root-level screens Back can exit the whole app. Verify application by sampling a background pixel (dark theme ⇒ near-black scaffold), not by re-opening the picker.
- Small-screen stress pass: `wm density 480` on a 1080px-wide device = 360dp logical width. RESTORE the original density at the end — forgetting poisons every later capture.

## Remote emulator host pattern

- When the emulator lives on another host (adb bound to its localhost), run the driver THERE: write the script locally → `scp` to /tmp → `ssh host 'python3 /tmp/tour.py' < /dev/null` (ssh eats stdin inside loops). Never assemble quoted ssh one-liners for multi-step UI driving — generate one script with `shlex.quote()` on interpolated values and ship it.
- Deploy-and-capture loop for app changes: rsync working tree (exclude .git/build/.dart_tool) → remote `flutter build apk --debug` (or gradle) → `adb install -r <apk>` → force-stop + relaunch → capture. Keep the remote build dir warm across iterations; first Gradle build is slow — warm it before the campaign, not during.
- Git does NOT track empty directories: an asset dir declared in pubspec/manifest but empty vanishes on fresh clone and breaks the build ("unable to find directory entry"). `mkdir -p` every declared asset path on the build host before the first build.

## Verification habits

- After every navigation-intended tap, dump and grep for the destination screen's marker label before the next step. A MISS means stale coordinates or a colliding label — re-dump, rescore, retry; never blind-tap ahead.
- Log every step (timestamp, action, resolved coordinates, resulting labels) to a tour log — when a capture matrix comes back wrong, the log localizes the first bad step instantly.
- Scaffold: `templates/emulator_tour.py` — generalized dump/parse/tap/shot/wait/restart driver with a plan-as-steps-list format; adapt SERIAL/pkg and define plans.
