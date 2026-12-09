# Night Market Forager — Technical Architecture

**Status:** v2 (2026-12-08). Engine and renderer are in use. The art pipeline is **improved hand-painted 2D** (D-022, D-032). Sections marked *Open* are decided inside the forest-slice buckets (`docs/slice/FOREST_SLICE_PLAN.md`).

## 1. Development machine (inspected 2026-12-08)

| Item | Value | Implication |
|---|---|---|
| CPU | Intel Core i3-1315U (6 cores / 8 threads) | Keep scripts light; offline art rendering is slow (forest still about 9.5 min) |
| RAM | 11.7 GB | Fine |
| GPU | Intel UHD Graphics (integrated) | **Compatibility (OpenGL 3.3) renderer**; fill rate and overdraw are the main GPU risk |
| Display | 1920 × 1080 | Design resolution 1920×1080 |
| Installed | Godot 4.7.2, Git, Python 3.13 (numpy, Pillow), Krita, ffmpeg, Blender 5.3 | Paintkit runs in Python; Blender is no longer in the art pipeline |

## 2. Engine & renderer

**Godot 4.7.2, GL Compatibility** (D-002, D-032).

| Benchmark (1080p window) | Result |
|---|---|
| Side-view spike, baseline: 20 lights, 4 shadow lights, 600 particles | 389 FPS average, 1% low 270 |
| VX-1 P1 storybook scene | 157.6 FPS average, 1% low 120 |

There is large headroom, but none of these used full-resolution painted textures. FS-1 sets the real baseline.

## 3. Rendering pipeline (implemented in FS-1, 2026-12-08)

```
Paintkit (Python, offline)                              Godot (runtime)
tools/art/paintkit/export_forest.py                     scenes/forest/clearing_01.tscn + scripts/forest/clearing_builder.gd
──────────────────────────────────                      ──────────────────────────────────────────────────────────
ground.png  (unlit colour, static contact shadows)  →   one Sprite2D, fs_ground.gdshader (flat normal)
ground_extra.png (RGB emission, A moon dapples)     →   sampled by fs_ground.gdshader
sprites/<key>.png, _n.png, _e.png + JSON foot       →   Sprite2D + CanvasTexture (diffuse / normal / specular slot = emission)
                                                        in one y-sorted World node; origin = foot; mirror = scale.x -1;
                                                        ONE shared ShaderMaterial (fs_world.gdshader)
sprites/<key>_g.png (pre-blurred bloom, half res)   →   child Sprite2D of its sprite, fs_glow.gdshader (additive)
sprites/crown_<tree>.png                            →   child Sprite2D of a tree whose sprite is cut at the top
clearing_01.json lights                             →   FsLighting: a float data texture (3 texels per light) in a global uniform
fx/mist.png (alpha), far fog constants              →   global uniforms, applied inside the lit shaders before the tonemap
fx/shafts.png, sparkle kernels                      →   additive world sprites (FS-6 animates them)
fx/frame.png, fx/vignette_grain.png                 →   CanvasLayer 1 (frame), CanvasLayer 2 (multiply)
```

- **Lighting model (T-3, decided in FS-1):** VF-B's grade is evaluated per pixel in our own canvas shaders, not with Godot `Light2D` nodes.
  - Per pixel: `out = albedo · (ambient + dapples + moon rim + Σ pools · N·L) + emission`, then fog/mist, then VF-B's tonemap `x/(1+0.35x)·1.18`.
  - Pools use VF-B's falloff on the ground plane. Sprite pixels use a "ground y" squashed 4× toward their foot, so a tall sprite is lit by the pool it stands in.
  - **Why not Light2D:**
    1. A `PointLight2D` evaluates its texture at each pixel's screen position, so the forager's head (130 px above the pool centre) went dark next to its own lantern.
    2. The Compatibility renderer's 2D framebuffer is 8-bit (no HDR 2D), so fog over bright emission must happen before the tonemap, inside the shader.
  - Cost: one shader loop over ≤ 32 lights per lit pixel. Measured in FS-1: the lights are the largest single cost and still leave large headroom (see the FS-1 checkpoint).
