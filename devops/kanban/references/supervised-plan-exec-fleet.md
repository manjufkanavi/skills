# Supervised Plan→Execute Fleet (Claude Code plans, mini executes, Hermes verifies)

Use when the user asks to drive kanban cards through a split harness — e.g. "use
Claude Code to plan, mini swe agent to execute, verify commit and push" — with
Hermes as the single supervisor owning git, gates, and card closure. Complements
the single-driver pattern (`templates/mini-batch-driver.py`); this is the
two-phase, pipelined variant where planning and execution overlap.

## Phase 0 — Prepare (before anything launches)

- **Confirm machine roles BEFORE launching anything.** When dev, verification, and
  the board span multiple machines, ask/state explicitly which machine plans,
  which executes, which runs the verification toolchain, and which hosts the
  board — do NOT assume verification runs wherever the repo clone lives (observed:
  the user corrected the assumption twice — dev+push on the laptop, ALL flutter
  test runs on a separate server, an unrelated VM explicitly out of scope).
  Verification belongs on ONE designated machine with the toolchain installed;
  running build/test tooling on the dev box "just to check" violates the split
  and wastes time on missing SDKs.
0. **Fresh board per campaign.** If the repo's existing board already carries a
   prior campaign's cards (especially in terminal states), create a NEW board
   (`boards create <slug>` + `switch`) instead of appending — done/terminal cards
   are immutable and pollute progress reporting. Cards created via the CLI land
   as `ready` (dispatchable within ~60 s), so freeze them in the very next command.
1. **Freeze the board.** Cards in `ready`/`todo` are auto-dispatched within ~60 s
   and will race the fleet. `hermes kanban block <ids> "<reason>"` (bulk via
   `--ids`), `hermes kanban schedule <id> "Frozen <far date>: <reason>"` for todo
   cards (block refuses todo). Verify zero dispatchable via the board DB or
   `list --json`. Blocked cards close fine with `complete <id> --force`;
   scheduled ones need `unblock && complete` chained in ONE command.
2. **Measure baselines on the clean tree, BEFORE any executor touches files:**
   full test suite + typecheck. Record FAILURE SETS (names/signatures), not
   counts — counts drift as cards land mid-batch. For compiler-style output,
   normalize before diffing: strip positions (`sed 's/([0-9]*,[0-9]*)//' | sort`)
   and compare sets. Test runners need their own normalization: vitest
   failure lines carry trailing durations (`grep -E '^\s*×' | sed
   's/[0-9]*ms//g' | sort`) that differ every run — strip them before
   set-diffing or every baseline comparison false-alarms. Every card's gate =
   ZERO NEW failures vs baseline.
3. **Write one mission file per card embedding SUPERVISOR-VERIFIED facts:**
   file:line refs, API/schema contracts, hard constraints, baselines, verification
   gates. Verified facts make plans fast and turn the planner into a drift
   detector — it spot-checks each fact and reports discrepancies instead of
   guessing.   Pre-write ALL missions up front; they cost nothing while workers run.
   **Mission headers go STALE as main advances** — branch/worktree/base-SHA
   references baked into an up-front mission file are wrong by dispatch time
   (observed: a mission header named a branch deleted waves earlier, and a
   relayed executor nearly worked the wrong tree). The DISPATCH CONTEXT is the
   authority: always state the current worktree path, branch, and base SHA,
   explicitly mark them as overriding the mission header, and when relaying
   through mini, prepend that override into the executor's task text so the
   stale header cannot win.
   **Label every unverified suspicion as a LEAD, never as fact** — a confident
   wrong hypothesis in the mission steers the whole plan (observed: a stated
   "COUNT vs SELECT predicate mismatch" cause was disproven by the planner,
   which traced the real defect to a different helper; designing around the
   wrong cause would have shipped a no-op fix). Require the plan to confirm or
   refute each lead against the tree before proposing changes.
   **Give every card spec MECHANICAL acceptance criteria** — grep counts, exported
   symbol names, test file names, DOM testids — so the supervisor re-runs the
   card's gates verbatim without re-deriving intent. When a master plan lands as
   one big artifact, split it into per-card missions PROGRAMMATICALLY (regex-split
   on `## <card-id> —` headings, append the shared sections — execution order,
   test strategy — plus a SUPERVISOR FACTS block of verified anchors/baselines);
   emit a second `<card>-plan.md` variant per card that strips the executor-only
   facts for the read-only plan-validation pass.
