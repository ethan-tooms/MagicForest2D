# VX-1R · Check-in A

**Status: Awaiting review.** R3–R6 (the forest and market in Godot, gameplay integration, capture) have not been started. They wait for your variant pick and go-ahead.

## Deliverables (all in `docs/vx1/r/`)

| File | What |
|---|---|
| `refined_sheet.png` | Forager A and B, 4 expressions per variant, snoutroot A idle / B idle / B alert, glowcaps A and B plus the after-picking state |
| `game_scale_AB.png` | A vs B at 1× gameplay scale (player 130 px), greyscale for both, B at ×2 |
| `materials.png` | The Paintkit v2 material library: 16 materials under the same light |
| `forest_still.png` | **1080p forest paint-test** in the gameplay camera (pitch 30°, yaw 45°, 93.9 px/m), uses variant B |
| `forest_still_grey.png` / `forest_still_x2.png` | Greyscale readability; ×2 crop around the player |
| `forest_albedo_unlit.png` | The same scene before night lighting (layer breakdown) |

**Code:**
- `tools/art/paintkit/paintkit2.py`: stroke engine and materials
- `designs2.py`: refined designs and environment props
- `build_sheet2.py`: the sheets
- `forest_still.py`: the scene compositor

## What changed

**Rendering (Paintkit v2):**
- **Strokes:** assets are painted with real brush strokes, coarse to fine and error-driven. Each stroke follows the form, has bristle streaks, runs dry at its end, and is tinted warmer in light and cooler in shadow.
- **Visible at 1×:** stroke sizes are set in design units for gameplay scale, so brushwork shows at 1×.
- **Materials:** 16 materials, each with its own stroke size and length, surface pattern, gloss and subsurface glow (skin, flesh and hide get a warm band where light turns to shadow).
- **Lost-and-found edges:** inner lines are thin, broken and tinted with the local shadow colour. A separate silhouette pass separates the figure from the world.
- **Shape breakup:** `rough()` dents and wobbles every outline; there are no more perfect ellipses.

**Designs:**
- **Forager:**
  - gap-toothed crooked grin, tired under-eyes, mismatched eyes (B: one half-lidded and sly)
  - asymmetric patched hood with a drooping bell tip
  - thin legs in mismatched stockings (one darned), oversized patched boots, knitted mittens
  - ragged hem with grime, uneven apron with stains, dented ladle, broken basket weave
  - B also: a pointy nose, a fish tail in the basket, a moth at the lantern
- **Snoutroot:**
  - hunched, lumpy pear body with longer hind legs and spindly root legs with split toes
  - lopsided eyes (one big, one tiny)
  - warts and dangling root nodules
  - tubers bursting from torn hide, crooked sprouts with leaf pairs
  - a lighter belly (fixes the check-in 1 greyscale issue)
- **Glowcaps:** lopsided caps, one bitten, glow dripping from the gills, twisted stems on a mossy foot. There's an after-picking state for the interaction.

**Forest still**, built the way the Godot scene will be:
- **Ground:** a painted plate.
  - stroke-painted soil, moss and leaf litter
  - a worn animal track
  - grass clumps, flowers and tiny mushrooms
  - roots sinking into the soil
  - a puddle reflecting the glowcaps
  - dig marks and footprints
- **Sprites:** y-sorted painted sprites with normal and emission maps.
- **Night lighting:**
  - ambient light plus moon dapple
  - a warm lantern pool and cyan glowcap pools, with sprites shaded towards the light
  - bloom
- **Atmosphere:** distance fog, mist, moon shafts and fireflies.
- **Foreground frame:** a dark, slightly soft canopy and near-camera ferns.
- **New props:**
  - an ancient hero tree with a knot-face, shelf fungi, and a hollow holding a nest of glowing eggs
  - a pale "lantern birch"
  - a mossy hollow log
  - stones
- **Unusual plants:** lantern-pods (warm glowing seed pods), a bladder-vine (translucent bulbs), whisper fronds (fiddlehead curls).

## Honest assessment

**What works:**
- The painted look survives at gameplay scale; brush texture and materials are visible at 1×.
- The designs are quirkier and more organic but still read as the same characters.
- In the forest still:
  - the back forest wall fading into fog, the mid-ground and the dark foreground frame give real depth
  - the lantern and glowcap pools carry the mood
  - greyscale separates player, snoutroot, glowcaps and the path clearly

**What doesn't yet:**
1. **The lighting and mist shapes are too geometric:** a visible diagonal X of light bands across the floor. This comes from noise stretched along the camera's world axes; in-engine it will be replaced by hand-placed light textures.
2. **Repetition:** the ferns and bushes come from a few generators, so stamps visibly repeat. R3 needs more variety per prop type, plus hand-placed clusters rather than rings.
3. **The floor still reads a little "painted wallpaper"** in the large mid-ground areas. It needs more structure: patches of exposed roots, stone slabs, fallen branches, denser vegetation clusters.
4. **Faces:** better than check-in 1, but the eye and nose construction still looks assembled from parts. It is the area that would benefit most from a human paint-over in Krita.
5. **Render time:** the still takes about 5.5 minutes to render. In-engine, the ground plate is painted once per clearing and the sprites once each, so runtime cost is unaffected. Iteration is slower, though.

**Variant recommendation:** **B for the forager and snoutroot.** It reads better at 1× (silhouette, boots, eye) and is closer to the quirky brief. Glowcaps A and B are nearly the same; take B for its more visible drips.

## Effort log (approximate Claude working time)

| Step | Time |
|---|---|
| Paintkit v2 (stroke engine, materials, edges) | ~1.5 h |
| Forager A/B, including 2 revision passes | ~1.5 h |
| Snoutroot A/B (3 shape passes) and glowcaps | ~1 h |
| Environment props | ~45 min |
| Forest compositor (3 passes) | ~1.5 h |

| Render | Time |
|---|---|
| Refined sheet | 64 s |
| Materials | 10 s |
| Game-scale strip | 11 s |
| Forest still | about 330 s |
