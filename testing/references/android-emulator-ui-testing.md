# Android Emulator UI Testing via adb (No Vision Model)

Use when driving an Android app in an emulator (often Docker-hosted, adb on a
host port) for E2E verification, and no vision-capable model is available on
the inference server.

## Procedure

1. **Reachability.** `adb devices`; a Docker emulator usually publishes adb on
   a host port (e.g. `127.0.0.1:5555`). Use `adb -s <serial>` on every call —
   multiple devices/serials are common.

2. **See the screen via OCR.** `screencap -p /sdcard/x.png` → `pull` →
   `tesseract x.png -`. OCR text is sufficient for navigation decisions;
   don't block on vision models.

3. **Find tap targets from the hierarchy, not guesses.**
   `uiautomator dump /sdcard/ui.xml` → pull → parse `clickable="true"` nodes
   → compute bounds centers. A tiny helper script (dump + parse + print
   centers) pays for itself immediately.

4. **Input.** `input tap X Y`, `input text STR`, `input keyevent` (67=DEL,
   4=BACK, 66=ENTER, KEYCODE_WAKEUP to wake). Special characters in
   `input text` can be mangled — verify, don't assume.

   **Driving a multi-field auth form** (the part that burns the most time):
   - Move between fields with `input keyevent KEYCODE_TAB`, NOT by tapping the
     next field — taps frequently fail to move focus, so every subsequent
     string lands in the first field and you get "valid email" errors on a
     well-formed address.
   - Fields ACCUMULATE across attempts: a DEL-loop that partially clears leaves
     a corrupted value (`...examplevexamplecom`) that no later attempt repairs.
     When a field is polluted, `pm clear <pkg>` + relaunch and retype from empty
     rather than trying to salvage it.
   - `input text` silently drops/strips `@`, `.`, `#`, `%`. Punctuation works via
     keycodes (56=`.`, 50=`@`) but mixing them into one string is fragile.
   - **Preferred escape hatch: never type a special-character credential at all.**
     Provision the account through the API (`POST /api/auth/signup` with the real
     email/password from a shell on the app's host), then log in through the UI
     with an ALPHANUMERIC-ONLY password. Verify the wire separately (step 6) so
     UI-typing limits never mask a real integration fault.
   - Discover the signup endpoint's required fields from the OpenAPI doc
     (`curl <host>/openapi.json | jq '.paths["/api/auth/signup"]'`) — the body
     field name is often not what you guess (`displayName`, not `name`), and a
     422 names the exact missing key.

5. **Verify field state BEFORE submitting.** Dump the hierarchy and check each
   field's text/length (password = dot count). Error banners and keyboards
   shift layout mid-flow: a tap intended for a button can land on a keyboard
   key and inject stray characters, producing confusing auth failures.

6. **Observe app behavior.** `logcat -c` → reproduce → `logcat -d | grep
   'I flutter'` (apps often log API requests/responses themselves). NOTE:
   Flutter framework assertion errors may NOT appear in logcat at all — they
   render as the grey ErrorWidget on screen. OCR the screen to capture the
   assertion text as evidence.

7. **Lifecycle.** `am force-stop <pkg>`; relaunch with
   `monkey -p <pkg> -c android.intent.category.LAUNCHER 1`; `pm clear <pkg>`
   wipes data (loses session — plan for re-login); `pm path <pkg>` + `pull`
   extracts the installed APK (strings on `lib/*/libapp.so` reveals baked-in
   config like API base URLs); `pm list packages -f | grep /data/app` lists
   user-installed apps.

8. **Data-layer checks.** On userdebug images `adb root` works → pull the
   app's private DB (`/data/data/<pkg>/app_flutter/*.sqlite`,
   `databases/`, `shared_prefs/`) → inspect with sqlite3 on the host. You can
   push a modified DB back (`chown` to the app uid first) to test
   data-driven behavior or isolate whether a crash depends on synced state.

## Pitfalls

- **Never reuse coordinates from a previous dump.** Any state change
  (navigation, error banner, keyboard) moves widgets. Re-dump → recompute
  centers → tap, every time.

- **Tapping through an open soft keyboard hits keyboard keys**, not the UI
  behind it. Dismiss with keyevent 4 (or ESC) before tapping buttons near the
  bottom of the screen.

- **`input text` stray characters:** after filling fields, verify content via
  dump before submitting; a single appended char causes misleading 401s.

- **uiautomator dump can fail silently** on some screens/transitions — check
  the pulled file is valid non-empty XML before parsing.

- **Flutter ErrorWidget screens:** OCR shows "Failed assertion …
  framework.dart" plus overflow warnings; logcat may be silent. The Flutter
  SDK on the build machine maps assertion line numbers to the exact invariant
  (`<sdk>/packages/flutter/lib/src/widgets/framework.dart`) — read it instead
  of guessing.

- **Ephemeral server JWT keys invalidate stored sessions** on every API
  restart — the app drops to login unexpectedly. Distinguish "app bug" from
  "server config" by checking the server's SECRET_KEY setup before filing UI
  bugs.

- **Isolate regressions with A/B builds:** when a newly-installed fix lands
  next to a discovered bug, build/install the PRE-fix artifact and retest.
  Same crash on old code ⇒ the fix is exonerated; this settles causation
  cheaply instead of archaeology.

- **Flutter login screens defeat label-based targeting.** Flutter TextFields
  often expose NO content-desc/hint in uiautomator dumps (empty strings), and
  the submit button can sit BELOW the ScrollView fold once the soft keyboard
  opens. Reliable recipe: (1) select fields POSITIONALLY — collect all
  `android.widget.EditText` nodes in dump order (email = edits[0], password =
  edits[1]); (2) after typing, if the button is missing from the dump, swipe
  up inside the scroll view and re-dump before tapping; (3) match the button
  by EXACT node text ("Sign In") — substring matching hits decorative copy
  like "Sign in to continue..." first and taps the wrong node; (4) dismiss the
  keyboard with keyevent 111 (ESCAPE), never KEYCODE_BACK — BACK on a shallow
  screen stack exits the app to the launcher mid-flow; (5) after `pm clear`,
  expect an onboarding interstitial (Skip/Next) before the login screen.

- **Server access logs settle "did the tap fire?".** When a UI flow appears
  stuck (dump still shows the same screen), check the API container's access
  log for the request the tap SHOULD have sent: request present + 200 means
  the backend worked and only the UI dump/navigation raced (re-dump after a
  longer settle); request ABSENT means the tap landed on a dead node — fix
  targeting, not the app. This one check prevents hours of blind driver
  rewrites.
