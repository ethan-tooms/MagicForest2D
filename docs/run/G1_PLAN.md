# G-1: A playable night (gameplay prototype with placeholder art). Plan, for approval

**Status:** **APPROVED 2026-12-11** (owner), building. R-3 run system built (commit bc268ac). Owner change: creatures may attack; **a hit costs oil** instead of health (D-045).

## Why this bucket (the critic's view)

The forest slice is a well-made **tech demo**: walking, the lantern, gathering one ingredient, one creature that runs away. It isn't a game yet.
- There's nothing to lose, no decision under pressure, and no reason to do one more night.
- The roadmap's Phase 1 exit test is "the owner finds a 5-minute forest run fun", and nothing built so far can pass it.
- Award-level games prove the fun first, with plain shapes, and add the art on top.

While you produce the designs (docs/art/ASSET_PROMPTS.md), this bucket builds a **complete night run that can be won, lost and replayed**, using placeholder art. The goal is to find out, cheaply, whether the core is fun.

**The one idea this bucket bets on:** *light is the forest's language, and you are the loudest thing in it.*
- Every mechanic is a decision about the lantern.
- Bright keeps the Gloamjaw back but drinks oil, draws the moths and makes grazers see you from further away.
- Dim saves oil and hides you, but the dark belongs to the Gloamjaw.

**The signature mechanic: false lights.** In this game, warm amber means "you can pick this up" (D-039). The Gloamjaw's lures imitate that glow, so some of the "ingredients" you see in the dark are bait. Players learn to read the tells:
- the false light doesn't sway in the wind
- the moths avoid it
- it sits where nothing grows
- it moves away when your lantern turns toward it

That is a moment players tell their friends about, and no forager game I know has it.

## What gets built

### 1. The run (B10 R-3, already approved)
- **RunState** (autoload): the seed, the chain of clearings, the current clearing, the basket, the lantern and oil, and the night clock.
- **RunGenerator** builds the B10 chain from the seed:
  - Hollow start → Glowcap clearing → fork (Mirror Fen ×2 or Thornwood ×2) → Waystone camp → Moonroot Deep
  - per night, it rolls ingredient spots, which creatures are present and where they start, and small dressing swaps
- **Exits:** previews when you're near an exit (glow and icon). Walking through fades the screen to dark, and you arrive at the matching entrance of the next clearing in under 1 second.
- **Cards:** an area-name card, the camp choice (go home or push deeper), and a haul summary at the end.
- **Greybox clearings (placeholder art):** each clearing is a layout file containing:
  - the walkable polygon and blockers
  - water zones and hiding foliage
  - exits, spawn spots, the creature's home and the area colour

  A new greybox builder draws them with simple painted shapes in each area's palette. It uses the same lighting shader and lantern as the slice, so lighting decisions carry over to the real art.
  - The existing slice clearing stays as the Glowcap clearing, with its real art.
- **Debug:**
  - `--run-seed=<n>`
  - `--clearing=<id>`
  - F-keys to jump between clearings
  - the run graph drawn in F9

### 2. Lantern and night clock (was B5)
- **Three lantern states: bright, dim and shuttered.**
  - **Oil** drains fastest when bright, slowly when dim, and not at all when shuttered. It's the run's timer.
- **Running out of oil** makes the lantern gutter and die.
  - In the dark, the Gloamjaw hunts freely, so you must reach a camp or an exit fast.
  - **Oil refills:** Tallow nodes (rare pickups) and the Waystone.
- **Dawn:** the night clock shows moonset. At dawn the Overwood folds, and you're swept home with a "rushed" penalty: the freshest third of the haul is bruised and drops in quality.

### 3. Being noticed (was B8): one detection model for every creature
- **The forager makes three kinds of signal:**
  - **Light:** the lantern's radius, by state.
  - **Noise:** running, harvesting and stepping in water.
  - **Silhouette:** standing in the open versus hidden in foliage.
