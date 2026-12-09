# VX-1R · Refinement 2: forager face exploration and forest refinement (proposed)

**Status: Approved (owner, 2026-12-08) — In progress.** Check-in F reviewed: face A chosen and finalised (D-031). Forest refinement delivered: Check-in G Awaiting review (`CHECKIN_G.md`).

This is a focused refinement inside VX-1R, not a production batch. Kept unchanged:
- **the forager's identity:** hood, clothing, basket, lantern, silhouette
- **the forest's direction:** lantern as the main light, blue glowcaps, cool dark palette, warm pool around the player, winding path, atmosphere

## 1. Diagnosis: why the current face reads as generic cute anime

From check-in A (`refined_sheet.png`):

| Problem | Effect |
|---|---|
| Eyes are near-perfect ellipses with a full ring of white, a big iris and a big catchlight | The strongest "anime" signal; every expression looks like the same goggle eyes |
| Features are separate shapes stuck *on top of* a smooth oval face | Looks assembled, not painted; no eye sockets, no cheek or jaw planes, no nose bridge |
| Tiny triangle nose, small mouth, round cheeks, pink blush circles | Generic, with no signature feature |
| Thin, uniform brows that barely move | The brows do almost no acting |
| Expressions change mostly the mouth and eye size; head, lids, cheeks and hood stay still | The 4 expressions feel like one face with swapped stickers |
| At 1× the face is only about 26 × 24 px inside a large hood | Small features disappear in play. Expressions must be carried by **big shapes** (brow angle, lid line, mouth shape, head tilt, hood tip) more than by small details |

## 2. Reference analysis: what to borrow (qualities, not designs)

My analysis is based on my knowledge of these works. I have **not** downloaded or traced the linked images, and none will go into the repo. If you want me to look at the exact linked pictures, I'd need your OK to download them to a scratch folder for viewing only.

| Reference | Quality to borrow | How it shows up in our face |
|---|---|---|
| **Hades** | Faces built from **planes**: brow ridge, cheekbone and jaw angles, a defined nose bridge. Eyes framed by heavy lids, smallish irises. Strong value design: shadow under the brow, light on cheek and nose. Confident line weight | An angular cheek-and-jaw plane under the round hood. A painted shadow shelf under the brow. Lids that cover part of the iris. A real nose with a lit bridge and shadowed side |
| **Don't Starve** | Simple features with **one exaggerated signature**. Asymmetry. Eyes that are just dark shapes in a socket. Personality from proportion more than detail. Rough, wobbly line | A signature feature for the forager (a distinctive nose and brows). Eyes of different size or height. Asymmetric mouth. Hand-wobbled line |
| **Delicious in Dungeon** | Warmth and a **wide acting range** with natural-sized eyes. Expressions use the whole face: squashed cheeks, chewing mouths, side-eye, flat deadpan, comic exaggeration. Food joy | Cheeks squash up into the lower lids when smiling. A deadpan or skeptical register. Big mouth shapes (open laugh, bitten lip, pursed). Head tilt and hood used for acting |

**Update (2026-12-08, after approval):** with your OK I viewed the linked images in a scratch folder (not in the repo): the Hades key art and three Steam screenshots listed on the StyleDex page, the Don't Starve app icon, and the Delicious in Dungeon illustration. The Walter concept page could not be fetched (huijiwiki is down for maintenance until 9 Dec), so that one is still from memory. What the images confirmed:
- Hades key art: the face reads from **two or three big value shapes** (shadow shelf under the brow, shadowed cheek side, lit nose ridge). Heavy upper lids cut the iris; the mouth is a short, flat, slightly asymmetric line. In gameplay screenshots the character is tiny and faces don't read at all, so **pose, silhouette and colour carry the character at 1×**. That confirms §1: our expressions must lean on head tilt, hood and big face shapes.
- Don't Starve icon: eyes are dark shapes with **thick lid lines** and a little white. Brows are short, high, tilted strokes; one-sided worry in the brows does most of the acting. The mouth is a small, flat, open shape set off-centre. Hair has a strong signature silhouette (for us, the hood tip plays that role).
- Delicious in Dungeon: **the same face design does very different expressions** (wide-eyed shock, side-eye, pout, flat stare). Mouths are big and shaped, eyes stay natural-sized, and pupils shrink for shock. Faces are warm because of skin temperature (red ears and nose), not blush circles.

We take **none** of their characters, proportions systems, colour schemes or signature shapes. The result should look like nothing but our forager.

## 3. Changes common to all three alternatives

- **Eyes are shaped by lids, not ellipses.**
  - Almond or D-shaped openings, about 65–80% of the current size.
  - The upper lid is a thick painted form that covers part of the iris; there is a separate lower lid.
  - Small, off-centre catchlights. No full white ring unless startled.
