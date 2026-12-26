# Performance Optimization Guide

Maximize llama.cpp inference speed and efficiency.

## CPU Optimization

### Thread tuning
```bash
# Set threads (default: physical cores)
./llama-cli -m model.gguf -t 8

# For AMD Ryzen 9 7950X (16 cores, 32 threads)
-t 16  # Best: physical cores

# Avoid hyperthreading (slower for matrix ops)
```

### BLAS acceleration
```bash
# OpenBLAS (faster matrix ops)
make LLAMA_OPENBLAS=1

# BLAS gives 2-3× speedup
```

## GPU Offloading

### Layer offloading
```bash
# Offload 35 layers to GPU (hybrid mode)
./llama-cli -m model.gguf -ngl 35

# Offload all layers
./llama-cli -m model.gguf -ngl 999

# Find optimal value:
# Start with -ngl 999
# If OOM, reduce by 5 until fits
```

### Memory usage
```bash
# Check VRAM usage
nvidia-smi dmon

# Reduce context if needed
./llama-cli -m model.gguf -c 2048  # 2K context instead of 4K
```

## Batch Processing

```bash
# Increase batch size for throughput
./llama-cli -m model.gguf -b 512  # Default: 512

# Physical batch (GPU)
--ubatch 128  # Process 128 tokens at once
```

## Context Management

```bash
# Default context (512 tokens)
-c 512

# Longer context (slower, more memory)
-c 4096

# Very long context (if model supports)
-c 32768
```

## Benchmarks

### llama-bench (prompt-processing + token-generation sweep)

```bash
# CPU-only, flash attention, fixed context depth, JSON out
llama-bench -m model.gguf -ngl 0 -t <physical_cores> -fa 1 \
    -p 2048 -n 128 -d 32768 -r 1 -o json
```

- `-p` prompt tokens (pp), `-n` generated tokens (tg), `-d` context depth to test at — sweep `-d` over target context sizes (e.g. 32768 and 65536) to get per-depth pp/tg numbers.
- `-d <ctx>` measures speed at that KV-cache depth; pp speed drops markedly at large depth on CPU, so report pp and tg separately per depth rather than one headline number.
- `-r 1` for quick passes; use `-r 3`+ when variance matters.
- `llama-bench` cannot measure speculative-decoding speedup — for drafter gains benchmark a live `llama-server` with and without `-md` via `/completion` timings (see advanced-usage.md).
- Run benches in a script file pushed to the remote host (`scp` + `nohup ./bench.sh > out 2>&1 </dev/null &`) rather than inline SSH one-liners — long sweeps outlive SSH sessions and inline quoting of JSON flags breaks.
- `-o json` rows do NOT contain a `test` field; each file holds an array of row objects with `avg_ns`/`stddev_ns` plus config fields (`n_batch`, `model_type`, …). Don't parse by a nonexistent key — take rows in order (first = pp at `-p`, second = tg at `-n`) or key off `n_batch`, and convert `avg_ns / 1e9` for seconds. Verify against the human-readable run output once before trusting a parser.

### CPU Performance (Llama 2-7B Q4_K_M)

| Setup | Speed | Notes |
|-------|-------|-------|
| Apple M3 Max | 50 tok/s | Metal acceleration |
| AMD 7950X (16c) | 35 tok/s | OpenBLAS |
| Intel i9-13900K | 30 tok/s | AVX2 |

### GPU Offloading (RTX 4090)

| Layers GPU | Speed | VRAM |
|------------|-------|------|
| 0 (CPU only) | 30 tok/s | 0 GB |
| 20 (hybrid) | 80 tok/s | 8 GB |
| 35 (all) | 120 tok/s | 12 GB |
