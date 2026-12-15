# G-4 handoff · Vessa and the critic studies (queue items 1–14)

2026-12-15 · Claude. Follows [the queue](G4_CLAUDE_QUEUE.md), [G-4 plan](G4_PLAN.md) §7 and D-077. **Simulated** means a bot or a model. **Human** means an owner playtest. Nothing in this pass changed balance numbers, art, run_main, the clearing, shaders or the rig.

## Commands

All of these run from `game/` with `G = ...\Godot_v4.7.2-stable_win64_console.exe`. Each probe uses its own save (`user://probe_g4_save.json`, `user://fixture_<name>.json`) and never touches the owner's.

| What | Command | Result (2026-12-15) |
|---|---|---|
| G-1 to G-3 | `powershell -NoProfile -ExecutionPolicy Bypass -File ..\tools\run_probes.ps1` | G-1 11 passed · G-2 16 passed · G-3 23 passed (22 checks + its summary line), 0 failed |
| G-4 staff and Kinship | `G --headless --path . -- --run --g4-probe` | G4 19/19 passed |
| Vessa (items 1–10) | `G --headless --path . -- --run --g4-probe --g4-vessa` | G4 27/27 passed |
| Pim theft trace (13) | `G --headless --path . -- --run --g4-probe --g4-pim` | G4 3/3 passed |
| Idle study (11) | `G --headless --fixed-fps 60 --path . -- --run --g4-probe --g4-idle` | report only |
| P-3 summary (12) | `G --path . --position -10000,-10000 --resolution 1600x900 -- --run --g4-probe --g4-p3` | report only + capture |
| Rival economy (14) | `python tools/sim/vessa_sim.py` (repo root) | report only |
| Open a fixture | `G --path . -- --run --fixture=<name>` | builds `user://fixture_<name>.json` and plays from it |

