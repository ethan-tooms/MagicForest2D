# FS-3b-2 checkpoint: walk in all 8 directions

**Status:** **Accepted** (owner, 2026-12-08), including the per-view frame counts and the profile stride as built.

## Run it

`godot --path game`, then walk in any direction. The F3 stats show the facing, walk/stand, frame and turn count. F6 → `turn_hysteresis_deg` tunes how eagerly she turns.

## What to look at

| File | What it shows |
|---|---|
| `fs3b/fs3b2_walk_<dir>.gif` (8 files) | About 1 s of steady walking per direction, in game, lit (30 fps, cropped from the route recording) |
| `fs3b/fs3b2_close_frames.png` | In game: 8 directions (rows S, N, E, W, SE, NW, NE, SW), 8 samples across one cycle each |
| `fs3b/fs3b2_walk_frames.png` | Every painted frame of the 5 walk cycles, large |
| `fs3b/movie/fs3b2_route.avi` | The whole route, labelled (1600×900, 60 fps; local only, not in git) |
| `game/benchmarks/fs3b2_plugged.json`, `fs3b2_plugged_stress.json` | Numbers below |

**Re-run:**
- `python tools/art/paintkit/export_forager_views.py --walk --strips` (about 6 min)
- `godot --path game -- --fs3b-walk [--stress] --bench-seconds=30 --tag=plugged`
- `godot --path game --write-movie f.avi --fixed-fps 60 -- --fs3b-route`

## What was built

**1. Posable views** (`tools/art/paintkit/forager_views.py`):
- SE, E, NE and N have the front's part markers, plus their own arm, staff and lantern geometry (`ViewCanvas`).
- **Rest pose is pixel-identical to the accepted stills** in all four views, at gameplay and large scale (automated check).
- **Leg and boot paint order:** each frame paints the two leg+boot pairs far-to-near by ground depth, so a boot stepping away goes behind the other. At rest the original order is kept.

**2. Walk cycles:**
- Each view's boot travels along its own direction of travel: in depth for S/N, sideways for E, both on the diagonals.
- Arms swing along the facing direction. The hem lifts by how much the legs move in depth.
- Frames per cycle: S/N 16, SE/NE 24, E 32. See the deviation below.

**3. In game** (`scripts/forest/forager_anim.gd`):
- 8-way facing from the ground velocity, with a 10° margin (`turn_hysteresis_deg`).
- W/SW/NW are mirrors (D-037).
- Walk phase is kept through turns.
- Standing shows the direction's still.

**4. Lantern light:**
- Follows the painted lantern of the current direction (`player.lantern_offset`, from `views.json`), eased over about 0.1 s.
- The glowcap fill light attached to her follows it too.

**5. Clean-up:**
- FS-2 step-bob off.
- **Method B retired:** cut-out code, `fs_part.gdshader`, `cutout/` assets, the FS-3a test sheet, the B exporter and the F9 toggle are deleted (still in git history).
- The FS-3a capture now runs method A only.

## Against the acceptance criteria

**1. Ground-locked, ≤ 2 px: met.** Planted-boot slide, steady walking, 9 contacts per direction:

| Direction | Mean (px) | Max (px) |
|---|---|---|
| S | 1.63 | 1.83 |
| SE | 1.57 | 1.96 |
| E | 1.55 | 1.82 |
| NE | 1.82 | 1.94 |
| N | 1.71 | 1.83 |
| NW | 1.54 | 1.97 |
| W | 1.75 | 1.81 |
| SW | 1.79 | 1.87 |

Worst: **1.97 px** (stress run: 1.96 px).

**2. No flicker: met.** Two legs walk along the edge between E and SE with the input wobbling ±6° like a stick:

| Leg | Margin 10° (tuned) | Margin 0° |
|---|---|---|
| Out | **1** | 11 |
| Back | **1** | 11 |

With the margin she makes one turn per leg (the turn into it) and no back-and-forth.

**3. On-model in motion:**
- Rest frames match the accepted stills exactly.
- In the frames: the face, hood, basket, staff and lantern stay intact, and the proportions match.
- **Your call:** the profile walk takes long strides, so the legs slant a lot below the hem at full stride. Watch `fs3b2_walk_e.gif`.

**4. Lantern light matches the painted lantern** in every direction, and moves smoothly when she turns. It was checked on the close frames, which have no jumps.

**5. Performance: no drop in the worst frames; averages 4–5 % lower:**

| Run | FS-3b-2 avg / 1 % low FPS | FS-3a (method A) avg / 1 % low FPS |
|---|---|---|
| Normal | 157.8 / 132.9 | 166.7 / 125.4 |
| Stress | 110.3 / 94.3 | 114.6 / 87.2 |

| Run | Worst frame | GPU |
|---|---|---|
| Normal | 8.96 ms (FS-3a 10.55 ms) | 5.81 ms (FS-3a 5.63 ms) |
| Stress | 11.89 ms (FS-3a 14.53 ms) | 8.56 ms (FS-3a 8.30 ms) |

- Average FPS is 4–5 % lower and the 1 % lows are higher. The routes differ (FS-3a only walked north–south), so it's not a strict comparison.
- **Forager texture memory: 30.4 MB** (5 stills + 5 walk sheets, all maps). The budget was ≤ 35 MB.

**6. Your approval of the motion:** accepted 2026-12-08.

## Deviations

1. **More frames for the side and diagonal views** (SE/NE 24, E 32, not 16 everywhere).
   - The plan's "16 frames → ≈ 1.9 px" was worked out for S only. The slide within a frame hold is the screen distance she covers during it, and side-on she crosses the screen twice as fast as toward the camera.
   - With 16 frames everywhere, the first measurement gave 3.4–3.7 px for E/W and 2.7–2.9 px for the diagonals.
   - More frames for those views meets D-034's own criterion (≤ 2 px) everywhere. The Art Bible now records frames per view.
   - To stay inside the memory budget, the glow maps are cropped to the lantern (they hold nothing else). 38 MB → 30.4 MB.
2. **The views capture** (`--fs3b-views`) still works, but stands the stills only. Its FS-3b-1 images were kept as accepted.
3. **Not addressed (FS-3b-3 or later):**
   - idle (she shows the still), run (running uses the walk at run speed)
   - secondary motion beyond the walk's own hood-tip, lantern and scarf sway
   - a settle when she stops

## Next

You review the motion. Then I plan FS-3b-3: idle with breathing and blinks, run, secondary motion, walk/run blending, settling into idle.
