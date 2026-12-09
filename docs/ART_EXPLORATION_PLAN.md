# Night Market Forager — Art Exploration Plan

**Status:** Proposed, awaiting approval (2026-12-08). Planning and research only; nothing here is approved for production.
**Purpose:** Compare rendering approaches on the *same* subjects before choosing a pipeline (master prompt §6–7).

Legend: **[Owner]** = an established owner preference · **[Rec]** = Claude's recommendation · **[Open]** = an unresolved decision

---

## 1. What the owner has established

- **[Owner]** Characters and creatures sit between Hades and Don't Starve: painterly detail, expressive faces, slightly exaggerated and quirky anatomy, strong silhouettes, organic shapes.
- **[Owner]** Strong contrast between halves: the wilderness is eerie, mysterious, beautiful and dangerous; the market is warm, cozy, colourful, lively and funny.
- **[Owner]** Working identity: *whimsical, painterly dark fantasy with an illustrated storybook aesthetic, in an isometric or isometric-inspired view.* This is a creative direction, **not** an approved technical pipeline.
- **[Owner]** Isometric camera (D-003) and illustrated rather than pixel art (D-004) were approved earlier. The exact projection and the rendering pipeline are still open.
- **[Owner]** Meshy (AI 3D generation) is rejected.
- **[Owner]** Avoidance is the main way to deal with danger; combat must not become the core loop.

## 2. Analysis of the supplied references

| Ref | What it actually demonstrates | Adapt | Don't take |
|---|---|---|---|
| **A. Hades** (temple scene) | **Value design over detail.** Huge flat black shadow shapes make a graphic, comic-noir read. Each area uses a tight palette (red/black/gold, with cyan for the supernatural). A high diagonal camera. The character is tiny (~1/14 of screen height) but reads instantly: a bright, saturated figure on a dark, desaturated floor. Ornament concentrates where the eye should go (the door). | Graphic shadow shapes; a tight palette per area; a reserved "supernatural" colour; a bright player against muted ground; detail concentrated at focal points | Greek architecture, ornament language, characters, red/black colour scheme |
| **B. Don't Starve** (key art) | **Personality from simple forms.** Scratchy variable-weight ink lines, hatching, a paper-grain texture, a desaturated navy world with pops of red and yellow. Big blank eyes, spindly limbs, oversized heads and mouths. Cute and unsettling at once. Creatures are mostly one big shape plus a weird feature (one eye, all mouth). | "One big shape + one weird feature" creature rule; expressive eyes; a muted world with saturated character accents; a hint of paper/ink texture | Its cutout style literally, its line-heavy look everywhere, its characters and creatures |
| **C. Bastion** (floating market) | **Diorama composition.** A 2:1 diagonal view; the walkable floor is clearly lighter than its dense, saturated border of props and foliage; chunky hand-painted props with soft edges and almost no outlines; jewel-tone foliage clumps; the playable area floats in dark void, which frames it. The character is again small (~1/12 of screen height). | Floor-vs-border readability; chunky prop shapes; foliage clumps as framing; diorama edges fading into darkness or fog | Floating-island look, specific props, colour scheme |
| **D. Delicious in Dungeon** (shared meal) | **Warmth through composition.** Characters ring a single fire-lit pot; the food is the most saturated, most detailed and best-lit thing in the frame; the surroundings fall off into cool darkness. Ingredients are clearly creature-derived yet appetising (glossy highlights, colour variety). | Food as the brightest, most detailed element; a warm pool of light against cool dark at the market; creature-derived food that still looks tasty | Characters, creatures, dishes, setting |

### Additional references to gather by purpose
Collect these into `art/reference/` (local only, never shipped), each with a note on the quality it shows.

| Purpose | Look at | Quality it demonstrates |
|---|---|---|
| Eerie, beautiful forest | Hollow Knight (greener areas); Ori and the Blind Forest; Kena: Bridge of Spirits | Silhouette layering, glowing flora, colour-temperature contrast |
| Stylised isometric vegetation | Bastion; Transistor; Death's Door; Tunic | Foliage clumping, readable walkable space, 3D made to look illustrated (Death's Door, Tunic) |
| Painterly 2.5D | Cult of the Lamb; Death's Door; Children of Morta | 2D illustrated characters in a dimensional world; painted texturing |
| Unusual creatures | Don't Starve; Darkest Dungeon; Ooblets; Slay the Spire | Silhouette-first design; one big read plus one strange feature; unsettling-cute balance |
| Expressive stylised characters | Hades; Cult of the Lamb; Spiritfarer | Faces and posture readable at a small size |
| Warm fantasy markets | Spiritfarer; Cozy Grove; Wytchwood | Lantern light, clutter with hierarchy, inviting colour |
| Appetising food | Studio Ghibli food scenes; Spiritfarer; Venba; Delicious in Dungeon | Glossy highlights, steam, colour variety, plating |
| 2D / 2.5D animation | Cult of the Lamb (2D skeletal animation); Hades (3D models rendered to sprites); Don't Starve (cutout) | Which animation technique gives which feel at which cost |

