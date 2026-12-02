---
topic: "Cisco IQ E2E Test Automation Framework"
source: "deep-research lean runner + web search synthesis"
---

# Cisco IQ — Full-Stack E2E Test Automation Framework

## Definition
A unified, Dockerized pytest-BDD + Playwright framework covering UI (Playwright), API (httpx + JSON Schema + Schemathesis), backend (Testcontainers), and LLM-model evaluation (DeepEval + Ragas + Promptfoo) — one pytest runner, one Docker stack, one CI gate.

## Evolution & rationale
- B2B SaaS products increasingly ship LLM-as-core. Testing is no longer "does the UI work" — it is "is the LLM output correct and trustworthy".
- The classic test pyramid inverts for LLM products: the riskiest layer is the LLM layer, not the UI.
- pytest-bdd is the single runner for all layers — no second runner, no second CI config, no second reporting path.

## Mechanics
- L0 Foundation: Dockerfile (Playwright base) + docker-compose.test.yml with healthchecks
- L1 API: httpx + jsonschema + Schemathesis (contract/property-based) — runs every PR
- L2 Backend: Testcontainers (Postgres, Redis, Kafka), session-scoped containers, unique per-test data — runs every PR
- L3 UI/E2E: Playwright sync API, POM, pytest-bdd feature files, traces + screenshots, sharded execution — nightly + release
- L4 LLM evaluation: DeepEval (pytest-native) + Ragas (retrieval metrics) + Promptfoo (comparisons/red team) — PR smoke + nightly regression

## Challenges & problems
- LLM judge calibration drift; golden-set staleness; self-healing masking real bugs; flaky UI tests; AWS OIDC misconfig; feature-file divergence. Mitigations enumerated in the HTML report (Section 13).

## Real-world applications
CI gates on PRs, nightly trunk confidence, release gate on RC, LLM regression gates — all via GitHub Actions with OIDC → AWS (ECS/EKS + RDS + S3 + Secrets Manager).

## Future outlook
Neural-net-driven test generation, visual regression, self-healing locators at Tier 3–4 with intent-anchoring, RAGAS-style retrieval metrics in CI, LLM-scored coverage heuristics.

## References
See the HTML report (Section 14): pytest-bdd docs, Playwright docs, testcontainers docs, LLM eval framework comparisons, GitHub Actions CI/CD guides, Docker Compose test-environment guides, self-healing locators guides, test pyramid references.