4. **Order cards foundation-first.** Shared primitives (motion presets, reveal/
   layout wrappers, design-system component upgrades) go in early cards; consumer
   pages come later. Every dependent mission must carry a LOCAL-FALLBACK rule
   ("reuse lib/motion.ts if present, else define locally and note the deviation")
   so one failed/stashed card degrades its successors instead of blocking them —
   execution is serialized and a stashed predecessor leaves the tree without it. Conversely, **schedule sweeping/risky cards LAST** (bulk codemods, dead-code deletion, theme/color rewrites): if one parks with its commit landed, its inherited failures pollute the baseline and cascade false-fails onto later cards — keeping them in the final wave contains the blast radius and keeps any park revertable.
5. **Route each card by TYPE before launching anything.** Three shapes, three loops:
   - CODE-CHANGE cards run the full plan→exec→verify loop below — with one
     exception: when the mission file is ALREADY an exhaustive spec (per-file
     deliverables, verified anchors, exact gate commands), skip the planner and
     route straight to Phase 2. The planner is a drift detector for ambiguous
     designs and a pure latency tax on fully-specified ones (observed: on a slow
     local backend, plan runs stalled repeatedly while self-authored exec prompts
     produced clean single-pass executions). Say which path was taken in the
     card summary.
   - OPS cards (image rebuilds, env/config fixes, service recovery — ZERO committed
     repo changes) skip plan mode entirely: write an exec runbook of VERIFIED
     commands, tag any mutable `:latest` image for rollback BEFORE touching it
     (`docker tag x:latest x:pre-<card>-rollback`), execute directly, verify with
     live probes (served-bundle greps for expected feature strings, health
     endpoints, login curls through the real proxy path), and close with an
     evidence summary — there is no commit to push, so say so in the summary.
   - QA/VERIFICATION cards (browser E2E, screenshot evidence, no repo edits) don't
     need the plan loop either: hand a mission file to a delegated subagent (or
     run directly) whose gates are artifact existence + size floor + visual
     confirmation that each screenshot shows its claimed state + honest per-stage
     pass/fail. Fabricated evidence is the cardinal sin — the mission must demand
     honest failure documentation over a clean-looking report.

## Phase 1 — Plan (Claude Code, headless)

- Env: point ANTHROPIC_BASE_URL/MODEL/API_KEY at the local gateway; run
  `claude -p --permission-mode plan "$(cat mission.md)"` backgrounded with
  notify-on-complete, logging stdout/stderr to files, and redirecting stdin
  (`< /dev/null`) — the CLI otherwise pauses ~3 s waiting for terminal input
  per invocation (a warning, not an error), which a multi-card driver chain
  pays on every phase. Cap ~2 concurrent plan
  runs (local inference serializes anyway). For a STICKY local-gateway setup, put
  BASE_URL/MODEL/key in the `env` block of `~/.claude/settings.json` — claude
  applies it per invocation, immune to stale shell-profile exports (which
  otherwise silently hijack every run); probe once with the one-liner below
  after any config change.
  **API key: pass a literal non-empty DUMMY value** (e.g. ANTHROPIC_API_KEY=***
  gateways don't validate it — prove with a one-line probe
  `claude -p "Reply with exactly: OK"` before launching plan runs). NEVER plumb a
  real key out of a config file through tool payloads: the secret-redaction layer
  rewrites secret-shaped literals AND assignments into `***` even inside
  base64-assembled file content written from code cells, silently corrupting any
  launcher script that reads the real key.
- **Preflight the planning harness BEFORE building the board.** Both planning
  routes fail independently: API accounts can be credit-exhausted, and local
  gateways can refuse to load the model (dynamic memory ceiling below model
  size, unsupported architecture). Probe with the one-line completion above AND
  a direct gateway chat-completions call. If the configured route is dead but a
  DIFFERENT local server is known-good (probe its /v1/models), REPOINT the harness
  FIRST — merge an env block into ~/.claude/settings.json targeting the working
  server, then re-probe — rather than abandoning the plan layer; the user prefers
  the plan→exec split preserved over silent substitution (observed: a direct
  "use the local model" correction meant repoint, not fallback). Only if
  repointing also fails, fall back to SUPERVISOR-AUTHORED PLANS — embed verified
  facts (file:line refs, contracts, baselines) in every mission body, run mini
  for execution only — and DISCLOSE the deviation to the user instead of silently
  substituting an untested plan layer. Re-validate with the planner once a route
  is restored.