**Commercial comparables** (positioning, not art): Battle Chef Brigade (hunt, then cook), Wytchwood (top-down crafting witch), Cult of the Lamb (two linked loops), Moonlighter, Dave the Diver, Cozy Grove.

## 3. Visual recipes (rendering styles combined into coherent looks)

**[Rec]** Three recipes to compare. All of them share the core: painterly fills, strong silhouettes, controlled glow, and contrast between the cool forest and the warm market.

| Recipe | Ingredients | Feel |
|---|---|---|
| **R1. Ink Storybook** | Selective dark ink contours (thicker on the outer edge), graphic Hades-style shadow shapes, flat-to-soft painted fills, a light paper/brush texture overlay, Don't Starve-grade creature weirdness | Most "illustrated book"; strongest personality; closest to the owner's starting hypothesis |
| **R2. Painterly Diorama** | Soft painted surfaces, almost no outlines (Bastion-like), chunky props, rich atmospheric colour and fog, rim light on characters | Lush and immersive; less graphic; risks looking softer and less distinctive |
| **R3. Graphic-Painterly Hybrid** | Painterly fills plus bold value blocking, ink only on characters, creatures and interactive objects, with environments mostly line-less | Readability rule built in (*ink means "you can interact with this"*); balances R1 and R2 |

**[Rec]** R3 is my hypothesis for the winner, because the outline itself becomes a gameplay signal. But it must be seen next to R1 and R2 before anyone decides.

## 4. Production pipelines compared

| | **A. Hand-painted 2D** | **B. Stylised 3D, fixed camera** | **C. Hybrid: 3D world + 2D characters** | **D. Painted 2D world + 3D-rendered sprites** |
|---|---|---|---|---|
| How | Painted props and ground; 2D characters animated with skeletal cutout rigs (Godot `Skeleton2D` or Spine) | Low-poly models with painterly shaders and hand-painted textures; orthographic camera; inverted-hull outlines | Environment as in B; characters as 2D illustrated rigs on camera-facing cards (the Cult of the Lamb approach) | Environment as in A; characters modelled and animated in Blender, rendered to 8-direction sprites with an ink shader (the Hades approach) |
| Character work | Each character drawn in **2 views** (front 3/4 and back 3/4), mirrored to give 4 directions | Model + rig once; any direction for free | 2 views + mirror, as A | Model + rig once; renders 8 directions |
| Depth sorting / collision | Y-sort and hand-made collision shapes; occlusion needs care | Automatic (real depth) | Automatic | Y-sort, as A |
| Lighting | 2D lights plus baked painted light; normal maps optional | Real 3D light, but it needs stylising | Real 3D on the world; characters need tuning to match | 2D lights; normal maps from renders |
| Looks illustrated? | Most naturally | Hardest; risk of looking "generic 3D" | World as B; characters as A | Characters can look "rendered" without a strong shader |
| Asset reuse / variation | Each prop painted; colour variants are cheap | High: kitbash, recolour, rescale | High (world) | Medium |
| Performance on this laptop | Very light (proven: 240+ FPS) | **Unknown — must be measured** (integrated GPU) | Unknown, as B | Very light |
| Who can make it | Painting needs an illustrator; Claude can make vector/ink assets by code and rig them | Claude can model simple stylised forms in Blender by script; complex organic models need a modeller | Mix of both | Blender modelling plus Claude's render pipeline |
| Biggest risk | Art throughput; keeping perspective consistent | Generic look; shader work | Matching two styles in one frame | Sprite memory; "rendered" look |

**Not recommended to prototype:** layered parallax 2D (Approach D in the master prompt). Parallax suits fixed side-on or front-on scenes, not a free-roaming isometric world. Parts of it (painted backdrops at the edges of clearings) can be folded into A.

## 5. Camera and perspective

