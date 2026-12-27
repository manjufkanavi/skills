---
name: agy-vision
description: Use when coding tasks need image/vision analysis.
risk: safe
---

# Agy Vision CLI Skill

Analyze images using Google Antigravity CLI (`agy`) with vision-capable models. Pass local images via `@path` references and get detailed descriptions, OCR, or visual analysis.

## When to Use
- Image description/analysis ("What's in this screenshot?")
- Visual QA on UI mockups, diagrams, charts
- Text extraction from images (OCR)
- Code screenshots → understanding bugs/errors visible in UI
- Any task requiring multimodal understanding of local files

## Requirements
- `agy` installed at `/Users/manjunathkanavi/.local/bin/agy`
- Models with vision support: `gemini-helium-*`, `gemini-4-hydrogen-*` (all current agy models are multimodal)

## Core Pattern
Pass an image file path prefixed with `@` inside the prompt string:

```bash
agy --dangerously-skip-permissions -p "Describe @/path/to/image.png in detail"
```

For programmatic use from Python:

```python
import subprocess

def analyze_image(image_path: str, question: str) -> str:
    prompt = f"{question} @{image_path}"
    result = subprocess.run(
        ["agy", "--dangerously-skip-permissions", "-p", prompt],
        capture_output=True, text=True, timeout=300
    )
    return result.stdout.strip()

print(analyze_image("/tmp/screenshot.png", "List all visible buttons and their labels:"))
```

## Best Practices
1. **Always quote the path** if it has spaces: `@"/Users/my name/file.png"`
2. **Ask specific questions**: Instead of "what do you see?", ask "Extract all error messages" or "Count the red elements"
3. **Timeout**: Allow 60–300s depending on image complexity
4. **No flags needed**: agy auto-detects image MIME types (png, jpg, webp supported)
5. **Working directory matters less**: You can reference images by absolute path regardless of cwd

## Common Pitfalls
- **agy wraps output in single quotes**: Strip outer `'...'` before parsing JSON
- **Literal backslashes in strings**: Unescape `\n` → newline, `\"` → quote
- **Model selection**: All current models (`gemini-helium-*`, `gemini-4-hydrogen-*`) support vision; no special flag required
- **Large images**: If >10MB, resize first or expect slower responses

## Example Workflows

### Extract text from screenshot
```bash
agy -p "Read ALL text visible in this screenshot, preserving line breaks: @~/Downloads/error.png"
```

### Describe UI layout
```bash
agy -p "Describe the visual hierarchy and color scheme of this dashboard mockup: @./dashboard.png"
```

### Detect issues in photo
```bash
agy -p "This is a photo of a circuit board. Identify any damaged components, cold solder joints, or burned areas: @./board.jpg"
```

## Batch UI Audits & Verdict Gates

For multi-screen visual QA (full-app audit matrices, before/after regression gates), drive agy in resumable parallel batches — rubric template, driver pattern, and the PASS/FAIL verdict-gate contract live in `references/batch-ui-audit.md`. Key rules: cap parallelism ~3 (a detailed-rubric run costs 2–3 min each), skip screens whose output file already exists (campaigns get killed — resumption is mandatory), inject a per-screen CONTEXT line (theme/data-state/width) into the rubric, and for regression gates demand a strict final line `VERDICT: PASS|FAIL` so the pipeline can branch mechanically. Check the serving model's modalities before routing image work anywhere (`/v1/models` reports `vision`/`input_modalities`); when the chat model is text-only, agy IS the vision backend.

## Integration
- Used alongside `antigravity-cli` skill for general text tasks
- Works with `vision_analyze` tool as alternative backend (this skill uses CLI instead)
- Useful in pipelines where you generate an image then immediately need feedback on it
