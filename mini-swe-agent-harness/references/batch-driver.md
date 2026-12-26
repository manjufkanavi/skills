# Batch driver playbook — multi-card supervised execution

Pattern for executing a backlog of kanban cards (or any card-like task list) sequentially
through `mini`, with the supervisor owning verification, commits, pushes, and board closures.

## Spec schema (one JSON entry per card)

```json
{
  "kanban_id": "t_xxxxxxxx",          // board card to complete after gates pass (may be null)
  "title": "F8.1 Org schema",           // human label; logged per attempt
  "timeout": 1800,                      // seconds for the mini run itself
  "prompt": "<full task prompt>",       // self-contained; see prompt anatomy below
  "commit": "feat(scope): F8.1 ...",    // subject line; driver appends 'Kanban: <id>' trailer
  "summary": "<board completion summary>",
  "verify": [
    {"cmd": "<bash -c string>", "cwd": "<expanded-abs path>", "timeout": 900}
  ]
}
```

Rules baked into every entry:
- `cwd` values must be PRE-EXPANDED absolute paths (subprocess never expands `~`). Validate every
  entry with `os.path.isdir(os.path.expanduser(cwd))` before launch; simulate relative interpreter
  paths (`../.venv/bin/python`) against their cwd the same way.
- Gates are BASELINE-AWARE: lint/test only files the card touched. Whole-tree lint on a repo with
  legacy debt is permanently red and wastes retries.
- Gates must be OFFLINE and deterministic (no live services, no network deploys).
- One gate per concern; the driver records rc + output tail per gate so a retry can inject the
  exact failure text back to mini.

## Prompt anatomy (prepend to every card)

A shared GLOBAL RULES block, then the card-specific mission:
- Repo root + branch convention; "tree is clean; RE-DERIVE state at execution" (head revision,
  file presence) — never let the card assume numbering or prior state.
- Pointer to the plan artifact (the Claude Code plan file) + the sections to read first.
- Exact toolchain invocations (venv python path; frontend needs the Homebrew node PATH export).
- Contract invariants that must hold after the card (e.g. isolation-suite tally, single alembic
  head) — stated as exit-0 conditions.
- Explicit prohibitions: no `git commit`/`git push` (supervisor owns them), scratch files in /tmp
  only, no speculative refactors, match house style.
- Submit sentinel: `echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT`.

Cards that must make THEIR OWN atomic commits (e.g. phased migrations) are the exception: grant
commit rights in the prompt, require a `Kanban: <id>` trailer per commit, and let the driver push.

## Driver loop responsibilities

0. **Stdin hygiene in bash `while read` loops:** any command inside the loop body that reads
   stdin (plainly `ssh`, but check every helper too — e.g. `hs() { ssh host "$1" ...; }`) consumes
   the remaining task ids from the loop's redirected file, so the driver exits cleanly after ONE
   card — indistinguishable from success in the exit notification. Append `< /dev/null` to EVERY
   remote invocation inside read-loops, and verify loop health by watching it process ≥2 cards
   before walking away.
1. Resume: load prior results; skip cards whose verdict starts with OK.
2. Per card, per attempt (max 2):
   - Run mini detached-equivalent (captured output); on TIMEOUT with no tree change and no HEAD
     advance, retry once.
   - Junk guard: delete obvious untracked junk (`*.log`, `*.bak`, `tmp_*`, `*.orig`) before any
     `git add -A` — never touch tracked files.
   - Progress check: dirty tree OR HEAD advanced = progress; neither = retry with "interpret the
     task literally" feedback.
   - Run gates; record rc + tails. Failure → retry ONCE injecting the failing gate outputs as
     feedback ("diagnose and fix; do NOT redo finished work").
   - Success path: `git add -A`, commit (subject + `Kanban:` trailer), push, verify remote ==
     local HEAD via `git ls-remote`, then `hermes kanban unblock <id>` + `complete <id> --summary`.
3. Persist results after EVERY card. Wrap each card in try/except — one crash must not kill the
   batch. Log every transition with timestamps.
4. On card failure after both attempts: LOG AND CONTINUE to the next card. Reconciliation happens
   at the boundary, never mid-batch.

## Failure taxonomy & recovery

| Symptom | Diagnosis | Recovery |
|---|---|---|
| Gate rc=127 `No such file` | Bad cwd/relative path in the GATE, not the code | Fix the spec gate; re-run the card — the work is usually already in the tree |
| Gate red on legacy files | Over-scoped lint/test gate | Narrow gate to touched files; re-run |
| Both attempts fail, tree HAS the work | Gate bug, sound work | Supervised manual verification (run the real tests/proofs by hand), then close the card with evidence in the summary |
| Clean tree, no HEAD advance | Mini interpreted loosely or stalled | Tighten the prompt (literal file list), retry once |
| Push not landed | Network/race | Re-check `git ls-remote`; NEVER force-push; re-derive before any retry |
| Card marked done by someone else | Competing dispatcher/worker | Audit its commits against YOUR gates before accepting; integrate or supersede deliberately |

Boundary reconciliation checklist (after the batch, or after any halt):
- `git status` clean; `git log` matches expected card sequence; remote == local.
- Migration chain: single head; EVERY revision file tracked on the remote
  (`git cat-file -e origin/main:<path>` for each new one).
- Contract invariants re-run by hand (isolation suite, key test subsets).
- Board statuses match reality: cards whose work landed get completed with evidence; cards whose
  work is missing get re-queued (fixed gates) — never leave a board lying.

## Competing-writer containment (before launch)

If a kanban dispatcher or other workers share the board/repo:
1. Block (or schedule-freeze) every card the fleet owns; verify ZERO dispatchable cards via the
   board DB (`status IN ('ready','running','claimed','todo')`).
2. Kill rival workers, THEN hunt orphaned mini grandchildren (`pgrep -fl "mini --exit"`) —
   worker-client death leaves them writing to the tree.
3. Never kill the gateway process (it hosts your session); starving the dispatch pool works.
4. Re-inspect `git status` + `git log` immediately before every commit — the tree shifts under you.
