# Skeletal rig pipeline (G-4 rev 3)

The owner's direction: every character gets a real skeleton rig built from a part sheet, not an animated painting. This doc covers the pipeline, proved on the forager. It animates by the rules in `ANIMATION_RESEARCH.md`.

- GIF for the quality gate: `docs/art/anim/forager_rig.gif`, 400 px wide, 30 fps, about 21 s. It runs idle → walk → stop → pleased → carry → carry walk → set down → back-view walk → idle.
- Still: `docs/art/anim/forager_rig_sheet.png`. It shows every cut part on a checker (so any halo shows) beside the assembled rest pose with its joints.
- Not wired into the market or the forest yet. That waits for the owner's OK on the GIF.

## The four pieces

| Step | File | What it does |
|---|---|---|
| Cut | `tools/art/cut_rig.py <sheet> <spec> <out>` + `tools/art/rig_cuts/<name>.json` | Cuts the part sheet into trimmed transparent PNGs. It removes the background and un-mixes it from soft edges (no navy halo), and fills enclosed shading. It writes `parts.json`, which records each part's sheet origin and scale, so joints can be read straight off the sheet. |
| Rig | `game/data/rigs/<name>.json` | Bones, parts, draw order, overlay groups, views and springs (format below). |
| Clips | `game/data/rigs/clips/<library>.json` | Pose keys, shared by every rig that uses the same bone names. `humanoid.json` covers the forager, Vessa and the villagers. |
| Runtime | `game/scripts/rig/rig2d.gd` (class `Rig2D`) | Builds the Skeleton2D/Bone2D hierarchy and parts from the JSON, then plays clips, springs and overlays. |

Recording: `tools/art/record_rig.sh <frames_dir> <out.gif>` plays `scenes/rig/rig_showcase.tscn` through Godot's movie maker at a fixed 30 fps.
- The window sits off-screen at `--position -10000,-10000`, so nothing pops up.
- A temporary `game/override.cfg`, deleted after the run, makes the window exactly the 480×520 stage.
- Add `--rest` for the rest-pose still, and `-- --rig <name>` for another character.
- `tools/art/frames_to_gif.py` encodes with one shared palette and delta frames (unchanged pixels are transparent). That makes the GIF about 3× smaller than full frames, at true 30 fps (3,3,4 cs delays).
- `tools/art/rig_sheet.py` makes the contact sheet.

## Runtime structure (`Rig2D`)

```
Rig2D (Node2D, origin = between the feet)
  Body (Node2D; scale.x = -1 when mirrored)
    Skeleton (Skeleton2D) -> Bone2D tree, rest pose kept in Bone2D.rest
    Parts (Node2D) -> one node per part, in draw order
       rigid part  = holder Node2D driven by a RemoteTransform2D on its bone (Godot's cutout setup)
       skinned part = Polygon2D grid mesh weighted to Skeleton2D bones (native 2D skinning, works in GL Compatibility)
```

Every frame, bones are posed in hierarchy order:

1. **Clip pose.** Keyed rotation, offset and volume-keeping squash, as offsets from the rest pose. Keys ease pose to pose. Each track has its own `lag`, so no two parts start or stop together. `play()` crossfades between clips.
2. **Springs.** They are simulated in world space (`Spring2`), so they react to the body, to the rig moving, and to `ground_velocity` while walking in place. The result is converted back to the parent's space, so a mirrored body works too.
   - `jiggle`: drag and follow-through as a rotation (hood tip, basket).
   - `pendulum`: hangs under gravity (bell, lantern).
   - `lag`: a trailing offset (cloak hem, carried dish).
3. **Overlays.** Groups of parts are swapped by state: eyes open/half/closed/happy, mittens fist/open, lantern on/off. A seeded auto-blink plays half → closed → half every 2.2–5 s, unless a clip keys the eyes.

