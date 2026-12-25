# Qwen4-35B-A3B Quantization Upgrade Analysis for Splash & Hermes Agent

**Target Machine:** Mac Studio (`Mac16,9`), Apple M4 Max (16 CPU / 40 GPU cores), **64 GB Unified Memory**  
**Inference Engine:** Splash `v1.8.0` (`ai.inco.splash` on `127.0.0.1:8000`) + Hermes Agent (`~/.hermes/config.yaml`)  
**Research Date:** 2026-12-26 (verified against Hugging Face Hub API, GGUF headers, Splash source, and live `/status`)

---

## Executive Verdict

Yes — better quants released after `unsloth/Qwen4-35B-A3B-MLX-4bit` (Dec 3, 2026) exist and satisfy all three of your criteria, depending on whether you stay on **Splash** (recommended for Hermes Agent) or switch inference engines:

1. **Best Overall Splash Drop-In (Meets All 3 Requirements):** **`QUASAR-QAT/Swift-Qwen4-35B-A3B-GGUF:Q4_K_M`** (released Dec 13, 2026)
   - **Less RAM:** Main shard is **21.54 GB** *including* its 0.49 GB MTP head (which Splash excludes because Splash uses DFlash2), yielding **~21.05 GB** target weights vs your current **22.51 GB** (**~1.46 GB less resident RAM**). Its 11.52 GB `IQ4_NL` PLE n-gram table streams from SSD just like your current model.
   - **Better Benchmarks:** Combines **`ukisai/Swift-Qwen4-35B-A3B`** (**+7.0 pp** Terminal-Bench 2.1, **+7.1 pp** LiveCodeBench, **+1.3 pp** AIME 2026, **+1.2 pp** DeepSWE v1.1 over base Qwen4) with **QUASAR-QAT** loss-aware QAT reconstruction (**81.3%** GPQA-Diamond, **79.2%** AIME 2025 avg@4, **90.2%** HumanEval+, **0.0354** Wiki-2048 KLD, **0.0312** Chat KLD, **94.99%** Chat top-1).
   - **Fewer Thinking Loops (With & Without Hermes):** Swift-Qwen4 specifically penalizes high-entropy overthinking tokens, cutting thinking tokens by **54.2% median (48.2% mean)** across reasoning efforts, while QUASAR-QAT cuts worst-case `p99.9` tail logit error by **11%–35%** vs Unsloth PTQ.
2. **Best Base-Model Splash Drop-In (No Fine-Tune Weight Changes):** **`QUASAR-QAT/Qwen4-35B-A3B-GGUF:Q4_K_M`** (released Dec 11, 2026)
   - **~21.05 GB** target weights in Splash (**~1.46 GB less RAM**), ties 67.4 GB BF16 on GPQA-Diamond (**81.8%**), beats BF16 on AIME 2025 avg@4 (**79.2%** vs 75.0%), and beats same-size Unsloth `UD-IQ4_NL` by **+5.8 pp** AIME 2025, **+5.6 pp** GPQA-Diamond, **-9.2%** Wiki-2048 KLD, and **-11.4%** `p99.9` tail KLD. Preserves exact base-model distribution for `RadixArk/Qwen4-35B-A3B-Dflash2`.
3. **Maximum RAM Reduction (Non-Splash Alternative):** **`shinmegamiboson/Qwen4-35B-A3B-LookAtMyQuant-14.0GB`** or **`18.6GB`** (released Dec 9, 2026)
   - **8–11 GB less RAM** (`14.53 GB` peak on Mac for `14.0GB`; `19.05 GB` peak for `18.6GB`) with **85.07%** 3-task average (`99.75%` of BF16) and `0.0315` KLD on `18.6GB` — **but** uses a custom trellis format incompatible with Splash, requiring `lamq serve` (which only exposes `/v1/chat/completions`, lacking Splash's `/v1/responses`, `/v1/messages`, 1M NVFP4 KV spill, and Swift's overthinking distillation).

---

## 1. Audit of Your Current Setup

### Splash LaunchAgent & Model Inspection

From `/Users/manjunathkanavi/Library/LaunchAgents/ai.inco.splash.plist`, `/Users/manjunathkanavi/.lmstudio/models/Qwen4-35B-A3B-MLX-4bit/config.json`, and live `http://127.0.0.1:8000/status`:

