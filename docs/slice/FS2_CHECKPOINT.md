# FS-2 Checkpoint — Player movement & camera

**Status:** **Accepted** by owner 2026-12-08, including the deviations listed below. Not committed.
**Bucket plan:** `FOREST_SLICE_PLAN.md` § FS-2.

**Run it:** `godot --path game`

| Key | Does |
|---|---|
| Arrows / WASD, left stick | walk (8 directions, screen-relative) |
| Shift, B, right trigger | run |
| F6 | tuning panel: live sliders, "Save" writes `game/data/player_tuning.tres` |
| F7 | colliders + walkable boundary |
| F8 | free camera (the old FS-1 debug pan; arrows move the camera, not her) |
| Home | snap the camera back to her |
| F3 / F4 / F10 / Esc | stats / VF-B compare / VX-1 archive / quit |

## Images and recording (`docs/slice/fs2/`)

| File | What |
|---|---|
| `fs2_route.gif` | the scripted walk/run route (18.7 s), reduced preview: 480×270, 15 fps |
| `movie/fs2_route.avi` | the same route at full quality: 1600×900, 60 fps MJPEG, 157 MB. Git-ignored. |
| `fs2_start.png` | standing at the start position (framing check) |
| `fs2_lantern_shrine.png`, `fs2_lantern_path.png`, `fs2_lantern_facing_left.png` | the three lantern sample spots |
| `fs2_colliders.png` | the F7 view: footprints (red), walkable boundary (yellow), her foot capsule (green) |
| `fs2_shots.json` | her screen position and facing in each shot |

## Acceptance criteria

| # | Criterion | Result |
|---|---|---|
| 1 | Movement feels weighted and responsive in 8 directions | **Needs you to play it.** The route uses all 8 directions at walk and run speed. F6 tunes it live. |
| 2 | No visible jitter or stutter | **Pass (measured).** I tracked the frame-to-frame scroll of all 1121 recorded frames: no stalls, no direction reversals, and the largest change in scroll speed between two frames is 0.99 px. Please confirm by eye at 60 Hz. |
| 3 | Collision; no leaving the clearing; no snagging | **Pass.** The route pushes into the shrine and toward the south edge. Both stop at the collider on every lap: all 11 pushes in each 60 s run were blocked, normal and stress. No snags. |
| 4 | Lantern pool centred on her hand in both facings; ratio ≥ 2.3 at three spots | **Centred: pass.** The pool mirrors with her facing (see the shots). **Ratio: 2 of 3 spots pass.** See below. |
| 5 | Start position reproduces VF-B's framing | **Pass, exactly.** `fs2_start.png` is pixel-identical to the accepted `fs1_godot.png` (zero difference). Its difference from VF-B is the same as FS-1's (0.011). |
| 6 | Walking: average ≥ 100 FPS, 1% low ≥ 75, normal and stress, no recurring hitches | **Pass.** See Performance. |

**Lantern pool / outside ratio** (greyscale, the same measure as FS-1; pool ellipse 360×180 at her lantern hand):

| Spot | Facing | Ratio |
|---|---|---|
| Start (VF-B framing) | right | 2.58 |
| By the shrine | left | 2.84 |
| On the path | right | 2.61 |
| Grass south of the path, near the willow | left | **2.22** |

The light itself is identical at every spot: same lantern, same values. The fourth spot measures lower for two reasons:
- The pool falls on dark moss rather than the pale path.
- The glowcaps and the willow light up the surroundings.

So this is about the ground under her, not a lighting fault. I didn't brighten the lantern to pass the number, because that would change the accepted FS-1 look. If you want the pool to read more strongly on dark ground, that is a lighting change and belongs in FS-6 (lantern), where you'd approve it.

## Performance — dev laptop, plugged in, Compatibility, walking the route

| Run (60 s, walking/running the route continuously) | Avg FPS | 1% low | Worst frame | Frames over 16.7 ms |
|---|---|---|---|---|
| **Normal**, exclusive fullscreen 1080p, vsync off | **165.9** | **144** | 8.5 ms | 0% |
| **Stress ×2**, exclusive fullscreen 1080p, vsync off | **113.5** | **100** | 12.1 ms | 0% |
| Normal, windowed (maximised), vsync on | 60.0 | 54.3 | 26.3 ms | 0.22% over 20 ms |
| Stress ×2, windowed (maximised), vsync on | 60.0 | 53.7 | 23.1 ms | 0.14% over 20 ms |

- **Targets:** average ≥ 100 and 1% low ≥ 75. Passed on both uncapped runs, and faster than FS-1 (158.6 / 135).
- **Normal run figures:**
  - GPU 5.7 ms per frame, CPU render 1.6 ms
  - 238 draw calls
  - texture memory 154 MB, the same as FS-1
