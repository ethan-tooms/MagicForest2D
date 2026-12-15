# G-4 gameplay events and timings (handoff to Codex)

**What this is:** the gameplay state that drives each visual cue at the stall, when it changes, and how long gameplay waits. Claude owns these rules. Codex owns how they look and move.

**One rule throughout:** gameplay never waits for an animation. Every duration below is a gameplay number from `game/data/economy.json` (the `market` and `staff` blocks). An animation must fit inside it, or be cut off cleanly when the state changes.

Code: `game/scripts/meta/market.gd` (customers, stations), `market_staff.gd` (helpers), `staff.gd` (hiring rules).

## Customers (`Market.customers[i]["state"]`)

| State | Enters when | Leaves when | Duration / speed | Cue it should drive |
|---|---|---|---|---|
| `walk_in` | spawned at the door with a seat | reaches the seat | walk: folk 150, Pim 210, Toads 120, Warden 70 px/s | walk cycle toward the seat |
| `queue` | spawned with no free seat (up to 4 in line) | a seat frees (→ `walk_in`), patience runs out, or last orders | patience drains at 0.5× | waiting in line, glancing at the stall |
| `order` | sat down | an order is taken (→ `wait`) or patience hits 0 (walk-out) | patience 50 s × conditions (Warden 1.4×) | sitting; bubble shows the dish or the craving |
| `wait` | an order is taken (player or server) | served (→ `eat`) or patience hits 0 | patience refills on ordering, then drains at 0.6× | sitting and waiting; impatience as the bar empties |
| `eat` | served | eat time ends (→ pays, `leave`) | 3.0 s (Warden 9.0 s) | eating; the pay moment is at the END |
| `leave` | paid, walked out or sent home at last orders | off past the door | same walk speeds | walk out; angry bubble "Too slow..." only on a walk-out |

Moments to show, and the field that marks each:
- **Craving chosen at the seat:** `c["choosing"]` is true while the player picks with W/S.
- **Pay:** `_pay`. A coin pop rises for 1.2 s. `c["paid"]` makes it fire once only.
- **Walk-out:** `_walk_out` (counts against reputation). Being sent home at last orders isn't a walk-out and costs nothing.
- **Together bonus:** the Toads were served within 5 s of each other (`served_at` on both).
- **Calming tea:** `calm_t` is above 0 for 30 s. Patience drains 1.2× slower for everyone.

## The player at the stall

The player's station actions happen instantly on the E press. A rig can play a short action, but gameplay has already happened.

| Action | Where | What changes |
|---|---|---|
| Take an order | a seat, customer in `order` | `place_order`: the ingredients are reserved now and a ticket appears on the rail |
| Light, flip or take off a burner | stove (within 190 px) | grill: flip window at 38–60% of 6.0 s, done window at 85–115%. Steam: done window at 85–115% of 8.5 s. Burns at 1.6× |
| Pick up or put down | pass | hands hold up to the Tray's carry count (1/2/3); the pass holds up to 6 |
| Serve | a seat, customer in `wait`, matching dish in hands | → `eat` |
| Stir the pot | pot | on the beat if the stir lands within ±18% of a 1.2 s pulse. Starts catching after 6 s unstirred, burns after 14 s; cooks in 16 s; 3 bowls |

## Helpers (`MarketStaff.state`, emits `event(name, data)`)

| Role | States | Timed actions (gameplay waits this long) | Events emitted |
|---|---|---|---|
| Server | `idle` → `to_order` → (take order) → `idle`; `idle` → `to_pickup` → `to_serve` → (serve) → `idle`; `to_return` when the customer was already served by someone else | take an order 1.2 s, pick up 0.5 s, serve 0.6 s. Walk speed 130–240 px/s from the Speed stat | `staff_take_order`, `staff_pickup`, `staff_serve` |
| Cook | `idle` at the stove, walks to the pot to stir when it's due | flips and takes off at the middle of the window on a Skill roll, late if the roll fails. Starting a pot or ladling takes 0.5 s | `staff_cook_start`, `staff_stir` |

**Spirit helpers** use their existing still poses until their designs are approved and rigged:
- **Pim:** sometimes nibbles a glowing garnish on pickup, with a toast.
- **The Warden:** nobody within 260 px walks out.

## Pim's theft (Codex's critic note, timings)

1. A glowing dish becomes vulnerable once it has sat on the pass for **8 s** while Pim is seated (`order`, `wait` or `eat`).
2. The player can stop it by picking the dish up, or by not leaving glowing dishes on the pass.
3. The dish is lost, unpaid, with a toast.

Nothing warns the player before 8 s. If the theft needs a tell, the smallest test is Pim's head turning toward the pass at about 5 s (gameplay already knows the dish's age, `d["t"]`).

## Kinship (presentation hooks)

- **At the stall:** crossing a heart shows a toast.
- **At home:** that regular's line, and at 4 hearts their story, play in the say box after you return from the market (`Progress.pending_say`).
- The Almanac's Regulars tab appears at the first heart.
- Hearts are a float from 0 to 5 (`Progress.hearts(who)`). Unlocks are one-time (`Progress.kin_reached(who, n)`).