| Setting / Metric | Observed Value |
|---|---|
| **Model** | `unsloth/Qwen4-35B-A3B-MLX-4bit` (released 2026-12-03, `--language-only`) |
| **Disk Size** | 33 GB directory (`34.0 GB` MLX shards + `893 MB` vision skipped; `754 MB` DFlash2) |
| **Bit Allocation (`gs=64`, affine)** | Routed `gate_proj`/`up_proj`: **4-bit**; routed `down_proj`: **5-bit**; 10M-row PLE n-gram table: **4-bit** (streamed from SSD); `shared_expert`, `linear_attn`, `self_attn`, `embed_tokens`, `lm_head`, `hyper_connection*`, `ple.key/value`: **8-bit** |
| **Splash `target_weights_bytes`** | **22.51 GB** (`20.96 GiB`) |
| **Splash `draft_weights_bytes`** | **406.2 MB** (`387.4 MiB`, `Qwen4-35B-A3B-DFlash2`) |
| **Splash `fixed_runtime_bytes`** | **25.53 GB** (`23.77 GiB`) |
| **Splash `memory_actual.current_bytes`** | **44.29 GB** (peak **46.24 GB** under `--max-memory 44G`, `--kv-format nvfp4`, `--state-format bf16`) |
| **Unsloth Published Quality** | Mean KLD (11-set): **0.0432**, 99th-pct KLD: **0.620**, Top-1: **92.80%**, PPL vs BF16: **+3.94%** |
| **Thinking / Sampling Flags** | `--default-reasoning-effort high`, `--thinking-token-budget 16384`, `--strict-thinking`, `temperature=0.85`, `top_p=0.95`, `top_k=20`, `min_p=0.0`, `presence_penalty=1.0`, `repetition_penalty=1.0` |
| **Hermes (`config.yaml`)** | `agent.reasoning_effort: high`, `preserve_thinking: false`, `max_tokens: 16384`, `context_window: 600000` |

### Why Your Current Quant & Config Still Hit Thinking Loops

1. **Unsloth `MLX-4bit` is base `Qwen4-35B-A3B` with PTQ rounding:** Unsloth's 11-set Mean KLD (`0.0432`) sits essentially tied with `UD-Q4_K_S` (`0.0429`) and behind `UD-Q4_K_M` (`0.0387`). Base Qwen4 enters long `<think>` monologues and high-entropy verification treadmills—especially past 40K–200K tokens (your `splash.log` shows active Hermes prompts reaching **194,730 tokens**).
2. **`--thinking-token-budget 16384` mid-thought truncation:** Splash `docs/server.md` explicitly warns: *"A model whose thinking is cut mid-thought may go on planning in its answer."* Simultaneously, Hermes sets `model.max_tokens: 16384`, which causes reasoning starvation (`finish_reason=length`, empty `content`) or post-`</think>` planning loops when thinking hits the cap.
3. **Suboptimal sampling temperature:** Your plist uses `temperature=0.85`, whereas Qwen4's official Thinking Mode spec is `temperature=1.0, top_p=0.95, top_k=20, min_p=0.0` (with `presence_penalty` up to `1.5` or `min_p=0.01` only as a loop guard).

---

## 2. Candidate Landscape (Released Dec 4–22, 2026)

From Hugging Face Hub API sweeps (287 Qwen4-35B-A3B repositories discovered), primary model cards, and Splash v1.8.0 source verification (`install/upstream.py`, `runtime/model/GgufImage.cpp`, `docs/models.md`):

