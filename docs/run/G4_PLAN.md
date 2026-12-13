# G-4 plan: the walkable stall, spirit regulars, the simmer pot, staff, and Vessa

**Status:** APPROVED 2026-12-13 (rev 2, with both recommendations: about 4 minutes of service; all four forest kits on now), building. The owner approved rev 1 "so far" and asked for three changes, all in this revision:
1. Every evening has a **closing time** (§3b).
2. **Menu slots can be upgraded**, and you can **swap a dish mid-shift**, with cravings drawn from everything you know rather than just tonight's menu, so you have to adapt (§3c).
3. **Use the owner's new art** now, with any animation done to the researched standard (§2b, §5b, and `docs/art/ANIMATION_RESEARCH.md`).

The three §11 recommendations from rev 1 are taken as accepted: one fixed screen, Vessa in G-4, and staff after Act 2. Builds on G-3 (built; checkpoint waiting for a playtest).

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

## 2b. The art in G-4 (rev 2)

The owner wants to see the new designs in the game. Every piece of art that exists goes in, and placeholders remain only where no art exists yet. Static art is cut with `tools/art/cut_kit.py`, as for the Glowcap kit.

| Where | Owner art used | Still placeholder |
|---|---|---|
| **The stall** | *Forager stall* (your stall, with its grill, pot, jars and stools); the dish, ingredient and **taste icons** in bubbles and on the ticket rail; the *market threshold* painting as the layout guide and the source of lanterns and props | Tables (no separate table art yet), Vessa's stall, folk customers |
| **Customers** | **Pim** (5 poses), the **Tallowtoads** (5 poses), the **Warden** (4 poses), Ivette and Brannoch portraits | Folk villagers (prompt 43) |
| **The yard** | *Yard stations*: the cottage, your stall cart, the notice board, the forest gate. Ivette's desk from *research table* | The desk's chair and lamp, if the sheet lacks them |
| **The forest** | **Kits on by default:** Glowcap Hollow (already cut) plus the **Mirror Fen, Thornwood and Moonroot Deep kits** cut the same way. The four *ground textures* as clearing floors; *path decals*; *forest materials* for the material pickups; *Odile's camp* and *Odile's notes* (replacing the G-3 placeholder shapes) | Creature rigs (the art bucket) |
| **UI** | *Moon icons* for the conditions line; taste icons; the Almanac as in G-3 | |

The forest change is broad. If any kit looks wrong in play, `--no-kit` switches back to greybox per run, so nothing is lost.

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

## 3b. The evening has a closing time (rev 2)

Rev 1 left this implicit: the evening ended when every customer had been served. Now it's explicit.
- **Service runs from opening to the closing bell:** about **4 minutes** of real time, shown as a lantern clock from 18:00 to 22:00 on the stall.
- **Customers are spread across the evening.** How many come still depends on reputation, tables and tonight's conditions (as now), so the count stays limited and is spread out rather than all at once.
- **Last orders** comes 30 s before the bell: no new arrivals, a chime, and Brannoch's line. At the bell, you finish whoever is seated. Anyone still queuing goes home, without a reputation loss.
- Closing early (Esc at the stall front) still works.
- The **cook-off** (§7) has its own 90 s clock instead.
- The length is one number in `economy.json`, to be tuned after the playtest.

## 3c. The menu: slots, swaps, and cravings that make you adapt (rev 2)

The owner's worry: with three fixed dishes, you'd just cook whatever you have the most ingredients for and never adjust to cravings. Three changes fix it.
1. **Cravings come from everything you know, not just tonight's menu.** A craving is drawn from the tastes of all your *known* recipes, weighted by tonight's conditions and by the regulars present.
   - Sometimes nothing on the menu fits. The bubble then shows the craving with a red ✗, and the customer waits on their patience.
   - In G-3 every craving was guaranteed to fit the menu. That's what made the menu choice weak.
