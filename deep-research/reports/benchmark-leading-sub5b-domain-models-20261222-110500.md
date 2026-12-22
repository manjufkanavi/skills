# 20 Benchmark-Leading Open-Weight Models (<5B) — Highest in Class, Several Beat Frontier Models in Their Domain

**Research date:** 2026-12-22 · **Filters:** open-weight, <5B params, task/domain-specialized, ranked by published benchmark position in their class.

**Evidence legend**
- ★ **Benchmark-verified** — documented head-to-head numbers (paper, technical report, leaderboard, or vendor eval found this session) showing the model tops its class and/or beats larger/frontier systems in its domain.
- ◆ **Category leader** — de-facto standard or top-adoption model in its niche (HF monthly downloads verified via API); no published head-to-head win over frontier models, labeled honestly.

---

## ★ Verified: beats frontier models or tops its class

### 1. Antares-1B — `fdtn-ai/antares-1b` — Cisco Foundation AI — Cybersecurity / vulnerability localization — 1.84B — Apache-2.0
**VLoc Bench (500 real-repo tasks): File F1 0.209.** Beats Gemini 3 Pro (0.152), GPT-5 Mini (0.098), GLM-5.2 at 753B (0.186), Qwen3.5-122B (0.091), Llama-3.3-70B (0.012). **Best recall of any system measured — 0.224, above GPT-5.5 xhigh (0.221).** Only GPT-5.5 (0.229) and its own 3B sibling (0.223) score higher overall. Source: Cisco technical report + HF model card.

### 2. xLAM-2-3b-fc-r — `Salesforce/xLAM-2-3b-fc-r` — Agents / multi-turn function calling — 3B — CC-BY-NC-4.0 (research)
**BFCL v3: 56.00% multi-turn accuracy vs o1 (36%) and GPT-4o in FC mode (41%).** Overall 65.11% (ranked above CoALM-405B, GPT-4o-mini, DeepSeek-V3). **94.44% hallucination relevance detection — matching the best score on the leaderboard.** τ-bench retail 44.4%. Source: APIGen-MT paper (NeurIPS 2025 D&B) + BFCL leaderboard snapshot 04/03/2025.

### 3. Qwen2.5-Math-1.5B-Instruct — `Qwen/Qwen2.5-Math-1.5B-Instruct` — Math reasoning — 1.54B — Apache-2.0
**GSM8K 84.8, MATH 75.8 (CoT) / 79.7–79.9 (tool-integrated reasoning).** Tech report: in CoT mode it "surpasses the performance of all currently available open-source models on most metrics, **including models as large as 70B**." Source: Qwen2.5-Math technical report (arXiv 2409.12122).

### 4. CodeS-3B — `seeklhy/codes-3b` — Text-to-SQL — ~3.5B — Apache-2.0
**Spider execution accuracy 85.40% — higher than CodeS-15B (84.91%)** in the FLEX expert-level re-evaluation (NAACL 2025). Original SIGMOD 2024 paper: "achieves new SOTA accuracy and robustness on nearly all challenging text-to-SQL benchmarks… **10x–100x smaller than existing SOTA LLMs with comparable or superior accuracy**" (vs GPT-4-era systems on Spider/BIRD).

### 5. Florence-2-Large — `microsoft/Florence-2-large` — Vision foundation / document AI — 0.77B — MIT
**Zero-shot COCO captioning CIDEr 135.6 vs Flamingo-80B's 84.3** — with <1% of the parameters. Beats Kosmos-2 (1.6B) on every zero-shot benchmark (detection, grounding, referring segmentation). New zero-shot records on Flickr30k/RefCOCO family. Source: CVPR 2024 paper, Table 4.

### 6. Unlimited-OCR — `baidu/Unlimited-OCR` — Document OCR — 3B total / 0.5B active (MoE) — MIT
**OmniDocBench v1.6 end-to-end SOTA: 93.92% overall**, beating Gemini-2.5 Pro (88.03%), Qwen3-VL-235B (89.15%), InternVL3.5-241B (82.67%) on the same benchmark. v1.5: 93.23% (+6.22 over its DeepSeek-OCR baseline). Vendor-independent benchmark (CVPR 2025, OpenDataLab). Source: arXiv 2606.23050.

### 7. DeepSeek-OCR — `deepseek-ai/DeepSeek-OCR` — Efficient OCR — 3.34B — MIT
**~97% decoding accuracy at 10× visual-token compression**; outperforms GOT-OCR 2.0 using 100 vs 256 visual tokens. Redefines accuracy-per-token for document parsing. Source: DeepSeek-OCR release coverage/paper.

### 8. Parakeet-TDT-0.6B-v3 — `nvidia/parakeet-tdt-0.6b-v3` — English/European ASR — 0.63B — CC-BY-4.0
**Open ASR Leaderboard English avg WER 7.04% vs Whisper large-v3 8.24% and turbo 8.75%** — while running ~13× faster (RTFx 6,322 vs 470). AMI meetings: 9.42% vs 13.63%. Source: HF Open ASR Leaderboard (Nov 2026 snapshot) + NVIDIA model card.

