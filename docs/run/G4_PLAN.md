# G-4 plan: the walkable stall, spirit regulars, the simmer pot, staff, and Vessa

**Status:** PROPOSED 2026-12-13, waiting for the owner's approval. Builds on G-3 (built; checkpoint waiting for a playtest). Placeholder art, as before, laid out like the owner's *market threshold* painting.

## 1. Goal

Today the market half is a menu screen and a queue of boxes. G-4 makes it the other half of the game: **a small place you walk around in**, like a clearing, where the pressure is your own feet.

1. **The walkable stall (the foundation).** Customers walk in and sit down. You take their order at the table, walk to the stove, cook there, carry the dish out and serve it. This follows the owner's direction: Dave the Diver's restaurant half is the genre reference, done our own way.
2. **Spirit regulars and Kinship.** The Supper Pact made playable: spirits start coming back to the market. Each has a quirk, and feeding them well builds Kinship.
3. **The simmer pot.** A third technique: stir to a rhythm, and one pot makes several bowls.
4. **Staff.** Once there are more tables than one forager can cover, hire help. Folk can cook and serve; spirits can only serve, because spirits can't make fire (the Pact).
5. **Vessa.** Her rival stall across the lane takes some of your walk-ins, and she challenges you to a cook-off every week. Dawnsilk and dawn foraging come later (§10).

**What carries over from G-3 unchanged:** the rules from G-3:
- tastes and craving orders
- conditions at the market
- the quiet start
- Ivette's weekly visit
- mastery and prices
- the pantry, and ingredients taken when you *start* a dish

Only the menu-and-queue *screen* is replaced.

## 2. The stall, as a place

**One screen, fixed camera** (recommended; see §11). The whole stall, its tables and the lane are visible at once, so you can always see who is waiting and what is burning. It's drawn in the same isometric greybox as the clearings, with the forager controlled exactly as in the forest (WASD, Shift to run). The layout follows the *market threshold* painting, under the hollow tree:

| Area | What's there |
|---|---|
| **Your stall** (left) | The **stove** (1–3 burners, from the existing Burners gear), the **steamer**, the **simmer pot** (once bought), the **pass** (a shelf where finished dishes wait: G-3's spare shelf, now a real place), the **pantry crate**, and the **menu board** |
| **The tables** (centre) | 2 tables × 2 stools to start (4 seats). The **Awning** gear becomes **Tables**: tiers add a table each (6, then 8 seats) |
| **The lane** (right) | The entrance where customers arrive and queue when every seat is full. **Vessa's stall** across the way (§7) |
| **Corner** | Brannoch's cart (decor during service), the way back to the yard |

**Distances are the tuning knob.** From the stove to the farthest seat is about 2.5 s at a walk and 1.5 s running. That's far enough that the route matters, and short enough that it never feels like a commute. The probe checks it (§9).

## 3. Service: the order flow

**Before opening:** walk to the **menu board** and pick up to 3 dishes (plus the pot dish, §5). This is the same choice as G-2, now at a station instead of a screen. Brannoch's weather hint is shown there. Press E at the **stall front** to open.

**The quiet start (D-067):** 8 s before anyone arrives. Start dishes for the pass.

**One customer, start to finish:**

| Step | Who does it | What happens |
|---|---|---|
| 1. Arrive | Customer | Walks in from the lane. Sits at a free seat, or queues at the entrance (their patience drains at half speed while queuing) |
| 2. **Take the order** | You (or a server) | Walk to them and press E. A **dish order** goes straight to the **ticket rail** (top of the screen). A **craving** (G-3) is chosen right there: W/S to pick the dish, E to confirm. Until you take it, their bubble shows "?" and patience drains |
| 3. **Cook** | You (or a cook) | At the stove, press E to put the oldest ticket that station can cook onto a free burner (W/S picks a different ticket). The burner cooks on its own. **The timing windows (flip, take off, the lid rattling) only work while you stand there**: walk away and a grill skewer misses its flip. Each burner's bar shows in the world above the stove |
| 4. Plate | You | Take it off in the window. The dish goes **into your hands** (1 dish; the new **Tray** gear carries 2, then 3), or onto the pass if your hands are full |
| 5. **Serve** | You (or a server) | Walk to the customer and press E. The right dish: they pay (price × quality, tips from patience left). The wrong dish or a half-fit craving: refused, and it goes back to the pass |
| 6. Eat and leave | Customer | They eat for a few seconds, then go. Their seat frees up |

- **The interesting decisions** are which order to take first, which ticket goes on which burner, and whether to wait by the grill for the flip or run a dish out. The walking makes those choices matter.
- **Walk-outs:** patience runs out, and they leave. If you hadn't started their dish, the ingredients come back. A dish already cooking goes to the pass when it's done.
- **Controls:**
  - E does everything, depending on where you stand: menu board, seat, stove, pot, pass.
  - W/S picks among choices: a dish for a craving, a ticket at the stove.
  - 1/2/3 still play a specific burner when you stand at the stove.
  - Esc closes the stall early.
- Readability comes first. Every seated customer has one bubble: "?", the dish icon, the craving's taste icons (from the owner's *taste icons* sheet), or "eating". Burners show their window in-world. The rail shows the tickets in order.

