# G-4 parts 7–8 checkpoint: Kinship and staff (2026-12-14)

**Scope:** G-4 plan §4, §6, §8, §9 parts 7–8, and decisions D-075 and D-076.
- **Next:** Vessa (D-077).
- **Not touched:**
  - character art, animation systems and visual prototypes
  - the rig branch `claude/g4-rig-pipeline-dfe147`
  - Codex's uncommitted files: `AGENTS.md`, `CLAUDE.md`, the ART1/ART2A checkpoints and the roadmap edit

## Player-facing outcome

**Kinship.** Feeding a regular well fills hearts. Each heart unlocks something once, and it stays unlocked:

| Hearts | Unlock |
|---|---|
| 1 | Their Almanac page (a **Regulars** tab) |
| 2 | They visit more often |
| 3 | They can be hired as a server |
| 4 | A story told after closing |
| 5 | A gift: Pim's song flag, 3 tallow, 4 warden moss |

- Lines and stories play at home in the say box, not as toasts.
- A walk-out takes some of a heart back. Regaining it never repeats a line or a reward.

**Staff.**
- **The board:** Help Wanted appears in the yard once Ivette has arrived **and** you own 6 seats **or** the pot.
- **Candidates:** three folk a week (cook or server), the same list every time you open the board that week. Any spirit that has ever reached 3 hearts is also listed, as a server only.
- **Hiring:** up to 2 at once. Anyone you let go doesn't reapply.
- **Wages:** paid only on nights the stall opens.
- **Growth:** Skill rises 0.03 per evening worked, up to 0.9.
- **Servers:** take orders, carry dishes from the pass and serve. With a craving, their Skill decides whether they pick a dish that fits.
- **Cooks:** light burners only for tickets and hit the windows on a Skill roll. They also stir the pot, start a pot for waiting orders and ladle bowls onto the pass.

## Acceptance checks

**G-4 probe:** `--g4-probe`, isolated save `user://probe_g4_save.json`. **19/19 passed.**

| Check | Result |
|---|---|
| First heart unlocks, line queued, Regulars tab appears | PASS |
| Losing and regaining a heart repeats nothing | PASS |
| Heart cap 5; gift once (tallow 0→3, unchanged after dropping and regaining) | PASS |
| Lore story queued at 4 hearts | PASS |
| A G-3-era save (no kinship/staff fields) loads; board closed | PASS |
| Board gate: Act 2 alone closed, + 6 seats open, + pot open, station in yard | PASS |
| 3 folk candidates, stable within a week, wages 8–20; 3-heart Pim listed as server | PASS |
| Hire limit 2, firing removes them, a fired candidate isn't relisted | PASS |
| A hired spirit doesn't also turn up as a customer | PASS |
| Staff-only evening (player idle): server took 8 orders and served 8 | PASS |
| Cook cooked 8 (5 dumplings, 3 porridge) | PASS |
| **Ingredient ledger:** every ingredient that left the pantry went into exactly one dish | PASS |
| Evening closes; paid once per customer (8 served, 8 payments, 0 walk-outs) | PASS |
| Wages: coins = start + takings + tips + unsold − wages (500 → 668, wages 28) | PASS |
| Cook's skill grew 0.70 → 0.73, nights worked 1 | PASS |
| Player (bot) and a server together: closes, ledger balances, no double service | PASS |
| Save and reload keep kinship and staff | PASS |
| Day rollover: day advances, staff kept, next week's board differs | PASS |

**Regression:** `tools/run_probes.ps1`, seed 7, headless, isolated saves.
- G-1: 11/11
- G-2: all passed. The runner reports 16, against 15 checks in the last count. I didn't re-count the lines.
- G-3: 22/22. The runner shows 23 because it also counts G-3's summary line.

## Same stocked evening: solo against helpers

**Setup:** `--g4-compare`, the bot playing.
- Day 12, reputation 0.7, 8 seats, 1 burner.
- Four dishes on the menu, 12 of each ingredient.
- Helpers are average folk: Speed, Skill and Charm 0.5, wage 14.

| Setup | Served | Walk-outs | Cravings met | Takings + tips | Wages | **Net** | Player walked |
|---|---|---|---|---|---|---|---|
| Solo | 10 | 0 | 3/3 | 253 | 0 | **253** | 15,060 px |
| + server | 10 | 0 | 5/7 | 344 | 14 | **330** | 7,625 px |
| + cook | 14 | 0 | 6/6 | 414 | 14 | **400** | 20,758 px |
| + both | 14 | 0 | 3/6 | 545 | 28 | **517** | 2,880 px |

