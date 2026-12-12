# B10: The forest run and its areas (plan, for approval)

**Status:** **APPROVED 2026-12-09** (owner), building. **2026-12-11: R-3 (run system) built with greybox clearings** (`--run`; see run/G1_PLAN.md). The area art (R-1 stills, R-2 exporter, R-4…R-7 kits) waits for the owner's generated designs (art/ASSET_PROMPTS.md). **R-1 done 2026-12-09: at the look-check stop** (stills in run/r1/, ART_BIBLE §14; Cult of the Lamb added as a reference, art/REFERENCE_STUDY_COTL.md).

**Objective:** Turn the single clearing into a **run**: a chain of clearings you walk through, choosing your route at forks, across **four areas of the Overwood**, each with its own plants, look, ingredient and creature. At the end, you go home with your basket.

**Depends on:** the forest slice FS-1…FS-8 (accepted) and the slice standard (slice/SLICE_STANDARD.md). Every new clearing is held to that standard.

## 1. Design: the four areas

The Game Design Document already names four areas: Glowcap Hollow, Mirror Fen, Thornwood and Moonroot Deep. WORLD_CONCEPTS lists the creatures that live in them. This bucket designs and builds all four.

**Style rule:** these are variations within the approved VF-B look, not a new style.
- **Same method:** the same painter (Paintkit), brush grain, grading, live lighting shader, lantern and forager.
- **What changes per area:** the colours of the plants, the ambient and fog colours, and what grows there.
- **Reserved colours:** warm amber still means "you can interact" (D-039), so no area uses amber foliage.

| | **Glowcap Hollow** (exists) | **Mirror Fen** | **Thornwood** | **Moonroot Deep** |
|---|---|---|---|---|
| Role in the run | The start: gentle, mushrooms | Branch A: water, reflections | Branch B: dense, territorial | The end: rare, deep, dark |
| Feeling | Cosy-eerie, cyan glow | Still, open, mirror-calm | Close, tangled, watchful | Ancient, vast, hushed |
| Ground | Loam, moss, paths | Shallow still water, moss hummocks, boardwalk-like root bridges | Dry leaf litter, roots, narrow paths through thickets | Pale root-floor, moss, moonpools |
| Colour accents (inside the VF-B grade) | Cyan glowcaps, violet pods | Teal-green water, moon-white blooms, pale reeds | Plum and deep crimson leaves, bone-pale thorns, rust bark | Silver-blue root veins, violet moss, pale sap glow |
| Ambient / fog | As now | Cooler, more moonlight, low mist on water | Darker, warmer-brown fog, tight light | Darkest; light mostly from the plants |
| New plants and props (Paintkit painters) | Waystone (camp), root arch (start) | Mirror reeds, moonlilies (glowing pads), stilt-root trees, drowned pale snag, moss hummocks, fen-pearl rice tufts | Thorn thickets (taller than the forager), twisted thorn trees, plum-leaf shrubs, fallen thorn log, thornberry canes | Giant arching moonroots (walk under them), root curtains, silver ferns, sap-crystal clusters, moonpool rim stones |
| Landmark | The mushroom tree (exists) | A great drowned willow with glowing roots in the water | A thorn-ring around an old antler-hung stone | A moonroot arch over a moonpool |
| Ingredient (picked with the FS-5 system) | Glowcap (exists) | **Fen-pearl rice** (Sweet, Cooling) | **Thornberry** (Sour, Sharp): new | **Moonroot sap** (Sweet, Luminous): new |
| Creature | Snoutroot (exists) + **Lampwick moths** | **Glasswader** | **Brambleback** | **Gloamjaw** |

### The creatures

These are original designs from WORLD_CONCEPTS, painted with the snoutroot's method:
- a posable painter
- rest pose = the approved still
- 3 views mirrored to 6

Each one reacts to the forager in a way that uses what the slice already has (the lantern, distance, movement). Gameplay consequences come in later buckets: losing oil (B5), being chased (B8), and hunting (B9b). This decision is proposed as D-043.

