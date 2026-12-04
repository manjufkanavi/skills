# Architecture Review Pattern

## Core method (from original architecture-review skill)

Budget the audit economically: the highest-signal findings come from bulk metrics + targeted reads, not from reading everything.

1. **Bulk inventory first** — `wc -l` per directory (skip node_modules/dist/.mypy_cache), `find` for test files (`test_*.py`, `*.spec.*`, `*.test.*`), `git log`/`git ls-files` for tracked secrets, dead artifacts, `.bak`/`.old` files. This turns "is this worth building?" into numbers before opinions.
2. **Structural smells via grep** — dual/parallel orchestration engines (two state machines), files existing in both root and subfolders (`rg -l "<name>"` to map consumers), legacy `.bak2`/`.bak` files, runtime state in-memory.
3. **Targeted reads of high-signal files** — app factory/entry, the two orchestration engines, agent bases, model routers, auth middleware, `base/secret.yaml`, CI workflows, frontend API client + token storage.
4. **Understand the project** — README, architecture docs, code, tests, deployment
5. **Service inventory audit** — classify every dependency:
   - ✅ Solves real user need
   - ⚠️ Nice to have / can defer 3 months
   - ❌ Unnecessary
6. **"One thing" test** — find the project's real moat
7. **Alignment review** — code vs docs, build vs run, phase breakdown
8. **Deliver verdict** — ✅ Good, ⚠️ Tighten, 🎯 Real moat, 📋 Next steps (P0 verified/runtime-breaking → P2 hygiene); pair each finding with the minimal fix

## Shared Pitfalls

- Don't just list problems — pair with recommendations (defer, simplify, keep)
- Don't assume minimalism is always right — informed over-engineering is fine
- Distinguish "I would do differently" from "actively harmful"
- Don't ignore working code — scope review is about future decisions, not past judgment
- **Delegate fallback**: if `delegate_task` fails instantly (e.g. HTTP 404: model not found on the spawned model), do NOT retry the identical delegation — it will fail identically. Switch to direct bulk inspection (`wc -l` per directory, `rg` for duplication/test detection, targeted reads of the highest-signal files).
- **Shell quoting through execute_code**: wrap the shell command in single-quoted Python strings and avoid nested double quotes — a nested `"` inside a `"..."` string is a Python SyntaxError, and over-complex one-liners get rejected by the terminal command parser. Prefer short single-quoted commands or `search_files`/`read_file` over hand-rolled regexes.
- **Zero tests is a finding**: a project advertising "production-ready" with no `test_*.py`/`*.spec.*` files has an unverifiable claim — report it as P0-adjacent even if the code looks mature.
- **Dual engines are the top structural finding**: if the repo has both a custom phase machine and a LangGraph orchestrator (or similar duplicated orchestration), name it the headline issue — it doubles every bugfix and divergence risk.
