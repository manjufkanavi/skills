# Dispatcher Race Containment (supervised fleet vs gateway dispatcher)

Situation: a supervised batch (executor per card, supervisor commits/pushes/completes) runs in a repo whose kanban board is live. The gateway dispatcher claims dispatchable cards — **`todo` AND `ready`** — within minutes and spawns workers (`hermes_cli.kanban_worker_client` / `agent.managed_worker`) that edit the same clone. Parent links do NOT gate dispatch (they gate completion only); unlinking protects nothing.

## Pre-flight freeze (before the first card)

1. Enumerate dispatchable cards: query `~/.hermes/kanban/boards/<board>/kanban.db`:
   `SELECT id,title,status,worker_pid FROM tasks WHERE status IN ('ready','running','claimed','todo')`
   (or `hermes kanban list --json`).
2. Freeze every card the fleet does not own:
   - ready/running → `hermes kanban block <first_id> "reason" --ids <id2> <id3> ...` (bulk flag; block refuses `todo`)
   - todo → `hermes kanban schedule <first_id> "Frozen <far-future date>: <reason>" --ids <id2> ...` (scheduled cards leave the dispatch pool)
3. Verify by RE-QUERYING: dispatchable must be exactly the fleet-owned cards (or zero). The block/schedule echo lies — trust the query.
4. Do NOT waste time unlinking parents expecting protection.

## Emergency containment (race already happened)

1. Identify workers: `worker_pid` column for `status='running'` rows; corroborate with `ps aux | grep -E 'kanban_worker_client|agent.managed_worker'`.
2. `kill -9 <pids>`. Workers respawn on the next dispatch tick — freezing the board (above) is what actually stops them.
3. NEVER kill the gateway/dispatcher parent process when it hosts your own agent session — you kill yourself. Starve it instead: zero dispatchable cards = no spawns.
4. Damage assessment, in order:
   - `git ls-remote origin main` vs `git rev-parse HEAD` — divergence means foreign pushes landed; reconcile before continuing.
   - `git log --format='%h %ci %an %s'` — commits timestamped BEFORE your fleet started are foreign; audit each against its card's acceptance criteria (a racer's `done` card may still miss criteria or land files in the wrong location — rework or re-site as needed).
   - `git status --porcelain` — stray untracked/modified files: adjudicate per file (keep if gate-verified, quarantine via labeled `git stash push -m "..."`, never blind-delete).
5. Resume the fleet only after: zero dispatchable foreign cards, tree adjudicated, remote reconciled.

## Prevention notes

- Atomic claims make `dispatch` race-safe between dispatcher instances, but NOT between a dispatcher and a human-supervised fleet: one board, one executor at a time.
- **Unblocking a card you intend to execute yourself IS delegation** — the dispatcher claims it within ~60s and spawns a profile worker into the same clone while your supervised executor runs. Supervised-fleet cards must STAY `scheduled` (frozen) for the whole supervised run; close each card at the end with the chain `hermes kanban unblock <id> && hermes kanban complete <id> --summary "..."` in ONE shell invocation (complete refuses `scheduled` cards; the chain minimizes the claim window).
- If a race already hit a supervised card: kill the worker tree (`ps aux | grep -E 'kanban_worker_client|agent.managed_worker'`, kill both PIDs), then `hermes kanban reclaim <id>` to release the claim, then RE-FREEZE with `hermes kanban schedule <id> "Frozen <far date>: supervisor executing"` — blocking alone will not hold a card the dispatcher re-claims. Check `git status --porcelain` immediately: a clean tree means the racer made no edits and nothing needs adjudicating.
- If dispatcher workers and a supervised fleet must coexist, partition by board or by explicit card ownership, and freeze the other side's cards as in the pre-flight steps.