The fixtures are `vessa_before` (day 16, the night before she's eligible), `vessa_arrival` (day 17), `vessa_contest` (day 24, first cook-off), `vessa_third` (two wins already, the respect scene is next), `after_contest` (the evening after a cook-off, with Pim, the pot and a cook), and `staff_night`. A fixture launch refuses to save anywhere except its own file.

## Vessa: what was built (items 1–10)

- **Calendar anchor.** Ivette's day is stored at the moment `met_ivette` is first set. An older Act 2 save without it anchors at day − 7, so she arrives the next evening. Vessa is eligible on anchor + 7 and arrives at the next stall opening. Her lane introduction plays once at the market before the menu. A reload never replays it.
- **Her stall and share of walk-ins.**
  - The share is `clamp(0.125 + 0.5 × (her rep − yours), 0, 0.25)`.
  - Each ordinary walk-in (villager or owl) rolls on a seeded traffic stream, `hash(world, day)`, and one draw per arrival makes the whole evening's arrivals reproducible.
  - A diverted walker goes to her stall and is counted in `diverted`, never in walk-outs.
  - Spirits, Ivette and other scripted visits are never diverted.
  - Seeded check: 245/2000 at equal rep (want 12.5%), 493/2000 at the top (want 25%), 0/2000 at the bottom.
- **Her reputation.**
  - It starts at 0.30 and grows 0.04 per full week since she arrived, at most 0.9. It's computed lazily from the day and stored as weeks applied, so any number of loads gives the same value.
  - A win knocks it back 0.10, once per contest.
  - *These numbers are provisional*, chosen so she starts behind a mid-game player and catches up over about 4 weeks if never beaten. The economy study below shows that isn't happening.
- **The cook-off.**
  - It replaces the evening every 7 days from her arrival.
  - A delayed week stays due; it isn't skipped.
  - There are no ordinary customers, staff, wages or diversion that night, and exactly one day rollover.
  - Three judges sit at seats 0–2: a villager, a spirit regular (Pim, a Tallowtoad or the Warden, whichever you've met), and Brannoch.
  - Each judge has one craving drawn from what you can make right now. Cooking, the pass, the tray and the pot all use the normal rules.
- **The clock.**
  - 90 s, with a warning at 20 s left. It runs on game time, so pausing stops it.
  - The contest finishes early when all three judges are scored.
  - A delivery in the final frame counts. A plate still in your hands at the bell scores 0.
  - The result resolves exactly once: calling it again does nothing, and so does reloading.
- **Scoring.**
  - Each judge scores `10 × (0.45 × fit + 0.4 × quality + 0.15 × speed)`.
    - Fit is 1.0 if the dish answers the craving, 0.3 if not.
    - Speed is `1 − t/90`.
  - A missing plate scores 0.
  - Vessa's three bowls are shown before you open. Each is 5.6 + 0.3 per week ± 0.5, capped at 8.4, and seeded by world and contest index, so they're the same after a reload.
  - **Tie policy (provisional):** a tie goes to Vessa. You must beat her.
- **Results.**
  - A win gives 60 + 10 per week in coins, +0.05 reputation, +1 trust and her concession line.
  - A loss costs nothing: one barb.
  - Her respect scene plays once, on your third win, whether or not the wins were in a row. A fourth win never repeats it.
  - Older saves get an empty Vessa record by default.

**Dialogue (placeholder voice, no portrait):** the arrival scene, three barbs, three concessions, the cook-off start line and the respect scene. All are in `dialogue.json` under `vessa_*`.

## Signals and timing for Codex

`Market.contest_event(name, data)` and `Market.service_event(name, data)`. None of them waits on an animation.

| Event | When | Data |
|---|---|---|
| `contest_start` | the player presses Open on cook-off night | `duration` 90, `targets` [3 floats] |
| `contest_warning` | once, at 20 s left | `left` |
| `contest_judge_served` | a plate is set in front of a judge | `judge`, `score`, `fit`, `t` |
| `contest_finish` | the clock runs out or all three are scored; once | `mine`, `hers`, `won`, `rows`, `coins`, `lines` |
| `walkin_diverted` | an ordinary walk-in turns toward Vessa's stall at the gate | `share` |
| `arrival` | any customer spawns | `type`, `craving`, `recipe` |
| `pass_dish_added` | a dish lands on the pass (cooked, pot, or put back from hands) | `recipe` |
| `pass_pickup` | the player picks up from the pass | `dishes` [[recipe, age]] |
| `pim_steal` | Pim takes a glowing dish | `recipe`, `age` |

**The Pim timeline (item 13, simulated):**
- With no intervention: the dish is added at 0.00 s and stolen at 8.00 s (`pim_steal`).
- With a pickup at 6.01 s: no theft.
- Without Pim: the dish waits on the pass indefinitely.

Interrupt conditions: picking the dish up, Pim leaving, or the stall closing. There's still no warning cue before 8 s. A glance toward the pass from Pim at about 5 s is the visual Codex could hang on the `age` field.

## Item 11 · the passive two-helper night (simulated)

The same evening run four ways, with the same 11 arrivals in the same order (verified identical), the same stock and 6 seats, at fixed 60 FPS. The bot plays the player. Meaningful = a craving order, a burner window, a menu swap or a stir; routine = taking a plain order, carrying, picking up.

| Setup | Plates | Walk-outs | Net (after wages) | Player actions | Meaningful | Longest idle | Longest without a decision | Last decision |
|---|---|---|---|---|---|---|---|---|
| Solo | 11 | 0 | 321 | 36 | 17 | 17 s | 24 s | 199 of 210 s |
| Cook | 11 | 0 | 311 (−14) | 38 | 8 | 17 s | 63 s | 198 s |
| Server | 11 | 0 | 337 (−14) | 25 | 14 | 21 s | 24 s | 197 s |
| Both | 11 | 0 | 344 (−28) | **5** | **5** | **93 s** | **93 s** | 197 s |

**Where the last interesting decision disappears:**
- With a cook, the burner windows go to the cook: your 14 windows drop to 5.
- With a server, every order is taken for you, including the craving orders, which are the only dish-choice decisions.
- With both, you have no orders at all and only 5 burner windows. Most of a 3½-minute evening is a 93 s stretch with nothing to do.

This matches the owner's P-7 note ("I'm just watching"). On a 6-seat evening, neither helper adds plates; they only redistribute work. The net gain is small: +16 to +23 after wages here, against +77 to +147 in the earlier, busier comparison.

**Two small fixes to test (proposals only, not built):**
1. **Cravings come to you.** A server takes only plain orders and walks a craving customer's ticket to you for the choice.
   - Keeps the most interesting decision with the player. It's also cheap: the server already skips claimed seats.
   - Tradeoff: on a busy night that's one more trip back to the counter, so the server saves less.
2. **The cook only runs a burner you've already timed once.** The cook copies your last window for that recipe, and a new dish needs you at the stove first.
   - Keeps the skill test with you.
   - Tradeoff: a new menu dish is slower to hand off, and players who dislike the timing game keep it.

Either one alone would break the 93 s gap. I'd test 1 first: it matches the owner's earlier pick (routine to helpers, skilled moments to you).

## Item 12 · P-3, the night summary runs off screen (reproduced)

Fixture: the `--g4-p3` probe builds a dawn sweep with 14 route stops (including backtracking), 7 ingredient types, 3 materials, 4 loss lines and 6% oil.

- At 1600×900 and 1920×1080 (the canvas is 1920×1080 either way; it stretches), the panel spans x 660 to 3875 and y 260 to 1164.
  - **The right edge is over by about 1,950 px. The bottom is over by 84 px.**
- The cause is a single Label with no wrapping and no maximum width. The widest line is the route (257 characters). It's placed at a fixed position (660, 260).
- **Continue** is the Enter key. Its prompt line is the last line, so it's below the screen; the key still works, but a player can't see the instruction.
- The text fields, in order:
  - the header ("Swept home at dawn" / "Home before dawn");
  - one line per ingredient (name, count, quality %);
  - one line per material ("for Brannoch's cart");
  - Oil left;
  - "What the night cost you" with one line per loss;
  - Route, the joined clearing titles;
  - the Enter prompt.
- Two ingredient names show raw ids (`moth_dust`, `whisper_plum`, `burrowbell`) because the summary's `NAMES` map lacks them.
- Captures: `docs/run/g4/p3_summary_1600x900.png` and `p3_summary_1920x1055.png`.

The fix is Codex's (`run_main._show_summary`); nothing visual was changed here.

## Item 14 · rival economy over 17 weeks (simulated)

`tools/sim/vessa_sim.py` reports 20 seeds × 120 nights, medians, on the G-3 economy model with one cook hired when the board opens.

| Scenario | Earned by night 30 / 60 / 120 | Customers diverted (120 nights) | Her share, last 3 weeks | First hire | Her rep at the end |
|---|---|---|---|---|---|
| No diversion | 1861 / 5916 / 18991 | 0 | 0% | night 38 | 0.18 |
| Diversion, 90% wins (bot-like) | 1958 / 6370 / 20440 | 0 | 0% | 38 | 0.00 |
| Diversion, 50% wins | 1861 / 5916 / 18991 | 0 | 0% | 38 | 0.18 |
| Diversion, 10% wins | 1824 / 5622 / 18000 | 0 | 0% | 38 | 0.76 |
| Diversion, never wins | 1836 / 5586 / 17880 | 9 | 3% | 38 | 0.88 |

- **Solvency:** solvent in every scenario. The 15–20 nights per 20 seeds with negative takings are nights where the wage exceeds a poor evening; none run away.
- **Time to first hire:** night 38 in all scenarios. Diversion never delays it.
- **One win's effect on next week's traffic:** about +0.1 customers over six nights. That's effectively nothing.
- **There's no runaway disadvantage. The opposite problem shows instead: the rival has no teeth.**
  - A careful player's reputation reaches the top quickly. Her share depends on *her rep minus yours*, so it sits at the 0% clamp almost all game.
  - Even a player who never wins loses only 9 customers in 17 weeks.
  - The cook-off prize (60–220 coins) is the only thing that differs between scenarios.

**Balance recommendation (not applied):** decide what Vessa is for.
- If she's meant as pressure, anchor her share to her own reputation, for example `share = 0.25 × her rep`, and let your wins push it down. Then losing streaks cost about 2–3 customers a night and wins visibly win them back.
- If she's meant as a friendly rival, keep the current rule but say so, and let the cook-offs carry her.

Both need an owner call. The bot also wins its first contest 27.7 to 16.3 (all three judges served by 31 s of 90), so her targets are probably soft for a competent player. Human playtests should set that, not the bot.

## Judge draws (item 6, simulated, 300 draws each)

| Stock (each ingredient) | Can't satisfy all three at once | A craving nothing fits | Two judges repeat a craving |
|---|---|---|---|
| 6 | 0 | 0 | 114 (38%) |
| 2 | 116 (39%) | 0 | 114 |
| 1 | 300 (100%) | 0 | 126 |

- No single craving is ever impossible, because cravings come from what you can make.
- A thin pantry often makes the full set impossible, because two judges compete for the same ingredients.
- 38% of draws repeat a craving between two judges.

**Reported, not changed:**
- Proposal: draw three *different* cravings.
- Owner call: whether a low-stock contest night should be winnable at all. Arguably bringing a full basket is the preparation the contest should reward.

## Unresolved design choices for the owner

1. Vessa's purpose: pressure or friendly rival (item 14).
2. The tie policy: currently she wins ties.
3. Distinct judge cravings, and whether low stock should be able to lose by default.
4. The P-7 fix to test first: cravings to the player, or cook copies your timing.
5. Pressing Escape mid-contest closes the stall without a result; the panel says the cook-off is still on for your next evening. Should it forfeit instead?

## Owner playtest route (about 15 minutes)

1. `G --path . -- --run --fixture=vessa_arrival`. Walk to your stall cart. Her introduction plays once. Open an ordinary evening and watch for walkers turning toward her stall near the gate.
2. `--fixture=vessa_contest`. Open the cook-off. Read her three target bowls, cook for the three judges, and watch the 20 s warning. Does 90 s feel tense or generous?
3. `--fixture=vessa_third`. Win once more to see the respect scene. Then judge whether her barbs and concessions feel like a rival or a scold.
4. `--fixture=after_contest`. Play one normal evening with Pim, the pot and the cook. Is there still enough for you to do?

Questions to answer: does she feel like a rival, and does the cook-off feel different from a normal evening, or just shorter?