- `claude -p --mcp-config` takes a FILE PATH, not inline JSON — inline
  `{"mcpServers":{}}` is parsed as the positional prompt argument ("MCP config
  file not found"); write the empty config to a temp file first. Shell profiles
  may export ANTHROPIC_BASE_URL/ANTHROPIC_MODEL globally, silently hijacking
  claude onto a local gateway — strip with
  `env -u ANTHROPIC_BASE_URL -u ANTHROPIC_MODEL` when you need the default auth
  path.
- **Cap plan-mode wall-clock; kill-and-self-author on stall.** A healthy gateway does NOT guarantee a fast plan run: local-model latency is variable (observed one run producing zero stdout and no artifact past 15 minutes while sibling runs on the same gateway finished in 3–5 minutes). Budget ~8 minutes per plan run — poll the log and `~/.claude/plans/` for the artifact; at the cap with no artifact, kill the process and author the exec prompt yourself from direct source reads (verified fallback: yields clean single-pass mini executions). State in the final summary which path was taken. **When the plan run is relayed through a delegate_subagent instead of run directly, give the child a hard wall-clock cap and a SINGLE blocking wait (process_manage wait), NOT a poll loop** — a polling child burns its iteration budget and dies mid-wait, killing the backgrounded plan process with it (observed: a poll-looping planner died at ~70 min with no artifact; the same mission relaunched with one blocking wait finished in ~6 min). macOS has no `timeout` binary, so cap with `perl -e 'alarm <N>; exec @ARGV' claude -p ...`; have the child return a failure sentinel (e.g. PLANNER_FAILED in its findings) plus a fallback (execute from the master plan) so a dead planner degrades instead of stalling the campaign.
- In headless mode the ExitPlanMode/AskUserQuestion tools error out — EXPECTED, not a failure. The plan artifact lands in `~/.claude/plans/<slug>.md` (newest
  mtime); stdout is only a summary + pointer. Treat the artifact as the
  deliverable and read it fully before translating.
- **Make the plan mission demand a machine-readable artifact pointer.** Hard rules
  in the mission: last stdout line MUST be `SPEC_FILE=<absolute path>` preceded by
  a short fixed-shape summary; NO writes to any repo file except the plan artifact;
  no subagent tools; a tool-call budget; open questions recorded in a numbered
  Risks section instead of asked (headless cannot wait for answers — an asked
  question is a dead run). Then locate the artifact by `grep '^SPEC_FILE=' log`
  deterministically instead of guessing by newest mtime, and copy it beside the
  campaign logs so later cleanup can't move it.
- **Pipelining:** while a card executes, launch the next card's plan (read-only,
  disjoint file scopes). Keeps both harnesses saturated with zero contention.
  **Override when the user constrains concurrency** ("one subagent at a time",
  "run one at a time"): serialize EVERYTHING and use the driver-chain variant
  below instead — a half-pipelined fleet violates the constraint just as badly
  as parallel workers.

## Phase 2 — Execute (mini, one writer)

