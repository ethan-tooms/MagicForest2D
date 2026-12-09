# Night Market Forager — Asset Manifest

**Status:** v2 (2026-12-08). Visual foundation approved (D-032). All production assets follow docs/ART_BIBLE.md v3 and must match the approved references.

Status key: `Planned` · `Style test` · `In production` · `Awaiting review` · `Approved` · `Integrated`

## Approved references (D-032) — every asset must match these

| ID | File | Generator | Status |
|---|---|---|---|
| VF-A | docs/art/approved/VF-A_forager_character.png (front, 8 expressions, blinks, back of head) | tools/art/paintkit/build_face_final.py | **Approved** (owner, 2026-12-08) |
| VF-B | docs/art/approved/VF-B_forest_environment.png (+ _grey) | tools/art/paintkit/forest_still2.py | **Approved** (owner, 2026-12-08) |

## Forest slice set (FS-1…FS-8; exported to game/assets/forest/)

| ID | Asset | Bucket | Outputs | Status |
|---|---|---|---|---|
| FS-A01 | Clearing ground plate (VF-B layout, larger than screen) + packed-soil/moss/track decals | FS-1 | colour (single 3072×1728 plate), dapple/emission map | Integrated — accepted (FS-1) |
| FS-A02 | VF-B props & plants as separate sprites (trees, stump, willow, mushroom-tree, shrine, rocks, ferns, bushes, moss, log) | FS-1 | colour, _n, _e, _g, foot point; + 39 canopy crowns (D-036) | Integrated — accepted (FS-1) |
| FS-A03 | Atmosphere: mist banks, dapples, moon shafts, canopy/fern frame | FS-1 | mist, shafts, frame, vignette, sparkle kernels | Integrated — accepted (FS-1) |
| FS-A04 | Forager static sprite (VF-A body, face A neutral) | FS-1/FS-2 | colour, _n, _e (lantern) | Integrated (static) — accepted (FS-1); moves as the player — accepted (FS-2) |
| FS-A05 | Forager directional idle/walk/run (5 views mirrored to 8) | FS-3 | sheets + JSON | FS-3b-1: view stills S/SE/E/NE/N (+ mirrors) in anim/views/ with views.json (lantern offset per direction), accepted 2026-12-08. FS-3b-2: walk sheets in anim/walk/ (S/N 16, SE/NE 24, E 32 frames; colour, normal, emission, cropped glow) + walk.json. FS-3a test sheet and method-B cut-outs removed. FS-3b-3: run (S/N 24, SE/NE 36, E 48), idle (12 + blink frames for S/SE/E), settle (4 entries × 6) in anim/run, anim/idle, anim/settle with per-view JSON; all sheets repainted on one canvas with headroom (stills and walk included) |
| FS-A06 | Forager harvest + face A expressions at gameplay scale | FS-5 | sheets | Built: 5 views × 16 frames (colour, _n, _e, _g; `anim/harvest/`), determined → pleased, held cap; 22.9 MB |
| FS-A07 | Glowcap clusters (2–3 variants) + picked state | FS-5 | colour, _n, _e | Built: 3 clusters (variants B and flat-cap C), 15 pick states with cut stubs (1.8 MB), HUD icon `assets/ui/icon_glowcap.png` |
| FS-A08 | Environmental animation (sway/pulse frames or shader params), fireflies, spores | FS-6 | shader params | Built: shader sway/drape/pulse (no new textures), fireflies, spores and shaft motes moved from script (shaft motes reuse `fx/spark_spore.png`); 0 MB added |
| FS-A09 | Snoutroot: idle sniff, walk, alert, flee, burrow (directional) | FS-7 | sheets + JSON | Built: 3 views (W, SW, NW; mirrored to 6) × idle 16 / walk 12 / alert 6 / flee 8 / burrow 14 / emerge 18 (colour + normal, `anim/snoutroot/`), burrow mound, home-patch decal, track print; 18.8 MB |

## VX-1 visual exploration set (same subjects in each approach)

