# Flutter / flutter_test pitfalls

Distilled rules for running, debugging, and gating Flutter test suites
(`flutter test`, widget tests, `flutter analyze`).

## Failure-name extraction: carriage returns first

`flutter test` writes progress with `\r` (carriage return), not newlines. Any
grep/sed pipeline matching `<file>_test.dart: <name> [E]` on raw output captures
contaminated names — `+N ~N -N` progress counters glue across `\r` boundaries —
so set-diffs against a baseline manufacture phantom "new failures". Normalize
before comparing, and use the SAME extraction for baseline and current runs:

```bash
tr '\r' '\n' < out.txt | grep -oE '[a-z_]+_test\.dart: .*\[E\]' \
  | sed -E 's/[[:space:]]+$//' | sort -u
```

This matters most in campaign/batch gating where a folded baseline is diffed
against every later run — a one-sided normalization bug looks like a regression
on every subsequent card.

**Path-prefix variant of the same trap:** baselines hand-folded from older logs
carry RELATIVE names (`foo_test.dart: Test name`) while fresh extractions keep
the runner's ABSOLUTE paths (`/home/.../test/foo_test.dart: Test name`). The
sets then differ on all entries — every line "changed" — while the actual
failure sets are identical. Before declaring FAIL_SET_DIFFERS, normalize BOTH
sides to bare filenames (`sed -E 's|^.*/||'`) and re-diff; only a post-
normalization difference is a real regression. When in doubt, print both sorted
lists side by side rather than trusting a single diff verdict.

## `testWidgets(..., skip:)` is `bool?`, not a reason string

Unlike package:test's `test()`, flutter_test's `skip` parameter takes a boolean;
a string reason is a compile error. Document the reason in a comment directly
above the skipped test (and on the tracking ticket).

## One hanging widget test poisons the whole suite

Symptom: a suite that ran in seconds suddenly exceeds any wall-clock cap, and
the log's last passing-test line sits idle for minutes. Cause: a fake-async test
whose widget tree never settles. Classic triggers:

- `pumpAndSettle()` after showing a SnackBar — its auto-dismiss Timer (~4 s)
  keeps the binding busy; teardown then also asserts "A Timer is still pending
  even after the widget tree was disposed".
- `pumpAndSettle()` after a route transition (`context.push`, Navigator push) —
  the transition animation plus stream re-emissions can keep scheduling frames.
- Any repeating AnimationController or unclosed Timer left running at test end.

Diagnosis: run each test FILE individually under `timeout` with elapsed-time
logging (`start=$(date +%s); timeout 90 flutter test test/<file>.dart; echo
$(( $(date +%s) - start ))s`). The file that blows the budget is the culprit —
not necessarily the newest change. One hang blocks every subsequent test in the
file and inflates the whole-suite runtime past any gate cap.

Fixes, in order:
1. Replace `pumpAndSettle` with bounded pumps past the entrance animation:
   `await tester.pump(); await tester.pump(const Duration(milliseconds: 400));`
2. Drain pending timers at test end:
   `await tester.pump(const Duration(seconds: 5));`
3. If the PRODUCT logic is verified correct by inspection and sibling tests
   cover the screen, `skip: true` with an inline comment + tracking ticket.
   An honest documented skip beats a suite-wide timeout that blocks every
   downstream gate; never leave a known hang in the suite "to fix later".

## "Failed to load" en masse = ONE shared-file compile break

When many unrelated test files all report `loading ... [E] Failed to load`, do
not debug each file — the shared import graph points at a single broken file
(router, theme, DI providers, base widgets). Read the FIRST compiler error in
the output (not the last), fix the shared file, and the load errors resolve
en masse. Observed shape: an executor wrapped each page in a custom transition
page but typed the wrapped builder as `WidgetBuilder` (1-arg) while calling it
with `(context, state)` — go_router needs `GoRouterWidgetBuilder` (2-arg); one
typedef mistake produced "Too many positional arguments" plus a builder-type
mismatch at every route, breaking every test file that imported the router.

## The test harness injects widgets — scope type-count finders to the subtree

`MaterialApp`/`Scaffold`/`Center` wrappers contribute their own framework
widgets (e.g. a `CustomPaint` for text rendering), so a global
`find.byType(CustomPaint)` count is polluted by +1 vs. what the widget under
test actually paints — `findsOneWidget` fails with "Found 2", and a
reduced-motion branch that should paint nothing fails with "Found 1". Scope
every type-count assertion to the widget's own subtree:

```dart
Finder _paintsUnder(Type t) =>
    find.descendant(of: find.byType(t), matching: find.byType(CustomPaint));
expect(_paintsUnder(ConfettiBurst), findsOneWidget);
```

Same rule for any `find.byType(X)` count where X is also used by framework
chrome (Scrollables, RepaintBoundaries, Semantics wrappers).

## Lazy lists build only visible children — enlarge the surface for presence assertions

A `ListView`/`SliverList` lays out only what fits the test viewport (default
800x600 logical px ≈ first 1–2 sections of a settings-style screen). Asserting
that an off-screen section's title exists fails with "Found 0 widgets with text
X" even though the code is correct. For section-presence/order tests, set a
tall surface and reset it in teardown:

```dart
tester.view.physicalSize = const Size(1080, 2400);
tester.view.devicePixelRatio = 1.0;
addTearDown(tester.view.resetPhysicalSize);
addTearDown(tester.view.resetDevicePixelRatio);
```

Alternatively `tester.ensureVisible(find.text(...))` + scroll per assertion —
but one tall surface is cheaper when MANY items must coexist in one frame.

## AnimatedSize-wrapped view swaps need a pump past the animation

When a tap swaps the visible view inside an `AnimatedSize` (options → progress
→ success patterns), `_export()`-style handlers set state synchronously but the
layout animates over ~300 ms; a single `pump()` after the tap renders an
intermediate frame where the new view's labels are not laid out yet, so
`find.text('Preparing…')` finds nothing. Pump past the animation before
asserting on the swapped-in content:

```dart
await tester.tap(find.text('Export Report'));
await tester.pump();
await tester.pump(const Duration(milliseconds: 350)); // > AnimatedSize duration
```

Distinct from the pumpAndSettle HANG above: here settling is safe and required;
the bug is asserting one frame too early.

## A provider-reading root widget breaks bare `pumpWidget(RootApp())` smoke tests

The moment the app root becomes a `ConsumerWidget`/`ConsumerStatefulWidget` that
reads a provider (theme mode, locale, session) — especially in `initState` — the
existing whole-app smoke test dies with `Bad state: No ProviderScope found`
thrown from `ProviderScope.containerOf`, and the symptom looks unrelated: the
text assertion reports "Found 0 widgets" because the tree never built. Fix is
one line at the pump site:

```dart
await tester.pumpWidget(const ProviderScope(child: SplitaroApp()));
await tester.pump(const Duration(milliseconds: 100)); // let splash/first frame render
```

This is a predictable casualty of any DI/theme refactor that touches the app
root: audit every `pumpWidget(` call on the root widget when such a refactor
lands, rather than waiting for the suite to go red on an unrelated-looking file.
Diagnosis shortcut: when a root-widget test fails, read the FIRST exception in
the output — a `StateError` about a missing scope precedes and explains the
finder failure.

## Riverpod: `ref.read(streamProvider).valueOrNull` is null unless something WATCHES it

A handler that reads a `StreamProvider` via `ref.read(p).valueOrNull` gets null
in an isolated widget test when no widget subscribes to `p` — the overridden
stream is never listened to, so `valueOrNull` stays null and the handler throws
("User not logged in"-style). In the real app other screens watch the provider;
the isolated screen test must replicate that subscription. Add a watcher that
wraps the screen under test, and make the override unconditional (a watcher in
EVERY test would otherwise hit the real provider, which may await auth init):

```dart
class _CurrentUserWatcher extends ConsumerWidget {
  const _CurrentUserWatcher({required this.child});
  final Widget child;
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    ref.watch(currentUserProvider); // subscribe the overridden stream
    return child;
  }
}
// harness: home: _CurrentUserWatcher(child: const SettingsScreen())
// overrides: currentUserProvider.overrideWith((ref) => Stream.value(_me()))
```

## `.icon` button variants render PRIVATE widget types — type finders match zero

On current Flutter, `FilledButton.icon`, `FilledButton.tonalIcon`, and
`OutlinedButton.icon` build through private `_FilledButtonWithIcon`-family
widgets — the public `FilledButton`/`OutlinedButton` types never appear in the
element tree for these variants (observed across two SDK versions). So
`find.widgetWithText(FilledButton, 'Copy')`, `tester.widgetList<FilledButton>(...)`,
and `onPressed` introspection through those types match ZERO widgets even though
the UI renders perfectly: a type census prints `filled=0 outlined=0` while the
label texts are all present. A "Found 0 widgets of type X" failure on a visibly
rendered button is the private-variant signature, not a missing/disabled control.

Diagnosis recipe — one throwaway probe test (run on the GATE sdk, delete before
commit): count button types and dump the label's ancestor chain:

```dart
debugPrint('filled=${find.byType(FilledButton).evaluate().length} '
    'outlined=${find.byType(OutlinedButton).evaluate().length}');
final anc = find.ancestor(
  of: find.text('Copy guest link').first,
  matching: find.byWidgetPredicate((w) => true),
).evaluate();
debugPrint(anc.map((e) => e.widget.runtimeType.toString()).join(' < '));
// chain reveals: ... < _FilledButtonWithIconChild < _FilledButtonWithIcon < ...
```

Fix: rewrite the assertions BEHAVIOR-DRIVEN so they survive SDK-internal widget
renames — tap by text/icon, then assert observable effects: clipboard writes
(mock the platform channel), fake-service call sequences, snackbar texts,
status-pill transitions. Assert DISABLED state as inert behavior (tap produces
no state change and no further API calls), never `onPressed == null`
introspection through a type the SDK renders privately. Corollary: a child's
"all widget tests pass" claim can describe a transient pre-commit tree state —
re-run the file on the gate SDK against the COMMITTED code before trusting it.
