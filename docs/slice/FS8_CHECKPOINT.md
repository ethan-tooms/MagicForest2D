# FS-8 checkpoint: performance validation & slice capture

**Status:** **Accepted by the owner 2026-12-09.** This was the last forest-slice bucket; its acceptance makes the slice the production standard (slice/SLICE_STANDARD.md). The 128-frame hitch stays recorded as a known engine/driver issue, not a blocker.

## Run it
- `godot --path game -- --fs8 [--stress] [--tag=name]`: the "typical play" route, scripted, about 73 s. The report goes to `game/benchmarks/fs8_<tag>.json`, and `python tools/fs8_report.py <tag>` draws the frame-time graph.
- `godot --path game -- --fs8-sweep`: the camera visits 35 framings across everything the player can reach, then runs 30 s at the slowest.
- `godot --path game --write-movie docs/slice/fs8/movie/fs8_playthrough.avi --fixed-fps 30 -- --fs8-movie`: the movie and screenshots.
- `python tools/fs8_memory.py`: texture memory by asset group.

**The route:**
1. Look round at the start.
2. Pick the shrine-side glowcaps.
3. Walk behind the shrine and run behind the log (occlusion).
4. Pick the willow glowcaps.
5. Snoutroot: approach with the lantern bright (it freezes), back off (it calms), dim the lantern and creep up, press on (it flees and burrows).
6. Pick the patch glowcaps.
7. Walk away until it comes back up.
8. Stroll past the mushroom tree, the willow, the stump and the west edge (part of it with the lantern dim), and back to the start.

All 12 caps get picked. The only teleport is at the start.

## What to look at

| File | What it shows |
|---|---|
| `fs8/movie/fs8_playthrough.avi` | The whole route at 1080p, 30 fps, 94 s (local only, not in git) |
| `fs8/fs8_look.gif`, `fs8_pick_willow_caps.gif`, `fs8_snoutroot_bright_approach.gif`, `fs8_snoutroot_dim_creep.gif`, `fs8_snoutroot_press_on.gif` | Highlights, cut from the movie (15 fps) |
| `fs8/fs8_01_look.png` … `fs8_07_end.png` | 7 full-size screenshots from the route |
| `fs8/fs8_frametime_plugged.png`, `_plugged_stress.png` | Frame-time graphs (blue = worst per column, white = mean, orange = script) |

## Results (plugged in, 1080p, one session, back to back)

| Target (Tech Architecture §6) | Typical play | 2× stress | Slowest view (30 s) | Result |
|---|---|---|---|---|
| Average ≥ 100 fps | **163.3** | 111.0 | **120.7** | ✔ |
| 1% low ≥ 75 fps | 55.6 | 38.4 | 43.0 | ✘ (see below) |
| Script ≤ 2 ms / frame | **0.80** avg (max 14.9, one frame) | 1.17 | – | ✔ |
| Live particles ≤ 400 | **148** max | 285 | – | ✔ |
| Texture memory ≤ 400 MB | **371** (Godot's monitor) | – | – | ✔ |
| Stress ≥ 60 fps average | – | **111.0** | – | ✔ |

**Other figures:**

| Measure | Value |
|---|---|
| Draw calls | about 204 per frame (stress 286) |
| Lights uploaded | about 9 per frame (stress 19) |
| Render time | CPU 1.25 ms, GPU 5.7 ms |
| Video memory | 412 MB |
| Slowest view | camera at (−192, −384), the north-west trees, 117 fps in the sweep |

**The 1% low:**
- **Pattern:** one frame of about 19 ms (15.7–23 ms) every **128 frames**, at a fixed frame interval. It happens even when the forager stands still at the start.
- **What it does to the numbers:** it's 0.7% of frames, so it sets the 1% low.
- **Ruled out:** my own measurements (a run without them was identical) and the per-frame light upload (a run without it was identical). Nothing in our scripts runs every 128 frames, so it's probably the engine or the Intel driver.
- **Stopped at your request** (you said it's minimal), so it's recorded here and not fixed.
- **At 60 fps vsync**, it would be about one late frame every 2 s.
- **Other frames over 25 ms:** 3 on the route, all in the first 4 s.

**Your call:**
- treat the §6 1% low target as met apart from this periodic hitch, or
- keep it open as a known issue for later

**Not run:**
- **Battery:** skipped at your request.
- **Fixes:** none were needed. Every other target was met, so no code or visuals changed for performance.

## Texture memory by group (files as RGBA8 in VRAM)

| Group | MB |
|---|---|
| ground, fx, atmosphere | 59.3 |
| forager: run | 45.2 |
| forager: idle | 33.6 |
| forager: settle | 31.9 |
| forager: walk | 29.5 |
| forager: harvest | 22.9 |
| world sprites: colour | 20.0 |
| world sprites: normal | 20.0 |
| snoutroot (sheets, burrow, home patch, tracks) | 18.7 |
| debug only (reference image) | 7.9 |
| world sprites: bloom | 5.6 |
| world sprites: emission | 4.5 |
| forager: views | 2.0 |
| ui | 0.0 |
| **Total (excluding debug)** | **293.2** |

Godot's in-game monitor shows **371 MB**: the files above plus the engine's render targets and the debug reference image. That's inside the 400 MB limit.

**Easy savings if ever needed:**
- leave out the debug reference (8 MB)
- the forager's settle sheets could share the walk frames (32 MB)

Neither is planned.

## Deviations from the plan
- **Length:** the movie is 94 s rather than 2–3 minutes. The route covers every system once, plus a stroll, and a longer loop would only repeat it.
- **Screenshots:** 7 instead of 8 (the mushroom-tree shot didn't trigger on its short leg; the end shot covers that area).
- **The spike look and the battery run** were both stopped or skipped by you.