| Candidate Quant | Release | Format & Engine | Target Weights in RAM | Benchmark vs Current (`MLX-4bit`) | Loop Resistance | Verdict |
|---|---|---|---:|---|---|---|
| **`unsloth/Qwen4-35B-A3B-MLX-4bit`** *(Current)* | Dec 3 | MLX (Splash) | **22.51 GB** | Baseline (0.0432 11-set KLD; 92.80% Top-1) | Base Qwen4 (loops in long runs) | Baseline |
| **`QUASAR-QAT/Swift-Qwen4-35B-A3B-GGUF:Q4_K_M`** | Dec 13 | GGUF (**Splash**) | **~21.05 GB** *(21.54 GB w/ MTP)* | **Much Better:** Swift (+7.0 pp TB2.1, +7.1 pp LCB) + QUASAR QAT (0.0354 WT2 KLD; 94.99% Top-1; 81.3% GPQA-D) | **Best:** -54.2% median thinking tokens + QAT tail-error suppression | **#1 Pick (Splash)** |
| **`QUASAR-QAT/Qwen4-35B-A3B-GGUF:Q4_K_M`** | Dec 11 | GGUF (**Splash**) | **~21.05 GB** *(21.54 GB w/ MTP)* | **Better:** Ties BF16 GPQA-D (81.8%), 79.2% AIME25, 0.0367 WT2 KLD (-9.2% vs UD-IQ4_NL) | Improved (-11.4% p99.9 tail KLD vs Unsloth), base weights | **#1 Base-Model Pick** |
| **`QUASAR-QAT/Swift-Qwen4-35B-A3B-GGUF:Q3_K_XL`** | Dec 13 | GGUF (**Splash**) | **~18.86 GB** *(19.35 GB w/ MTP)* | Swift task gains offset 3-bit KLD (0.0493 WT2 KLD; 93.92% Chat Top-1) | **Strong:** Swift entropy-sparing (-54% thinking) | **Best <20 GB Splash** |
| **`shinmegamiboson/Qwen4-35B-A3B-LookAtMyQuant-18.6GB`** | Dec 9 | Trellis (`lamq`) | **18.57 GB** *(19.05 GB peak)* | **Better:** 0.0315 KLD, 72.95% LCB v6 (+1.14 pp vs BF16), 85.00% 3-task avg | Low quant flip rate (7.27%), base weights | **Best Non-Splash (Quality)** |
| **`shinmegamiboson/Qwen4-35B-A3B-LookAtMyQuant-14.0GB`** | Dec 9 | Trellis (`lamq`) | **14.02 GB** *(14.53 GB peak)* | **Better on tasks:** 85.07% 3-task avg (99.75% of BF16), 0.0459 4K KLD | Low quant drift, base weights | **Best Non-Splash (RAM)** |
| `ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF:Q3_K` / `IQ3_XXS` | Dec 5 | GGUF (Splash w/ manual symlink) | ~16.1 / 15.0 GB | 99.8%–100.2% of BF16 5-task avg, but **loses to QUASAR-QAT** by 6.5%–27.6% KLD | Base weights; requires manual PLE shard-2 link | Superseded by QUASAR |
| `ukisai/Swift-Qwen4-35B-A3B-MLX-4bit` | Dec 10 | MLX (Splash) | ~20–21 GB | Swift task gains, but standard MLX 4-bit PTQ (fewer 8-bit layers than Unsloth) | Swift (-54% thinking), higher PTQ drift risk | Use QUASAR Swift GGUF |
| `netprojects/Qwen4-35B-A3B-hermes-adapted-GGUF:Q3_K_XL` | Dec 22 | GGUF (Splash) | ~19.36 GB *(30.88 GB w/ PLE)* | Hermes-tuned (-24–29% tokens), **-5.0 pp TB2.1 at high**, unbenchmarked iMatrix PTQ | Tuned for Hermes Agent | Niche / unbenchmarked quant |
| `mlx-community/Qwen4-35B-A3B-oQ4e-mtp` | Dec 4 | MLX (oMLX/Splash) | **21.01 GB** *(backbone)* | **Worse KLD:** 0.0517 Mean KLD, 90.9% Top-1 | Base weights | Fails Req 2 |
| `Numaro/Qwen4-35B-A3B-NumaroQ-GGUF:IQ4_XS` | Dec 20 | GGUF (Splash) | ~19.95 GB | WT2 KLD 0.06283 (worse than QUASAR Q4_K_M 0.0367) | Base weights | Fails Req 2 vs QUASAR |
| `baa-ai/Qwen4-35B-A3B-RAM-39GB-MLX` | Dec 5 | MLX | 39.02 GB | 0.038 KLD | Base weights | Fails Req 1 (too large) |

---

## 3. Splash Compatibility Verification

Direct inspection of Splash v1.8.0 source (`/Users/manjunathkanavi/.hermes/git_clone_dir/splash/install/upstream.py` and `runtime/model/GgufImage.cpp`) plus HTTP Range header inspection of the published `QUASAR-QAT` GGUFs (`911` tensors, `arch=qwen4exp`) confirms:

1. **All `QUASAR-QAT` tensor types are natively accepted by Splash:** `Q4_K`, `Q5_K`, `Q6_K`, `Q8_0`, `IQ4_XS`, `IQ3_S`, `Q3_K`, `BF16`, `F16` (`ple_conv1d`), and `F32` are all in Splash's supported `GgufImage` types.
2. **Automatic split-GGUF & PLE resolution:** Both `QUASAR-QAT/Swift-Qwen4-35B-A3B-GGUF` and `QUASAR-QAT/Qwen4-35B-A3B-GGUF` place both `-00001-of-00002.gguf` and `-00002-of-00002.gguf` (`11.52 GB` `IQ4_NL` PLE table) at the repository root, so `splash serve --model OWNER/REPO:VARIANT` resolves cleanly without manual file renaming (unlike `ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF`, which stores its PLE table in `ngram/`).
3. **Draft model note (`DFlash2`):** Splash automatically pairs `RadixArk/Qwen4-35B-A3B-Dflash2` with any `qwen4exp` target. For `QUASAR-QAT/Qwen4-35B-A3B-GGUF`, this matches Splash's tested 4.11 tokens/cycle acceptance. For `Swift-Qwen4-35B-A3B`, `RadixArk/Qwen4-35B-A3B-Dflash2` loads and runs normally (since Swift anchors attention with base KL while tuning MoE/MLP), though exact DFlash2 acceptance on Swift has not been separately published (QUASAR reports 83.1% acceptance with its built-in MTP head in llama.cpp).
4. **Why `LookAtMyQuant` cannot drop into Splash:** LookAtMyQuant uses custom trellis (`rtr1`–`rtr4`) and Lloyd-Max (`lm4`–`lm8`) packed weights (`runtime_mlx`). Its `lamq serve` server supports Qwen4 `POST /v1/chat/completions`, tool calls, `reasoning_effort`, and `PromptCache`, but lacks Splash's `/v1/responses`, `/v1/messages`, 3-lane concurrent scheduler, and 1M-token NVFP4 KV spill.

