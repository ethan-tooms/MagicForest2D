# FS-3b-3 checkpoint: idle, blinks, run, stopping, secondary motion

**Status:** **Accepted** (owner, 2026-12-08: "I approve for now"). FS-3 is complete.

## Run it

`godot --path game`, then walk, run (Shift / B / right trigger) and stop in any direction, and wait while she stands. F3 shows the state (idle / walk / run / settle), frame and turns. In F6, `run_on_speed` / `run_off_speed` and `blink_min_s` / `blink_max_s` can be tuned live.

## What to look at

| File | What it shows |
|---|---|
| `fs3b/fs3b3_run_<dir>.gif` (8) | About 0.7 s of steady running per direction, in game, lit (30 fps) |
| `fs3b/fs3b3_idle_s.gif`, `_se`, `_e`, `_n` | Standing: breathing, sway, blinks. S is 12 s long and has several blinks |
| `fs3b/fs3b3_stop_walk_se.gif`, `stop_walk_s`, `stop_walk_n`, `stop_run_e`, `stop_run_nw` | Stopping from a walk and from a run: settle, then idle |
| `fs3b/fs3b3_ramp_s.gif` | Walk → run → walk with the run button |
| `fs3b/fs3b3_hover_out.gif` / `_nohyst.gif` | Speed jittering around the run threshold, with and without the switch margin |
| `fs3b/fs3b3_run_frames.png` | In game: 8 directions × 8 samples across one run cycle |
| `fs3b/fs3b3_frames.png` | The painted frames, large. Per view: 8 run samples, then idle (with half and closed eyes for S/SE/E), then the settle |
| `fs3b/movie/fs3b3_route.avi` | The whole labelled route (local only, not in git) |

**Re-run:**
- `python tools/art/paintkit/export_forager_views.py --run|--idle|--settle|--walk [--views=..]` (all sets, about 10 min on 7 cores)
- `godot --path game -- --fs3b3 [--stress] --bench-seconds=30 --tag=plugged`
- `godot --path game --write-movie f.avi --fixed-fps 60 -- --fs3b3-route`

## What was built

**1. Idle** (`forager_walk.idle_pose`): 12 frames, a 2.4 s loop on a clock.
- She breathes: the body rises 0.8 units and the head follows a little later.
- The hood tip and bell sway, the lantern swings ±0.05 rad, the scarf and hem drift, and the moth circles.
- Frame 0 is the rest pose.

**2. Blinks:** S, SE and E have half-closed and closed eyes for every idle frame, from the face rig's own blink.
- A blink (half, closed, half: 60 ms each) can land on any breathing frame, so the interval is a true random 2.5–6 s.
- Blinks happen only while idle. One that comes due while she moves waits until 0.4–1.5 s after she settles.

