# Benchmarking GGUF models on a CPU-only Linux VM

Workflow for measuring llama.cpp throughput (prompt-processing / token-generation at fixed context sizes) and speculative-decoding gains on a shared production VM (newvm).

## 1. Free resources first (shared prod VM)

Before any benchmark, stop non-essential containers and record the freed RAM — benchmarks are RAM- and cache-sensitive:

```bash
docker stats --no-stream --format '{{.Names}}\t{{.MemUsage}}' | sort -k2 -h -r   # find hogs
for c in <monitoring/av/misc containers>; do
  docker update --restart=no $c   # prevent auto-restart between runs
  docker stop $c
done
free -h
```

Keep core services (postgres, keycloak, backend, nginx, cloudflared) running. `docker update --restart=no` BEFORE `docker stop`, or an orchestrator restart undoes the cleanup. Remember these were prod services — restore (`docker start`) after the benchmark.

## 2. Build llama.cpp from source

New architectures need recent builds (e.g. LFM3 requires v0.8.0+; `--spec-type draft-dflash2` requires ~1.2.0). No distro package is new enough — clone and build:

```bash
git clone --depth 1 https://github.com/ggml-org/llama.cpp.git
cmake -B build -DGGML_NATIVE=ON -DLLAMA_CURL=OFF -DBUILD_SHARED_LIBS=OFF
cmake --build build --config Release -j$(nproc) --target llama-bench llama-server
./build/bin/llama-bench --version   # verify build number
```

On Ubuntu 24.04+ use a venv for any pip tooling (PEP 668 blocks system pip).

## 3. Model selection

- Read the model card's own recommendation for CPU targets (Liquid's LFM3 cards recommend QAD-Q4_0 — a quantization-aware-distilled Q4_0 checkpoint — as the tested target).
- For speculative decoding, download the drafter GGUF alongside the target into the SAME directory (drafters reference the target's embeddings at runtime; they are not standalone models).
- Check the drafter repo's version requirement — it may demand a newer llama.cpp than the target.

## 4. Throughput benchmark (llama-bench)

```bash
./build/bin/llama-bench -m TARGET.gguf -ngl 0 -t $(nproc) -fa 1 \
  -p 2048 -n 128 -d 32768 -r 1 -o json    # prompt eval @ 32k ctx
./build/bin/llama-bench ... -p 512  -n 128 -d 65536 ...  # repeat per pp/n/context combo
```

- `-ngl 0` forces CPU; `-fa 1` enables flash attention (big effect on long ctx).
- Sweep pp (prompt length) × tg (gen length) × `-d` (context depth); save each run as JSON under a results dir.
- KV-cache RAM at large ctx can exceed free memory — check `free -h` before the 64k runs.

## 5. Speculative-decoding A/B (real serving path)

llama-bench doesn't exercise spec-decode; measure via two llama-server instances:

```bash
# Baseline
llama-server -m TARGET.gguf -ngl 0 -t $(nproc) -fa 1 --jinja -c 8192 --port 8101 &
# MTP/drafter
llama-server -m TARGET.gguf -md DRAFTER.gguf -ngl 0 -t $(nproc) -fa 1 --jinja \
  -c 8192 --spec-type draft-dflash2 --draft-n-max 15 --port 8102 &
```

Wait for `/health` to return ok (poll loop, up to ~2 min for load), then hit `/completion` with `temperature: 0` and `cache_prompt: false`, several runs each, and read `timings.predicted_per_second`. Kill each server before starting the next (single-CPU-box contention skews numbers).

## Pitfalls

- **`pkill -f <pattern>` over SSH can kill your own session**: the pattern matches the sshd-spawned shell running the command string. Kill by explicit PID (`ps -eo pid,args | grep ... ; kill $pid`) instead.
- **nohup'd background jobs inherit SSH stdin** → the SSH call hangs until timeout. Always `</dev/null >/dev/null 2>&1 &`.
- **Write multi-line scripts with scp/heredoc-to-file, then `ssh -n host 'bash /path/script.sh'`** — inline quoting through nested ssh/bash -c corrupts them (see iacgenie-prod-deploy for the same trap).
- **aria2c beats single-stream HF downloads** on throttled links: `aria2c -x16 -s16 -k1M --continue <resolve-url>`. See hf-fast-download skill.
- Bandwidth-throttled WAN links mean downloads dominate wall time — start download + build concurrently, and poll with sleep intervals rather than blocking one long ssh call.