---

## 4. Recommended Configuration Changes (Splash + Hermes)

If switching to **`QUASAR-QAT/Swift-Qwen4-35B-A3B-GGUF:Q4_K_M`**:

1. **Update `ai.inco.splash.plist`:**
   - Replace `--model unsloth/Qwen4-35B-A3B-MLX-4bit` (and remove the local `--model-dir` pointing to the MLX folder once downloaded/cached via Splash) with `--model QUASAR-QAT/Swift-Qwen4-35B-A3B-GGUF:Q4_K_M`.
   - Update `--sampling-default` to Qwen4's official Thinking Mode parameters: `temperature=1.0`, `top_p=0.95`, `top_k=20`, `min_p=0.0`, `presence_penalty=0.5` (raise to `1.0` only if loops persist; avoid forcing `0.85` temp), `repetition_penalty=1.0`.
   - Remove or raise `--thinking-token-budget 16384` (e.g., to `32768` or unset, since Swift cuts median thinking by 54% naturally and hard-cutting at 16K causes mid-thought planning spillover into the final answer).
2. **Update `~/.hermes/config.yaml`:**
   - Raise `model.max_tokens` from `16384` to `32768` (or `65536`) so `reasoning_content` does not starve tool calls (`finish_reason=length` with empty `content`).
   - Optionally set `agent.reasoning_effort: high` (already set) or test `xhigh` (the effort Swift was trained and benchmarked on, where it still uses ~30% fewer tokens than base at `high`/`xhigh`).

---

## References

1. [unsloth/Qwen4-35B-A3B-MLX-4bit](https://huggingface.co/unsloth/Qwen4-35B-A3B-MLX-4bit)
2. [Unsloth Qwen4 Documentation & KLD Benchmarks](https://unsloth.ai/docs/models/qwen4)
3. [QUASAR-QAT/Swift-Qwen4-35B-A3B-GGUF](https://huggingface.co/QUASAR-QAT/Swift-Qwen4-35B-A3B-GGUF)
4. [QUASAR-QAT/Qwen4-35B-A3B-GGUF](https://huggingface.co/QUASAR-QAT/Qwen4-35B-A3B-GGUF)
5. [ukisai/Swift-Qwen4-35B-A3B](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B)
6. [ukisai/Swift-Qwen4-35B-A3B-MLX-4bit](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B-MLX-4bit)
7. [ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF)
8. [ukisai/Swift-Qwen4-35B-A3B-GSQ-RCO-GGUF](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B-GSQ-RCO-GGUF)
9. [shinmegamiboson/Qwen4-35B-A3B-LookAtMyQuant-18.6GB](https://huggingface.co/shinmegamiboson/Qwen4-35B-A3B-LookAtMyQuant-18.6GB)
10. [shinmegamiboson/Qwen4-35B-A3B-LookAtMyQuant-14.0GB](https://huggingface.co/shinmegamiboson/Qwen4-35B-A3B-LookAtMyQuant-14.0GB)
11. [LookAtMyQuant Qwen4 Hardware Guide](https://lookatmyquant.com/qwen4/)
12. [LookAtMyQuant GitHub Runtime](https://github.com/ShinMegamiBoson/lookatmyquant)
13. [harness-hub/Qwen4-35B-A3B-hermes-adapted](https://huggingface.co/harness-hub/Qwen4-35B-A3B-hermes-adapted)
14. [netprojects/Qwen4-35B-A3B-hermes-adapted-GGUF](https://huggingface.co/netprojects/Qwen4-35B-A3B-hermes-adapted-GGUF)
15. [bottlecapai/ThinkingCap-Qwen4-35B-A3B](https://huggingface.co/bottlecapai/ThinkingCap-Qwen4-35B-A3B)
16. [mlx-community/Qwen4-35B-A3B-oQ4e-mtp](https://huggingface.co/mlx-community/Qwen4-35B-A3B-oQ4e-mtp)
17. [Numaro/Qwen4-35B-A3B-NumaroQ-GGUF](https://huggingface.co/Numaro/Qwen4-35B-A3B-NumaroQ-GGUF)
18. [baa-ai/Qwen4-35B-A3B-RAM-39GB-MLX](https://huggingface.co/baa-ai/Qwen4-35B-A3B-RAM-39GB-MLX)