API:
- `setup(name)`
- `play(clip, blend = clip default)`
- `set_facing(view, mirror)`
- `set_overlay(group, state)`
- `attach_prop(texture, bone, pivot, scale, z, name, region)` / `detach_prop(name)`
- `nudge(bone, impulse)`
- `ground_velocity`
- Signals: `clip_event(name)` (for example "takeoff" and "land") and `clip_finished(name)`.

## Rig JSON format

```jsonc
{
 "name": "forager",
 "parts_dir": "res://assets/rigs/forager",      // the cut PNGs + parts.json
 "ref_origin": [846, 555],                       // sheet px between the feet in the assembled FRONT reference
 "clips": ["humanoid"],                          // clip libraries (data/rigs/clips/*.json); "clip_overrides" adds/replaces
 "auto_blink": {"group": "eyes", "open": "open", "steps": [["half", 0.034], ["closed", 0.067], ["half", 0.05]], "every": [2.2, 5.0]},
 "bones": [ {"name": "chest", "parent": "hips", "ref": [846, 368]} ],      // joint read off the front reference
 "parts": [ {"name": "arm_l", "tex": "arm_l", "bone": "arm_l",
             "sheet_pivot": [413, 283],          // the sheet px (on the part as painted) that sits on the joint
             "z": 6, "scale": 1.0, "rot": 0, "flip": false,
             "view": "front",                    // only in this view (omit = all views)
             "group": "hand_l", "state": "fist", // overlay: shown when group hand_l is "fist"
             "skin": {"mode": "chain", "bones": ["arm_l", "elbow_l"], "blend": 16, "step": 6} } ],
 "groups": {"eyes": "open"},                     // starting overlay states
 "views": {"back": {"mirror": true, "z": {"basket": 12}, "bone_offset": {"basket": [58, 34]}, "part_scale": {"basket": 0.74}}},
 "springs": [ {"bone": "hood_tip", "mode": "jiggle", "freq": 2.9, "damp": 0.3, "limit": 24} ]
}
```

- **Bones** use `ref` positions in the front reference's sheet pixels, so placing a joint is reading a pixel off the painting. Rest rotation is 0: parts hang as painted.
- **Skins** come in two modes:
  - `chain`: weight moves along a line of bones across each joint over `blend` px (an arm and elbow, a torso bending between chest and hips).
  - `radial`: everything rides `base`, except within r px of each listed bone's segment (a hood's floppy tip, an ear, a tail).
  - The mesh is a grid every `step` px over the painted pixels.
- **Draw order** is `z` per part. A view can override it, and so can a clip's `z` keys (for example arms over the scarf while cheering). Clip z keys reset when the next clip starts.
- **Spring settings**: `freq` (Hz), `damp` (1 = no overshoot), `limit` (degrees, or px for lag), `len` (tip length if the bone has no child), and `gain`.

## Clip format (`data/rigs/clips/*.json`)

```jsonc
"walk": {"len": 0.72, "loop": true, "blend": 0.12,
  "set": {"hand_l": "fist", "lantern": "on"},     // overlay states on entry
  "groups": {"eyes": [[0.12, "happy"], [1.0, "open"]]},   // keyed overlay swaps
  "z": {"open_l": [[0, 10]]},                    // keyed draw order
  "events": [[0.48, "land"]],
  "next": "idle",                                // non-looping clips go here when done
  "base": "walk", "drop": ["arm_l"],             // inherit another clip's tracks, override some
  "tracks": {"hips": {"pos": [[0, 0, 1], [0.09, -1.8, 4.5, "out"]], "rot": [[0, 0], [0.18, 2.6]], "lag": 0.0},
             "chest": {"sq": [[0, 1.0], [0.09, 0.972, "out"]]}}}
```

- Values are offsets from rest. Positive rotation is clockwise on screen.
- `sq` is volume-keeping squash: scale (1/s, s).
- The ease shapes the segment starting at a key: `io` (default), `lin`, `in`, `out`, `hard` (snap into an impact) or `hold`.
- Loops wrap from the last key to the first.
- The legs hang from `root`, not `hips`, so planted feet stay put while the body bobs and sways.