- **Bloom (T-4):** pre-blurred per sprite at export (VF-B's three blurs), drawn as an additive child of its sprite. It is faded by the same fog amount; sprites in front cover it. There is no runtime blur pass.
- **Ground (T-1):** one painted plate per clearing as a single texture (3072×1728, 21 MB), not chunks. Off-screen pixels cost nothing and there are no seams. Chunk only if a clearing exceeds 4096 px.
- **Textures (T-5):** lossless, no mipmaps (the camera never zooms). FS-1 clearing: about 134 MB of texture memory, budget 400 MB. VRAM compression is not needed; revisit in FS-8.
- **Atmosphere order (mirrors VF-B):** lit colour → far fog (screen height) + mist (world) → tonemap → bloom → sparkles → moon shafts → foreground frame → vignette and grain.
- **Matching rule:** an in-engine clearing must be compared with VF-B. Mean brightness outside the lantern pool, the pool/outside ratio (≥ 2.3) and a side-by-side image are recorded each bucket.
- **Y-sorting:** one `y_sort_enabled` world node. Every standing object's origin is its foot point. Ground decals (moss, packed soil, tracks) sit below, not sorted.
- **Occlusion:** *Open → FS-4.* Proposed approach:
  - tall props carry an "occluder rect"
  - when the player's or a creature's sprite bounds overlap it and the entity is behind (smaller foot y), the prop's alpha tweens to 0.35
  - a silhouette pass (the player drawn again in a flat colour, with `z_index` above and a mask) keeps the forager visible
- **Collision (implemented in FS-2):**
  - The exporter derives a ground footprint for each blocking sprite from its alpha at the foot line: a 2:1 ellipse, or a capsule for long horizontal props.
  - It also writes a walkable boundary polygon.
  - The builder makes these into `StaticBody2D` colliders.
  - The player is a `CharacterBody2D` (floating mode) with a horizontal capsule at the feet. It moves in screen space with screen-relative input. Vertical speed = horizontal × 0.5 (tunable), so ground speed is equal in every direction.
- **Frame order, instead of physics interpolation (FS-2):** player, camera and lighting all update in `_process`, in a fixed order by `process_priority`:
  1. capture/autopilot −20
  2. player −10
  3. forager animation −5 (FS-3)
  4. follow camera 0
  5. light upload 10

  FS-6 adds the environment clock (`FsEnv`) at −8, before everything that reads the lantern or the lights.
  This gives no jitter at any frame rate and no input lag (FS-2 recording analysis).
- **Forager animation (FS-3b-2/3, `scripts/forest/forager_anim.gd`):**
  - **States (FS-3b-3):** idle (clock loop + random blinks) / walk / run (both distance-driven, one shared phase) / settle (clock, then idle). Walk ↔ run by ground speed with hysteresis (`run_on_speed` 300 / `run_off_speed` 260), switched only at a heel strike.
  - **Facing:** 8 directions from the ground velocity, in 45° sectors. She only turns once the movement is `turn_hysteresis_deg` (PlayerTuning, default 10°) past a sector edge.
  - **Views:** W/SW/NW are E/SE/NE with `scale.x = -1`; the world shader flips the normals.
  - **Phase:** driven by ground distance (one cycle = 60 ground px) and kept through turns.
  - **Standing:** the idle loop (frame 0 = the still).
  - **Lantern light:** the light attached to the player reads `player.lantern_offset`, the painted lantern position of the current direction from `anim/views/views.json`, eased over ≈0.1 s.
  - **Assets:**
    - `anim/views/`: the stills
    - `anim/walk/`: one sheet set per painted view (colour, normal, emission, cropped glow) plus `walk.json` (frames per view, foot point, per-frame boot offsets and contact flags, used by the slide probe)
    - `anim/run/`, `anim/idle/`, `anim/settle/`: the same per view, with one `<view>.json` each (adds per-frame lantern offsets; idle: blink frame table; settle: entry phases)
- **Depth sorting & occlusion (FS-4, D-038):**
  - **Draw order:** one y-sorted World node; each sprite's origin is its sort point. Long props with a `sort_line` (clearing JSON, from `export_forest.py annotate`) are built as region strips (`clearing_builder._build_strips`), each at its own sort point, with `foot_dy` in the world shader so their lighting keeps the prop's real foot.
  - **Occluders:** props at least `OCCLUDER_MIN_H` (150 px) tall, plus their crowns, use `_occ_mat` (world shader with `occluder = true`). `scripts/forest/fs_occlusion.gd` (priority 6, after ForagerAnim) sets the shader globals each frame:
    - `fs_occ0..3`, `fs_occ_foot`, `fs_occ_k`: up to 4 actor windows
    - `fs_sil_*`: the forager's current sheet, frame rect, foot and mirror, for the silhouette
  - **Debug:** F9 (`sort_debug.gd`) shows sort points, sort lines, windows and the occluders in front.
  - **Checks:** `tools/checks/check_sort.py` (offline foot audit and strips). `--fs4 [--quick]` runs the sorting probe (draw order against footprint depth on circles round every reachable prop).
- **Gathering (FS-5, D-039):**
  - **Files:**
    - `scripts/forest/fs_gathering.gd` (targeting, highlight global `fs_hl`, prompt, step-in, pick events, cluster states and lights)
    - `scripts/items/ingredient.gd` and `basket.gd`, `data/ingredients/*.tres`
    - `scripts/forest/fs_hud.gd`
  - **Animation:** `ForagerAnim` has a `harvest` state (`play_harvest`, `cancel_harvest`, the `harvest_event` signal with pop / drop / done, `hand_world`).
  - **Input:** `ForestPlayer.override_input` lets the gathering drive or lock her movement.
  - **Data:** clusters come from the clearing JSON `pick` blocks (`export_forest.py --glowcaps`). Pick-state textures are preloaded at setup.
  - **Lights:** lights at power 0 are left out of the light upload.
  - **Checks:** `check_anim.py` (harvest sheets, glowcap states) and `--fs5 [--quick]` (counts, states, lights, highlight, cancel and queue, draw order, fps).
- **Environment motion (FS-6, `scripts/forest/fs_env.gd`, `env_tuning.gd`):**
  - **One clock:** `FsEnv` advances a motion clock (frozen when motion is off: F6 switch or `--no-motion`) and sets the shader globals `fs_env` (clock, sway strength, pulse strength) and `fs_mist_move` (mist drift + density).
  - **Sway** (world shader, vertex stage): a shear that is 0 at the bottom of the quad and full at the top, so roots stay planted and the sort point never moves. Per-material `sway` (px, speed, reference height); crowns sway about their trunk join, trunks stay still. The willow's strands use `drape` instead: a fragment-stage UV offset growing down each strand, per 6 px column. `fs_sway()` in `fs_light.gdshaderinc` mixes each plant's own rhythm (phase and speed from its position) with a slow wind field and a travelling gust.
  - **Materials:** shared per (occluder, motion profile) (`clearing_builder._mat`); profiles by sprite key prefix in `ClearingBuilder.MOTION`. Blooms get matching sway/pulse (`_glow_for`). The forager has her own material pair so only her lantern glass dims.
  - **Pulses:** `pulse` (amount, period, phase, breath/flicker) on the emission; `fs_pulse_at()` derives each sprite's period and phase from its position, and `FsLighting.set_pulse` applies the same formula to the light it casts, so glow and light stay in step. FS-5's cluster dimming multiplies underneath.
  - **Sparkles:** fireflies wander (Lissajous) and blink; spores rise and fade over their cluster and stop once it is empty (`FsGathering.remaining`); ~20 cool motes drift in the moon shafts; the shafts shimmer.
  - **Lantern:** `FsLighting.set_lantern` (power and radius easing for bright ↔ dim, the spill fading out, flicker, sub-pixel jitter); the glass glow follows through the forager's `emission_k`/`glow_k`. `toggle_lantern` = L / gamepad Y.
  - **Checks:** `--fs6 [--quick]` (still with motion off, moving with it on, sway range per kind and neighbour correlation from a CPU copy of `fs_sway`, VF-B values with motion, light pulse range, lantern dim and exact restore, fireflies, spores over an emptied cluster, fps on vs off). `--fs6-shots`, and `--fixed-fps 15 -- --fs6-clips` + `tools/frames_to_gif.py`.
- **Snoutroot (FS-7, D-040, `scripts/creatures/snoutroot.gd`, `snoutroot_tuning.gd`):**
  - A `CharacterBody2D` in the y-sorted World (origin = foot), collision layer 0 / mask 1: it slides along props and the walkable edge; the forager walks through it. Priority −3 (after the player, ForagerAnim and gathering).
  - **States:** idle (sniff loops) → walk (waypoints in the home ellipse, ray-checked) → alert_in → alert (hold 0.6–1.2 s; flee if within `flee_dist` or you came `press_px` closer; calm if you're past notice + `calm_margin`) → calm / flee (nearest burrow not toward you, else dig in on the spot) → burrow → hidden (until you've been past `hide_clear` for 6–10 s) → emerge at the burrow furthest from you.
  - **Notice distance** (ground px): lerp(`notice_dim`, `notice_bright`, `FsEnv.lantern_level`), ×1.4 running, ×0.7 standing.
  - **Sprites:** one Sprite2D per kind × view (`anim/snoutroot/`, `export_snoutroot.py`), mirrored by the holder's `scale.x`; walk and flee frames are driven by ground distance (`cycle_px` = the planted foot's slide). Its own material with `rim_k` 1.6. It is the FS-4 occlusion window's creature actor; hidden underground, the window turns off.
  - **Decals:** home patch (world shader, in ActorShadows), 2 burrow props, 40 pooled track prints (multiply, fading), a dirt-puff `CPUParticles2D`.
  - **Checks:** `check_anim.py` (sheets vs JSON, frame edges, frame 0 vs the still) and `--fs7 [--quick]`; `snoutroot_rig.py --check` (rest pose = the approved still, pixel-exact on its canvas).
