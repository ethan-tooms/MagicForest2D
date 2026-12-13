# G-3 checkpoint: observe, the Almanac, Ivette, the story, nightly conditions, the market slice (placeholder art)

**Status:** built 2026-12-13. Waiting for the owner's playtest.

## How to play

```
godot --path game -- --run
```

Saves as before (`user://save.json`). F8 in the yard resets the save (debug). Old saves load with the new state set to defaults.

| Where | New keys |
|---|---|
| Forest | **V (hold): sketch** the nearest creature · **J: the Almanac** (pauses the night) |
| Yard | **J: the Almanac** · Tab menu now has an Almanac entry and shows tonight's conditions |
| Market | **W/S:** choose which dish to cook for a craving (or for the shelf before anyone arrives) · E with nobody waiting cooks for the shelf |
| Gamepad | RB sketch · Back/View the Almanac |

## What's in

**Nightly conditions (D-063, D-066).** An 8-day moon cycle (day 1 is a waxing crescent; the **first full moon is day 4**, changed from the plan's day 5 so night 1 isn't the darkest) plus clear (55%) / fog (25%) / drizzle (20%). Days 1–2 are always clear. Shown in the yard HUD, the day card, the quick menu, the night HUD and the market menu.

| | Forest | Market |
|---|---|---|
| Full moon | ambient +35%, creatures see 20% further, rice +0.15 quality | customers +20%, more owls, Pim more likely |
| New moon | ambient −35%, creatures see less, **3 false lights**, the Gloamjaw comes out late more often | customers −15%, glowing cravings ×2 |
| Fog | your light reaches 20% less, creatures see 35% less, thicker fog | customers −30%, patience +25% |
| Drizzle | footsteps 40% quieter, oil +10%, Glasswaders see further in the water | customers −20%, warm cravings ×2, warm tips +15% |

**Observe (D-060).** Hold V, stand still, within about 460 px of a creature. A ring fills over 2.5 s. Moving, gathering, or the creature fully noticing you ruins it. You get the **most interesting behaviour** it showed during the sketch: a Brambleback that starts stamping mid-sketch counts as a stamp. Three sketches fill a behaviour (11 behaviours across 4 creatures). A full behaviour gets a margin note in the forager's voice.

**The Almanac.** The owner's book art, with four tabs:
- **Creatures:** each behaviour's pose, cut from the owner's creature sheets. The pose is a faint shadow until you've sketched it.
- **Ingredients:** the generated icons, tastes, and a margin note.
- **Places:** pages fill on your first visit.
- **Odile's notes.**

**Ivette (D-061).**
- **Her arrival:** the morning after you first reach Mirror Fen or Thornwood, Ivette arrives (a short scene) and her **desk** appears in the yard.
- **Her desk:** three requests at a time.
  - Studies, from `game/data/research.json` (sketch a behaviour, bring good ingredients, a material, visit a place, find a note): coins, trust and research.
  - Errands: deliver N of an ingredient at a set quality, for about 1.3× its dish value.
  - You can turn any request down; a new one comes the next day.
- **The lens gate:** the Moon lens needs her **false-lights** research first. Brannoch says so at the cart.
- **Research:** `false_lights` unlocks the lens; `warm_thorns` gives 3 thorn wire.

**Story, Acts 1–3 (D-062).**
- **Brannoch's hints:** conditional lines, all in `game/data/dialogue.json`.
- **The bell:** rings on the first full moon at the gate.
- **Odile's notes:**
  - At most **one** unfound note is out per night, at the end of a side trail. Found notes go into the Almanac.
  - The notes start once you've met Ivette.
  - Deep notes come after Act 3 and reaching the Deep.
- **The camp:** a cold stove and bedroll beside the Waystone. Reading it holds the night still. Brannoch's scene follows the next morning (Act 3), and his line pool changes after it.

