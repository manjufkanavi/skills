# Harness screenshots of auth-gated / undeployed pages

When the user asks "send me a screenshot of the new/redesigned page" and the page (a) sits behind an auth wall with no documented seed account, or (b) exists only in new code while the deployed container serves an old build: do NOT wrestle the login wall or redeploy — render the real component through a temporary seeded harness.

## Recipe

1. **Build fresh artifacts first** (`npx vite build`, or reuse the dist from the last gate run). Never screenshot a container/image that predates the change — check build timestamps against HEAD.
2. **Create a TEMPORARY harness inside the frontend root** (so the app's own vite aliases/resolvers apply):
   - `harness/<name>.html` — minimal HTML: `<div id="root">` + module script tag.
   - `harness/<name>.tsx` — import the REAL page component; seed stores at module top-level BEFORE `createRoot(...).render()` (zustand: `useStore.setState({...})` — include `isAuthenticated`, current project object, permission functions like `hasProjectEditAccess: () => true`), otherwise effects read empty state and redirect; wrap in `MemoryRouter` with the exact route the page expects; read the variant/tab from `new URLSearchParams(location.search)` so one harness serves many states.
3. **Serve**: `npx vite --port <spare> --strictPort` via terminal `background=true` (shell `&` is rejected). Confirm with curl 200 on the harness URL.
4. **Screenshot with the repo's OWN playwright**: run the script with cwd = frontend root and `NODE_PATH=./node_modules` — scripts living in scratch dirs cannot resolve the repo's node_modules otherwise. Use `fullPage: true` and `deviceScaleFactor: 2`; dark mode = `document.documentElement.classList.add('dark')` (class-strategy Tailwind) + ~800ms settle.
5. **VERIFY WITHOUT EYEBALLING** (vision may be unavailable for the current model): a second playwright pass asserting DOM ground truth before sending anything — target testids present, expected labels/group headers enumerated, banned-class count = 0 (e.g. gradients removed), `document.documentElement.scrollWidth <= viewport width` per breakpoint, zero `pageerror`s captured.
6. **CLEANUP**: `rm -rf` the harness dir, kill the vite process, confirm `git status --porcelain` is empty — harness files must never reach a commit.

## Pitfalls

- Playwright package often expects a newer browser build than the cache holds (`Executable doesn't exist at .../chromium_headless_shell-<N>`). Don't blind-install; list `~/Library/Caches/ms-playwright` and pass `chromium.launch({ executablePath: '<path to an installed build>' })`.
- Store seeding must precede render at module scope; React effects that check auth/project will otherwise navigate away before the paint.
- The deployed frontend container serving stale code is normal between deploys — the harness path exists precisely for this; don't "fix" it by redeploying unless asked.