- **Windowed vsync:** 3598 of 3600 frames were presented in 60 s. The few late frames (8 in the normal run) are late wake-ups by the Windows compositor. The next frame makes up the time, so motion doesn't visibly skip. These runs use real clock times, because Godot smooths `delta` under vsync and would hide them.
- **FS-1's one-time hitch** (137 ms at benchmark start) didn't recur: the worst frame while walking is 8.5 ms.
- **Battery:** still not measured. With the laptop unplugged, run:
  `godot --path game -- --fs2-capture --bench-seconds=60 --tag=battery`

## Tuned values (the starting values; unchanged until you tune them)

| Setting | Value | Setting | Value |
|---|---|---|---|
| Walk speed | 205 px/s (≈ 2.2 m/s) | Run speed | 375 px/s (≈ 4.0 m/s) |
| Acceleration time | 0.12 s | Deceleration time | 0.15 s |
| Turn-around time | 0.10 s | Vertical factor | 0.5 (true dimetric) |
| Step-bob | on, 2 px every 34 px walked | Camera smoothing | 0.28 s, critically damped |
| Look-ahead | 70 px horizontal, 35 px vertical, eased over 0.45 s | | |

The defaults live in `scripts/forest/player_tuning.gd`. `game/data/player_tuning.tres` appears when you first press Save in the F6 panel, and from then on overrides the defaults.

## Complete

1. **Player** (`scenes/forest/player.tscn`, `scripts/forest/player.gd`):
   - a `CharacterBody2D` with its origin at her feet, carrying the existing forager sprite and contact shadow
   - screen-relative 8-direction movement with equal ground speed in every direction
   - weighted acceleration, deceleration and turn-around
   - mirrored facing, with the lantern light's offset mirrored too
   - placeholder step-bob
2. **Gamepad** (`scripts/core/input_setup.gd`): left stick moves (dead zone 0.2); B or the right trigger runs.
3. **Collision:**
   - The exporter writes a footprint for every blocking sprite (trees, rocks, props, landmarks). Each one is derived from the sprite's alpha width at its foot line: a 2:1 ellipse, or a capsule polygon for long horizontal props such as the log.
   - It also writes the walkable boundary (an ellipse just inside the undergrowth ring).
   - The builder turns these into static colliders.
   - No per-asset overrides were needed (see the F7 view). The hero tree's footprint at the top is generous, but it lies outside the walkable edge, so it has no effect on play.
4. **Camera** (`scripts/forest/follow_camera.gd`):
   - critically damped follow with eased velocity look-ahead
   - clamped to the plate
   - framing at VF-B's foot position (960, 600)
   - Home snaps it back to her
5. **Tuning panel** (F6, `scripts/forest/tuning_panel.gd`), **collider view** (F7, `collider_debug.gd`), **free camera** (F8).
6. **Capture** (`scripts/forest/fs2_capture.gd`):
   - a scripted route with snag detection and push tests
   - screenshots
   - 60 s walking benchmarks
   - `--fs2-route` for `--write-movie`
   - `--windowed-vsync` for the windowed check
   - stress-tier shots now get a `_stress` suffix, as in FS-1

## Deviations (please review)

1. **No physics interpolation; the update order is fixed instead.** The plan proposed Godot's 2D physics interpolation. Instead, the player moves in the render step and the order inside each frame is fixed: input/capture, then player, then camera, then lighting.
   - It meets the same goal, with no jitter at any frame rate, without a one-tick lag between input and screen.
   - The recording analysis above is the evidence.
   - Collision still uses `move_and_slide`.
2. **No MP4: ffmpeg isn't installed.** Godot's movie writer produces an AVI. I made the GIF preview from it with Python (Pillow) and kept the full AVI, git-ignored. If you want MP4s for future checkpoints, I'd need your approval to install ffmpeg (for example `winget install Gyan.FFmpeg`).
3. **The recording is 1600×900, not 1080p.** The movie writer records at the window size. Movement and camera behaviour are identical; screenshots and benchmarks are 1080p.
4. **The walkable boundary is an ellipse,** not a hand-traced outline of the undergrowth ring. It sits just inside the ring all the way round in the F7 view. A traced outline can come with exits (B10).
5. **Lantern ratio at one spot is 2.22** (criterion 4, explained above).

## Incomplete or known issues

- **She can still disappear behind trunks and the big tree roots.** This was expected; occlusion fading is FS-4.
- **One front-facing sprite slides in all directions.** This placeholder lasts until FS-3; the step-bob is there only to judge speed.
- **Feel (criterion 1) and jitter by eye (criterion 2) need you to play it.** The F6 values above are only the starting point.
- **Battery** is not measured (command above).

## Recommendation for the next bucket

**FS-3: directional views plus idle, walk and run animation (decides D-034).** Speeds and camera distance are now real, so animation timing can be set against them.

Before planning FS-3 I'd like your verdict on:
- the feel, once you've played and tuned it with F6
- the 2.22 lantern spot (accept it, or note it for FS-6)
- whether to install ffmpeg for MP4 recordings

I'll present the full FS-3 plan for approval before building anything.
