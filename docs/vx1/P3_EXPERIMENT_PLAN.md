# VX-1 · P3 Experiment Plan — three improved approaches

**Status: Approved (owner, 2026-12-08). Step 0 done; check-in 1 Awaiting review (vx1/p3/CHECKIN_1.md).** Tools approved: Krita, numpy + Pillow, ffmpeg.

This is an exploratory art and rendering checkpoint. It is **not** a production pipeline decision; that stays with D-022 and ART-1.

## 1. What the owner asked for (2026-12-08 review)

- **P1 verdict:** preferred direction, cohesive and fast. But the procedural SVG looks too simple and vector-like, and the environment lacks depth and detail.
- **P2 verdict:** shows the value of real depth and light. But it looks generic and low-poly, the characters lack personality, and the 1% lows are a concern.
- **Experiment:** compare three approaches on an identical scene.
  - **P3-A Improved 2D:** a proper hand-painted asset workflow.
  - **P3-B 2D-first hybrid:** illustrated art plus selective 3D depth, light and shadow, without "sprites pasted on 3D terrain".
  - **P3-C Improved 3D:** can 3D become painterly, expressive and distinctive?
- **Quality bar:** a big step up in art quality. Original illustrated fantasy combining:
  - Hades' polish
  - Don't Starve's quirky personality
  - Delicious in Dungeon's culinary identity
- **Method change required:** don't just add detail to the existing SVGs or primitives; rethink how assets are made and rendered.
- **Deliverables:** idle and walk samples, a greyscale test, and full performance metrics. Then an honest comparison and one recommendation.

## 2. The core change: how the art gets made

P1 and P2 hit the same ceiling. Their shapes were *described* in code: SVG paths and Blender primitives. The new method is to paint pixels and sculpt forms, so that light, texture and brushwork exist in the asset itself.

All three approaches share one new tool I would build: **Paintkit**, a raster painting toolkit (Python with numpy and Pillow).

- **Brush engine:** stamps textured brushes along strokes, with pressure taper, bristle streaks, colour jitter, wet edges and dry-brush breakup on a paper grain. This replaces flat vector fills.
- **Form-driven shading:** each asset gets a height/normal field, so shadows, mid-tones, bounce and rim light follow the 3D form. Strokes follow the form's direction, as a painter's would.
- **Ink with life:** variable-weight, slightly broken ink line, heavier on the shadow side and on overlaps. This replaces the uniform SVG stroke.
- **Output per asset:** colour, normal map, emission mask, and for P3-B/C a height or texture map. Godot can then light 2D sprites as well as 3D ones.
- **Masters:** layered Krita files (`.kra`), so the owner, or a future artist, can open any asset, paint over it and re-export.

**Krita's role, honestly:**
- It is where layered masters live and where paint-overs and corrections happen.
- It also tests whether a Krita-based workflow is pleasant for production.
- I cannot paint by hand with a stylus. Most of my brushwork will come from Paintkit scripts, with Krita for assembling and finishing.
- If you'd like to try a paint-over yourself on one asset, that is a very useful data point for production feasibility. It's optional.

## 3. Shared constants (so the comparison is fair)

| Constant | Locked value |
|---|---|
| Scene | One clearing, about 22 × 12 m: 1 gnarled hero tree plus 2 supporting trees, 3 glowcap clusters, 1 fallen log, roots, stones, border undergrowth, 1 player, 1 snoutroot |
| Positions | One layout file shared by all three (world metres, converted for 2D) |
| Camera | True dimetric orthographic, pitch 30°, yaw 45° (D-023). Player about 130 px tall at 1080p. **P1 used a squashed top-down view, so the new 2D version re-projects to this camera.** |
| Lighting scenario | Cool low moonlight, warm lantern (on / dimmed), cyan glowcap pulse, ground fog. Same colour values everywhere. |
| Designs | One shared, newly designed character, creature and mushroom sheet (step 0), rendered three ways |
| Animation | Player idle (3–4 s loop) and walk (towards and away from the camera). Snoutroot idle sniff and alert. |
| Capture | Same harness, autopilot route and screenshot framings as P1/P2. P1 and P2 stay as baselines. |

### New shared designs (step 0)

These go beyond the P1 shapes, aiming at a quirky, appetising, storybook dark fantasy.

