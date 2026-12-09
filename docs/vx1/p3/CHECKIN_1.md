# P3 · Check-in 1: painted designs and Paintkit

**Status: Awaiting review.** P3-A, P3-B and P3-C have not been started. The check-in question is whether the painted quality is a clear step up from P1/P2 and good enough to build all three approaches on.

## Deliverables

| File | What |
|---|---|
| `design_sheet.png` | The shared designs: forager front ¾ and back ¾, 4 expressions, snoutroot idle and alert, glowcaps, hero tree, palette, plus a game-scale strip and a greyscale preview |
| `game_scale_strip.png` | 1× game scale (player 130 px at 1080p), greyscale 1×, and a ×2 nearest-neighbour enlargement |
| `game/assets/vx1/p3/shared/forager_front_2x*.png` | One finished asset at 2× source resolution: colour, normal map, emission map |
| `game/assets/vx1/p3/layout.json` | The shared scene layout, camera and light scenario all three approaches will use |
| `tools/art/paintkit/` | Paintkit engine (`paintkit.py`), designs (`designs.py`) and the sheet builder (`build_sheet.py`) |

## What changed in the method (vs P1's SVG)

- **Every part is painted as raster, with form.**
  - An inflated height field drives light and shadow in soft painterly bands.
  - Colour is jittered in clumps, then flattened into paint dabs by a Kuwahara oil filter and dragged along the form by line-integral convolution.
  - Bristle streaks, accent strokes, and cool rim plus warm bounce light are layered on top.
- **The ink line varies in weight:** heavier on the shadow side, broken on the lit side.
- **Cast shadows and occlusion** fall from every part onto the parts underneath; this is where the depth inside a character comes from.
- **Normal and emission maps** come out of the same paint pass, so Godot can relight the sprites (P3-A) or the billboards (P3-B).
- **The new designs carry the culinary identity:**
  - forager's cook gear: ladle, spice pouches, stained apron, herb basket
  - the snoutroot's crop of tubers and sprouts
  - glowcaps with warm, edible-looking gills
  - Don't-Starve-style quirk: crooked hood tip, star-nosed snout on spindly root legs, the tree's knot-face

## Honest assessment

**Better than P1:**
- the characters have painted volume, texture and an inner light structure
- the expressions read
- the creature has a clear personality

**Not yet at the Hades bar:**
- Shapes are still built from ellipses and tubes, so silhouettes are clean but a little stiff.
- Brushwork is convincing at large size and mostly disappears at 1× game scale; it becomes "soft painted" rather than visibly brushy.
- The faces lean towards generic "cute".

**Greyscale finding:** at 1×, the snoutroot's mid-brown hide sits too close in value to the forest floor. The forager and glowcaps separate well. Fix planned for P3-A/B/C: a lighter belly, a stronger rim, and darker ground under the creature.

**Krita:**
- Installed but not used yet.
- Layered Krita-openable masters (one layer per part, OpenRaster `.ora`) are planned for P3-A.
- That is also where an optional owner paint-over would happen.

## Effort log

| Step | Time (Claude working time, approx.) |
|---|---|
| Tool installs (Krita, numpy, Pillow, ffmpeg) | 5 min |
| Paintkit engine, including 2 tuning passes | ~1.5 h |
| Designs (5 subjects, 2 revision passes) | ~2 h |
| Sheet, game-scale strip, asset export | ~30 min |
| Render time for the full sheet | ~50 s |

Design changes are cheap: every subject is a script, so a fix like "make the snout shorter" is a re-run, not a repaint.
