# Self-hosted lightweight startup stack (Go/Rust-leaning)

Curated catalog for "what open-source software do I self-host to run a startup" tasks. Rules that shaped it:

- Prefer single Go/Rust binaries with embedded SQLite — lowest idle RAM, no external DB/queue/cache services.
- Docker adds startup time and image size vs native binaries; fine when parity matters, but say so.
- Avoid the heavyweights unless the team demands them: GitLab CE (~8 GB), Sentry self-hosted (~4 GB+), Jenkins (~4 GB), Zammad/OTOBO helpdesks (6–8 GB), Harbor (4 GB).
- Report measured idle RAM per tool when available — the user ranks by footprint.
- Many niche 2025–2026 single-binary tools exist (Tablon, velo, PocketSentry, errex, Yily); verify maturity/license via GitHub API before recommending (see github-repo-curation.md).

## Category → tool map (RAM ≈ idle)

**Git forge**: Gitea (50–150 MB, MIT, Actions CI) · Forgejo (150–250 MB, GPL, community fork) · Gogs (<512 MB). Plain bare repos over SSH = zero daemon.

**CI/CD**: Woodpecker CI (Go, container-native, connects Gitea/Forgejo/GitHub) · FeatherCI (single binary, SQLite, visual pipelines).

**Container registry**: zot (Go single binary, ~122 MB idle, web UI + CVE scan, Apache-2.0) · Distribution (registry behind Docker Hub, minimal push/pull).

**Test management**: SystemTestPortal (Go binary, runs on low-end hardware, GPLv3) · Kiwi TCMS (leading OSS, manual+automated, Django/Postgres) · EZTest (TestRail alternative, min 2 GB) · QA Studio (SvelteKit, AGPL).

**Issue/PM trackers**: Tablon (Go+SQLite, ~15 MiB RSS) · velo (Go, ~13 MB binary) · NEXA Mission Control (Rust, 25–35 MB) · Kanbrix (Rust, ~40 MB, kanban+git+CI) · git-bug (distributed, inside git) · BureauCat (single binary + Postgres, approvals/audit).

**API testing**: k6 (Go CLI, load/stress standard) · FasterTest/PerfLoad (web UIs over k6) · Hoppscotch CE (Postman alt, MIT, Docker+Postgres).

**API mocking**: Smocker (Go mock+proxy) · inzibat (Go binary, config-driven, record/replay) · vlatte (Go lib + binary, HTTP/gRPC, OpenAPI mocks).

**Code quality/SAST**: Sonda (Rust CLI, SonarQube-style gates, serverless in CI) · Qualor (MIT platform) · Semgrep/Gitleaks as CI CLIs (no server).

**Error tracking (Sentry-protocol drop-ins)**: PocketSentry (Go, ~18 MB binary, <20 MB RAM, SQLite) · errex (Rust, ~7 MB RAM) · Davy (Rust ~50 MB, errors+traces+logs+uptime in one) · Rustrak (Rust, Sentry protocol) · Buggregator (Go ~40 MB, dev-time capture).

**Observability**: VictoriaMetrics (Go binary, Prometheus replacement) · VictoriaLogs (Go binary, full-text logs, 256 MB floor, Loki/ES/syslog ingest) · Pyroscope (Go binary, continuous profiling) · Beszel (Go agent 10–25 MB) · Netdata · Uptime Kuma (Node, ~256 MB) · Pulse (Go+SQLite status page) · statping (Go ~17 MB) · ntfy (Go, 12–18 MB, curl→push notifications) · Grafana (dashboards, moderate).

**Secrets/secrets mgmt**: Vaultwarden (Rust, Bitwarden API, passwords) · Yily (Go+SQLite, app secrets) · Clavis (Go, typed creds, JIT, MCP) · hush-hush (Go minimal keeper). SSO: Authentik/Keycloak are heavier (~1–2 GB).

**Feature flags**: GO Feature Flag (Go relay-proxy, file-based flags, OpenFeature) · Flaghoist (OFREP, uses your existing DB).

**Logs at scale**: Parseable (Rust binary, SQL over logs, S3) · pierre (Rust indexer, BM25, Loki-compatible).

**Email**: Stalwart (Rust, ~512 MB, SMTP/IMAP/JMAP/CalDAV/webmail) · Mox (Go, ~512 MB, auto-TLS) · Mailu (Docker, 1–2 GB).

**Team chat**: Super Simple Chat (C+SQLite, ~100 MB, Slack-API-compatible) · Sideporch (Rust, voice/video) · MiniMost (Python+SQLite, zero deps) · Sharkord (Discord-like w/ mediasoup).

**Video conferencing**: Galene (Go, 256–512 MB, 100+ participants) · Lala (~100 MB).

**Docs/wiki/notes**: LeafWiki (Go+SQLite, markdown files) · PureWiki (<30 MB, flat JSON) · Flatnotes (markdown folder) · Pragma (Rust, 5–8 MB sync server) · Jotts (~7 MB Rust binary).

**File sharing**: PicoShare (Go+SQLite, direct links) · shareb.in (ephemeral).

**VPN**: WireGuard native (minimal) · Algo (Ansible+WireGuard/IKEv2) · ihasvpn (Docker console).

**Analytics**: Plausible CE (Elixir, cookie-free) · Medama (256 MB VM, <1 KB tracker) · Supermetry (<190 MB, funnels/replays).

**CMS/blog**: Wren CMS (single PHP file + SQLite) · nibbly (~12 MB, JSON files) · OvertCMS (Go+SQLite, headless).

**Scheduling/calendar**: Calnode (Go+SQLite, booking+meetings) · VisiCal (Go, ~5 MB) · 24seven (calendar+tasks, CalDAV).

**Helpdesk**: FreeScout (PHP, genuinely tiny, Zendesk alt) · osTicket (PHP classic).

**Time tracking**: Traggo (Go binary+SQLite, tag-based) · TimeTagger (Python, <100 MB) · Kimai (PHP, billing-oriented, 200–400 MB) · Horae (Rust, timesheets+invoices).

**Invoicing/CRM**: Inkvoice (SQLite, Stripe/PayPal) · SolidInvoice (PHP/MIT) · Invoice Ninja (fuller) · Heli (SQLite CRM) · Fivedock CRM (PHP, CRM+ERP).

## Sample ultra-light stack (fits ~2 GB box)

Gitea + Woodpecker + zot + Tablon/Kanbrix + SystemTestPortal + k6 + Sonda(CLI) + PocketSentry/errex + GO Feature Flag + VictoriaMetrics/VictoriaLogs + ntfy/Uptime Kuma + Yily/Vaultwarden + Stalwart/Mox.