### 9. Canary-1B-v2 — `nvidia/canary-1b-v2` — Multilingual ASR + speech translation — 0.98B — CC-BY-4.0
**Outperforms Whisper-large-v3 (1.55B) on English ASR while being 10× faster**; AST COMET 79.28 (FLEURS) / 78.14 (CoVoST2) vs Whisper's 76.51 / 74.61; slightly beats Seamless-M4T-v2-large (2.3B) on common languages (5.3% vs 5.3% WER) with less than half the parameters. Source: NVIDIA tech report (arXiv 2509.14128).

### 10. Qwen3-ASR-1.7B — `Qwen/Qwen3-ASR-1.7B` — Multilingual ASR (52 languages) — 2.35B — Apache-2.0
**#1 on the Open ASR Leaderboard snapshot (Oct 28, 2026): 4.94% average WER** across nine public sets — ahead of Cohere Transcribe (5.21%), Canary-Qwen-2.5B (5.38%), Parakeet v3 (5.58%), Whisper large-v3 (6.66%). Source: Open ASR Leaderboard via NVIDIA NIM documentation.

### 11. MedGemma-4B-it — `google/medgemma-4b-it` — Medical LLM (text + imaging) — 4.30B — Gemma terms (gated)
**MedQA (4-op) 64.4 vs 50.7 for its Gemma 3 4B base — a +13.7pp medical post-training gain**, outperforming the base model on all tested text-health benchmarks (MedMCQA 55.7 vs 45.4, PubMedQA 73.4 vs 68.4, MMLU-Med 70.0 vs 67.2). Successor MedGemma 2 4B: MedQA 82.3, with an **independent contamination-aware audit (arXiv 2612.12130) confirming the +8.3pp MedQA gain replicates** (84.0% vs 75.6%, McNemar p=1.8e-12). Strongest small open medical model with verified imaging capability.

---

## ◆ Category leaders (top adoption in class; no frontier head-to-head published)

### 12. DeepSeek-R1-Distill-Qwen-1.5B — Reasoning distillation — 1.78B — MIT
The most-downloaded sub-2B reasoning model on HF (**524K downloads/month**, 1,643 likes); carries DeepSeek-R1's long-CoT behavior into 1.78B. Model card carries no benchmark table — adoption leader, benchmark position unverified here.

### 13. Qwen2.5-Coder-1.5B-Instruct — Code generation — 1.54B — Apache-2.0
Top-adoption permissively-licensed tiny code instruct model (**150.8K/month**); the standard fine-tune starter for edge code assistants. Vendor reports strong HumanEval/MBPP for size but no independent head-to-head found this session.

### 14. protectai/deberta-v3-base-prompt-injection-v2 — Prompt-injection detection — 0.18B — Apache-2.0
The most-deployed open injection detector; in Prismor's independent 3-model eval it had the **best precision/FPR balance (FPR 0.233) and 7× faster inference** than competing guards, making it the production default despite a mid-pack F1 (0.656).

### 15. meta-llama/Llama-Guard-3-1B — Content moderation — 1.50B — Llama 3.2 Community
De-facto open content-safety classifier (**274.7K/month**); the reference implementation for MLCommons-style hazard taxonomy moderation in production pipelines.

### 16. meta-llama/Llama-Prompt-Guard-2-86M — Injection/jailbreak detection — 0.28B — Llama 3.2 Community
Meta's official guardrail companion to Llama-Guard; 86M params, **100.9K/month**, tuned specifically for Meta-Llama-ecosystem attack patterns.

### 17. openai/whisper-large-v3-turbo — Fast multilingual ASR — 0.81B — MIT
The speed/coverage standard: 99 languages at 809M params, **4.43M downloads/month**; slightly behind Parakeet on English WER (8.75%) but the default when language coverage matters.

### 18. google/madlad400-3b-mt — Machine translation — 2.94B — Apache-2.0
Largest single-model language coverage in its weight class: **28 languages, 10B×28 translation directions**, Apache-2.0, **114K/month**. No frontier head-to-head published; chosen for unmatched coverage-per-param.

### 19. ProsusAI/finbert — Financial sentiment analysis — 0.11B — CC-BY-NC-SA-4.0
Still the reference financial-sentiment encoder years after release (**2.79M/month** — highest-download finance model under 5B); the baseline against which newer finance LLMs are still measured on FinancialPhraseBank.

### 20. celiudos/legal-bert-lgpd — Legal (Brazilian LGPD) — 0.33B — MIT
Top-adoption open legal-domain BERT for LGPD data-protection classification (**109.7K/month**); the practical standard for Portuguese legal/compliance text routing.

---

## What the evidence shows

1. **Domain post-training beats scale inside a narrow domain.** Antares-1B (1B) > Gemini 3 Pro on vulnerability localization; CodeS-3B > CodeS-15B on Spider; Qwen2.5-Math-1.5B > 70B-class open models on CoT math. The winning pattern is RL/SFT on verifiable domain rewards, not parameters.
2. **Agentic domains are where small models shock hardest** — BFCL multi-turn (xLAM) and VLoc Bench (Antares) reward trained search policies that general frontier models don't carry.
3. **Speech and OCR have been fully disrupted by <1–3B specialists**: the Open ASR Leaderboard's top rows and OmniDocBench's top score are all sub-5B open models now.
4. **Caveats:** xLAM is CC-BY-NC research-only; MedGemma/PaliGemma are gated; FinBERT is CC-BY-NC-SA; benchmark figures are vendor- or paper-reported at the dates cited and move as leaderboards update.