- Translate each landed plan into a SELF-CONTAINED exec prompt: plan path,
  hard constraints distilled from verified findings (including corrections the
  planner discovered), exact baselines + gate commands, and rules: executor NEVER
  commits/pushes/touches kanban; leave the tree dirty; mandatory final summary
  (files changed, exact test counts before/after, typecheck diff result,
  deviations with reasons). Resolve EVERY open question/risk the plan lists into
  numbered SUPERVISOR DECISIONS (matching the plan's Q/risk numbering) before
  writing the prompt — an unanswered question becomes the executor's guess or a
  stall, and the recorded decisions make the card's intent auditable later.
- **ONE writer at a time.** Executors editing the same tree concurrently corrupt
  each other; serialize even when scopes look disjoint — shared page-level files
  (imports, tab registries) are common collision points.
- **Never `unblock` a frozen card to start supervised work.** The gateway
  dispatcher claims any dispatchable card within ~60 s and spawns a competing
  worker alongside your mini. Keep the card `scheduled` for the entire
  execution+verification window; close it only after gates pass, via
  `hermes kanban unblock <id> && hermes kanban complete <id> --summary "..."`
  chained in ONE command. If a dispatcher worker does race you: kill its
  process tree, `reclaim`, re-freeze, then check `git status` — a displaced
  worker that made zero edits costs nothing; one that edited mid-flight
  contaminates your diff.
- **Sibling-card file-scope guards.** When parallel cards share the repo,
  embed each other's ownership lists: the mission AND exec prompt both carry
  an explicit "do NOT edit these files (card X owns them); reference
  read-only" list, so the planner scopes around it and the executor never
  touches it.
- **Reference shared data by FILE PATH, never retype.** When a card needs a catalog
  table, persona/system prompt, or contract that lives in another document, the
  exec prompt says "copy verbatim from <path> (lines N-M)" — retyping shared text
  through a model introduces silent transcription drift.
- Launch backgrounded with notify; log to file; append an exit marker.
- **Smoke-test the executor harness BEFORE launching the campaign.** Run one
  trivial throwaway task through the EXACT launch line (`mini --yolo
  --exit-immediately -t ...` in a scratch dir; assert the expected file appears)
  — config/model/env breakage then costs one probe instead of N burned card runs.
- **Strict-serial driver chain: one background script per card.** When concurrency
  is forbidden, chain the phases inside ONE driver script run as a single
  backgrounded job with notify: (1) read-only plan-validation pass with its own
  wall-clock cap, (2) exec-prompt build that PREFERS the plan artifact and falls
  back to the mission file when no `SPEC_FILE=`/artifact exists (a dead planner
  degrades, never stalls), (3) executor run with cap + exit marker. Emit log
  markers (`PLAN_EXIT=`, `SPEC_FILE=`, `MINI_EXIT=`, `CARD_DONE=<id>`) so the
  supervisor's resume check is one `tail` of the driver log.
- **Bake test-execution hygiene into EVERY exec mission.** Pre-identify the repo's
  known hanging/slow test files (run the suite once yourself; note any file that
  polls the network or runs for minutes) and put an explicit "NEVER run <file>;
  use --deselect <file>" rule into the mission, plus: no custom runner scripts,
  no bulk `ps aux | grep <pat> | kill` loops (the pattern matches the executor's
  own shell/children and self-terminates — SIGTERM/137 with no warning), no
  duplicate background test runs, ONE run per verification pass. An executor left
  to discover a hang burns its step budget fighting it and dies.
- **Dead executor? Triage by tree state, then CONTINUE-mission.** Exit 137 or a
  cosmetic submit failure does NOT mean work was lost. `git status --porcelain`
  plus targeted suite runs show exactly what landed; extract the completed plan
  items and any recorded baselines, then respawn with a CONTINUE mission: "items
  1-N done and verified — do NOT redo; complete items N+1..M", the hygiene rules
  above, and the recorded baseline (counts + failure names) handed over so the
  successor skips re-recording it. Verify the handed-over baseline artifact still
  exists on disk before relying on it.
- **An interrupted DELEGATE child is its own failure class.** Subagents driven
  through delegate_task on local models run slow (~1 min/API call) and can be
  interrupted after a few calls having produced NO artifact — distinct from a
  dead mini executor (tree state shows progress) or a truncated one (summary says
  INCOMPLETE). Prevention: embed an explicit tool-call budget and a mandatory
  final-summary shape in every dispatch context. Recovery: check artifacts first
  (`git status`, report files); for SHORT ops/probe cards whose deliverable is a
  report or probe output, finish inline yourself instead of re-dispatching — a
  fresh child that will die again just burns another timeout window. Re-dispatch
  only for cards with substantial remaining work.
- **CREATE ALL REDIRECT/LOG DIRECTORIES BEFORE LAUNCHING** — a background command
  whose redirect target directory is missing dies instantly with an empty log.
- Keep a STATE.md runbook in the scratch dir (card ids, plan paths, running
  procs, next actions) so any turn can resume mid-flight after context loss.

## Phase 3 — Verify & close (Hermes, never delegate)

- **Truncated executor/subagent = finish it yourself, don't re-dispatch blind.**
  When an executor hits its iteration cap mid-card (summary says INCOMPLETE,
  tree dirty, nothing committed), the recovery is: (1) `git status --short` +
  `git diff --stat` to see exactly what landed vs. what is missing; (2) RUN THE
  EXISTING TESTS FIRST — the failures tell you which validation layer the
  implementation actually uses (e.g. stale tests may pin a schema-level
  rejection while the code moved validation to router-level structured errors);
  (3) align stale tests to the implementation's real contract (unless it
  violates the card spec — then fix the code), write any missing test files,
  remove imports your edits orphaned; (4) re-run to green, commit with the
  `Kanban: <id>` trailer, push, verify `git ls-remote`; (5) close the card.
  Re-dispatching a fresh subagent on top of half-landed work doubles the
  collision surface — the tree already contains the answer. Before re-running any
  gate yourself, check for ORPHANED VERIFICATION ARTIFACTS the capped child
  launched (background test runs with exit markers in a log file OFTEN complete
  after the cap — reuse those results instead of launching a duplicate run).
  BUT verify the exit marker before trusting one: a SIGTERM'd run leaves
  `EXIT=143` or no marker at all (the child's process tree dies with it) —
  killed-mid-run artifacts are worthless; re-run that gate yourself. The hygiene
  rules forbid concurrent duplicate runs anyway).