- **Forager:**
  - Oversized hood with a crooked tip; big expressive eyes.
  - Cook's gear tells you who they are: a ladle on the belt, spice pouches, a herb-stuffed basket, the lantern on a forked pole.
  - Readable silhouette from both diagonals.
  - Expression set: neutral, curious, startled, pleased.
- **Snoutroot:**
  - A rooty, tuber-backed forager beast; its back reads as a harvestable "crop" (culinary identity).
  - Long twitching snout, nervous ears, stubby legs.
  - Idle: sniffing and snuffling. Alert: ears up, freeze, back roots bristle.
- **Glowcaps:**
  - Must look *edible*: plump caps, gill detail, a dewy sheen, glowing spots.
  - Cluster variants. The glow pulses like breathing.
- **Hero tree:** twisted, leaning, Don't-Starve-style silhouette, with a knot-face hint, shelf fungi and hanging moss.

## 4. The three approaches

### P3-A — Improved 2D ("painted raster rig")

| Area | Method |
|---|---|
| Assets | Paintkit raster paintings at 2× game scale (player source about 260 px tall), layered Krita masters |
| Environment | The ground is one **painted set plate**, not tiles: worn path, moss, leaf litter and roots painted in, with painted contact shadows and ambient occlusion. Separate y-sorted props only where the player can walk behind something. Foreground canopy and grass on parallax layers. |
| Depth and light | Normal-mapped sprites (Godot CanvasTexture), so the lantern lights the side of each form that faces it. LightOccluder2D shadows from trunks and the log. Painted cast shadows that fall away from the moon. |
| Animation | Godot Skeleton2D with **mesh deformation** (Polygon2D weights) for soft bending of the hood, cloak, belly and ears, replacing rigid cutout parts. Swapped face frames for blinks and expressions. |

### P3-B — 2D-first hybrid ("painted set with a hidden 3D skeleton")

**Idea:** everything you see is painted, but a hidden low-detail 3D *proxy* of the clearing supplies depth, height, normals and shadow surfaces.

1. Build rough proxy geometry in Blender: ground relief, trunks, log, rocks.
2. Render guide passes from the locked camera: depth, normal and AO.
3. Paintkit paints the colour plate **on top of those passes**, so the paint matches the geometry exactly.
4. In Godot (3D, orthographic), the painted plate is **camera-projected onto the proxies**. Real lantern light falls on it, and true shadows fall across the painted ground and up tree trunks.
5. Characters are P3-A's painted rigs on 3D billboards, with normal maps. They are lit by the same lights, cast real shadows onto the painted ground, and are hidden behind trunks and foreground grass by depth.
6. Selective true 3D: drifting leaves and spores, fog cards that sit between layers, light shafts.

**How it avoids the "pasted sprite" look:**
- one shared light rig
- one palette and one brush across world and characters
- real contact shadows
- feet tucked into foreground grass
- characters shaded by the same lantern direction as the world

**Production fit:** clearings are hand-designed (D-019), so each is painted once. The camera only pans, so projected paint never distorts.

### P3-C — Improved 3D ("sculpted and hand-painted 3D")

| Area | Method |
|---|---|
| Modelling | Shape-language-first, not primitives: curve-skinned gnarled trunks with taper and twist; character and creature built from skin/metaball bases, remeshed, given scripted sculpt strokes (bulges, creases, droops), then reduced to game polycount |
| Textures | **Hand-painted textures**: Paintkit paints in UV space, guided by Blender-baked AO, curvature and cavity, with brush strokes, painted light and shadow, and ink lines for creases. This is the classic hand-painted-texture look, not flat colours. |
| Faces | 2D painted face textures with swappable expressions (blink, curious, startled), for personality and readability |
| Shading | Toon ramp with 3 painterly bands, hatching in the shadow band, coloured rim light. Outlines only on character and creature silhouettes, with creases inked in the texture. A screen-space edge pass only if Compatibility supports the depth texture (to verify). |
| Animation | Proper Blender armature with squash-and-stretch bones; keyed idle, walk and alert |
| Optimisation | Baked lighting for moon and ambient (LightmapGI, Compatibility support to verify in 4.7), no realtime moon shadow, at most 4 dynamic lights, MultiMesh foliage, merged static meshes, one texture atlas. Target under 150 draw calls. |

### P4 (3D-rendered sprites)

Still deferred. P3-C will show whether the 3D models are good enough to be worth rendering into sprites.

## 5. Tests and recordings