## 4. Spirit regulars and Kinship

The lore (D-059): spirits stopped coming to the market, nobody remembers why, and the Pact says forage only if you share the cooking back. G-4 starts bringing them back. **Customers are folk and spirits, never forest creatures** (owner: not the Glasswader). The lore doc's old line about a mirror-plate Glasswader is removed.

| Regular | Arrives | Quirk | Won't eat | Tips in |
|---|---|---|---|---|
| **Pim** (whisperling) | From day 3, as now | **Steals from the pass:** if a glowing dish sits on the pass for over 8 s while Pim is seated, Pim pockets it, unpaid. Fed well, Pim hums pieces of the Pact song | Nothing bitter | Buttons (coins, random as now) |
| **Tallowtoads** | After Ivette arrives (Act 2) | **Come in pairs**, share one table, and want the same thing. Serve both within 5 s of each other for a "together" bonus | Anything smoky (grilled) | **Tallow** (the material) |
| **The Warden Who Visits** (Hushwarden) | After Act 3 (the camp) | **Takes two seats, eats slowly** (3× as long), silent. While the Warden is seated, nobody else's patience drops below half: everyone minds their manners | Anything from Thornwood | **Warden moss**, a new ingredient that only comes from here (§5) |

**Kinship** (one meter per regular, 0–5 hearts):
- A heart fills from good meals: fit, quality, and patience left. A walk-out or a refused dish takes some back.
- **Hearts unlock things:**

| Hearts | What it unlocks |
|---|---|
| 1 | Their Almanac page (a new **Regulars** tab) |
| 2 | They visit more often |
| 3 | They can be **hired as a server** (§6) |
| 4 | A lore scene |
| 5 | A gift: Pim's song piece, the Toads' tallow recipe hint, the Warden's moss tea |

- **The Pact returning:** total Kinship raises the share of spirit customers, from 0 up to about 35% of all customers. Spirits pay a little less and tip a lot more, so the market *feels* different as you go.
- Lines for all three regulars are written into `dialogue.json`, in the approved voice.

## 5. The simmer pot

- **A new station.** Bought at Brannoch's cart: 1 tier, about 450 coins.
- **How it plays:**
  - Start a **pot recipe** at the pot: the ingredients for **3 bowls** at once (4 with mastery).
  - Then **stir to the rhythm**: the pot pulses, and pressing E on the pulse stirs it. Good stirs raise quality.
  - Leave the pot alone for more than about 6 s and it starts to catch: quality falls, then it burns.
  - When it's ready, E at the pot ladles one bowl into your hands. The pot keeps warm for the rest of the evening.
- **Why it matters:** one pot means three serves, but only if you keep coming back to stir. That pull is what makes a **cook on staff** worth paying.
- **Pot recipes** (new; tastes follow D-065, and simmering *keeps* every taste and adds warm):

| Recipe | Needs (for 3 bowls) | Tastes | Price per bowl |
|---|---|---|---|
| **Glowcap broth** | 3 glowcap | glowing, bitter, warm | 14 |
| **Thornberry stew** | 2 thornberry, 2 fen-pearl rice | tart, sweet, warm | 30 |
| **Warden's moss tea** | 2 warden moss | earthy, warm, *calming* (Warden gift: everyone's patience +20% for 30 s after it's served) | 22 |

- **Earthy** is a new taste. It's only in Warden moss.
- The owner's dish icons already include *warden_tea* and *mushroom_mash*. The broth uses the mash icon until a broth icon exists.

## 6. Staff

**When:** a **Help Wanted** board appears in the yard after Ivette arrives *and* you own 6 seats or the simmer pot. Help arrives when the work outgrows one forager, not before. Brannoch introduces it: "You can't be in two places. Believe me, I tried for twenty years."