- **Testing (owner, 2026-12-08: keep it fast):**
  - **While iterating (about 1 minute):**
    1. `python tools/art/paintkit/export_forager_views.py --all`: repaints only the sheet sets whose poses or painter code changed (`anim/export_cache.json`), with frames spread over all cores. Unchanged: 0.3 s; one set: 1–3 min; everything (`--force`): about 7 min.
    2. `python tools/art/paintkit/check_anim.py` (0.5 s): sheet/JSON consistency, seams against the stills, edge clipping, planted-boot slide for walk and run in 8 directions (same frame logic as ForagerAnim, sampled at 240 Hz), blink tables.
    3. `godot --path game -- --fs3b3 --quick` (35 s): state switching, heel-strike timing, the threshold-jitter test, blinks, a 10 s fps check; prints PASS/FAIL.
    4. FS-4 and later: `python tools/checks/check_sort.py` (seconds) and `godot --path game -- --fs4 --quick` (30 s).
    5. FS-5 and later: `godot --path game -- --fs5 --quick` (about 25 s).
    6. FS-6 and later: `godot --path game -- --fs6 --quick` (about 30 s). Older captures that need a still scene take `--no-motion`.
    8. Whole slice: `godot --path game -- --fs8` (about 75 s), then `python tools/fs8_report.py <tag>`.
    7. FS-7 and later: `python tools/art/paintkit/export_snoutroot.py` (cached; about 50 s for everything) and `godot --path game -- --fs7 --quick` (about 35 s).
  - **Token/time budget (owner, 2026-12-09):** each probe once per change set; at the checkpoint one normal and one stress run, no A/B duplicates; older probes only when a change touches their systems.
  - **Checkpoints only:** the full probe, normal and `--stress` (30 s benchmark each), and the route movie (`--fs3b3-route` with `--write-movie`), cut into GIFs with `tools/cut_route_gifs.py`.