- **Each creature senses its own channel or channels.** It fills an awareness meter, shown as a small `?` that turns into `!` over its head, and acts on it.

### 4. The four area creatures, now with consequences (replaces D-043's "reactions only")

| Creature | Senses | What it does | Cost to you | Counterplay |
|---|---|---|---|---|
| **Lampwick moths** (Hollow) | Light | Swarm a bright lantern | Oil drains 2× while swarmed | Dim the lantern to scatter them, or throw a lure |
| **Brambleback** (Thornwood) | Sight cone, longer when bright | Notices you, stamps, then charges | A hit costs oil and knocks out 1–2 ingredients, which scatter and can be picked up again | Stay dim, go round behind it, hide in thickets |
| **Glasswader** (Mirror Fen) | Your reflection: only when you stand in water within range | Shrieks and stalks off | The shriek alerts every creature in the clearing | Take the dry routes, cross water only when it's looking away |
| **Gloamjaw** (Deep, and in dark corners of other areas late in the night) | Darkness | Hangs false lights. Creeps closer when you're dim, recoils from bright light | **Caught:** you lose a third of the basket and are thrown out to the next clearing | Read the false lights; bright lantern when it's close (costs oil); never let the oil run out |

### 5. Player tools (was B9)
- **Sneak:** hold to walk slowly and silently.
- **Hide:** step into tall foliage. You're invisible to sight and reflection while you stay still.
- **Lure:** throw a small light (a few per night). Moths and the Glasswader go to it, and the Gloamjaw's attention follows it.

### 6. Gathering and the haul
- **Four ingredients**, one per area: glowcap (exists), fen-pearl rice, thornberry and moonroot sap.
  - Each has a different harvest action: quick pluck, careful hold, or timed snip. Doing it well raises the quality.
- **Basket:** holds 12 items. Quality goes down if the creature that gathers it was startled.
- **Haul summary:** what you brought home, its quality, and what you lost and why. This is the hook for "one more night".

### 7. Placeholder art rules
- **Creatures:** simple shapes with eye glints, plus a readable state colour (calm, curious, alarmed).
- **Plants and props:** flat painted shapes in the area's palette.
- **Every placeholder has one file it is drawn from**, so swapping in the real art later is one change per asset.
- **The forager, the slice clearing and the lighting stay as they are.**
- **Paintkit plant kits wait for your generated designs:** B10 R-1's art and R-4…R-7. The clearing exporter (B10 R-2) waits too.

## Testing (lean)
- **Autopilot:** one run through each branch, from start to home.
- **One probe per mechanic, run once each:** oil drain, moth swarm, Brambleback charge, Glasswader reflection, Gloamjaw false light and catch, hiding, lure.
- **Performance:** one check per clearing type.

## The stop
**One stop at the end, a playtest:**
- **What you get:** a build you can run, with a 5-minute recorded run and a list of the tuning numbers.
- **The test:** is a night fun? Do you want another one?
- After that, I tune from your notes.

## Decisions proposed with this plan
- **D-044 False lights:** the Gloamjaw's lures imitate the amber "pick me up" glow, with learnable tells. Its design direction is the antler-lantern root mimic (silhouette 7, ASSET_PROMPTS prompt 7).
- **D-045 Consequences, never death:**
  - caught = lose a third of the basket and get ejected
  - hit = drop items
  - dawn = a rushed penalty
  - no oil = the dark (the Gloamjaw)
- **D-046 Prototype first:** gameplay is built with placeholder art and tuned before the area art goes into production.
- **D-043 is superseded:** creature consequences arrive in this bucket.

## Size and risks
- **Size:** about the size of FS-5 to FS-7 together.
- **Main risk: the false lights may be too hard to read.** Mitigations: an Almanac hint after the first catch, and gentle tells on the first night.
- **Second risk: the Gloamjaw catch may feel unfair.** Mitigation: it always gives a short warning (a breath sound and a lure going still) before it strikes.
