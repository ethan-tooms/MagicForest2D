# FS-6 checkpoint: environmental animation & lighting

**Status:** awaiting owner review (2026-12-09).

## Run it

`godot --path game`, then stand still and watch.
- Ferns and bushes sway gently and the crowns move more slowly; the willow's strands move most at their tips. A slow gust crosses the clearing every ~12 s.
- Glowcaps breathe, the lantern-pods and the mushroom tree pulse slowly, the shrine candle flickers, and the willow tips twinkle. The light each one casts pulses with it.
- Fireflies wander and blink. Spores rise over the glowcaps; pick a cluster empty and its spores stop.
- The mist drifts and the moon shafts shimmer, with a few cool dust motes in them.
- **L** (gamepad **Y**) eases the lantern between bright and dim. Bright has a faint flicker.
- **F6:** an "Environment motion" section has sliders for sway, pulse, flicker, fireflies, mist drift and the dim lantern, plus a `motion` on/off switch. `--no-motion` on the command line gives the still clearing.

## What to look at

| File | What it shows |
|---|---|
| `fs6/fs6_scene.gif` | VF-B framing, camera still, 8 s (half size) |
| `fs6/fs6_willow.gif` | The willow and the flat-cap glowcaps, 1:1, 6 s |
| `fs6/fs6_lantern.gif` | Lantern bright → dim → bright |
| `fs6/fs6_off.png`, `fs6_on_a.png`, `fs6_on_b.png`, `fs6_dim.png` (+ `_grey`) | Stills: motion off, two moments with motion on, dim lantern |

**Re-run:** `godot --path game -- --fs6 --quick` (about 30 s) · `--fs6-shots` · `godot --path game --fixed-fps 15 -- --fs6-clips` then `python tools/frames_to_gif.py --width 600`.

## What was built
- **Sway** in the world shader (vertex shear, 0 at the root). Ferns peak 1–2 px, bushes about 1 px, crowns up to 2.7 px, willow strand tips 4 px (fragment-stage drape per 6 px column). Trunks, rocks, the log, landmarks and the forager stay still.
- **Pulses** on emission and on the matching light, from one shared formula: glowcaps ±12% (3.1–4.3 s), lantern-pods ±8%, mushroom tree ±5% (very slow), shrine candle flicker, willow twinkle. FS-5's cluster dimming multiplies underneath.
- **Fireflies, spores, shaft motes and mist,** moved from one script (`fs_env.gd`). No new sprites except 20 motes that reuse the spore texture.
- **Lantern:** ±4% flicker and a 0.5 px wobble. Dim = 35% power, 60% radius, no spill, glass glow lowered, eased over 0.3 s. The forager has her own material.
- **No new painted art;** 0 MB of texture memory added.

## Results

| Check | Result |
|---|---|
| Still with motion off / moving with it on | 0.0000 / 0.042 of pixels change in 0.7 s |
| Sway peaks within the plan's ranges | yes (all kinds) |
| Neighbours in lockstep | no: mean nearest-neighbour correlation 0.20, 0 pairs above 0.9 (113 sprites) |
| VF-B value: pool / outside, motion on | 2.53–2.61 (still 2.57; target ≥ 2.3) |
| Outside-pool mean drift with motion | ≤ 1.0% (target ±5%) |
| Glowcap light pulse | ×0.88–1.12 |
| Dim lantern | power 0.52, spill off; pool / outside 1.68 (not held to 2.3, as planned) |
| Bright restored exactly | yes |
| Spores over an emptied cluster | 20/20 stop, the others continue |
| FS-4 sorting probe | 0 errors (8,279 checks); FS-5 probe ALL PASS |

**Performance (FS-4 route, same machine and session):**

| Run | Motion on | Motion off |
|---|---|---|
| Normal | 148.5 fps | 153.4 fps |
| Stress 2× | 122.6 fps | 119.8 fps |

- Motion costs about 3% at normal and nothing measurable in stress.
- Both are lower than the FS-5 checkpoint (179.7 / 130.8). The motion-off run shows the same drop, so it comes from the machine on the day, not FS-6.
- The stress tier stays well above 60 fps.
- The full `--fs6 --stress` run stopped at my run time limit after its lantern and firefly checks (all PASS), so its spores and fps steps weren't reached.

## Your calls
1. Is the motion subtle enough, or too busy? Each kind has its own F6 slider.
2. The willow's strands bend as one painting. Does that read as strands, or does it look rubbery?
3. Is the dim lantern dark enough, or too dark?
