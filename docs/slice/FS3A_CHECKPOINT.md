# FS-3a Checkpoint: animation method test + SE design key

**Status:** Reviewed 2026-12-08. **Owner chose A (rendered frames) for D-034.** The SE design question (turned front vs fully drawn views) is still open.
**Bucket plan:** `FOREST_SLICE_PLAN.md` § FS-3a.

**Run it:** `godot --path game`, then walk toward the camera (S / Down / left stick down).
- **F9** switches the walk: **A** rendered frames → **B** cut-out → **off** (the FS-2 placeholder with step-bob).
- F3 shows which method is on.
- The test cycle is the front view only, so judge it walking **toward the camera**. Walking away plays it backwards. Sideways movement isn't handled yet: that comes with the other views in FS-3b.

## Images and recordings (`docs/slice/fs3a/`)

| File | What |
|---|---|
| `fs3a_a_south.gif`, `fs3a_b_south.gif` | each method walking toward the camera in the clearing, 2× zoom (reduced colours) |
| `movie/fs3a_route.avi` | full quality, 1600×900 at 60 fps: an A pass, then a B pass, labelled. Git-ignored. |
| `fs3a_compare_frames.png` | in the clearing, lit: A (top) vs B (bottom), 8 moments 1/8 cycle apart |
| `fs3a_a_frames.png` | Method A: the 8 painted frames at 1× (×3) |
| `fs3a_b_parts.png` | Method B: the 16 cut-out parts at 1× (×3) |
| `fs3a_a_full.png`, `fs3a_b_full.png` | full 1080p frames while walking |
| `fs3a_se_key.png` | **SE design key**: front vs 3/4 at large size and at 1× (×3) |

## Acceptance criteria

| # | Criterion | Result |
|---|---|---|
| 1 | Rest pose reproduces the approved sprite | **Pass, exactly.** The posable painter at rest is identical to the approved forager: zero difference in colour, alpha, normals and emission. Checked again after each rig change. The B cut-out reassembled at rest differs by 0.0034 (limit 0.005): its extra outlines and lost shadows, see below. |
| 2 | Clean loops, no foot sliding (planted boot ≤ 2 px) | **B passes, A doesn't.** Both loop cleanly, and the cycle is driven by distance walked, so it never runs out of step with her speed. **B:** 0 px drift. **A:** 3.4 px average, 3.7 px max. Explanation below. |
| 3 | Face A and proportions unchanged, readable at 1× | **Pass.** The body painter is the approved one, face A included, so nothing is redrawn. See the frame sheets at 1×. |
| 4 | Walking performance ≥ 100 avg / ≥ 75 1% low | **Pass for both.** Table below. |
| 5 | Deliverables for the D-034 choice and the SE review | Here, plus my recommendation at the end. |

**Why A drifts 3.4 px:**
- A frame holds still while she keeps moving, then the next frame catches up.
- At walking speed, a frame changes every 7.5 px walked along the ground. That is 3.75 px down the screen, so the planted boot creeps about 3.5 px and then snaps back.
- At the moments a frame changes, the drift is 0.
- **It comes from the frame count, not the poses:**

  | Frames per cycle | Drift |
  |---|---|
  | 8 | 3.75 px |
  | 12 | 2.5 px |
  | 16 | 1.9 px (passes) |

- B poses her continuously every rendered frame, so it has no drift.

## Performance: dev laptop, plugged in, 1080p exclusive fullscreen, vsync off, 60 s walking the test route

| Run | Avg FPS | 1% low | Worst frame | Draw calls | GPU |
|---|---|---|---|---|---|
| Same route, walk **off** (baseline) | 165.9 | 124.1 | 12.4 ms | 244 | 5.66 ms |
| **A** rendered frames | **166.7** | **125.4** | 10.6 ms | 244 | 5.63 ms |
| **B** cut-out | **165.8** | **119.3** | 23.3 ms | 257 | 5.68 ms |
| A, stress ×2 | 114.6 | 87.2 | 14.5 ms | 378 | 8.30 ms |
| B, stress ×2 | 114.3 | 86.6 | 34.9 ms | 392 | 8.32 ms |

- Neither method has a measurable frame-rate cost. This route crosses denser foliage than FS-2's, which is why its 1% low (124) sits below FS-2's (144) even with the walk off.
- **B adds 14 draw calls**, one per part.
- **B has one 23–35 ms frame per run:** almost certainly its separate shader compiling the first time the cut-out appears. It would need pre-warming.
- **Texture memory:** both test sets together add 3.5 MB (157.5 vs 154 MB).

## The two methods side by side

