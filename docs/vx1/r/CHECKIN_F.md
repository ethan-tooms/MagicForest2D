# VX-1R · Check-in F: forager face directions

**Status: Reviewed (owner, 2026-12-08).** Direction **A** chosen for its expressions (D-031), as a basis the owner may revise as the game develops. Next: finalise A, then the forest refinement (Check-in G).

All three directions keep the hood, clothing, basket, lantern, silhouette and the check-in A **B body** (D-030). Only the head and face change.

## Deliverables (all in `docs/vx1/r/faces/`)

| File | What |
|---|---|
| `head_sheet_A.png`, `head_sheet_B.png`, `head_sheet_C.png` | 8 expressions per direction, enlarged (hood about 300 px) |
| `gameplay_sheet.png` | All 24 at 1× gameplay size (character about 130 px), plus greyscale and squint (50% + blur) |
| `gameplay_x2.png` | All 24 at ×2, nearest neighbour |
| `in_context.png` | The neutral face of each direction in the real forest still, at the player spot and lantern-lit, beside the check-in A face; 1× and ×2 |
| `confusable_pairs.png` | startled/worried, skeptical/determined and amused/pleased side by side, 1× body and enlarged head |
| `quiz.png`, `quiz_x2.png` | Blind quiz: 24 faces shuffled and unlabelled. **Answer key: `quiz_answers.md`** (don't open it first) |
| `difference_table.md` | Which regions change versus neutral, for each expression |

## What changed from the check-in A face (all directions)

- **Eyes** are now lid-shaped openings, not ellipses:
  - a heavy upper lid covers the top of the iris
  - the lower lid is a lost-and-found line
  - the catchlight is small and off-centre
  - white shows above the iris only when startled
- **Brows** do the acting. Their raise, inner lift, arch and pinch change in every expression, and the fringe was shortened so they sit on skin.
- **Nose** is a real form, with a bridge shadow, a lit tip, nostrils and a cast shadow.
- **Mouth** is asymmetric:
  - Shapes vary: one-sided curl, pucker, open O, pressed line, bitten lip, one-sided grit, lopsided grin, warm smile.
  - The gap tooth shows whenever teeth do.
- **No blush circles.** Warmth is a broad skin-temperature band across the nose and cheekbones, with cool shadow planes.
- **Acting beyond the face:** head tilt, lean, turn, chin, and the hood tip (droops, perks, flicks up, sways), plus a hair flare when startled.
- **Every expression changes 4–5 regions** versus neutral. The plan required at least 3 (see `difference_table.md`).

## Assessment of each direction

| | A · Refined original | B · More distinctive | C · More painterly |
|---|---|---|---|
| Strengths | Clean and friendly. The clearest "same character, grown up a little". Brows and lids read well enlarged | **The most memorable, and the best at 1×.** The long rosy nose and the mismatched eyes survive downscaling, so she is recognisable even when small. The bushy brow and the nicked brow give the brows lots of range. Warm and odd, not creepy | The softest and most natural. The lost edges and skin temperature are closest to a painted illustration. Green-hazel eyes with lashes |
| Weaknesses | Safe; it could be any storybook child. The lower face is quite empty in neutral | The heart-shaped face turns kite-like when the head tilts. The tired-socket ring on the narrow eye can read as a bruise. The nose may be "too much" for some players | **Muddiest at 1×**, as predicted: features blur into the face. The forehead is large, so the face can read babyish. Its nose almost disappears when small |
| Best expressions | startled, pleased, determined, skeptical | startled, amused (near-wink), pleased, skeptical, worried | startled, pleased |
| Weakest expressions | curious vs neutral at 1× | curious (the pucker gets lost behind the nose) | curious, skeptical, determined at 1× |

## Readability at 1× (honest)

- At 130 px the whole face is only about 28 × 26 px. Some expressions read reliably for all three directions because of big shapes:
  - **startled** (open mouth and lifted hood tip)
  - **pleased** (closed eyes and smile)
  - **amused** (grin)
- The quieter expressions are mostly carried by the head and hood pose and the brow angle:
  - curious
  - skeptical
  - worried
  - determined
- I can't take the blind quiz fairly myself because I know the answers. Please try `quiz.png` before opening the key. Any expression you misread gets reworked.
- **Design implication (proposal, not decided):** subtle acting needs a larger view. As in many isometric games, a dialogue or market **portrait**, around the head-sheet size, could carry the fine expressions. The gameplay sprite would then carry only the big ones (startled, pleased, amused, determined) plus pose. This would be a later decision for the GDD and Art Bible.

## Recommendation

**B as the base, toned down slightly:**
- keep the nose, the mismatched eyes and the brows
- soften the heart-shaped jaw so it doesn't kite when tilted
- lighten the tired-socket ring
- possibly borrow C's skin-temperature painting for the enlarged portrait size only

B is the only direction that is recognisably *our* forager at gameplay size, which is where players will see her most.

You can also pick A or C as they are, or combine them (for example "A's face with B's nose"). Tell me what to change before I finalise the face (front, back of head, blinks).

## Tools

- `tools/art/paintkit/face.py`: the parametric face rig. It holds the direction geometry (`DIRS`) and the expression action units (`EX`), and paints the head and face into `designs2.forager_front` through a new optional `head_fn` hook (the default output is unchanged).
- `tools/art/paintkit/build_faces.py`: builds every sheet above (about 3–5 minutes).
- `tools/art/paintkit/build_faces_context.py`: builds the in-context strip. `forest_still.build()` gained optional `forager_fn` / `out_path` arguments; the default render is unchanged.
- No forest or environment asset was modified.
- The optional `.ora` exporter was **not** built; it isn't needed until the face is final.
- References were viewed only in a scratch folder (outside the repo), and nothing was traced or copied.
