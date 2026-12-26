# Batch diagram generation (N architectures through the production chain)

Use when the user asks for MANY diagrams ("generate 10 …") or wants the renderer validated across diverse topologies. Full UI generation costs ~5–10 min each (codegen + diagram, worker concurrency 1); this recipe exercises the SAME normalization/audit/render chain in seconds per architecture. Use full UI generation only when validating the end-to-end flow (clarify → diagram gate → codegen).

## Procedure
1. **Author raw LLM-style fixtures**: plain mxGraphModel XML per architecture — ad-hoc anchors/waypoints, long `<br>` labels, fixed-position icons (the messy shapes the normalizer must clean). Diverse domains/scales; complex sets should include nested `container=1` groups and multi-hop flows.
2. **Run the production chain** (backend venv python): `upgrade_aws4_xml` → `normalize_drawio_document` → `audit_edge_overlaps`. All must pass with 0 violations before rendering. NOTE: `upgrade_aws4_xml` lives in `services/aws4_styles.py`, NOT `services/diagram_render.py` (importing it from diagram_render raises ImportError).
3. **Render**: `drawio --export --format png --scale 2 --border 20 --output out.png in.drawio --disable-gpu --no-sandbox` for delivery; also export SVG for ground truth.
4. **Ground-truth verify EVERY diagram** with the container-aware SVG parser (see `diagram-ground-truth-verification.md`) — repo audit alone has missed real overlaps here. Any nonzero inventory → fix the fixture/layout, don't ship.
5. Deliver the PNGs (Telegram MEDIA: lines, one per architecture, each named for its domain).

## Pitfalls
- **XML-escape fixture labels**: `<br>` and `&` inside `value="…"` attributes make `ET.fromstring` fail with "not well-formed (invalid token)". Escape `&`→`&amp;`, `<`→`&lt;`, `>`→`&gt;` when building cells; draw.io still renders the unescaped-after-decode `<br>` as a line break. Escaping AFTER building the string (a single `esc()` helper applied at cell-construction time) is the reliable pattern — patching labels post-hoc misses call sites.
- **Color-map KeyErrors**: keep the tile-color lookup complete for every category used in fixtures (analytics, ml, …) or fixture generation dies mid-run.
- **Benign warnings are still signal**: `label suppressed — no clean position` / `straddles a container border` during batch runs mean the candidate generator has a gap for that topology — record which architectures trigger them and revisit rather than treating batch output as uniformly clean.
