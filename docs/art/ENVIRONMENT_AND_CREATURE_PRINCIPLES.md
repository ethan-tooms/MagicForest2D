# Environment and creature principles (research, 2026-12-09)

**Why:** the owner judged the first B10 creatures too cartoonish, and the environment assets not polished or placed with purpose. This page records what the research says and the rules we now follow.

**Scope:** the rules are applied first to the Gloamjaw and Moonroot Deep. Once the owner approves them there, they become the style for every area and creature.

## Sources
- Frozenbyte (Trine) wiki, Level Art: Composition: https://wiki.frozenbyte.com/index.php/Level_Art:_Composition
- J. Price, Applying the Elements and Principles of Design in Level Art (Game Developer): https://www.gamedeveloper.com/art/applying-the-elements-of-design-and-principles-of-design-in-level-art
- Hades level design (Kotaku, quoting designer Ed Gorinstein): https://kotaku.com/hades-level-design-is-less-random-than-it-seems-1845254545
- Sable readability, GDC 2022 (Game Developer): https://www.gamedeveloper.com/gdc2022/how-shedworks-refined-the-art-of-sable-in-pursuit-of-readability
- Five creature designers on believable anatomy (Creative Bloq, 2026): https://www.creativebloq.com/art/digital-art/pro-artists-reveal-how-they-design-imaginary-creatures-that-feel-believable
- The Level Design Book on composition and landmarks: https://book.leveldesignbook.com/process/blockout/massing/composition

## Environment rules (how a clearing is composed)
1. **Every clearing has one hero focal point**, placed off-centre and lit as the brightest area after the lantern pool. A clearing's beginning and end deserve their own focal area too, which for us means the entrance and exit (Frozenbyte, Price).
2. **Compose in value masses first, detail second.** Block the frame into three bands before placing any plant:
   - a dark foreground frame
   - a mid-value play floor
   - a lit focal area
   - plus fog for the far distance

   The picture has to work as a few value shapes (Frozenbyte, Sable on fog).
