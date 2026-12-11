---
topic: Open-source repos to build a natural-language → AWS architecture diagram tool
source: deep-research (web_search + gh api license verification, 2026-12-11)
date: 2026-12-11
---

# NL → Beautiful AWS Architecture Diagrams: Open Source Building Blocks

## TL;DR verdict

The space splits into three patterns: **canvas web apps**, **diagram-as-code engines**, and **agent skills**. For a *fully permissive* (MIT/Apache/BSD/MIT-0) tool, the strongest single base is **DayuanJiang/next-ai-draw-io** (Apache-2.0, ~37.5k★) — a working NL→draw.io app with official AWS icons, 25 AI providers incl. local/Ollama. For a minimal DIY backend, **mingrammer/diagrams** (MIT, ~42.9k★) turns LLM-written Python into polished PNG/SVG with AWS node styles. One hard caveat: **AWS's official icon assets are NOT permissively licensed** (© Amazon, AWS terms; the PlantUML sprite pack is CC-BY-ND) — code licenses are permissive, icon assets carry their own terms.

All license/star/push data below **CONFIRMED via GitHub API on 2026-12-11** unless marked README-claimed.

## Pattern 1 — Canvas web apps (prompt → editable diagram)

| Repo | License | Stars | Notes |
|---|---|---|---|
| [DayuanJiang/next-ai-draw-io](https://github.com/DayuanJiang/next-ai-draw-io) | **Apache-2.0** | 37,511 | Web + desktop + MCP server. NL → real draw.io canvas, official `aws4` icon library, AWS/Azure/GCP/K8s shapes, version history, exports .drawio/PNG/SVG. 25 providers: Bedrock, OpenAI, Anthropic, Ollama (local), OpenRouter… Reads Terraform/CDK/CFN via MCP. Pushed 2026-12-11. |
| [dmux/OpenArchFlow](https://github.com/dmux/OpenArchFlow) | **MIT** | 34 | Next.js PWA, exactly this use case: NL → interactive AWS diagram, Terraform HCL export (50+ resource types), AWS Pricing API cost estimates, deploy to MiniStack local AWS emulator, Google-Drive sync, local WebLLM offline mode. Young (Feb 2026), pushed 2026-11-12. |
| [Itz-Agasta/OpenDiagram](https://github.com/Itz-Agasta/OpenDiagram) | AGPL-3.0 ❌ | 82 | Excalidraw-canvas NL→diagram, typed DiagramSpec + ELK layout, BYO key. Great design (LLM decides *what*, code decides *looks*) but **copyleft** — excluded for a permissive product. |
| [harishkotra/SketchStack](https://github.com/harishkotra/SketchStack) | none ❌ | 2 | Ollama + draw.io/Excalidraw MCP. **No license = all rights reserved.** |

## Pattern 2 — Diagram-as-code engines (LLM emits code/DSL → render)

| Repo | License | Stars | Notes |
|---|---|---|---|
| [mingrammer/diagrams](https://github.com/mingrammer/diagrams) | **MIT** | 42,853 | The classic. Python DSL → PNG/SVG via Graphviz; first-party AWS/Azure/GCP/K8s/on-prem node sets in official style. Ideal deterministic backend: LLM writes ~30 lines of Python, you render. Browser playground exists (Pyodide). Needs Graphviz binary (EPL, separate program — no contamination). |
| [jgraph/drawio](https://github.com/jgraph/drawio) | **Apache-2.0** | 9,850 | draw.io editor/engine; ships the `aws4` shape library every AI tool above renders into. Self-hostable rendering target. |
| [mermaid-js/mermaid](https://github.com/mermaid-js/mermaid) | **MIT** | 91,416 | `architecture-beta` diagram type (v11.1+); groups/services/edges with cloud grouping. Default icons are generic (cloud/database/disk/server); **AWS icons via Iconify pack registration** (`logos:aws-lambda` etc.). Renders natively in GitHub/Markdown. Full managed AWS icon picker is Mermaid Chart (commercial) — OSS core stays MIT. |
| [terrastruct/d2](https://github.com/terrastruct/d2) | MPL-2.0 ❌ | 26,102 | Beautiful but weak-copyleft; its TALA architecture-layout engine is **proprietary/paid** (watermark without license). Excluded. |
| [plantuml/plantuml](https://github.com/plantuml/plantuml) | LGPL-3.0 ❌ | 13,478 | Weak copyleft (GPL/LGPL/Apache/EPL/MIT choices exist for distribution, repo itself LGPL). Excluded for strict permissiveness. |

## Pattern 3 — Agent skills (prompt → diagram via your coding agent)

| Repo | License | Stars | Notes |
|---|---|---|---|
| [cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design) | **MIT** | 81,461 | #1 GitHub trending. Editorial design system as an agent skill: self-contained HTML+inline SVG, 54 diagram types (architecture, deployment, dependency graph…), brand-matching from your site, imports/redraws draw.io/Mermaid/Excalidraw. Solves the "beautiful" half; not AWS-icon-native. |
| [vidanov/aws-architecture-diagram-skill](https://github.com/vidanov/aws-architecture-diagram-skill) | **MIT** | 188 | Prompt → `.drawio` with a **verified catalog of 270+ stencil names** + layout/style rules — fixes the #1 failure mode (AI-guessed stencil names → empty boxes). Works with Claude Code, Kiro, ChatGPT custom instructions. |
| [aws-samples/sample-drawio-mcp](https://github.com/aws-samples/sample-drawio-mcp) | **MIT-0** | 26 | AWS-official MCP server: create/read/update draw.io diagrams programmatically (mxGraph XML JSAPI, Node+browser, 100% local). MIT-0 = most permissive (no attribution). Pre-release alpha. |
| [kwilcz/graphally](https://github.com/kwilcz/graphally) | **Apache-2.0** | 27 | Agent writes HTML/CSS + JSON connections → browser layout → routed SVG/PNG; AWS & Azure icons; architecture/network/BPMN/sequence/Terraform-repo diagrams. |
| [tuoxie2046/GenAI-DrawIO-Creator](https://github.com/tuoxie2046/GenAI-DrawIO-Creator) | **Apache-2.0** | 11 | Plan–tool–reflect agentic loop over draw.io XML with validation + optional VLM visual inspection; 34+ shape libraries. |
| [carlosmgv02/diagram-ai-generator](https://github.com/carlosmgv02/diagram-ai-generator) | **MIT** | 12 | MCP server: stepwise provider→category→node lookup, then JSON→diagram with real provider icons. |
| [hemv-857/vizarch](https://github.com/hemv-857/vizarch) | **MIT** | 0 | NL → structured SVG, 188+ cloud icons, Sugiyama auto-layout. Tiny/unproven but clean idea. |
| [sagoyanfisic/cloudforge](https://github.com/sagoyanfisic/cloudforge) | **MIT** | 0 | LangGraph 7-stage pipeline: NL → 20-27-service AWS architecture + Well-Architected scoring. PoC-grade reference implementation. |
| [NicolaSabino/drawio-aws-arch-generator](https://github.com/NicolaSabino/drawio-aws-arch-generator) | none ❌ | 0 | No LICENSE file → unusable legally. |

## Adjacent / excluded

- [patrickchugh/terravision](https://github.com/patrickchugh/terravision) — **AGPL-3.0**, 1,709★. The most complete diagram⇄Terraform双向 tool (official AWS/Azure/GCP icons, 385 AWS types, MCP). If AGPL is acceptable for internal use it's outstanding; for a permissive product it's out.
- [eraserlabs/eraser-io](https://github.com/eraserlabs/eraser-io) — MIT, 49★. Eraser's open-source diagram toolkit/DSL renderer. Note: Eraser's hosted AI (DiagramGPT) is **not** open source; the skill in that repo calls their paid API.
- [excalidraw/excalidraw](https://github.com/excalidraw/excalidraw) — MIT, 137,247★. Canvas engine if you want hand-drawn-style output (OpenDiagram's base).

## ⚠️ The icon-asset caveat (matters for "fully permissive")

Code license ≠ asset license. The **official AWS Architecture Icons** (aws.amazon.com/architecture/icons) are © Amazon under AWS's own terms — not OSI permissive. Consequences:
- [awslabs/aws-icons-for-plantuml](https://github.com/awslabs/aws-icons-for-plantuml): sprites/macros are **CC-BY-ND 2.0** (no derivatives!), code MIT.
- [MKAbuMattar/aws-icons](https://github.com/MKAbuMattar/aws-icons) (MIT repo) re-packages official icons for npm/CDN — repo MIT, assets still © AWS.
- draw.io's `aws4` library and mingrammer/diagrams' AWS nodes embed/redistribute these assets.
If you ship a commercial permissive product, either accept AWS's icon terms (they permit use in diagrams/docs) or substitute generic/vendor-neutral iconography. Nothing in this space solves that for you — it's inherent to AWS branding.

## Recommended stacks

**A. Fastest to "beautiful" (fork & extend):** `next-ai-draw-io` (Apache-2.0) — swap in your model/gateway, keep draw.io canvas + aws4 icons + edit/export. Add `diagram-design` (MIT) styling pass for editorial polish.

**B. Minimal DIY service:** your LLM → emit `mingrammer/diagrams` Python (MIT) → render PNG/SVG server-side. Deterministic, diff-able, version-controlled; add `vidanov`-style stencil catalog if you go the draw.io route instead.

**C. Agent-native (fits Hermes/Claude Code):** `vidanov/aws-architecture-diagram-skill` (MIT, stencil catalog) + `aws-samples/sample-drawio-mcp` (MIT-0) as the rendering MCP + `cathrynlavery/diagram-design` (MIT) for output aesthetics.

**D. Markdown-native:** Mermaid `architecture-beta` (MIT) + Iconify AWS icon pack — diagrams live in Git, render on GitHub.

## References (top sources)

1. github.com/DayuanJiang/next-ai-draw-io (+ docs site next-ai-drawio.jiang.jp/en/docs/aws-architecture)
2. github.com/dmux/OpenArchFlow (+ openarchflow.cloud)
3. github.com/mingrammer/diagrams (+ pypi.org/project/diagrams)
4. github.com/cathrynlavery/diagram-design (+ diagramdesign.dev)
5. github.com/vidanov/aws-architecture-diagram-skill
6. github.com/aws-samples/sample-drawio-mcp
7. github.com/patrickchugh/terravision (+ docs/alternatives.md landscape survey)
8. github.com/Itz-Agasta/OpenDiagram
9. github.com/kwilcz/graphally
10. github.com/awslabs/aws-icons-for-plantuml (icon licensing)
11. mermaid.js.org/syntax/architecture.html (architecture-beta + Iconify)
12. simplify-software.org/blog/mermaid-vs-plantuml (engine/license comparison, Nov 2026)
13. open-diagram.dev/compare.md (nine-tool license matrix)
14. github.com/sagoyanfisic/cloudforge, github.com/hemv-857/vizarch, github.com/tuoxie2046/GenAI-DrawIO-Creator, github.com/carlosmgv02/diagram-ai-generator

*License/stars/push dates confirmed via GitHub API (`gh api repos/...`) on 2026-12-11. Feature descriptions are README-claimed (UNCONFIRMED beyond repo metadata) unless a comparison site independently corroborates.*
