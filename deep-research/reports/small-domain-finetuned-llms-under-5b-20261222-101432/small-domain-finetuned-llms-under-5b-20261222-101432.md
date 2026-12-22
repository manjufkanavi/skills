# 20 Open-Weight LLMs (<5B Params) Fine-Tuned for Specific Tasks & Domains

**Research date:** 2026-12-22 · **Method:** 13 discovery searches across domains; every parameter count and license verified against the Hugging Face Hub API (safetensors metadata) unless noted. All 20 models are below 5B parameters, open-weight (downloadable), and adapted — via SFT, QLoRA, RL, or domain-adaptive training — to one specific task or domain.

## The List

| # | Model (HF repo) | Builder | Task / domain | Params | License |
|---|------------------|---------|---------------|--------|---------|
| 1 | Qwen2.5-Coder-1.5B-Instruct | Alibaba (Qwen) | Code generation & completion | 1.54B | Apache-2.0 |
| 2 | DeepSeek-Coder-1.3B-Instruct | DeepSeek | Code instruction-following / FIM | 1.35B | DeepSeek License (permissive) |
| 3 | StarCoder2-3B | BigCode | Code, 40+ languages (The Stack v2) | 3.03B | BigCode OpenRAIL-M |
| 4 | Qwen2.5-Math-1.5B-Instruct | Alibaba (Qwen) | Math word problems (CoT + tool-integrated reasoning) | 1.54B | Apache-2.0 |
| 5 | DeepSeek-R1-Distill-Qwen-1.5B | DeepSeek | Long chain-of-thought reasoning (R1 distillation) | 1.78B | MIT |
| 6 | CodeS-3B (`seeklhy/codes-3b`) | Renmin University (SIGMOD 2024) | Text-to-SQL (Spider / BIRD) | ~3.5B | Apache-2.0 |
| 7 | xLAM-2-1b-fc-r | Salesforce | Multi-turn function calling / agentic tool use | 1.54B | CC-BY-NC-4.0 (research) |
| 8 | NLLB-200-distilled-1.3B | Meta | Machine translation, 200 languages | 1.3B | CC-BY-NC-4.0 |
| 9 | Sarvam-1 | Sarvam AI | 10 Indian languages + English | 2.53B | Sarvam AI Research License (non-commercial) |
| 10 | MedGemma-4B-it | Google | Clinical text QA/summarization + medical imaging | 4.30B | Gemma terms (gated on HF) |
| 11 | Antares-1B (`fdtn-ai/antares-1b`) | Cisco Foundation AI | Cybersecurity: agentic vulnerability localization in repos | 1.84B | Apache-2.0 |
| 12 | Llama-Guard-3-1B | Meta | Content safety moderation (prompt/response classification) | 1.50B | Llama 3.2 Community License |
| 13 | Qwen2.5-3B-Instruct-SLDS (`ipst/…`) | ipst (Swiss Federal Supreme Court data) | Legal: court-decision headnote summarization (DE/FR/IT) | 3.09B | Apache-2.0 |
| 14 | AbleCredit-R0-Qwen-2.5-3B-Instruct | AbleCredit / LightBees | Finance: credit underwriting & financial reasoning (GRPO RL) | 3.09B | Qwen Research License (non-commercial) |
| 15 | Florence-2-large | Microsoft | Document AI: OCR, object detection, grounding, captioning | 0.78B | MIT |
| 16 | Moondream2 (`vikhyatk/moondream2`) | Vikhyatk | Edge visual QA + image captioning | 1.93B | Apache-2.0 |
| 17 | Qwen2-VL-2B-Instruct | Alibaba (Qwen) | Multimodal: documents, charts, video understanding | 2.21B | Apache-2.0 |
| 18 | SmolVLM2-2.2B-Instruct | Hugging Face | Lightweight image + video chat | 2.25B | Apache-2.0 |
| 19 | TARA-English-Tutor-3B (`sraivante/…`) | sraivante | Education: grade-conditioned K-5 English tutoring, structured JSON | 3.08B | Apache-2.0 |
| 20 | PaliGemma-3B-mix-224 | Google | Vision multitask (caption/VQA/OCR, prompt-switched) | 2.92B | Gemma terms |

## Theme Notes

**Code (1–3).** Qwen2.5-Coder-1.5B and DeepSeek-Coder-1.3B are the two strongest permissively-licensed tiny code instruct models; StarCoder2-3B is BigCode's open-science code model (base/pretrained on The Stack v2 — domain-specific by construction; community instruct derivatives exist).

**Math & reasoning (4–5).** Qwen2.5-Math-1.5B does CoT *and* tool-integrated reasoning (writes/executes Python); R1-Distill-Qwen-1.5B carries DeepSeek-R1's long-reasoning behavior into a 1.78B MIT-licensed checkpoint (524K monthly downloads).

**Structured query (6).** CodeS (SIGMOD 2024) is incrementally pre-trained from StarCoderBase on a SQL corpus — it held Spider/BIRD SOTA at release among open models; Apache-2.0 weights + training code.

