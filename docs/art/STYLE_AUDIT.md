# Style audit: does it look like the same game as the forager? (2026-12-13)

**Why:** the owner saw the forager carrying a dish in the rig test and said the dish "seems out of place, in the wrong game". The dish and ingredient sheets came out of GPT in a glossy mobile-icon style, while the forager is drawn with thick dark-plum outlines and flat colour. My earlier critic passes asked "is this good art?" instead of "is this the same game?".

**How:** `tools/art/style_audit.py` measures every cut-out sprite against the forager's rig parts. The results are in `STYLE_AUDIT_DATA.md`.
- **Outline:** how dark the silhouette edge is.
- **Flatness:** how much of the inside is a few flat colours, rather than gradients and gloss.

The numbers are a guide only. Even some of the forager's own script-made parts fail them. So each verdict below is my eye on a contact sheet at game size.

## The rule (from now on)

- **The forager's rendering applies to:**
  - characters
  - creatures and spirits
  - anything you pick up, carry or use: ingredients, dishes, notes, materials, harvestable plants

  That means a thick dark-plum outline, flat colour with hard-edged shadows, and no gloss. These are what the player reads and acts on.
- **Background plants, rocks, arches and ground decals** may use a lighter, coloured outline and softer painting, so they sit back. Cult of the Lamb does the same. They must still not be glossy or airbrushed.

## Verdicts

| Art | Verdict | Fix |
|---|---|---|
| Dishes (`icons/dishes`) | **Fail.** Glossy, airbrushed, no dark outline, painted steam | Regenerate: prompts 57 (icons) and 58 (world props) |
| Ingredients (`icons/ingredients`) | **Fail.** Glossy, outline too light | Regenerate: prompt 56 |
| Harvestable plants in the kits (glowcap, thornberry bush, rice, sap) | **Fail** under the rule: interactable but drawn as background | Cut from the 56 ingredient art, or add an outline pass in the shader for pickups |
| Tallowtoad (`spirits/toad`) | **Fail.** Pale, no outline, soft | Prompt 59 (restyled design). So the current Tallowtoad is not final |
| Warden (`spirits/warden`) | **Fail**, already being redesigned | Prompt 55: add the forager and the style lock when generating |
| Pim (`spirits/pim`) | **Close.** Dark edges, flat colour | Redesign pending (47): add the forager and the style lock |
| Almanac creature plates (`almanac`) | **Fail** for in-world use. Fine as book illustration only if the creature sprites match the forager | Regenerate with the creatures in G-5 |
| Materials, notes, camp props | **Near.** The outline matches, but the rendering is shinier (bell, bottle, glass) | Low priority: redo with the lock when convenient |
| Yard stations, stall | **Near.** Outlines present, some gloss and fine detail | Low priority |
| Forest kits (hollow, fen, thorn, deep) and decals | **Pass as background** under the rule | Keep; watch for gloss |
| Forager rig parts | **Bar** | n/a |

## Order

1. Dishes (57, then 58).
2. Ingredients (56).
3. Tallowtoad (59).
4. Pim and the Warden redesigns (47 and 55) with the lock.
5. Props when convenient.
6. Creatures with G-5.

The rig gate also waits on 57/58: the forager can't be signed off carrying a dish from another game.
