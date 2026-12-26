# Vite/Rollup — Code-splitting heavy deps (slow first load)

Symptom: a Vite+React SPA loads slowly in the browser; HTML/TTFB is fast but the page stays blank or "Loading…" while large JS downloads. Root cause is almost always a heavy dependency (code editor, chart lib, swagger UI, big icon set) **statically imported into the entry chunk**, so the browser must fetch megabytes before first paint.

## Diagnose (measure, don't guess)
1. Time it: `curl -sS -o /dev/null -w 'ttfb:%{time_starttransfer} total:%{time_total}\n' https://<app>/`. Fast TTFB + slow paint ⇒ subresource problem, not the server.
2. List what the browser eagerly fetches — the `modulepreload` links in the SERVED html:
   `curl -sS https://<app>/ | grep -oE 'rel="modulepreload"[^>]*href="[^"]*"'`
   Any multi-MB asset listed here is downloaded on first load.
3. Find the static edge in the entry chunk:
   `ENTRY=$(grep -oE 'assets/index-[^"]+\.js' dist/index.html | head -1)`
   `grep -oE 'from"\./[^"]*<pkg>[^"]*"' "dist/$ENTRY"`  ← a hit means `<pkg>` is a STATIC dependency of the entry.
4. Trace which source module pulls it in:
   `grep -rn "from '<pkg>'\|import .*<pkg>" src --include=*.tsx --include=*.ts | grep -v 'import('`.
   Type-only imports (`import type`) are erased at build and do NOT create a runtime edge — ignore them.

## Fix — React.lazy + Suspense
Convert each heavy consumer to a lazy component and wrap the usage site in `<Suspense>`:
```tsx
const Heavy = React.lazy(() => import('./Heavy'));
// ...
<Suspense fallback={<Spinner/>}><Heavy/></Suspense>
```
Do this at EVERY static import site (often several: app shell, feature pages, modals). One leftover static import keeps the dep in the entry graph.

## The Rollup manualChunks trap (the part that costs hours)
After `lazy()`, the dep may STILL be statically imported by the entry and modulepreloaded. Cause: in `build.rollupOptions.output.manualChunks`, returning a **named** chunk for the heavy package (e.g. `if (pkg==='monaco-editor') return 'monaco-vendor'`) lets Rollup hoist a shared async helper (`__awaiter`/`__generator`, minified to one symbol) into that named chunk; the entry reuses the same helper, so Rollup emits a STATIC `entry → <named-chunk>` edge and preloads the whole chunk.

What does NOT fix it:
- `tsconfig.json "importHelpers": true` + a `tslib` manualChunk — the helper is inlined inside the prebuilt dependency bundle (e.g. monaco's esm), not imported from tslib, so it stays in the dep chunk.
- Splitting the dep's internal subpaths into another named chunk — same hoisting, same edge.

What WORKS: `return null` for the heavy package in manualChunks. `null` means "no manual chunk", so Rollup merges the dep into the chunk(s) that DYNAMICALLY import it (your lazy component) instead of a shared named chunk the entry depends on. The dep then disappears from the entry's static imports and from modulepreload, loading only when the lazy route/component mounts.

```ts
manualChunks(id) {
  if (!id.includes('node_modules')) return;
  const pkg = id.split('node_modules/')[1].split('/')[0];
  if (['react','react-dom','scheduler'].includes(pkg)) return null; // UMD stays in main
  if (pkg === '<heavy-pkg>') return null;  // ← merge into lazy importer, NOT a named vendor chunk
  return pkg;
}
```

## Verify
- `grep -c '<pkg>' dist/index.html` → 0 (no preload).
- `grep -oE 'from"\./[^"]*<pkg>[^"]*"' "dist/$ENTRY"` → empty (no static edge).
- Sum first-load JS: total bytes of every `src/href="/assets/*.js"` in index.html — should drop dramatically.
- The lazy chunk still exists and is reachable on demand (HTTP 200 when requested directly) — it is deferred, not deleted.

## Test fallout
Lazy components resolve asynchronously, so synchronous `getByTestId(...)` on their stubs fails ("Unable to find element"). Wrap those assertions in `await waitFor(() => expect(...).toBeInTheDocument())` and import `waitFor` from @testing-library/react. Before blaming your change for OTHER failures, confirm they are pre-existing by `git stash`-ing and re-running on the clean tree.

## Redeploy (Docker-baked frontend)
If the frontend image bakes `dist/` (multi-stage Dockerfile), repo edits are invisible until you rebuild the image AND recreate the container — then re-measure against the PUBLIC url, not just local dist. Match the live image's architecture first to avoid emulated builds (see the iacgenie-local-dev frontend-rebuild recipe).
