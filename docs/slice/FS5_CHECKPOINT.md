# FS-5 checkpoint: ingredient interaction & gathering

**Status:** built 2026-12-08, **waiting for your review**.

## Run it

`godot --path game`, then walk up to a glowcap cluster: the shrine-side one is closest to the start, one is south of the log, and the flat-capped one is under the willow.
- When you're in range, the cluster gets a warm amber rim and a few warm motes, and an **E** prompt appears (**A** on a gamepad).
- Press E: she steps in, turns side-on, crouches, tugs, pops a cap and drops it into her basket. The counter in the top left goes up.
- Hold E or tap it again during a pick to queue the next cap. Moving during the step-in or the first 0.2 s cancels the pick.
- F9 also shows each cluster's range, the stand point and the current target.
- F6 has `show_prompt` and the range sliders.

## What to look at

| File | What it shows |
|---|---|
| `fs5/fs5_pick_sequence.png` | One pick in game, 8 moments: wind-up, crouch, reach, tug, pop, lift, drop, recover |
| `fs5/fs5_glowcap_31/32/33.gif` | In game, 2× zoom: she walks up and picks each cluster empty (15 fps) |
| `fs5/fs5_highlight.png` | Each cluster in range: highlight and prompt, colour (left) and greyscale (right) |
| `fs5/movie/fs5_route.avi` | The whole gathering route (local only, not in git) |

**Re-run:**
- `python tools/art/paintkit/check_anim.py` (seconds)
- `godot --path game -- --fs5 --quick` (about 25 s)
- `godot --path game -- --fs5-shots`
- `python tools/art/paintkit/export_forager_views.py --all --kinds=harvest` (about 65 s)
- `python tools/art/paintkit/export_forest.py --glowcaps` (about 10 s)

## What was built

**1. Glowcap pick states** (`designs2.glowcaps`, `export_forest.py --glowcaps`)
- **Picking:** each of the 12 caps can be picked on its own. A picked cap leaves a **cut stub**: a short pale stem, a cream cut face and torn moss.
- **States:** a cluster with n caps has n + 1 states (15 in all), picked front to back.
- **The other caps don't change:** the painter uses up a picked cap's random draws, so the remaining caps paint exactly as before. The full cluster is pixel-identical to the FS-1 sprite.
- **New flat-cap variant (C):** used for `glowcap_33`. Its caps are shorter and wider, with paler gills, in the same palette.
- **Per-cap data:** foot, cap centre, size and light share are in the clearing data. The cluster's light dims by that cap's share at each pick and goes off when the cluster is empty.

**2. Ingredient data:**
- `Ingredient` resource with id, name, icon, rarity and tags; `data/ingredients/glowcap.tres`.
- `ForestBasket` counts by id and emits `added`.

**3. Interaction** (`fs_gathering.gd`, E / gamepad A)
- **Range:** a 70 × 40 px ellipse round the next cap's foot. One target at a time, preferring the one she's facing.
- **Step-in:** she walks to the point that puts her free mitten on the cap's stem, on the camera side of the cluster, so her hand and the cap are drawn in front of it. She prefers side-on (E/W), then 3/4 from behind, then straight from behind, because side-on reads best.
- **Picking:** the wind-up can be cancelled, presses during a pick queue the next cap, and she's locked in place during the pick.

**4. In-range highlight** (the reserved interactive signal, Art Bible §5)
- **Rim:** a 2-texel lantern-amber ring plus a soft 5-texel halo round the cluster's silhouette, and a very slight warm lift. It's drawn in the world shader from one global, so it adds no extra draw, and it fades in over 0.15 s and out over 0.2 s.
- **Motes and prompt:** warm motes rise above the cluster, and the E/A prompt (a carved-wood plate with a cream glyph, placeholder) appears after 0.3 s.
- **Room for the rim:** glowcap sprites now keep an 8 px margin so the rim isn't clipped.
- **Decoration never gets any of it,** and neither does an empty cluster.

**5. Harvest animation** (FS-A06; 5 views × 16 frames, 18 fps, mirrored to 8)
- **The beats:**
  1. wind-up
  2. crouch and reach (the body lowers 20 units, knees bend, the head dips, the staff stays planted)
  3. tug (the hood tip quivers)
  4. pop (a stretch)
  5. lift over the shoulder and drop into the basket (the basket bounces)
  6. recover to the still