### Humanoid clips (all front-view, the back view mirrors them)

| Clip | Length | What sells it |
|---|---|---|
| idle | 4.8 s loop | Two breaths (chest rises and stretches 1.8%, shoulders lift). One slow weight shift from hip to hip with the chest countering. The head lags the chest by 0.2 s. The arms lag 0.16 s and 0.21 s, deliberately unequal. Random half → closed → half blinks. The loop is seamless (keys wrap). |
| walk | 0.72 s loop (2 steps) | Contact, down, passing, up. The body bob (down on the step, up on passing) has hard-ish landings. The hips sway over the planted foot and drop on the swing side, and the chest counter-rotates 0.05 s later. The swing foot lifts 13.5 px and the planted foot slides back linearly. The arms swing against the legs, with elbow and hand drag lagging 0.05–0.13 s. Her lantern side swings less and steps a little heavier (no twinning). The springs carry the hood tip, bell, lantern, basket and cloak hem. |
| carry | 2.4 s loop | The open mittens come up under the dish with elbows out and the dish on top. It breathes, and the dish rides a lag spring (wobble). The lantern is stowed. |
| carry_walk | walk base | The walk legs and body with the carry arms (small counter-bob), so the dish bobs with the step. |
| pleased | 1.25 s → idle | Anticipation crouch (squash 0.9), takeoff stretch, a 17 px hop. The left arm goes up first and the right follows (no twinning), opening into "yay" mittens. Happy eyes, a hard landing squash of 0.88, then a settle. The lantern and hood tip react on their own springs. |

## Adding a character

1. **Generate the part sheet** (prompts 49–53). Then write `tools/art/rig_cuts/<name>.json`: one entry per part with a `box` on the sheet, plus `scale` if the parts row is drawn at a different size from the assembled reference. Use `keep`/`erase` polygons only where parts touch. Run `cut_rig.py` into `game/assets/rigs/<name>/` and check the contact sheet for halos.
2. **Write `game/data/rigs/<name>.json`.** Read each joint's position off the assembled front view (`ref`), and each part's joint point off its piece on the sheet (`sheet_pivot`). Then set z, groups and springs.
3. **Pick clips.** Use the humanoid bone names to get idle, walk, carry and pleased for free. Otherwise add a clip library (`clips/spirit_hop.json`, `clips/warden.json`, …).
4. **Record.** Run `tools/art/record_rig.sh <dir> <out.gif> --rig <name>`.

No code changes are needed. A new part or bone is data.

### What each sheet must contain (check prompts 49–53 against this)

**General rules:**
- Every part sits apart on flat background.
- All parts are at the scale of the assembled reference.
- Joints are drawn with rounded overlapping ends.
- There's an assembled **front** view in a neutral rest pose (joints are read from it) plus a three-quarter view (for the next views).
- Torsos have **no arms painted on**. The forager's torso had its sleeves and a mitten painted on, and they had to be cut away by hand.
- Glows (lantern, candle flame) are separate pieces.

**The pivot to read for each part** (sheet px):
- **head**: the neck point at the chin's base. The face and any hood or hair-front are cut on the same head bone.
- **torso**: the belt/waist centre (chest bone); the hips are just below.
- **upper arm**: the shoulder, inside the rounded top. **Forearm**: the elbow. **Hand**: the wrist, inside the cuff, so the hand tucks under.
- **leg**: the hip, at the top of the leg under the coat hem. **Foot**: the ankle, if the foot is separate.
- **anything floppy** (ear, hood tip, tail, moss mantle, tongue): its root, plus 2–3 bones along it.
- **held props**: the grip point.

