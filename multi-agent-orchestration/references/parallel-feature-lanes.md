# Parallel Feature Lanes — worktree isolation + merge-gate protocol

Class: shipping N features through K<=2 concurrent worker lanes (Hermes subagents,
agy CLI, mini-swe-agent, or any mix) against one repo, with a coordinator owning
integration. Proven on a 5-wave × 2-lane campaign (backend/mobile/web splits per feature).

## Always-on rules

1. **Lane isolation**: each lane gets its own `git worktree` off latest main on its own
   `feat/<slug>` branch (`~/.hermes/worktrees/wt-laneN`). Workers NEVER edit the main
   clone and NEVER push. Coordinator owns all merges, pushes, deploys, board updates.
2. **DO-NOT-TOUCH contract** in every lane prompt: name the peer lane's feature domain
   and its files explicitly. Pair features per wave to minimize shared-file overlap;
   dependent features go in later waves (builds-on ordering), never concurrently —
   **EXCEPT contract-pinned pairs**: a backend lane and a UI lane MAY share a wave when
   the master plan freezes the API contract (endpoint paths, request/response shapes,
   error codes, auth semantics) BEFORE dispatch and both mission files quote it verbatim
   as the build target. The UI lane codes against the pinned contract and defers live
   testing to the wave's merge gate; never let a UI lane guess an unpinned response
   shape — that is the case that must wait for a later wave.
   Related: when a plan's illustrative example string contradicts its own algorithm
   (e.g. a mask example inconsistent with the stated masking rule), pin the ALGORITHM
   as the cross-client source of truth, encode the doc literal as a separate pinned
   test vector, and record the discrepancy in every mission file so lanes resolve it
   identically instead of each inventing its own reading.
3. **Symlink heavy deps** into worktrees (`ln -s <main>/web/node_modules wt-laneN/web/node_modules`)
   so builds/tests work offline; verify `.gitignore` covers them before any commit.
4. **Merge order within a wave is fixed** (decide BEFORE launching: e.g. lane 1 first).
   Merge A → `git merge --no-ff`; rebase B onto new main.
5. **Migration re-chain**: if both lanes added Alembic migrations, rewrite lane B's
   `down_revision` onto lane A's new revision id and `git commit --amend --no-edit` it
   into the rebased commit. Invariant: exactly ONE head after every merge
   (`grep '^revision\|^down_revision' api/alembic/versions/*.py` → linear chain).
   **A recorded head goes STALE between planning and authoring**: re-fetch main and read
   the CURRENT single head immediately before writing a migration's `down_revision`,
   never the head noted in the mission/plan — two migrations authored on separate
   branches off the same now-stale head produce BRANCHED heads that pass every local
   check and only detonate at deploy (migration fails → API container unhealthy).
   Verify the chain (single head, zero duplicate revision ids) at MERGE time, not just
   at the deploy gate.
