# Gemini image prompts: style targets for Night Market Forager

These prompts produce **concept art and style targets**, not final game assets.
- Generate in Gemini. Pick the best results and drop them in `docs/art/gemini/` (one folder per prompt).
- I'll critique them against the Game of the Year bar and translate the winners into the in-game pipeline.

## How to use

1. Paste the **style block** at the start of every prompt. This keeps the results consistent with each other.
2. Once you have one image you love, attach it to later prompts and add: *"Match the rendering style, palette and line quality of the attached image exactly."*
   - That does more for consistency than any wording.
3. Make 4+ variations per prompt and keep only the ones that pass the checks at the end.
4. Don't name existing games or artists in prompts. We describe qualities, not copies (original IP).

## Style block (paste first, every time)

> Original dark-fantasy storybook game art, hand-painted 2D illustration. Bold, designed silhouettes with clear shape language: big simple shapes broken by small sharp details. Confident ink linework that varies in weight, thick on the shadow side and thin or lost on the lit side. Painterly brush texture inside the shapes, visible but controlled, not noisy. Strong value design: dark masses framing one clear focal light. Night palette of deep indigo, blue-violet and cool silver moonlight, with one warm amber lantern light as the only warm colour. Rich shadow colours, never black or grey. Mood: eerie, beautiful, a little dangerous, a touch of whimsy. High detail at the focal point, simplified toward the edges. No text, no watermark, no UI, no signature.

## 1. Gloamjaw: creature design sheet

> [STYLE BLOCK] Creature design sheet for a night predator called the Gloamjaw, on a plain dark-indigo background. Full-body side view plus a three-quarter front view and a head close-up. Anatomy: a low, heavy-shouldered stalker with a long body like a fossa or genet. High, bony shoulder blades that roll as it creeps. A cat-like skull with a short, powerful muzzle, deep-set eyes with teal eyeshine and no visible whites, and a row of small glowing sensory pits along the upper lip. Long whiskers. Tall ears with tufted tips, held flat back. Its tail is a long, stiff, rod-like lure that arches up and forward over its back like an anglerfish's lure. A fine filament dangles from the tip with a small pale-blue glowing bulb hanging just in front of its face, mimicking a traveller's lantern. Dense short fur, dark indigo, with a paler counter-shaded belly. A row of pale silver crescent-moon markings along the flank, waxing from thin crescents at the hip to a full moon at the shoulder. Pose: mid-stalk, head lower than the shoulders, one forepaw raised, body weight shifted forward. Tense and coiled. The lure and the eyeshine are the brightest points. Believable animal anatomy with heavy paws and visible claws, not cute, not cartoonish, slightly unsettling.

## 2. Gloamjaw: in-game camera view

> [STYLE BLOCK] Single game sprite concept of the Gloamjaw (attach the chosen design sheet) seen from a high three-quarter top-down camera, about 35 degrees down, as in an isometric action game. Crouched in a stalking pose on dark root-covered ground. The glowing lure hangs in front of its face and lights its muzzle from below. A soft contact shadow sits under the body. Centred, with nothing else in frame, plain dark background.

## 3–5. Moonroot Deep clearings (one area, three clearing types)

All three use the same camera: a high three-quarter top-down view, about 35 degrees down, of a playable clearing roughly 20 metres across, like an isometric action-RPG room.
- The edges of the frame are dark root walls, and the walkable floor is open in the middle.
- Add to each: *"Environment concept art of the Moonroot Deep, a forest floor deep under the roots of colossal ancient trees. Silver-blue and violet palette. Pale root floor with violet moss, silver ferns growing only where light reaches, clumps of hanging rootlets, glowing veins of pale-blue moonroot sap in the bark."*

**3. Arch gate**
> [STYLE BLOCK] [DEEP BLOCK] Focal point: a great arch formed by two roots that grew together, glowing from inside with pale-blue moonroot light, standing over a small still moonpool. A worn foot-path leads from the lower-left corner (where a small warm lantern glow marks the player's entry) to the arch. Darkest values are the huge root walls cutting the frame edges. Under the right-hand root, a black den hollow with two tiny teal eyeshine points and claw scrapes on the bark: danger, foreshadowed. A small cairn of stacked stones and offerings sits inside the arch.

**4. Hall under the roots**
> [STYLE BLOCK] [DEEP BLOCK] The clearing is a long hall roofed by enormous roots arching from wall to wall like the ribs of a cathedral, receding into blue fog toward a distant glowing moonroot at the far end. Narrow shafts of moonlight fall through gaps between the ribs onto the floor. A path runs down the centre. In a dark side alcove on the left, a small pale-blue lure light hangs in the shadow, suspiciously still.

**5. Two lights**
> [STYLE BLOCK] [DEEP BLOCK] Two competing lights: a warm amber lantern pool in the lower left where the player stands, and a cool silver-blue glowing moonroot in the upper right. A high ridge of root divides the frame diagonally between them. On the ridge, half-hidden, a crouched predator dangles a small pale-blue lure, a false third light set between the true two. The floor is warm-lit on the left, cool on the right.

## 6. Forager (careful: the design is already approved)

> [STYLE BLOCK] Render this exact character (attach the approved forager image from `docs/art/approved/`) in the painted style above. Keep the face, proportions, clothing and colours identical. Change only the rendering quality: linework, brush texture, lighting. High three-quarter top-down view, holding a warm amber lantern, standing on dark forest ground at night.

Only use results that **keep the approved design**. Anything that changes the character is rejected (Art Bible constraint).

## Check every result (critic pass) before keeping it

- **Silhouette:** filled solid black, is it still instantly recognisable?
- **Value:** squint. Is there one clear focal light, and are the edges darker?
- **Anatomy:** hands, paws, claws, joints and limb counts are correct. AI often fails here.
- **Consistency:** does it match the chosen anchor image's style?
- **Usability:** is the camera angle right for the game? Could it be split into layers or parts?

## Known limits (be honest about these)

- **Final sprites and animation:** generated images aren't clean, consistent and layered enough for animation frames. Use them as targets, not frames.
- **Steam:** Steam requires an AI-content disclosure on the store page for AI-generated assets.
- **Copyright:** purely AI-generated images may not be copyrightable (the US position today). Final assets should be substantially reworked by us so the IP is protectable.
