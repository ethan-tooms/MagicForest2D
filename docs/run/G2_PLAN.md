# G-2 plan: the whole loop (night → market → upgrades → a deeper night)

**Status:** PROPOSED 2026-12-11, waiting for the owner's approval. It follows G-1 (the playable night) and D-048 (roguelite progression in the way Dave the Diver is).

## 1. Goal

G-1 made one night playable. G-2 makes the **reason to come back**: what you bring home becomes dishes, dishes become coins, and coins buy gear that lets the next night go further.

At the end of G-2 you can play about 10 in-game days in a row:
- On day 1, a 90-second lantern gets you into the Hollow and out again.
- Each night's sales buy one more piece of gear.
- After about 6–8 nights you can reach Moonroot Deep.

It uses **placeholder art** like G-1 (D-046), so the numbers can be tuned before art is produced. Your generated character sheets appear as portraits.

**Critic's bar:** Dave the Diver works because both halves feed each other and the sushi service is quick and busy, not a menu screen. The market must be **played**, not clicked through. A night's service is about 3 minutes of serving customers against their patience, never a spreadsheet.

## 2. The day, step by step

```
NIGHT (G-1, now limited by your gear)
   │  basket: items with quality
   ▼
HOME: haul summary (G-1) + "what can I cook?" preview
   ▼
EVENING: THE MARKET (new, about 3 min)
   │  1. Pick tonight's menu: up to 3 dishes the basket can make; servings come from ingredient counts
   │  2. Service: customers queue with an order and patience; cook (one short action), plate, serve
   │  3. Close: coins, tips, Brannoch's verdict on your best and worst dish
   ▼
BRANNOCH'S CART: buy upgrades (new)
   │  his old forager's kit, sold one piece at a time
   ▼
NEXT NIGHT: oil, basket and tools set by what you own; the clock and the forest seed are new
```

**Save:** the game saves automatically after the cart (coins, gear, recipes, leftovers, day). Quitting during a night restarts that night.

## 3. Starting kit and upgrades (D-050, proposed)

The starting kit is poor on purpose. Every upgrade either **goes further** (oil, basket) or **adds a verb** (shutter, lens, burner), never just "+5%".

| Line | Start | Tier 1 | Tier 2 | Tier 3 | What it changes |
|---|---|---|---|---|---|
| **Oil tank** | 90 s bright / 4 min dim | 150 s / 6.5 min | 240 s / 10 min | 360 s / 15 min | How far you can go: the main gate on depth |
| **Basket** | 6 items | 10 | 16 | 24 | When it's full, you can't pick: go home or choose what to leave |
| **Lure pouch** | 1 lure | 3 | 5 | — | Handling creatures |
| **Shutter** (Q) | none | Shutter: go dark at once, uses no oil | — | — | A new stealth verb (in G-1 everyone has it; in G-2 it's bought) |
| **Soft boots** | — | Walking noise ×0.6 | Running noise ×0.6 | — | Sneaking past the Brambleback and the Glasswader |
| **Moon lens** | — | False lights flicker when seen through the lens (hold R; it uses oil quickly) | — | — | A new verb against the Gloamjaw (D-044) |
| **Stall: second burner** | 1 burner | Cook 2 dishes at once | — | — | Serve more customers before they run out of patience |

About 14 purchases in all. Prices are set so night 1 pays for one cheap item, and a full kit takes about 12–15 nights (§6).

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

**Leftovers:** unused ingredients keep, but lose 25% quality a day, so sell them while they're fresh. The GDD already describes freshness (§5.3).

## 6. Pacing targets (checked by a simulation script, not guessed)

`tools/sim/economy_sim.py` will play the G-2 loop with simple rules: what a careful player picks per clearing, average cooking quality 0.75, average patience. It reports how many nights each milestone takes.

| Milestone | Target |
|---|---|
| Night 1 income | 40–60 coins (one tier-1 item) |
| First reach Mirror Fen or Thornwood | Night 2–3 |
| First reach the Waystone camp | Night 4–5 |
| First reach Moonroot Deep | Night 6–8 |
| Whole kit bought | Night 12–15 |

If the simulation misses these targets, I tune the prices and oil numbers before the playtest, and the checkpoint shows the final table.

## 7. Build parts (built in this order, inside this one bucket)

1. **Save state:** a `Progress` autoload (day, coins, gear tiers, known recipes, leftovers, reputation); save and load to `user://save.json`; a debug reset (F8).
2. **Gear in the forest:**
   - RunState reads oil capacity, basket size, lures, shutter, boots and lens from Progress instead of the G-1 constants.
   - "Basket full" prompt.
   - The Moon lens tell on false lights.
3. **The market scene:** stall greybox, menu board, queue, burner and counter interactions, the grill and steam actions, payment, tips, walk-outs.
4. **Recipes and the teaching moments:** the recipe table; Brannoch's lines with his portrait (cropped from `docs/art/generated/brannoch.png`, as a placeholder).
5. **Brannoch's cart (the shop):** a list of upgrades with prices, owned and locked states, buy and confirm.
6. **The day flow:** haul → market → cart → next night, with fades and a day counter; the HUD shows coins.
7. **Economy simulation and tuning** (§6).
8. **Tests:**
   - A headless loop probe (night → menu → serve 3 customers → buy the oil tank → the next night's oil lasts longer → save → load).
   - Off-screen screenshots of the market and the cart.

## 8. Checkpoint

One stop at the end: a playtest of about 5 days in a row. I'll give:
- the controls
- the pacing table (simulated against the targets)
- screenshots
- the probe results
- these playtest questions:
  1. Does a 90-second first night feel tense or just short?
  2. Is service busy and fun, or fussy?
  3. Does each upgrade feel like it opens something?
  4. Do you want to go deeper because of the recipes?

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
| **D-049** | **The day loop:** night → haul → market (menu, then a played service) → Brannoch's cart → next night; autosave after the cart; a failed service lowers reputation, and there's no game over |
| **D-050** | **Starting kit and upgrade lines** as in §3. The shutter becomes a bought upgrade, not a starting tool |
| **D-051** | **Brannoch sells his old forager's kit** (he's the shop and the recipe teacher), which gives the mentor a role in every day |
| **D-052** | **Dish quality = ingredient quality × cooking**, so careful foraging pays at the counter |

**Two questions you can answer with the approval (my recommendation first):**
1. The shutter: should it be **bought** (recommended: a quick, satisfying first buy that adds a verb), or part of the starting kit?
2. Leftovers: should they **lose quality day by day** (recommended: it keeps the loop moving), or keep forever?