**What it shows:**
- **More customers fed:** a cook raises how many get served (10 → 14). Solo, the stove is the bottleneck and the queue is sent home at last orders.
- **Fewer trips:** a server halves the walking; both helpers cut it by 80%.
- **Worse craving choices:** helpers' Skill (0.5) costs met cravings. With both hired, only 3 of 6 were met.
- **Caveat:** these runs aren't frame-exact. Customer arrival uses the global RNG and the frame time, so individual counts can move by a customer or two between runs. The "player actions" counter also counts the bot's idle stove checks, so I've left it out.

**The decision the player still owns:**
- what's on the menu
- taking craving orders yourself (a 0.5-Skill server misses about half of them)
- which station you cover

**Balance concerns (reported, not retuned, D-057):**
- **Wages are trivial.** A 14-coin helper adds 77–147 net in this setup. Hiring is a no-brainer, not a trade-off.
- **The pantry soon runs dry.** With both helpers, ingredients run out before the evening does. The forest half becomes the limit, which may be the right pressure.
- **Charm** raises tips by up to 50%, which stacks with spirits' double tips.

## Critic's verdict

**Observed:**
- **The ledger holds.** With a cook, a server and the bot all working, no ingredient was spent twice and no customer paid twice. The mechanics are sound.
- **A server and a fast player compete.** In the bot-plus-server run the server served only 1 of 8; the bot got there first. A real player is slower, so the server should matter more. That needs the owner's playtest.
- **Hiring is a stat line.** "Wenna, server (slow but sure) · speed 6 skill 6 charm 2 · 14 coins a night" is a spreadsheet, not a person. It's the flattest part of this checkpoint.
- **Kinship stories are text.** Lines from the narrator have no portrait, so the Toads' and the Warden's stories are plain text boxes.

**Hypotheses** (to test, not yet seen):
- The best moment should be a regular you've fed for weeks walking in as your server. It only lands if they look and act like themselves at the stall: Pim darting, the Warden lumbering, with nobody walking out near it. Right now they're still poses sliding around.
- With both helpers, the player's evening may thin out to stove windows and menu swaps. Watch for boredom in the owner's playtest.

**Smallest changes worth testing:**
1. Give each candidate one spoken line and one visible habit at the stall. Keep the stats, but lead with the person.
2. Make wages scale with how busy the stall is (or add a slow night with costs), so hiring is a decision. Try this only after the owner has played with a server.
3. A 5-second tell before Pim's theft (see `G4_GAMEPLAY_EVENTS.md`).

**Preserve:** the claim rules, the reserve-on-order ledger, one-time unlocks, and wages paid only on open nights.

**Cut or defer:**
- The "refusal goes to the pass" check from the plan. Regulars never order what they won't eat, so a refusal can't happen yet; it needs a design call. A server who misreads a craving is the nearest thing.
- Choosing which station a cook works. For now a cook takes the stove and tends the pot when it's due.

## Remaining risks

- Staff movement ignores tables (straight lines, like customers). It reads wrong once art is in, and needs simple pathing before Codex animates walks.
- Performance with 8 customers and 2 helpers wasn't measured on the Intel UHD target. Headless runs only.
- No rendered capture of staff working: placeholders only, and art is Codex's call.

## Files

- **New:**
  - `game/scripts/meta/staff.gd`
  - `game/scripts/meta/market_staff.gd`
  - `game/scripts/meta/help_panel.gd`
  - `game/scripts/meta/g4_probe.gd`
  - `docs/run/G4_GAMEPLAY_EVENTS.md`
  - this file
- **Changed:**
  - `game/scripts/meta/market.gd` (shared `place_order`, cook automation, claims, wages, ledger counters)
  - `game/scripts/meta/progress.gd` (one-time heart rewards, staff, pending lines, save fields)
  - `game/scripts/meta/almanac_panel.gd` (Regulars tab)
  - `game/scripts/meta/hub_layout.gd` (Help Wanted station)
  - `game/scripts/run/run_main.gd` (help panel, lines at home, `--g4-probe` and `--g4-compare`)
  - `game/data/economy.json` (`staff` block)
  - `game/data/dialogue.json` (board, hiring and Kinship story lines)
