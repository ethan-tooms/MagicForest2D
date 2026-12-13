# Animation research: how we animate characters (2026-12-13)

Done before any G-4 animation, at the owner's request ("research animating skills first to make sure you are animating with good quality"). It sits alongside the animation quality bar (memory: rigs must match the design quality) and `REFERENCE_STUDY_COTL.md`.

## Sources read

- Godot docs, *Cutout animation*: <https://docs.godotengine.org/en/stable/tutorials/animation/cutout_animation.html> (read in full)
- Godot docs, *2D skeletons*: <https://docs.godotengine.org/en/stable/tutorials/animation/2d_skeletons.html> (search summary)
- Jonathan Cooper, *Game Anim*, ch. 3, "The 12 principles of animation in video games" (Game Developer excerpt): <https://www.gamedeveloper.com/production/the-12-principles-of-animation-in-video-games> (read in full)
- Chad Cable, "Instant game feel: springs explained" (Game Developer): <https://gamedeveloper.com/game-platforms/instant-game-feel---springs-explained>
- Walk-cycle key poses (contact, down, passing, up; Richard Williams's contact method): <https://courses.cs.washington.edu/courses/cse490j/09wi/490j_assignment4/index.html>, <https://www.pluralsight.com/blog/tutorials/12-steps-walk-cycle-animation>
- Spine overview (mesh deformation, cutout limits): <https://en.esotericsoftware.com/spine-in-depth>; Blightbound's mixed skeletal and frame approach: <https://www.gamedeveloper.com/programming/finding-a-suitable-toolchain-for-animating-blightbound-s-2d-characters>
- Klei (Don't Starve): Flash cutout with about 12 body parts, each with several drawn views (Klei forum, developer reply)
- Cult of the Lamb: cutout animation of high-resolution drawings is widely reported but not confirmed by a developer source I could find. Its art director says he'd redo the Lamb's early rig.

## What it means for us

**1. Pose to pose, then breakdowns.**
- Block the key poses first (for a walk: contact, down, passing, up), then add breakdowns only where the motion needs them.
- Keep animations rough until they're proven in play. Many good animations that blend well beat one perfect one (Cooper).

**2. Nothing starts or stops together (overlap and follow-through).**
- The body leads; ears, hats, tails, cloth and carried things **drag** behind and settle after.
- A junior tell is every part arriving on the same frame. Offset each part's keys by 1–3 frames.
- Cooper notes that drag and follow-through on loose parts can be **procedural**, and that this is the cheapest big quality gain, because it keeps working across every animation.

**3. Springs for secondary motion and squash (Cable).**
- A damped spring (position, velocity, goal, dt, damping, frequency):
  - Damping 1 settles with no overshoot; damping 0 oscillates forever.
  - Start near 0.5–0.75 for bouncy parts and 0.85–1 for heavy ones.
  - Frequency sets how sharply it reacts.
- **Nudge** a spring's velocity for events (a hop landing, a coin dropped, a dish set down) instead of keying a new animation.
- **Squash and stretch keeps volume:** scale y up, scale x down by the inverse. Keep the extremes brief.
- **Weight comes from the settings:**
  - Light characters (Pim): high frequency, low damping.
  - Heavy ones (the Warden): low frequency, high damping, small amplitudes.

**4. Timing is weight.** The same pose change over more frames reads heavier. The Warden moves on long, slow arcs and Pim on quick ones. Use slow-in and slow-out on most moves, but let impacts stop hard: a fast in and a hard stop with a settle is what sells a landing.

**5. Arcs, with deliberate breaks.** Hands, heads and hops travel on arcs. A head that settles a beat after the body stops reads as real weight.

**6. Anticipation, by role.**
- The player's forager: almost none, because responsiveness comes first. Put the weight in the follow-through instead.
- NPCs and customers: generous, because it tells you what they're about to do. A customer about to leave stands, huffs, then turns. That is a gameplay tell, so it must read.

**7. Idles must breathe and loop seamlessly.** An idle is the home pose everything returns to. It needs a little life: breath, a blink, an ear twitch. A frozen sprite looks broken.

**8. Readability and silhouette.** Each action needs a clear silhouette at game size, especially in a busy stall with 8 seats. Pose for the camera.

**9. Godot specifics (Cutout doc).**
- Build each character as a hierarchy rooted at the hip or body.
- Fix pivots with the sprite offset.
- Fix draw order with **RemoteTransform2D** or *Behind Parent*, keyable.
- Animate rotation mostly (key "rot" only).
- Keep a "rest" pose.
- Skeleton2D with Polygon2D weights bends single pieces (ears, tails, moss) and runs at runtime.
- **IK chains are editor-only, not runtime**, so feet are posed by keys or by our own code.
- **Mix cel and cutout:** swap whole drawings for faces, hands, or turns a rig can't do. Rotating a head away from the camera is impossible in 2D skeletal animation, so draw that view instead (Blightbound did the same).

## Our approach per character (G-4)

| Character | What we have | How it's animated |
|---|---|---|
| Forager | Painted frame sheets, 5 views mirrored to 8 (D-037), plus the owner's rig parts sheet | Keep the frames. Carried dishes ride above the hands on a **follow spring** (drag on starts and stops, settle on stops). The parts sheet is for the art bucket's rig upgrade, sampled before it's used |
| Pim | 5 drawn poses (stand, walk, carry, coin, **sitting on a stool**) | **Cel pose swaps** for the acting beats, plus a quick **hop-walk** on arcs (light spring). **Ears on a 2-bone Skeleton2D deform** for drag, a blink, and squash on landings |
| Tallowtoads | 5 poses (sit, front, side, tongue, being held) | **Hops**: anticipation squash, stretch in the air, a hard landing with squash and settle. The candle flames on a spring (they lag on hops). Pose swaps for eating |
| The Warden | 4 poses (stand, eating, low, turn) | **Slow and heavy**: a long-arc glide walk with a small, low-frequency body bob. **Ear-fronds and moss drag**, high damping (redesign without antlers, prompt 55). Eating is a slow head-dip cycle |
| Folk | None yet (prompt 43) | Greybox until art exists. No effort on animating placeholders |

**The quality gate (sample first).** Pim is animated first: walk in, sit, order, eat, pay, leave.
- I capture it as a short GIF built from Godot's frame captures with PIL (no new tools needed) and show the owner, then wait for an OK before the toads and the Warden.
- The checklist for the sample: no two parts start together; ears drag and settle; hops on arcs with volume kept; an idle that breathes; a "leaving" tell that reads; and the silhouette reads at game size.