**Candidates:** 3 on the board each week, from two kinds:

| Kind | Roles | Notes |
|---|---|---|
| **Folk** (villagers, generated from a name and trait list) | Cook *or* server | Cook skill varies |
| **Spirit regulars** (at 3 Kinship hearts) | **Server only**, because spirits can't make fire | Each keeps their quirk: Pim is fast but now and then nibbles a glowing garnish (quality −0.1); the Warden is slow but customers near them don't walk out |

**Stats:** Speed, Skill (cooks hit windows more often; servers choose better dishes for cravings) and Charm (tips). **Wage** per evening, paid only on nights the stall opens. Up to **2 staff** in G-4.

**What they do (simple, readable AI):**
- **Server:** takes orders (cravings: picks the best-fitting dish, by skill), carries dishes from the pass to the right seat, then goes back to the pass.
- **Cook:** assigned to one station (a burner group or the pot). Takes tickets that station can cook, hits windows with their skill, puts dishes on the pass, keeps the pot stirred.
- **You can always do anything yourself.** Staff fill the gaps; they don't take over.

**Growth:** each evening worked raises skill a little, up to a cap. Fire someone from the board (no penalty, a line).

## 7. Vessa

- **Arrives** with Act 2, the week after Ivette (a short scene in the lane). Her stall opens across the lane.
- **Competition:** her stall takes a share of your walk-ins, between 0% and 25%. The share depends on her reputation against yours. Her reputation grows slowly each week, and each cook-off you win knocks it back.
- **The weekly cook-off** (every 7th evening after she arrives, instead of normal service):
  - **Three judges** sit at the centre table: a villager, a spirit regular, and Brannoch.
  - Each judge names a **craving**. You have **90 s** to serve all three.
  - Your score per judge is fit, quality and speed. **Vessa's score** is shown as three steaming bowls. It's a target that rises over the weeks, with a small random swing.
  - **Win:** coins, reputation, and **Vessa's trust** +1. **Lose:** a barb, and nothing else lost.
  - Three wins bring a *grudging respect* scene. That sets up her dawnsilk arc for later.
- **Art:** a placeholder figure at her stall, with the old portrait in the speech box until prompt 46 (the dawnsilk redesign) is generated.
- Her lines (barbs, results, the respect scene) go into `dialogue.json`.

## 8. Gear and economy

All new numbers live in `economy.json`, so the sim reads them too.

| Line | Change |
|---|---|
| **Awning → Tables** | Tiers become 4 → 6 → 8 seats (prices unchanged). The customer count still rises with reputation; seats limit how many sit at once |
| **Burners** | Unchanged: 1 → 2 → 3 burners on the stove |
| **Tray** (new) | Carry 2 dishes, then 3 (about 180 / 420 coins) |
| **Simmer pot** (new) | 1 tier, about 450 coins |
| **Staff wages** | About 8–20 coins an evening, by stats |

The **sim** gets a throughput model: walking and cooking time per dish, seats, staff and the pot. It reports when you'd hire, and whether staff pay for themselves. **Report only, no tuning (D-057).**

## 9. Build parts

1. **The stall scene:** the layout from §2, greybox shapes in the threshold painting's arrangement, the forager walking with collisions, the fixed camera, stations with the amber in-range ring (as in the yard).
2. **Customers as walkers:** arrive, seat or queue, bubble, patience, eat, leave, walk-outs.
3. **The order flow:** take orders (cravings chosen at the seat), the ticket rail, cooking at stations with the windows in the world, hands and Tray, the pass, serving, refusals, the quiet start.
4. **G-3 rules ported** onto the new flow: tastes, cravings, conditions, Ivette's visit, Brannoch's verdict, reputation, mastery. The old market screen is retired.
5. **The simmer pot:** the station, the stir rhythm, the three pot recipes, warden moss, the earthy taste.
6. **Spirit regulars:** Pim, the Tallowtoads and the Warden, with arrival rules, quirks, refusals and tips. Remove the mirror-plate Glasswader from the lore doc.
7. **Kinship:** meters, unlocks, the Almanac's **Regulars** tab, the spirit share of customers, their lines and scenes.
8. **Staff:** the Help Wanted board in the yard, candidates, hiring and firing, wages, the cook and server AI, skill growth.
9. **Vessa:** her stall, the share of walk-ins, her arrival scene, the weekly cook-off, trust, her lines.
10. **Gear, economy and the sim:** Tables, Tray, the simmer pot, wages; the sim's throughput model (report only).
11. **Tests:**
    - **G-4 probe**, about 20 checks, using a market bot that walks and works the stations:
      - stove to the farthest seat in under 3 s
      - a seat taken, an order taken, cooked, carried, served and paid
      - a craving chosen at the seat
      - a refusal goes to the pass
      - a walk-out returns its ingredients
      - the Tray carries 2
      - the pot makes 3 bowls, and an unstirred pot burns
      - Pim steals from the pass
      - the Toads arrive in pairs
      - the Warden takes two seats
      - Kinship rises and unlocks
      - staff appear on the board, and a hired server serves, and a hired cook cooks
      - Vessa takes a share of walk-ins
      - a cook-off resolves
      - save and load keep the new state
    - **G-2 and G-3 probes** updated where they drove the old market screen, with the same checks kept.
    - **G-1** stays green.