| Creature | Look | Behaviour in B10 | Uses |
|---|---|---|---|
| **Lampwick moths** (Hollow) | Small pale moths with ember-dusted wings. They're tiny sprites, not a rig | Drift round glowcaps. They gather round the lantern when it's bright and scatter when you dim it | Lantern bright/dim |
| **Glasswader** (Fen) | Stilt-legged heron-like spirit-beast: glassy pale body, long neck, bill like a reed | Wades and spears moths from the water. It **only sees reflections**: it notices the forager only when she's standing in water within range. Then it alerts and stalks off across the water | The water zones (new) |
| **Brambleback** (Thornwood) | Deer-sized grazer, back covered in thorny bramble, small antler-stubs, gentle face | Grazes and notices by **sight**: a forward cone that's longer when the lantern is bright. Then it alerts, stamps, **bluff-charges** a short way and stops, then retreats into a thicket | Lantern level, facing |
| **Gloamjaw** (Deep) | A long low shadow shape. Mostly silhouette, with eye-glints and a faint inky edge in the moonlight. Unsettling, not gory | Lives in the dark. It **circles at the edge of the lantern light**: kept back by a bright lantern, it creeps closer when you dim, and recoils if you brighten next to it | Lantern bright/dim (the counterweight to the moths, as WORLD_CONCEPTS intends) |

## 2. Design: the run (proposed as D-041)

The GDD (§5.4) imagined one area per run. I propose a run that goes **deeper through the areas** instead. Going deeper means rarer finds, which is the "push on or go home" tension the GDD wants, and it shows every area without needing 8 clearings per area.

```
Hollow: Root arch (start) ──► Hollow: Glowcap clearing (the slice clearing)
                                     │ fork: the exits show what's ahead
                    ┌────────────────┴────────────────┐
           Mirror Fen 1 ─► Mirror Fen 2       Thornwood 1 ─► Thornwood 2
                    └────────────────┬────────────────┘
                              Camp: the Waystone
                      "Go home" (end of run)  or  "Push deeper"
                                     │
                             Moonroot Deep ─► end of run
```

- **8 clearings in total**, which matches the GDD's MVP count:
  - the existing clearing
  - 7 new ones: root arch, Fen ×2, Thornwood ×2, Waystone, Deep
- **A run is 5–6 clearings.** At the fork you pick Fen or Thornwood, so two runs differ.
- **Exit previews:**
  - Mirror Fen: a teal shimmer and a glint of water
  - Thornwood: plum leaves and a thorn symbol
  - Moonroot Deep: a silver glow
  - Home: a warm path back
- **Each night is seeded.** The run generator picks:
  - which spawn spots get ingredients, from about 6 candidates per clearing, 3–4 used
  - whether each creature is present (high chance) and where it starts
  - small dressing changes (a few swapped plants)

  Nightly conditions (fog, moon phase) are still a later bucket.
- **What carries between clearings:** the basket, the lantern state and the seed.
- **End of run:** a haul summary card (what you picked, by area). The market isn't built yet, so the summary is the "home" screen for now, with "Start a new night".
- **Entering an area:** a quiet area-name card ("Mirror Fen") the first time you enter it in a run.

## 3. What gets built (internal parts, built in order)

**R-1. Area design stills: the look check (one stop here; see §5).**
- **A painted concept still for each new area** at VF-B size and quality, made with the area's new plant painters, the way VF-B was made. Three stills: Fen, Thornwood, Deep.
- **A design still for each new creature** (Glasswader, Brambleback, Gloamjaw) in its rest pose, plus a moth sheet.
- A short AREA_DESIGN section in ART_BIBLE (§12) with each area's palette, plant list and lighting numbers.

**R-2. Clearing pipeline.**
- **A layout file per clearing**, written in Python: paths, water areas, landmark and prop positions, dressing zones with density, exits, spawn candidates, lights and look constants.
- **One generic exporter** (`export_clearing.py`), generalised from `export_forest.py`. It paints the ground plate, the sprites (cached and shared per area kit), the normal, emission and bloom maps, the clearing JSON, the walkable polygon and the sort lines.
- **Regression check:** the existing clearing goes through the new pipeline. Its VF-B frame must come out unchanged: same plate and sprites inside the frame, checked by pixel difference.
- **Walkable area:** a polygon (with exit gaps) replaces the ellipse.
- **Exits in the existing clearing:** its border dressing (outside the approved VF-B frame) gets path gaps.

