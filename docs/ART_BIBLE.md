# Night Market Forager — Art Bible

> **2026-12-11: new style adopted (D-047).** The owner's generated designs replace the painterly VF-A/VF-B look below. The source of truth is now:
> - the style block in `docs/art/ASSET_PROMPTS.md`
> - the keeper images in `docs/art/generated/`
>
> The forager keeps her design (hood, bell, scarf, patched cloak, basket, lantern staff), now with the anime-ish face, which fits this style.
>
> **Process:** a first pass of every asset as generated, then a second pass with the critic's fixes:
> - a world-specific hook per character
> - Vessa redesigned away from a cultural cliché
> - a creepier Pim
> - light value accents for readability at 130 px
> - clean flat texture
> - true turnarounds
>
> **Kit sample (2026-12-12):** the Glowcap Hollow sheet is cut into 20 sprites (`tools/art/cut_kit.py` → `game/assets/kit/hollow/`) and used in the Hollow clearings with `--kit`; screenshots in `docs/art/kit_sample/`. A sample, not the art bucket.
>
> The sections below (v3) stay as history and for their production conventions (camera, scale, the reserved amber, lighting), which still apply.

**Status:** v3 (2026-12-08). **The visual foundation is approved (D-032).** Every new asset must match the two approved references below and the conventions in this document. Refinements that reinforce the direction are welcome; a substantially different style needs a discussion with the owner first. *v2 (candidate pipelines) and v1 (side-view pixel art) are superseded.*

---

## 0. Approved visual foundation (D-032)

| Ref | File | What it fixes |
|---|---|---|
| **VF-A · Forager character** | `docs/art/approved/VF-A_forager_character.png` | Silhouette and clothing; **face A** with its 8 expressions, blinks and back of head; proportions; palette; painterly rendering |
| **VF-B · Forest environment** | `docs/art/approved/VF-B_forest_environment.png` (greyscale: `..._grey.png`) | Atmosphere, lighting approach, forest palette, environmental rendering, vegetation, landmarks and glowing plants |

Generators (exact recipes, reproducible):
- VF-A: `tools/art/paintkit/build_face_final.py`, which uses `face.py` (face rig, direction "A") and `designs2.forager_front("B", head_fn=...)`
- VF-B: `tools/art/paintkit/forest_still2.py`, which uses `designs2.py` and `designs3.py`

Background and history: `docs/vx1/r/CHECKIN_F.md`, `CHECKIN_G.md`.

**Allowed without a new approval** (D-032): better animation, material definition, environmental variety, lighting and shading, consistency, readability, and small details on existing designs. **Needs discussion first:** anything that changes the style, the character's face or proportions, the palette families or the lighting model.

## 1. Style direction (approved)

**Painterly, illustrated storybook dark fantasy, seen from a Hades-style isometric camera.**
- Painted surfaces with visible brushwork: stroke-based painting, bristle texture, broken colour.
- Ink: lost-and-found inner lines and a darker, hue-shifted silhouette line.
- Selective light: moonlight, bioluminescence and the lantern.
- Characters between Hades and Don't Starve: quirky proportions, asymmetry, organic shapes. Warm and charming, never anime and never grim. Delicious in Dungeon's warmth: fantasy ecology and food.

| Reference | We take (qualities only) | We do NOT take |
|---|---|---|
| Hades / Hades II | Isometric diorama rooms, dramatic selective light, faces built from planes, confident line weight | Designs, characters, UI, mythology, its rendering look |
| Don't Starve | Quirky proportions, asymmetry, one exaggerated signature per design, wobbly hand line | Its characters, gothic paper style, shapes |
| Cult of the Lamb (added 2026-12-09, art/REFERENCE_STUDY_COTL.md) | Expressive, readable creatures with silhouette first and faces that act; charming-but-unsettling (one odd detail on an appealing base); each region keyed to one hue; characters standing clear of backgrounds | Its characters, cult and occult imagery, flat-colour cartoon rendering, thick uniform outlines, its camera and 3D scene |
| Delicious in Dungeon | Warmth, wide acting range with natural-sized eyes, food and creature ecology | Its characters, proportions system, manga look |
| ref_01 / ref_03 / ref_04 (owner-supplied) | Forest mood, eerie-cute creatures, market mood | Any specific artwork or character |