- **A type-rejection guard must be tested where the type can actually arrive.**
  Framework schema layers coerce wire formats before your validator sees them
  (e.g. pydantic v2 turns JSON `true` into `1`), so an `isinstance(x, bool)`
  guard inside a request handler can be unreachable from the wire. Pin such
  guards with pure-function unit tests against the validator directly, and pin
  the HTTP layer with only the values that survive coercion — otherwise the
  test encodes a contract the API never had.
- **Distrust the executor summary in BOTH directions.** Re-run every gate
  yourself: full suite, normalized typecheck diff, targeted greps proving the
  defect is gone. Inspect `git status --porcelain` + `git diff --stat` — scope
  must match the plan exactly (no stray files, no unexpected touches).
- **A deviating mechanical acceptance grep needs CONTEXT INSPECTION, not an
  auto-fail.** Count-based criteria (`grep -c X → 0/1/N`) miscount whenever the
  symbol legitimately survives a compliant change as an aria-label, comment,
  or definition-plus-binding pair (observed: a "move button X out of the
  header" card left exactly one hit — the relocated trigger's `aria-label`;
  a "bind handler once" card showed two hits — the `useCallback` definition and
  its single binding). Read the surrounding lines of every unexpected hit before
  failing the card or re-running the executor: a context-explained deviation is
  a PASS — record the interpretation in the completion summary so the next
  auditor doesn't re-litigate it.
- **Host-venv tests cannot catch container-runtime version mismatches.** When a fix ships into code that runs inside a pinned container image whose interpreter is OLDER than the host venv running the unit tests, version-gated API calls (a method/keyword added in a later language release) pass every host test and crash only inside the container — the suite is blind to it by construction. Verify any container-bound change against the image's ACTUAL runtime (`docker run --rm <img> <interp> --version`, then grep/exercise the call in-image), not just the host suite; and leave a source-level fence test (regex scan for the forbidden pattern across the affected modules + an AST parse pinned to the image's `feature_version`) so the mismatch cannot silently return after a refactor.
- **Per-layer unit tests cannot catch a CROSS-LAYER wire-contract mismatch.** When a card adds both sides of an API (a frontend service that POSTs + a backend router that guards), each side's suite passes because each is internally consistent — yet they can disagree on a string vocabulary at the boundary (observed: the UI sent a concrete tool id `opentofu` while the router dispatched on coarse families `tofu`/`cm`, so every request 400'd UNKNOWN_STAGE with green tests on both sides). The only catch is firing the real request: when verifying any client/server-boundary change, capture the actual request body (network listener or a `fetch` wrapper) and diff the WIRE field values against the receiver's accepted vocabulary — never trust either side's mocks. Fix at the boundary (a mapper in the frontend service) and pin the wire format in the consumer's test; update any test that asserted the old wire value.
- **Grep worker-written files for redaction residue before gating.** The
  tool-call content pipeline rewrites secret-shaped literals to `***` anywhere in
  payload text — including innocent string literals in config/store/client files
  (storage keys, theme names, anything key/token-shaped) — so a worker's write can
  land corrupted while its summary claims success, surfacing later as test
  failures. As part of verification, grep the landed diff for `\*\*\*`; repair by
  programmatic injection (write_file/python fragment), never by retyping the same
  literal through the same pipeline.
- **Verbatim-text gates are programmatic.** When a card mandates exact text
  (persona/system prompts, legal copy, license headers), extract it from the
  source document and compare character-for-character (length + content equality
  in a one-liner) — visual inspection misses whitespace/quote drift.
- **Red/green-proof security and isolation fixes.** For tenant-scoping or
  access-control changes, stash the fix (`git stash`), run ONLY the new
  regression/isolation tests (they must FAIL), `git stash pop`, re-run (they
  must PASS). A test that passes without the fix proves nothing; this is the
  cheapest way to catch a vacuous test before committing.
