# VX-1R · Check-in G: face A finalised + forest refinement

**Status: Awaiting review.** R3–R6 (in-engine forest, market, gameplay integration, capture) have not been started. They resume after your go-ahead.

## 1. Face A finalised (D-031)

`faces/face_A_final.png` shows:
- the full-body front (B body, face A)
- all 8 expressions
- a blink cycle that works on any expression (open, half, closed); for example, closed while determined and half-closed while amused
- the back of the head
- a 1× gameplay strip

Small changes from Check-in F:
- the mouth sits a little lower and wider, with a lit chin form, so the lower face isn't empty
- blinks are a relaxed lid, not the happy-closed arc
- the hood tip can no longer leave the canvas

As you said, this is a basis and can change as the game develops. Everything is a value in `face.py` (`DIRS["A"]`, `EX`), so later tweaks are cheap.

## 2. Forest refinement

| File (in `docs/vx1/r/`) | What |
|---|---|
| `forest_still_g.png` | The refined 1080p still |
| `forest_still_g_grey.png`, `forest_still_g_x2.png` | Greyscale, and a ×2 crop around the player |
| `checkin_g_before_after.png` | Before / after, in colour and greyscale |
| `checkin_g_details.png` | Before / after close-ups: forager, snoutroot, both landmarks, and the mid-ground outside the lantern |

### What changed, against the plan (FACE_AND_FOREST_PLAN.md §8)

| Area | Done |
|---|---|
| **The "X" artefact** | **Root cause found:** the world-space noise wrapped its lookup grid at the world origin, so every noise layer (soil, moss, dapples, mist) had a hard seam along the two world axes through the player. The jump at the seam was 0.68, against about 0.01 normally. The new still uses a seamless grid (step at most 0.02). The path's branch, which crossed at the player, is removed. The dapples and mist are now hand-placed shapes instead of stretched noise. |
| **Readability outside the lantern** | Higher moon ambient, slightly lighter soil, and a cool moon rim on every sprite edge facing the moon. Measured on the greyscale (excluding the frame edges): the mean brightness outside the lantern rose from 0.109 to 0.146 (+34%), and the bright mid-ground values (90th percentile) from 0.173 to 0.239. **The lantern still dominates:** the pool is 2.55× brighter than its surroundings (it was 2.89×). |
| **Silhouettes and variants** | New in `designs3.py`: corkscrew-trunk tree, shelf-mushroom stump, glow-moss willow, two new ferns (sword, lady) and two new bushes (broadleaf, bramble). Undergrowth is now hand-made clusters around trees, rocks and landmarks, and every plant sprite is painted with its own seed (no identical copies). |
| **Textures** | Soil clods and root fibres, moss cushions with lit tops, rocks with strata and lichen, leaf-shaped strokes on the new foliage. |
| **Landmarks** | The forager's **shrine stone**: a carved ladle, offering bowls (berries, a glowcap, a mushroom) and a candle. The **glowing mushroom-tree**, a vertical marker at the right. Both cast their own light. |
| **Snoutroot** | Stands on a patch of lighter packed soil beside a glowcap, with a stronger contact shadow, a moon rim and tracks leading to it. |
| **Forager** | Face A, moon rim on the back edge, a lighter path behind the figure. |
| **Kept** | The lantern as the primary light, the blue glowcaps, the cool dark palette, the warm light around the player, the winding path (same route, gentler bends), and the illustrated style. |

### Honest weak spots

- **The mushroom-tree is the brightest cool thing on screen.** It's a good landmark but competes slightly with the lantern, and its top cap is cut off by the canopy. I could dim it or move it further back.
- **The willow's crown** sits a little stiffly, and its moss strands look evenly striped.
- **The big foreground framing ferns are unchanged** (still the old fern, darkened and blurred). I left them alone as unrelated framing, so they are the most repeated shape left.
- **The snoutroot is still small and fairly dark.** Separation is better, but in-engine an idle animation will do more for it than value alone.
- **This is still a paint test** and takes about 9½ minutes to render. In Godot the same layers are real-time sprites and lights.

### Tools

- `designs3.py` holds the new props. `forest_still2.py` builds this still, and `build_checkin_g.py` builds the comparison.
- `forest_still.py` gained optional parameters (`path`, `branch`, `lift`, `extras`, `amb_k`, `dap`, `moon_rim`, `mist`, `SEAMLESS`). With the defaults it still renders the check-in A image exactly, so the "before" is reproducible.
- No existing prop function was changed. No installs.

## Next (already approved, waiting for your go-ahead)

Resume VX-1R R3–R6: build this clearing in Godot (sprites with normal and emission maps, 2D lights, y-sort, occlusion), the market vignette, gameplay integration (idle/walk, snoutroot behaviour, picking), then capture and benchmarks. The in-engine version would also carry the seamless-noise fix and the new props.
