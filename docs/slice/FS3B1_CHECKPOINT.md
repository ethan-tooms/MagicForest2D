# FS-3b-1 checkpoint: forager view design keys

**Status:** **Accepted as is** (owner, 2026-12-08), including the profile face as drawn. Nothing is animated yet. FS-3b-2 (animation) is planned after you approve these designs.

**Decisions in force:** D-034 = A (rendered frames); D-037: SE is redrawn properly, and W/SW/NW mirror E/SE/NE with the lantern light set per direction.

## What to look at

| File | What it shows |
|---|---|
| `fs3b/fs3b_turnaround.png` | All 8 directions, large, on one ground line (green). Orange circles mark the lantern glass the light will follow. |
| `fs3b/fs3b_turnaround_1x.png` | The same at gameplay size (1×, shown ×3, nearest-neighbour). Made the same way as the game textures. |
| `fs3b/fs3b_profile_face.png` | Faces for S, SE, E: large (left) and at 1× (right, ×4). |
| `fs3b/fs3b_clearing.png` | All 8 standing in the clearing, lit by the game's shaders (1920×1080). |
| `fs3b/fs3b_clearing_close.png` | Each figure from that frame, cropped at 1× and shown ×3. |

**Re-run:**
- `python tools/art/paintkit/export_forager_views.py` (about 2 min)
- `godot --path game -- --fs3b-views`

## Views

| View | How it's made |
|---|---|
| S | The approved sprite, unchanged |
| SE | **Redrawn** (option b):<br>• its own 3/4 head: the hood turns with her (seam and patch slide round), the near cheek is wider, the far eye narrows against the outline, the nose and mouth move to the far side<br>• boots and cloak in 3/4, the apron turned off-centre, the basket strap over the near shoulder<br>• the near arm hangs; the far arm reaches forward to the staff |
| E | New profile:<br>• the hood from the side, with its tip trailing back<br>• face A in profile (brow, one heavy-lidded eye, button nose breaking the line, mouth corner, freckles)<br>• the apron as a sliver down her front, the basket at her back, the staff and lantern ahead |
| NE | From behind, turned right: the hood seam slides round, a sliver of cheek and the nose tip show past the hood, the basket on her back, the staff arm reaching ahead |
| N | Full back:<br>• the hood seam with cross-stitches and the patch (from the existing back-of-hood painter)<br>• the cloak back with its grimy hem and boot heels<br>• the staff and lantern to the side, the basket slung on her right |
| W, SW, NW | E, SE, NE mirrored with `scale.x = -1`. The world shader already flips the normals (checked in the clearing shot). |

**Kept the same in every view:**
- the canvas (236×266 units), foot point and head size
- the palette, materials, outline weight and per-part seeds

The turnaround shows one height and one ground line.

**Lantern glass offset from the foot (1× px), which the light will use in FS-3b-2:**

| Direction | Painted view | Lantern (x, y) |
|---|---|---|
| S | S | (43.0, -90.5) |
| SE | SE | (46.2, -90.5) |
| E | E | (32.8, -91.6) |
| NE | NE | (42.4, -90.5) |
| N | N | (-43.0, -90.5) |
| NW | NE mirrored | (-42.4, -90.5) |
| W | E mirrored | (-32.8, -91.6) |
| SW | SE mirrored | (-46.2, -90.5) |

## Against the acceptance criteria

1. **On-model:** same proportions, height, foot point, palette and materials in every view. Yes, see the turnaround.
2. **Face A readable at 1×:**
   - S: yes.
   - SE: yes. Brow, eyes, nose and mouth read, and the turn reads.
   - **E: only partly.** Large, the profile is clearly face A. At 1× the face is small inside the dark hood opening, so the eye reads as a dark dot and the nose tip carries most of it. **Your call.** My suggestion is to bring the face further forward out of the hood and make the eye larger in profile. That's a quick change if you want it.
   - NE: the cheek and nose tip glimpse reads, but it's small.
3. **Silhouette reads at 1×:** the hood tip, bell, staff, lantern and basket identify her from every side. Yes.
4. **Turnaround lines up and lantern recorded per direction:** yes (table above).
5. **Your approval of each view:** accepted as is, 2026-12-08.

## Deviations and notes

- **Lantern hand:** in E, NE and N the staff is still in her left hand. From the side and back that puts it ahead or to her left, as the body allows. Mirroring swaps the hand in W/SW/NW, which D-037 accepts.
- **Ladle:** in N and NE it's hidden by the cloak, as it would be. The pouches show only in front and side views.
- **No contact-shadow change:** the clearing capture uses the existing player shadow under each figure. Per-view shadows are FS-3b-2 if needed.
- **Each still has its own lantern glow** (emission + glow sprite), but the lantern's point light still sits at the hidden player's position. Per-direction light offsets are part of FS-3b-2.
- **New code:**
  - `tools/art/paintkit/forager_views.py`: the view painters
  - `tools/art/paintkit/export_forager_views.py`: the exporter and review sheets
  - `game/scripts/forest/fs3b_capture.gd` and the `--fs3b-views` hookup in `clearing_builder.gd`
  - new game assets in `game/assets/forest/clearing_01/anim/views/`, not used in play yet

## Next

You approve or adjust each view and decide on the profile face. Then I plan FS-3b-2 (idle, walk and run in 5 views; 8-way switching with hysteresis; the lantern light per direction) for your approval.