**3. Run** (`run_pose_view`), distance-driven like the walk:
- 90 ground px per cycle, with each boot planted 35% of the cycle and a flight phase between.
- Boot lift 12 units. The body drops at contact and rises in flight. Arms swing about twice as far.
- She leans forward by a shear of the upper body: 0 at the hem, 6 units at the hood top, never rotated, so the brushwork stays put.
- Follow-through: the hood tip and bell trail, the lantern swings (no trailing bias, so it doesn't swing into the hood), the basket bounces, and the scarf and hem trail behind.
- Frames per cycle: S/N 24, SE/NE 36, E 48.

**4. Stopping** (`settle_pose`): 6 frames over 0.3 s.
- It starts from the walk pose nearest the phase where she stopped (0, ¼, ½ or ¾ of the cycle).
- The feet close up with a small lift of the moving boot, and the body dips.
- The lantern swings forward and back, the hood tip and bell overshoot and return, and the basket bumps.
- The last frame is the rest pose.

**5. In game** (`forager_anim.gd`):
- **States:** idle / walk / run / settle.
- **Walk ↔ run:** by ground speed, with a 300 / 260 px/s margin. The switch waits for the next heel strike; walk and run share the phase, and their heel-strike poses match.
- **Stopping:** walk or run → settle → idle. Moving again during the settle cuts straight back into the walk or run.
- **Lantern light:** follows the lantern's swing in every run, idle and settle frame, from each frame's lantern offset in the JSON.

**6. Canvas headroom (a fix):**
- The animation canvas has 24.2 units (13 px in game) of headroom above her.
- The approved hood curl already touched the canvas top, and running lifts it 2–3 px higher, so it would have been clipped. See deviation 1.

## Against the acceptance criteria

**1. Run is ground-locked: met.** Planted-boot slide, steady speed, in game:

| Direction | Walk mean / max (px) | Run mean / max (px) |
|---|---|---|
| S | 1.66 / 1.80 | 1.66 / 1.82 |
| SE | 1.68 / 1.93 | 1.72 / 1.89 |
| E | 1.73 / 1.83 | 1.53 / 1.83 |
| NE | 1.85 / 1.91 | 0.57 / 1.66 |
| N | 1.58 / 1.80 | 1.70 / 1.84 |
| NW | 1.53 / 1.96 | 1.69 / 1.91 |
| W | 1.74 / 1.78 | 1.49 / 1.74 |
| SW | 1.82 / 1.85 | 0.66 / 1.94 |

Worst: walk **1.96 px**, run **1.94 px** (stress run: 1.92 / 1.83 px).

**2. No pops: met.**
- **Seams:** idle frame 0 and the last frame of all 4 settle entries are pixel-identical to the still, in all 5 views (automated check).
- **Hover legs** (speed jittering 280–310 px/s around the 300 threshold, 4 s each):

  | Leg | Margin 300 / 260 (tuned) | No margin |
  |---|---|---|
  | Out | **1** | 10 |
  | Back | **1** | 10 |

  The stress run gave the same counts.
- **Switch timing:** every switch landed within 0.042 of a heel strike (0 or 0.5 of the cycle), which is under one frame.
- **Stops:** walk or run → settle → idle with no jump. Watch the `stop_*` GIFs.

**3. Blinks: met.**
- 6 blinks per probe pass, none outside idle.
- Intervals in the 16 s idle: [3.32, 2.68, 2.64] s (stress run: [5.87, 5.63, 2.82] s).
- **Your call:** whether the blink reads at gameplay size (`fs3b3_idle_s.gif`, `fs3b3_idle_e.gif`).

**4. On-model: your call.**
- The lean, follow-through and breathing keep her proportions and face (`fs3b3_frames.png`).
- The run has a flight phase, higher knees and a forward lean, so it shouldn't read as a fast walk.
- The idle is small motion at 5 fps with soft holds. Watch for steppiness in `fs3b3_idle_s.gif`.

**5. Performance: no drop from the new animation.**

Same route (the FS-3b-2 walk route) on this build, against FS-3b-2:

| Run | This build: avg / 1% low / worst | FS-3b-2 | GPU (this build / FS-3b-2) |
|---|---|---|---|
| Normal | 158.5 / 132.8 FPS / 10.0 ms | 157.8 / 132.9 FPS / 8.96 ms | 5.84 / 5.81 ms |
| Stress | 110.9 / 94.5 FPS / 12.29 ms | 110.3 / 94.3 FPS / 11.89 ms | 8.53 / 8.56 ms |

- Average and 1% low are unchanged.
- The single worst frame is 0.4–1.0 ms higher. That's one frame in about 4,700, within run-to-run noise, but it doesn't strictly meet "not worse".

The FS-3b-3 route (which adds running, stopping and idling):

| Run | Avg / 1% low FPS | Worst | GPU |
|---|---|---|---|
| Normal | 152.2 / 129.4 | 9.76 ms | 6.13 ms |
| Stress | 106.3 / 89.8 | 12.27 ms | 8.9 ms |

This route is 3–4% slower than the walk route because running scrolls more of the clearing; the same-route comparison above shows the animation itself costs nothing measurable.

**Memory:** forager textures **140.2 MB**, more than the ~98 MB I estimated:
- the 24 extra blink frames per eye-showing view
- the taller canvas

The clearing's total texture memory is 317.2 MB (budget 400). You said size isn't a constraint; I'm reporting it anyway.

**6. Original FS-3 criteria:**
- **Face readable at gameplay scale, proportions as VF-A:** unchanged from FS-3b-1/2, and the rest frames match the stills.
- **No foot sliding:** ≤ 2 px for walk and run, in all 8 directions.
- **Direction changes read clearly:** 1 turn per wobbling edge leg (FS-3b-2 route re-run on this build: {'edge_back': 1, 'edge_back_nohyst': 11, 'edge_out': 1, 'edge_out_nohyst': 11}).

**7. Your approval of the motion:** accepted 2026-12-08 ("for now").

## Deviations

1. **Every sheet was repainted on a new canvas, including the accepted stills and walk.** Two problems led to this:
   - **Brush noise:** Paintkit's noise depends on the canvas height. The stills were painted on the shorter design canvas and the animation frames on a taller one, so roughly 4% of her pixels (fine brush grain and ink breaks) changed texture whenever she started or stopped walking. This was already true in FS-3b-2.
   - **Clipping:** the hood curl already touched the canvas top, and in the run it would have been cut off.

   The fix: every sheet is painted on one canvas with headroom, so the texture is identical across all states and nothing clips. The design, pose and colours are unchanged. Only the brush grain differs, by noise, from the accepted images; the FS-3b-1/2 review images stay as they were.
2. **Blink frames for every idle frame:** 24 per view instead of 2. With only 2, blinks could start only on idle frame 0, which made them rhythmic (multiples of 2.4 s) and broke the 6 s maximum.
3. **The settle has 4 entry poses** (from ¼-cycle walk phases) instead of 1, so stopping at any point in the stride doesn't jump. That's 24 frames per view instead of 6.
4. **Stopping from a run** settles from the nearest walk pose. The run pose at that moment differs a little (more lean, a longer stride), but she normally passes through walking speed while braking, so this is rare. Watch `stop_run_e` and `stop_run_nw`.
5. **The hover test was corrected** after a first run. The first version swung the speed across both thresholds, so both versions switched 7–10 times and it tested nothing.

## Next

You review the motion. FS-3 is then complete, and FS-4 (depth sorting and props) is next, planned in full first.
