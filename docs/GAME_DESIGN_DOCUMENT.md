# Night Market Forager — Game Design Document

**Status:** DRAFT — Proposed, awaiting design approval
**Working title:** Night Market Forager
**Platform target:** PC (Steam), premium. Keyboard/mouse + gamepad.
**Camera:** dimetric isometric, 30° pitch / 45° yaw (D-023, approved for the forest). **Art:** improved hand-painted 2D, storybook dark fantasy — visual foundation approved 2026-12-08 (D-032: VF-A forager, VF-B forest; see ART_BIBLE.md v3). Current work: forest slice FS-1…FS-8 (slice/FOREST_SLICE_PLAN.md).
**Danger philosophy (owner):** avoidance first: outmanoeuvre, distract, hide. Hunting is skilful gathering (tracking, snares, fishing, precise stealth strikes), not a combat loop (D-017, awaiting confirmation).

> Nothing in this document is approved until marked so in `DECISIONS.md`.

---

## 1. Elevator pitch

By night you sneak through a living, shifting magical forest with a lantern and a basket, gathering strange ingredients while slipping past the spirits who live there. By evening you cook those ingredients at your stall in a lantern-lit night market — where some of your customers *are* those spirits. What you serve them changes how the forest treats you.

**One-sentence hook (for store page / clips):**
*"Forage a haunted forest by lantern-light, then feed its spirits at your night-market stall — and befriend the things that hunt you."*

## 2. Pillars

1. **Curiosity by lantern-light** — every night the forest is a little different; something is always worth peeking at.
2. **The loop feeds itself both ways** — forest supplies the market; the market (via spirit customers) reshapes the forest.
3. **Cozy with teeth** — warm, charming, but the forest is genuinely tense. You hunt beasts with skill and patience (track, stalk, trap, fish), and evade, bribe or befriend spirits. No hack-and-slash combat.
4. **Food you want to eat** — dishes and ingredients are the stars of the art.
5. **Small and deep** — few systems, richly interconnected, rather than many shallow minigames.

## 2a. Tone & world philosophy (proposed — see `WORLD_CONCEPTS.md`)

Tonal reference: *Delicious in Dungeon* — for **feeling only** (living ecosystem, food as a way of understanding the world, danger with humour). Everything in our world is original.

- **Tone blend:** cozy · whimsical/absurd · mysterious · adventurous · occasionally unsettling · character-driven humour. Never grim, never childish, never relentlessly cozy.
- **Know it to catch it:** hunting, foraging and live-harvesting are all core. Each species needs its own method, learned by observation. Beasts can be hunted; spirits never (Supper Pact).
- **Light-based ecology:** glow is the forest's language; the lantern makes you visible in it.
- **The Supper Pact:** lore behind Kinship — forage freely, but share your cooking back with the spirits.
- **Forager's Almanac:** a field journal that turns observation into recipe knowledge, bestiary and lore.
- **Worldbuilding through play:** rumours from customers (Whisper-plum), Almanac notes, creature behaviour, regional food traditions.

## 3. Reference positioning (structure only — nothing copied)

| Game | What we learn | How we differ |
|---|---|---|
| Dave the Diver | Two-phase gather → restaurant loop | Stealth/evasion not combat; spirits are both threat and clientele; forest, not ocean |
| Moonlighter | Dungeon run → shop loop | No combat; cooking, not pricing; relationships reshape the run zone |
| Spiritfarer | Cozy spirits, emotional customers | Tension and risk in exploration |
| Potion Craft | Ingredient properties drive experimentation | Properties also affect forest and customers |

**Closest commercial risk:** Moonlighter. Our differentiation must be obvious in the first 30 seconds of a trailer: *stealth-foraging with a lantern* + *spirits at the counter*.

## 4. Core loop (proposed)

```
         ┌──────────────── NIGHT: FOREST RUN ────────────────┐
         │ pick a path through linked clearings each night   │
         │ lantern oil = run timer & risk dial               │
         │ evade/lure/hide from spirits → return before dawn │
         └──────────────┬────────────────────────────────────┘
                        │ ingredients (rarity, quality, freshness, properties)
                        ▼
         ┌──────────────── DAY: PREP (short, hub) ───────────┐
         │ read tomorrow's requests, experiment with recipes │
         │ buy upgrades, plan the menu                       │
         └──────────────┬────────────────────────────────────┘
                        ▼
         ┌──────────────── EVENING: MARKET ──────────────────┐
         │ cook & serve; customers have tastes & requests    │
         │ earn coin; build relationships; spirit customers  │
         └──────────────┬────────────────────────────────────┘
                        │ coin → tools/stall; requests → where to forage;
                        │ befriended spirits → forest becomes safer/opens paths
                        └──────────────► next night
```

## 5. Key mechanics (proposed)

### 5.1 The Lantern (central forest mechanic — recommended addition)
- Lantern **reveals** hidden ingredients and paths; brighter = more reveal.
- Lantern **oil** is the run timer. Running dry = forced, risky retreat.
- Light **attracts some spirits and repels others** — a dial the player constantly adjusts.
- Upgrades: oil capacity, colored lenses (reveal specific ingredient types), shutters (go dark instantly).

### 5.2 Spirits — threat *and* customer (recommended addition)
- Spirits patrol, sense light/sound, investigate, and can snatch items from your basket or chase you out of an area. No health bar; consequences are lost ingredients/time.
- Player tools: hide in foliage, dim lantern, throw scent lures, take quieter routes.
- Some spirit species visit the market. Serving them dishes they love raises **Kinship** with that species → in the forest they become passive, guide you to rare spots, or unlock new areas.
- This is the main two-way link between halves.