**Overlays**: eyes open/half/closed (the forager's lids are painted by code: `lids` in the cut spec), mouth shapes, and hand states (open/grip/holding).

| Character | Prompt | Bones the rig needs | Clip library |
|---|---|---|---|
| Vessa, villagers | 52, 53 | The humanoid names: root, hips, chest, head, arm/elbow/hand ×2, leg ×2 (+ foot), prop. Upper arm and forearm come as two pieces (rigid on arm and elbow), or one sleeve skinned as a chain. Apron: 2 pieces on chest/hips, or one skinned chain. Hair-front and back on head; the hairpin on a jiggle spring. | humanoid: works as-is (sit and eat clips still to add) |
| Pim | 49 | root, body, head, ear_l/r ×3 bones each (radial skin, light springs: freq ~4, damp ~0.45), arms, hands, legs, sack (pendulum). One whole ear piece skinned to 3 bones bends better than 3 segment pieces (no seams), but segments also work as rigid parts. | new: `spirit_hop` (quick arcs, landing squash) |
| Tallowtoad | 50 | root, body, head, jaw, tongue ×3, front legs ×2 bones, back legs ×3 bones, candle_n with flame_n on a jiggle spring each (flames lag on hops) | new: `toad` (anticipation squash, stretch, hard landing) |
| Hushwarden | 51 | root, lower body, upper body, neck, head, jaw, antlers, moss ×3 (lag springs, heavy: freq ~1.5, damp ~0.9), arms, hands, legs ×3, hat | new: `warden` (long slow arcs, small low-frequency bob) |

## Critic notes (the forager rig as it stands)

**Good**
- A real skeleton: 22 Bone2D bones, 6 skinned meshes (hood, back hood, cloak, torso, both arms; 5 in any one view) on native Skeleton2D deform, and rigid parts on RemoteTransform2D.
- The elbows bend without gaps or popping.
- The hood tip flops through the mesh with no seam.
- Nothing moves in lockstep: every track has its own lag, the arms differ, and the lantern side is heavier.
- Secondary motion runs on springs, not keys, so it works across every clip. You can see it settle after the stop, after the hop landing, and when the dish is lifted.
- The pleased beat reads at a glance: crouch, hop, "yay", landing squash.

**Still weak**
- **Front and back only.** The sheet has no side or three-quarter torso, so there are no diagonal views yet. The 3/4 leg pair is cut but unused. The forest's 8 directions need a 3/4 torso, a head and a hood.
- **The face can't turn.** The face and hood are cut from the front reference as one unit (the only way to get the hood framing the face). Head motion is tilt and bob only.
- **The walk is a front-view treadmill.** In front view the feet travel mostly in depth, so the stride reads as marching. It looks right walking down-screen, less so sideways.
- **Mittens dominate.** They're as large as the sheet draws them, so the short sleeve arms mostly hide behind them in idle and walk. That's true to the design, but the arm swing reads small.
- **Painted, not owner, art.**
  - The blink, half-lid and happy-eye overlays are drawn by `cut_rig.py` (soft skin patch plus an ink line). They read cleanly at game size, but they're generic. A painted overlay from the owner would beat them.
  - The scarf overlay and the torso's left edge (scarf tail over a cut sleeve) were cut by hand-drawn polygons. Up close that edge is busy.
- **Hidden scraps.**
  - The face part carries a ragged bleed under the hood. You can't see it in the assembled character, only on the contact sheet.
  - The back hood has a small dark notch at the neck.
- **Set-down is a fade.** It needs a real "place on the counter" clip once the stall counter exists.
- **No sit or eat clips yet.** The customers need them.

**Open checks before wiring it in**
- In-game scale: the rig is about 410 px tall at 1:1, while the forest forager is drawn much smaller. The motion amplitudes (breath 1.8 px, bob 4 px) need a look at the real camera zoom.
- Lighting: not hooked up. The game's lit material would be set on the Parts node, with the parts using their parent's material.
- Cost: five skinned meshes of a few hundred vertices each per character, deformed on the GPU. Not profiled with 8 seats full.