**How the three main references work together:**
- **Hades:** composition, light, depth and atmosphere.
- **Don't Starve:** strange vegetation and organic creature concepts.
- **Cult of the Lamb:** expressive, readable creatures and illustrated visual language.

They're reference points, not templates. The approved forager and foundation are never redesigned to resemble any of them.

**Reference rule:** references are never traced, sampled, painted over or shipped. They are viewed only in scratch folders, never stored in the repo.

## 2. Camera & perspective (approved for the forest, D-023/D-032)

| Property | Value |
|---|---|
| Projection | Orthographic dimetric: pitch 30°, yaw 45°, ortho size 11.5 m on a 1080 px tall view |
| Scale | **93.9 px per metre**; world (x, z) to screen: `S = (cx + (x − z)·66.4, cy + (x + z)·33.2)` |
| Facing | Main play diagonal: the path runs top-left to bottom-right; the camera looks "north-west" into the forest |
| Depth | Everything standing on the ground is y-sorted by its **foot point** |
| Occlusion | Tall props (trunks, canopy, willow curtain) fade to about 35% when they cover the player or a key creature; a silhouette outline shows when the player is hidden (implemented in FS-4) |
| Market | A closer, more frontal camera; set when the market is built |

## 3. Resolution & scale (approved, D-007)

| Property | Value |
|---|---|
| Design resolution | 1920 × 1080, stretch `canvas_items`, aspect `expand` |
| Painting | Every sprite is painted at **2×** and downsampled with Lanczos to 1× (crisp brushwork at 1080p, 4K-ready sources) |
| Forager | **About 130 px** tall at 1× (`CHAR_SCALE = 130/242` px per design unit); the face is about 28 × 26 px |
| Snoutroot | About 75 px long; glowcap clusters about 50–70 px; trees 300–520 px (rising out of frame) |
| Filtering | Linear with mipmaps; no pixel snapping |

## 4. Production pipeline (approved: improved painted 2D, P3-A / Paintkit)

All art is painted by code with **Paintkit v2** (`tools/art/paintkit/`), by Claude, and approved by the owner (D-006). No AI image generators; Meshy excluded (D-021). Krita (D-005) is available for paint-overs, via `.ora` export if ever needed.

1. **Shapes:** design units; masks from Catmull-Rom outlines, `rough()` for organic breakup.
2. **Painting** with `Canvas.paint2(mask, material, base/shadow/light, ...)`:
   - Strokes are coarse then fine, driven by the colour error.
   - Each stroke carries bristle texture, dries out at its ends, and is tinted warm in light and cool in shadow.
   - Materials come from `MATERIALS`: cloth, wool, leather, wood, bark, skin, hide, flesh, moss, stone, metal, leaf, hair, straw, glass, foliage.
3. **Ink:** inner ink is lost-and-found (heavier on the side away from the light); `silhouette()` adds the outer line; `scumble()` adds broken colour.
4. **Outputs per sprite:**
   - colour (RGBA)
   - **normal map**: Y is flipped when exported for Godot
   - **emission map**: glowing parts only
   - **foot point**: the ground contact, in design units
5. **Faces:** the parametric rig `face.py`. Direction "A", expressions as action-unit values (`EX`), and blinks layered on top (`blink` from 0 to 1).
6. **Variation:** every placed plant or prop instance uses its own seed (no identical copies); species variants are listed in §9.
7. **Reproducibility:**
   - Every image is generated by a script in the repo.
   - World-space noise must be **seamless** (`forest_still.SEAMLESS = True`). Non-tiling noise caused the "X" seam at the player in check-in A.

**Engine side (implemented in FS-1, D-035):**
- Export with `tools/art/paintkit/export_forest.py`: unlit colour + `_n` + `_e` (+ `_g` pre-blurred bloom) per sprite, foot point in JSON.
- Godot lights them with VF-B's own grade in `fs_world` / `fs_ground` (not `Light2D`), so the in-engine look matches the still (within about 1% on the value checks).
- New props must be exported the same way and placed by their foot point. Lighting is never baked into a sprite.
- **A sprite must never end in a hard canvas cut that the camera can see.** Trees painted "rising out of frame" need a finished top: a canopy crown (`designs3.tree_crown`, D-036) or a painted top.