3. **No even scatter, no grids.** Mix one huge shape, a few large ones, several medium ones and many small ones. Group props into small clusters that each tell one fact, and leave calm, empty floor between them. Empty areas matter as much as detailed ones (Frozenbyte, Price).
4. **Placement has a reason.** Plants grow where the ecology says:
   - ferns in damp near water
   - moss on the shaded side and in crooks
   - sap where a root is wounded

   Props that don't help with navigation or mood are removed. If removing one doesn't hurt the picture, it goes (Price's economy, The Level Design Book).
5. **Big forms lead the eye.** Large organic arcs (roots, trunks, banks) point toward the path and the focal point. Overlapping foreground and background forms breaks the flat plane (Frozenbyte).
6. **Transitions, not pasted props.** Every large prop meets the ground:
   - a soil heave, roots sinking in, moss or debris at the base
   - a contact shadow (Sable added moon shadows for exactly this reason)

   Heavy things look supported.
7. **The play space stays readable.** The walkable floor is calmer and slightly lighter than its edges. Decoration lives at the edges and in the foreground frame. Creatures and interactables keep the highest local contrast.
8. **Each area has its own rules:**
   - a colour key and a typical room shape (Hades gives each biome its own principles)
   - Moonroot Deep: the root system of one ancient tree is the architecture. Everything radiates from it.

## Creature rules (believable, not cartoonish)
1. **Anatomy from real animals.** Build every creature on a real skeleton and its masses: skull, neck, ribcage, pelvis, shoulder blade, limb segments with real joints. Invent on top of that, never instead of it (Binkley, Coviello).
2. **Function drives form.** Write down what the creature eats, how it moves and which senses it relies on, then let that decide the body. A dark-dwelling ambush predator gets:
   - big ears and whiskers
   - small eyes with eyeshine
   - a low, flexible spine
   - strong grasping forelimbs

   (Coviello, Prats)
3. **Gesture first.** The pose and attitude make it feel alive more than detail does. Each state is a body-language change (stalk, crouch, recoil), not just a face change (Binkley).
4. **Not cartoonish:**
   - no big white-sclera "googly" eyes
   - head-to-body ratios close to real animals
   - limbs that taper with visible joints and paws, not tubes
   - texture that follows the form: fur direction, hide plates, wet or dry
5. **Restraint.** Add no part that doesn't serve the creature's function or its one unsettling note. Complexity for its own sake weakens a design (Coviello).
6. **Form before detail.** The silhouette and the big masses must work before rendering (Barthelmey).
7. **Our tone still holds:**
   - charming-but-unsettling, eerie, never gore (D-018)
   - the Overwood family language (ART_BIBLE §8)
   - the snoutroot and forager are approved and unchanged

## Applied: Gloamjaw v2 and Moonroot Deep v2 (for the owner's style decision)
**Gloamjaw** (`tools/art/paintkit/designs_gloamjaw.py`, sheet `docs/run/r1/creature_gloamjaw_v2.png`)
- **Build:** a fossa or mustelid. A long, flexible spine, with the shoulder blade, last ribs and haunch shown as masses. Upper limbs merge into the body; the lower limbs taper to long grasping fingers with pale claws.
- **Senses:** big mobile ears, long whiskers, and small deep-set eyes with green eyeshine and no white. A row of glinting sensory pits runs along the snout.
- **Unsettling note:** the gape runs far back under the eye and is lined with needle teeth, shown only in the recoil.
- **Surface:** fur strokes follow the body. Fur breaks the outline and frays into smoke along the belly; in the light it smokes along the back too.
- **Gestures:**
  - stalk: one forepaw lifted mid-step
  - creep: body low, eyes bright
  - recoil: weight thrown back, back arched, ears flat, mouth open

**Moonroot Deep** (`area_deep.py`)
- **Architecture:** the area is the root system of one tree. Surface roots radiate from the arch's feet as visible runs that breach and dive, with soil heaving at each end. They wear away under the path, gather moss on their shaded side, and branch into rootlets.
- **Hero:** the arch over the moonpool, off-centre, carries the focal glow. Its hanging roots grow in clumps with frayed ends.
- **Frame:** columns only at the frame edges, one far column for depth, and a dark breaching root in the foreground. The centre floor stays open.
- **Placement with a reason:**
  - ferns in clusters on the pool shore and in shade
  - moss in the crooks
  - sap on wounded roots beside the path
  - stepping stones as one cluster where the path meets the pool
- **Creature:** the Gloamjaw creeps in at the edge of the lantern's reach, out of the shade of the left wall.

## Research round 2 (design 3)
**Sources**
- Half Past Yellow on enemy visuals (Unity blog): https://unity.com/blog/half-past-yellow-creating-enemy-visuals-tempest-tower
- Ori and the Will of the Wisps art interview (TheGamer): https://www.thegamer.com/ori-and-the-will-of-the-wisps-art-interview/
- Shape language and readability (80.lv): https://80.lv/articles/character-design-shape-language-and-readability/
- Hollow Knight style notes (80.lv): https://80.lv/articles/breakdown-hollow-knights-art-style

**Lessons**
- **Detail goes where the eye goes.** Detail spread everywhere is as weak as no detail. Concentrate it on the head and shoulders; limbs and tail are quiet resting areas (80.lv).
- **Signpost the mechanic.** The feature the player must read gets the boldest contrast. For the Gloamjaw that is the eyeshine, because its behaviour is about light (Half Past Yellow).
- **Background values stay inside a range** so scenery never out-contrasts the creatures (Half Past Yellow's value chart). The Deep floor roots are dimmed, and the glowing veins stay only near the arch and path.
- **The background warns before the danger arrives** (Hollow Knight layers). The Deep now has a den: a dark hollow where a root dives, with claw scrapes and two eyeshine glints.
- **Sharp where the player looks, soft at the periphery** (Ori). `areas.soft_periphery` blends the frame edges toward a slightly blurred, desaturated copy.
- **Gesture and anatomy.** A stalking predator carries its shoulder blades above the spine and its head below them. The ears are lynx-like (triangular, tufted) rather than round, because round ears read as a mouse.

## Research round 3 (design 4)
**Sources**
- Cult of the Lamb art director interviews (Inverse; PCGamesN): https://www.inverse.com/gaming/cult-of-the-lamb-concept-art-interview-massive-monster and https://www.pcgamesn.com/cult-of-the-lamb/cutesy-horror-interview-massive-monster
- Don't Starve, Road to the IGF (Game Developer): https://www.gamedeveloper.com/design/road-to-the-igf-klei-entertainment-s-i-don-t-starve-i-
- Darkest Dungeon art (Kotaku; PC Gamer): https://kotaku.com/the-art-of-darkest-dungeon-1798520287 and https://www.pcgamer.com/interview-darkest-dungeon-2s-new-3d-look-monsters-the-narrator-and-its-surprising-aspirational-spirit/

**Lessons**
- **Cult of the Lamb's early art was too cute.** The team pushed it toward more sinister and grounded. Enemies were redesigned as recognisable animals carrying a symbolic mark, so the creature belongs to the world's mythology and is not just a beast.
- **Don't Starve draws on Gorey, Burton and German Expressionism:** strong ink, strong darks, unsettling tone with appeal.
- **Darkest Dungeon's monsters imply more than their immediate threat,** and the art feels old and worn. Tone comes from heavy chiaroscuro and storied surfaces.
- **Applied in design 4:**
  - **Gloamjaw:** stronger chiaroscuro (a dark mass read through rim light), pale crescent moon-marks along the flank (the Overwood's moon mythos), and a faintly glowing, hairless tail tip held up like a lantern. It lures in the dark: an implication beyond its bite.
  - **Deep:** stronger value structure (darker ambient, brighter focal light), plus one storytelling cluster at the arch's foot. An old offering cairn with a snuffed lantern on a stick says other foragers came here and didn't all leave.

## Research round 4 (design 5)
**Sources**
- James Gurney, Color and Light, on warm against cool: https://jamesgurney.substack.com/p/the-warm-and-cool-approach
- Night and moonlight painting (Outdoor Painter): https://www.outdoorpainter.com/?p=21983
- Hades readability commentary (pose, timing, silhouette; contrast and rhythm). This is a secondary source: https://kotaku.com/the-art-of-hades-1845443438

**Lessons**
- **Warm against cool is the strongest colour opposition**, and lantern light is warm yellow-orange (Gurney). The Gloamjaw now catches warm lantern light on the side facing the player while the cool moon rim stays on top. That ties it into the scene; its lure keeps its own cold light.
- **At night, little light bounces into shadows,** so shadow shapes merge and detail disappears (Johnson):
  - far limbs sink into shadow with no rim
  - the Deep's darks are pulled together into one deep blue-violet (`area_deep5.night_merge`), then the periphery softens
- **Readability comes from pose and silhouette.** The Gloamjaw's recoil now raises a forepaw to shield its face, with no skull-like socket. The frame columns lose their bright veins, so the edges never out-shine the focal arch.
- **Fixes carried from design 4's review:**
  - the floor roots are rounded (shaded underside, lit top, soft wear where the path crosses) instead of flat planks
  - the story cairn now sits inside the arch, where the arch frames it, not behind the player
