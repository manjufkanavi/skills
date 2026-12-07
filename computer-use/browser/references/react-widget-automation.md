# Driving stubborn React widgets (custom comboboxes, autocomplete dropdowns)

Custom React dropdowns (MUI Autocomplete, Radix/HeadlessUI comboboxes, hand-rolled
`role="combobox"` widgets) defeat naive `fill()` / `click()` because their state is
controlled and their menus close on blur/outside-click. Rules that work:

## Input method: real keystrokes, not value-setting

- Use `pressSequentially` (or `type` with per-char delay) to enter text into a
  controlled input. It dispatches trusted key events that update React state.
  `fill()` sets the DOM value but frequently does NOT fire React's onChange, so the
  component's state stays stale and downstream options never render.
- Synthetic `dispatchEvent(new Event('input'))` and calling a fiber's `onClick` prop
  directly are unreliable for these widgets — prefer real keystrokes + a real click.

## Atomicity: one tool call per logical interaction

Each separate browser tool call is a fresh context; a menu that closes on blur or
`mousedown`-outside will snap shut between calls. So do the WHOLE sequence in a single
`browser_run_code_unsafe` snippet:

```
open dropdown -> pressSequentially(text) -> waitForOption -> click(option) -> readBack
```

Cross-call read-backs will see the menu already closed and the selection lost.

## Closing / dismissing menus

- `Escape` often closes the ENTIRE dialog/modal, not just the dropdown — avoid it when
  you only want to dismiss a submenu. Click a neutral in-panel element (a heading) or
  blur the input instead.
- Force-clicks (`{force:true}`) bypass visibility but still may not trigger React's
  synthetic handler if the element is covered; prefer scrolling the target into view
  and clicking its real coordinates.

## Sticky-header occlusion

A `position:sticky` top bar overlays the top of modals/dialogs and intercepts pointer
events ("<header> intercepts pointer events"). Targets near the top of a dialog can't be
clicked. Fix: `scrollIntoViewIfNeeded()` the target, or click lower-positioned elements,
or temporarily hide the sticky header via evaluate before interacting.

## Duplicate-attribute selector traps

When a dialog contains BOTH the open combobox search input AND a real text field, both
are `input[type=text]`. `locator('input[type=text]').first()` grabs the combobox search,
not the intended field — filling it corrupts the model/query. Disambiguate by
placeholder, aria-label, proximity to a `<label>`, or index AFTER confirming the menu is
closed (closed combobox renders a `<span>`, not an `<input>`, so the input count drops).

## Verifying controlled state actually changed

Reading the displayed `<span>` can lag or show the wrong node. To confirm a controlled
value landed, read the component's state indirectly: re-query the field's rendered text
after a `waitForTimeout(~300)`, or check the eventual submit payload / backend record
rather than trusting the ephemeral DOM display.

## General principle

Diagnose the widget's close/input mechanics ONCE (is it controlled? does it close on
blur? what fires onChange?), then encode the winning sequence as a single atomic script.
Avoid repeated trial-and-error across many tool calls — each failed cross-call attempt
loses menu state and compounds the effort.
