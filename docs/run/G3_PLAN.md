# G-3 plan: the Almanac, Ivette, the story begins, nights that differ, and a deeper market

**Status:** APPROVED 2026-12-13 (rev 2, with both recommendations: the lens needs Ivette's study; at most one Odile note placed per night), building. Builds on G-2 (built) and the approved lore (D-059, `LORE_AND_DIALOGUE.md`). Placeholder art, as before.

## 1. Goal

After G-2 the loop works, but every night is the same night and the forest says nothing back. G-3 adds four connected things:

1. **A new verb, *observe*.** Watching creatures without being seen fills the **Forager's Almanac**. It is a second kind of haul: knowledge instead of food.
2. **Ivette Quell arrives** with a research desk in the yard. Her **field requests** turn the Almanac and the forest into goals, and they pay.
3. **The story starts.** Acts 1–3 of the approved lore: Brannoch's hints about Odile, Ivette's arrival, **Odile's notes** hidden in the bigger clearings, and **Odile's camp** at the Waystone.
4. **Nightly conditions.** The moon phase and the weather change how each night plays, and you see them before you set out.
5. **A deeper market (rev 2).** Customers who order by *craving* instead of by dish, so grill vs steam becomes a choice. Conditions reach the stall too. And a short quiet start after opening (§5b).

A data-driven **dialogue system** sits under all of it, so story lines are written in one file, not in code.

**Not in G-3:** Vessa, spirit customers and Kinship, the simmer pot and staff (the market bucket, G-4; see §9).

## 2. Observe and the Almanac

**The verb:** stand still near a creature that hasn't noticed you and **hold V** (gamepad **Y + LB**, see §7) to sketch it.
- A sketch takes **2.5 s**. A sketch ring fills around the forager, and the lantern can be dim or shuttered (sketching in the dark is part of the skill).
- **Range:** about 420 px, and the creature must be on screen.
- **Interrupted** if the creature becomes alarmed (any "!"), if you move, or if it leaves range. A failed sketch costs only the time.
- **What you record is the behaviour the creature is doing at that moment.** Each creature has 2–3 behaviours to record, so you have to *make* or *wait for* the interesting moments:

| Creature | Behaviours to record | How you get the moment |
|---|---|---|
| Lampwick moths | Drifting · **Swarming a lantern** · **Chasing a lure** | Brighten your lantern; or throw a lure and watch |
| Brambleback | Grazing · **Stamping** (about to charge) · Retreating | Let it half-notice you, then stay still while it stamps |
| Glasswader | Wading · **Stalking a reflection** · Shrieking | Step into water at the edge of its view, then out |
| Gloamjaw | **False light** (Moon lens on) · Creeping | Only at the Deep, only with the lens; the most dangerous page |

**Almanac pages.** Each creature page fills with its behaviours (3 sketches each). Ingredient pages fill by bringing things home: quality, where found, a hint. Place pages fill on the first visit to each area. A **Notes** section collects Odile's notes (§4). Every page gets a margin note in the forager's voice when it completes (the approved lines, plus more).

**Reading it:** **J** anywhere (it pauses the night) and from the Tab quick menu. Placeholder UI: a two-page book layout with text and coloured shapes for sketches. The sketchbook look is the art bucket's job.

## 3. Ivette's research desk

- **Arrival:** the first time you reach Mirror Fen or Thornwood (about night 7), Ivette is waiting in the yard the next day. She gets a short intro scene with her portrait cropped from your sheet, and her **desk** appears as a fifth station.
- **Field requests:** up to **3 open at a time** on her desk. You can turn any down and get a new one the next day. Two kinds:
  - **Studies** (hand-written, one-off, in a fixed order that follows the acts; ~14 in G-3). Examples:
    - "Record moths chasing a lure."
    - "Record a Brambleback stamping, and survive."
    - "Bring me thorn-wire. I want to know why it's warm."
    - "Find something of Odile's." (after Act 3)
    - "Record a Gloamjaw's false light through the Moon lens."
  - **Errands** (generated, repeatable): bring N of an ingredient at quality Q or better, or a material. These pay about 1.3× what the stall would, to keep them worthwhile without replacing cooking.
- **Rewards:** coins on every request. Studies also give an Almanac page bonus and sometimes **research**:
  - **"On false lights"** unlocks the **Moon lens** at Brannoch's cart. Today it's always for sale; now you have to study a Gloamjaw lure first. That gives the lens a reason, and Ivette a role in the gear climb.
  - **"Heat in the thorns"** gives a one-time 3 thorn-wire, so the boots tier 2 isn't blocked by bad luck.
- **Trust:** finished studies raise Ivette's trust. Trust only unlocks her later lines and studies in G-3; it does more in G-4+.

## 4. The story (Acts 1–3)

| Beat | Trigger | What happens |
|---|---|---|
| **1a. Whose stall** | Day 2, then 3 random days in the first week | Brannoch drops hints: the lantern's bell, "They hated the Fen", a name that slips out once |
| **1b. The bell** | First full moon (§5) | The lantern's bell rings once by itself at the forest gate. The forager notes it in the Almanac. No explanation |
| **2a. Ivette** | First Fen or Thornwood visit, next day | Her arrival scene and desk (§3) |
| **2b. Notes** | From Act 2 on | **Odile's notes** appear at the end of side-trail nooks: 8 in all (2 per area, Deep ones locked until you reach the Deep). Each is a 1–3 line page in the Almanac. Finding one costs a search (about 1.5 s, like materials). Every night, at most one unfound note is placed, in a random eligible nook, so they're found over many nights |
| **3. The camp** | First Waystone visit | A cold stove and bedroll beside the Waystone (placeholder shapes). Interact: the note from the lore doc. Next morning, **Brannoch's first real scene**: who Odile was, in 6–8 lines. Unlocks Ivette's "Find something of Odile's" study and the Deep notes |

**After Act 3**, Brannoch's greetings change pool: he talks about Odile now and then, and he starts asking where you went.

Acts 4–5 (the Moon-hare, the Long Supper) are later buckets.

## 5. Nightly conditions

Rolled for the coming night when you come home. Shown at the forest gate, on the quick menu, and as one line at the top of the HUD during the night.

**Moon phase:** an 8-day cycle (new → waxing → half → gibbous → full → gibbous → half → waning).

| Phase | Effect |
|---|---|
| **New moon** | Ambient light −35%. Creatures' sight −20%. Gloamjaw false lights appear 50% more often |
| Waxing / waning | Ambient light −15% |
| Half | Normal |
| Gibbous | Ambient light +15%. Creatures' sight +10% |
| **Full moon** | Ambient light +35%; you can forage with the lantern dimmed. Creatures' sight +20%. **Fen-pearl rice quality +0.15**, because it grows where moonlight reflects. The bell beat (§4) |

**Weather:** rolled independently. Clear 55% · fog 25% · drizzle 20%.

| Weather | Effect |
|---|---|
| **Fog** | All sight ranges −35%, yours and theirs: light radius looks shorter and the fog layer is thicker. Sneaking is easier, finding things is harder |
| **Drizzle** | Your footstep noise −40% (the rain covers it), so the Brambleback hears less. Glasswaders are more alert, because reflections are everywhere: water sight range +25%. Lantern oil burns 10% faster |

**One set per day.** Conditions are rolled when you come home and cover that evening's market *and* the next forest night, so you can plan both.

**Rule:** conditions change *how* a night plays, never whether it's fair. No condition stacks to more than about ±35% on any one number. The economy sim gets the same multipliers.

## 5b. The market slice (rev 2)

**Cravings.** Every dish gets taste tags from its ingredients and its technique:
- **Ingredients:** glowcap = glowing, bitter; Fen-pearl rice = sweet; thornberry = tart; moonroot sap = glowing, rich.
- **Grilling** removes *glowing* and *bitter* and adds *smoky*. **Steaming** keeps them and adds *warm*. (This is the world doc's glowcap rule.)

| Dish | Tags |
|---|---|
| Glowcap skewer (grill) | smoky |
| Steamed glowcap dumplings | glowing, bitter, warm |
| Fen-pearl rice porridge (steam) | sweet, warm |
| Thornberry-glazed skewer (grill) | smoky, tart |
| Rice and thornberry jam bowl (steam) | sweet, tart, warm |
| Moonroot-glazed bun (steam) | glowing, rich, sweet, warm |

- **How orders work:** from day 4, some customers (rising to about 40%) order a **craving** instead of a dish. Examples: "something that glows", "nothing bitter", "something warm", "something sweet and tart". Their bubble shows the craving.
  - **Serving:** any menu dish that fits is accepted; you choose which with A/D at the burner.
  - **Paying:** a dish that matches every word pays +25%. One that only half-fits ("warm", but also bitter when they said "nothing bitter") is refused.
- **What it changes:**
  - **From day 4:** with only the two glowcap dishes, the choice is "glows" vs "not bitter", which is exactly grill vs steam.
  - **As recipes arrive:** the menu itself becomes a decision. Which three dishes cover tonight's likely cravings?
- **Ivette stops by** the stall once a week as a customer, always with a craving, plus a line from the dialogue file.

**Conditions at the stall** (the same day's roll; each capped at ±35%):

| Condition | At the market |
|---|---|
| Drizzle | Customers −20%. "Warm" cravings are twice as common, and warm dishes get +15% tips |
| Fog | Customers −30%, but patience +25%: the ones who find you stay |
| Full moon | Customers +20%, more night owls, Pim more likely |
| New moon | Customers −15%. "Glowing" cravings are twice as common: people want light |

The menu screen shows the day's conditions and a one-line hint from Brannoch ("Wet night. Steam something.").

**A quiet start.** After you press Open, the first customer arrives only after **8 seconds** (now 1). You can start dishes on the burners for the spare shelf and get ahead. There's no prep menu: just a few seconds of head start.

## 6. The dialogue system

- **`game/data/dialogue.json`:** every line has a speaker, text, a trigger (`hub_greeting`, `market_good`, `market_bad`, `market_walkouts`, `buy_<line>`, `first_area_<area>`, `scene_<id>`, `ivette_desk`, `request_done`...), and conditions:
  - day range
  - milestone reached (`reached_fen`, `reached_waystone`, ...)
  - flag set or not set
  - moon phase
  - `once`
  - weight
- **Speakers:** a portrait and name per speaker: Brannoch, Ivette (new crop from your sheet), Pim, and the forager (Almanac voice).
- **Scenes:** a scene is an ordered list of lines plus flags to set at the end.
- **Migration:** Brannoch's current hard-coded lines (greetings, cart, verdicts) move into the file with no change in behaviour. G-2's probe guards this.
- **Writing:** about 120 lines for G-3: Acts 1–3, Ivette's requests, the Almanac margin notes and pools. All in the approved voice: short, humour first, and the Supper Pact isn't named until Act 3.

## 7. Controls (new)

| Action | Keyboard | Gamepad |
|---|---|---|
| Observe (hold) | **V** | **LB + Y** (Y alone stays dim/brighten) |
| Almanac | **J** | **Back/View** |

## 8. Build parts, in order

1. **Dialogue system:** `dialogue.json`, the condition evaluator, speakers and portraits, and scenes; migrate Brannoch's lines. *Check:* G-2 probe still 16/16.
2. **Save state:** flags, milestones, the Almanac, notes found, requests and Ivette's trust, the moon day, tonight's conditions. Old saves load with defaults.
3. **Nightly conditions:** the roll, the gate display and HUD line, and the multipliers wired into ambient, sight, noise, oil, false-light rate and rice quality.
4. **Observe:** the hold-to-sketch verb, the ring, interrupts, and behaviour detection from creature states.
5. **The Almanac:** pages, completion, margin notes, the J screen and the quick-menu entry.
6. **Ivette:** the arrival scene, the desk station, the request panel, studies and errands, rewards, and research (the lens gate, the thorn-wire gift).
7. **Market slice:** taste tags, craving orders and the serve-choice, the condition effects at the stall, the 8 s quiet start, Ivette's weekly visit.
8. **Story:** Act 1 hints, the bell, Odile's notes in nooks, the Waystone camp and Brannoch's scene, the pool change after Act 3.
9. **Sim and tests:**
   - `economy_sim.py` gains conditions (forest and market), cravings, errand income and the lens gate. Pacing is reported, but not tuned, per D-057.
   - A **G-3 probe** of about 16 checks:
     - the dialogue conditions and `once` lines
     - the migrated lines match
     - conditions roll the same for the same seed
     - full moon raises rice quality
     - fog cuts sight
     - drizzle cuts noise
     - observe succeeds unseen, and is interrupted when spotted
     - an Almanac page completes
     - Ivette arrives after the Fen
     - a study completes and pays
     - the lens is locked, then unlocked by research
     - a note is found in a nook
     - the camp scene sets its flags
     - craving tags are right, a matching dish is accepted and a half-fit refused
     - drizzle changes customer count and cravings
     - the first customer waits for the quiet start
     - save and load round-trip
   - G-1 and G-2 probes stay green.
10. **Checkpoint:** screenshots (the desk, requests, the Almanac, the gate showing conditions, a fog night, a full-moon night, the camp, a market with craving orders), `G3_CHECKPOINT.md`, docs, commit, push, stop.

## 9. Not in G-3 (G-4 and later)

**G-4, the market bucket: the owner's direction (2026-12-13).**
- **A walkable stall, Dave the Diver style (the foundation of G-4; owner, after the G-3 build):** the stall becomes a small clearing. Customers walk in and take seats. You control the forager: take an order at a seat, walk to the stove, burner or shelf, cook there, then carry the dish out and serve it. The G-3 market *rules* (tastes, craving orders, conditions, the quiet start, Ivette's visits) carry over; only the menu-and-queue screen is replaced. Walking distance is the pressure, so this is also what makes **staff** meaningful.
- **Spirit customers with quirks, and Kinship:**
  - Pim tries to steal from the spare-dish shelf.
  - The Warden Who Visits eats slowly and takes up two seats.
  - Some spirits refuse certain ingredients.
  - **Not the Glasswader:** it's a creature, not a spirit who would come to the stall. Customers should be spirits and folk.
- **The simmer pot:** a third technique, stirring to a rhythm, with several bowls from one pot.
- **Staff:** when more customers make too many actions to handle alone, add **staff** (for example a helper who runs a burner or serves the shelf). Plan it with the simmer pot, or as the bucket right after it, so the pot never arrives without the help it will need.
- **Vessa:** her rival stall across the lane, weekly cook-offs, then dawnsilk and dawn foraging.

**Also later:**
- **Acts 4–5:** the Moon-hare, the Long Supper.
- **Other systems:** hunting and snares, new cooking techniques, stall decoration.
- **Real art and sound:** the art bucket.
- **Retuning oil and pacing for the bigger clearings:** waits for your playtest (D-057).

## 10. Decisions to approve

| ID | Proposal |
|---|---|
| **D-060** | **Observe** (hold V, still and unseen, 2.5 s) records the creature's *current behaviour* into the Almanac; 2–3 behaviours per creature |
| **D-061** | **Ivette's research desk** appears after you first reach the Fen or Thornwood: up to 3 requests (hand-written studies plus generated errands at about 1.3× stall value). **The Moon lens needs her "On false lights" study** before Brannoch sells it |
| **D-062** | **Story Acts 1–3** as in §4: Brannoch's hints, the bell on the first full moon, 8 Odile notes in side-trail nooks (one placed per night at most), the Waystone camp and Brannoch's scene |
| **D-063** | **Nightly conditions:** the 8-day moon cycle plus clear/fog/drizzle, effects as in §5, each capped at about ±35%, shown before you set out |
| **D-064** | **All dialogue lives in `dialogue.json`** with conditions and scenes; Brannoch's existing lines move there unchanged |
| **D-065** | **Craving orders:** dishes carry taste tags from ingredients + technique (grill removes glowing/bitter, adds smoky; steam keeps them, adds warm). From day 4, up to ~40% of customers order a craving; a full match pays +25%, a half-fit is refused |
| **D-066** | **Conditions reach the market:** one roll per day covers that evening's market and the next night; drizzle/fog/full/new moon change customer count, patience and cravings (±35% cap) |
| **D-067** | **A quiet start:** the first customer arrives 8 s after opening, so you can start dishes for the shelf. No prep menu (owner) |

**Two questions you can answer with the approval (my recommendation first):**
1. **The lens gate:** *recommended:* yes, the lens needs Ivette's study. Or keep it on sale from the start?
2. **Odile's notes:** *recommended:* one placed per night, so they spread across many nights. Or all placed at once, for players who explore hard?
