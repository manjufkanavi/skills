---
name: browser
category: computer-use
description: Persistent browser powered by Playwright MCP and Lightpanda engine — web navigation, scraping, form-filling, screenshot, and full-page automation. Not for screen recording / demo videos — use product-demo-video.
---


A persistent, non-headless browser skill powered by **Playwright MCP** with **Lightpanda** browser engine. This is the **default browser** for all interactions — every web navigation, scraping, form-filling, and automation task uses this skill automatically. **Exception: narrated demo/training videos** — use the `product-demo-video` skill instead: it drives its own headless Chrome, because `browser_start_video` can't record a `--cdp-endpoint`-attached (Lightpanda) session.

## Architecture

- **Browser Engine**: Lightpanda (Go-based, WebKit rendering, fast & lightweight) — runs in headed (non-headless) mode
- **CDP Server**: Lightpanda serves Chrome DevTools Protocol on port 9222
- **MCP Server**: `@playwright/mcp` — 40+ browser automation tools, connected to Lightpanda via CDP
- **Transport**: HTTP on port 8931 (`http://127.0.0.1:8931/mcp`)
- **Persistence**: Full session state (cookies, localStorage, login) survives restarts via Lightpanda's SQLite storage engine

## Quick Start

### Launch the Browser

```bash
bash skills/computer-use/browser/scripts/launch.sh
```

This starts two processes:
1. **Lightpanda CDP server** on port 9222 (headed, visible browser window)
2. **Playwright MCP HTTP server** on port 8931

### Check Status

```bash
bash skills/computer-use/browser/scripts/status.sh
```

### Stop the Browser

```bash
bash skills/computer-use/browser/scripts/stop.sh
```

## Configuration

### MCP Client Config

Add this to your MCP client configuration (Claude Desktop, Cursor, Windsurf, etc.):

```json
{
  "mcpServers": {
    "browser": {
      "url": "http://127.0.0.1:8931/mcp"
    }
  }
}
```

### Profile Location

Browser state is stored at: `${HOME}/.nanobot/browser-profile`

This directory contains:
- `lightpanda-storage.sqlite` — SQLite storage engine (cookies, localStorage, sessionStorage)
- `cookies.json` — Cookie jar (read on start, write on exit)
- `http-cache/` — HTTP cache for faster page loads
- `lightpanda.log` — Lightpanda server logs
- `mcp-server.log` — Playwright MCP server logs

## How It Works

When you ask me to browse a website, fill a form, scrape data, or interact with any web page, I use the Playwright MCP tools automatically through the HTTP endpoint at `http://127.0.0.1:8931/mcp`.

### Navigation
- `browser_navigate` — Go to any URL
- `browser_navigate_back` — Go back
- `browser_navigate_forward` — Go forward
- `browser_navigate_screenshot` — Navigate and capture screenshot

### Interaction
- `browser_click` — Click elements by text, selector, or index
- `browser_fill` — Fill form fields
- `browser_select_option` — Select dropdown options
- `browser_hover` — Hover over elements
- `browser_drag` — Drag and drop
- `browser_upload_files` — Upload files
- `browser_press_key` — Press keyboard keys
- `browser_resize` — Resize viewport

> **Stubborn React widgets** (custom comboboxes, autocomplete, MUI/Radix dropdowns):
> `fill()`/naive clicks often fail because state is controlled and menus close on blur.
> Use `pressSequentially` for input, do the whole open→type→select→read sequence in ONE
> `browser_run_code_unsafe` call, and beware sticky-header occlusion + duplicate
> `input[type=text]` selectors. See `references/react-widget-automation.md`.

### Reading
- `browser_get_markdown` — Extract page content as markdown
- `browser_get_text` — Extract plain text
- `browser_get_selectors` — List available selectors
- `browser_get_snapshot` — Get interactive page snapshot
- `browser_get_pdf` — Download page as PDF
- `browser_get_download` — Download files
- `browser_get_cookie` — Read cookies
- `browser_get_network_log` — Read network requests