2. **Swap a dish mid-shift.** Walk to the **menu board** and press E to swap one dish for another you know and have ingredients for.
   - The cost is the walk and the time, not coins. New and waiting customers can then order it.
   - A dish with an open ticket or one cooking can't be removed until it's done.
   - The rail shows the new menu at once.
3. **More slots.** A new gear line, the **Menu board**, takes you from 3 dishes to 4, then 5 (about 220 / 560 coins). The pot dish (§5) always has its own slot.

**Why it works:** choosing the menu is now a bet on tonight's conditions and regulars ("drizzle and Toads tonight: warm and nothing smoky"), and a swap is how you correct a bad bet mid-service. The sim reports how often a craving has no fit, with and without swaps, so the playtest can judge it.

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

## 5b. Animation (rev 2): researched first

The owner asked that any animating be researched first. The research and the rules it gives us are in **`docs/art/ANIMATION_RESEARCH.md`**. The short version:
- Pose to pose, then breakdowns.
- Nothing starts or stops together (overlap, follow-through, drag).
- Damped springs for secondary motion and squash, with volume kept.
- Timing is weight.
- Arcs, with deliberate breaks.
- Little anticipation for the player, generous anticipation for NPCs (a customer about to leave must read).
- Idles that breathe.
- Silhouettes that read at game size.
- In Godot: cutout hierarchies, RemoteTransform2D for draw order, Skeleton2D deform for floppy parts, cel swaps for what a rig can't do. IK is editor-only.

**Per character:**

| Character | How |
|---|---|
| **The forager** | Keeps its painted frames. A carried dish (or tray) rides on a **follow spring**: it drags as you start, settles as you stop |
| **Pim** | Pose swaps from the 5 drawn poses for the acting beats (sit, order, eat, coin, leave); a quick **hop-walk** on arcs; **ears on a Skeleton2D deform** that drag; a blink |
| **The Tallowtoads** | Hops with an anticipation squash, stretch in the air, a hard landing and a settle; the **candle flames lag** on a spring; tongue and eat poses |
| **The Warden** | Slow and heavy: a long-arc glide, a low-frequency bob, **ear-fronds and moss drag** with high damping (the Warden is being redesigned without antlers: prompt 55), a slow head-dip when eating |

**Rev 3 (2026-12-13, owner, during the build): real skeletal rigs for every character.**
- The first Pim sample squashed and warped the whole pose painting. The owner: "pim is just an animated image, pim is going to need an actual skeleton rig and so will any other character we use".
- So each character is rebuilt as a Skeleton2D rig from a **part sheet**: separate pieces with overlapping joints, eye and mouth overlays, segmented ears, tails and flames. The forager's sheet exists (prompt 41, `forager rig.png`). Pim, the Tallowtoad, the Warden, Vessa and the villagers need prompts 49-53.
- The rig pipeline works from a data file per character: parts, pivots, the bone tree and draw order.
  - **Pose keys** are bone rotations, eased pose to pose.
  - **Secondary motion** comes from springs on the ear, flame, moss and hair bones.
  - **Blinks and mouths** are overlay swaps.
  - **Squash** is applied to the body bone only.
- **The gate moves to the first rig, shown as a GIF.** Until a character's rig exists, it appears as its still painted pose (swapped on beats), not a warped image.

**The gate (rev 2, superseded by rev 3 above): Pim first.**
- Pim is animated first: walk in, sit, order, eat, pay, leave.
- I capture it as a short GIF (from Godot frame captures, with PIL; no new tools) and show the owner, checked against the research checklist.
- **The toads and the Warden wait for the owner's OK on Pim.** If the bar isn't met, it's fixed before it spreads.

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

0. **Art first (rev 2):**
   - Cut the stall, yard stations, Fen/Thornwood/Deep kits, ground textures, path decals, materials, camp, notes, moon and taste icons.
   - Turn the kits on by default (`--no-kit` turns them off).
   - Replace the yard and forest placeholders that have art.
