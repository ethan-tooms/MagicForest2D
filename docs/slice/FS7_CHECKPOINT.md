# FS-7 checkpoint: snoutroot movement & behaviour

**Status:** awaiting owner review (2026-12-09).

## Run it

`godot --path game`. The snoutroot lives on the pale patch south-east of the start.
- **Watch it:** it wanders its patch, stops to sniff (feelers twitch, nose dips) and walks on, leaving fading root-toed tracks.
- **Approach it with the lantern bright:** at about 260 ground px it freezes low, ears and crop sprouts up, eyes wide, facing you.
  - Back off and it calms down and goes back to sniffing.
  - Keep coming (or get within about 110) and it bounds to the nearer burrow that isn't toward you and digs in with a dirt puff.
- **Dim the lantern (L / Y):** it doesn't notice you until about 150. Running makes it notice you from further away (×1.4), and standing still lets you get closer (×0.7).
- **Walk well away (about 400+) for 6–10 s:** it emerges at the burrow furthest from you, shakes off and wanders again.
- **F9:** its notice ring, home range, burrows and state. **F6:** a "Snoutroot" section with every distance and time.

## What to look at

| File | What it shows |
|---|---|
| `fs7/fs7_views.png` | The approved still, then the rest pose and the alert in the 3 painted views (W side, SW 3/4 front, NW 3/4 back; E / SE / NE are mirrors), 3× |
| `fs7/fs7_behaviour.gif` | The probe's sequence: wander, bright approach → alert → back off → calm, dim approach, press on → flee → burrow, leave → emerge (half size, 7.5 fps) |

**Re-run:**
- `python tools/art/paintkit/snoutroot_rig.py --check`
- `python tools/art/paintkit/export_snoutroot.py [--props]` (cached)
- `python tools/art/paintkit/check_anim.py`
- `godot --path game -- --fs7 --quick` (about 35 s)
- `godot --path game --fixed-fps 15 -- --fs7-clip`, then `python tools/frames_to_gif.py --dir fs7 --width 380 --step 2`

## What was built
- **Posable painter** (`snoutroot_rig.py`): `designs2.snoutroot` variant B with pose controls (body lift and crouch, 4 legs, feelers, snout, crop sprouts, ears, eyes, tail, burrow depth) and a view turn. On the approved canvas its rest pose equals the approved still pixel for pixel.
- **Shared canvas:** all animation frames share one canvas with headroom, like the forager's, because the raised ears and the turned views' feet didn't fit the still's tight canvas. That re-rolls the brush grain, so in game the still is replaced by idle frame 0: the same design, silhouette overlap 0.994, mean colour difference 6.6/255.
- **Animations** for 3 views (mirrored to 6):

  | Animation | Frames |
  |---|---|
  | Idle sniff | 16 |
  | Walk | 12 per cycle, distance-driven |
  | Alert | 6, then held |
  | Flee | 8 per cycle, distance-driven |
  | Burrow | 14 |
  | Emerge | 18 (with a shake-off) |

  Colour and normal maps. 18.8 MB including the props.
- **Behaviour** (`scripts/creatures/snoutroot.gd`) as planned, with `SnoutrootTuning` (F6) and the F9 overlay. It's light-shy (D-040): the dim lantern is FS-6's first gameplay use.
- **Home patch, 2 burrow mounds, tracks and dirt puffs.** The moon rim on the snoutroot is 1.6× the props'.
- **Occlusion:** the moving snoutroot is the FS-4 see-through window's creature actor. The window switches off while it's underground.

## Results

| Check | Result |
|---|---|
| Rest pose = approved still (rig, approved canvas) | max difference 0 |
| check_anim (snoutroot sheets, frame edges, frame 0 vs the still) | ALL PASS |
| Wanders: walks and sniffs | yes |
| Notice distance | bright 260, dim 150 ground px (targets 260 / 150) |
| Backs off → calms | alert → calm → idle |
| Presses on → flee → burrow | yes, at a burrow |
| Tracks | 11 prints showing after the flee, fading over 8 s |
| Emerges at a burrow once you've gone | 0.0 px from the burrow |
| Inside a prop or past the edge | 0 of 3,056 frames |
| Stays near its home range | max 1.34× the home ellipse (including the flee to a burrow) |
| FS-4 sorting probe (normal and stress) | 0 errors |

The probe shortens the time underground to 1.5–2 s to save time. In play it's 6–10 s.

**Performance (FS-4 route):**

| Run | FS-7 | FS-6 checkpoint |
|---|---|---|
| Normal | 166.8 fps | 148.5 fps |
| Stress 2× | 124.6 fps | 122.6 fps |

The snoutroot adds no measurable cost; FS-7's normal run is even higher than FS-6's, because the machine varies between days.

**Not measured:** foot slide on the walk and flee is set by construction (`cycle_px` = the planted foot's slide) rather than sampled like the forager's.

## Your calls
1. Does the behaviour read without UI? (Notice → freeze → calm or flee → burrow → come back.)
2. Do the turned views (`fs7_views.png`) stay true to the approved design? The 3/4 back (NW) is the one I'd look at hardest.
3. Are the distances right? 260 / 150 notice, 110 flee, 6–10 s underground. They're all in F6.
