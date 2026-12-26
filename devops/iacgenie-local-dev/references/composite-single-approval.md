# Single-click composite plan approval (fixed efc16b6 + bd3c4ec, 2026-12-22)

## The dead-end bug class
Composite sessions (spec.components spans opentofu + ansible/chef/puppet) on projects with
`cm_sim_enabled=false` hit a PERMANENT 409 at the plan gate:
- `config_preview.generate_preview` persisted ONLY its success path; the honest
  `{status:"sim_disabled"}` doc was returned but never cached/stamped into job metadata.
- `routers/tofu.py::approve_plan` read only `cached_preview` (no GET-parity lazy generation)
  → None → 409 CONFIG_PREVIEW_REQUIRED "missing" on every click.
- Its `usable` predicate rejected honest statuses outright; `_composite_stamp_matches` and
  `approval_service._composite_probe` rejected them too → unapprovable forever.

## Fix pattern (all three consumers must agree)
1. `_finalize(sid, doc)` wraps EVERY terminal return of generate_preview (honest docs are
   deterministic for a given state → stable sha256 → idempotent re-stamps).
2. approve_plan gains GET-parity lazy generation (once, when missing/honest/digest-stale)
   and SIGNS honest previews: the honest doc IS the review content ("CM sandbox disabled
   for project ..."), recorded audit-only as `config_preview_status` in
   `metadata.composite_approval` + loud warning log. Remaining 409s only for true anomalies
   (preview None / freshly-regenerated success doc still digest-mismatched).
3. ONE shared predicate `config_preview.composite_stamp_validity(stamp, preview, plan_sha,
   current_digest) -> (ok, reason_code)` governs approve self-check, GET approved flag, and
   the apply-gate probe. NEVER re-implement stamp checks inline — drift between consumers
   is exactly what created this dead end.
4. Frontend: PlanApprovalPanel renders the (formerly dead-code) ConfigPreviewPanel for
   composite envelopes + disables Approve while the plan loads. ConfigPreviewPanel copy must
   say approving SIGNS the infra plan and records the status (not "approval stays locked").

## Stale gate label on resume (bd3c4ec)
`_escalate` must ALWAYS write `pending_human_gate` (`gate or ""`). A resumed run's LangGraph
checkpoint carries the EARLIER pause's label; omitting the key let the finalizer treat stale
`plan_approval` as the current one → the approval panel re-rendered after a non-approval
(sim-guard refusal). Empty string → finalizer derives "other" from escalation_reason →
honest escalation card (Retry Approve / Abort).

## Adjacent walls — do NOT conflate with gate bugs
- **Sim-guard**: after plan approval, `apply refused: sim_target='none' (requires 'floci')`
  escalates gate=other. `generation_jobs.sim_target` is never written from /workflow/start
  (known wiring gap); operator workaround `POST /api/tofu/{sid}/sim-policy {sim_target:'floci',
  sim_profile_id:'floci-native'}` before the plan node. Check `metadata.pending_human_gate`
  vs `escalation_reason` before theorizing.
- **Spec gate waits for the diagram**: InlineReviewPanel `blockingNow` keeps Approve disabled
  until `GET /api/workflow/{sid}/diagram` is ready (~75 s typical). Native `.click()` does NOT
  fire on these framer-motion buttons — use `page.locator(...).dispatchEvent('click')` via
  browser_run_code_unsafe for BOTH gates.
- **In-memory rate-limit fallback**: backend may hold limiter state in-process (zero
  `rate_limit:*` keys in Redis) — the "clear Redis keys" cure does NOTHING; only a backend
  restart clears the window. A 429 on `/api/generate/status/{id}` renders the legacy spec
  panel regardless of the true gate. Wrong panel + correct `workflow/status` → check 429 first.