1. **The stall scene:** the layout from §2, greybox shapes in the threshold painting's arrangement, the forager walking with collisions, the fixed camera, stations with the amber in-range ring (as in the yard).
2. **Customers as walkers:** arrive, seat or queue, bubble, patience, eat, leave, walk-outs.
   - **The evening clock and last orders (§3b).**
   - **Pim's animation sample (§5b), shown to the owner as a GIF before the other regulars are animated.**
3. **The order flow:** take orders (cravings chosen at the seat), the ticket rail, cooking at stations with the windows in the world, hands and Tray, the pass, serving, refusals, the quiet start.
4. **The menu (§3c):** the board station, mid-shift swaps, the Menu board gear, cravings drawn from all known recipes.
   **G-3 rules ported** onto the new flow: tastes, cravings, conditions, Ivette's visit, Brannoch's verdict, reputation, mastery. The old market screen is retired.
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
| **D-078** | **A closing time:** each evening runs about 4 min (a lantern clock from 18:00 to 22:00), customers spread across it, last orders at 30 s, no new arrivals after, the seated are finished. The cook-off has its own 90 s |
| **D-079** | **Menu that adapts:** cravings drawn from all *known* recipes (not just the menu), mid-shift swaps at the menu board, and a Menu board gear line (3 → 4 → 5 slots) |
| **D-080** | **The owner's art goes in now:** the stall, yard stations, all four forest kits on by default, ground textures, decals, materials, camp, notes, icons, and the spirit customers. Placeholders remain only where no art exists |
| **D-081** | **Animation by the researched rules** (`ANIMATION_RESEARCH.md`): pose swaps plus springs, overlap and Skeleton2D deform for the regulars; the forager keeps its frames, with a sprung carry. **Pim is shown to the owner as a GIF before the others are animated** |

**Rev 1's questions:** taken as answered with the recommendations (one fixed screen; Vessa in G-4 with dawnsilk later; staff after Act 2 with 6 seats or the pot).

**Rev 2's questions (my recommendation first):**
1. **Evening length:** *recommended:* about 4 minutes of service, tuned after the playtest. Or shorter (3 min, snappier) or longer (5 min, more room to build up)?
2. **Forest art:** *recommended:* all four kits on by default now, so you see the whole game in your art. Or only the market and the yard in G-4, with the forest kits left behind `--kit` until the art bucket?

## 12. A critic's view of the risks

- **Busywork.** Walking is only fun if it's the *price of a choice*. Keep the stall small, the bubbles clear, and every trip about a decision. If it plays like chores, cut the distances before adding anything.
- **Readability at 8 seats.** Eight customers, three burners and a pot is a lot to read. Icons, not words, and one bubble per customer, always. The probe checks distances; the playtest checks the rest.
- **Being too close to the reference.** The flow is a genre convention (seat, order, cook, serve), and the theme keeps it ours: spirits who can't make fire, the Pact, a shared table, a rival who is *right* about something.
- **Placeholder art** is what will undersell this most. The owner's stall and threshold paintings and the G-4 prompts (43–48) should land before G-4's market is judged as a look.

## Rev 4 (owner, during the build, 2026-12-13): liveliness

"we should also add some more liveliness... animating the environment (plants, things in the background every now and then, steam and smoke from cooking)". Added to G-4's art work (D-080), no new gameplay:
- **Wind:** wind in the plants and foliage. Each kit kind gets its own amount (reeds and ferns most, trees least, rocks none), with each plant out of step with its neighbours.
- **The stall:**
  - smoke over a grilling burner
  - steam over a steaming dish and the simmer pot
  - lantern flicker
  - now and then a moth or bird crosses the backdrop
- **The forest:** ambient particles per area.
  - Glowcap Hollow: fireflies and drifting spores
  - Mirror Fen: midges over the water
  - Thornwood: falling leaves
  - Moonroot Deep: slow silver motes
- **The yard:** chimney smoke from the cottage.

The owner's other ideas (more ingredients per clearing, gathering from non-spirit creatures, an apex creature per area) are a gameplay bucket, **G-5**, to be planned at the G-4 checkpoint (see the roadmap).