## 5. Palette (approved, from VF-A / VF-B)

Hue-shifted ramps: shadows lean blue-violet, lights lean warm. Each entry is base / shadow / light.

**Forager** (`designs.PAL`):

| Part | Base | Shadow | Light |
|---|---|---|---|
| Hood | `#6b3f7a` | `#2b1636` | `#b07cb0` |
| Cloak | `#2f566b` | `#152036` | `#5a96a0` |
| Scarf | `#e2702c` | `#862a2c` | `#ffb866` |
| Apron | `#d6c4a0` | `#6e6280` | `#f0e2c2` |
| Skin | `#f2c6a0` | `#a8707a` | `#fff0da` |
| Hair | `#7a3426` | `#3a1420` | `#b8603a` |
| Boots | `#5e3a2a` | `#261420` | `#9a6a46` |
| Brass | `#c8953e` | `#5a3224` | `#ffe08a` |
| Basket | `#b9844a` | `#4e2c2a` | `#ecc07a` |
| Wood | `#a4703c` | `#40242a` | `#dca066` |

Eyes are warm brown `#6a3e22` with an amber glaze.

**Creature:** snoutroot hide `#866052` / `#2e1c34` / `#d6a882`.

**Forest:**

| Element | Colour |
|---|---|
| Soil | `#3a2c32` – `#44342c` (×1.18 lift) |
| Litter | `#4e3022` – `#6a4628` |
| Moss | `#2a4430` – `#4a7244` |
| Path | `#74604e` |
| Bark | `#4a3846` / `#160e1e` / `#806a7a` |
| Pale bark | as in `designs2.BARK_PALE` |
| Foliage | `#2a4436` / `#0a141a` / `#557a5a` |

**Light colours:**

| Light | Colour |
|---|---|
| Moon | `#7d93d6` (dapples `#8aa0e0`, rim `#9ab0f0`) |
| Ambient | `#3e4c80` × 0.86 |
| Fog | `#26344e` |
| **Lantern** | `#ffb066` / `#ffb35c` |
| **Glowcap** | `#5ff0e0` / `#4ee6d8` |
| Mushroom-tree | `#5ad8e8` |
| Lantern-pod | `#ff9a4a` |
| Candle | `#ffb050` |

**Market** (to be validated when built): amber `#f2a541`, burnt orange `#d9692b`, deep brown `#3b2418`, warm red `#b83a2e`, gold `#ffd166`, cream `#f4e4c1`.

**Reserved roles:**
- **Interactive or harvestable:** a soft warm rim or sparkle when in range. Never on pure decoration.
- **Rare:** amber or magenta glow plus a particle.
- **Danger:** shape, motion and sound first, colour second.
- **Cyan-teal glow** belongs to the glowcap family (ingredients and fungi). Decoration that glows cyan must be clearly non-interactive (for example landmark scale, or out of reach).

## 6. Lighting & atmosphere (approved, from VF-B)

- **The lantern is the hero light.** Its pool must stay at least **2.3× brighter** (mean greyscale) than the surrounding play area. VF-B measures 2.55× (forest outside the pool: mean 0.146, p10 0.078, p90 0.239).
- **Readable darkness:**
  - moon ambient at 0.86
  - hand-placed moon dapples (canopy gaps, never in lines)
  - a **cool moon rim** on sprite edges facing the moon (upper left)
  - the deepest darkness is kept for the frame edges and the foreground
- **Local lights:** glowcaps (teal, pulsing), lantern-pods (warm), the mushroom-tree (cool, landmark), the shrine candle (warm, small) and willow tips (faint teal).
- **Atmosphere:** hand-placed mist banks in the back and in hollows, distance fog toward the top of the screen, a few slanted moon shafts, fireflies, and spores above glowcaps.
- **Framing:** a dark, softly blurred canopy overhang plus near-camera ferns.
- **Readability rule:** the player, harvestables, creatures and landmarks must pass a greyscale contrast check against their background at 1×.

## 7. Character rules (VF-A)

- **Silhouette:**
  - rounded hood with a crooked, drooping tip and a bell
  - lantern on a forked pole
  - basket with forage sticking out
  - long thin legs in mismatched stockings
  - oversized patched boots and mitten hands