- **Run project tests with PYTHONPATH stripped.** The execute_code kernel injects
  its own venv's site-packages into PYTHONPATH, which shadows the project `.venv`
  and produces bogus `ImportError` collection errors that look like code breakage.
  Use `env -u PYTHONPATH <repo-venv>/bin/python -m pytest ...` (or the terminal
  tool, which has a clean env). Re-run clean before blaming the change.
- **Long verifications don't fit in execute_code (≈300 s cell cap).** Two full
  suite runs (in-tree + baseline) exceed it and kill the kernel, losing all
  accumulated state. Run long suites via the terminal tool (foreground ≤600 s,
  else background + notify) or split across separate short calls.
- **Baseline comparison via side worktree.** `git worktree add --detach /tmp/base
  <baseline-sha>` and run the same suite there; the worktree does NOT carry the
  `.venv` — invoke the main repo's venv python with cwd inside the worktree.
  Compare failure SETS, not counts. If repeating the baseline run is too slow to
  redo yourself, trust the executor's recorded worktree comparison only after
  spot-checking one or two of its claimed pre-existing failures at baseline.
- **Parking a card whose partial work was already pushed means FOLDING its
  failure set into the baseline immediately.** The verify-close loop pushes the
  executor's commit even when gates fail and the card ends parked — so the tree
  carries the defect forward, and without a re-baseline every subsequent card
  trips VERIFY_FAIL on the SAME inherited failures and gets falsely parked.
  After any park: re-run the full gate suite at the new HEAD, overwrite the
  baseline artifacts with that output (analyzer error set + test failure-name
  set), and record the accepted failures on the parked card's comment. Fold happens once per park, BEFORE the next card starts — mid-wave re-baselining invalidates the comparison for cards already verified.
- **When several cards park with the SAME failure signature, audit the VERIFIER before the cards.** Identical truncated/empty verify logs across consecutive cards mean the GATE is broken (SSH stream truncated mid-run, suite hung past its cap, RESULT file never written), not that each card regressed. Re-run the suite yourself at current HEAD with a self-bounding wrapper before believing any park — a false park wastes a card and erodes trust in the whole wave.
- **One bad commit cascade-parks every later card in the wave — fix the ROOT once, don't re-fix each victim.** A single card landing a compile break (wrong typedef, wrong constructor) makes every subsequent card's analyze/test gate fail on the SAME shared-file errors, and a naive driver parks them all individually. Before working any parked card, diff its failure evidence against the wave's commit order: if the errors live in files an EARLIER card touched, fix that one root cause, re-verify the combined HEAD, then un-park the whole cascade at once. Distinguish cascade victims (failures in the root-cause card's files) from genuine per-card regressions (failures in the card's own new files) before spending fix-forward retries.
- **The driver's persisted results file races supervisor corrections — reconcile from the board, not the file.** A long-running batch driver loads its results JSON at start and rewrites it at wave end; any correction the supervisor makes mid-wave (un-parking a falsely parked card, recording a fix) is silently clobbered by that final write. Treat the kanban board as the source of truth for card status, and after each wave rebuild/reconcile the local results file from `kanban list --json` statuses rather than trusting the driver's tally. Never edit the results file while the driver is alive expecting the edit to survive.
- **Run remote verification as a self-bounding script that writes a RESULT file; POLL it, don't stream it.** Wrap analyze/test in `timeout N`, append a definitive `VERIFY_PASS/FAIL/INCOMPLETE <sha>` line to a result file on the remote host, and have the driver poll that file (`cat`) until it appears. Streaming a long suite over SSH truncates when the connection or cap hits and reads as a spurious VERIFY_FAIL; distinguishing INCOMPLETE (timeout — retry the verify, no code change) from FAIL (real new failures — fix-forward) stops healthy cards from being parked.
- **Audit every wave at the COMBINED HEAD, not just per-card.** Per-card passes
  prove nothing about the stack: later cards build on earlier parked/landed
  commits, and interactions (shared widgets, stacked test surfaces) surface only
  when the full suite runs at the wave's final SHA. One `pull → analyze → test`
  pass at combined HEAD after each wave, diffed against the folded baseline.
- **Load flakes vs regressions.** Parallel full-suite runs produce timeout flakes
  (e.g. 5 s vitest timeouts) that pass in isolation. Before classifying a failure
  as a regression, re-run the failing suite ALONE; passing in isolation ⇒ load
  flake — note it in the commit/summary, don't chase it.
  **A worker's "flaky"/"pre-existing" label is a CLAIM, not evidence.** When a
  truncated or dying child attributes a failing test to flakiness or a baseline
  problem, disprove it with a true-base isolation probe: check out the BASE sha
  (side worktree) and run ONLY that test file there. Passes at base ⇒ genuinely
  pre-existing/environmental; fails at base ⇒ the worker's own change caused it.
  Never accept a regression-dismissal without the base-sha run, and never let a
  capped child's final summary be the last word on gate status. For frontend batches,
  record the baseline failure set BEFORE the first edit; that recorded set is the
  zero-new-failures reference for every later run.
- **Schema-migration cards need a live DB proof or an honest skip.** When a card
  adds columns/tables, run the migration up → down → up against a scratch database
  if one is reachable: replay-safety of `IF NOT EXISTS` proven by the double apply,
  and a legacy-shaped row inserted between the passes proving new nullable columns
  read NULL. No reachable database ⇒ state that plainly in the final summary —
  never fabricate a DB result; AST chain-guard tests are the automated floor.
  Keep the single-head invariant: update the head-pin test in the SAME commit as
  the migration, and never merge or fork heads.
- Accept documented deviations when empirically justified (executor discovered the plan's snippet didn't work — e.g. async timing forced different test
  waits); reject silent redesigns. Deviations go in the commit message.
- **Out-of-scope defects found during live verification become LINKED CARDS
  immediately.** When a gate exposes a bug outside the card's scope (classic:
  a schema/driver-shape defect that only manifests against the real database,
  not under unit-test fakes), `kanban create` it and `kanban link` it from the
  discovering card BEFORE closing — commit-message footnotes and completion
  summaries get lost; cards don't. If the defect affects production and dev was
  patched manually around it, the follow-up card body must say so explicitly.
