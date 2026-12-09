# Forest Slice Plan — validating the approved look through gameplay (D-033)

**Status:** FS-1 complete (accepted 2026-12-08, `FS1_CHECKPOINT.md`). FS-2 complete (accepted 2026-12-08, `FS2_CHECKPOINT.md`). FS-3a done (`FS3A_CHECKPOINT.md`): **D-034 = A, rendered frames** (owner, 2026-12-08). **FS-3b-1 (view design keys) accepted 2026-12-08** (SE redrawn; W/SW/NW mirrored, D-037). **FS-3b-2 (walk in all 8 directions) accepted 2026-12-08. FS-3b-3 (idle, run, stopping, secondary motion) accepted 2026-12-08. FS-3 complete. FS-4 (depth sorting & occlusion) accepted 2026-12-08. From FS-4 on, the owner approves each bucket's whole plan once; its parts are built without separate approvals and it stops at the checkpoint.** FS-3…FS-8 proposed. Every later bucket is planned again in full (objective, dependencies, exact scope, acceptance, risks) and approved before it starts.

**References:**
- VF-A `docs/art/approved/VF-A_forager_character.png`
- VF-B `docs/art/approved/VF-B_forest_environment.png`
- Conventions: `docs/ART_BIBLE.md` v3
- Pipeline and budget: `docs/TECHNICAL_ARCHITECTURE.md` v2

**Rules for every bucket:**
- No art-style reinterpretation.
- Refinements stay inside the allowed list (D-032).
- Performance is measured every bucket, and visual compromises are proposed only with a measured bottleneck.

**Each bucket ends with a checkpoint containing:**
- screenshots or a recording
- performance results
- complete / incomplete
- deviations
- a recommendation for the next bucket

Then I stop and wait for review.

## Sequence and dependency order

```
FS-1 static clearing in Godot ──► FS-2 movement + camera ──► FS-3 directional animation ──► FS-4 depth sorting + occlusion
        │                                                                                     │
        └──────────────────────────────────────► FS-6 environment animation + lighting        ├──► FS-5 ingredients + gathering
                                                                                              └──► FS-7 snoutroot
                                                            all ──► FS-8 performance validation + slice capture
```

**Why this order:**
1. **FS-1 comes first** because everything else depends on proving that the approved still survives the move into a real-time engine. This means exporting separate sprites, lighting them in Godot, keeping 60 FPS and holding the lantern's dominance. If that fails, every later bucket would be built on the wrong foundation.
2. **Movement and camera (FS-2)** come before animation, so animation timing is tuned to the real speed and camera distance.
3. **Animation (FS-3)** comes before occlusion, because the fade and silhouette depend on the real sprite bounds of each direction.
4. **Sorting and occlusion (FS-4)** come before ingredients and creatures, because both add moving and standing sprites that must sort correctly.
5. **Environmental animation (FS-6)** only needs FS-1, but is scheduled after FS-5 so the lighting is tuned once with interactive glow present (the separation between decoration and interactive objects).
6. **FS-8** is the final validation of the whole slice. Performance is also measured in every bucket, not only at the end.

---

## FS-1 — Static clearing in Godot (complete, accepted 2026-12-08 — see FS1_CHECKPOINT.md)

**Objective:** Rebuild the VF-B clearing as a live Godot scene, with lighting done in the engine (not baked), from assets exported by Paintkit. Show it matches VF-B, and set the real performance baseline on the dev laptop.

**Dependencies:**
- D-032 (approved references)
- the existing Godot project and benchmark recorder (B1)
- `forest_still2.py` placements and designs

No new tools are needed.

### What will be implemented

**1. Paintkit → Godot exporter** (`tools/art/paintkit/export_forest.py`): one command regenerates everything. It reuses `forest_still2`'s placements, seeds and designs, and writes to `game/assets/forest/`:
- **Ground plate:**
  - Painted with the same recipe as VF-B, but **larger than one screen**: about 1.6× in each direction, so the camera can move in FS-2.
  - Unlit colour plus a normal map derived from height.
  - Split into 1024 px chunks with a 2 px overlap, so there are no seams.
  - Ground decals (packed soil, moss cushions, tracks) are baked into the plate.
- **Every prop and plant** in VF-B as its own sprite: colour, `_n` and `_e` (emission, where it glows), with the origin at its foot point.
  - Props: trees, stump, willow, mushroom-tree, shrine, rocks, ferns, bushes, glowcaps (static), log.
  - The extra plate area is dressed with the same props and **new seeds** (no new designs).
- **Atmosphere sprites:** mist banks, moon dapples, moon shafts, and the dark canopy/fern foreground frame.
- **Forager:** one static sprite (VF-A body, face A neutral) plus the static snoutroot. These are placeholders for this bucket.
- **`clearing_01.json`:** world positions (x, z), foot points, the scale per asset, and the light list (positions, colours, radii, energies), taken from `forest_still2`.

**2. Godot scene** `scenes/forest/clearing_01.tscn` with `scripts/forest/clearing_builder.gd`, which builds the clearing from the JSON so a re-export updates the scene:
- A y-sorted world node; ground chunks below it; atmosphere layers above it.
- Lighting:
  - `CanvasModulate` ambient
  - a `DirectionalLight2D` moon using the normal maps (moon rim)
  - a lantern `PointLight2D` at the forager's lantern
  - landmark and glowcap `PointLight2D`s
  - an additive emission layer with a cheap glow
  - the existing soft fog shader
- **Static frame:** the camera framed like VF-B. A debug-only pan (arrow keys) is included to inspect the larger plate. Player movement is not part of this bucket.
- **Debug overlay (F3):** FPS, frame ms, draw calls, texture memory, number of lights.
- **Compare key (F4):** switches between the live scene and VF-B at the same framing.
- The main scene becomes the clearing. The VX-1 launcher stays reachable as an archive.

**3. Measurements** (recorded in `game/benchmarks/fs1_*.json` and in the checkpoint doc):
- **Performance:**
  - A 60 s capture with vsync off at 1080p (plugged in, and also on battery): average FPS, 1% low, worst frame, draw calls, texture memory, and the profiler's top costs.
  - A **2× stress run** (twice the lights, particles and mist) to show the headroom.
- **Look:** a side-by-side and a greyscale comparison against VF-B, plus the VF-B value statistics (mean and p90 outside the lantern pool, pool/outside ratio).

**4. Decisions recorded:**
- T-1 (ground plate)
- T-3 (Godot lights, provisional)
- T-4 (glow method)
- T-5 (texture compression)

### Acceptance criteria

1. The clearing renders in Godot from exported assets, with no ground seams, no "X" or tiling artefacts, and no missing or detached props.
2. **Look matches VF-B:** same composition and atmosphere (the owner judges this from the side-by-side). Measured:
   - mean brightness outside the pool within ±15% of VF-B's 0.146
   - **lantern pool/outside ratio ≥ 2.3**
   - landmarks, glowcaps, forager and snoutroot pass the greyscale separation check
3. All standing objects sort correctly at their foot points in the static view; a list of overlapping pairs is checked.
4. **Performance:** uncapped average **≥ 100 FPS** and **1% low ≥ 75 FPS** at 1080p on the dev laptop (plugged in). If this is missed, I report the profiled bottleneck and options; I don't make silent quality cuts.
5. The exporter is reproducible: one command regenerates all FS-1 assets.

### Not in FS-1

Movement, animation, interaction, creature behaviour, and environmental motion (everything is static except an optional lantern flicker).

### Risks

| Risk | Kind | Mitigation |
|---|---|---|
| Godot 2D light falloff and blending differ from my offline compositor, so the look drifts from VF-B | Visual | Custom light gradient textures, tuned ambient, compare key and value statistics. Fallback T-3: bake the static landmark light into the plate and keep only the lantern, glowcaps and moon dynamic |
| Each 2D light redraws every lit sprite it touches in the Compatibility renderer; many large sprites mean many passes | Perf | Light cull masks, light ranges kept tight, measured per light |
| Overdraw from large translucent mist and frame sprites | Perf | Trim transparent borders, half-resolution mist, measured |
| Normal maps from painted 2D look plastic or flat | Visual | Low normal strength; the moon rim mostly comes from the painted rim colour |
| Texture memory for a 1.6× plate plus about 60 sprites | Perf | Chunking; compression tested per asset class (T-5) |
| The extra plate area is new painting outside VF-B | Visual | Same recipe and designs, new seeds only; shown separately for review |
| The exporter runs slowly (VF-B took about 9.5 min) | Workflow | Cache assets per seed; only changed assets re-render |

**Checkpoint deliverables:**
- Godot vs VF-B side-by-side (colour and greyscale)
- a panned view of the extended plate
- debug overlay screenshots
- performance JSON and summary
- complete / incomplete, deviations, and the recommendation for FS-2

---

## FS-2 — Player movement & camera (COMPLETE — accepted, see FS2_CHECKPOINT.md)

**Objective:** Let the forager walk and run around the FS-1 clearing with a weighted, natural feel. The camera keeps VF-B's diorama framing, follows smoothly with no jitter, and the lantern's light travels with her. Every visual system from FS-1 stays exactly as accepted.

