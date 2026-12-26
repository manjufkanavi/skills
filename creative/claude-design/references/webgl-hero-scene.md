# Self-contained WebGL hero scene recipe

Use when a landing page needs a 3D visual (node graph, particle field, product topology) but must stay a single portable HTML file — i.e. no Three.js/Babylon CDN imports.

## Architecture that works

- **Raw WebGL, two draw passes:** edges/lines as `gl.LINES` from one static buffer; glowing nodes as `gl.POINTS` with a fragment shader that shapes a radial glow + core from `gl_PointCoord` (`glow=pow(1-d,2.4)`, `core=smoothstep(.38,0,d)`, discard below ~0.01 alpha). Additive look via `gl.blendFunc(gl.SRC_ALPHA, gl.ONE)` + `gl.disable(gl.DEPTH_TEST)`.
- **Point size falloff:** `gl_PointSize = size * uScale / gl_Position.w` with `uScale = canvasHeightPx * 0.62 / tan(fov/2)`; clamp DPR at 2.
- **Minimal mat4 by hand:** column-major perspective, rotX/rotY/translate/mul, plus an `xform(m,v)` returning `[x,y,z,w]` — enough for camera + label projection; don't pull a matrix library.
- **HTML label overlays instead of texture atlases:** absolutely-positioned divs whose transform is set each frame from clip space: `sx=(clip.x/clip.w*0.5+0.5)*width`, `sy=(1-(clip.y/clip.w*0.5+0.5))*height`; hide when `w<=0.01`; dim by view-space z for depth. This keeps resource names crisp and selectable-by-CSS, and gives you free DOM-side proof the loop runs.
- **Animated packets along edges:** smoothstep the parameter `t`, add a slight sine arc on one axis, fade in/out via `sin(t*PI)` driving both color and size — reads as data flow, costs nothing.
- **Mouse parallax:** lerp target yaw/pitch from normalized pointer position inside the stage; add a slow autonomous yaw drift so the scene lives without input.
- **Canvas2D fallback:** wrap `initWebGL()` in try/catch → fall back to a 2D-canvas renderer projecting the same node/edge data (radial gradients for glow). Guarantees the visual degrades instead of disappearing.
- **`prefers-reduced-motion`:** draw ONE static frame (fixed yaw/pitch, no packets) and place labels once; never start the RAF loop.
- **Throttling hygiene:** pause the loop on `document.visibilitychange` and via an IntersectionObserver on the stage; resume on return.

## Self-containment check (run before delivering)

```python
import re
html = open(path).read()
ext = re.findall(r'(?:src|href)\s*=\s*"(https?://[^"]+)"', html)
assert not ext, ext   # any hit = not self-contained
```

Also `node --check` the extracted inline script (see SKILL.md Verification) — hand-written GLSL-in-JS strings hide typos until runtime.

## Verification specifics

See SKILL.md "3D / WebGL / canvas artifacts": temp copy with `preserveDrawingBuffer:true` PLUS synchronous frame invocations (hidden-tab RAF suspension makes readback black otherwise). Expect sparse non-black coverage (~1–3% of samples) for glow-on-transparent scenes — judge by distinct color buckets and DOM-side loop evidence (label transforms changing), not by full-canvas coverage.