### State Management
- `browser_storage_state` — Save current auth state to JSON
- `browser_set_storage_state` — Restore auth state from JSON
- `browser_handle_dialog` — Handle alerts/confirmations
- `browser_wait_for` — Wait for conditions

### Vision (Screenshots)
- `browser_screenshot` — Capture current viewport
- `browser_console_messages` — Read browser console
- `browser_handle_file_upload` — Handle file picker dialogs

## Alternate Driver: Hermes `mcp__playwright__*` Tools

When the Lightpanda stack isn't running (or a task needs Chromium fidelity), drive the same Playwright MCP surface through Hermes deferred tools instead: `tool_search` → `tool_describe` (≤10 names per call) → `tool_call` with `mcp__playwright__browser_navigate`, `browser_run_code_unsafe`, `browser_take_screenshot`, etc. Constraints that cost retries here:

- `browser_run_code_unsafe` runs in an ESM VM **without Node builtins**: `require(...)` throws ReferenceError and dynamic `import('node:fs')` throws ERR_VM_DYNAMIC_IMPORT_CALLBACK_MISSING. Do all file persistence OUTSIDE the snippet — return JSON strings and write them with `write_file`, or pass absolute `path:` values to `page.screenshot()` (those write from the MCP server side fine).
- Inside `page.evaluate(...)` callbacks you are in browser context: use `window.location`, never bare `location` (ReferenceError).
- Long polls exceed the tool timeout: split multi-phase tours into separate calls, and wrap each step in try/c accumulating a log array so one failed locator doesn't discard the batch's results. `browser_wait_for` caps its own wait at ~30 s regardless of the requested time, and an in-page Promise-polling loop inside `browser_evaluate` dies at the MCP's 300 s ceiling — for MINUTE-scale waits (LLM generation pipelines, long builds), don't poll in-page: run `execute_code` loops shelling out to `docker logs --since` / CLI status checks, then do one short in-page check when the external signal says done.
- Overlays/popovers: detect via computed `position: fixed|absolute` + size heuristics and dump `innerText`; press Escape between popovers. Unlabeled icon buttons: enumerate `button`s with `getBoundingClientRect()` and filter by size/position — geometry identifies what text/selectors can't.
- A page showing generic failure text ("An unexpected error occurred") tells you nothing — capture the exact exchange BEFORE theorizing: `browser_network_requests(filter='<url-fragment>', static=false)` to find the request index, then `browser_network_request(index=N, part='request-body')` and `part='response-body'`. The response body usually carries the precise validation/contract error (e.g. a min-length violation naming the corrupted field), which separates client-side payload corruption from a genuine server bug.
- Before delivering a screenshot as evidence, verify what actually rendered: `browser_evaluate` returning `{url, title, main.innerText.slice(0,N)}` and confirm the expected content is present. Screenshots silently capture error banners, empty states, or stale pages — the text check makes the reported result match reality.
- **Playwright MCP refuses `file:` protocol navigation** ("Access to file: protocol is blocked") — to exercise locally-built HTML artifacts (mocks, prototypes, single-file apps), serve the directory with `python3 -m http.server <port>` (background process), navigate to `http://127.0.0.1:<port>/<file>`, and kill the server when done. A favicon.ico 404 in console errors is harmless noise — judge boot health by app-level errors only.
- When the serving model has NO vision, never claim visual correctness from a screenshot you cannot see — verify programmatically instead: DOM assertions via `browser_evaluate` (element counts, class/text samples per region) for structure, plus pixel-sampling the saved PNG (e.g. PIL `getpixel` at known coordinates) to prove visual state such as theme swaps or color application.

## Workflow

### Step 1: Ensure Browser is Running

Before any web task, check if the browser is running:

```bash
bash skills/computer-use/browser/scripts/status.sh
```

