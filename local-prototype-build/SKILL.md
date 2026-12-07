---
name: local-prototype-build
description: Use when building a local prototype from a brief.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
tags: [prototype, local-app, dashboard, kanban, git, web]
metadata:
  hermes:
    tags: [prototype, local-app, dashboard, kanban, git, web]
    related_skills: [kanban]
updated: 2026-12-03
---

# Local Prototype Build

Build a small, real, runnable version of a concept end-to-end — not a stub, not a plan.

## When to Use

- A chat brief asks to turn a scoped idea into something runnable locally with a dashboard (e.g. "build crisis-comms monitoring").
- The deliverable should be a private git repo + kanban board + working code, not a document.

## Procedure

1. Clarify the brief: scope, non-goals, what "done" means. One-screen plan before writing code.
2. `gh repo create <name> --private` then local dir: `git init -b main`, add `origin`, first commit + push (README, .gitignore, dir skeleton).
3. Create a dedicated kanban board (`hermes kanban boards create <slug>`), switch to it, decompose into one task per deliverable. Keep bodies plain single-line text — no single quotes or shell metacharacters inside `--body` (write to a temp file and use `--body "$(cat /tmp/body)"` if the body needs them).
4. Implement one task at a time, in this order: data/schema + sample seed → behavior spec (SKILL.md + references/) → automation definition (n8n workflow JSON + README) → dashboard (static UI + stdlib HTTP server) → approach note + README run instructions.
5. After each task: `git add -A && git commit -m "feat: ..." && git push`, then `hermes kanban complete <id> --summary "<what shipped> + verification evidence"`. One task = one clearly-labeled commit.
6. Validate by running, not by reading: start the server via `terminal(background=true)` (it stays for long-lived servers), probe the endpoints with curl/urllib, confirm JSON + HTML, then keep the process alive or terminate it deliberately. Confirm scraped/sample data actually appears in the API and rendered HTML.
7. Final: board audit, `git status` + `git log` vs `origin/main` — must be in sync.
8. If the brief asks to expose the dashboard publicly: cloudflared one-off tunnel → see `references/public-exposure.md`. Verify LIVE by public curl (200), never by local curl only.

## Hard rules

- Sequential, one task at a time — never parallel delegation unless the user explicitly asks.
- Sample data is labeled SAMPLE everywhere it surfaces; never present it as production or verified.
- Human-in-the-loop gates (legal, publish, CSD verify) stay placeholders/human steps — never fabricate an automated approval that bypasses them.
- Never publish externally. Dashboard serves on 127.0.0.1.
- Verify the artifact actually runs: curl endpoints and rendered HTML, not just file presence.
- "Live" means verified publicly (curl the tunnel/zone hostname returning 200) — never claim it's live when only local curl works. If the edge/zone is down (e.g. whole zone returns 530/1033), say so and show evidence.
- Never fabricate verification, approval, or a publish that didn't happen.

## Support files

- `references/dashboard-server.md` — stdlib static-UI + JSON-API server pattern, /api/scrape POST pattern, smoke-test recipe
- `references/rss-scraping.md` — key-less RSS scraping + severity classification + dedupe/merge recipe
- `references/public-exposure.md` — one-off cloudflared tunnel exposure recipe + pitfalls
- `references/standalone-html.md` — self-contained single-file HTML bundle builder + node syntax check