| | **A: rendered frames** | **B: cut-out** |
|---|---|---|
| Look at 1× | Every frame is a complete painting: one outer outline, parts cast soft shadows on each other, the same finish as VF-A | Each part is painted alone, so each has its own outline (extra internal lines) and parts don't shade each other (e.g. under the scarf). Close, but a little "assembled". |
| Hood tip and bell | Swing and curl (Art Bible §7: the tip carries personality) | **Rigid.** The tip is part of the hood shape; moving it would need mesh deformation (Polygon2D + bones), which wasn't built for this test |
| Texture while moving | Parts that only move (head, basket, boots, apron) keep their texture exactly. Bent or rotated parts (stockings, arms, hem, scarf tails, staff) get freshly painted brush texture each frame: a faint shimmer at 3×, barely visible at 1× | Texture fixed to each part; stockings and arms stretch it slightly when scaled |
| Motion | Steps at the frame rate (8 per cycle here, about 27 fps at walk speed); 3.5 px boot creep within a frame (see criterion 2) | Smooth at any frame rate; 0 px drift |
| Lighting | Normal and emission maps per frame, the same shader as everything else | Its own shader variant that turns normals with each part (written for this test) |
| Video memory, full FS-3b set | About 0.25 MB per frame. 5 views × about 26 frames (idle, walk, run, blink) ≈ **33 MB**, or ≈ 45 MB with 16-frame walks | About **2 MB** (16 parts × 5 views) |
| Adding an animation | Write the poses in Python and re-render: about 2.6 s per frame, minutes per animation | Write the poses in GDScript; live, no re-render |
| Making each new view (SE, E, NE, N) | A posable painter per view: the big cost, **the same for both methods** | The same painter work, then split into parts |

## SE design key (`fs3a_se_key.png`), for your design review

Built by **turning the approved front painting**, not drawn fresh:
- the face turns on a sphere inside the hood, so the far eye narrows
- the apron, belt and scarf slide toward the facing side and narrow
- the basket drops behind her
- the near boot is flipped so both toes point the way she faces

**At 1× it reads as a 3/4 turn and stays on-model.** At large size its limits show:
- the near rim of the hood gets heavy
- the body outline barely turns
- no side of the boots or cloak is visible
- the staff arm is unchanged

A production SE view would need a re-structured drawing, still made with Paintkit and on-model: boots in 3/4, the cloak edge, the basket strap.

**Question for you:** is this turned-front approach good enough for the diagonal views (cheap), or should FS-3b draw each view properly (more work, better)?

## Complete

1. **`tools/art/paintkit/forager_rig.py`**, the posable painter:
   - It re-runs the approved `forager_front` source with per-part transforms (17 parts).
   - Parts are moved and bent rather than rotated wherever possible, so brush texture stays put.
   - It adds a head-yaw warp for 3/4 views and per-part view offsets.
2. **`forager_walk.py`**, the walk cycle:
   - ground-locked boot curve (step 30 px along the ground, 56% contact, lift)
   - bob, arm swing, staff, lantern pendulum, hem, scarf, basket and head lag, hood tip and curl
3. **`export_forager_anim.py`**:
   - Method A: sheet with colour, normal, emission and bloom, plus JSON
   - Method B: 16 parts, plus JSON with pivots
4. **Godot:**
   - `scripts/forest/forager_anim.gd`: both methods, F9 switch, distance-driven phase, the walk ported to GDScript for B, foot-slide probe
   - `shaders/forest/fs_part.gdshader`: the cut-out lighting variant
   - the player's step-bob is off while a cycle plays
5. **`scripts/forest/fs3_capture.gd`:** test route, foot-slide measurement, close frames, benchmarks, `--fs3-route` movie with labels.
6. **`forager_se.py`:** the SE design key.

## Deviations (please review)

1. **The animation canvas is 34 units taller** than the static sprite's, to make room for the forward boot. Paintkit's paper grain and outline breaks are generated over the whole canvas, so they fall differently on the taller canvas: mean colour difference 0.002, invisible at 1×. The rest pose on the standard canvas is still exactly the approved sprite.
2. **Method B is posed by code, not an AnimationPlayer.** The plan said bones + AnimationPlayer. It poses the same parts with the same walk function as A, in GDScript, which made the comparison exact. An AnimationPlayer version wouldn't change the look.
3. **Step length 30 px** (ground) at the FS-2 walk speed (205 px/s) gives a quick cadence of about 3.4 steps per second. That suits her short legs. If the walk speed is tuned later (F6), the cadence follows automatically.
4. **No MP4:** ffmpeg is still not installed. GIFs plus the full-quality AVI instead.

## Incomplete or known issues

- **The 1×-to-close boil judgement needs your eye.** Watch the stockings and hem in `fs3a_a_south.gif` (2×) and in the game.
- **Idle:** stopping pops straight to the static sprite. Idle, blinks and the walk-to-idle settle are FS-3b.
- **The test route crosses a bramble**, which draws in front of her for a moment: occlusion is FS-4.
- **Battery** still not measured.

## Recommendation for D-034

**A: rendered frames**, with a **16-frame walk** (meets the 2 px slide limit) and 8–12 frames for idle and run. The reasons:
- It keeps the approved painted look whole: one outline, inter-part shadows.
- The hood tip and bell move, which the Art Bible makes part of her personality.
- It costs nothing in frame rate, and about 45 MB is well inside the 400 MB budget.

B's advantages are real, but they don't outweigh losing the tip and the single painted surface:
- smoother motion
- tiny memory
- live editing

If you prefer B's smoothness, the tip would need mesh deformation, which is the larger build.

**Then FS-3b,** planned in full for your approval: the remaining views (with your answer on how to draw them), idle and blink, walk, run, 8-way switching.