- **Face A:**
  - Lid-shaped almond eyes, about 80% of the old size, with a heavy upper lid and a small off-centre catchlight.
  - The brows are the main actors.
  - A button nose with a lit tip.
  - An asymmetric mouth with the gap tooth.
  - Freckles, and warmth from skin temperature: **no blush circles**.
  - Not anime: no huge round eyes, no tiny nose or mouth.
- **Expressions:** the 8 in VF-A, each changing at least 3 regions (brows, lids/gaze, mouth, cheeks/jaw, head/hood).
  - At 1×, the big shapes carry them: brow angle, mouth mass, head tilt, and the hood tip (droop, perk, flick, sway).
  - Subtle expressions may later get a portrait view (open idea, not decided).
- **Personality in motion:** the hood tip, bell, lantern and basket always carry secondary motion.
- **Shading:** painted materials, a moon rim, and the lantern light wrapping via normal maps.
- **Role:** a gentle forager-hunter, not a warrior (D-011).

## 8. Creature rules

- Each species has a unique silhouette, idle motion, sound and **light behaviour** (glows, reflects, absorbs or avoids light).
- **Snoutroot** (approved design):
  - a lumpy pear-shaped hunched body
  - star-nose feelers
  - mismatched eyes
  - a crop growing from its back
  - alert pose: back tendrils rise and the body freezes low
- **Motion (FS-7, D-040):** 3 painted views (side W, 3/4 front SW, 3/4 back NW), mirrored to 6 directions. Idle sniff (feelers twitch, nose dips), a diagonal-pair walk and a low bounding flee (both distance-driven), the alert (body drops, ears and crop sprouts rise, eyes go wide), burrow and emerge (sinks behind a soil lip, dirt puff, shake-off). All frames share one painting canvas with headroom; the turned views come from a ground-plane turn of the design, not a restyle.
- **Light behaviour:** light-shy. It notices a bright lantern from about 260 ground px and a dim one from about 150.
- **Separation** from the background:
  - a cool rim
  - a contact shadow
  - a lighter ground patch where it habitually stands (FS-7: the home patch, plus 2 burrow mounds and fading root-toed tracks)
  - a moon rim 1.6× the props' (FS-7)
  - motion
- **Design rules for new creatures (from B10, informed by the Cult of the Lamb study):**
  - **Silhouette first:** recognisable as solid black at game size in every view, with one signature shape.
  - **A face that acts:** large, simple eyes whose shape changes with state, with at least 2 face regions changing per state.
  - **Charming base plus one unsettling detail:** never gore, never grim.
  - **Overwood family language:** round-to-pear bodies, mismatched or extra eyes, something growing on the back, glowing or moon-catching eyes, root-like toes.
- **Originality guardrail:** no stock types tied to the tonal references (walking mushrooms, mandrakes, slimes, mimics and so on).
- **Hunting depiction:** stylised, no gore (D-018).

## 9. Environment rules (VF-B)

- **Each clearing is a diorama:**
  - a readable walkable floor with a winding path
  - framing silhouettes at the edges
  - **one or two landmarks** (VF-B: the shrine stone and the glowing mushroom-tree)
- **Vegetation library:**

  | Kind | Sources |
  |---|---|
  | Trees | gnarled hero tree, pale "lantern birch" (`designs2`); corkscrew tree, glow-moss willow, shelf-mushroom stump (`designs3`) |
  | Ferns | classic (`designs2`); sword, lady (`designs3`) |
  | Bushes | berry (`designs2`); broadleaf, bramble (`designs3`) |
  | Other | strata rocks with lichen, moss cushions, mossy log |
  | Unusual plants | lantern-pod, bladder vine, whisper frond |

- **Trunks rise into a dark canopy:** every tall tree ends in a crown (dark, cool foliage, VF-B leaf strokes); the top of the screen reads as a canopy ceiling, not cut trunks (D-036).
- **No identical prop more than 3 times per frame;** plants grow in hand-made clusters around trees, rocks and landmarks.
- **Ground textures:**
  - stroke-painted soil with clods and root fibres
  - leaf litter
  - moss with lit cushion tops
  - grass clumps, pebbles and twigs
  - packed lighter soil where creatures live
