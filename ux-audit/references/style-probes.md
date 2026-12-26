# Style Probes — computed-style audit toolkit

Reusable measurement passes for UI audits when vision analysis is unavailable (or as hard evidence alongside it). Run each probe per route via `browser_exec` js() injection; loop routes in one call, dump results to JSON in the workspace, aggregate afterwards. Set viewport with `cdp('Emulation.setDeviceMetricsOverride', width=…, height=…, deviceScaleFactor=…, mobile=…)` before each sweep.

## 1. Desktop computed-style probe (per page)

Measures: horizontal overflow, rendered font-size histogram, background-color histogram, small tap targets, grid usage, empty-state/skeleton presence. Findings it reliably produces: sub-12px body text, pages with zero CSS grid (flex-only = flat layout), white islands in dark mode (a `rgb(255,255,255)` top entry in a dark page's bg histogram).

```js
(() => {
  const r = { url: location.pathname };
  const de = document.documentElement;
  r.hOverflow = de.scrollWidth > de.clientWidth ? de.scrollWidth - de.clientWidth : 0;
  r.headings = [...document.querySelectorAll('h1,h2,h3')].slice(0,12)
    .map(h => h.tagName + ':' + (h.textContent||'').trim().slice(0,60));
  const sizes = {};
  document.querySelectorAll('body *').forEach(el => {
    if (el.children.length === 0 && (el.textContent||'').trim()) {
      const fs = getComputedStyle(el).fontSize; sizes[fs] = (sizes[fs]||0)+1;
    }
  });
  r.fontSizes = Object.entries(sizes).sort((a,b)=>b[1]-a[1]).slice(0,10);
  const colors = {};
  document.querySelectorAll('body *').forEach(el => {
    const c = getComputedStyle(el).backgroundColor;
    if (c && c !== 'rgba(0, 0, 0, 0)') colors[c] = (colors[c]||0)+1;
  });
  r.bgColors = Object.entries(colors).sort((a,b)=>b[1]-a[1]).slice(0,8);
  let small = 0;
  document.querySelectorAll('button, a, [role=button], input, select').forEach(el => {
    const b = el.getBoundingClientRect();
    if (b.width > 0 && b.height > 0 && (b.height < 36 || b.width < 24)) small++;
  });
  r.smallTapTargets = small;
  const grids = {};
  document.querySelectorAll('*').forEach(el => {
    const d = getComputedStyle(el).display;
    if (d.includes('grid')) {
      const cols = getComputedStyle(el).gridTemplateColumns.split(' ').length;
      grids[cols] = (grids[cols]||0)+1;
    }
  });
  r.gridCols = grids;
  return r;
})()
```

## 2. Mobile tap-target probe (390×844, mobile=true)

The 44px rule (WCAG 2.5.5 / platform HIG). Report the below-44 count AS A RATIO plus labeled samples — "19/27 under 44px" is a finding; "some buttons are small" is not.

```js
(() => {
  const r = { url: location.pathname };
  const de = document.documentElement;
  r.hOverflow = de.scrollWidth > de.clientWidth ? de.scrollWidth - de.clientWidth : 0;
  let small = 0, total = 0; const samples = [];
  document.querySelectorAll('button, a, [role=button]').forEach(el => {
    const b = el.getBoundingClientRect();
    if (b.width > 0 && b.height > 0) {
      total++;
      if (b.height < 44 || b.width < 44) {
        small++;
        if (samples.length < 6) samples.push((el.textContent||el.getAttribute('aria-label')||'?').trim().slice(0,30) + ' ' + Math.round(b.width) + 'x' + Math.round(b.height));
      }
    }
  });
  r.tapTargets = { total, below44: small, samples };
  r.mobileNav = !!document.querySelector('[class*=bottom-0][class*=fixed]');
  return r;
})()
```

Empty samples (`"?"` entries) mean unlabeled icon buttons — enumerate them geometrically; a missing accessible name is itself a finding.

## 3. WCAG contrast math

Extract recurring fg/bg pairs from the codebase (label classes on card backgrounds, button text on button bg, dark-mode sub-text) and compute ratios instead of guessing. Thresholds: 4.5:1 normal text, 3:1 large (≥18.66px bold / ≥24px).

```python
def lum(h):
    h = h.lstrip('#')
    f = lambda c: c/12.92 if c <= 0.03928 else ((c+0.055)/1.055)**2.4
    r, g, b = (int(h[i:i+2], 16)/255 for i in (0, 2, 4))
    return 0.2126*f(r) + 0.7152*f(g) + 0.0722*f(b)

def ratio(fg, bg):
    l1, l2 = sorted([lum(fg), lum(bg)], reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)
```

Recurring failure patterns to test in every Tailwind-ish product:
- Muted uppercase micro-labels (`slate-400` on white ≈ 2.5:1 — fails AA badly; `slate-500` ≈ 4.8 passes; `slate-600` ≈ 7.6 comfortable).
- White text on saturated brand-orange buttons (`#f97316` ≈ 2.8:1 — the primary CTA failing AA is a headline finding; darker shade like `#c2410c` ≈ 5.2 fixes it).
- Dark-mode secondary text one step too dark (`slate-500` on `slate-900` ≈ 3.7 fails normal text; one step lighter passes ~7).
- Any `text-[10px]` / 10px-bold usage — flag regardless of ratio as a legibility finding.

Always compute FIX candidates too (the table "current → fix → result" is what makes the report actionable).

## 4. Dark-mode & token-drift scan (source-level regex pass)

Two execute_code walks over the component tree (skip node_modules/dist/coverage/tests):

1. **Dark-mode coverage**: count light-only classes (`bg-white`, `bg-gray-*`, `text-gray-*`, `border-gray-*`, light `slate-*` text) vs `dark:` variant occurrences per file. Flag files with >3 light classes and 0 `dark:` variants (or a ratio worse than ~1:6). Also grep for conflicting duplicate dark classes (`dark:text-a dark:text-b` — one wins arbitrarily) and `text-white` headings (invisible in light mode).
2. **Token drift**: count `#[0-9a-fA-F]{3,6}` literals per .tsx file. Files with many hex literals while the project ships a token stylesheet = two parallel color systems — P0-class finding; list the worst offenders with counts.

Both scans produce ranked tables that anchor the report's systemic-themes section.

## 5. React-controlled form fill (login walls)

Plain `.value = x` does not update React state; the submit handler fires with empty fields. Use the native setter + bubbling input event:

```js
(() => {
  const setVal = (el, v) => {
    const proto = el.tagName === 'INPUT' ? window.HTMLInputElement.prototype : window.HTMLTextAreaElement.prototype;
    Object.getOwnPropertyDescriptor(proto, 'value').set.call(el, v);
    el.dispatchEvent(new Event('input', { bubbles: true }));
  };
  setVal(document.querySelector('#email'), USER);
  setVal(document.querySelector('input[type=password]'), PASS);
  return [!!document.querySelector('#email'), !!document.querySelector('input[type=password]')];
})()
```

Then click the submit by its stable selector (`[data-testid=…]` survives refactors better than class names). Password values must be read from a file at runtime inside the call — never embedded as literals in tool-call payloads (redaction rewrites secret-shaped tokens and yields bogus 401s).

## 6. Self-contained HTML report with embedded screenshots

- Encode each shot with PIL: resize to ~880px wide, JPEG quality ~60–65, base64 → `data:image/jpeg;base64,…`. A full critique report lands ~200–300KB.
- Do NOT add `loading="lazy"` to data-URI imgs — headless verification reads them unloaded until scrolled and lazy buys nothing for local base64.
- Verify before delivery: (a) base64-decode each URI and check JPEG magic bytes (`\xff\xd8` … `\xff\xd9`); (b) reload the file in the browser and assert `imgs.filter(i => i.complete && i.naturalWidth > 0).length === total`; (c) assert no horizontal overflow (`scrollWidth === clientWidth`) and TOC anchors resolve.
- A stray emoji appearing in `document.title` during browser checks may be harness-added decoration — verify against the file's raw bytes before "fixing" it.
