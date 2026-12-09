# Drawing technique study (research round 5, 2026-12-09)

**Why:** the owner judged design 5 a good start, but "I don't see much change" between versions. This round researches drawing and painting craft itself, then diagnoses why Paintkit's output looks alike no matter how the design changes. It ends with a list of painter upgrades and a sketch-first workflow.

## What the research says
**Sources**
- Light and form: Proko, Elements of Light and Shadow: https://www.proko.com/course-lesson/elements-of-light-and-shadow
- Muddy Colors, Core shadows and form shadows: https://www.muddycolors.com/2023/11/core-shadows-and-form-shadows
- Gurney, Light and Form: https://gurneyjourney.blogspot.com/2010/02/light-and-form-part-1_15.html
- Edges: Proko, Edges: https://www.proko.com/course-lesson/edges-part-1
- Draw Paint Academy, Edges: https://drawpaintacademy.com/edges/
- Edge control in simple forms: https://cursa.app/en/page/edge-control-hard-soft-and-lost-edges-in-simple-forms
- Value planning: Muddy Colors, Sketching Thumbnails: https://www.muddycolors.com/2012/10/composition-basics-sketching-thumbnails
- Proko, Notan Master Thumbnails: https://www.proko.com/course-lesson/project-notan-master-thumbnails
- Proko, Value Composition Thumbnails: https://proko.com/course-lesson/project-value-composition-thumbnails
- Design process: Creative Bloq, 15 tips for better creature design: https://www.creativebloq.com/features/15-tips-for-better-creature-design
- Proko, Detailed Thumbnailing: https://www.proko.com/lesson/detailed-thumbnailing
- Gnomon, Creature and Character Design: https://www.thegnomonworkshop.com/tutorials/creature-and-character-design
- Hand painting: 80.lv, How to make detailed textures: https://80.lv/articles/how-to-make-detailed-textures-hand-painting-tips

**Light and form**
- Every form splits into a *light family* (planes facing the light) and a *shadow family* (planes turned away), divided by the *terminator*.
  - The terminator is sharp under a hard light and wide under a soft one.
  - Just past it sits the *core shadow*, the darkest band of the form shadow. Beyond that, *reflected light* lifts the shadow but always stays inside the shadow family.
  - *Occlusion shadows*, where forms touch or crowd, are the darkest values of all. *Cast shadows* fall on neighbouring surfaces.
- Light and shadow must be designed as **two separate families**. Detail and texture live mostly in the light; shadows stay simple.

**Edges**
- Hard, soft and lost edges work as a set.
  - The eye goes to hard edges, so the hardest edges sit at the focal point.
  - Shadows hold the soft and lost edges, where neighbouring values merge.
- The classic mistake is every contour equally crisp, or equally fuzzy, which reads as indecisive and flat.
- A working rule per shape: 1–2 hard edges, a few soft, one lost. One common workflow softens everything, then re-sharpens only the focal area.
- Edges support the focal point; value, shape and saturation contrast carry it.

**Value planning (notan and thumbnails)**
- Before painting, design the picture in 2–3 values.
- Professionals make several small value thumbnails, pick one, and only then draw and paint. Dan dos Santos sends clients 3–4.
- A painting with a strong value design survives weak colour.

**Design process**
- Explore many quick silhouettes (Proko suggests about ten), and use gesture and poses to test anatomy.
- Choose one or two, then refine with line and light values. Line and value are kept on separate layers.

**Hand-painted surfaces**
- Don't use one colour across a surface: shift the hue with value (warm lights, cool shadows; at night, cooler and less saturated as values drop).
- Decide the light direction first and give each plane a base value.

## Diagnosis: why Paintkit's output looks alike from design to design
`paintkit2.Canvas.paint2` shades every shape the same way:
1. **Height comes from the outline alone** (`self.height(mm, thickness)`: an inflated, distance-based height). Every root, body, stone and leaf is shaded like a pillow, so different designs come out looking the same. Real forms have planes, ridges, hollows and an internal structure (skull, ribcage, a ridge along a root).
2. **One three-band toon ramp** (shadow, base, light, with fixed `bands`). There is no explicit terminator, no core shadow band, and reflected light only through the optional `bounce`. Light and shadow families are not designed separately, and shadows get as much stroke texture as lights.
3. **Ink on every edge, at one weight** (`ink`, `silhouette`), so no edge hierarchy is possible. That uniform outline is a big part of the cartoon read.
4. **No occlusion between parts.** Each part is painted on its own, so where a leg meets a body, or a root meets the ground, nothing darkens. Joins read as pasted.
5. **No value plan before painting.** Scenes are composed by placing props, not by designing a notan first, which is why the Deep's versions changed in content more than in structure.

## Planned Paintkit upgrades
These need the owner's go-ahead, because they change how everything renders.

| # | Upgrade | Fixes |
|---|---|---|
| U1 | **Construction height maps.** Build a form's height from primitives (ellipsoid masses, cylinders with a spine ridge, planes, creases) and pass it as `height=`. The skull, ribcage and pelvis become real volumes, and roots get a top ridge and flanks. | 1 |
| U2 | **Light and shadow families.** A new ramp with an explicit terminator (sharpness per light: hard for the moon rim, soft for the lantern), a core-shadow band, and reflected light capped below the light family. Stroke texture goes into the light family only; shadows are painted flatter. | 2 |
| U3 | **Edge hierarchy.** An `edges=` map controls ink and edge softness: hard on the light-side silhouette and at the focal point, soft on shadow sides, lost where a dark form meets a dark background. Removes the uniform outline. | 3 |
| U4 | **Occlusion pass.** After parts are united, darken creases and contacts (limb into body, prop into ground) from a blurred overlap mask. | 4 |
| U5 | **Notan first.** Every area still starts from a chosen 3-value thumbnail. Props are then placed to serve those value shapes, and a check compares the final greyscale against the thumbnail. | 5 |
| U6 | **Hue shift with value.** Shadows get cooler and less saturated as they darken (night). The lantern-lit light family gets warmer, so colour isn't a single tint. | surfaces |

## Workflow from now on
Each design goes through these steps, and the owner sees each one:
1. thumbnails
2. construction sketch (gesture, skeleton, masses)
3. value sketch
4. render

The first sketches are in `docs/run/r1/sketches/`.

## Results (design 6 concepts)

- `tools/art/paintkit/formpaint.py` puts U1–U4 and U6 into practice. It builds forms from constructed volumes (ellipsoids, capsules, smooth-blended joins, additive muscle bumps, carves). Each light has its own terminator, plus a core shadow and reflected light, and point lights fall off with distance. Occlusion comes from the height field, fur is painted as streaks along the flow, and edges are hard where lit and soft in shadow. The light family can be painted as flat planes (`flat`), and the shapes can be simplified so shadows fall in large masses (`normal_blur`).
- Gloamjaw colour concept: `concept_gloamjaw.py` → `docs/run/r1/concepts/gloamjaw_concept_sheet.png`.
- Moonroot Deep colour concepts of plans B, C and D: `concept_deep.py` → `docs/run/r1/concepts/deep_concepts_sheet.png`. These replace the colourless notan sheet the owner couldn't read.
- Owner note: creature rigging and animation must reach the same standard as these concepts. That means posing parts built from formpaint volumes, so the lighting holds up when they move.