- **Idle and walk samples** for each approach, recorded with Godot's built-in `--write-movie` (MJPEG `.avi`, no install). Converting to MP4/GIF needs ffmpeg, which is optional.
- **Greyscale readability test:**
  - Capture mode adds a luminance-only screenshot and a blurred "squint" version for each approach.
  - It reports value contrast (ΔL) of player, snoutroot and glowcaps against their surroundings.
- **Performance:** extend the harness. Each figure is the median of 3 runs on mains power.
  - **Smoothness metrics:**
    - average FPS
    - 1% low
    - p99 frame time
    - frame-time standard deviation (consistency)
    - % frames over 16.7 ms
    - worst frame
  - **Counts:** draw calls and VRAM.
  - **Output:** a frame-time graph image.
  - **Coverage:** both renderers, plus a **stress variant** (3× creatures, extra particles) to measure headroom.
- **Workflow log:** hours per asset and per step, what was hard, and what scaling to about 8 clearings and about 10 creatures would take.

## 6. Acceptance criteria

**Performance** (best renderer, 1080p fullscreen, this laptop):

| Measure | Target |
|---|---|
| Average FPS | ≥ 90 |
| 1% low | ≥ 60 |
| Frames over 16.7 ms | ≤ 1% |
| Stress variant average FPS | ≥ 60 |
| Draw calls and VRAM | Recorded (VRAM target under 512 MB) |

**Art** (you judge; my checklist):
1. At game scale it reads as **painted illustration**: not vector clip-art (A/B), not low-poly (C).
2. Player and snoutroot show personality in idle; expressions read at about 130 px.
3. Glowcaps look appetising and cookable (culinary identity).
4. The clearing has depth:
   - foreground, midground and background
   - contact shadows
   - light falling off across forms
5. Greyscale: player, creature and glowcaps separate clearly from the background.
6. P3-B only: characters look lit by the same world, not pasted on.
7. All three use the identical layout, camera, designs and light scenario.

**Comparison:** a final scorecard covering visual quality, performance, production feasibility (hours and skills needed) and fit with the game's identity, with one recommendation.

## 7. Order, dependencies and checkpoints

| Step | Work | Depends on |
|---|---|---|
| 0 | Build Paintkit. Create a shared design sheet (forager, snoutroot, glowcaps, hero tree) and a shared layout file. | Tool approval |
| ✋ **Check-in 1** | Show the design sheet and one fully painted asset. **Stop if the painted quality isn't a clear step up**, before three approaches are built on it. | — |
| 1 | P3-A Improved 2D | Step 0 |
| 2 | P3-B 2D-first hybrid (reuses P3-A character rigs and Paintkit) | Steps 0–1 |
| 3 | P3-C Improved 3D (needs only step 0) | Step 0 |
| 4 | Extend the harness; capture, record, greyscale-test and benchmark all three | 1–3 |
| ✋ **Checkpoint 2** | Comparison scorecard, recordings, metrics, recommendation | 4 |

## 8. Tools — needing your approval

| Tool | Why | Install | Notes |
|---|---|---|---|
| **Krita 5** (free, GPL) | Layered masters, finishing, owner paint-overs; tests a Krita production workflow (D-005) | `winget install KDE.Krita` | If declined, Paintkit still works, but there is no paint-over workflow test |
| **numpy + Pillow** (Python) | Paintkit's raster engine | `pip install --user numpy pillow` | Fallback: Blender's bundled Python has numpy, but is much clumsier for this |
| **ffmpeg** (optional) | Turn `.avi` recordings into MP4/GIF | `winget install Gyan.FFmpeg` | Not required |

Already installed and unchanged: Godot 4.7.2, Blender 5.3.

Not used: Meshy (D-021) and AI image generators (D-006).

## 9. Risks (honest)

- **Quality ceiling of tool-made art.**
  - Paintkit will be a clear step beyond flat SVG.
  - But Hades-level illustration is made by expert painters, and I paint with scripts, not a hand.
  - If none of the three reaches the bar, the honest result is a pipeline plus a plan for a human hand on hero assets: you, or a contracted illustrator.
  - The workflow log will make that cost visible.
  - Check-in 1 exists to catch this early.
- **P3-C** may still struggle to look hand-made; script-driven sculpting is limited. It is the riskiest approach for art quality.
- **P3-B** is the most technically novel: camera projection, depth sorting between billboards and proxies. It may need extra iteration.
- **Effort:** this is substantially bigger than P1/P2, roughly 2–3× their combined effort. Most of that is Paintkit and the new designs, which all three reuse.
