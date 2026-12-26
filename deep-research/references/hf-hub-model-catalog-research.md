# HF Hub Model-Catalog Research

When the task is a filtered model catalog ("find N open-weight models under X params / above Y downloads fine-tuned for domain Z"), drive discovery from the Hugging Face Hub API, not web search — search snippets cannot enforce numeric filters (param count, monthly downloads) and under-cover niche domain models.

## Discovery

- List endpoint: `https://huggingface.co/api/models?filter=<keyword>&sort=downloads&direction=-1&limit=100`. Run one scan per domain keyword (`medical`, `legal`, `finance`, `tutor`, `cybersecurity`, `safety`, `sql`, …) plus pipeline scans (`pipeline_tag=automatic-speech-recognition`, `translation`, `summarization`, `image-text-to-text`, `text-generation`, `fill-mask`). Keyword `filter=` and `pipeline_tag=` both work; combine with `sort=downloads` or `sort=trendingScore`, `direction=-1`.
- Pipeline-tag scans rank by downloads and MISS newer or niche families — after the tag scan, run supplementary `search=<family-name>` queries for every known family in the domain (e.g. for VLMs: smolvlm, internvl, qwen-vl, moondream, florence, granite-vision, gemma, paligemma, minicpm) and merge candidates before resolving. A top-downloads-only list drops exactly the recent releases the user cares about.
- `full=true` on the list endpoint does NOT embed `safetensors` metadata (the field returns null) — do not attempt param filtering at list stage. Collect candidates with a cheap download floor (the user's minimum-download gate), then resolve params per model.
- Per-model truth: `https://huggingface.co/api/models/<repo_id>` → `safetensors.total` = exact param count; license from `license:<x>` tags; `downloads` = trailing-30-day count (this is the "monthly downloads" figure users mean); `downloadsAllTime` = lifetime.
- Gated repos (MedGemma, ShieldGemma, Stable-Code family, etc.) return HTTP 401 without agreement acceptance — label them "gated, accept terms" in the report instead of silently dropping or retrying.
- Models with no `license:` tag: fetch `<repo>/raw/main/LICENSE` or the README frontmatter to identify custom licenses (DeepSeek License, inf, Sarvam research, Qwen research) before labeling anything commercial-friendly.

## Candidate hygiene (before per-model verification)

- Exclude quant/conversion mirrors (`gguf`, `mlx`, `onnx`, `coreml`, `-int8`, `Q8_0` in repo id, `-mic` suffixed copies) and unauthorized merges (`uncens`, `abliterat`, `heretic`, `unbound`) — they inflate download counts and duplicate the family they mirror.
- Exclude internal testing/placeholder repos (`*-internal-testing/*` orgs, `tiny-random-*`, `trl-internal-testing`, `optimum-intel-internal-testing`) — they carry ~zero real params and CI-driven download counts that can exceed production models, so they slip through "under N params" gates as junk rows.
- Family-dedupe: normalize repo id (strip org, version/instruct/it/base suffixes), keep the top-download entry per family. When one org yields dozens of near-identical variants (size ladders, per-language copies), keep ONE representative so the list stays diverse across domains — diversity across purposes usually beats depth within one family unless the user asked for it.
- Apply the user's numeric gates (params < N AND downloads ≥ M) only AFTER per-model resolution — list-stage metadata is too thin to filter on.

## Verify & report

- Resolve params + license for EVERY included model via the API; never cite counts from memory, blogs, or model cards (stale and often wrong). A nominal size in the repo name is NOT the param count — branded "2B" models routinely resolve above 2B (vision tower + embeddings push safetensors.total past the marketing number); apply numeric gates only to the resolved value, and when a flagship candidate misses the gate at the boundary, state its actual count and the miss explicitly instead of silently dropping it.
- Deliverable shape: grouped tables by task family with columns model repo · builder · task/domain · params · monthly downloads · license; then theme notes, a license mix tally, and caveats (download figures fluctuate weekly — state the check date; gated/research-license entries called out explicitly). Attach the rendered `.html` per the normal Telegram delivery flow.
- Rate-limit politely: ~0.2–0.4s sleep between per-model calls; a few hundred resolutions fit in one `execute_code` run under the 5-min cap — checkpoint resolved data to a scratch JSON so a timeout doesn't restart the sweep.