- **Brows become the main actors:** thick, tapered, shaped strokes with angle, height and inner-corner lift that change per expression.
- **A real nose:** a bridge implied by a side shadow, a defined tip and nostril, its own light and shadow, and a cast shadow on the upper lip.
- **The mouth has personality:** asymmetric corners and implied lips. Shapes vary a lot (pursed, flat, open laugh, bitten lip, grit, smirk). The gap tooth is kept as a signature.
- **Cheeks and jaw:** a defined cheek plane and jaw angle. **The blush circles are removed** and replaced with warm temperature in the skin (cheeks, nose tip, ears), painted in. Cheeks squash up when smiling. Freckles are kept as a loose, uneven constellation.
- **Integrated painting:**
  - eye sockets, brow shelf and the area under the nose are painted as forms with the stroke engine
  - inner lines appear only where needed (lost-and-found)
  - warm light and cool shadow carry through the skin
- **Acting is more than the face.** Each expression also changes:
  - head tilt and turn
  - gaze direction
  - the hood (its tip flicks up, droops or sways)
  - stray hair

## 4. The three alternatives

| | A · Refined original | B · More distinctive | C · More painterly |
|---|---|---|---|
| Aim | Same face structure, better features | Don't-Starve-leaning: proportion and asymmetry carry personality | Hades / Delicious-in-Dungeon-leaning: natural construction, rich shading |
| Face shape | Current oval, slightly squared jaw, a cheek plane | Heart-shaped: wide cheekbones, narrow pointed chin. Face sits a little lower and deeper in the hood | Natural youthful proportions; soft but clear jaw and cheekbone planes |
| Eyes | Almond, about 80% size, heavy upper lid | Smaller, set wide and **mismatched**: one higher and rounder, one narrower. Dark, tired sockets | Smaller (about 65%) with natural spacing. Lids and lashes painted with strokes; visible lid creases |
| Brows | Thicker, tapered | **Signature:** one bushy, one with a nick; very mobile | Soft, painterly, with expressive inner corners |
| Nose | Button nose with a tip and nostril | **Signature:** long, slightly upturned nose with a bulbous, rosy tip | Small natural nose: bridge by shadow only, lit tip |
| Mouth | Wider, with corners and the gap tooth | Wide, crooked mouth; the gap tooth shows often; one-sided smirk at rest | Natural lips implied by value, soft corners, teeth only when needed |
| Shading | Like now, but with sockets and planes | Graphic: strong shadow shapes, Don't-Starve-ish wobbly ink | Mostly lost edges; skin temperature shifts (cool shadow, red ears and nose); the most brushwork |
| Risk | Could still feel safe | Could tip into odd; must stay warm | Small features may get mushy at 1× |

All three stay young-ish, warm and approachable, never intimidating or mature. All three use the **B body** from check-in A, unless you'd rather see body A.

## 5. Expression recipes (eight, each genuinely different)

Each expression changes at least **three regions** (brows, lids/gaze, mouth, cheeks, head/hood), not just the mouth.

| Expression | Brows | Lids / gaze | Mouth | Cheeks / jaw | Head / hood |
|---|---|---|---|---|---|
| Neutral | Level, slightly uneven | Relaxed, top of iris covered, gaze forward | Closed, faint one-sided curl | Relaxed | Upright, hood tip droops |
| Curious | One shoots up, the other stays | Wide on the raised side, side glance | Pursed and pushed to one side | — | Tilts and leans in, hood tip perks |
| Startled | Both high and arched | White shows above the iris, pupils shrink | Jaw drops, small open "O" | Jaw down | Head pulls back, hood tip flicks up, hair flares |
| Skeptical | One down, one up | Narrowed (lids tense), side-eye | Pressed flat, pulled to one side | Chin tucked | Slight turn away |
| Worried | Inner corners up (slanted) | Slightly lowered, gaze down and aside | Wavy, lower lip bitten | Chin dimpled | Hunched, hood droops |
| Determined | Down and pinched together | Tightened, straight ahead | Firm line, teeth gritted on one side | Jaw set | Chin up, slight lean forward |
| Amused | Relaxed and lifted | Cheeks push the lower lids up; one eye more closed | Lopsided grin, gap tooth shows | Cheeks squash up | Head tips back a little |
| Pleased | Soft and up | Closed into upward curves, with lid thickness and lashes (not "^^") | Wide warm smile, closed or slightly open | Cheeks up, warm glow | Gentle tilt, hood tip sways |

**Pairs most likely to be confused, and what separates them:**
- startled vs worried: brow shape (arched vs slanted) and jaw (dropped vs bitten lip)
- skeptical vs determined: asymmetric vs symmetric brows; side-eye vs straight gaze
- amused vs pleased: open eyes and lopsided grin vs closed eyes and soft smile