| Option | Look | Gameplay | Production |
|---|---|---|---|
| True isometric (120° axes) | Stiff, technical | Diagonal controls feel odd | Rarely used in practice |
| **2:1 dimetric, diagonal** (Hades, Bastion) | Diorama, strong depth | Good for exploration and ambush tension; needs occlusion handling | Characters in 2 diagonal views + mirror |
| 3/4 overhead, axis-aligned (Don't Starve, Cult of the Lamb) | Storybook stage | Easiest controls and collision; faces more readable | Characters drawn front-on; simplest to paint |
| Free 3D camera | Flexible | — | Only possible with B/C; adds complexity |

**[Rec]**
- Keep **2:1 dimetric diagonal** for the forest (mystery, depth, diorama clearings).
- Test a **tighter, more frontal camera in the market** so faces, food and the counter read warmly. This turns the emotional contrast into a camera language too.
- **[Open]** Character scale. Hades and Bastion characters are small (~70–90 px at 1080p), while our Art Bible proposed ~190 px. I suggest **~120–140 px in the forest** with closer zoom in the market, to be confirmed in the prototype.

## 6. How the style carries across the game

| Area | Rule |
|---|---|
| Forest | Cool, desaturated base; graphic shadow masses; glow only on living things; mist hides the diorama edges |
| Market | The same shapes and ink rules, but warm lantern pools, higher saturation, more clutter and motion; a closer camera |
| Characters | One big readable shape; expressive eyes; a warm accent colour that pops in the forest |
| Creatures | "One big shape + one strange feature"; posture telegraphs behaviour; each has a light behaviour |
| Food | The most saturated, detailed and best-lit object on screen; glossy highlights; steam |
| UI | Paper and ink (the Almanac); same contour language; warm in the market, cool in the forest |

## 7. Proposed first bucket: VX-1, visual exploration of the forest vignette

**Objective:** build *the same small forest scene* in three approaches, in Godot, at real game scale, so the owner can compare looks, feel, performance and workflow effort side by side.

**Subjects (identical in each):** a small forest clearing corner (ground, 2 trees, undergrowth, fog), the player forager standing in it (idle loop + short walk), a Glowcap cluster (ingredient), a Snoutroot (creature, idle + alert pose), and the lantern light.

| Prototype | Approach + recipe | How Claude builds it |
|---|---|---|
| **P1** | A: hand-painted 2D + R1/R3 | Ink-and-fill art written as SVG by code (Godot imports SVG natively), with paper and brush texture shaders, a `Skeleton2D` cutout rig for the player and the Snoutroot, and 2D lights |
| **P2** | B: stylised 3D + R2/R3 | Low-poly stylised models made in Blender through the Blender connection, painterly toon shader + outlines in Godot, orthographic dimetric camera |
| **P3** | C: hybrid | P2's 3D clearing with P1's 2D characters on camera-facing cards (cheap once P1 and P2 exist) |
| *(Optional P4)* | D: 3D-rendered sprites | P2's character rendered to 8-direction sprites, placed in P1's 2D clearing. *Only if the owner wants it compared.* |

**Deliverables:**
- One screenshot per prototype at gameplay scale (1080p) from the same camera, plus enlarged crops.
- A lighting variation (lantern on vs dimmed).
- A short screen capture of idle and walk.
- Frame rate on this laptop for each prototype.
- A one-page workflow note per approach: hours spent, what was hard, what a full production would need.

**Acceptance criteria:**
1. All prototypes show the same subjects from the same camera angle.
2. Each runs at 60 FPS or more at 1080p on this laptop, or the shortfall is reported with an explanation.
3. The player, Glowcap and Snoutroot pass a greyscale readability check in every prototype.
4. The owner can answer the master prompt's eight prototype questions from the material.

**Out of scope:** gameplay, the market and the dish (planned as **VX-2** once one or two approaches are shortlisted), final art, audio.

**Honest limits:**
- Claude-made prototypes show the **technique, look and workflow**, not final commercial art quality.
- In P1 the art is vector/ink made by code. A human painter would push it further.
- In P2 the models are simple scripted shapes. A modeller would add organic detail.
- The comparison is fair between approaches, but the ceiling of each is higher than what the prototype shows.

**Risks:**
- P2/P3 may run slowly on the integrated GPU. That is useful information; the mitigations are a render-scale setting and baked lighting.
- Organic models made by script may look crude. Mitigation: keep shapes chunky and stylised (it suits the direction anyway).
- The approaches are not perfectly equal in effort; this is noted in the workflow notes.

**Effort:** medium-high; probably 2–3 working sessions. **Checkpoint:** after P1 and P2 are both done (P3 depends on them), and again at the end.

**Replaces:** Bucket 1 part 2 (the greybox isometric performance test). VX-1 measures performance on real candidate visuals instead of grey boxes.