**Dependencies:**
- FS-1 (clearing, lighting, lantern light already attached to the forager)
- `InputSetup`

No new art and no new tools are needed.

### What will be implemented

**1. Player** (`scenes/forest/player.tscn`, `scripts/forest/player.gd`):
- A `CharacterBody2D` whose origin is the forager's foot point. It holds the existing forager sprite and its contact shadow, which now move together.
- **Screen-relative 8-direction input**, Hades-style: up means up the screen.
  - The input is converted to the ground plane and back, so ground speed is the same in every direction. Vertical screen speed is the horizontal speed × a *vertical factor*: 0.5 is "true" dimetric, and it's tunable up to about 0.7 if 0.5 feels sluggish.
  - Gamepad: left stick to move, right trigger or B to run.
- **Weighted motion:**
  - Starting values: walk about 2.2 m/s (≈ 205 px/s) and run about 4.0 m/s (≈ 375 px/s).
  - Acceleration over about 0.12 s and deceleration over about 0.15 s, with a short turn-around slowdown.
  - All values live in a tuning resource (`data/player_tuning.tres`).
- **Facing:** the sprite mirrors when moving left or right. The lantern light's offset mirrors with it, so the light stays at her lantern hand.
- **Placeholder only:** until FS-3 there are no directional views and no walk cycle. I'll add a small step-bob (about 2 px, toggleable) so speed and timing can be judged. FS-3 removes it.

**2. Collision** (exporter + builder):
- The exporter writes a ground **footprint** for each blocking prop into `clearing_01.json`. It's an ellipse auto-derived from the sprite's alpha width at its foot line (2:1, dimetric), with per-asset overrides:
  - trunks, rocks, stump, shrine and the mushroom-tree each get an ellipse
  - the log gets a capsule polygon along its length
- Plants, ferns, moss and glowcaps don't block. Ingredients get interaction in FS-5.
- The **walkable area** is an ellipse-like polygon just inside VF-B's undergrowth ring, which forms the clearing's wall. Exits come later (B10).
- **F7** draws the colliders and the walkable boundary for checking.

**3. Camera** (`scripts/forest/follow_camera.gd`):
- A critically damped follow (no overshoot) with velocity look-ahead: about 70 px horizontally and 35 px vertically, eased in and out.
- Default framing puts her feet at VF-B's screen position (960, 600), so standing still reproduces VF-B's composition.
- Limits are the plate edges. The camera may reach the canopy at the top (crowns accepted, D-036).
- **No jitter:** Godot's 2D physics interpolation is turned on, so the 60 Hz physics movement renders smoothly at any frame rate. The camera updates after the player each frame.
- The FS-1 debug pan moves to **F8** (free camera). The arrow keys and WASD now move the forager.

**4. Tuning panel (F6):** live sliders for speeds, acceleration, vertical factor, look-ahead and camera smoothing, so you can tune the feel while playing. Saving the panel writes `player_tuning.tres`.

**5. Capture** (`fs2_capture`, extending the FS-1 tool):
- A scripted walk/run route around the clearing: past the shrine, along the path, around the willow, and back.
- It's recorded with `--write-movie` and turned into an MP4 with ffmpeg.
- 60 s benchmarks: normal and stress, while walking.
- Screenshots at key spots.

### Acceptance criteria

1. **Movement** in all 8 directions feels weighted and responsive. You judge this by playing; the F6 panel lets us tune it together.
2. **No visible jitter or stutter** of the forager, the world or the light, in the recording and when you play at 60 Hz with vsync.
3. **Collision:** she can't walk through trunks, rocks, the stump, the shrine, the mushroom-tree or the log, or leave the clearing. No snagging on the scripted route.
4. **Lantern:** the pool stays centred on her lantern hand in both facings, and the pool/outside ratio stays ≥ 2.3 at three sample spots along the route.
5. **Framing:** standing at the start position reproduces VF-B's framing (the F4 compare still lines up).
6. **Performance while walking:** uncapped average ≥ 100 FPS and 1% low ≥ 75 FPS (normal and stress), with no recurring hitches.

### Not in FS-2

- Directional sprites and the walk cycle (FS-3)
- Occlusion fading: she can currently disappear behind a trunk; that's fixed in FS-4
- Interaction (FS-5)
- Environmental animation and lantern dimming (FS-6)
- Snoutroot behaviour (FS-7)

### Risks

| Risk | Kind | Mitigation |
|---|---|---|
| Camera/sprite jitter (physics 60 Hz vs 150+ FPS rendering, linear filtering) | Visual | Physics interpolation, camera ordered after the player, recording checked frame by frame |
| A single front-facing sprite sliding around looks odd | Visual (expected) | Labelled placeholder until FS-3; the step-bob helps judge speed |
| Auto-derived footprints are too big or too small (wide roots, leaning willow) | Gameplay | Per-asset overrides, F7 debug view, scripted route test |
| 0.5 vertical factor feels sluggish up and down | Feel | Tunable live (0.5–0.7) |
| The forager vanishes behind trunks until FS-4 | Visual | Accepted for one bucket; noted in the checkpoint |
| Exclusive-fullscreen vsync differs from windowed | Perf | Measure both |

**Checkpoint deliverables:**
- an MP4 of the scripted route, plus screenshots
- the F7 collider view
- performance JSON
- the tuned values
- complete / incomplete, deviations, and the recommendation for FS-3

## FS-3 — Directional views + idle/walk/run animation (decides D-034)

FS-3 has two parts, each approved on its own:
- **FS-3a**, a method test. It ends with your D-034 choice and your review of a 3/4 design.
- **FS-3b**, production with the chosen method. It is planned in full only after D-034 is decided.

### What I found while planning

The Paintkit forager is **not a rig**. It's a single hand-coded front painting (`designs2.forager_front`): parts at fixed coordinates, plus the face-A head painter. The "directions" in `face.py` are the three face designs (A/B/C), not camera views.

Two things follow:
- **"Frames rendered from the Paintkit rig"** first needs the painter rebuilt so that it takes a pose: limb angles, body bob and lean, hood tip, lantern and basket.
- **Every non-front view is a new drawing** (SE, E, NE, N). Each has to stay on-model with VF-A, so you approve each one as a design before it is animated.

Other facts:
- One frame takes about 6 s to paint.
- The in-game sprite is 118×142 px.
- Colour, normal and emission come to about 0.2 MB per frame in video memory. The full set (5 views × about 40 frames) would be about 40 MB, well inside the 400 MB budget.

## FS-3a — Animation method test + 3/4 design key (APPROVED — built, see FS3A_CHECKPOINT.md)

**Objective:** Decide D-034 on evidence by building the same front (S) walk cycle both ways, in the real clearing. Also show one 3/4 (SE) standing pose, so you can judge how she reads off the front view before any production.

**Dependencies:**
- FS-2 (real speeds and camera)
- the approved forager sprite (FS-A04)
- Paintkit

No new tools.

### What will be implemented

**1. A posable forager painter** (`tools/art/paintkit/forager_rig.py`):
- `forager_front` is split into named parts in paint order: basket, back arm, back leg, body/cloak, scarf, front leg, front arm and lantern pole, head and hood, hood tip and bell.
- Each part takes pose values:
  - legs: hip, knee and foot angles, built as tubes from hip to boot
  - arms: swing
  - body: bob, lean and squash
  - hood tip and bell: angle
  - lantern pole: sway
  - basket: bounce
- **Rest pose = the approved sprite.** The neutral pose must reproduce `char_forager_neutral_s` (checked by pixel difference) before anything moves.
- Painterly texture (grain, strokes) is placed in each part's own coordinates where possible, so texture moves with the limb instead of swimming over it.

**2. Method A: rendered frames.**
- An S-view walk cycle of 8 frames at 12 fps, painted pose by pose with colour, normal and emission.
- Exported as a sheet plus JSON (frames, pivot = foot, fps), named per Art Bible §12: `char_forager_walk_s.png`.
- In Godot each frame is a CanvasTexture with its own normal and emission map, so the shader lighting (D-035) still wraps her.
- The stride is computed from the walk speed so the planted foot doesn't slide.

**3. Method B: Godot cut-out.**
- The same S view, painted once as separate part layers (the same parts and pose values as above, each with colour, normal and emission).
- Assembled in Godot as a bone hierarchy and animated with an AnimationPlayer for the same walk.
- Secondary motion (hood tip, bell, lantern, basket) is driven procedurally.

**4. Comparison in the clearing:**
- F9 switches between A and B while walking.
- The scripted route is recorded once for each method.
- Measured for each:
  - look: texture swimming, joint seams, how painterly it stays at 1×
  - video memory, extrapolated to the full FS-3b set
  - frame time while walking (must keep ≥ 100 avg / ≥ 75 1% low)
  - effort to make the full set: 5 views × idle, walk, run, blink
  - how easily new animations can be added later (harvest, startled)
- The test is the S view only. The placeholder step-bob stays off while a cycle plays.

**5. SE design key (still, not animated):**
- One 3/4 SE standing pose painted in Paintkit, presented beside VF-A for design review: the hood shape in 3/4, the face A features turned, the lantern hand, the basket.
- No other views are painted in FS-3a.