12. **Checkpoint:** screenshots (an empty stall at the quiet start, a full service, a craving at the seat, the pot, Pim at the pass, the Warden's two seats, the Help Wanted board, staff working, the cook-off), `G4_CHECKPOINT.md`, docs, memory, commit, push, stop.

## 10. Not in G-4

- **Vessa's dawnsilk and dawn foraging:** her trust arc continues in a later bucket, with the new resource and the dawn window.
- **Acts 4–5:** the Moon-hare, the Long Supper.
- **More regulars** beyond the three, and more staff slots.
- **Real art and sound** (the art bucket). Prompts 43–48 cover the villagers, spirit customers, the Warden, Vessa's redesign, a creepier Pim and the service view.
- **Retuning** oil and pacing for the bigger clearings: waits for the G-3 playtest.

## 11. Decisions to approve

| ID | Proposal |
|---|---|
| **D-070** | **The walkable stall** replaces the market screen: one fixed-camera screen in the threshold painting's layout, the forager walks it, distances tuned to about 2.5 s from stove to the farthest seat |
| **D-071** | **The order flow:** take the order at the seat (cravings chosen there), tickets on a rail, cooking windows only playable while standing at the station, dishes carried by hand (Tray gear for more) or left on the pass, served at the seat |
| **D-072** | **Seats and gear:** Awning becomes Tables (4/6/8 seats); new Tray (2/3) and Simmer pot lines |
| **D-073** | **The simmer pot:** stir on the pulse, 3 bowls per pot, burns if left alone; 3 pot recipes; new **earthy** taste and **warden moss** |
| **D-074** | **Spirit regulars:** Pim, the Tallowtoads and the Warden with the quirks, refusals and tips in §4. Customers are folk and spirits, never forest creatures |
| **D-075** | **Kinship:** 0–5 hearts per regular, unlocks as in §4; total Kinship raises the spirit share of customers up to about 35% |
| **D-076** | **Staff:** a Help Wanted board after Act 2 and 6 seats or the pot; folk cook or serve, spirits serve only (they can't make fire); Speed/Skill/Charm, wages, up to 2 |
| **D-077** | **Vessa:** her stall takes 0–25% of walk-ins by relative reputation; a weekly 3-judge cook-off; trust leads to a respect scene. Dawnsilk later |

**Questions you can answer with the approval (my recommendation first):**
1. **Camera:** *recommended:* one fixed screen, so you always see the whole stall. Or a bigger stall that scrolls with you (more walking, less readability)?
2. **Vessa in G-4:** *recommended:* yes, her stall and the cook-offs now, with dawnsilk and dawn foraging later. Or move all of Vessa to the next bucket and keep G-4 to the stall, spirits, the pot and staff?
3. **Staff timing:** *recommended:* after Act 2 and once you own 6 seats or the pot. Or available from the start of G-4's market, as a choice you can make early?

## 12. A critic's view of the risks

- **Busywork.** Walking is only fun if it's the *price of a choice*. Keep the stall small, the bubbles clear, and every trip about a decision. If it plays like chores, cut the distances before adding anything.
- **Readability at 8 seats.** Eight customers, three burners and a pot is a lot to read. Icons, not words, and one bubble per customer, always. The probe checks distances; the playtest checks the rest.
- **Being too close to the reference.** The flow is a genre convention (seat, order, cook, serve), and the theme keeps it ours: spirits who can't make fire, the Pact, a shared table, a rival who is *right* about something.
- **Placeholder art** is what will undersell this most. The owner's stall and threshold paintings and the G-4 prompts (43–48) should land before G-4's market is judged as a look.
