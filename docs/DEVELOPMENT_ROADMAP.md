# Night Market Forager — Development Roadmap

**Status:** DRAFT. Only the current bucket may be worked on, and only once approved.

## Phases

| Phase | Goal | Exit criterion |
|---|---|---|
| 0. Pre-production | Decisions, toolkit, tech spike, style tests, Art Bible v1 | Art standard + engine approved |
| 1. Forest prototype | Prove foraging + stealth is fun with greybox/test art | Owner finds a 5-min forest run fun |
| 2. Market prototype | Prove cooking/serving is fun | Owner finds a 5-min market shift fun |
| 3. Loop prototype | Connect forest ↔ market over 3 days | Loop creates "one more night" pull |
| 4. Vertical slice | Production-quality art & audio for MVP scope | Playtest build on itch.io (private) |
| 5. Steam page & demo | Capsule art, trailer, wishlists | Steam page live |
| 6. Production | Full content | — |

## Buckets (revised 2026-12-08: forest slice FS-1…FS-8 replaces B4, B6, B9a; see slice/FOREST_SLICE_PLAN.md)

| # | Bucket | Depends on | Status |
|---|---|---|---|
| B1 | Tech foundation: Godot project, Git, renderer benchmark (side-view spike done; renderers both far above 60 FPS) | D-002, D-009 | Part 1 complete (not yet committed); part 2 replaced by VX-1 |
| VX-1 | Visual exploration: same forest vignette in approaches A, B, C (optional D), with performance + workflow notes | B1, D-024 | In progress — P1 + P2 reviewed by owner (2026-12-08); P3 experiment (A improved 2D / B 2D-first hybrid / C improved 3D) approved 2026-12-08; check-in 1 reviewed: owner keeps the P3 direction as baseline |
| VX-1R | Refinement + environment validation (vx1/REFINE_PLAN.md, vx1/r/FACE_AND_FOREST_PLAN.md) | VX-1 P3 check-in 1, D-026 | **Complete** — visual foundation approved 2026-12-08 (D-032): VF-A forager character, VF-B forest environment (docs/art/approved/). R3–R6 superseded by the forest slice (D-033) |
| ART-1 | Art Bible v3: approved foundation + production conventions | D-032 | **Done** 2026-12-08 (docs/ART_BIBLE.md v3) |
| FS-1 | Static clearing in Godot: Paintkit → Godot asset bridge, VF-B clearing rebuilt with Godot lighting, performance baseline | D-032, B1 | **Complete** — accepted by owner 2026-12-08 (slice/FS1_CHECKPOINT.md) |
| FS-2 | Player movement & camera: 8-direction dimetric movement, collision, camera follow & framing, lantern follows player | FS-1 | **Complete — accepted 2026-12-08** (slice/FS2_CHECKPOINT.md) |
| FS-3 | Directional views + idle/walk/run animation (decides D-034). Split: FS-3a method test + SE design key, then FS-3b production | FS-2 | **FS-3a done — D-034 = A rendered frames (owner, 2026-12-08). FS-3b-1 (view design keys) accepted 2026-12-08. FS-3b-2 (walk, 8 directions) accepted 2026-12-08. FS-3b-3 (idle, run, stopping, secondary) accepted 2026-12-08 — FS-3 complete** (slice/FS3B3_CHECKPOINT.md) (slice/FS3B2_CHECKPOINT.md, slice/FOREST_SLICE_PLAN.md) |
| FS-4 | Depth sorting & occlusion: foot-point audit, sliced sorting for long props, see-through window, player silhouette | FS-3 | **Accepted 2026-12-08** (slice/FS4_CHECKPOINT.md) |
| FS-5 | Ingredient interaction & gathering: glowcaps, in-range highlight, harvest animation, picked state, basket count | FS-4 | **Accepted 2026-12-08** (slice/FS5_CHECKPOINT.md) |
| FS-6 | Environmental animation & lighting: sway, pulse, particles, lantern on/dim, light tuning vs VF-B | FS-1 (best after FS-5) | **Accepted 2026-12-09** (slice/FS6_CHECKPOINT.md) |
| FS-7 | Snoutroot movement & behaviour: wander/sniff/alert/flee/burrow, reacts to player & lantern | FS-4 | **Accepted 2026-12-09** (slice/FS7_CHECKPOINT.md) |
| FS-8 | Performance validation & slice capture: stress test, profiling, fixes, recorded playthrough | FS-1…FS-7 | **Accepted 2026-12-09**; forest slice complete (slice/FS8_CHECKPOINT.md, slice/SLICE_STANDARD.md) |
| VX-2 | Market stall + one dish in the approved style | after FS-8 | Proposed |
| B5 | Lantern: oil timer & gameplay rules (visuals done in FS-2/FS-6) | FS-8 | Proposed |
| B7 | Basket/inventory + camp return flow | FS-5 | Proposed |
| B8 | First spirit: perception & FSM | FS-8 | Proposed |
| B9 | Hiding + lure (occlusion visuals done in FS-4) | B8 | Proposed |
| B9b | Snare: place, bait, catch, Startled quality | FS-7 | Proposed |
| B9c | Fishing prototype (Moonminnow) | FS-5 | Proposed |
| B10 | The forest run and its areas: clearing pipeline, run chaining with a fork and a camp, Mirror Fen, Thornwood and Moonroot Deep (plants, ingredient, creature each), Lampwick moths | FS-8 | **Approved 2026-12-09; R-1 look check awaiting owner** (run/B10_PLAN.md) |
| G-1 | A playable night: run chaining (B10 R-3), lantern oil and night clock (B5), one detection model (B8), the four area creatures with consequences, sneak/hide/lure (B9), four ingredients, haul summary; placeholder art | B10 R-3 | **Built 2026-12-11, at the playtest checkpoint** (run/G1_PLAN.md, run/G1_CHECKPOINT.md) |
| G-2 | The whole loop: gear-limited nights, an optional home hub (stall, Brannoch's cart, recipe board, forest gate), the market (menu + played service, grill/steam), 6 recipes taught by Brannoch, Brannoch's cart with 8 upgrade lines (23 purchases; top tiers need forest materials), recipe mastery (a long climb: Deep ~night 25–35, kit ~70–90), save/load, economy simulation; placeholder art. Covers a prototype of B11–B14 | G-1, D-048 | **Built 2026-12-11, at the playtest checkpoint** (run/G2_PLAN.md, run/G2_CHECKPOINT.md) |
| G-3 | The Almanac and the story begins: observe verb, Forager's Almanac, Ivette's research desk (studies + errands, lens research gate), story Acts 1-3 (Odile hints, the bell, Odile's notes, the Waystone camp), nightly conditions (moon phase + weather), data-driven dialogue, a market slice (craving orders, conditions at the stall, a quiet start); placeholder art | G-2, D-059 | **Built 2026-12-13; checkpoint, waiting for the owner's playtest** (run/G3_CHECKPOINT.md) |
| G-4 | The market: **a walkable stall (Dave the Diver style: seats, take orders, walk to the stove, carry dishes out)** as the base, then spirit customers with quirks and Kinship (no Glasswader: a creature, not a customer), the simmer pot, staff for when one cook can't keep up, Vessa's rival stall and cook-offs | G-3 | **Approved 2026-12-13, building** (run/G4_PLAN.md) |
| G-5 | **Fuller forests (owner direction, 2026-12-13; plan to be drafted at the G-4 checkpoint).** Several ingredients per clearing (more plants: the icons for burrowbell, moonfruit, whisper plum, moth dust already exist). **Gathering from creatures that are not spirits** (no meat from spirits: that would read as cannibalism, so the spirit/creature line must be explicit in the lore). **One apex creature per area** that guards a rarer ingredient and plays like a boss at the end of the area (Hades' area bosses; Dave the Diver's shark), and **ingredients/creatures that only appear in certain weather or moon phases**. Critic's view (given to the owner): gathering is **non-lethal** (milk, shed wool, eggs, dust, nectar taken by stealth, like warden moss); 2-3 ingredients per clearing, each with its own verb or risk; an apex is a **stealth set piece learned over nights via the Almanac, not a fight**, one as a test first; condition-gated finds are luxuries, never blockers. Suggested order: condition-gated finds + creature gathering, then one apex. **Owner update (2026-12-13): pseudo-combat is the core of G-5.** Dodge (free, from the start); **lantern flare parry is a purchasable upgrade** (aggressive ingredient creatures appear before you can parry them: dodge or avoid until you can, like the shark in Dave the Diver), suggested route Ivette research then Brannoch sells it, with tiers; sleep darts (crafted, non-lethal). Hits cost oil everywhere, apexes included; losing an apex fight means being chased out, keeping what you took. **Oil-restoring consumable** (suggested: tallow candle stub, from Toad tips; limited carry, takes a basket slot, slow to use). **Apexes are Ivette missions** (study its tells first, then the den). Greybox fun test before any art | G-4 | Proposed direction |
| G-6 | **The living market hub (owner playtest, 2026-12-13; see run/PLAYTEST_NOTES.md P-4, P-5).** The home yard field becomes the night market itself, like the House of Hades: it grows as you unlock things and help people. Brannoch, Vessa, Ivette and the spirit regulars walk around, stand at stalls and can be talked to, and Kinship decides who shows up and what they say. Depends on the character designs being approved and rigged | G-4, rigs | Proposed direction |
| B11 | Market hub scene (iso) + counter interaction | B1 | Proposed |
| B12 | First customer & order | B11 | Proposed |
| B13 | First recipe + one cooking technique | FS-5, B12 | Proposed |
| B14 | Serving, feedback, revenue | B13 | Proposed |

**After the slice (owner to choose; none planned yet):**
- **B8 first spirit + B9 hiding/lure:** the stealth half of Phase 1 ("foraging + stealth is fun").
- **B10 clearing chaining:** turns one clearing into a run.
- **B5 lantern oil:** gives the dim setting a cost.
- **B9b snare:** catching the snoutroot.
- **VX-2 market stall, or B11 market hub:** starts Phase 2.

Later buckets (loop, Kinship, conditions, upgrades, save, audio, polish) will be broken down after Phase 1–2 learnings.

## Rough timeline (honest estimate, part-time solo + Claude)
- Phase 0: 2–4 weeks · Phases 1–3: 2–3 months · Vertical slice: +2–3 months · Full game: 12–24 months total. Art throughput is the main uncertainty.