### Acceptance criteria

1. **Rest pose:** the posable painter reproduces the approved forager sprite: visually identical, mean absolute difference ≤ 0.005.
2. **Both cycles loop cleanly**, with **no foot sliding.** Each planted foot drifts ≤ 2 px against the ground during contact, measured.
3. **Face A and the proportions are unchanged** and readable at gameplay scale in both methods.
4. **Performance while walking** stays ≥ 100 FPS average / ≥ 75 FPS 1% low (normal and stress).
5. **Deliverables:**
   - side-by-side recording and frame sheets
   - memory and performance figures and effort estimates
   - my recommendation, so **you choose D-034**
   - the SE still, for **your design approval**

### Not in FS-3a

- Other directions (SE, E, NE, N animated), mirroring to 8, and direction switching
- Idle, blink and run (FS-3b)
- Harvest and startled (FS-5 / FS-7)
- Occlusion (FS-4)

### Risks

| Risk | Kind | Mitigation |
|---|---|---|
| Rendered frames "boil" (texture swims from frame to frame) | Visual | Part-local texture; fixed seeds per part. If boiling remains, it's shown honestly in the comparison: a little can read as hand-drawn, a lot can't. |
| Cut-out looks like a puppet; seams at knees and elbows | Visual | Overlapping painted joints, bends hidden under the cloak and boots, judged at 1× in the recording |
| Refactoring the painter changes the approved look | Art | Rest-pose pixel check (criterion 1) before any animation |
| The SE view drifts off-model | Art | Design key reviewed by you before any SE animation; no production until approved |
| The S-only test looks odd when she walks sideways | Visual (expected) | The test route favours up/down; directions come in FS-3b |

**Checkpoint deliverables:** recordings for A and B, frame sheets, measured figures, effort estimate for FS-3b, the SE design still, and my D-034 recommendation.

## FS-3b — Directional production (D-034 = A, rendered frames)

FS-3b has two parts, each approved on its own:
- **FS-3b-1: view designs.** Standing stills for every view, which you approve as designs.
- **FS-3b-2: animation.** Idle, walk and run in every view, and 8-way switching in game. Planned in full only after the designs are approved.

Every non-front view is a new drawing, so the designs are approved before any frames are made from them.

## FS-3b-1 — View design keys (COMPLETE — accepted as is 2026-12-08, `FS3B1_CHECKPOINT.md`)

**Objective:** On-model standing designs of the forager in the 4 views beyond the front (SE, E, NE, N), approved by you before animation. Each one reuses the approved parts, palette, materials and face A, so the views stay one character.

**Dependencies:**
- the posable painter (`forager_rig.py`), face A rig (`face.py`), approved palette
- the back-of-hood painter that already exists (`face.head_back_canvas`)

No new tools.

### What will be implemented

**1. One painter per view, inside the rig** (`tools/art/paintkit/forager_views.py`):
- Each view uses the same part names and pose fields as the front, so the walk, idle and run poses port across views in FS-3b-2.
- Each view's rest pose is fixed by its approved still, and later frames must reproduce it, the same rule as the front.

| View | How it's made |
|---|---|
| **S** (front) | done: the approved sprite |
| **SE** (3/4 front) | **your choice, see below**: (a) the turned front shown in FS-3a, or (b) re-structured: boots and cloak edge in 3/4, basket strap over the near shoulder, staff arm forward |
| **E** (profile, facing right) | New drawing: hood in profile with the tip trailing back; face A in profile (lit button nose, one almond eye with its heavy lid, the brow, the gap-tooth mouth corner, freckles); cloak bell from the side; basket on her back; staff and lantern ahead of her |
| **NE** (3/4 back) | Built from the N view turned toward the right, like the SE turned front; a cheek and nose tip just visible past the hood |
| **N** (back) | The full back: the existing back-of-hood painter (seam, cross-stitches, patch, bell), the basket centred on her back, cloak back with the grimy hem, boot heels, staff and lantern to the side |

**2. Mirroring for the other 3 directions** (W, SW, NW are mirrors of E, SE, NE):
- Mirroring swaps what's asymmetric: the lantern hand, the scarf tail side, the striped and green stockings, the hood patch.
- **Recommended:** accept the mirror for everything except the lantern light, whose position is set per direction so it always matches the painted lantern. Most players never notice the swap.
- The alternative is to paint W, SW and NW separately. That doubles the drawing work and the frame memory.

**3. Review sheets:**
- a turnaround: all 8 directions side by side at large size and at 1×, on the same foot line and height
- each view placed in the clearing, lit by the game's shaders, so you judge it in place

### Acceptance criteria

1. **On-model:** the same proportions, height and foot point as VF-A in every view. The palette, materials and outline weight match the approved sprite.
2. **Face A is readable** in the views where the face shows (SE, E, and a glimpse in NE), at 1×: the brow, lid-shaped eye, button nose and asymmetric mouth. Not anime.
3. **Silhouette reads at 1×:** the hood tip, bell, staff, lantern and basket identify her from every side.
4. **The turnaround lines up:** same height, same ground line, consistent lantern height. The lantern position is recorded per view for the light.
5. **You approve each view**, and choose SE (a) or (b) and the mirroring rule.

### Not in FS-3b-1

- Animation of the new views, 8-way switching in game (FS-3b-2)
- Expressions in the new views (FS-5)

### Risks

| Risk | Kind | Mitigation |
|---|---|---|
| The profile face drifts from face A: the biggest single drawing risk | Art | Build it from face A's own measurements (eye, brow, nose and mouth shapes); compare at 1× beside the front; you approve before anything animates |
| The hood shape from the side and back stops reading as "her" | Art | The hood tip curve and bell are kept, so they lead the silhouette in every view |
| Mirrored views swap visible asymmetries | Visual | Accept by default, lantern light corrected per direction; your call |
| Drawing each view in code takes long | Schedule | Shared parts and materials; the N view starts from the existing back-of-hood painter |

**Checkpoint deliverables:**
- the turnaround sheet at large size and at 1×
- each view in the clearing
- my notes on each view's open points

## FS-3b-2 — Walk in every direction (COMPLETE — accepted 2026-12-08, `FS3B2_CHECKPOINT.md`)

I propose splitting the old FS-3b-2 outline in two, like FS-3a and FS-3b-1:
- **FS-3b-2 (this bucket):** she walks in all 8 directions in game.
- **FS-3b-3 (next):** idle, run and secondary motion.

The walk and the direction switching carry the most risk, so you judge them before idle and run are built on top.

**Objective:** In game she faces and walks in all 8 directions with the approved views, ground-locked, switching direction cleanly, with the lantern light following the painted lantern.

**Dependencies:**
- the accepted view designs (FS-3b-1, D-037)
- D-034 = A (rendered frames, 16 per walk cycle)
- the FS-3a walk curve (`forager_walk.py`) and ForagerAnim

No new tools. ffmpeg is still not installed, so review clips stay GIF + AVI.

### What will be implemented

**1. Make the new views posable** (`forager_views.py`):
- Each view painter gets the same `part(name)` calls the front painter has, so the walk pose moves the boots, legs, cloak hem, arms, staff, lantern, hood tip and basket.
- Gate: each view's rest pose must stay **pixel-identical** to the accepted still. Checked automatically, as for the front in FS-3a.

**2. One walk cycle per painted view: S, SE, E, NE, N, 16 frames each.**
- The same distance-driven phase and ground-locked boot curve as the front. The boot's step runs along the facing direction:

  | View | Boot travels |
  |---|---|
  | S / N | Up and down the screen (in depth) |
  | E | Sideways |
  | SE / NE | Both, in the 2:1 ground ratio |

- In the profile the far leg passes behind the near leg and the cloak hem swings front-to-back. That is the one new piece of drawing.
- Exporter: `export_forager_views.py --walk` writes one sheet set per view to `anim/walk/`: colour, normal, emission, glow + JSON.
  - Estimated export: 80 frames at ~2.7 s each, about 4 min.
  - The S sheet replaces the FS-3a test sheet.

**3. 8-way facing in game** (`forager_anim.gd`):
- The direction comes from the movement on the ground, with 45° sectors.
- **Hysteresis:** she changes direction only once the movement is about 10° past a sector edge. Moving along a diagonal won't make her flicker.
- When she stops, she keeps facing the last direction and shows that view's accepted still. Proper idle comes in FS-3b-3.
- W / SW / NW use the E / SE / NE sheets with `scale.x = -1`.
- Walk phase carries over through a direction change, so the feet don't jump.

**4. Lantern light per direction:**
- The lantern point light moves to the painted lantern of the current direction (offsets already in `views.json`).
- On a direction change it slides there over about 0.1 s instead of jumping.

**5. Clean-up from FS-3a:**
- Remove the FS-2 step-bob; the frames carry the motion.
- **Retire method B** (D-034 chose A): delete the cut-out code path, `fs_part.gdshader`, the `cutout/` assets and the F9 toggle. They stay in git history.
- Keep the FS-3a capture, pointed at method A only.

