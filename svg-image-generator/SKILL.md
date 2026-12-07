---
name: svg-image-generator
description: Generate SVG icons, art, and illustrations from prompts; rasterize to PNG and deliver via chat.
version: 1.1.0
---

# SVG Image Generator Skill

## Purpose

Generate high-quality SVG images from natural language prompts. The skill enhances user requests through a unified **Creative Director** persona (Senior Prompt Engineer × Senior Graphic Designer) and produces both SVG source code and JPEG output images.

## Workflow

### Step 0: Ask User What to Generate

When the user invokes the SVG image generator skill, **always ask them what they want to generate** before producing anything.

**Process:**
1. Respond with a friendly prompt asking the user to describe the SVG image they want
2. Wait for their description
3. Only then proceed with Steps 1–5 (Prompt Enhancement → SVG Generation → SVG Output → JPEG Conversion → GitHub Upload)

**Example interaction:**
- User: "Run svg image generator skill"
- Assistant: "Sure! What would you like me to generate? Describe the SVG image you have in mind — it can be an icon, logo, illustration, chart, or anything else."
- User: "A minimalist mountain landscape with a sunset"
- Assistant: *(then proceeds through the full workflow)*

### Step 1: Prompt Enhancement via Creative Director Persona

When the user provides a natural language request, **always** enhance it using the **Creative Director** persona defined in `creative-director-persona.md`.

**Process:**
1. Read `creative-director-persona.md` to understand the persona's principles, workflow, and prompt template
2. Analyze the user's request through the Creative Director lens:
   - What is the purpose and audience?
   - What style, colors, and constraints fit best?
   - What complexity level is appropriate?
3. Transform the request into a structured, detailed SVG prompt using the persona's prompt template
4. The enhanced prompt should specify: viewBox, element count limits, color palette, style, technical constraints, and context

**Example transformation:**
- User says: "Make a sun icon"
- Creative Director enhances: "Create a minimalist flat-style sun icon with 3-5 elements, viewBox 64×64, using a warm gradient palette (#F59E0B, #FBBF24, #FCD34D), centered circular sun body with 8 geometric rays, clean vector lines, no gradients, suitable for a weather app favicon at 32px display size"

### Step 2: SVG Generation

Generate the SVG code using the enhanced prompt. Follow these rules:

- Use semantic SVG elements (`<rect>`, `<circle>`, `<path>`, `<polygon>`, `<line>`, `<text>`)
- Proper grouping with `<g>` and `id` attributes
- Reusable styles in `<defs>` with gradients and patterns
- Responsive `viewBox` and percentage dimensions
- Accessibility attributes (`role="img"`, `aria-label`)
- Code optimization (no redundancy, clean formatting)
- All tags properly closed, valid XML
- All coordinates within viewBox bounds

### Step 3: SVG Output

Present the SVG code to the user in a code block.

### Step 4: Convert and Save

Rasterize the SVG. Prefer whichever converter is actually installed — check before assuming:

1. **rsvg-convert** (librsvg; via Homebrew on macOS) — renders SVG filters, gradients, and blur reliably:
   ```bash
   rsvg-convert -w 1024 -h 1024 -o icon.png icon.svg
   ```
2. **The bundled script** (requires cairosvg + Pillow in the `python3` that runs it):
   ```bash
   python3 skills/svg-image-generator/scripts/svg_to_jpeg.py "<svg_content>"
   ```
   If it fails with `ModuleNotFoundError: No module named 'cairosvg'`, don't fight it — use rsvg-convert, or `pip install cairosvg Pillow` once.
3. Output **PNG** when the image will be sent over chat or used as an app asset — PNG preserves alpha/transparency; JPEG flattens transparency to a solid background. Use JPEG only for photo-like output.
4. Report the output path to the user.

### Step 5: Deliver to the User

Deliver the image over the chat platform the user is on — don't assume a git repo:

1. Send it as a native attachment: a `MEDIA:<absolute path>` line (Telegram/WhatsApp) or the platform's file mechanism.
2. When presenting multiple variants for the user to pick from, compose a labeled contact sheet first (PIL: paste each variant on a card with a caption, dark neutral background so colored icons pop) and send it, then the individual files.
3. Only commit/push generated images to a repo if the user explicitly asks.

## Files

- `creative-director-persona.md` — The unified Creative Director persona (prompt engineer + graphic designer)
- `scripts/svg_to_jpeg.py` — Converts SVG strings to JPEG images
- `references/3d-icon-recipes.md` — Layering recipe for faking 3D in SVG (gradient stack, specular, rim light, shadow) + contact-sheet composition for variant selection
- `generated_images/` — Directory where generated images are saved

## Requirements

- **cairosvg** — Converts SVG to PNG (rendering engine)
- **Pillow** — Converts PNG to JPEG (image library)
- Install with: `pip install cairosvg Pillow`

## Quality Checklist

Before presenting output:
- [ ] Prompt was enhanced through Creative Director persona
- [ ] SVG is valid XML (all tags closed, proper nesting)
- [ ] Correct `xmlns` attribute
- [ ] Valid `viewBox` dimensions
- [ ] All coordinates within viewBox bounds
- [ ] No invalid SVG attributes
- [ ] Consistent styling across elements
- [ ] No duplicate IDs
- [ ] Proper use of self-closing tags
- [ ] Accessibility attributes present
- [ ] Image converted and saved (PNG when transparency matters)
- [ ] Render verified before delivery: if a vision tool is available, inspect the output; otherwise sample the raster programmatically (PIL: check region colors and alpha). Weight by alpha when auditing colors — naive RGB counts make semi-transparent shadow pixels look "dominant".
- [ ] Image delivered to the user via the chat platform (`MEDIA:` line), not committed to a repo unless asked
