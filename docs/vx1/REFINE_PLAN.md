# VX-1R · Refinement and environment validation (proposed bucket)

**Status: Approved (owner, 2026-12-08). R1 + R2 + forest paint test done; Check-in A reviewed; Refinement 2 (face + forest) proposed in vx1/r/FACE_AND_FOREST_PLAN.md; R3–R6 paused until after it.**

This is still exploration, **not** a production asset batch. Only the assets these two small scenes need get made.

## 1. Owner feedback on check-in 1 (2026-12-08)

**Keep this direction; do not restart.** The P3 designs are the baseline.

**Preserve:**
- the forager's identity: purple hood, lantern, basket, gear
- expressive character design
- the snoutroot and the plants growing on its back
- the glowcaps
- the palette
- the painterly foundation
- the balance between charm and mystery

**Improve:**
1. **Designs:** less cute-anime, more quirky and organic, Don't-Starve-inspired (not copied):
   - distinctive proportions and odd anatomy
   - less perfectly round shapes, more expressive faces
   - irregular clothing and surfaces
   - stronger creature silhouettes
   - charm and readability must survive.
2. **Rendering:** visible painterly texture, more interesting brushwork, material variation, richer light, organic colour transitions. It should look deliberately illustrated, not like vector art with shading.
3. **Forest environment** (the biggest unknown): a beautiful, detailed isometric place that feels like it exists without the player.
4. **Night market:** the same visual identity in a warm, cozy, welcoming tone.
5. **In-game proof** with the real camera:
   - gameplay scale and an extra facing direction
   - walk and idle
   - snoutroot idle and alert behaviour
   - picking an ingredient
   - occlusion and depth sorting

**Judged on the in-game result,** not concept art.

## 2. What this bucket means for the P3 three-way comparison

**Proposed (D-027):** P3-B (hybrid) and P3-C (improved 3D) are **deferred, not rejected.**

- This bucket builds the scenes in Godot using the P3-A painted-2D pipeline: Paintkit art, normal-mapped sprites, 2D lighting.
- It borrows one hybrid idea where it is cheap: a **height map for the ground plate**, so the lantern light rolls over roots and mounds.
- If the forest still lacks depth at the end of this bucket, the fuller P3-B hybrid becomes the next experiment, using these exact assets.
- Rationale: you have chosen the painted direction, and making the environment beautiful is the open question. Three parallel renderers would triple the work before that question is answered.

## 3. Work, in order

### R1 · Design refinement (forager, snoutroot, glowcaps)

Two variants per subject: **A = gentle push**, **B = bolder push**. You pick how far to go.

| Subject | Planned changes |
|---|---|
| Forager | Smaller face in a deeper, asymmetrical hood whose crooked tip droops under its bell. Long thin legs in mismatched stockings above oversized patched boots. Big mitten hands. Slightly mismatched eyes with tired under-eye shading and a crooked, gap-toothed grin. Frayed, uneven hem and scarf. A basket with broken weaves and things sticking out. A ladle with a dent. Keeps: the purple hood, lantern, basket, apron, palette. |
| Snoutroot | Lumpy, asymmetric potato body; hunched stance with longer bent hind legs. Warts and root nodules. One eye bigger than the other. Star-nose feelers that twitch. The back crop grows more organically: crooked sprouts, a tuber half pushed out of the hide. Alert: back tendrils rise, the body freezes low. |
| Glowcaps | Irregular, lopsided caps, one bitten. Gills drip faint glow. Thicker, twisted stems with a mossy foot. |

### R2 · Paintkit v2 (rendering and surface quality)

- **Brushes sized for the final screen.** Strokes are planned at their 1× size (3–8 px), so brushwork survives at game scale rather than blurring into "soft painted".
- **Material library:** knit wool, woven cloth, leather, wood grain, bark, wet mushroom flesh, moss, stone, brass, ceramic, food surfaces (crust, glaze, broth). Each is its own stroke pattern and highlight response.
- **Colour:**
  - temperature shifts: warm light, cool shadow
  - broken colour (scumbling) and dry-brush passes
  - glazes and reflected colour from neighbouring objects
- **Lost-and-found edges:** the ink line thins and disappears in shadow and appears only where shapes need separating, instead of a uniform outline.
- **Shape breakup:** dented, asymmetric silhouettes replace pure ellipses and tubes.

### ✋ Check-in A (small)

- the refined design sheet (A/B variants)
- material swatches
- one 1080p forest paint-test still in the gameplay camera (not yet in-engine), to judge environment beauty early

You pick the variants; then R3–R6 go ahead.

### R3 · Forest scene, in Godot (one clearing, about 1.4 screens, camera follows)

| Layer | Content |
|---|---|
| Ground | A large painted plate: worn animal path, leaf litter, moss, root network, stones, a small puddle reflecting the glowcaps, snoutroot dig marks. Includes a height and normal map so the lantern light reads relief. |
| Midground (y-sorted) | The hero tree plus 2 distinct trees. Roots you walk around and behind. A fallen log. 3–4 unusual plants: e.g. a lantern-pod plant, a curling bladder-vine, a whispering frond. 2 glowcap clusters. |
| Foreground | Dark framing silhouettes (ferns, branches, hanging moss) on parallax layers at the screen edges. They fade when the player is behind them. |
| Background | The canopy overhang, deeper trees lost in fog, light shafts. |
| Atmosphere | Moonlight, lantern, glowcap pulse, layered fog, drifting spores, fireflies |
| "Exists without you" | Tracks, a half-eaten glowcap, a nest in the roots, a moth circling a glow plant |

