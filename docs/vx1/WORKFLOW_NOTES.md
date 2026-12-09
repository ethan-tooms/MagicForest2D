# VX-1 Workflow Notes — mid-bucket checkpoint (P1 + P2)

Status: **Awaiting review**. P3 (hybrid) has not been started and waits for owner approval.

All screenshots are in `docs/vx1/p1/` and `docs/vx1/p2/`:
- `lantern_on_*.png` and `lantern_dimmed_*.png` are at game scale (1920×1080).
- `enlarged_x2_*.png` is a ×2 crop around the player and creature.

To reproduce, run `godot --path game -- --proto=p1 --capture` (or `p2`). Press 1, 2 or 3 in the launcher to play each prototype by hand.

## Benchmarks (i3-1315U, Intel UHD, fullscreen 1920×1080, vsync off, 12 s autopilot)

| Prototype | Renderer | Avg FPS | 1% low | Frames over 16.7 ms | Worst frame | Draw calls | VRAM |
|---|---|---|---|---|---|---|---|
| P1 Storybook 2D | Compatibility | 157.6 | 120 | 0% | 8.7 ms | 68 | 89 MB |
| P1 Storybook 2D | Forward+ | 98.0 | 90 | 0% | 12.3 ms | 69 | 104 MB |
| P2 Diorama 3D | Compatibility | 70.4 | 26.3 | 14.1% | 45.0 ms | 614 | 83 MB |
| P2 Diorama 3D | Forward+ | 46.0 | 44.5 | 100% | 23.7 ms | 406 | 210 MB |

Budget: 60 FPS with headroom for a full game (UI, more creatures, particles, audio). P1 easily meets it. P2 does not yet: it stutters on Compatibility and stays below 60 FPS on Forward+.

## P1 — Storybook 2D (Approach A, recipe R1 "Ink Storybook")

**How it was made**
- A Python script draws every asset as SVG, with ink outline, clipped shade and light, and hatching. Godot imports the SVGs directly.
- Characters are cutout rigs (separate parts plus joints) animated procedurally: walk, squash, head lag, lantern swing, creature sniff and alert.
- Lighting is 2D: a dark CanvasModulate, a lantern PointLight2D, glow lights, a fog shader, a paper-grain overlay and fireflies.

**What worked**
- It reads as illustrated and eerie. The lantern pool and glowcaps carry the mood.
- The character and the snoutroot have personality, even at game scale.
- Performance is excellent, so there is a lot of headroom for effects.

**What was hard / weak**
- There is no real depth: trees and roots are flat. Light falls on sprites evenly, so they don't shade towards the lantern.
- Every new pose or angle needs new art: four or eight facing directions multiply the work for each character.
- Code-generated SVG has a limit: shapes stay simple. Real production quality would need hand painting (Krita, D-005), or much more elaborate generators.

**What production would need**
- A painting tool (Krita, awaiting approval) and normal maps if sprites should react to light.
- Rig templates for 4–8 directions.
- An asset count roughly 4–8× higher per character than P2, because each direction is drawn separately.

## P2 — Painterly Diorama 3D (Approach B, recipe R2 "Painterly Diorama")

**How it was made**
- A Blender script builds the models (shaped primitives, displacement noise, vertex colours, part hierarchy) and exports GLB files.
- In Godot: a toon shader with a brush-noise terminator, inverted-hull ink outline, OmniLights, a blob shadow, an orthographic camera at 30° pitch / 45° yaw, and procedural part animation.

**What worked**
- Real light and depth: the lantern shades nearby props, and shadows sit under objects.
- One model gives every facing direction and every camera angle for free.
- The ground reads like soft, painted terrain.

**What was hard / weak**
- **It reads as generic low-poly 3D**, the risk named in the plan. It is not yet storybook-like: too blue and uniform, with little ink, texture or shape language. Rounded blob trees lose the twisted, quirky Don't Starve silhouettes.
- The creature and character are less expressive than in P1. The face is small and lacks line work.
- Performance is borderline on this laptop. Likely causes:
  - per-light object passes in Compatibility
  - moon shadows
  - the outline pass doubling draw calls

  Possible mitigations, not tried yet and not approved: fewer lights, no moon shadows, MultiMesh foliage, render scale 0.75.
- Building characters by script in Blender is slow to iterate. Real production needs hand modelling or sculpting and texture painting.

**What production would need**
- Hand modelling, plus painted textures or hand-drawn texture decals, to reach the storybook look.
- A performance pass (light budget, shadows, batching).
- More shader work: painted terminators, ink lines on creases, not just outer edges.

## Honest comparison so far

| Criterion | P1 Storybook 2D | P2 Diorama 3D |
|---|---|---|
| Matches art direction (storybook, quirky) | **Strong** | Weak (generic 3D) |
| Character expressiveness | **Strong** | Medium-weak |
| Depth and lighting | Medium (flat) | **Strong** |
| Multi-direction animation cost | High | **Low** |
| Performance on this laptop | **Excellent** | Borderline |
| Iteration speed for me (Claude, with tools) | **Fast** | Slow |

## Recommendation for the rest of VX-1

1. **Build P3, the hybrid (Approach C)**, as planned: P2's 3D ground and lighting stripped down for performance, with P1's 2D ink characters and props as billboards. It aims to keep P1's look and character and gain P2's depth and light.
2. Treat **P4 (3D-rendered sprites, Approach D)** as optional and skip it for now. It needs good 3D models first, which P2 shows are the weak point.
3. At the end of VX-1, also record idle and walk clips and run a greyscale readability check (both not done yet).