| ID | Asset | Approaches | Purpose | Animations | Status |
|---|---|---|---|---|---|
| VX1-01 | Forest clearing corner (ground, 2 trees, undergrowth, fog) | P1 2D, P2 3D (reused in P3) | Environment look, readability, performance | foliage sway | P1 + P2 reviewed; superseded by P3 set |
| VX1-02 | Player forager | P1 2D rig, P2 3D model (P1 rig reused in P3) | Character appeal at game scale | idle, short walk | P1 + P2 reviewed; superseded by P3 set |
| VX1-03 | Glowcap cluster | P1, P2 | Ingredient readability + glow | pulse | P1 + P2 reviewed; superseded by P3 set |
| VX1-04 | Snoutroot | P1, P2 | Creature personality | idle, alert pose | P1 + P2 reviewed; superseded by P3 set |
| VX1-05 | Lantern light | all | Lighting style | on / dimmed | P1 + P2 reviewed; superseded by P3 set |

## VX-1 P3 shared set (proposed, D-025; rendered three ways: P3-A 2D, P3-B hybrid, P3-C 3D)

| ID | Asset | Purpose | Animations | Status |
|---|---|---|---|---|
| P3-00 | Shared design sheet (forager, snoutroot, glowcaps, hero tree) + layout file | One design rendered three ways | expression set | Approved as baseline; superseded by VF-A/VF-B |
| P3-01 | Clearing set (painted plate / proxies / 3D set; hero tree + 2 trees, log, roots, stones, undergrowth) | Environment depth + detail | foliage sway | Planned |
| P3-02 | Forager (redesigned, culinary gear) | Character appeal at ~130 px | idle, walk (toward + away) | Design + 2× painted asset Awaiting review; rig/animation Planned |
| P3-03 | Glowcap clusters (appetising) | Ingredient readability, culinary identity | glow pulse | Planned |
| P3-04 | Snoutroot (redesigned, tuber back) | Creature personality | idle sniff, alert | Planned |
| P3-05 | Lantern + moon + fog light scenario | Lighting comparison | on / dimmed | Planned |

## VX-1R proposed set (only what the two validation scenes need; D-026)

| Scene | Assets | Status |
|---|---|---|
| Characters | Forager refined (2 views, rig parts, idle/walk/pick), Snoutroot refined (idle/alert/scurry), glowcaps refined (2 clusters + picked state) | Superseded by VF-A + forest slice set |
| Forager face (Refinement 2) | 3 face directions (A refined, B distinctive, C painterly) x 8 expressions; head sheets, 1x/greyscale/squint/x2, in-context strip, blind quiz (docs/vx1/r/faces/) | **Approved** as VF-A (D-032) |
| Forest clearing | Ground plate + height/normal, 3 trees, roots, log, stones, 3–4 unusual plants, foreground framing set, canopy/fog/spores/fireflies | Paint-test still reviewed (check-in A); refined still + new props (designs3: 3 trees, 2 ferns, 2 bushes, strata rock, moss cushion, shrine stone, mushroom-tree) **Approved** as VF-B (D-032); in-engine build = FS-1 |
| Market vignette | Stall + awning, ~8 food/display items, lanterns, cauldron/grill, 2 background stall silhouettes, steam/smoke/embers, spirit customer silhouette | Deferred to VX-2 |

VX-2 (later): market stall + one dish in the shortlisted approach(es).

## Throwaway test assets (not production)

| Asset | Where | Note |
|---|---|---|
| Code-generated placeholder sprites | `game/scripts/tests/placeholder_art.gd` | Performance testing only; to be deleted |

## Reference material (never shipped)

| File | Source | Use |
|---|---|---|
| ref_01 glowing mushroom forest | Supplied by owner | Forest mood/palette |
| ref_02 armored character turnaround | Supplied by owner | Not adopted (style/role mismatch; see D-011) |
| ref_03 mushroom spirit illustration | Supplied by owner; appears to be from an existing work | Creature archetype inspiration only |
| ref_04 spirit night market | Supplied by owner; signed "Soundog-2031" | Market mood/palette only |