**Agents & tools (7).** xLAM-2-1b-fc-r (Salesforce, APIGen-MT paper) is fine-tuned purely for multi-turn function calling; in their eval it beat o1 and GPT-4o in function-calling mode on multi-turn accuracy. Note: `-r` = research release, CC-BY-NC.

**Translation & multilingual (8–9).** NLLB-distilled-1.3B covers 200 languages (CC-BY-NC); Sarvam-1 is purpose-built for 10 Indic languages with a custom Indic tokenizer (~4x more efficient than generic tokenizers).

**Healthcare (10).** MedGemma-4B-it is Google's official medical Gemma — clinical dialogue, summarization, and chest-imaging VQA. Gated (accept terms). Permissive community alternative: Medicanite (Granite-3.3-2B base, 2.53B, Apache-2.0).

**Security & safety (11–12).** Antares-1B (Cisco) is an agentic model that navigates repos via terminal commands to localize vulnerable files (beats several much larger models on VLoc Bench). Llama-Guard-3-1B is the standard tiny safety-classifier for content moderation.

**Legal (13).** SLDS fine-tune summarizes Swiss Federal Supreme Court decisions into headnotes in DE/FR/IT — cross-lingual legal summarization. Other jurisdiction-specific alts found: LexHelix-Llama-3.2-1B (Indian law), a Bangladesh-law Gemma-2-2B distillation.

**Finance (14).** AbleCredit-R0 applies R1-style GRPO RL to credit-underwriting reasoning. Alts: ZenFinance-3B (personal-finance agent), FinCode-Reasoning-3B (quant code-gen).

**Education (19).** TARA is a QLoRA merge of SmolLM3-3B tuned for grade-conditioned English tutoring with a fixed 5-field JSON output (answer, practice question, new words, encouragement). Alts: Al-Khwarizmi-3B (GSM8K math tutor, 9 languages), Canis.teach Ministral-3B subject tutors.

**Vision & multimodal (15–18, 20).** Five distinct niches: document AI/OCR at 0.78B (Florence-2, MIT), edge VQA (Moondream2), general document/chart/video VLM (Qwen2-VL-2B), lightweight image+video chat (SmolVLM2), and prompt-switched vision multitask (PaliGemma).

## Licensing Cheat Sheet

- **Commercial-friendly (Apache/MIT/permissive):** #1, 2, 4, 5, 6, 11, 13, 15, 16, 17, 18, 19 — 12 of 20.
- **Permissive with use restrictions:** #3 (OpenRAIL-M use-based restrictions), #12 (Llama 3.2 Community + AUP).
- **Non-commercial / research only:** #7, #8 (CC-BY-NC-4.0), #9 (Sarvam Research License), #14 (Qwen Research License).
- **Gated / custom terms:** #10, #20 (Gemma terms; MedGemma additionally requires accepting Google's terms on HF).

## Considered but Excluded

- **ChemDFM** (chemistry) — smallest released size is 8B; over the limit.
- **ShieldGemma-2B**, **StableCode-3B** — gated repos (HTTP 401 without agreement); still open-weight if you accept terms.
- **OpenCoder-1.5B-Instruct** (infly) — fully-open code model, but ships a custom "inf" license agreement.
- **Medicanite, ZenFinance-3B, Al-Khwarizmi-3B, Canis.teach, LFM3-1.7B-Cyber, Antares-3B** — kept as alternates; excluded to preserve one-entry-per-domain diversity.
- Mental-health therapy fine-tunes (e.g., ACT/CBT models from arXiv 2509.09712) — research artifacts on Hugging Face without stable, verifiable repos.

## References (top sources)

1. https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct
2. https://huggingface.co/deepseek-ai/deepseek-coder-1.3b-instruct
3. https://huggingface.co/bigcode/starcoder2-3b
4. https://huggingface.co/Qwen/Qwen2.5-Math-1.5B-Instruct
5. https://huggingface.co/deepseek-ai/DeepSeek-R1-Distill-Qwen-1.5B
6. https://github.com/RUCKBReasoning/codes · https://huggingface.co/seeklhy/codes-3b
7. https://huggingface.co/Salesforce/xLAM-2-1b-fc-r · https://arxiv.org/abs/2504.03601
8. https://huggingface.co/facebook/nllb-200-distilled-1.3b
9. https://huggingface.co/sarvamai/sarvam-1 · https://www.sarvam.ai/blogs/sarvam-1
10. https://huggingface.co/google/medgemma-4b-it
11. https://huggingface.co/fdtn-ai/antares-1b
12. https://huggingface.co/meta-llama/Llama-Guard-3-1B
13. https://huggingface.co/ipst/Qwen2.5-3B-Instruct-SLDS
14. https://huggingface.co/AbleCredit/AbleCredit-R0-Qwen-2.5-3B-Instruct
15. https://huggingface.co/microsoft/Florence-2-large
16. https://huggingface.co/vikhyatk/moondream2
17. https://huggingface.co/Qwen/Qwen2-VL-2B-Instruct
18. https://huggingface.co/HuggingFaceTB/SmolVLM2-2.2B-Instruct
19. https://huggingface.co/sraivante/TARA-English-Tutor-3B
20. https://huggingface.co/google/paligemma-3b-mix-224