6. **Fast-forward lanes after each merge**: `git -C <wt-laneN> merge --ff-only -q main`
   so the next task in that lane starts from merged state (workers see peer's code).
7. **Worker self-reports are unverified claims.** Before merging any lane commit:
   - static gates: `python3 -m py_compile` / build / lint on changed files;
   - corruption scan: `git diff <base>..HEAD | grep -c '\*\*\*'` must be 0 (redaction
     layer rewrites secret-looking literals); secret-literal scan likewise;
   - frozen-contract check: `git diff --name-only` must not list protected files;
   - runtime proof where cheap: push the lane branch (backup), then on the test host
     `git worktree add --detach /tmp/check FETCH_HEAD` + run the feature's test file.
     NOTE: the test host can only fetch branches that were pushed — "couldn't find
     remote ref" means push first.
8. **Judge completion by repo state, never narrative**: `git log --oneline -2` +
   `git status --porcelain`. A worker claiming DONE with a dirty tree or missing commit
   is PARTIAL at best. Workers that temporarily restore files mid-run for A/B checks
   are normal — judge only after their run completes.
9. **Count reconciliation beats grepping**: `pytest -q` prints only FAILED lines — you
   cannot grep for passing test names. Reconcile arithmetically instead:
   baseline_pass + new_tests == reported_passed + reported_failed. Same for vitest
   (baseline N/N + added == total).
10. **Bash gate-script pitfall**: `{ grep -q PAT file && { echo FAIL; exit 1; }; } && cmd`
    NEVER runs `cmd` when PAT is absent — grep's exit-1 short-circuits the whole `&&`
    chain, silently skipping the launch. Write negative gates as `{ ! grep -q PAT file; } && cmd`
    and prove the chain fires with a deliberate bad input once.
11. **Force-pushing rewritten backup refs needs explicit user consent.** If an approval
    prompt times out, SKIP the force-push (non-critical if the work is merged on main)
    and record it; never rephrase/retry the same destructive outcome.
12. **Coordinator verification jobs run as background terminal jobs with notify + log
    markers** (`mkdir logs` FIRST; append `*_EXIT=` / `*_DONE` markers). One blocking
    `process_manage(wait)` per job; no poll loops.
13. **Merge-gate battery = ONE parameterized script, reused every wave.** Write a single
    remote verification script taking the expected alembic head as `$1`: pull → compose
    build → `alembic current == $1` + `alembic heads | wc -l == 1` → health curls →
    pytest vs the pinned baseline failure NAME set → frozen E2E suites (each wrapped in
    `timeout N`; exit 124 recorded as TIMEOUT distinctly) → platform gate (analyze error
    count + failing-test NAME-set diff against the baseline set via `diff <(...)`, never
    counts) → APK build + emulator install/launch + logcat FATAL count + screencap.
    Re-running it per wave with a new expected head is the whole regression story; ad-hoc
    per-wave command chains drift and forget steps.
14. **Establish the deploy TOPOLOGY before the first gate, and report scope honestly.**
    Map which host serves which public endpoint (LAN IP vs public domain vs tunnel) and
    whether the gate battery's target IS the artifact users see. If gates verify only a
    LAN host while the user references a public domain, say so explicitly in every status
    report ("verified on <host>; <domain> not updated/verified this campaign") — never let
    green LAN gates imply the public site is current. When the user asks "is X deployed?",
    check what the endpoint actually serves (health marker/build id) before answering.
15. **Serial mode (user caps concurrency at one subagent).** The same mission-file,
    worktree, harvest, and battery machinery applies with K=1: reset the single worktree
    between tasks (`git checkout -B feat/<next> origin/main`, delete merged branches),
    dispatch one child at a time, and remember the cap binds FEATURE WORKERS only —
    coordinator-owned verification batteries and deploys may still run in background
    alongside the active child (they are not lanes).
16. **Budget-capped children often leave a numbered "remaining steps for parent" handoff.**
    Execute it literally instead of re-dispatching: apply any stated fixes (e.g. scrub-masked
    literals rebuilt via chr()), run the stated test commands yourself, verify the stated
    chain sanity, then commit with precise `git add <paths>`. The handoff's claimed states
    ("tree clean", "chain verified") are still claims — re-check each before acting.
    Variant with NO handoff: a max-iterations child reports TRUNCATED but the work is
    COMPLETE-but-uncommitted (hit the cap one command short of `git commit`). Harvest it:
    scope-audit the dirty diff (`git status --porcelain` paths vs task scope, foreign edits
    stashed), re-run the stated tests INDEPENDENTLY yourself (including the peer feature's
    guard suite), verify the migration chain, then stage the exact enumerated paths and
    commit. Never blind `git add -A` on a harvested tree.
17. **Consume-only lanes REPORT cross-domain bugs, never fix them.** When a lane's scope is
    client-side (mobile/web) against a merged backend, bugs found in the backend belong in
    the final report as findings; the lane defends against them client-side (defensive
    parsing, graceful degradation) and moves on. Fixing them inline expands scope past the
    DO-NOT-TOUCH contract and produces unreviewed backend diffs. The coordinator queues the
    backend follow-up after the gate.
18. **Self-committed workers are harvested as-is.** If a worker self-committed and left the
    tree clean, merge it after scope verification even when the commit SUBJECT deviates
    from the mission's suggested message — subject drift is cosmetic; scope verification
    (files touched, gates re-run) is what matters. Never amend or re-commit over a clean
    self-commit just to normalize the message.

## Per-task mission file pattern

Extract one self-contained mission file per atomic task (script it from the master plan):
task section + peer-lane DO-NOT-TOUCH + codebase-corrections block + shared-file conflict
map + test strategy + MEASURED baselines (exact failure NAME sets, lint error counts) +
git rules + execution/verification protocol + structured final-report format (STATUS /
commit SHA / changed files / test results vs baseline / corrections found / deferred).
Baseline-aware gates ("zero NEW failures vs this named set") beat absolute-zero gates on
repos with pre-existing debt.
**Mission headers go STALE when waves are re-paired or lanes re-numbered mid-campaign** —
the extracted file freezes the worktree/branch it was generated with, and a worker dispatched
on it executes in the WRONG worktree (observed: self-commit landed on a retired lane's spare
branch; recovery = `cherry-pick --no-commit` onto the authoritative branch). After any
reshuffle: regenerate or hand-fix every pending mission's Worktree/Branch header, and restate
the authoritative path + branch in the dispatch context with "mission headers may be stale —
TRUST THIS CONTEXT".

## Planner headless pattern (claude -p --permission-mode plan)

- Read-only plan mode produces an artifact + `SPEC_FILE=<abs path>` line on stdout;
  require that literal marker as the completion contract. Plan mode may REFUSE writes
  outside its own plans dir (artifact lands under `~/.claude/plans/` regardless of the
  requested path) — accept any artifact location as long as the `SPEC_FILE=` marker
  points to it; copy it to the canonical path afterward if downstream prompts expect that.
- Cap runtime: `perl -e 'alarm N; exec @ARGV' claude -p ...` (macOS has no `timeout`).
- Dummy API keys: assemble at runtime via `printf '\104\125...'` octal into a var —
  never author a literal key-like assignment in a file (redaction corrupts it).
- Budget the planner in the prompt (max tool calls, "partial plan beats no plan",
  stop-exploring threshold) — local models burn budget walking trees otherwise.