### R4 · Night market vignette, in Godot (one screen, closer camera)

- **The stall:** a detailed wooden stall with a patched awning and hanging lanterns. A counter with a food display: glowcap skewers, a bowl of steaming broth, jars of pickled ingredients, snoutroot tubers in a crate, spice pouches. A cauldron or grill.
- **Effects:** steam and smoke, ember sparks, flickering lantern light.
- **Surroundings:** neighbouring stalls and string lights fading into the warm haze. One spirit-customer silhouette for scale and tone.
- **Tone:** same palette family and brushwork as the forest, but warm-dominant and cozy, versus the forest's cool, eerie light.
- **Playability:** the forager idles behind the counter. This is a visual demo, not cooking gameplay.

### R5 · Gameplay integration (forest scene)

**Forager:**
- 2 painted facing views: front ¾ and back ¾. Mirroring gives all 4 diagonals.
- Rigged with Skeleton2D and soft mesh deformation for the hood, cloak and basket sway.
- Idle and walk cycles; the lantern swings.

**Snoutroot behaviour loop:**
- wander and sniff
- alert when the player comes near: freeze, ears up
- scurry away, then settle

**Interaction:** walk to a glowcap and press E. The forager crouches and plucks it, the cap pops loose with a glow burst, and a small "+1 Glowcap" basket tick appears.

**Occlusion and depth:**
- y-sorting with trees, log, roots and stones
- the player shows as a silhouette when behind a trunk
- foreground foliage fades over the player

### R6 · Capture and evaluation

**Recordings** (Godot `--write-movie` converted to MP4 with ffmpeg):
- idle
- walk in both views
- snoutroot behaviour
- pick interaction
- occlusion pass
- market ambience

**Stills:**
- forest and market at 1080p
- ×2 crops
- greyscale versions

**Performance**, forest and market separately, both renderers, median of 3 runs:
- average FPS, 1% low, p99 frame time, frame-time standard deviation, % frames over 16.7 ms, worst frame
- draw calls, VRAM
- a frame-time graph
- plus a forest stress variant (3 snoutroots, more particles)

**Workflow log:** hours per asset type; what scales to 8 clearings and ~10 creatures; and what would benefit from a human paint-over.

### ✋ Checkpoint B (end of bucket)

All of the above, with an honest assessment against the criteria below and a recommendation for the next step.

## 4. Acceptance criteria

**Art** (you judge; my checklist):
1. Designs: noticeably quirkier and more organic than check-in 1, and still charming and readable at gameplay scale.
2. Brushwork and material differences are **visible at 1× gameplay scale**, not only in close-ups.
3. The forest reads as one illustrated place, with foreground, midground and background, not props on a flat floor.
4. The market feels warm and cozy, yet clearly the same world and art direction.
5. The forager and snoutroot sit naturally in the scene, lit by the same lights with contact shadows.
6. Greyscale: player, snoutroot, ingredients and walkable path separate clearly from the background, including the snoutroot fix from check-in 1.
7. All of R5's behaviours work in the real camera.

**Performance** (1080p fullscreen, this laptop, best renderer):

| Measure | Target |
|---|---|
| Average FPS | ≥ 90 |
| 1% low | ≥ 60 |
| Frames over 16.7 ms | ≤ 1% |
| Forest stress variant average FPS | ≥ 60 |
| VRAM | under 512 MB |

## 5. Scope limits (to keep this small)

- **Assets:** only what the two scenes need:
  - forager (2 views, rig parts)
  - snoutroot (1 view mirrored, idle and alert)
  - 2 glowcap clusters plus the picked state
  - 3 trees, roots, a log, stones
  - 3–4 unusual plants
  - foreground framing set, ground plate, atmosphere
  - market: stall, about 8 food and display items, lanterns, cauldron or grill, 2 background stall silhouettes
- **Not included:** no further creatures, no 8-direction views, no cooking or market gameplay, no audio, no UI beyond the "+1" tick, no production pipeline lock.
- **Tools:** no new installs. Krita is used for layered master files (`.ora`) of the forager parts, so a paint-over is possible.

## 6. Dependencies and risks

- **Depends on:** the P3 designs, Paintkit, `layout.json` (camera and lights), and the existing capture harness (to be extended).
- **Biggest risk — the environment.** A large ground plate painted by script is the hardest thing in this bucket. That's why Check-in A shows a forest paint-test early.
- **Performance and memory.** Large painted plates cost VRAM. Plan: the ground at 1× with a separate height/normal map, and texture atlases for props. Measured, not assumed.
- **The ceiling of script-made art still applies.** Check-in A will show how far the bolder variants get.
- **Effort.** Roughly the size of P3 step 0 plus the P1 build combined; most of it is R2, R3 and the rig.

## 7. Decisions to approve

| ID | Decision |
|---|---|
| D-026 | Approve the VX-1R bucket as described, with Check-in A and Checkpoint B |
| D-027 | Defer P3-B (hybrid) and P3-C (improved 3D); build VX-1R on the painted-2D pipeline with height-mapped ground. The hybrid is revisited if depth falls short. |
