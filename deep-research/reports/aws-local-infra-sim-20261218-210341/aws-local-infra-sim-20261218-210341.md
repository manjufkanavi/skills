# Best Open Source Tools to Simulate AWS Infrastructure Locally

**Deep research run:** 2026-12-18 · 25 pages scraped (TinyFish, serialized) · repo stats verified via GitHub API · official docs/matrix pages fetched directly

## 1. Why this question changed in 2026

For a decade the default answer was **LocalStack**. On **March 23, 2026** LocalStack archived its Community Edition repository, moved to a single unified image that **requires an account + auth token**, froze CE security updates, and made commercial CI use paid (free Hobby plan is non-commercial only; commercial seats from ~$39/mo). CONFIRMED via the official repo (archived, last release v4.14.0 on 2026-02-26) and LocalStack's own blog ("The Road Ahead").

The community responded within weeks: **Floci** launched two days before the archival and is now the consensus successor. This report ranks the five tools that matter in December 2026.

## 2. Top 5 (ranked)

| # | Tool | License | Stars | Status | Coverage (services / operations) |
|---|------|---------|-------|--------|----------------------------------|
| 1 | **Floci** | MIT | 32.6k | Active (v2.7.0, Dec 15 2026) | **143 services / 4,507 ops** (official matrix) |
| 2 | **Moto** | Apache-2.0 | 8.8k | Active | 134 service namespaces / 3,352 of 10,544 ops (31.8%) |
| 3 | **MiniStack** | MIT | 5.2k | Active | 60+ headline; official catalog lists **90 service entries**; CloudFormation engine with 161 resource types |
| 4 | **FakeCloud** | AGPL-3.0 | 810 | Active | **107 services / 7,729 ops**; claims 100% Smithy conformance (260,001 variants) |
| 5 | **LocalStack CE** | restricted/frozen | 65k | **ARCHIVED Mar 2026** | ~104 service pages in docs (CE+Pro combined); frozen at v4.14 |

Near-misses excluded: Testcontainers (test framework, not an AWS simulator), AWS SAM CLI / DynamoDB Local / MinIO / ElasticMQ / S3Mock (single-service), LocalEmu (license unclear), cloudemu & nimbus (too small/new).

## 3. Tool deep-dives

### 3.1 Floci — the drop-in successor
- **What it is:** free, MIT-licensed AWS emulator; Quarkus + GraalVM native binary. Same port (4566), same env conventions as LocalStack — swap the image, keep everything else. No account, no token, no feature gates.
- **Scenario coverage:** 143 service entries / 4,507 operations with exact per-operation counts (floci.io/floci/services). Spans core app (S3, DynamoDB, Lambda, SQS/SNS, IAM 181 ops, STS, KMS), events (EventBridge family, Step Functions, SWF, CloudWatch, X-Ray), API/identity (API GW v1+v2, AppSync, Cognito, ACM, Route53), containers/compute (ECS, EC2, EKS, Lightsail, MWAA, ECR, EFS, CodeBuild/Deploy/Pipeline, Batch, Auto Scaling, Beanstalk, ELB), data/AI (Athena, Glue, EMR family, Redshift family, OpenSearch, Bedrock family, SageMaker, QuickSight), databases (Aurora DSQL, RDS, Neptune, DocumentDB, DMS, MemoryDB, ElastiCache, Timestream), messaging (SES, Kinesis, MSK, MQ, IoT Core), security/governance (WAF, GuardDuty, Security Hub, Organizations, Control Tower, IAM Identity Center, Macie…), cost/billing (Budgets, Cost Explorer, CUR), resilience (Backup, Config, FIS, CloudFormation, Cloud Control API).
- **Real infrastructure where fidelity matters:** Lambda, RDS, Neptune, ElastiCache, MSK, ECS, EC2, EKS, OpenSearch, CodeBuild, Managed Flink run as **real Docker containers** (SigV4/IAM auth like production); ECR proxies a real registry; EKS runs k3s; DocumentDB runs real mongo.
- **Use cases:** replacing broken LocalStack CI; local Terraform/CDK/OpenTofu deployments (`AWS_ENDPOINT_URL=http://localhost:4566`); integration tests needing real HTTP endpoints + cross-service wiring; fast ephemeral CI (≈24 ms startup, ≈13 MiB idle, ≈90 MB image vs LocalStack ≈1 GB / ≈143–500 MB); web console at `/_floci/ui`; multi-cloud siblings floci-az / floci-gcp / floci-oci.
- **Limits:** young project (launched Mar 2026); AI-assisted codebase — validate behavior against real AWS for critical paths; smaller community than LocalStack ever had. Independent desk review (K. Riedl, Nov 2026) confirms the claims but advises: use Floci as a fast feedback layer, keep contract/IAM/networking/deployment-fidelity tests in real AWS; "13 MiB" is idle RAM, not total footprint; matrix grew 137→143 entries between v2.4 and v2.7.

