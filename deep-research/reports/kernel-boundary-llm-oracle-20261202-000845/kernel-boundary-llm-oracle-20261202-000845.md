---
topic: Kernel-Boundary LLM Security Oracle — Architecture Deep Dive
source: TinyFish deep research (21+ pages fetched, Dec 2026)
date: 2026-12-02
---

# Atlas — The Kernel-Boundary LLM Security Oracle

A senior-architecture brief for an LLM-driven security system that observes AI agents at the kernel boundary and reasons at that boundary.

## Thesis

Existing observability sees either the agent's intent (prompts) or its actions (syscalls) — not both. That blindness is the product to exploit. Atlas fuses eBPF ground truth + LLM reasoning + governed containment in one closed loop.

## The six layers

L0 kernel probes (eBPF CO-RE + BPF LSM) → L1 telemetry plane (ring buffer + session map + TLS-intercepted intent) → L2 causal correlation engine (behavioral envelope per-Deployment) → L3 LLM oracle (grammar-bounded JSON verdict) → L4 containment engine (block / revoke / contain-and-continue) → L5 evidence & attestation (hash chain, AgBOM, replay).

## Key numbers

- eBPF kernel-side overhead: <3% CPU (ARMO reports 1–2.5%; ~1% memory)
- Per agent-turn events: 100–300 (vs ~20 for a web request)
- Argus blocking DSR 74.1% mean; MCPGuard C-full APR 68.9% (vs 42.6% C-app); 0/21 benign FPR
- LLM verdict latency budget: 2–8 s; containment decision <100 ms sync

## Design decisions

1. eBPF at the boundary, not app-layer — compromised processes can't reach it
2. LLM at the boundary, not in the agent — correlate intent ↔ behavior
3. Contain-and-continue as default, kill only for BPF LSM violations
4. Grammar-bounded JSON output, never free text
5. One artifact (behavioral envelope) consumed at Layer 2 (detection) and Layer 5 (containment)

## Moat

1. Proprietary eBPF probe library (per-fleet kernel versions — hard to replicate)
2. Behavioral envelope precision (requires fleet telemetry; thousands of sessions)
3. Signed/hash-chained evidence chain (regulatory trust)
4. Containment UX (first system to close the loop)

## Risks

Kernel-version drift · LLM latency & cost per turn (~100–300 events/turn) · false positives during in-flight changes · app-layer bypass · market timing before ACS/SP 800-228 mature

## Build order

MVP (8–10 wks) → v1 (3–6 mo) → v1.5 (9–12 mo) → v2 (12–18 mo). Pricing hypothesis: $200–600/node/month + managed SLA flag.
