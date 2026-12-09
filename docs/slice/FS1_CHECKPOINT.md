# FS-1 Checkpoint — Static clearing in Godot

**Status:** **Accepted** by owner 2026-12-08, including D-035 (shader lighting) and D-036 (canopy crowns). Not yet committed.
**Bucket plan:** `FOREST_SLICE_PLAN.md` § FS-1.

**Run it:**
- Command: `godot --path game`. The main scene is now the clearing.
- F3: stats.
- F4: VF-B overlay at the same framing.
- Arrows / WASD: debug pan (Shift to pan faster).
- Home: reset the camera.
- F10: VX-1 archive.
- Esc: quit.

## Images (`docs/slice/fs1/`)

| File | What |
|---|---|
| `fs1_vs_vfb.png` | VF-B vs live Godot, colour and greyscale |
| `fs1_vs_vfb_crops.png` | 1:1 crops: forager and lantern pool, snoutroot, shrine, mushroom-tree, dark mid-ground |
| `fs1_pans.png` (+ `fs1_pan_*.png`) | the camera at the four edges of the larger plate |
| `fs1_godot.png` | full-resolution Godot frame at VF-B's framing |
| `fs1_overlay.png`, `fs1_overlay_stress.png` | F3 overlay |

## Look vs VF-B (`fs1/fs1_values.md`)

| Measure (greyscale) | VF-B | Godot | Change | Target |
|---|---|---|---|---|
| Lantern pool mean | 0.372 | 0.372 | −0.1% | |
| Outside pool: mean | 0.146 | 0.144 | −1.0% | ±15% ✔ |
| Outside pool: p10 / p90 | 0.078 / 0.239 | 0.078 / 0.239 | 0% / 0% | |
| **Pool / outside ratio** | 2.55 | **2.58** | +0.9% | ≥ 2.3 ✔ |

The mean absolute RGB difference per pixel is **0.011**.

## Performance — dev laptop, plugged in, 1080p exclusive fullscreen, vsync off, Compatibility

| Run (60 s: 30 s at VF-B framing + 30 s sweeping the whole plate) | Avg FPS | 1% low | Frames over 16.7 ms |
|---|---|---|---|
| **Normal** (10 lights, 149 sprites + 37 crowns, 23 blooms, 142 sparkles) | **158.6** | **135** | 0.01% (one hitch, see below) |
| **Stress ×2** (20 lights, 2× sparkles, 2× mist) | 108.3 | 90.9 | 0.02% |

Targets were an average ≥ 100 and a 1% low ≥ 75: **passed** on both, including the stress tier.

**Other figures (normal run):**
- GPU 5.9 ms per frame, CPU render 1.7 ms, so the scene is GPU-bound.
- 241 draw calls.
- Texture memory 154 MB (budget 400). Video memory 187 MB.

**Measured cost breakdown** (8 s each at VF-B framing, normal tier, one group switched off at a time):

| Switched off | Avg FPS | Cost of that group |
|---|---|---|
| nothing (all on) | 156 | — |
| lights (shader loop) | 324 | **about 3.3 ms**, the largest |
| world sprites | 277 | about 2.8 ms (overdraw of large translucent trees and foliage) |
| screen layers (frame, vignette) | 172 | about 0.6 ms |
| bloom, sparkles, shafts, mist | 187 | about 1.1 ms |
| everything but the ground | 377 | — |

- **Battery:** not measured, because I can't unplug the laptop. Run it yourself with the command below and send me `game/benchmarks/fs1_battery.json`:
  `godot --path game -- --fs1-capture --bench-seconds=60 --tag=battery`
- **One-time hitch:** one frame of about 137 ms right when the benchmark starts. It is the first frame after the screenshot sequence (a one-off texture upload/compile), not a recurring stall: 0.01% of frames, and the 1% low is unaffected. I'll keep an eye on it in FS-2, where the scene runs continuously.

## Complete

1. **Exporter** `tools/art/paintkit/export_forest.py`: one command regenerates every FS-1 asset.
   - It replays `forest_still2`'s placements, seeds and random sequence, so the VF-B frame has the same composition.
   - Sprites are cached by key. The painted plate is cached before shadows, so placement changes re-export in about 2 min.
   - `--force` repaints the sprites; `--ground` repaints the plate.
2. **Ground plate:** 3072×1728 (1.6× the frame each way), same recipe. Static contact shadows are baked in.
3. **153 standing sprites:** 84 from the VF-B frame plus 65 new border sprites (same designs, new seeds). Each has colour, normal, emission and bloom where it glows.
4. **Godot clearing** (`scenes/forest/clearing_01.tscn`, `scripts/forest/clearing_builder.gd`) builds from `clearing_01.json`:
   - a y-sorted world
   - one shared material for every sprite
   - lights in a data texture (`fs_lighting.gd`)
   - atmosphere, frame and vignette
5. **Debug:** F3 overlay, F4 compare, debug pan, and an automated capture/benchmark (`fs1_capture.gd`) that includes the cost breakdown.
6. **Checking tool:** `fs1_compare.py` makes the side-by-side, the crops and the value table.
7. **Decisions recorded:** T-1, T-3, T-4 and T-5 (TECHNICAL_ARCHITECTURE §3, §7; DECISIONS D-035, D-036).

## Deviations (please review)

1. **Lighting is done in our own shaders, not with Godot `Light2D` nodes** (D-035). The plan proposed Godot 2D lights. In testing that approach had two concrete problems:
   - A `PointLight2D` lights each pixel by its screen position, so the forager's head went dark beside its own lantern.
   - The Compatibility renderer can't store values above 1 in 2D, so fog over bright emission washed the mushroom caps out.

   The shaders now compute VF-B's exact lighting per pixel. That gives the match above, and the lantern can still move (it follows the forager).
2. **Canopy crowns on cut trunks** (D-036). The hero, pale and corkscrew trees were painted for VF-B with flat-cut tops above the frame. Once the camera moves, those cuts show as floating poles.
   - Every cut trunk now ends in a dark canopy crown in VF-B's foliage style.
   - **Visible inside VF-B's framing:** the pale tree on the right now ends in a crown instead of a flat cut (top right of `fs1_vs_vfb.png`).
   - You can veto this per tree. The alternative is limiting how far the camera can pan up.
3. **Ground is one texture, not 1024 px chunks** (T-1). It's simpler, has no seams, and off-screen pixels cost nothing.
4. **Below the VF-B frame there are only low plants, no trees.** Trees there would push their crowns into the approved view. This area sits in front of the player, so it's handled in FS-4.

## Incomplete or known issues

- **Top mushroom cap:** about 15% less saturated than VF-B. It sits under the heaviest fog at the top edge, and bloom is added after the tonemap. Minor; I left it rather than skewing the bloom everywhere else.
- **Glow occlusion:** bloom is covered by sprites in front of its source, while VF-B lets bloom spill over them. The difference is barely visible.
- **Exporter speed:** the ground pass slows down much faster than the plate grows (47 min for 2.56× the area), because some ground details redraw a full-canvas mask for every item. This matters only for new clearings; fix it before the next clearing is painted.
- Everything is static in this bucket. Sparkles, fog and the lantern don't animate yet (FS-6).

## Recommendation for the next bucket

**FS-2 — Player movement & camera.** The clearing, lighting and lantern-follow are ready.

The headroom is large enough that FS-2 needs no visual compromises. I'd ask in FS-2 for one choice: how far the camera may pan up. If you veto the crowns, that limit comes into play.