### 3.2 Moto — the Python unit-test standard
- **What it is:** Apache-2.0 Python library that mocks AWS at the boto3 level (`@mock_aws` decorator), plus a standalone `moto[server]` mode for any language.
- **Scenario coverage:** 134 service namespaces tracked in the official IMPLEMENTATION_COVERAGE.md; 3,352 of 10,544 operations implemented (**31.8%** overall). 8 services ≥90% complete (incl. DynamoDB Streams, Firehose, EventBridge Pipes/Scheduler, Service Discovery, EBS, Aurora DSQL); weakest: Bedrock (9%), Forecast, Personalize, CodeCommit.
- **Use cases:** fastest possible Python unit tests (in-memory, no network/container); testing S3/DynamoDB/SQS/SNS/Lambda-invocation logic inside pytest; server mode for cross-process or non-Python callers; `/moto-api/` dashboard.
- **Limits:** in-process mode can't test other processes/containers; doesn't exercise the real HTTP/wire layer well enough for Terraform/CDK validation; Lambda has no real runtime. It is a **test double, not an infrastructure simulator**.

### 3.3 MiniStack — real engines behind the mocks
- **What it is:** MIT, Python, pip-installable or Docker; port 4566; positioned explicitly as the free LocalStack alternative.
- **Scenario coverage:** officially "60+ AWS services"; the README coverage matrix actually lists ~90 distinct service APIs — including the full Bedrock family (control plane 66 ops, runtime with streaming + guardrails, Agent 72 ops, Agent Runtime 31 ops, AgentCore), IoT Core/Jobs/Wireless, EMR, EKS, MSK, OpenSearch, WAF, Config, Backup, CloudFront, Route53, CloudFormation (with change sets, drift detection, StackSets), plus IMDSv1/v2 and ECS task-metadata/credential endpoints.
- **Real infrastructure:** RDS spins up **real Postgres/MySQL containers**, ElastiCache **real Redis/Valkey**, Athena **real SQL via DuckDB**, ECS/Lambda real Docker; **Bedrock proxy** forwards Converse/InvokeModel to Ollama, llama.cpp or vLLM for real local LLM completions through the Bedrock API.
- **Unique:** multi-account & multi-region isolation on one endpoint (12-digit access key = account); ~270 MB image, ~30 MB RAM idle, <2 s startup.
- **Use cases:** integration tests that need genuine database behavior; multi-tenant/multi-region topology simulation; deterministic Bedrock-shaped LLM tests; Terraform/CDK/Pulumi against a local endpoint.
- **Limits:** smaller ecosystem than Floci; Python-based (heavier than native binaries); some services control-plane stubs.

### 3.4 FakeCloud — the conformance maximalist
- **What it is:** AGPL-3.0 single-binary Rust emulator; brew/cargo/docker install; no account/token.
- **Scenario coverage (self-reported):** **107 services / 7,729 operations** — the largest operation count in this list — with "true 100% Smithy conformance": 260,001 Smithy-model-generated test variants pass on every commit, validated against AWS's own models; CI also runs upstream `terraform-provider-aws` `TestAcc*` acceptance suites. Bedrock surface alone: 222 ops across 4 APIs with real streaming, guardrails, agents, flows + fault injection.
- **Real infrastructure:** Lambda (31 runtimes), RDS (Postgres/MySQL/MariaDB/Oracle/SQL Server/Db2 — 6 engines), ElastiCache (Redis/Valkey/Memcached), ECS, EC2 — Docker **or native Kubernetes pods** backend.
- **Use cases:** integration tests with first-party assertion SDKs (TypeScript, Python, Go, PHP, Java, Rust, .NET) to inspect what your code called; opt-in SigV4 verification + IAM policy enforcement (soft/strict) across IAM/STS/SQS/SNS/S3/KMS/Lambda/DynamoDB/ELBv2; 15+ real cross-service wirings (EventBridge→Step Functions, S3→Lambda, SES inbound→S3/SNS/Lambda); LocalStack- and amazonaws.com-compatible URL routing for zero-change migration.
- **Limits:** AGPL-3.0 (copyleft — fine for internal testing, awkward if you embed/distribute); smallest community of the five (810 stars); young project; conformance claims are self-reported (though CI-verified).

