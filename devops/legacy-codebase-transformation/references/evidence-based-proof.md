# Evidence-Based Proof — Demonstrating That Work Actually Works

Distinct from the completion ladder in SKILL.md §6 (which governs *when to mark a task done*). This file governs the separate request class: **"show me proof it works" / "give me proofs for all N phases"** — producing convincing evidence rather than reassuring theater.

## The Core Trap

The tempting "proof" is to grep source files for expected symbols/classes/function-names and print a ✅ per match. **This fabricates confidence and must not be presented as verification.** Symbol-presence proves a file exists and mentions a token; it proves nothing about imports, runtime behavior, or correctness. Worse, it launders untested, possibly-broken code as "verified," which is exactly the dishonesty §6 forbids — just relocated from the completion claim to the proof artifact.

A proof script that keyword-matches your OWN freshly-written code is circular: it will always pass, so it certifies nothing. If the check can't fail, it isn't evidence.

## Rank Proof Strength — Use the Highest the Environment Allows

Ascending order of evidentiary weight (weakest first):

1. **Symbol/string presence** (`grep class Foo`, file size, `os.path.exists`) — proves existence only. Label it "file present," never "works."
02. **Compiles** (`py_compile`, `tsc --noEmit`) — syntax only; resolves neither imports nor names at runtime.
3. **Imports/loads** — `python -c "import pkg.mod"`, or boot the app. Catches circular imports, missing deps, undefined names. This is usually the fastest REAL check.
4. **Exercises** — run the actual happy path: invoke the generator, hit the endpoint, render the component, call the function with representative input and print the real result.
5. **Assertions** — a test that asserts concrete expected output and passes. Strongest.

When asked for proof, aim for level 3–5. Reserve level 1–2 for a clearly-labeled footnote, not the headline.

## Prove Against Reality, Not Assumptions

- **Exercise the code, don't describe it.** "Instantiate TerraformGenerator and generate from a real prompt; print the emitted HCL" beats "TerraformGenerator class exists."
- **Watch for latent defects the proof would expose.** Freshly-generated modules commonly carry broken imports (wrong relative paths), unbound variables, or copy-paste fragments (e.g. a stray `</dev/null` pasted into a doc string). An import/exercise step surfaces these instantly; a grep never will. If the proof script itself throws (NameError, KeyError on a dict you assumed was populated), that's a defect to fix, not noise to swallow.
- **Quote real output.** Paste the actual command and its actual stdout/stderr. Truncation is fine; invention is not.

## Local `compose up` vs Shared Infra (macOS / unified-stack hosts)

Running a per-project `docker-compose-local.yml` on a host that already runs the shared unified stack (Postgres/Redis/MinIO on fixed host ports) will collide: `Bind for 127.0.0.1:5432 failed: port is already allocated`. This is expected, not a code bug.

- Check what already holds the port before blaming the compose file: `lsof -i :5432` (or `docker ps --filter publish=5432`).
- To run the local stack alongside shared infra, remap host ports in the compose file (e.g. `127.0.0.1:5433:5432`) and point the app's env at the new host port. Do NOT tear down the shared services to free a port.
- If the collision blocks the run and remapping is out of scope, report it plainly ("backend/frontend images build; DB port held by shared stack, remap needed to run locally") rather than implying the platform booted.

## What a Good Proof Looks Like

Per phase/task, present:
- The **strongest check actually run** and its **verbatim output** (command + result).
- For each claimed capability, either an exercised demonstration or an explicit "not runtime-verified — file present only."
- Honest gaps stated up front ("tests written but not executed here because X"), never glossed.

If a capability cannot be exercised in the current environment, say so. "Present but unexercised" is a legitimate, trustworthy status. "Verified working" backed only by a grep is not.