- **Face A:** **determined** from the reach through the tug, **pleased** from the pop. That shows in S and SE (front faces) and E (profile); NE and N carry it in the body and hood.
- **The picked cap is painted in her mitten** (glowing) from the pop to the drop, and a small teal light follows her hand.
- **Rig additions,** all additive and checked not to change any existing frame:
  - knee bend
  - expressions per pose
  - the held-cap pass
  - per-frame hand positions in the sheet JSON
- **Export cache:** `export_forager_views.py --rehash` repaints one frame of every existing set and confirms it's identical before marking the cache current. All 20 sets showed a max difference of 0.

**6. The pop moment:**
- On the pop frame (9): the cluster swaps to its next state, its light dims, and teal spores puff from the stub.
- On the drop frame (12): the count goes up.

**7. HUD:** top left, a painted glowcap icon and "× N" on a wood plate (placeholder style and font). The number pops and the icon flashes teal on each pick. The basket gets a faint teal glow that grows with the count, capped at 0.18.

**8. Lighting:** lights at power 0 (an empty cluster, nothing in her hand) are left out of the shader's loop, so the two new lights cost nothing when they're off.

## Against the acceptance criteria

**1. Interactive vs decorative: met** (the probe), plus **your call** on the look.
- The highlight was on a glowcap cluster in every highlighted frame, never on decoration, and never on an empty cluster.
- In `fs5_highlight.png` the amber rim and halo outline only the target. In greyscale it reads as a bright edge round the cluster.

**2. Responsive: met; your call when you play.**
- The step-in starts on the press. The pop lands 0.505 s after the harvest starts.
- The longest press-to-pop, including a step-in, was 0.975 s.

**3. The animation reads: your call.**
- All 12 harvests showed all 16 frames.
- Her position moved 0.0 px during picks, and the boots are planted in the poses.
- The last frame is pixel-identical to the still (`check_anim`).

**4. States are correct: met.** 12 picks, basket 12, every cluster light at 0, and empty clusters were never targeted.
- `check_anim` confirms every state removes exactly the picked caps.
- The probe also tested a step-in cancel and 9 queued picks.

**5. No sorting errors: met.** The FS-4 probe found 0 errors on its full route (9782 checks). During picks she was in front of the cluster in all 1931 harvest frames.

**6. Performance held: met.** FS-4's route, this build against the FS-4 build:

| Run | FS-5 build | FS-4 build | GPU (FS-5 / FS-4) |
|---|---|---|---|
| Normal | 179.7 / 129.9 FPS / 11.3 ms | 181.6 / 135.9 FPS / 10.43 ms | 4.87 / 4.78 ms |
| Stress | 130.8 / 105.7 FPS / 10.79 ms | 128.5 / 100.6 FPS / 12.27 ms | 6.95 / 6.94 ms |

The gathering route itself: normal 177.6 fps average, stress 133.5.

**Texture memory:** about 25 MB more. The harvest sheets are 22.9 MB, the glowcap states 1.8 MB.

**7. Your approval:** pending.

## Known issue (you said to leave it)

There are a few one-off frame spikes of 30–45 ms during gathering. One is right after the scene loads, and one on harvest frame 4 of the third pick at the first two clusters.
- **What it isn't:** I ruled out the spores, the lights, the state swap and first-draw texture upload.
- **What it does to the numbers:** the average stays about 175 fps. The 1% low on the gathering route is 78 (normal) and 103 (stress).
- Worth a look in FS-8 (performance validation).

## Deviations

1. **The step-in can be longer than 40 px:** she always picks from the camera side of the cluster so the cap in her hand isn't hidden. If you press E from behind a cluster, she walks round it.
2. **She prefers to pick side-on:** from behind (facing north), the reach and the cap were hard to read.
3. **The motes are small:** 5 warm specks. The rim carries the signal. They're easy to make bigger if you want them to be part of it.

## Next

You review. FS-6 (environmental animation & lighting) is next, planned in full first.