- **Environmental animation:** sway, pulse, ripple, drift; subtle, looping, desynchronised.
- **Exits** must be readable: light, path wear, a gap in the foliage.
- **Depth and occlusion (FS-4, D-038):**
  - Every sprite sorts at its foot point: the centre of its contact with the ground (for trees, the trunk centre; roots may spread below it).
  - Long props (logs, later fences) are sliced into strips sorted along their length (`sort_line`).
  - Props 150 px or taller turn see-through (40%) in a soft window round the forager and creatures when they stand behind them. Where the prop still covers the forager, it draws her outline in moonlight (#9eb3f2-ish) and a plum-ink fill (#291638-ish), never the warm interactive rim (§5).

## 10. Food & ingredient rules

- Ingredients have a distinct silhouette over colour; they show the reserved "interactive" rim in range, and a picked state (for example a cut stub).
- **The interactive signal (FS-5, D-039):** a lantern-amber (`#ffb066`) ring 2 texels wide with a soft 5-texel halo round the harvestable's silhouette, a very slight warm lift, a few warm motes, and a key prompt after 0.3 s. It fades in over 0.15 s. Only the one target in range gets it; empty or used-up harvestables never do.
- **Picking a cap** leaves a cut stub: a short pale stem, a cream cut face, torn moss. The cluster's glow dims with each cap and goes out when it's empty.
- **Glowcap variants:** B (domed, the VF-B design) and C (flat caps: shorter, wider, paler gills).
- Food uses the warmest, most saturated colours in the game.

## 11. Animation standards

- **Method (D-034, approved 2026-12-08): frames rendered from the posable Paintkit painter** (`tools/art/paintkit/forager_rig.py`). Every frame is a complete painting with colour, normal, emission and bloom maps; 5 views (S, SE, E, NE, N) mirrored to 8.
  - The rest pose must reproduce the approved sprite exactly; parts are moved and bent rather than rotated where possible, so brush texture stays put.
  - Locomotion frames are driven by distance walked, not time. Use enough frames that the planted foot slides ≤ 2 px within a frame hold. That slide is the screen distance covered during one frame, so it depends on the view: at the FS-2 walk speed, 16 frames per cycle for S/N, 24 for the diagonals (SE/NE) and 32 for the profile (E) (FS-3b-2). The run (90 ground px per cycle) needs 24 / 36 / 48 (FS-3b-3).
  - **One canvas for every frame** (`R.ANIM_SIZE`, with headroom above and room below for the forward boot): Paintkit's brush noise depends on the canvas size, so stills, idle, walk, run and settle must all be painted on the same canvas or the grain changes between states.
  - **States (FS-3b-3):** idle is a 12-frame breathing loop (2.4 s) whose frame 0 is the still. Blinks (S/SE/E) have half and closed eyes for every idle frame, at random 2.5–6 s. Stopping plays a 6-frame settle (0.3 s) from the nearest of 4 walk phases, ending on the still. Walk ↔ run switches at a heel strike.
  - **Run lean:** shear the upper body forward (0 at the hem, most at the hood top) rather than rotating it, so the brushwork stays put.
  - Each non-front view has its own posable painter (`forager_views.py`) whose rest pose is the accepted still, pixel for pixel. Legs and boots are painted far-to-near by ground depth in each frame.
- **Playback:** 12–24 fps, with holds on key poses. Principles: anticipation, follow-through, cartoon-strength squash and stretch, and secondary motion on the hood tip, bell, basket and lantern.
- **First set (forest slice):**
  - Player: idle, walk, run, harvest (FS-5: 16 frames at 18 fps; crouch, tug, pop, drop over the shoulder into the basket; face A determined → pleased; the picked cap painted in her mitten), startled, blink.
  - Snoutroot: idle sniff, walk, alert, flee, burrow.
  - Glowcap: pulse, picked.
- **Pivot:** the foot point for every frame; identical frame size per sheet.
- **Environment motion (FS-6):** done in the shaders, not as painted frames, so the brushwork never changes.
  - **Sway:** ferns and small plants 1–2 px at the top, bushes about 1 px, crowns 1.5–3 px and slower, willow strand tips 3–4 px; trunks, rocks, landmarks and the forager stay still. Roots never move. Every plant keeps its own rhythm; a slow gust crosses the clearing every ~12 s.
  - **Glow pulses:** glowcaps ±12% over 3–4 s, lantern-pods ±8%, the mushroom tree ±5% (very slow), a faint twinkle down the willow, a small flame flicker on the shrine candle. The light a glow casts pulses with it.
  - **Lantern:** bright (the VF-B lantern, ≥ 2.3× its surroundings) with a ±4% flicker, and dim (35% power, 60% radius, no spill, glass lowered), eased over 0.3 s.
  - **Rule:** motion is ambient. Nothing may pull the eye from the lantern or the forager; new kinds start low and get their own slider.

## 12. Export spec

- **Sources:** the Paintkit scripts in `tools/art/paintkit/` *are* the sources. Optional Krita paint-overs live in `art/source/2d/`.
- **Exports:** in `game/assets/<area>/<category>/`, as PNG at 1× plus `_n.png` (normal) and `_e.png` (emission), and JSON for sheets (frames, directions, pivot, fps).
- **Naming:** `category_name_action_dir.png`, e.g. `char_forager_walk_se.png`. Directions: `n, ne, e, se, s, sw, w, nw`.

## 13. UI direction (brief, expand later)

- Forest UI: carved wood and moss, cool tones.
- Market UI: paper tags and a chalkboard menu, warm tones.
- Forager's Almanac: naturalist sketchbook.

## 14. Areas of the Overwood (B10 R-1, proposed for the look check)

**Status:** proposed 2026-12-09, awaiting owner review. The stills are in docs/run/r1/.

Each area is a variation inside VF-B, not a new style:
- **What stays the same:** camera, painter, ground stroke passes, grade, atmosphere, foreground and finish (`tools/art/paintkit/areas.py`).
- **What changes:** the palette, the ground features and the plant kit.
- **Colour key:** each area is owned by one hue family, plus the lantern's warm pool and one accent (from the Cult of the Lamb study).
- **Amber** stays reserved for interactables (D-039).

| Area | Colour key | Ground | Plant kit (painter module) | Landmark | Ingredient | Creature |
|---|---|---|---|---|---|---|
| Glowcap Hollow | cyan | loam, moss, paths | VF-B kit (designs2/3) | mushroom tree | glowcap | snoutroot, Lampwick moths |
| Mirror Fen | teal-green + moon-white | shallow still water (reflections, D-042), wet banks, hummocks | mirror reeds, moonlily, stilt tree, drowned snag, hummock (designs_fen) | drowned willow with glowing roots | fen-pearl rice | Glasswader |
| Thornwood | plum + crimson, bone thorns | dry leaf litter, narrow paths between thicket walls | thorn thicket (an occluder), thorn tree, plum shrub, thorn log (designs_thorn) | antler stone | thornberry | Brambleback |
| Moonroot Deep | silver-blue + violet | pale root floor, violet moss, moonpool | moonroot arch, giant root, braided column, silver fern, violet moss, pool stones (designs_deep) | moonroot arch over the moonpool | moonroot sap | Gloamjaw |

**Look constants** (ambient, rim, fog, water) are in each `area_<name>.py` and will move into the clearing JSON `look` block in R-2.

**Creatures** follow §8's design rules. The design sheets show each one in three states, with a silhouette test and the forager for scale (designs_creatures.py, creature_sheets.py).

**Revision 2026-12-09 (owner feedback):** the first creatures were too cartoonish, and the area props were not polished or placed with purpose.
- The environment composition rules and the "believable, not cartoonish" creature rules are in `art/ENVIRONMENT_AND_CREATURE_PRINCIPLES.md`, built from research with sources cited.
- They are applied first to the Gloamjaw (v2) and Moonroot Deep (v2).
- Once the owner approves that pair, the rules become the style for every remaining area and creature.
- The Fen, Thornwood, Glasswader, Brambleback and moths will then be redone to match.

**Note 2026-12-09 (owner): every area is several clearings, not one room.** The Moonroot Deep colour concepts (`docs/run/r1/concepts/deep_concepts_sheet.png`) are not competing options to pick one from:
- B (arch gate), C (hall under the roots) and D (two lights) each become a different clearing type within the Deep, so the area has variety.
- The same approach applies to the other areas: each needs a few composition plans (focal landmark, light plan, where the creature is foreshadowed) for its different clearings.
- Not scheduled yet. This belongs in the R-2 onward clearing work, after the style is approved.
