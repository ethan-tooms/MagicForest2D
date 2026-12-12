# G-1 checkpoint: a playable night (placeholder art)

**Status:** built 2026-12-11. Waiting for the owner's playtest.

## How to play

```
godot --path game -- --run [--run-seed=N] [--clearing=<id>]
```

| Key | Action |
|---|---|
| WASD / stick | Move |
| Shift | Run (loud) |
| Ctrl or C | Sneak (slow, silent) |
| E | Pick or interact (hold for rice and sap; press in the zone for thornberries) |
| L | Bright / dim |
| Q | Shutter (dark, no oil) |
| F | Throw a lure (3 a night) |
| F5 | Next clearing (debug) |
| F9 | Run graph |
| Enter | New night (at home) |

## What's in

- **Oil is the run's clock** (D-045). The starting lantern lasts 90 s bright or 4 min dim (D-048: short first trips; bigger tanks will be upgrades). The shutter uses no oil. At the Waystone you can refill +50%, once a night, and rare tallow lumps add +25%. The lantern gutters below 15%. At 0 it goes out, and the Gloamjaw can then appear anywhere.
- **Night clock:** 22:00 to 06:00 in 12 real minutes. At dawn you're swept home, and the freshest third of the basket loses 30% quality.
- **Detection channels:**
  - Light radius (bright 360 / dim 190 / shut 0)
  - Noise (still / sneak / walk / run / harvest; water adds noise)
  - Hiding in foliage, as long as you're not running. You show as semi-transparent while hidden.
- **Creatures.** Each shows ? while noticing you and ! when alarmed.
  - **Moths (Hollow):** drawn to a bright lantern; they double the drain while they swarm you. Dim or shut the lantern, or throw a lure, to send them off.
  - **Brambleback (Thornwood):**
    - Sees you in a forward cone that reaches further when the lantern is bright.
    - Once alarmed it stamps, then charges. A **hit costs 12% oil and knocks 1–2 items loose**, which scatter and can be picked up again.
    - After a charge it cools down for 6 s.
    - Hiding in foliage keeps you unseen; a lure turns its head away.
  - **Glasswader (Fen):** sees only reflections. Stand in water within range and it notices you (faster if bright). Fully alarmed, it **shrieks, alerting everything in the clearing**, then leaves for 20 s.
  - **Gloamjaw (Deep; also late in the night, or anywhere once your lantern is out):**
    - It hangs **false lights** that look like the area's ingredient. Tells: they don't sway, moths avoid them, and they fade when a bright lantern comes close.
    - It creeps while you're dim and hunts when your lantern is out. A bright lantern makes it recoil.
    - Reaching for a false light, or letting it get close, triggers a **0.9 s warning** (the screen edge darkens). Go bright to drive it off.
    - If it catches you, it **takes a third of the basket and 20% oil**, then throws you to the next clearing (or home).
- **Harvest actions:**
  - Glowcap: pluck
  - Fen-pearl rice: hold E; let go early and some spills
  - Thornberry: press E while the marker is in the zone; quality depends on timing
  - Moonroot sap: hold E for 2 s; drawn under a bright lantern it comes out at half quality
  - Picking while a creature is alarmed bruises the item (−20%).
- **Haul summary:** shows quality per ingredient, the oil left, and a list of what the night cost you.

## Tests

Headless mechanics probe:

```
godot --headless --path game -- --run --g1-probe --run-seed=7
```

11 checks: oil, moths, pluck, lure, bramble_hit, hide, glasswader, hold_harvest, gloam_catch, gloam_recoil, dawn. **All pass on seeds 7, 11 and 23.**

Off-screen screenshots are in `docs/run/g1/shots/`.

## Playtest questions (the tuning lives in `game/scripts/run/run_tuning.gd`)

1. Does oil feel like the right clock? Is the starting 90 s bright / 4 min dim short enough that early nights stay close to home?
2. Is it clear why a creature noticed you? The ?/! marks are placeholders, and the real tells come with the art.
3. Gloamjaw: is the 0.9 s warning fair? Can you learn the false-light tells?
4. Are the harvest actions fun or fussy? The thornberry timing especially.
5. Does a hit costing oil feel fair compared with a health bar?

## Known limits

- Placeholder art throughout: greybox shapes, plus the forager from the old slice. Real art waits for the generated designs (D-047).
- The real clearing_01 slice is not yet wired into the run; a greybox Glowcap clearing stands in for it.
- No sound yet, so noise has no audio feedback.
- Ingredient quality is shown, but not yet used anywhere (the market comes later).