- **Benchmark timing:** under vsync Godot smooths `delta`, so benchmarks time frames with `Time.get_ticks_usec()`.

## 4. Project structure

```
2d_game/
  docs/                       # project documents; docs/art/approved = VF-A, VF-B
  tools/art/paintkit/         # art SOURCE (Python): paintkit2, designs*, face, forest_still*, exporters
  game/                       # Godot project
    assets/forest/{ground,props,plants,chars,creatures,fx}/   # exported PNG + _n + _e + JSON
    data/                     # Resources (.tres): ingredients, creatures …
    scenes/forest/  scenes/common/  scenes/tests/
    scripts/core/  scripts/forest/  scripts/tests/
    benchmarks/               # JSON results + screenshots per bucket
  (vx1/ assets, scenes and scripts stay as an archive until the slice replaces them)
```

## 5. Architecture principles

- **Data-driven:** ingredients, recipes, creatures and conditions are `Resource` classes saved as `.tres`.
- **Minimal autoloads:** `InputSetup` (existing), later `GameState`, `EventBus`, `SaveSystem`.
- **Scene per phase:** Forest, Prep and Market.
- **AI:** creatures and spirits use small state machines (Idle → Notice → Alert → Flee/Chase → Recover), with light and sound perception.
- **Determinism:** seeded per night.
- **Art reproducibility:** every exported asset is generated by a committed script (Art Bible §4).