**6. Checking tools** (`fs3b_capture.gd`, extended):
- **Route:** a loop through all 8 directions plus a long diagonal.
- **Foot-slide probe in every direction:** the planted boot against the ground.
- **Flicker count:** direction changes per second on the diagonal.
- **Benchmarks:** normal and stress, compared with FS-3a.
- **Reports:** texture memory (VRAM) for the walk sheets.
- **Clips:** a GIF per direction, and the AVI of the route.

### Acceptance criteria

1. **Ground-locked:** planted-boot slide ≤ 2 px in every direction (FS-3a front: 3.4 px at 8 frames; 16 frames should give ≈ 1.9 px).
2. **Direction changes read clearly and don't flicker:** on the diagonal leg, at most one change, and no back-and-forth.
3. **On-model in motion:**
   - each walk's rest frame matches the accepted still exactly
   - no frame breaks the silhouette, face or proportions
   - the profile walk reads as the same character
4. **Lantern light matches the painted lantern** in every direction, with no visible jump when she turns.
5. **Performance:** no measurable drop from FS-3a: average and 1%-low FPS within noise, normal and stress. Walk sheets ≤ 35 MB of texture memory; I'll report the measured figure.
6. **You approve the motion.**

### Not in FS-3b-2

- **FS-3b-3:** idle with breathing and blinks, run, the hood tip / bell / lantern / basket secondary motion, walk–run blending, settling into idle.
- **FS-5:** expressions.

### Risks

| Risk | Kind | Mitigation |
|---|---|---|
| Profile walk: legs crossing under the cloak is the hardest new drawing | Art | Same boot curve, near and far legs on separate layers; you judge it in the GIFs |
| Mirrored diagonals swap the lantern hand mid-turn (e.g. SE→SW) | Visual | Accepted in D-037; the light follows the lantern so it stays consistent |
| Posing the new views changes their rest pixels | Technical | Automatic pixel-identity gate per view before any frames are made |
| Texture memory (5 sheets × 4 maps) on the Intel iGPU | Performance | Estimate ~29 MB; measured and reported; crop the glow maps to the lantern if needed |
| Direction switching feels laggy with hysteresis | Feel | The 10° margin is a tuning value in the F6 panel |

**Checkpoint deliverables:**
- a walk GIF per direction
- the route AVI
- a frame strip per view
- foot-slide and flicker numbers
- benchmarks and texture memory

## FS-3b-3 — Idle, run, stopping and secondary motion (COMPLETE — accepted 2026-12-08, `FS3B3_CHECKPOINT.md`)

**Objective:** She stands, breathes and blinks when idle, runs in all 8 directions, and settles when she stops, with the hood tip, bell, lantern, basket and scarf following through. This completes FS-3's acceptance criteria.

**Dependencies:**
- FS-3b-2: posable views, per-view walk sheets, ForagerAnim, the lantern light per direction
- D-034 = A, D-037

No new tools.

### What will be implemented

**1. Idle (5 views): 12 frames, a 2.4 s loop on a clock** (one frame per 0.2 s, a calm painted hold).
- Breathing: the body rises about 0.8 units, and the head lags slightly.
- A slow hood-tip sway with the bell, a gentle lantern swing (±0.05 rad), a slight scarf drift.
- The moth flutters round the lantern.
- Frame 0 is the accepted still, pixel for pixel, so going from standing to idle never pops.
- Feet stay planted (idle has no foot offsets).

**2. Blinks (S, SE, E: the views that show her eyes):** two extra frames per view at the rest pose, eyes half-closed and closed.
- **Timing:** a blink every 2.5–6 s at random, only while idle and only on idle frame 0. It plays half → closed → half, about 60 ms each, then the loop continues.
- **Drawing:** the face rig's own blink (relaxed lid, lashes down).
  - S already has it.
  - SE and E get it through the same face functions.
  - NE and N don't show her eyes.

