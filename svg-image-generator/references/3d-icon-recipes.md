# 3D Icon Recipes — faking depth in SVG (and Compose)

Recipes for the 3D looks that read as "premium game button" / "glass gem" in flat vector tools. Light source is always upper-left; keep it consistent across every face of every icon in a set.

## SVG layering recipe (bottom → top)

1. **Drop shadow** — blurred dark ellipse *below* the object, offset down-right along the light axis: `<ellipse>` with `feGaussianBlur stdDeviation="6-12"`, fill black at 20–30% opacity.
2. **Extrusion / side walls** — the shape duplicated, offset down by the extrusion depth (4–10dp at 512 viewBox), filled with the *dark* gradient stop. This is what sells the 3D: the walls are always darker than the top face.
3. **Top face** — the main shape with a 3-stop linear gradient: highlight (base tone lightened ~30%) → base → shadow (base darkened ~22%). Vertical gradient for top faces; horizontal for side walls facing away from the light.
4. **Bevel highlights** — 2dp strokes in the lightened tone along the edges *facing the light* (upper-left edges of the top face). Skip the lower-right edges.
5. **Inner glow** — radial gradient overlay (light color at ~40% opacity at the light-side center → transparent) to give the face volume.
6. **Specular highlight** — white ellipse at ~35–90% opacity, rotated to match the light angle, positioned upper-left of center. Add a small blurred copy behind it for "glass" bloom.
7. **Rim light** — bright stroke (light tone at 50–70% opacity) along the bottom edge opposite the specular; this separates the object from the shadow.

## Tone helper

For any base color, "lighten 30%" = lerp 30% toward white; "darken 22%" = lerp 22% toward black. In Compose: `lerp(Color.White, base, 0.7f)` for a 30% lightening. In SVG: precompute hex stops. Keep the SAME tone deltas across all variants of a set so themes only change hue, not shading.

## Compose in-app equivalent (two-layer Box)

```kotlin
Box(Modifier.size(nodeSize)) {
    // side walls (dark) — offset down by extrusion depth
    Box(Modifier.matchParentSize().offset(y = 8.dp)
        .background(Brush.verticalGradient(sideStops), HexagonShape))
    // top face (bright) with bevel border
    Box(Modifier.matchParentSize()
        .background(Brush.verticalGradient(topStops), HexagonShape)
        .border(2.dp, bevelColor, HexagonShape)) { /* icon */ }
}
```

Custom shapes: subclass `androidx.compose.ui.graphics.Shape`, return `Outline.Generic(path)` from `createOutline`. A flat-top hexagon: vertices at (0.25w, 0), (0.75w, 0), (w, 0.5h), (0.75w, h), (0.25w, h), (0, 0.5h).

## Contact-sheet composition (variant selection)

Dark neutral background (charcoal ~#181614/#282623) so colored icons pop; each variant on a slightly lighter "card" with a caption below; icons at consistent size (320–400px in the sheet); title across the top. Compose with PIL: `Image.new` background → paste each variant (with alpha mask) → draw labels → save. Send the sheet first, then the individual files.

## Replicating a design from a reference image (no vision needed)

When the user supplies a reference and vision tools are unavailable, extract the design programmatically with PIL:

- **Palette** — quantized color histogram (bucket RGB to 32-levels, count, sort). Top buckets are the palette; note which are structural (background, bezel) vs the subject (body).
- **Silhouette** — row-width scan: for sampled rows, measure the horizontal extent of the target-hued pixels. A width profile that peaks at the vertical middle = circle; constant = rectangle; linear tapers = triangle; hexagon shows a characteristic flat-then-taper profile.
- **Lighting direction** — compare average brightness of the four quadrants; the brightest quadrant holds the specular, the darkest is the shadow side.
- **Depth cues** — vertical scan at the center column: bright stop near the top edge = specular highlight; a lighter band at the bottom edge = rim light; a dark band below the object = drop shadow.

Rebuild the SVG with those measurements, then verify the result the same way (sample the same regions in the output and compare histograms/quadrant brightness).