## 6. How expression readability is evaluated

1. **1× gameplay test:** every expression on the full character at 130 px, on the forest floor, in lantern light, not just on a dark card.
2. **Squint test:** the same at 50% size and blurred. The big shapes (brow angle, mouth mass, head tilt) must still read.
3. **Greyscale test:** expressions must read on value alone.
4. **Blind quiz sheet:**
   - all 24 faces (3 directions × 8) shuffled and unlabelled at 1×, with the answer key on a separate sheet
   - you, or anyone you show, can try naming them
   - an expression that is commonly misread gets reworked
5. **Difference table:** for each expression, which regions change versus neutral. Any expression changing fewer than 3 regions fails.
6. **Confusable-pair check:** the three pairs above are shown side by side at 1×.

## 7. Deliverables for this face checkpoint (Check-in F)

- **3 head sheets (A, B, C):** 8 expressions each, enlarged (head about 300 px).
- **1 gameplay sheet:** all 24 at 1× (full body) plus ×2, plus greyscale and squint versions.
- **In-context strip:** the neutral face of each direction composited into a crop of the current forest still, lantern-lit.
- **Blind quiz sheet** and its answer key.
- **Short notes:** what each direction does well or badly, and my recommendation.

**No face is finalised until you choose.** You can also combine, e.g. "C's shading with B's nose".

## 8. Forest refinement (step 2, only after the face is chosen)

Keeps the approved direction. Changes:

| Area | Change |
|---|---|
| Readability outside the lantern | Raise moonlight ambient and the mid-ground values, with a cool moon rim on the tops and edges of objects in shadow. Keep the deepest darkness for the frame edges and foreground. **Target:** mid-ground objects readable in greyscale at 1×, without losing the lantern's dominance. |
| Lighting artefact | Remove the diagonal "X" of light and mist. Replace the stretched noise with hand-placed moon dapples and mist shapes. |
| Distinctive silhouettes | 3 new tree and plant silhouettes: e.g. a corkscrew-trunk tree, a giant shelf-mushroom stump, a drooping glow-moss willow. 3 fern variants and 2 bush variants, placed in hand-made clusters. No identical prop more than 3 times per frame. |
| Textures | Soil with clods and root fibres. Moss as cushions with lit tops. Rocks with strata and lichen. Foliage painted with leaf-shaped strokes. |
| Landmarks | 2: a moss-covered **forager's shrine stone** with offering bowls (ties the culinary world in), and a tall **glowing mushroom-tree** as a vertical landmark |
| Snoutroot separation | A cool rim, a stronger contact shadow, standing on lighter packed soil next to a glowcap. A greyscale value-contrast check against its background. |
| Forager silhouette | Cool moon rim on the back edge; a mid-value path behind the figure; the hood shape kept clear of dark masses |

**Deliverable:** an updated 1080p still with greyscale, a ×2 crop, and a before/after against the current version. This is still a paint test; the in-engine build (R3–R6) follows afterwards as already approved.

## 9. Tools and pipeline changes

- **No installs.** Uses Paintkit v2, Pillow and numpy.
- **New `face.py` face rig in Paintkit:**
  - one parametric face per direction, driven by "action unit" style controls (brow raise or lower, inner-brow lift, lid tighten or raise, gaze, cheek raise, lip-corner pull or press, jaw drop, head tilt, hood-tip pose)
  - each expression is just a set of values, which guarantees consistency
  - the same controls later drive in-game blinks and expression swaps
- **Face painting at final size:** features are painted as forms with the stroke engine at a brush size chosen for the ~26 px face at 1×, so the enlarged view shows painting, not vector stickers.
- **Optional Krita hand-off:** an exporter for layered OpenRaster (`.ora`) files of the head (stdlib zip, no install), so you, or later an artist, can paint over the chosen face in Krita.

## 10. Order and checkpoints

1. Face rig plus the 3 directions × 8 expressions, readability sheets and quiz. **✋ Check-in F:** you choose or combine a direction.
2. Finalise the chosen face: full body front plus back view of the head, blinks.
3. Forest refinement still. **✋ Check-in G:** before/after review.
4. Then resume VX-1R R3–R6 (in-engine forest, market, gameplay, capture). That work is already approved and stays paused until here.

## 11. Decisions to approve

| ID | Decision |
|---|---|
| D-028 | Approve the face exploration (A/B/C × 8 expressions, readability tests, face rig) and Check-in F |
| D-029 | Approve the forest refinement as step 2, after the face choice, with Check-in G |
| D-030 | The B body (check-in A) is the baseline for all face directions |