**R-3. Run system.**
- **RunState** (autoload): seed, chain, current clearing, basket, lantern state.
- **RunGenerator:** the chain graph above, plus the per-night spawn and creature rolls.
- **Exit zones and transitions:** walk into an exit and the screen fades to dark. The next clearing loads, and you appear at its matching entrance, already walking in.
- **Loading:** the next clearings load in the background while you play, so a transition takes under 1 s.
- **Previews and cards:** exit previews (glow and icon when you're near an exit), area-name card, camp choice, haul summary.
- **Debug:**
  - `--clearing=<id>` to start anywhere
  - `--run-seed=<n>`
  - an F-key list to jump between clearings
  - the run graph drawn in F9

**R-4. Glowcap Hollow.** The root arch (start) and the Waystone (camp) clearings, with their new props, plus Lampwick moths.

**R-5. Mirror Fen.**
- **Plant kit:** the plants listed in §1.
- **Water with reflections** (proposed as D-042). Every sprite has its origin at its foot, so a reflection is the sprite flipped about its foot. It's drawn only where the water mask is, with a ripple and a darker, cooler tint, in our own shader (cheap in GL Compatibility; no second viewport). The forager, the Glasswader and nearby plants reflect.
- **Content:** 2 clearings, fen-pearl rice, the Glasswader.

**R-6. Thornwood.** Plant kit, 2 clearings (with thickets as occluders using the FS-4 see-through window), thornberries, the Brambleback.

**R-7. Moonroot Deep.** Plant kit, moonpool (reuses the R-5 water), 1 clearing with arching roots overhead (occluders), moonroot sap, the Gloamjaw.

**R-8. Validation and capture.**
- A full-run autopilot through both branches, with a probe for each new creature (run once each).
- A performance run per clearing and per run (normal and 2× stress).
- A run movie, GIFs and screenshots of every clearing.
- Docs, checkpoint, commit.

## 4. Acceptance targets
- **The run works:** start to home through either branch, and into the Deep from the camp. No dead ends, no stuck spots (the autopilot completes both branches). The basket carries across.
- **Look:**
  - Each area reads as different at a glance, and still as the same game.
  - The lantern pool ÷ outside ratio is ≥ 2.3 in every clearing (as in the slice standard).
  - No amber except interactables.
- **Creatures:** each one's probe passes (notice distances, states, no frames inside props), and the behaviour shown in §1 can be seen in its GIF.
- **Performance:** every clearing meets the slice standard (average ≥ 100 fps, script ≤ 2 ms, particles ≤ 400).
  - The water reflections in the Fen cost ≤ 15% fps.
  - A clearing transition takes under 1 s, and no frame over 50 ms during play outside a transition. The known 128-frame hitch is excluded.
- **Memory:** reported per clearing and for the peak during a transition. There's no limit (you said game size isn't a constraint).

## 5. Stops and what I'll ask you
- **One look-check stop after R-1.**
  - **What you'll see:** the three area stills and three creature stills.
  - **Why:** these are new looks for whole areas, and the Art Bible rule says new environment and character looks are discussed with you before they go into production.
  - **After it:** I build R-2…R-8 without stopping, then stop at the checkpoint.
  - If you'd rather skip this stop, say so when approving.
- **Everything else** follows the usual rules:
  - lean testing (each probe once; one normal and one stress run at the end)
  - small hitches recorded, not hunted
  - commit and push as parts finish
  - docs synced

## 6. Size and risks
- **This is the biggest bucket so far:** 7 new clearings, 3 plant kits (about 20 new plant and prop painters), 3 creature rigs, the moths, water reflections and the run system. Expect it to take longer than FS-1…FS-8 did together.
- **If you'd rather go faster:** the creatures (R-5/6/7 creature parts) could move to their own follow-up bucket. The areas would then ship with plants, ingredients and moths only.
- **Main risks:**
  - The reflections' look and cost. The fallback is a simpler static sheen on water.
  - Keeping the painter quality across 20 new plant designs (the R-1 stills catch this early).
  - Load times. The fallback is a short painted "walking the path" card during the fade.

## 7. Decisions proposed with this plan
- **D-041 Run structure:** a run goes deeper through the areas (Hollow → Fen or Thornwood → camp → Deep), rather than staying in one area per run. This revises GDD §5.4 for the MVP.
- **D-042 Water reflections:** each sprite near water draws a flipped copy about its foot, masked to the water, in our shader.
- **D-043 Creature scope in B10:** look, movement and reactions only. Gameplay consequences (oil drain, chases, hunting) wait for B5, B8 and B9b.