### 3.5 LocalStack Community Edition — frozen legacy
- **What it is:** the historical default (65k stars). CE repo archived read-only 2026-03-23; unified product now requires an account + auth token; CE gets **no further updates or security patches**.
- **Scenario coverage:** docs list ~104 service emulations (CE + Pro combined; Pro gates advanced features, persistence, multi-region). Frozen at v4.14.0.
- **Use cases today:** only existing/pinned deployments and teams willing to pay for the unified product (free non-commercial Hobby tier; OSS projects can apply). Heaviest footprint of the five (~1 GB image, ~3.3 s startup).
- **Verdict:** no longer a viable *open source* recommendation — included for completeness because most readers' mental model and existing CI still reference it.

## 4. Head-to-head comparison

| Dimension | Floci | Moto | MiniStack | FakeCloud | LocalStack CE |
|---|---|---|---|---|---|
| License | MIT ✅ | Apache-2.0 ✅ | MIT ✅ | AGPL-3.0 ⚠️ | frozen/restricted ❌ |
| Services | 143 | 134 (mock) | 60–90 | 107 | ~104 (frozen) |
| Operations | 4,507 | 3,352 impl. | ~thousands | **7,729** | n/a published |
| Real containers | ✅ 11 svc types | ❌ | ✅ PG/MySQL/Redis/DuckDB/ECS | ✅ 6 RDS engines, k8s opt. | partial (Lambda) |
| Terraform/CDK local deploy | ✅ | ❌ (no wire layer) | ✅ | ✅ (+ TestAcc CI) | ✅ (frozen) |
| Auth/account needed | No | No | No | No | **Yes (token)** |
| Startup / idle RAM | **24 ms / 13 MiB** | instant (in-proc) | <2 s / 30 MB | 300 ms / 30 MiB | 3.3 s / 143–500 MB |
| Multi-account/region | partitions ok | ❌ | ✅ unique | ❌ | Pro only |
| Test assertion SDKs | via console/API | native (pytest) | ❌ | ✅ 7 languages | ❌ |
| Community momentum | **32.6k ★, fast releases** | mature, stable | 5.2k ★ | 810 ★ | dead (archived) |
| Bedrock/AI emulation | ✅ incl. AgentCore | ❌ (9%) | ✅ + Ollama proxy | ✅ 222 ops | partial |

## 5. Verdict — best tool to simulate AWS infrastructure locally

**🏆 Floci** is the best overall choice in December 2026:
1. **Broadest free, truly-open coverage** — 143 services / 4,507 exactly-counted operations, MIT, no account or token.
2. **It simulates *deployments*, not just APIs** — point Terraform/CDK/OpenTofu at `localhost:4566` and provision real infra shapes; heavyweight services (Lambda, RDS, ECS, EKS, EC2…) run as real Docker containers with production-like SigV4/IAM auth.
3. **Built for the post-LocalStack world** — drop-in on port 4566, converts LocalStack env vars automatically, ~24 ms startup makes it painless in CI, and it's the only one with a multi-cloud sibling family (Azure/GCP/OCI).
4. **Healthiest project** — 32.6k stars in ~9 months, releases every few days, active console ecosystem.

**Pair it with Moto** for Python unit tests (fastest feedback, zero containers) — the two cover different layers and compose well (serplark/mulgadc consensus: "use two tools, not one").

**Choose otherwise when:** you need maximum wire-level conformance and can accept AGPL → **FakeCloud** (7,729 ops, 100% Smithy variants, terraform-provider-aws TestAcc in CI); you need genuine database engines or multi-account/multi-region topologies → **MiniStack**; you're locked into a paid LocalStack contract → stay, but know the open-source path forward is Floci.

## 6. References (primary)

1. floci-io/floci — GitHub (README, service matrix) + floci.io/floci/services (exact op counts)
2. getmoto/moto — IMPLEMENTATION_COVERAGE.md (official, parsed: 134 namespaces, 31.8% ops)
3. ministackorg/ministack — GitHub README coverage matrix + ministack.org
4. faiscadev/fakecloud — GitHub README + fakecloud.dev (parity matrix, security docs)
5. localstack/localstack — archived repo + blog.localstack.cloud/the-road-ahead-for-localstack + docs.localstack.cloud feature coverage
6. encore.dev/articles/localstack-alternatives (Nov 2026 ranking)
7. serplark.com/blog/localstack-alternatives (8-tool comparison)
8. mulgadc.com/blog/localstack-alternatives-production (survey + Spinifex note)
9. dev.to/peytongreen_dev — "LocalStack Is Gone: Floci vs Moto vs Testcontainers"
10. upgundecha/awesome-cloud-emulators (curated taxonomy)
11. builder.aws.com — "Test AWS Locally Without an AWS Bill: A Practical Guide to Floci"
12. docker.com blog — LocalStack extension (context)