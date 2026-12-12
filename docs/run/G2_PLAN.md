# G-2 plan: the whole loop (night → market → upgrades → a deeper night)

**Status:** PROPOSED 2026-12-11, **revision 3** (owner: the market and the shop are choices, not forced steps; progression should take much longer, then longer still), **APPROVED 2026-12-11** (owner); **built**, see G2_CHECKPOINT.md. The two open questions went to the recommendations: the shutter is bought, and leftovers spoil (D-055). It follows G-1 (the playable night) and D-048 (roguelite progression in the way Dave the Diver is).

## 1. Goal

G-1 made one night playable. G-2 makes the **reason to come back**: what you bring home becomes dishes, dishes become coins, and coins buy gear that lets the next night go further.

At the end of G-2 the loop runs for as long as you like:
- On day 1, a 90-second lantern gets you into the Hollow and out again.
- Between nights you choose what to do from an interactive home hub: open the stall, visit Brannoch's cart, look over your recipes, or set straight out again.
- Progress is deliberately slow. This is a long game: Moonroot Deep is a goal for around night 25–35, the full G-2 kit takes 70–90 nights, and mastering every recipe takes longer still (§6).

It uses **placeholder art** like G-1 (D-046), so the numbers can be tuned before art is produced. Your generated character sheets appear as portraits.

**Critic's bar:** Dave the Diver works because both halves feed each other and the sushi service is quick and busy, not a menu screen. The market must be **played**, not clicked through. A night's service is about 3 minutes of serving customers against their patience, never a spreadsheet. And like Dave the Diver, everything between runs is reached from **one interactive hub the player navigates**, not a fixed sequence of screens.

## 2. Between nights: the home hub (all optional)

When you get home (after the haul summary), you're in **the hub: your cottage yard at dusk**. It's a small walkable scene with four stations; walk up to one and press E, or use the quick menu (Tab) to jump to any of them. Nothing is forced, and you can go straight to the next night.

```
                 ┌───────────── THE HUB (cottage yard, dusk) ─────────────┐
 NIGHT (G-1) ───►│  • Your stall cart   → open the market tonight (optional)│
  haul summary   │  • Brannoch's cart   → buy gear, sell raw ingredients    │
                 │  • Recipe board      → recipes known, what the pantry    │
                 │                        can make, freshness of leftovers  │
                 │  • The forest gate   → set out for the next night        │
                 └───────────────────────────┬────────────────────────────┘
                                             ▼
                                  NEXT NIGHT (gear decides how far)
```

**The choices and what they cost:**
- **Open the stall:** about 3 minutes of service. It's the best money by far, and the only way to learn what customers like. You can open it once per evening; afterwards you're back in the hub.
- **Skip the stall:** go straight to the next night. Nothing is lost except time, but leftovers lose freshness (§5), so a pantry you never sell from slowly wastes away.
- **Brannoch's cart:** buy gear (§3), or **sell raw ingredients** for about 35% of what a dish would earn. That's quick money for players who'd rather forage than cook, but much less of it.
- **Recipe board:** see what you know, what tonight's pantry could make, and which leftovers are going off.
- **The forest gate:** start the next night. The clock, the forest seed and your oil reset; your gear decides how far you can get.

**The hub quick menu (Tab)** works like Dave the Diver's: a small panel with the four destinations, coins, day number, and pantry at a glance. It's the fast path for players who don't want to walk.

**Save:** the game saves every time you enter the hub, and when you set out. Quitting during a night restarts that night.

## 3. Starting kit and upgrades (D-050, proposed)

The starting kit is poor on purpose, and the climb is long. Every upgrade either **goes further** (oil, basket) or **adds a verb** (shutter, lens, burner), never just "+5%". Prices rise steeply from tier to tier, so later tiers take several good nights each.

