# Forest slice: the production standard

**Status:** proposed with FS-8 (2026-12-09), for the owner's approval. Once approved, this page is the bar new content is held to. The detail lives in the docs linked here.

## What the slice is
One forest clearing, playable from start to finish:
- **The forager:** walks and runs in 8 directions with the lantern, which can be dimmed.
- **Gathering:** she picks glowcaps into her basket.
- **The snoutroot:** a light-shy creature that wanders, notices her, freezes, then calms down or flees and burrows.
- **The clearing:** sways, pulses and drifts around her.

The slice was built in FS-1…FS-8 (slice/FOREST_SLICE_PLAN.md, one checkpoint per bucket).

## The look
- **VF-A (the forager) and VF-B (the environment)** are the approved targets (ART_BIBLE §6–§9).
  - Everything is painted by Paintkit in code, with colour, normal, emission and bloom maps.
  - No AI image generators and no Meshy.
  - There's no restyle without discussion.
- **Lighting:** VF-B's grade, evaluated live in our own canvas shaders with a light data texture (T-3).
  - Lantern pool ÷ outside ≥ 2.3 with the lantern bright, checked with `fs1_compare.py` statistics (FS-6: 2.53–2.61 with everything moving).
- **Reserved signals:** warm amber means "you can interact" (D-039). Cyan glow belongs to the world.

## Art method
- **Posable painters** for anything that animates:
  - forager_rig / forager_views
  - snoutroot_rig
- **Rest pose = the approved painting:**
  - The rest pose reproduces the approved painting pixel for pixel, and that's checked.
  - All frames of one character share one canvas (the grain depends on canvas size).
- **Views:**
  - the forager: 5 painted views mirrored to 8 (D-037)
  - small creatures: 3 painted views mirrored to 6 (D-040)
- **Animation standards:** ART_BIBLE §11.
  - Locomotion is distance-driven with planted feet.
  - Idle loops start on the still.
  - Environment motion is done in shaders, never as repainted frames.
- **Exporters are cached and all-core:** `export_forager_views.py --all`, `export_snoutroot.py`, `export_forest.py`.

## Engine conventions (TECHNICAL_ARCHITECTURE §3)
- **One y-sorted World:** origin = foot = sort point. Long props are cut into sort strips.
- **Occlusion:** props ≥ 150 px tall become occluders, with a see-through window and silhouette for the forager and the creature (D-038).
- **Frame order by `process_priority`:** input/capture, player, animation, gathering, creature, occlusion, camera, lights.
- **Tuning:** every gameplay number lives in a tuning resource with an F6 section. Debug views are F3, F7 and F9.

## Performance (FS-8, Intel UHD laptop, 1080p, plugged in)

| Run | Avg fps | 1% low | Script ms | Notes |
|---|---|---|---|---|
| Typical play, 73 s, everything on | 163 | 56* | 0.8 | 371 MB textures, ≤ 148 particles, ~9 lights |
| Same route, 2× stress | 111 | 38* | 1.2 | ~19 lights, ≤ 285 particles |
| Slowest view the player can reach, 30 s | 121 | 43* | – | |

\* The 1% low is set by a ~19 ms frame once every 128 frames, present even when standing still. The owner called it minimal (2026-12-09); see FS8_CHECKPOINT.

## Workflow
- **One detailed plan per bucket, one approval:** build all parts, then stop at a checkpoint.
- **Testing:**
  - each probe once per change set
  - one normal and one stress run at the checkpoint
  - small hitches recorded once, not hunted
- **Repository:** commit and push to ethan-tooms/MagicForest2D, and keep the docs synced (ART_BIBLE, ASSET_MANIFEST, TECHNICAL_ARCHITECTURE, DEVELOPMENT_ROADMAP, DECISIONS, the slice plan).