If not running, start it:

```bash
bash skills/computer-use/browser/scripts/launch.sh
```

### Step 2: Navigate

Use `browser_navigate` to go to the target URL. The Lightpanda browser opens in a visible window on your Mac.

### Step 3: Interact

Use the appropriate tools for the task:
- **Scraping**: `browser_get_markdown` or `browser_get_snapshot`
- **Form filling**: `browser_fill` + `browser_click`
- **Data extraction**: `browser_get_text`, `browser_get_selectors`
- **Authentication**: `browser_fill` for login, then `browser_storage_state` to save

### Step 4: Save State

After any login or important state change, save the storage state:

```
→ browser_storage_state
  State saved to: storage-state.json
```

The next session will automatically restore this state via Lightpanda's persistent SQLite storage.

### Step 5: Report Results

Present the extracted data, screenshots, or results to the user in a clear, concise format.

## Persistent Session Behavior

### Automatic Persistence

Lightpanda's SQLite storage engine persists **automatically**:
- Login sessions survive MCP server restarts
- Cookies and tokens are preserved across system reboots
- Open tabs and scroll positions are maintained
- Form data and inputs are remembered
- HTTP cache speeds up repeated page loads

### Manual State Backup

For critical sessions (banking, admin panels), explicitly save state:

```
→ browser_storage_state
  → Save to: ./auth-state.json
```

Restore on next session:

```
→ browser_set_storage_state { path: "./auth-state.json" }
```

### Isolated Mode (Optional)

For tasks requiring a fresh state, use the `--isolated` flag. This skill uses **persistent mode by default** — isolated mode is only used when explicitly requested.

## macOS-Specific Notes

- **No Xvfb needed** — macOS native display server handles headed mode
- **Lightpanda is visible** — the browser window appears on screen when navigating
- **Accessibility permissions** — May need to grant in System Settings → Privacy & Security → Accessibility
- **Screen Recording** — Grant for Vision Mode (screenshots) in System Settings → Privacy & Security → Screen Recording
- **Auto-start** — Add `launch.sh` to your macOS Login Items for automatic start on boot

## Common Use Cases

1. **Web scraping** — "Scrape the pricing page at example.com"
2. **Form filling** — "Fill out the registration form at example.com/register"
3. **Login automation** — "Log into example.com with username X and password Y"
4. **Data extraction** — "Extract all product names and prices from example.com/products"
5. **Screenshot capture** — "Take a screenshot of example.com"
6. **PDF generation** — "Download the PDF from example.com/report"
7. **File download** — "Download the file from example.com/download"
8. **Social media** — "Post this to my Twitter"
9. **Email** — "Check my Gmail for new messages"
10. **Any web interaction** — The browser skill handles it all

## Error Handling

- If the MCP server is not responding, I will restart it via `launch.sh`
- If a page fails to load, I will retry with a wait
- If an element is not found, I will use `browser_get_selectors` to find alternatives
- If a login fails, I will capture a screenshot and report the issue
- If permissions are denied, I will guide the user to grant them in System Settings

## Storage

- **Browser profile**: `${HOME}/.nanobot/browser-profile/`
- **Lightpanda SQLite storage**: `lightpanda-storage.sqlite` (cookies, localStorage, sessionStorage)
- **Cookie jar**: `cookies.json` (read on start, write on exit)
- **HTTP cache**: `http-cache/` (cached pages and resources)
- **Storage state JSON**: Saved automatically by Playwright MCP

## Notes

- This skill is the **default browser** — it is used for ALL web interactions without asking (**except** narrated demo/training videos → `product-demo-video`)
- The browser runs in **headed (non-headless) mode** — always visible on screen
- Session state **persists across restarts** — no need to log in repeatedly
- Lightpanda provides a fast, lightweight browser engine compatible with Playwright's automation API
- The browser must be launched before use: `bash skills/computer-use/browser/scripts/launch.sh`
