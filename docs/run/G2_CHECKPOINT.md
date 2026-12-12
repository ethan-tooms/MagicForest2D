# G-2 checkpoint: the whole loop (placeholder art)

**Status:** built 2026-12-11. Waiting for the owner's playtest whenever you're ready.

## How to play

```
godot --path game -- --run
```

The game now starts in the **home yard**. Progress is saved automatically to `user://save.json`. To start over, use F8 in the yard (debug) or launch with `--fresh-save`.

| Where | Keys |
|---|---|
| Yard | WASD to walk · E at a station · **Tab: quick menu** · Esc quits |
| Forest | as G-1, plus: **Q shutter** (once bought) · **R Moon lens** (hold, once bought) · the entry of each clearing now leads **back** the way you came |
| Market | A/D pick a customer · E cook their order · **1/2/3** play a burner (or Space for the one whose window is open) · Esc closes early |
| Panels | arrows + Enter, or the mouse · Esc closes |

## What's in

**The day (D-049).** The night ends, then the haul summary, then the yard. In the yard you choose any of the stations, in any order, or none:
- **Your stall cart:** the market, once per evening (optional).
- **Brannoch's cart:** buy gear, or sell raw ingredients.
- **Recipe board:** recipes, mastery, the pantry.
- **The forest gate:** straight into the next night.

The day counter moves on when you come home. Leftovers lose 25% quality a day (D-055).

**Going out and coming back.** Your oil tank decides how far you can go:
- The way home costs oil, because every clearing's entry walks you back the way you came. Shortcuts home exist from the Waystone and the Deep.
- Clearings you walk back through remember what you've picked.
- **The Deep drinks light:** oil burns 1.7× faster there. This is a new rule, and it's what makes the Deep need a bigger tank.
- The Waystone refills 15% of the tank.
- If your lantern dies and the Gloamjaw catches you, it drags you all the way home.

**Gear (D-050).** Eight lines, 23 purchases, all from `game/data/economy.json`:
- **Oil tank:** 90 s bright to start.
- **Basket:** 6 items to start. When it's full, you can't pick.
- **Lure pouch:** 1 lure to start.
- **Shutter:** now bought, not a starting tool.
- **Soft boots:** reduce noise. The Brambleback now *hears* you, and the Glasswader hears splashing.
- **Moon lens:** false lights stutter when seen through it.
- **Stall burners** and **stall awning:** more customers, and more of them night owls.
- **Forest materials (D-053):** upper tiers also need one of tallow (Hollow, still gives oil too), mirror-glass (Fen), thorn-wire (Thornwood) or moonroot heartwood (Deep). Each is a rare find hidden off the paths.

**Market (D-052):**
- Pick up to 3 dishes for the menu.
- Customers queue with an order and a patience bar. Villagers are the regulars; night owls are less patient but tip more. **Pim** sometimes drops by from day 3 and pays in buttons.
- Cooking:
  - **Grill:** flip in the first window, take it off in the second.
  - **Steam:** take it off when the lid rattles.
  - A dish cooked for someone who left goes on a shelf for the next matching order.
- Pay = price × ingredient quality × cooking; tips come from patience left. Walk-outs cost reputation, which sets how many customers come.
- Brannoch gives a verdict when you close, with his portrait from your generated sheet.

**Recipes and mastery (D-054):**
- 6 recipes: 2 known on day 1, the rest taught by Brannoch the first time you bring their ingredients home.
- 5 mastery levels each. A level costs coins plus ingredients, and needs a number of dishes served. It raises the dish's price and customers' patience.

## Pacing (`python tools/sim/economy_sim.py`; provisional)

The owner's direction on 2026-12-11: don't over-balance now. Slow, choice-driven play is fine. These numbers are a first pass, and every one lives in `economy.json`.

| Milestone | Plan target | Simulated (stall most nights) | Raw-selling only |
|---|---|---|---|
| Night 1 income | 25–40 | ~23 (cooking at 80%); the probe earned 36–61 cooking well | ~9 |
| Mirror Fen or Thornwood | 4–7 | 7 | 14 |
| Waystone camp | 12–18 | 15 | 35 |
| Moonroot Deep | 25–35 | 28 | 66 |
| Whole G-2 kit | 70–90 | 89 | 217 |
| Every recipe mastered | 100+ | 138 | — |

Earlier, untuned runs were much slower (the Waystone around night 50–100). As the owner noted, the spread between the different play styles shows the choices are real.

## Tests

- **G-2 loop probe:** `godot --headless --path game -- --run --g2-probe --run-seed=7`, 16 checks, **all pass**:
  - hub start
  - night 1 starts on day 1
  - basket cap
  - back exit
  - walking back keeps picks
  - home summary
  - pantry
  - market service (autoplayed)
  - stall once a day
  - buying the oil tank
  - mastery locked
  - save/load
  - the bigger tank drains slower
  - shutter locked
  - the day advances
  - skipping the stall and cart to go straight back out
- **G-1 probe:** still **11/11**.
- **Screenshots:** `docs/run/g2/shots/` (hub, quick menu, cart, recipe board, market menu, market service), captured off-screen.

## Playtest questions

1. Does a 90-second first night feel tense, or just short?
2. Is service busy and fun, or fussy? The grill's two presses versus steam's one.
3. Does each upgrade feel like it opens something? Are the material hunts fun or a chore?
4. Do you want to go deeper because of the recipes?
5. Does the yard feel free, and is going straight back out a real option?

## Since the checkpoint

- 2026-12-12: clearings are about 2.4x bigger with side trails and nooks (D-058). Probes still pass (G-2 16/16, G-1 11/11 on seeds 7, 11, 23).

## Known limits

- All placeholder art (greybox yard, market and customers); portraits are crops of your generated sheets.
- No sound.
- The market is a fixed screen rather than an isometric scene.
- Raw selling is all-or-nothing per ingredient.
- Pim's visit is a cameo only (no Kinship yet).
- Nightly conditions, Ivette, Vessa and hunting are later buckets.