| Line | Start | Tiers | What it changes |
|---|---|---|---|
| **Oil tank** | 90 s bright / 4 min dim | 5 tiers: 130 s → 180 s → 240 s → 300 s → 360 s bright (dim about 2.7× each) | How far you can go: the main gate on depth. The Deep needs tier 3–4 |
| **Basket** | 6 items | 5 tiers: 8 → 11 → 15 → 20 → 26 | When it's full, you can't pick: go home or choose what to leave |
| **Lure pouch** | 1 lure | 4 tiers: 2 → 3 → 4 → 5 | Handling creatures |
| **Shutter** (Q) | none | 1 tier: go dark at once, uses no oil | A new stealth verb (in G-1 everyone has it; in G-2 it's bought) |
| **Soft boots** | — | 2 tiers: walking noise ×0.6, then running noise ×0.6 | Sneaking past the Brambleback and the Glasswader |
| **Moon lens** | — | 2 tiers: false lights flicker through the lens (hold R; uses oil fast), then the lens costs half the oil | A new verb against the Gloamjaw (D-044) |
| **Stall burners** | 1 burner | 2 tiers: a second, then a third burner | Serve more customers before their patience runs out |
| **Stall awning** | small crowd | 2 tiers: more customers each evening, then night owls who tip more | Makes the market worth more as you grow |

**23 purchases in all.** Night 1 pays for one cheap item (the shutter or the first lure pouch); the last tiers cost as much as several deep-forest nights.

**Forest materials (D-053, proposed).** Like Dave the Diver's upgrades, every tier from 3 up also needs **materials you can only find in the forest**, not just coins. Each area has one rare material, 0–1 per clearing, hidden off the paths (a reason to explore every corner and to come back):

| Material | Area | Used for |
|---|---|---|
| Tallow lump (already in G-1, now also a material) | Glowcap Hollow | Oil tank, lure pouch |
| Mirror-glass shard | Mirror Fen | Moon lens, stall awning |
| Thorn-wire | Thornwood | Basket, soft boots |
| Moonroot heartwood | Moonroot Deep | Top tiers of everything |

So the top tiers need trips into the Deep, which itself needs good gear: the climb feeds itself. More lines arrive with later buckets (knife, snare, fishing line, lenses for each ingredient, Kinship), so the climb keeps going after G-2.

## 4. The market (placeholder art)

**The scene:** your stall in an isometric view, with a counter, a burner (a grill or steamer slot), a plating spot, and a queue of up to 4 customers. The art is greybox shapes in the G-1 look, and the forager stands behind the counter.

**Menu (before service):** a small board lists every recipe you know. It shows which ones tonight's basket can make and how many servings. You pick up to 3. Ingredients you don't use stay as leftovers.

**Service, the core of it.** Customers walk up with an order bubble (a dish icon) and a patience ring. For each order:
1. Press E at the burner to start the dish. Each recipe uses one of two techniques:
   - **Grill:** press E as the marker crosses the zone (the thornberry action, reused).
   - **Steam:** hold E until the lid rattles; let go too early or too late and quality drops.
2. Press E at the counter to plate and serve the matching customer.
3. Pay = recipe price × dish quality. A tip comes from the patience left.
4. Customers whose patience runs out leave without paying. Three walk-outs and the night's reputation drops: fewer customers tomorrow, so no game over.

**Dish quality** = the average quality of the ingredients (from G-1: harvesting skill, bruises, dawn) × how well you cooked it. This is how the stealth half pays off at the counter.

**Customers in G-2:**
- **Villagers** (2 looks): ordinary orders and patience.
- **Night owls:** less patient, tip more.
- **Pim:** sometimes turns up and pays in buttons, which are worth extra but random. It's a taste of the spirit customers to come.
- **Old Brannoch:** isn't a customer; he gives one comic line after service about your best or worst dish (WORLD_CONCEPTS voice).

## 5. Recipes (6 to start; 2 known on day 1)

| Dish | Ingredients | Technique | Base price | Known |
|---|---|---|---|---|
| Glowcap skewer | 1 glowcap | Grill | 6 | Day 1 |
| Steamed glowcap dumplings | 2 glowcap | Steam | 14 | Day 1 |
| Fen-pearl rice porridge | 2 fen-pearl rice | Steam | 18 | First time you bring rice home |
| Thornberry-glazed skewer | 1 glowcap + 1 thornberry | Grill | 22 | First thornberry |
| Rice and thornberry jam bowl | 1 rice + 1 thornberry | Steam | 30 | Rice and thornberry both seen |
| Moonroot-glazed bun | 1 moonroot sap + 1 rice | Steam | 55 | First sap |

When you bring a new ingredient home, Brannoch teaches you its recipe, with a line of dialogue and his portrait. That makes going deeper pay twice: better ingredients and better dishes.

**Recipe mastery (D-054, proposed): the long tail.** Each recipe has **5 mastery levels**, Dave the Diver-style. A level costs coins plus a few of the recipe's own ingredients, and needs the dish to have been served a number of times (5, 10, 20, 35, 50). Each level raises the dish's price by about 25% and slows customers' patience loss for it. With 6 recipes that's 30 levels, a goal that runs well past the gear, and every later bucket's new recipes add more.

**Leftovers:** unused ingredients keep, but lose 25% quality a day, so sell them while they're fresh. The GDD already describes freshness (§5.3).

## 6. Pacing targets (checked by a simulation script, not guessed)

`tools/sim/economy_sim.py` will play the G-2 loop with simple rules: what a careful player picks per clearing, average cooking quality 0.75, average patience, and either opening the stall every night or only selling raw. It reports how many nights each milestone takes.

This is meant to be a long game. G-2 sets the slow early climb; later buckets add areas, creatures, Kinship and tools on top.

| Milestone | Target (opening the stall most nights) |
|---|---|
| Night 1 income | 25–40 coins (one cheap item) |
| First reach Mirror Fen or Thornwood | Night 4–7 |
| First reach the Waystone camp | Night 12–18 |
| First reach Moonroot Deep | Night 25–35 |
| Whole G-2 kit bought (including Deep materials) | Night 70–90 |
| Every recipe mastered | Night 100+ |
| Playing time for the G-2 kit | About 12–15 hours (a night plus an evening is about 8–10 minutes) |

A player who only sells raw ingredients should get there too, but roughly twice as slowly. If the simulation misses these targets, I tune the prices and oil numbers before the playtest, and the checkpoint shows the final table.

## 7. Build parts (built in this order, inside this one bucket)

1. **Save state:** a `Progress` autoload (day, coins, gear tiers, known recipes, leftovers, reputation); save and load to `user://save.json`; a debug reset (F8).
2. **The home hub:** the walkable cottage yard (greybox) with four stations, the Tab quick menu, and "set out" from the forest gate.
3. **Gear and materials in the forest:**
   - RunState reads oil capacity, basket size, lures, shutter, boots and lens from Progress instead of the G-1 constants.
   - "Basket full" prompt.
   - The four materials: rare spawns off the paths, picked like ingredients, kept in a materials pouch (it doesn't use basket space).
   - The Moon lens tell on false lights.
4. **The market scene:** stall greybox, menu board, queue, burner and counter interactions, the grill and steam actions, payment, tips, walk-outs.
5. **Recipes, mastery and the teaching moments:** mastery levels on the recipe board (serve counts, cost, buy); the recipe table; Brannoch's lines with his portrait (cropped from `docs/art/generated/brannoch.png`, as a placeholder).
6. **Brannoch's cart (the shop):** a list of upgrades with prices and material costs, owned and locked states, buy and confirm; selling raw ingredients.
7. **The day flow:** haul → hub (any station, in any order, or none) → next night, with fades and a day counter; the HUD shows coins.
8. **Economy simulation and tuning** (§6).
9. **Tests:**
   - A headless loop probe: night → hub → stall (serve 3 customers) → cart (buy the oil tank) → the next night's oil lasts longer → save → load; and a second path that skips the stall and the cart and goes straight from the hub to the next night.
   - Off-screen screenshots of the hub, the market and the cart.

## 8. Checkpoint

One stop at the end: a playtest of as many days as you like (about 5 is enough to judge the early climb). I'll give:
- the controls
- the pacing table (simulated against the targets)
- screenshots
- the probe results
- these playtest questions:
  1. Does a 90-second first night feel tense or just short?
  2. Is service busy and fun, or fussy?
  3. Does each upgrade feel like it opens something? Are material hunts fun or a chore?
  4. Do you want to go deeper because of the recipes?
  5. Does the hub feel free, and is going straight back out a real option?

## 9. Not in G-2 (later buckets)

- Kinship and spirit customers beyond Pim's cameo
- Ivette's bounties and the Almanac
- Vessa the rival
- The request board
- Nightly conditions
- Hunting and snares
- More cooking techniques
- Stall decoration
- Real art and sound
- The real start clearing wired into the run

## 10. Decisions to approve

| ID | Proposal |
|---|---|
| **D-049** | **The day loop:** night → haul → **an optional home hub** (stall, Brannoch's cart, recipe board, forest gate; walkable, with a Tab quick menu like Dave the Diver's). The player chooses any, all or none, and can go straight to the next night. Autosave on entering the hub. A failed service lowers reputation; there's no game over |
| **D-050** | **Starting kit and upgrade lines** as in §3 (23 purchases). The shutter becomes a bought upgrade, not a starting tool. **A long climb:** the Deep around night 25–35, the whole G-2 kit around night 70–90 (12–15 hours), with more to come in later buckets |
| **D-051** | **Brannoch sells his old forager's kit and buys raw ingredients cheaply** (he's the shop and the recipe teacher), so a player who skips the stall still earns, just slower |
| **D-052** | **Dish quality = ingredient quality × cooking**, so careful foraging pays at the counter |
| **D-053** | **Upgrades from tier 3 up also need forest materials**: one rare material per area (tallow, mirror-glass, thorn-wire, moonroot heartwood), found off the paths |
| **D-054** | **Recipe mastery:** 5 levels per recipe, each costing coins and ingredients and needing a number of dishes served; it raises price and patience. The long-tail goal |

**Two questions you can answer with the approval (my recommendation first):**
1. The shutter: should it be **bought** (recommended: a quick, satisfying first buy that adds a verb), or part of the starting kit?
2. Leftovers: should they **lose quality day by day** (recommended: it keeps the loop moving), or keep forever?