## 6. Performance budget (target 60 FPS with headroom on the dev laptop)

**Target:**
- 60 FPS locked, with the **unlocked average ≥ 100 FPS** and the **1% low ≥ 75 FPS** at 1080p in the slice clearing. That leaves headroom for UI, audio, more creatures and the market.
- **Measure before compromising:** the profiler, the frame-time graph, draw calls and texture memory are recorded each bucket. A visual compromise is proposed only with a measured bottleneck.

**Starting limits (revise with data):**

| Item | Limit |
|---|---|
| Lights in the light data texture (T-3 shader loop; FS-8 revised from "≤ 16 Light2D") | ≤ 32 |
| Shadow-casting lights | ≤ 2 |
| Live particles | ≤ 400 |
| Full-screen fog/overlay layers | ≤ 3 |
| Texture memory for one clearing | ≤ 400 MB (VRAM-compressed where it does not hurt the brushwork) |
| Script time per frame | ≤ 2 ms |

**Measured (FS-8, 2026-12-09, typical play, plugged in):**

| Measure | Result |
|---|---|
| Frame rate | 163 fps average; 2× stress 111; slowest view 121 |
| Script time | 0.8 ms per frame |
| Particles | ≤ 148 |
| Lights | about 9 uploaded per frame |
| Textures | 371 MB |

- **1% low 56:** set by a periodic ~19 ms engine/driver frame every 128 frames, which the owner called minimal (slice/FS8_CHECKPOINT.md).
- **Lights limit, revised:** our lights are a shader loop over a data texture (T-3), not `Light2D`. The limit is now 32 in the data texture (`MAX_LIGHTS`); the stress tier's 19 per frame costs about 3 ms of GPU.

**Known risks on Intel UHD:**
- overdraw from large translucent sprites (mist, canopy frame, foliage)
- Compatibility-renderer 2D lights rendering in extra passes per light
- large uncompressed textures

## 7. Open technical decisions

| # | Decision | Decided in |
|---|---|---|
| D-034 | Character animation method: frames rendered from the Paintkit rig vs a Godot cut-out rig; number of painted views (5 mirrored to 8, proposed) | FS-3 |
| T-1 | Ground: **one painted plate per clearing, single texture** (decided FS-1) | ✔ FS-1 |
| T-2 | Occlusion: rect-overlap fade + silhouette (proposed) vs a shader-based fade | FS-4 |
| T-3 | Lighting: **VF-B grade in custom canvas shaders with a light data texture** (decided FS-1, replaces the proposed Light2D approach; see §3) | ✔ FS-1, re-checked in FS-6 |
| T-4 | Bloom: **pre-blurred per-sprite glow, additive child sprite** (decided FS-1) | ✔ FS-1 |
| T-5 | Textures: **lossless** for now (134 MB in FS-1) | ✔ FS-1, revisit FS-8 |
| D-007 (rest) | Market camera framing | Market phase |

## 8. Testing, deployment, version control

- **Testing:** GUT for logic once the game has data; headless runs; the benchmark recorder (`scripts/tests/benchmark_recorder.gd`) is reused for each bucket's performance capture.
- **Deployment:** Windows first; Steam via GodotSteam later; itch.io private builds for playtests.
- **Version control:** Git (remote `ethan-tooms/MagicForest2D`). Commits only with the owner's go-ahead. Git LFS once art volume grows.
