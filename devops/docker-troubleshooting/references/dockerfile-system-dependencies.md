# Dockerfile System Dependencies — Multi-Stage Build Pitfalls

## Symptom

Docker build fails with:
```
/bin/sh: 1: curl: not found
/bin/sh: 1: unzip: not found
```

**Root cause:** The base image (e.g., `debian:bookworm-slim`, `python:3.11-slim`) doesn't include `curl` or `unzip` by default. The Dockerfile tries to use these commands before installing them.

## Fix: Install System Dependencies First

```dockerfile
# WRONG: curl not available in slim image
FROM debian:bookworm-slim AS builder
RUN curl https://example.com/file.zip -o /tmp/file.zip

# CORRECT: install dependencies first
FROM debian:bookworm-slim AS builder
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    unzip \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*
RUN curl https://example.com/file.zip -o /tmp/file.zip
```

## Common Pattern for Multi-Stage Builds

```dockerfile
# Stage 1: Download external binary
FROM debian:bookworm-slim AS downloader

# Install required tools first
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Now download the binary
RUN curl -fsSL https://example.com/tool \
    -o /usr/local/bin/tool && \
    chmod +x /usr/local/bin/tool

# Stage 2: Use the binary in production
FROM python:3.11-slim
COPY --from=downloader /usr/local/bin/tool /usr/local/bin/tool
```

## Pitfall: SSL Certificate Errors

**Symptom:** `curl: (77) error setting certificate file: /etc/ssl/certs/ca-certificates.crt`

**Root cause:** The `debian:bookworm-slim` image doesn't include CA certificates by default.

**Fix:** Install CA certificates before using `curl`:

```dockerfile
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*
```

## Diagnosis Pattern

```bash
# Check what's available in the base image
docker run --rm debian:bookworm-slim which curl unzip wget 2>&1
# Output: empty → commands not found

# Check if CA certificates exist
docker run --rm debian:bookworm-slim ls /etc/ssl/certs/ 2>&1
# Output: No such file or directory
```

## Common Base Image Comparison

| Image | Has curl? | Has unzip? | Has ca-certificates? | Notes |
|-------|-----------|------------|---------------------|-------|
| `debian:bookworm-slim` | ❌ | ❌ | ❌ | Minimal, must install all |
| `debian:bookworm` | ❌ | ❌ | ❌ | Same as slim |
| `python:3.11-slim` | ❌ | ❌ | ❌ | Based on debian slim |
| `node:22-alpine` | ❌ | ❌ | ❌ | Alpine has wget but not curl |
| `nginx:1.25-alpine` | ❌ | ❌ | ❌ | Alpine-based, minimal |
| `ubuntu:24.04` | ❌ | ❌ | ❌ | Must install all |
| `alpine:latest` | ❌ | ❌ | ❌ | Has wget, not curl |

**Rule:** Never assume a tool is available in a slim/minimal base image. Always install system dependencies explicitly.

## Quick Reference: Common Commands That Need Installation

```dockerfile
# For downloading files
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# For extracting archives
RUN apt-get update && apt-get install -y --no-install-recommends \
    unzip \
    tar \
    gzip \
    && rm -rf /var/lib/apt/lists/*

# For building from source
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    python3 \
    python3-pip \
    && rm -rf /var/lib/apt/lists/*

# For HTTP requests in scripts
RUN apt-get update && apt-get install -y --no-install-recommends \
    wget \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*
```

## Best Practice: Use Full Images When Needed

If you need many tools, consider using a full base image instead of slim:

```dockerfile
# Instead of struggling with slim
FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y \
    curl wget unzip tar gzip build-essential python3 python3-pip \
    && rm -rf /var/lib/apt/lists/*

# Use full image
FROM debian:bookworm
# Still install what you need, but more packages are available
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 python3-pip \
    && rm -rf /var/lib/apt/lists/*
```

**Trade-off:** Full images are larger but have more tools pre-installed. Slim images are smaller but require explicit installation of everything.

## Keycloak 26.0 (Quarkus) Database Connection

Keycloak 26.0 does NOT use `KC_DB_HOST`. It uses `KC_DB_URL` with a full JDBC connection string:

```yaml
environment:
  KC_DB: postgres
  KC_DB_URL: "jdbc:postgresql://postgres:5432/keycloak"
  KC_DB_USERNAME: "keycloak"
  KC_DB_PASSWORD: "${KC_DB_PASSWORD}"
```

**Pitfall:** Setting `KC_DB_HOST=postgres` has NO effect — it's not a recognized environment variable in Keycloak Quarkus. The service will fall back to `localhost:5432` and crash.

**Health endpoint:** The default root path returns a 302 redirect to the configured hostname. Health check at `/auth/health` or check the OpenID discovery at `/auth/realms/master/.well-known/openid-configuration`.