### 5.2b Hunting (core — see `WORLD_CONCEPTS.md` §3.4)
- Gathering verbs: forage, live-harvest, track, stalk & strike, trap/snare, fish, lure & net, late-game Great Hunts.
- Tools unlock new verbs (snare → sling → line → net → spear → decoy).
- **Clean hunts = better meat:** prey that panicked gains the *Startled* property — stealth feeds cooking quality.
- **Butchery** yields multiple cuts with different properties.
- **Ecosystem pressure:** per-region populations drop when over-hunted, ripple to linked species, and affect Kinship; areas recover with rest.
- Prey may fight back; consequences are lost time/haul/oil, not death.

### 5.3 Ingredients
- Attributes: **rarity**, **quality** (how carefully harvested), **freshness** (decays over days — urgency), **region**, **nightly availability**, **properties**.
- Properties are tags that matter in cooking and to customers, e.g. *Glowing*, *Sleepy*, *Bitter-cold*, *Whispering*, *Sweet-smoke*.
- Harvest interactions vary by ingredient (quick pluck, careful dig, timed snip) — quality depends on doing it well, not on grinding.

### 5.4 Run structure: linked clearings + nightly conditions (D-019)
- Each region is a pool of **hand-designed clearings** (diorama-sized isometric rooms). Each night the Overwood "unfolds" a new chain of clearings from that pool. In the lore, the Sporekin redraw the paths.
- Clearings branch: exits preview what lies ahead (a glow colour, a sound, a symbol for prey, ingredients, a spirit nest or a rare event), so the player chooses a route.
- A **camp/return point** appears periodically: go home with your haul, or push deeper for rarer finds while lantern oil runs low.
- Each night also rolls conditions: moon phase, weather (fog, drizzle, firefly bloom), spirit activity, spawn tables and one rare event (e.g. "Moon-pool night"). They are shown before setting out.
- Production benefit: content is built one clearing at a time, and recombination gives replay value.

### 5.5 Cooking
- A recipe = base + required property tags + optional additions.
- Recipe discovery by experimentation; a journal records results.
- 2–4 cooking techniques (e.g. grill, simmer, steam, glaze) each with one short, tactile interaction — kept brief because volume of orders matters more than minigame length.
- Dish quality = ingredient quality × technique execution × property match.

### 5.6 Customers
- Archetypes with taste profiles (likes/dislikes by property), patience, budget.
- **Regulars**: named characters with short relationship arcs and special requests.
- **Spirit customers**: appear as Kinship grows; strange requests that send you to dangerous places.
- Requests board in the Day phase creates exploration goals.

### 5.7 Progression (unlocks over stat bumps)
**Owner direction 2026-12-11 (D-048): roguelite in the way Dave the Diver is.**
- You start with poor gear and can't travel far: the starting lantern lasts about 90 s bright or 4 min dim, and the basket is small. Early nights reach the Hollow and perhaps one area beyond.
- You cook and sell what the starting ingredients make, earn money, and buy better equipment: a bigger oil tank, a larger basket, quieter boots, more lures, lenses, a knife. Each upgrade pushes the next night deeper.
- The Deep is reached only after several upgrades.
- Gear opens distance and new verbs; the forest stays dangerous.
- Tools (lantern upgrades, lures, bigger basket, foraging knife) — new *verbs*.
- Stall stations — new *techniques/recipes*.
- Kinship — new *forest behavior/areas*.
- Market reputation — new *customer types/events*.
- Some numerical growth (incremental feel) but every tier should also unlock something new.

## 6. World (proposed)

- **The Forest (working names):** Glowcap Hollow (starter, mushrooms), Mirror Fen (water, reflections), Thornwood (dense, territorial spirits), Moonroot Deep (late-game, rare).
- **The Market:** the Threshold Market, under a vast hollow tree where the Overwood meets the road; grows busier and more decorated with progress.
- **The forest's name:** the Overwood — blooms at moonrise, folds at dawn (lore reason for nightly change).
- Creature and ingredient concepts: `WORLD_CONCEPTS.md` §3–4.
- **Player character:** a young forager-cook (design TBD in art bucket). Recommend NOT an armored warrior — the role is sneaky and gentle; silhouette should read as satchel + lantern + apron/cloak.

## 7. MVP / Vertical slice (proposed)

Goal: a polished 20–30 minute slice usable as a playtest build and later a Steam demo/trailer source.

| Area | Slice content |
|---|---|
| Forest | 1 region (Glowcap Hollow): 8 hand-made clearings (2 start, 4 middle, 1 camp, 1 rare), runs of ~5 clearings |
| Conditions | 3 nightly conditions |
| Ingredients | 6 (2 common, 2 uncommon, 1 rare, 1 secret) |
| Spirits | 2 behaviors (wandering wisp; territorial guardian) + 1 that can become a customer |
| Prey | 2 huntable species (Snoutroot via track & snare; Moonminnow via fishing) |
| Tools | Lantern (oil, dim), 1 lure, snare, fishing line |
| Cooking | 1 station, 2 techniques, 4 recipes |
| Customers | 3 archetypes, 1 named regular, 1 spirit customer |
| Progression | 3 upgrades, Kinship level 1 effect |
| Loop | 3 in-game days, save/load |

**Explicitly out of MVP:** staff/helpers, stall customization, multiple regions, seasons, full story, settings beyond basics.

## 8. Open design questions
See `DECISIONS.md` — D-001 to D-010.