- Commit with a root-cause-explaining body + `Kanban: <card-id>` trailer; push;
  verify `git ls-remote origin <branch>` equals local HEAD. Write commit bodies to
  a file and use `git commit -F` — backticks or `$` inside `-m "..."` get silently
  command-substituted by bash and corrupt the landed message (see kanban SKILL.md);
  never force-push a shared remote to repair a cosmetically corrupted message —
  leave the pushed commit and note it. Then
  `hermes kanban complete <id> --force --summary "<what shipped + gate evidence
  + commit sha>"`.
- Scope each commit to the campaign's owned paths (`git add -A <owned-dir>`, e.g.
  `platform/frontend`) and WARN-then-EXCLUDE any dirty files outside them — a
  whole-repo `git add -A` sweeps stray edits from other work into the card's
  commit and misattributes them. When parsing `git status --porcelain` in a
  driver, extract paths with a regex (`^.{3}(.+)$`, then strip quotes) — never a
  fixed offset slice like `line[3:]`: quoting varies by status class (tracked
  modifications are unquoted, untracked/renamed paths may be quoted), so offset
  slicing silently mangles every path it processes and the scope guard passes
  junk through as "in-scope".

## Phase 4 — Ship & visual verification (campaign close)

When the mission closes with "redeploy and show me every page":

1. **Redeploy the artifact.** Mutable `:latest` image tags mean compose alone
   never picks up new code: rebuild the image from the repo Dockerfile (with
   the documented build context), recreate the container, confirm healthy.
   Measure the live image's architecture before building — never copy a
   `--platform` flag from docs/comments. App-specific build/recreate commands
   live in that repo's local-dev skill.
2. **Sweep every route with per-shot verification.** SPA auth gates redirect
   protected routes to the sign-in route SILENTLY — an unverified batch
   capture yields a folder of byte-identical PNGs. After settle, record
   `location.pathname` + `document.title` via page.evaluate and log each
   beside its filename; detect collapse post-hoc by md5-grouping the output
   folder (any hash group with >1 file = redirects happened).
3. **Sequence logged-out before logged-in.** Auth surfaces (sign-in/up,
   password flows) redirect INTO the app when a session exists — clear the
   session keys, capture those first, then re-inject for protected pages.