**Dialogue as data.**
- `game/data/dialogue.json` holds the speakers, about 50 conditional lines, the scenes, margins and notes.
- Lines are picked by conditions: day, flags, moon, weather, trust, chance and once-only.
- Portraits show in the speech box.

**Market slice (D-065–D-067).**
- **Tastes:** every dish has tastes, worked out from its ingredients and technique. Grilling burns off glow and bitterness and adds smoke; steaming adds warmth. They show on the menu screen.
- **Craving orders, from day 4** (10% of customers more each day, up to 40%):
  - A craving customer asks for a taste ("something warm", "nothing bitter", "something sweet and tart"), not a dish.
  - You choose the dish with W/S. It must fit fully. A full fit pays +25%; a half-fit is refused and goes on the shelf.
  - Ingredients are taken when you start cooking, not when they arrive.
- **Quiet start:** 8 seconds before the first customer. Cook a menu dish for the shelf; the next order that fits takes it.
- **Ivette** visits the stall once a week (days 7, 14…), always with a craving.
- Conditions change customers, patience, owls, Pim and warm tips. Brannoch gives a one-line weather hint on the menu screen.

## Checks

Run them yourself (headless; add `-Windowed` to watch them play):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\run_probes.ps1
```

~~Known issue: in a window, the G-3 probe sometimes ends without printing.~~ **Resolved 2026-12-13:** not a crash. The capture windows sat off-screen, so the owner saw an empty window and closed it, which quits the game cleanly with no message. Esc-quit and window-close now print a line, and on-screen runs take focus so they can be watched.

- **G-3 probe: 22/22.** Moon and weather mix; fog; drizzle and new moon; full moon; a sketch; moving ruins a sketch; the sketch cap; the Almanac pausing; milestones; the camp; a note; Act 3; the desk station; restock; an errand; the lens gate; the desk panel; dialogue; tastes; the quiet start; cravings served and Ivette's visit; the save round trip.
- **G-2 probe: 16/16.** **G-1 probe: 11/11** on seeds 7, 11 and 23.
  - The G-1 moths check now places the forager next to the moths instead of walking a straight line. Moth homes are random, and the straight walk sometimes hit the clearing wall. This is a test fix, not a game change.

**Sim** (`python tools/sim/economy_sim.py --g3`; reported, not tuned, per D-057):

| | G-2 | with G-3 |
|---|---|---|
| Reach Fen/Thornwood | night 7 | 7 |
| Reach the Waystone | 15 | 14 |
| Reach the Deep | 28 | 26 |
| Whole kit bought | 89 | 82 |
| Every recipe mastered | 138 | 127 |

Cravings and errands make you a little richer (about 8%). Fog and drizzle nights cost some of that back. The lens gate never binds in the sim: the false-light study arrives around night 33, long before you'd buy the lens.

## Screenshots

`docs/run/g3/shots/`:
- `yard_conditions`, `ivette_desk`, `almanac_creature`, `almanac_note`
- `night_fog`, `night_full_moon`, `sketching`, `odile_camp`, `odile_camp_scene`
- `market_menu_conditions`, `market_cravings`

## Critic's notes (what's still weak)

- **The market is still a menu and a queue.** The owner has set the direction: G-4 rebuilds it as a walkable stall, Dave the Diver style (G3_PLAN §9).
- **The market is still boxes.** Cravings add a real decision, but you can't see who wants what at a glance without reading. It needs the stall art and customer art (G-4 prompts 46–48) before it's judged.
- **Sketching has no art of its own yet.** It's a ring over your head and a toast, and the sketch pose only shows up in the Almanac. A page-flip or pencil sound and a small paper card would sell it.
- **The camp and the notes are placeholder shapes.** Prompts 35–36 have their designs.
- **Conditions are numbers, not looks** (except fog density and ambient). Drizzle needs rain, and a full moon needs a visible moon.
- **Ivette's studies come in a fixed order.** After the first few it can feel like a list. More variety comes with more creatures and areas.
