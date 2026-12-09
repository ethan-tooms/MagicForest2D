# FS-4 checkpoint: depth sorting & occlusion

**Status:** built 2026-12-08, **waiting for your review**.

## Run it

`godot --path game`, then walk behind the mushroom tree, the willow, the shrine, the pale tree at the east edge and the pod plants, and along both sides of the mossy log. F9 shows the sort points, her see-through window, and the props currently drawn in front of her.

## What to look at

| File | What it shows |
|---|---|
| `fs4/fs4_shots.png` | Her at 8 spots (behind each tall prop, inside the willow curtain, at both ends of the log), occlusion on (left) and off (right) |
| `fs4/fs4_<prop>.gif` (7) | In game, she walks a full circle round each prop: the log, willow, mushroom tree, shrine, pale tree, pod plant, stump (15 fps) |
| `fs4/fs4_debug_view.png` | The same 8 spots with the F9 view on |
| `fs4/movie/fs4_route.avi` | The whole route round all 16 props, labelled (local only, not in git) |

**Re-run:**
- `python tools/checks/check_sort.py` (seconds)
- `godot --path game -- --fs4 --quick` (30 s)
- `godot --path game -- --fs4 [--stress] [--no-occlusion] [--no-strips] --tag=plugged` (full)
- `godot --path game -- --fs4-shots [--sort-debug]`

## What was built

**1. Foot-point audit** (`tools/checks/check_sort.py`): it checks all 148 sprites' foot points against their opaque base, and their collision footprints against their feet.
- **Fixed:** 1. The log is sorted by its new sort line instead of its foot, which sat 25 px in front of its footprint.
- **Justified:** 27, each with a `foot_note` in the clearing data:

  | Flagged | Why it's right |
  |---|---|
  | 25 trees | The foot is the trunk's centre on the ground; the roots spread 11–35 px toward the camera below it |
  | 2 vines, 1 broadleaf | Only thin, soft pixels lie below the foot |

The notes and the sort line come from `export_forest.py` (a new `annotate` step), so they survive a re-export. Nothing else in the clearing data changed (checked).

**2. The mossy log is sliced:** 4 vertical strips of the same texture. Each sorts at its own point on the log's centre line, taken from the end caps of its collision capsule.
- The pixels stay put: on screen it's **pixel-identical** to the single sprite (max difference 0).
- The lighting uses the log's real foot (a new `foot_dy` in the world shader), so the strips light exactly as the whole log did.
- Any prop with a capsule footprint gets this automatically (`sort_line` in the clearing data).

**3. See-through window:** props 150 px or taller that are drawn in front of her turn 40% opaque in a soft oval round her body.
- Only the part over her becomes see-through, and it ramps in over the first 12 px of depth so crossing a prop's foot line doesn't pop.
- It's done in the world shader with global uniforms (`fs_occlusion.gd` sets them each frame). No extra draw.
- The snoutroot has its own window too (for FS-7).

**4. Silhouette:** a prop in front of her draws her outline (a moonlit rim) where it covers her, plus a plum fill outside the window.
- The shader reads her current animation frame, so the outline matches her pose, direction and mirroring.
- It's drawn only by props in front of her, so it never tints her visible parts.

**5. F9 debug view:**
- sort points: orange = occluder, cyan = log strip, grey = other
- the log's sort line
- her sort line and window
- red outlines on the props currently drawn in front of her

## Against the acceptance criteria

**1. No sorting errors: met.** The probe checks every frame where her sprite overlaps a prop with a footprint, comparing draw order with true depth: the footprint centre, or the log's sort line at her x.

| Run | Props circled | Checks | Errors |
|---|---|---|---|
| Full route | 16 | 10092 | **0** |
| Full route, stress | 16 | 7015 | **0** |
| Quick, log as one sprite (`--no-strips`, the old behaviour) | 5 | 3851 | 80 (all on the log) |
| Quick, with strips | 5 | 4305 | **0** |

So the probe catches the log bug, and the strips fix it.

**2. She is never lost: your call.** Behind every tall prop she's visible through the window, with her outline. Compare the left and right halves of `fs4_shots.png`; with occlusion off she's fully hidden behind the shrine and the trunks.

**3. It looks right: your call.**
- The log is pixel-identical after slicing (checked).
- Look at the window's strength (40%) and the rim and fill colours in the shots and GIFs. They're single constants in `fs_occlusion.gd` and the project's shader globals, so they're easy to retune.

**4. Foot audit: met.** All flags are fixed or justified (above). `check_sort.py` passes.

**5. Performance: no measurable cost.**

Full FS-4 route, occlusion on and off, same build:

| Run | On | Off | GPU on / off |
|---|---|---|---|
| Normal | 181.6 / 135.9 FPS / 10.43 ms | 184.6 / 130.3 FPS / 10.79 ms | 4.78 / 4.7 ms |
| Stress | 128.5 / 100.6 FPS / 12.27 ms | 128.8 / 100.5 FPS / 12.63 ms | 6.94 / 6.93 ms |

FS-3b-2 walk route, this build against the FS-3b-3 build:

| Run | FS-4 build | FS-3b-3 build |
|---|---|---|
| Normal | 158.4 / 133.2 FPS / 9.68 ms | 158.5 / 132.8 FPS / 10.0 ms |
| Stress | 110.8 / 93.5 FPS / 13.41 ms | 110.9 / 94.5 FPS / 12.29 ms |

Average and 1% low are unchanged. The stress run's single worst frame was 1.1 ms higher; the on/off comparison shows the occlusion adds nothing, so I take that as noise.

**6. Your approval:** pending.

## Deviations

1. **The hero tree isn't on the route:** its back is outside the walkable area, so she can never stand behind it. The route circles the 16 props whose surroundings she can reach. The pale tree at the east edge and the two pods and two fronds cover the "tall tree" cases.
2. **The window doesn't ease over time:** it ramps with depth and moves with her, which already makes it smooth, so I didn't add a time ease. Watch the GIFs.
3. **Glows (the mushroom caps' bloom) aren't windowed.** They sit high on the prop and don't cover her in any spot I tested.

## Next

You review. FS-5 (ingredient interaction & gathering) is next, planned in full first.