4. **Inject sessions without pasting secrets.** Read the frontend store source
   for ALL gating keys: framework persist blobs (zustand `name:`) gate just as
   much as the bare token keys the API client reads; setting only the token
   leaves every route bouncing. **Preferred technique — log in through the real
   sign-in form:** fill the inputs with the React native value setter +
   bubbling `input` event, then click submit; the app's own auth code path
   writes every store (persist blobs included), so no route guard can bounce
   you. Reserve direct blob injection for when the form is unavailable or the
   guard reads keys the form never writes — then move the credential blob into
   the browser at runtime from a one-shot localhost CORS HTTP server fetched by
   page.evaluate (check the helper port is FREE first — an occupied port
   answering another service's HTML masquerades as a fetch failure).
5. **Prove integrity when vision is unavailable.** md5 grouping for
   duplicates, a size floor for blank renders, and the route/title logs are
   the verification backbone when the serving model can't see images.

- **Close the lifecycle: the close-out report's limitations list IS the next wave.**
  When a campaign's verification/close-out report enumerates known limitations and
  follow-ups, convert EACH into a card (create → freeze in ONE pass → run the same
  verify-close loop) instead of letting them die as prose. Order by production risk
  (durability gaps — e.g. a fix that exists only as a non-persistent hotpatch — go
  first). For any follow-up whose blocker is environmental (mirror down, service
  unreachable), design the mission to probe up front and close with an honest
  BLOCKED verdict rather than forcing green; an honest block is a completed card,
  a fabricated pass is a corrupted record.

## Process pitfalls

- `ps aux` TRUNCATES long argv lines — grepping for a full command string misses
  live processes. Find children by ppid (`ps -ax -o pid,ppid,...`) or match short
  tokens; `pgrep -fl` on a distinctive fragment works too.
- If the terminal tool wedges (repeated SIGINT/130 on every command), fall back
  to execute_code + subprocess.run/Popen — process_manage polling still works.
  Never conclude a worker died from one truncated ps listing.
- Background-completion notifications arrive duplicated/out-of-order/stale.
  Reconcile against live process state and log-file sizes before acting on one.
- **A host reboot/power event kills every backgrounded plan/exec process with
  no notification.** After any outage, reconcile before resuming: check the
  expected processes are alive, and treat an EMPTY stdout log with no plan
  artifact (and no exit marker in stderr) as "killed mid-run" — relaunch from
  the mission file, never assume partial output is usable. Persist card ids,
  plan paths, and next actions in the STATE runbook so relaunch is one command.
- **Post-outage SERVICE reconciliation is separate from process reconciliation**
  — a reboot restores the machine to its *compose/boot-time* state, not to the
  state you curated before the outage. Re-verify all four before resuming work:
  (1) **Frozen-set resurrection**: intentionally stopped containers (and
  `--restart=no` policies) can come back — orchestration re-applies compose or
  the policy resets across boot; re-audit the intended running set and re-apply
  stops rather than assuming yesterday's freeze survived.
  (2) **Sealed secret stores**: Vault/OpenBao-style stores come back SEALED
  after any host restart; unseal (t-of-n shares) before trusting any dependent
  service, and prove it (`seal-status` → sealed=false).
  (3) **Cosmetically-unhealthy healthchecks lie in both directions**: a
  healthcheck that shells out to a binary missing from the image (wget/bash not
  found) reports `unhealthy` forever while the service serves fine — read
  `.State.Health.Log` and probe a REAL endpoint (HTTP status, realm config,
  psql ping) before restarting anything; only transient startup races (state
  downloads, DB migrations) deserve one restart + re-check.
  (4) **Restart-policy audit**: confirm `systemctl is-enabled docker` and that
  platform containers carry `unless-stopped`/`always`, so the NEXT reboot
  self-heals what this one broke.
- A planner correction found on one card belongs in later cards' exec prompts too, whenever the same subsystem is touched — carry discoveries forward.
- **Frozen (`blocked`) children usually stay frozen across parent completion —
  verify, don't assume either way.** In a supervised sequential fleet, children
  blocked with a phase-gate reason remained `blocked` after the parent went
  `done` (the auto-promote release behavior applies to `todo`/`ready` children,
  and a quiet dispatcher releases nothing). Before dispatching the next card's
  worker, confirm actual status with `list --json` — and never re-`block` a
  blocked child to "refresh" it (that trips the unblock-loop detector into
  triage).
- **mini's submit marker is cosmetic.** The final
  `echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT` frequently reports returncode -1 /
  "action was not executed" even when the whole task landed; MINI_EXIT=137 means
  the executor killed something (often itself in a cleanup loop). Never judge an
  executor by its exit code — judge by `git status`, diff scope vs the plan's
  file list, and your own gate runs.