**3. Run (5 views), distance-driven like the walk:**
- **The cycle:** 90 ground px per cycle (each step 1.5× the walk's), so the cadence at run speed (375 px/s) is about 4.2 cycles/s.
- **The pose:**
  - The feet are planted 35% of the cycle, with a flight phase between; the boots lift higher (12 units).
  - The body is high in flight and drops at contact.
  - Arms swing about twice as far.
  - Her upper body leans into the run by a forward shear (head, scarf and basket shifted a few units ahead), not by rotating, so the brush texture stays put.
  - The hood tip and bell trail. The lantern swings wider and the basket bounces more. The scarf tail and hem trail behind.
- **Frames per cycle, by the 2 px rule** (slide within a frame = screen distance per frame):

  | View | Screen distance per cycle | Frames | Slide per frame |
  |---|---|---|---|
  | S / N | 45 px | 24 | 1.9 px |
  | SE / NE | 71 px | 36 | 2.0 px |
  | E | 90 px | 48 | 1.9 px |

**4. Stopping (5 views): a 6-frame settle, about 0.3 s, on a clock.** It plays when she stops from walking or running.
- A small dip at the knees, then:
  - the lantern swings forward and back
  - the hood tip and bell overshoot and return
  - the basket bumps once
- The last frame is the accepted still, so the settle runs straight into idle.

**5. In game (ForagerAnim):**
- **States:** idle / walk / run / settle.
- **Walk ↔ run by ground speed, with hysteresis:** she runs above 300 px/s and returns to walking below 260 px/s, so a speed hovering at the boundary doesn't flicker.
- **The switch waits for the next heel strike** (phase 0 or 0.5 in both cycles), so the feet don't pop. The phase carries over.
- **Stop:** speed falls below the walk threshold → settle → idle. Starting to walk during the settle cuts straight to the walk.
- 8-way facing, mirrors and the lantern light work as in FS-3b-2. The lantern light also takes the frame's lantern swing from the JSON.

**6. Exporter:** `export_forager_views.py --idle --run --settle` (blink frames come with idle).
- **Estimated paint time:** about 300 frames × ~2.3 s ≈ 12 min.
- **Estimated texture memory (cropped glow, as in FS-3b-2):**

  | Set | Frames | MB |
  |---|---|---|
  | Run | 168 | ~43 |
  | Idle | 60 | ~15 |
  | Settle | 30 | ~8 |
  | Blink | 6 | ~1.5 |

  With the walk and the stills that's about **98 MB** for the forager, and the clearing's total about 257 MB, inside the 400 MB budget (T-5).

**7. Checking tools** (`fs3b2_capture.gd`, extended):
- the route adds run legs in all 8 directions, walk→run→walk speed ramps, stops into idle with a blink, and a speed-hover leg at the walk/run boundary
- probes:
  - run foot slide per direction
  - walk/run switches on the hover leg
  - blink timing
  - idle-loop and settle seams, compared pixel for pixel with the stills
- benchmarks normal and stress against FS-3b-2
- texture memory
- GIFs per direction for idle, run and stop, plus the route recording

### Acceptance criteria

1. **Run is ground-locked:** planted-boot slide ≤ 2 px in every direction.
2. **No pops:**
   - idle frame 0 and the settle's last frame match the accepted stills exactly
   - walk↔run switches happen at heel strike, and the hover leg causes at most one switch each way
   - stopping runs walk/run → settle → idle without a jump
3. **Blink reads at gameplay scale** in S, SE and E, at random 2.5–6 s intervals, only while idle.
4. **On-model:**
   - the run lean, the follow-through and the breathing keep her proportions and face
   - the run reads as a run and not a fast walk
   - the idle doesn't look frozen or steppy
5. **Performance:** no measurable drop from FS-3b-2, normal and stress (avg / 1%-low FPS within noise, worst frame not worse). Forager textures ≤ 105 MB; I'll report the measured figure.
6. **Original FS-3 criteria all met:**
   - the face is readable at gameplay scale
   - the proportions match VF-A
   - no foot sliding (≤ 2 px)
   - direction changes read clearly
7. **You approve the motion.**

### Not in FS-3b-3

- **FS-4/5:** harvest, startled and other actions.
- **FS-5:** expressions.
- A turn-in-place animation; she switches facing directly, as in FS-3b-2.
- Run-start anticipation; the walk→run switch covers the speed-up.

### Risks

| Risk | Kind | Mitigation |
|---|---|---|
| Run frames are the biggest memory cost (~43 MB) | Performance | Measured and reported. If it matters later, a ≤ 3 px rule for running only would cut it to ~29 MB; your call, not assumed |
| A lean without rotation reads stiff | Art | Shear the upper body plus a bigger bob and trailing hood tip; you judge it in the GIFs |
| The profile run's long stride slants the legs further (seen in the walk) | Art | Higher boot lift and the flight phase shorten the visible stride; reviewed in `run_e` |
| Idle at 5 fps looks steppy | Feel | Small motions with holds; the hold length is a JSON value I can retune |
| Walk↔run switch pops because the strides differ | Visual | Switch only at heel strike, where both cycles have the feet in the same place |
| Export time (~12 min) | Schedule | Run in the background; per-view re-export flag |

**Checkpoint deliverables:**
- GIFs per direction for idle, run and stop
- the route recording
- frame strips
- slide, switch and blink numbers
- benchmarks and texture memory

## FS-4 — Depth sorting & occlusion (COMPLETE — accepted 2026-12-08, `FS4_CHECKPOINT.md`)

**Objective:** She is drawn correctly in front of or behind everything in the clearing, and she is never lost behind a tall prop.

**Dependencies:**
- FS-3: the real animation frames, which the silhouette must match
- the FS-1/2 clearing data (foot points, footprints)

No new tools.

**Where it stands:** the world is one y-sorted layer; each sprite sorts by its foot point, and crowns and glows draw with their sprite. That works for compact props but fails in two ways:

| Problem | Example |
|---|---|
| Long diagonal props sort wrongly | The mossy log's right end lies about 30 px further back than its foot point. If she stands just in front of that end, the log is still drawn over her. |
| Tall props hide her completely | The hero tree, the pale trees, the mushroom tree, the willow curtain, the shrine. |

### What will be implemented

**1. Foot-point audit** (offline, `check_sort.py`, seconds):
- For every sprite in the clearing, compare its foot point with the bottom of its opaque base, and its collision footprint with its foot.
- It reports outliers. I fix each one in the clearing data, or note why it's right as it is: some roots and leaves legitimately reach below the foot.

**2. Sliced sorting for long props:** the mossy log is cut into 4 vertical strips.
- Each strip is the same texture (a region of it) with its own sort point on the log's centre line at that strip's position.
- The pixels stay exactly where they are, so it looks identical; only the draw order changes along its length.
- The clearing data gets a general `sort_line` option, so later long props (fallen trees, fences) work the same way.
- The willow keeps one sort point: its curtain is painted nearly flat at ground level, so a split wouldn't change the order. Item 3 handles walking into it.

**3. See-through window:** tall props in front of her (painted 150 px or taller, configurable) turn translucent in a soft ellipse around her body.
- About 40% opacity at the centre, fading out at the edge, so only the part over her becomes see-through, not the whole tree.
- It eases in over about 0.15 s as she moves behind, and it fades with how far behind the prop she is, so crossing a prop's foot line doesn't pop.
- Done in the shared world shader with global uniforms. No extra draw.
- The windows take up to 4 actors: her, plus creatures later (FS-7). The snoutroot is wired in now.

**4. Silhouette:** where a prop in front still covers her, that prop draws her shape over itself.
- The look is a plum-ink fill at about 45% with a soft moonlit edge, from the Art Bible palette (tunable).
- The prop's shader samples her current animation frame, so the silhouette matches her pose, direction and mirroring exactly.
- It's drawn only by props that are actually in front of her, so it never tints her visible parts.
- No extra pass: one more texture read in the props' shader, only for pixels near her.

**5. Debug view (F9):**
- every sprite's sort point
- the log's strip sort points
- the windows
- each prop's in front / behind state relative to her

**6. Tests** (fast while iterating, full at the checkpoint, as agreed):
- **Offline:** `check_sort.py` (foot audit, log strips line up pixel for pixel with the original sprite).
- **Quick game probe** (`--fs4 --quick`, about 40 s):
  - she walks circles round the log, the willow, the mushroom tree, the hero tree and the shrine
  - a **sorting probe** counts every frame where her draw order against a prop she overlaps disagrees with their true depth from the footprints. Must be 0.
  - fps
- **Checkpoint:**
  - a circle round every prop inside the walkable area
  - normal and stress benchmarks against FS-3b-3 on the same route
  - a labelled recording and GIFs: behind trees, inside the willow, along the log

### Acceptance criteria

1. **No sorting errors:** the sorting probe finds 0 wrong-order frames on the full route, including along the whole log.
2. **She is never lost:** behind every tall prop she's visible through the window, or as a silhouette where the window doesn't reach. You check this in the recording.
3. **It looks right:** the window and silhouette read clearly and suit the painted style. The log looks identical after slicing (pixel check). No pop when she crosses a prop's foot line.
4. **Foot audit:** every flagged sprite is fixed or justified in the checkpoint.
5. **Performance:** no measurable drop from FS-3b-3 on the same route, normal and stress.
6. **You approve.**

### Not in FS-4

- **FS-5:** interactable highlighting.
- **FS-7:** creature behaviour. The snoutroot only gets the window.
- **B9:** hiding gameplay (being hidden from creatures). FS-4 only does the visuals.
- Repainting any prop.

### Risks

| Risk | Kind | Mitigation |
|---|---|---|
| Global texture uniforms or shader branching behave differently in GL Compatibility | Technical | A quick test first; fallback: a per-prop uniform set from script for the few props near her |
| Faint seams between log strips (filtering at the strip edges) | Visual | Strips share the sprite's sub-pixel origin; verified by pixel check and on screen; fallback is overlapping strip edges by 1 px |
| The window pops as she crosses a foot line | Visual | The window strength ramps over about 12 px of depth; checked in the recording |
| The silhouette competes with the interactive highlight colour (Art Bible §5) | Art | Cool plum and moonlight, not the warm interactive rim; you judge it |
| Glows (mushroom caps) aren't windowed | Visual | They're small and high up; noted if it shows |

**Checkpoint deliverables:**
- GIFs: behind trees, inside the willow, along the log, the debug view
- the sorting-probe result
- the foot-audit list
- benchmarks
- the recording

## FS-5 — Ingredient interaction & gathering (COMPLETE — accepted 2026-12-08, `FS5_CHECKPOINT.md`)

**Objective:** The glowcaps read clearly as something she can pick (and the decorative cyan glow doesn't), and picking one feels good: she steps in, crouches, tugs, the cap pops free, it goes in the basket and the count ticks up.

**Depends on:** FS-4 (accepted). Uses the FS-3b-3 animation system, the FS-4 world shader and the existing clearing data. No new tools.

### What exists now
- **3 glowcap clusters** in the clearing (`glowcap_31/32/33`): 5, 4 and 3 caps, so **12 caps** in total. Each is one static sprite with a teal light and emission.
- `designs2.glowcaps()` can already leave one cap out as a dark hole (`picked=`), and one cap already carries a bite.
- The rig has a free arm: her right mitten (`bhand`) is empty in every view. The lantern stays in the other hand.
- Face A has 8 expressions, including **pleased** and **determined**.
- There is no interact key, no inventory and no HUD yet.

### What will be implemented

**1. Glowcap art: pick states** (Paintkit, `export_forest.py`)
- **Each cap can be picked on its own.** `glowcaps()` takes a set of picked caps instead of one. A picked cap leaves a **cut stub**: a short pale stem with a lighter cut face and a ring of torn moss, not the current dark hole (Art Bible §10: "a picked state, for example a cut stub").
- **A state per pick:** a cluster with n caps exports n + 1 states (full → all stubs), each with colour, `_n` and `_e`. 15 states over 3 clusters. Caps are picked front to back, so each pick removes the cap nearest her.
- **Per-cap data in the clearing JSON:** each cap's world position, its share of the cluster's light, and its emission. The cluster's light dims by that share each time.
- **A third variant:** the plan stub asked for 2–3 variants. The clearing has 3 clusters of one design (B) with different seeds and sizes. I'll add one **flat-cap variant** (shorter, wider caps, paler gills), used for `glowcap_33`, so the three clusters don't read as copies. Same palette, same family, no style change.
- **An empty cluster** keeps its mound and stubs, has no light, and is no longer interactive (so it gets no highlight; the Art Bible says never highlight what you can't use).

**2. Ingredient data**
- `Ingredient` resource (`scripts/items/ingredient.gd`) with id, display name, icon, rarity and a free `tags` list. **Glowcap** is `data/ingredients/glowcap.tres`. Quality and freshness from the GDD come later, but the fields leave room for them.
- `ForestBasket` (`scripts/items/basket.gd`): counts by ingredient id, with an `added(id, count)` signal for the HUD and later for sound. It resets with the scene. Nothing is saved yet (saving comes with the run loop).

**3. Interaction**
- **New input:** `interact` on **E** and the gamepad's **A**.
- **Range:** a cluster is in range when her foot is within about 70 × 40 px of its nearest unpicked cap (an ellipse, matching the ground's squash). If two are in range, the one she's facing wins, then the nearest. Only one target at a time.
- **Stepping in:** pressing E starts a short automatic step to a **stand point** next to the cap she'll pick, so the reach lines up with the cap. It's at most ~40 px, at walk speed, turning to face the cap (8 directions). Moving the stick cancels the step.
- **Locked while picking:** she can cancel during the first 0.2 s (the wind-up). After the tug starts, the pick finishes (about 0.9 s total). Pressing E again during the pick queues the next pick in the same cluster.
- **F9 debug** also draws each cluster's range ellipse, its stand points and the current target.

**4. In-range highlight** (the reserved interactive signal, Art Bible §5)
- **A warm rim** round the target cluster's caps: a 1.5 px outline in lantern amber (`#ffb066`) where the caps' alpha edges are, plus a slight warm lift on the caps. It's done in the FS-4 world shader with one global (the target's sort point and strength), so no extra material or draw. It fades in over 0.15 s and out over 0.2 s.
- **Sparkle:** 3–5 tiny warm motes rising slowly above the target. They're a small particle set, warm, not teal, so they can't be confused with the glowcaps' own spores (FS-6).
- **Prompt:** a small key glyph (E, or A on a gamepad) above the cluster after about 0.3 s in range. It's drawn in the forest UI style (Art Bible §13: dark carved-wood plate, cream glyph). **It's a placeholder** until the UI bucket; it can be turned off in the tuning panel.
- **Decoration never gets any of this.** The mushroom-tree, the willow tips and the lantern-pods keep their glow and get no rim, motes or prompt.

**5. Harvest animation** (FS-A06; same method as FS-3b, D-034)
- **A new state, `harvest`:** 16 frames at 18 fps (0.9 s), in all 5 painted views (S, SE, E, NE, N), mirrored to 8, on the shared animation canvas.

  | Frames | Beat |
  |---|---|
  | 1–2 | Anticipation: weight shifts, she looks at the cap |
  | 3–6 | Crouch and reach: knees bend, body lowers, the free mitten reaches down to the cap; the hood tip swings forward |
  | 7–9 | Tug: hold, a small strain, the hood tip quivers |
  | 10 | Pop: the cap comes free (a squash-and-stretch beat on her) |
  | 11–14 | Lift and drop: she straightens and drops the cap over her shoulder into the basket; the basket bounces |
  | 15–16 | Recover to the still, so it hands back to idle cleanly |

- **The cap in her hand** is painted into frames 10–14, glowing (in the emission map), so the light is in the right place automatically. A small teal light follows her hand (a per-frame `hand` offset in the sheet's JSON, like the lantern offset) and fades into the basket.
- **Face A:**
  - **determined** during the tug, **pleased** after the pop (the stub asked for "delighted"; pleased is the closest of the approved 8).
  - It shows in S and SE (front face) and E (the profile face gets the matching brows and mouth). NE and N face away, so the hood tip and body carry the expression there.
- **Feet stay planted:** the boots don't move during the harvest (checked offline, ≤ 1 px).
- **Blinks** are off during the harvest (her eyes are on the cap).

**6. Picked moment**
- On the pop frame (10):
  - the cluster swaps to its next state
  - its light drops by the cap's share
  - a small burst of teal spores (8–12) puffs from the stub and settles
- On the basket-drop frame (13), the basket count goes up.

**7. Basket count HUD**
- **Top left:** a small painted glowcap icon (Paintkit, from the cluster's cap) and "× N" in cream with a dark outline, on a small carved-wood plate.
- **When the count goes up,** the number pops (scale 1.25 → 1 over 0.25 s) and the icon gives one teal pulse.
- **Placeholder font:** Godot's default until the UI bucket picks one.
- The basket gets a faint teal glow that grows with the count, capped low so the lantern stays the hero light (≥ 2.3× rule).

**8. Testing** (fast while building, full at the checkpoint)
- **Offline** (`check_anim.py` extended):
  - harvest sheets: seams, edges, planted boots ≤ 1 px
  - `hand` offsets inside her silhouette
  - glowcap states: each cap's stub is where the cap was
- **Quick game probe** (`--fs5 --quick`, about 40 s): walk to each cluster and pick it empty. It checks:
  - **highlight:** only the target cluster is highlighted, only while in range, never decoration, never an empty cluster
  - **picking:** each pick plays every frame, the count goes 0 → 12, cluster states and lights step down to 0
  - **position:** she doesn't move during the pick
  - **sorting:** 0 errors (the FS-4 probe, running alongside)
  - **fps**
- **Checkpoint only:**
  - normal and stress benchmarks against FS-4 on the same route
  - a route recording and GIFs (a full pick in S, SE and E, and a cluster emptied)
  - shots of the highlight against decoration, in colour and greyscale (the readability check)

### Acceptance criteria
1. **Interactive vs decorative:** in colour and greyscale shots, the target cluster's rim and motes stand out, and no decorative glow has them. The rim passes the Art Bible greyscale contrast check at 1×.
2. **Responsive:** E starts the step-in on the same frame. The pop lands 0.5 s after the press at most (when she's already in place). **Your call when you play.**
3. **The animation reads** in all 8 directions: crouch, tug, pop, into the basket. The boots stay planted (≤ 1 px), and it hands back to idle without a jump.
4. **States are correct:** 12 picks empty the 3 clusters, the count ends at 12, lights reach 0, and empty clusters can't be targeted.
5. **No sorting errors** (0 in the FS-4 probe) with the new sprites.
6. **Performance held:** average and 1% low within noise of FS-4 on the same route, normal and stress.
7. **Your approval.**

### Assets
- **FS-A06:** forager harvest, 5 views × 16 frames (colour, `_n`, `_e`, bloom), with face A determined → pleased.
- **FS-A07:** glowcaps, 3 clusters (2 variants) × all pick states, a HUD icon, and the spore and mote particle textures.
- About 25–30 MB more texture memory (fine, per your size preference; I'll report it).

### Not in FS-5
- Glowcap pulse and ambient spores (FS-6, environmental animation).
- Regrowth, rarity effects, freshness, other ingredients (later buckets).
- Sound (the `added` signal and pop frame are the hooks for it).
- The snoutroot's reaction to picking (FS-7).
- A real UI style and font (UI bucket).

### Risks
- **The crouch is the biggest art job:** bending the legs with the boots planted, in 5 views. The rig already bends legs for the walk and run, and shears the body for the lean. If one view looks wrong, I'll fix it there before moving on, not by cutting the beat.
- **The reach won't touch every cap exactly:** the stand point lines her hand up with the cap she picks; small caps at the back may need a slightly longer reach (the `bhand` offset), which the rig supports.
- **Cyan overlap with decoration:** this is why the signal is warm (rim, motes, prompt) and not more cyan.

## FS-6 — Environmental animation & lighting (ACCEPTED 2026-12-09: slice/FS6_CHECKPOINT.md)

**Objective:** Bring the clearing to life (plants breathing in a light wind, glows pulsing, fireflies wandering, mist drifting, the lantern flickering) without losing VF-B's mood, and give the lantern its dim setting.

**Depends on:** FS-1, scheduled after FS-5 so the light is tuned with the interactive glow present. Uses the FS-1 lighting (T-3), the FS-4/FS-5 world shader and the existing clearing data. No new tools, no new painted art.

### What exists now
- **Everything in the clearing is still.**
  - 91 plants, 38 trees with crowns, the willow curtain, 3 glowcap clusters.
  - 142 sparkles: 38 fireflies and 104 spores, as fixed sprites.
  - A mist texture and moon shafts.
- **10 lights** with fixed power (lantern, its spill, 3 glowcaps, 2 lantern-pods, the mushroom tree, the shrine candle, the willow tips).
- **The L key** (`toggle_lantern`) is bound but does nothing in the forest yet.
- **FS-1's value checks** at VF-B's framing: outside-pool mean 0.144, pool / outside ratio 2.58 (target ≥ 2.3).

### What will be implemented

**1. Foliage sway** (world shader, vertex stage)
- **What sways:** plants, ferns, bushes, tree crowns and the willow curtain. Trunks, rocks, the log, the stump, landmarks, the forager and the snoutroot stay still.
- **How it moves:** the offset is 0 at the sprite's foot and grows with height, so the base stays planted. Sorting, occlusion and lighting don't change because the sort point never moves.
- **Amounts:**

  | Kind | Sway |
  |---|---|
  | Ferns and small plants | 1–2 px |
  | Bushes | about 1 px |
  | Crowns | 1.5–3 px at the top, slower |
  | Willow strands | the most (3–4 px at the tips), with a lag down each strand |

- **Never in step:** each sprite gets its own phase and speed from its position. A slow wind field (two incommensurate sines across the clearing) adds a gentle gust every 8–15 s that travels across the scene, so neighbours move together a little but never in lockstep, and the pattern doesn't repeat in any time you'd notice.
- **Cost:** a per-material switch, so sprites that don't sway pay nothing. No new draws.

**2. Glow pulses**
- **Glowcaps:** emission and light pulse ±12% on a slow 3–4.5 s breath, each cluster out of step. The FS-5 states and dimming multiply on top.
- **Others:**
  - willow tips: a faint twinkle, per strand
  - lantern-pods: a slow warm breath, ±8%
  - mushroom tree: very slow, ±5%
  - shrine candle: a small flame flicker
- **Done in the shader** (emission) and in `FsLighting` (light power), both from the same clock, so the glow and the light it casts stay in sync.

**3. Fireflies and spores**
- **Fireflies:** the 38 wander on slow looping paths (Lissajous, 20–40 px, each with its own speed) and blink: about 2–5 s lit, a soft fade, about 1–3 s dark.
- **Spores:** the 104 above the glowcaps rise slowly, drift sideways and fade, then start again at their cluster. Empty clusters stop making spores.
- **Counts stay the same** (stress doubles them as now). They're moved from one script, with no new sprites.

**4. Mist and moon shafts**
- **Mist:** the mist banks drift slowly (±20–30 px over about 40 s) and breathe in density (±10%), staying where VF-B placed them.
- **Shafts:** the moon shafts shimmer in brightness (±15%, slow noise), with a few dust motes drifting in them (reusing the spore texture, cool tinted, about 20).

**5. Lantern flicker and dim toggle**
- **Flicker:** the lantern's light gets a subtle flicker: power ±4% from layered noise, so it's never a visible loop. The light position wobbles about 0.5 px. The painted glass glow flickers with it.
- **Dim (L / gamepad Y):** an eased switch (0.3 s) between bright (today's) and dim:
  - the light at about 35% power and 60% radius
  - the spill light off
  - the glass glow lowered (the forager's sprites get their own material so only her lantern dims)
- **Bright stays the default.** It's what the ≥ 2.3 rule applies to. For dim I'll report the ratio but not enforce it: dim is meant to be dark.
- What dimming *does* in play (stealth, oil) is B5 / FS-7. This is the visual and the toggle.

**6. Tuning and switches**
- An `EnvTuning` resource with sliders in the F6 panel: sway, pulse, flicker, firefly speed, mist drift, and one **motion on/off** switch for comparisons.
- `--no-motion` on the command line gives the still clearing (FS-1 to FS-5 captures keep working).

**7. Light tuning pass against VF-B (T-3 re-check)**
- The FS-1 value checks re-run at VF-B's framing with all motion on, averaged over 4 s of samples.
- **Targets:** outside-pool mean within ±5% of FS-1's 0.144, pool / outside ratio ≥ 2.3, and the frame-to-frame swing small (the pulses mustn't make the scene breathe as a whole).
- If anything drifts, I tune the pulse and flicker amounts, not the approved grade.
- T-3 is marked re-checked in the architecture doc.

**8. Testing** (fast while building, full at the checkpoint)
- **Quick probe** (`--fs6 --quick`, about 30 s):
  - **sway:** sampled sway offsets stay within the per-kind maximum, and roots never move
  - **out of step:** neighbouring plants aren't in lockstep (low phase correlation)
  - **lights:** pulses stay within their ranges
  - **lantern:** the dim toggle round trip lands back exactly on bright
  - **value checks:** at VF-B framing (the ratio and mean above)
  - **fps**
- **Checkpoint only:**
  - normal and stress benchmarks on the FS-4 route against the FS-5 build
  - a 12 s still-camera recording at VF-B framing (the overall motion) and a close-up of the willow and glowcaps
  - a lantern bright → dim → bright clip
  - GIFs from these

### Acceptance criteria
1. **Subtle, no visible repetition:** your call, from the still-camera clip and playing. By construction, no motion repeats within a minute.
2. **VF-B value checks still pass** with motion on: outside-pool mean within ±5% of FS-1, ratio ≥ 2.3 (bright lantern).
3. **Roots stay planted and sorting is unchanged:** 0 errors in the FS-4 probe, and the FS-5 probe still passes.
4. **The dim toggle** reads clearly and eases without a pop. Bright is restored exactly.
5. **Performance:** the 2× stress tier keeps its headroom (well above 60 fps). Normal and stress are within a few percent of FS-5 on the same route.
6. **Your approval.**

### Not in FS-6
- Lantern oil and the gameplay effect of dimming (B5 / FS-7).
- Plants parting as she walks through them (a possible later polish item).
- Weather, day/night, sound.
- New painted art.

### Risks
- **A busy scene:** too much motion pulls the eye from the lantern and her. Amounts start low, and every kind has its own slider.
- **Shader cost:** the vertex sway is cheap, but I'll measure stress against FS-5.
- **Willow strands** are one painted sprite, not separate strands, so their sway is a height-weighted bend with per-column phase. If that looks rubbery I'll drop it to a gentler sway rather than repaint.

## FS-7 — Snoutroot movement & behaviour (ACCEPTED 2026-12-09: slice/FS7_CHECKPOINT.md)

**Objective:** The snoutroot feels alive and readable. It wanders, sniffs, notices you (more readily when your lantern is bright), freezes, then flees and burrows, and comes back once you've gone. All of this reads without UI.

**Depends on:** FS-4 (sorting and the see-through window already handle the creature), FS-6 (the dim lantern gets its first gameplay use here). It uses the approved snoutroot design (`designs2.snoutroot`, variant B) and the forager's posable-painter method (D-034).

### What exists now
- **One still sprite:** the idle snoutroot at (159, 146), side-on, about 75 px long. It has a contact shadow and the moon rim, and sorts and goes see-through correctly (FS-4).
- **An alert pose** exists only as a design-sheet painting (`state="alert"`: body low, back tendrils up).
- **No movement, no behaviour, no tracks, no home patch.**

### What will be implemented

**1. Posable snoutroot painter** (`tools/art/paintkit/snoutroot_rig.py`)
- Same method as the forager: a posable version of `designs2.snoutroot` whose rest pose reproduces the approved sprite pixel for pixel (checked).
- **Pose controls:**
  - body lift and squash
  - each of the 4 legs (hip swing, knee bend, foot plant)
  - star-nose feelers (spread and twitch)
  - back tendrils (lie flat → raised)
  - tail
  - eyes (open, wide)
  - burrow depth (the body sinks behind a soil lip)
- Parts are bent and moved rather than rotated, so the brush texture stays put.

**2. Directions: 3 painted views, mirrored to 6** (proposed D-040)
- **Views:**
  - **E** (side-on): the approved sprite.
  - **SE** (3/4 front): nose toward the camera.
  - **NE** (3/4 back): crop and tendrils most visible.
- W / SW / NW are mirrors.
- Straight up and down the screen use the nearer diagonal. At about 75 px and quick movement, I think 6 directions read fine. Five views like the forager would roughly double the art time for little gain.
- **Your call if you want 5.** The rig would make it a straight addition later.

**3. Animations** (colour and normal maps per view; no emission or bloom maps, since the snoutroot doesn't glow)

| State | Frames | Notes |
|---|---|---|
| Idle sniff | 16-frame loop (about 2.7 s) | Feelers twitch and spread, nose dips, small breathing; frame 0 = the still |
| Walk | 12 per cycle, distance-driven | 4-legged walk (diagonal pairs); feet planted (≤ 2 px slide, checked like the forager's) |
| Alert | 6 in + held pose | Body drops low, tendrils rise, eyes widen, feelers stop; matches the approved alert design |
| Flee | 8 per cycle, distance-driven | Low, stretched bounding run, tendrils flat back |
| Burrow | 14 frames (about 0.8 s) | Digs nose-first and sinks behind a soil lip, with a dirt puff; played in reverse to emerge, with a shake-off at the end |

- **Exporter:** `export_snoutroot.py`, using the same cached, all-cores pipeline as the forager. Sheets go in `assets/forest/clearing_01/anim/snoutroot/`.
- **Checks:** `check_anim.py` gets the snoutroot sheets (consistency, seams against the still, edge clipping, foot slide).

**4. Behaviour** (`scripts/creatures/snoutroot.gd`, a small state machine)
- **Wander:** short walks between points in its home range (about 260 × 130 px around the home patch), avoiding the FS-2 colliders, then a pause.
- **Sniff:** at each stop it plays 1–3 idle-sniff loops, sometimes turning toward the nearest glowcap cluster or root.
- **Notice:** it notices you by distance. How far depends on your lantern and how you move:

  | You | Notice distance |
  |---|---|
  | Walking, lantern bright | about 260 px |
  | Walking, lantern dim | about 150 px |
  | Running | +40% |
  | Standing still | −30% |

- **Alert:** it freezes in the alert pose for 0.6–1.2 s and faces you.
  - If you back off past the notice distance plus a margin, it calms down (alert played out) and goes back to sniffing.
  - If you keep coming, or get within about 110 px, it flees.
- **Flee:** it runs away from you toward the nearer of its 2 burrows, then burrows.
- **Hidden:** it stays underground until you've been more than about 400 px away for 6–10 s, then emerges at a burrow, shakes off and resumes wandering.
- **Never cornered:** if no burrow is reachable away from you, it flees to open ground and burrows on the spot.
- **Tuning:** every distance and time goes in a `SnoutrootTuning` resource with a section in the F6 panel.
- **Light behaviour** (art bible §8 asks each species for one): the snoutroot is **light-shy**. This is why the dim lantern lets you get closer. It's the first gameplay hook for the dim setting (oil and its rules stay in B5).

**5. Home patch, burrows and tracks**
- **Home patch:** a lighter, packed-soil ground decal where it habitually wanders (art bible §8: separation from the background). It's painted by Paintkit and blended into the ground plate.
- **Burrows:** 2 small burrow mounds with a dark mouth (new painted props, lit and sorted like other props).
- **Tracks:** small root-toed footprints left as it walks, fading over about 8 s (at most 40 at a time, one shared texture).
- **Dirt puffs** when it burrows or emerges (CPU particles, earth-toned).

**6. Readability** (no UI)
- The alert has to read at gameplay zoom and in the dark: the tendrils rise and the body drops, which is a clear silhouette change.
- The cool moon rim is slightly stronger on the snoutroot than on props, an existing per-sprite shader value. This keeps it separate from the floor (the Check-in G risk).
- Its contact shadow and FS-4 see-through window follow it.
- F9 shows its state, notice circle, home range and burrows.

**7. Testing** (lean, per the owner's 2026-12-09 note)
- **While building:** `check_anim.py` plus one `--fs7 --quick` probe (about 30 s) per change set.
- **The probe** scripts the player through:
  - an approach with the bright lantern, then with the dim one (the notice distance should be in range, and dim should be closer)
  - backing off during the alert (it should calm down)
  - pressing on (it flees, burrows, then emerges after you leave)
- **It also checks:**
  - it stays inside its home range while wandering
  - it never ends up inside a collider
  - foot slide
  - 0 draw-order errors around it
  - fps
- **At the checkpoint, once each:**
  - one normal and one stress run of the FS-4 route benchmark
  - one clip of the behaviour sequence, as a GIF

### Acceptance criteria
1. **The behaviour reads without UI:** your call, from playing it and the clip.
2. **Separation:** the creature separates from the background (rim, shadow, motion, home patch) at gameplay zoom.
3. **Dim lantern:** lets you get noticeably closer than bright.
4. **Sorting:** no sorting errors, and the see-through window still works on the moving creature.
5. **Performance:** held, normal and stress within a few percent of FS-6.
6. **Your approval.**

### Not in FS-7
- Snares, catching and the Startled quality (B9b).
- Sound.
- More creatures.
- Lantern oil (B5).

### Texture memory
- **Estimate:** about 30–40 MB for the sheets (5 states × 3 views × 2 maps at about 220 × 160 per frame). Burrows, the home patch and tracks add under 1 MB.

### Risks
- **Lost against the floor:** a small, dark creature (Check-in G). The rim, home patch and alert silhouette are the counters, and they're checked in greyscale.
- **Four-legged walk at 75 px:** may read as shuffling. The walk is distance-driven with planted feet, and the flee is a bound, which reads at any size.
- **3/4 views of an approved design:** SE and NE are new paintings of it. I'll show them as a sheet with the still before animating, inside the bucket. If they drift from the design I'll fix them, not restyle.

## FS-8 — Performance validation & slice capture (ACCEPTED 2026-12-09: slice/FS8_CHECKPOINT.md). The forest slice FS-1…FS-8 is complete.

**Objective:** Prove the whole slice holds 60 FPS with headroom on the dev laptop with every system running together, fix only what measurement shows, and capture the slice as the standard for production.

**Depends on:** FS-1…FS-7 (all accepted).

### What exists now
- **Per-bucket benchmarks:** each bucket measured its own system on its own route, mostly the FS-4 sorting route.
  - FS-7 numbers: 166.8 fps normal, 124.6 fps at 2× stress. 1% lows were 108 / 88.
- **No full run yet** with all systems together for a few minutes: walking, gathering, the snoutroot reacting, motion on, lantern toggles.
- **Open from FS-5:** a few one-off 30–45 ms frame spikes during gathering and just after load. You said to leave them then and look again here.
- **Day-to-day variation:** the laptop varies by up to about 15% between days (the FS-6 and FS-7 runs). So every comparison in FS-8 runs back-to-back in one session, plugged in.
- **Budget** (Tech Architecture §6):

  | Measure | Target |
  |---|---|
  | Unlocked average | ≥ 100 fps |
  | 1% low | ≥ 75 fps |
  | Script time | ≤ 2 ms per frame |
  | Live particles | ≤ 400 |
  | Texture memory for one clearing | ≤ 400 MB |
  | Lights | ≤ 16 visible Light2D |

  The lights limit was written for Godot `Light2D`; our lights are a shader loop (T-3), so it gets revised with measured numbers.

### What will be implemented

**1. A "typical play" route** (`--fs8`, scripted autopilot, about 2.5 min)
- **The path** goes through the whole slice:
  - start at the lantern
  - walk and run round the clearing past the shrine, the willow and the log (occlusion)
  - pick all 3 glowcap clusters empty, with queued picks
  - approach the snoutroot with the lantern bright (it freezes) and back off (it calms)
  - dim the lantern and creep closer
  - press on until it flees and burrows
  - walk away until it comes back up
  - finish at the mushroom tree
- **Everything is on:** motion, the full HUD, F-debug off.
- **One script drives it:** the same route serves the benchmark, the movie and the screenshots.

**2. Measurements** (one report: `benchmarks/fs8_<tag>.json` plus a frame-time graph PNG)
- **Frame rate:** average fps, 1% and 0.1% low, worst frame, and every frame over 25 ms, with what was happening at that moment (route leg, player state, snoutroot state, harvest frame).
- **Godot's monitors:**
  - script time (process)
  - draw calls and objects drawn
  - GPU and CPU render ms
  - texture memory and video memory
  - live particles
  - lights uploaded per frame
- **Worst-case viewpoint:** a camera sweep over a grid of every framing the player can reach (camera limits), with the snoutroot and the forager in shot. It reports the slowest framing, and that framing gets its own 30 s run.
- **2× stress:** the same route with the stress tier.
- **Battery** (needs you):
  - When I reach that step, I'll ask you to unplug the laptop and I'll run the route once.
  - This one is informational: the §6 targets are for plugged in. It tells us how far we are from a battery target.
  - If unplugging isn't convenient, it's skipped and noted.

**3. The FS-5 spikes, looked at again**
- **Method:** the route's spike log shows where they still happen. One hypothesis at a time:
  - shader compile on first use of a material: warm up all materials at load, off screen
  - first-draw upload of large sheets: preload or upload at load
  - GC / allocation in the gathering or snoutroot scripts
- **Fix only what's found.** If it's a cause like the first two, the fix is a load-time warm-up with no visual change.
- **Target:** no frame over 50 ms after the first 2 s of load. If one remains with no cause found, I report it with its timing and you decide.

**4. Fixes for measured bottlenecks only**
- If a target is missed, the fix comes from the profile, cheapest first (script hot spots, overdraw, upload).
- Any fix that changes how something looks is put to you first, with a before/after.
- I don't expect visual compromises from the numbers so far, but FS-8 is where we'd find out.

**5. Texture memory report**
- **Per asset group:** world sprites (colour / normal / emission / bloom), ground plate, forager sheets per state, harvest, snoutroot, FX, UI.
- **Sources:** file sizes and Godot's texture-memory monitor in game, against the 400 MB limit.
- **No compression changes:** you said size doesn't matter, so this is a report, with any easy savings listed for later.

**6. Slice capture**
- **A recorded playthrough:** the typical-play route at 1080p, 30 fps, Godot's movie writer (AVI). It stays local and out of git, like earlier route movies.
- **GIFs** of 3–4 highlight moments:
  - the first view of the clearing
  - a pick
  - the snoutroot's alert and flee
  - the dim lantern
- **8 screenshots** at full resolution: the VF-B framing, the willow, the shrine, a pick, the snoutroot alert, the dim lantern, the mushroom tree, and a wide view.

**7. Slice summary**
- **`docs/slice/FS8_CHECKPOINT.md`:** the measured results against §6, the spike findings, the memory report and the capture.
- **`docs/slice/SLICE_STANDARD.md`:** a short summary of what the slice establishes as the production standard.
  - the look: VF-A, VF-B and the live lighting
  - the art method: Paintkit and the posable painters
  - animation standards
  - sorting and occlusion
  - interaction and creature behaviour
  - performance numbers
  - the workflow
- **Tech Architecture §6:** gets the measured numbers and the revised lights limit.
- **Roadmap:** marks the slice done and lists the candidate next buckets for you to choose from (B5 lantern oil, B9b snares, the market, more creatures). I won't plan them until you pick.

**8. Testing** (lean, per your 2026-12-09 note)
- **Once each, back-to-back in one session:**
  - one typical-play run, normal
  - one at 2× stress
  - the viewpoint sweep and its 30 s worst-case run
  - battery if you're available
  - one movie and screenshot pass
- **After any fix:** one re-run of the affected measurement only.
- **Older probes:** re-run only if a fix touches their systems.

### Acceptance criteria
1. **Typical play, plugged in, normal tier:** average ≥ 100 fps and 1% low ≥ 75 fps, at the route's average and at the worst-case viewpoint.
2. **Script time and particles:** script ≤ 2 ms per frame; live particles ≤ 400.
3. **Texture memory:** ≤ 400 MB for the clearing.
4. **No frame over 50 ms** after load, or each remaining one explained, with your OK.
5. **The 2× stress tier** stays above 60 fps average.
6. **The capture** (movie, GIFs, screenshots) shows the slice as it plays.
7. **Your approval** of the slice as the standard for production.

### Not in FS-8
- New features or art.
- Visual changes that aren't fixes for a measured problem (those come to you first).
- Planning the next phase (listed only, for you to choose).

### Risks
- **Day-to-day variation on the laptop:** handled by back-to-back runs. If a target sits right at the line, I'll say so rather than re-run until it passes.
- **Spikes with no clear cause:** reported honestly with their timing; you decide.
- **The scripted route depends on the snoutroot's random wander:** the route waits for its states rather than fixed times, and the RNG is seeded so runs repeat.

