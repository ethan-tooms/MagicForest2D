"""Gloamjaw colour concept (design 6), painted with formpaint (constructed volumes, light/shadow families, edge hierarchy, occlusion).
Direction chosen from the silhouette sketches: lure held forward on a fishing-rod tail so the false lantern hangs before the face;
heavy forequarters with the shoulder blades riding high; low stalking head.   python tools/art/paintkit/concept_gloamjaw.py"""
from __future__ import annotations

import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import formpaint as FP
from paintkit import catmull, hexc

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "..", "docs", "run", "r1", "concepts")
W, H, SS = 1400, 820, 2
G = 742   # ground line

FUR = dict(base="#2e2c48")
FUR_D = dict(base="#22203a")
FUR_FAR = dict(base="#211f38")
MUZ = dict(base="#26243a")
NOSE = dict(base="#4a3a4c")
PAW = dict(base="#1c1a2c")
LURE = dict(base="#c8d4f4")
EAR_IN = dict(base="#4e3c5a")


def moon_marks(X, Y):
    """Pale crescents along the flank, waxing toward the shoulder (the Overwood's moon mythos), painted ON the surface."""
    rgb = np.zeros(X.shape + (3,), np.float32) + FP.hexc("#9aa6dc")
    a = np.zeros(X.shape, np.float32)
    for k in range(6):
        cx, cy, r = 820 - k * 46, 512 + abs(k - 2.5) * 3, 11 + k * 0.6
        disc = ((X - cx) ** 2 + (Y - cy) ** 2) < r * r
        off = r * (1.7 - k * 0.32)
        bite = ((X - cx - off) ** 2 + (Y - cy + 1) ** 2) < (r * 0.98) ** 2 if k < 5 else np.zeros_like(disc)
        a = np.maximum(a, (disc & ~bite) * 0.55)
    return rgb, a


def belly(X, Y):
    """Counter-shading: paler, warmer belly fading up the flank (real predators are counter-shaded)."""
    rgb = np.zeros(X.shape + (3,), np.float32) + FP.hexc("#45466e")
    a = np.clip((Y - 560) / 60, 0, 1) * 0.6
    return rgb, a


def build():
    f = FP.Form(W, H, ss=SS, seed=61)
    f.breakup = 0.25
    f.normal_blur = 3.0
    f.flat = 0.75
    f.painterly = 0.85
    # ---- far side (sinks into shadow) ----
    f.capsule([(905, 566), (872, 636), (902, 690), (888, G - 6)], [50, 30, 19, 14], z0=-80, mat=FUR_FAR)
    f.capsule([(888, G - 6), (858, G)], [13, 8], z0=-80, mat=PAW)
    f.capsule([(598, 578), (624, 646), (602, 702), (594, G - 6)], [40, 26, 17, 13], z0=-80, mat=FUR_FAR)
    f.capsule([(594, G - 6), (566, G)], [12, 7], z0=-80, mat=PAW)
    # ---- the rod tail: rises behind the haunch, arcs forward over the back, the lure hangs before the face ----
    tail = [(930, 470), (990, 380), (960, 250), (840, 168), (650, 132), (480, 152), (372, 214)]
    f.capsule(tail, [48, 38, 30, 22, 15, 10, 7], z0=-36, mat=FUR, samples=10, blend=20)
    # ---- body masses ----
    f.ellipsoid(902, 532, 102, 88, rot=0.1, depth=96, mat=dict(FUR, tex=belly), flow=0.2, blend=30)                 # pelvis / haunch
    f.capsule([(650, 508), (780, 526), (880, 524)], [100, 74, 82], depth_k=0.95, mat=dict(FUR, tex=belly), blend=40)  # waist
    f.ellipsoid(622, 520, 152, 114, rot=-0.08, depth=116, mat=dict(FUR, tex=lambda X, Y: _stack(X, Y)), flow=0.05, blend=40)  # ribcage
    pass  # shoulder blades are added as bumps after the neck (see below)
    f.capsule([(566, 470), (476, 502), (404, 544)], [86, 70, 62], z0=12, mat=FUR, flow_off=math.pi, blend=40)       # neck (fur runs back)
    f.bump(600, 450, 84, 58, 18, rot=-0.42)                  # shoulder blades ride high (bump out of the body, no rim)
    f.bump(905, 500, 80, 60, 14, rot=0.2)                    # haunch muscle
    # ---- head: cranium, cheek/jaw, muzzle, nose ----
    f.ellipsoid(356, 548, 82, 68, depth=70, z0=30, mat=FUR, flow=math.pi * 0.98, blend=30)
    f.ellipsoid(330, 590, 66, 38, depth=44, z0=40, mat=MUZ, flow=math.pi, blend=30)
    f.capsule([(316, 568), (280, 580), (254, 588)], [40, 30, 22], z0=46, mat=MUZ, flow_off=math.pi, blend=30)
    f.ellipsoid(250, 584, 14, 10, depth=10, z0=66, mat=NOSE)
    # ears: broad at the base, thin, set back on the skull; far ear lower in z
    f.capsule([(392, 500), (410, 458), (418, 424)], [24, 15, 3], depth_k=0.35, z0=12, mat=FUR_D)
    f.capsule([(372, 498), (380, 452), (378, 414)], [27, 17, 3], depth_k=0.4, z0=78, mat=FUR_D, blend=14)
    f.carve(378, 458, 10, 24, 10)
    f.carve(314, 546, 15, 9, 9, rot=-0.15)                                                               # eye socket
    # ---- near limbs (in front of the body): upper limbs blend into the body as real masses ----
    f.capsule([(596, 600), (602, 628)], [42, 36], z0=56, mat=FUR, flow_off=math.pi / 2, blend=40)
    f.bump(592, 570, 66, 66, 14, rot=0.1, flow=math.pi / 2)          # shoulder/upper-arm mass on the chest
    f.capsule([(602, 628), (586, 692), (572, G - 10)], [34, 22, 17], z0=60, mat=FUR_D, flow_off=0, blend=24)
    f.ellipsoid(560, G - 4, 31, 11, depth=10, z0=64, mat=PAW)
    for k in range(4):
        f.capsule([(552 - k * 2, G - 4), (526 - k * 9, G + 1 + k * 1.2)], [7.5, 4.5], z0=66, mat=PAW)
    f.capsule([(870, 590), (854, 628)], [46, 32], z0=58, mat=dict(FUR, tex=belly), flow_off=math.pi / 2, blend=44)
    f.bump(880, 560, 80, 78, 15, rot=-0.3, flow=math.pi / 2)         # thigh mass on the haunch
    f.capsule([(854, 628), (902, 682)], [32, 20], z0=60, mat=FUR_D, blend=24)
    f.capsule([(902, 682), (884, G - 6)], [19, 14], z0=60, mat=FUR_D, blend=16)
    f.capsule([(884, G - 6), (846, G)], [14, 8], z0=66, mat=PAW)
    # ---- the lure, hung on a filament before the face ----
    f.ellipsoid(326, 318, 13, 17, depth=13, z0=20, mat=LURE)
    f.glow(326, 318, 30, "#7a9cff", 0.55)
    f.glow(326, 318, 12, "#dfe8ff", 0.6)
    # eyeshine (small, deep-set, no sclera) and sensory pits
    f.glow(311, 545, 5, "#6af0d0", 1.2)
    f.glow(311, 545, 14, "#2a8a7a", 0.35)
    for k, (x, y) in enumerate(((294, 570), (282, 575), (270, 579), (262, 582))):
        f.glow(x, y, 2.2, "#7af0d8", 0.9)
    return f, tail


def _stack(X, Y):
    rgb1, a1 = belly(X, Y)
    rgb2, a2 = moon_marks(X, Y)
    rgb = np.where((a2 > 0)[..., None], rgb2, rgb1)
    return rgb, np.maximum(a1, a2)


def lines(im, f, tail):
    """Fine line work at the supersampled size: whiskers, claws, the lure's filament, fur breaking the silhouette."""
    s = SS
    rnd = random.Random(5)
    items = []
    # filament
    items.append(([(372 * s, 214 * s), (358 * s, 250 * s), (338 * s, 286 * s), (328 * s, 302 * s)], 2, (190, 200, 230, 200)))
    # whiskers: long, fanned forward and down, catching the moon
    for k in range(9):
        a = math.pi + (k - 4) * 0.13 + 0.1
        L = 90 + rnd.random() * 60
        x0, y0 = 266 + rnd.random() * 14, 590 + (k - 4) * 1.5
        pts = [(x0 + math.cos(a) * L * t, y0 + math.sin(a) * L * t + 14 * t * t) for t in np.linspace(0, 1, 8)]
        items.append(([(x * s, y * s) for x, y in pts], 1.4, (190, 204, 240, 150)))
    # claws: pale, hooked
    for k in range(4):
        x, y = 526 - k * 9, G + 1 + k * 1.2
        items.append(([(x * s, y * s), ((x - 6) * s, (y + 2) * s), ((x - 8) * s, (y + 5) * s)], 2.2, (200, 206, 224, 230)))
    # fur breaking the top silhouette: strands from just inside the edge outward, coloured from the painted surface
    a = f.alpha_final
    col = np.clip(f.col, 0, 1)
    top = (a > 0.5) & (np.roll(a, 6 * s, axis=0) < 0.5)
    ys, xs = np.nonzero(top)
    order = rnd.sample(range(len(xs)), min(len(xs), 900))
    for i in order:
        y, x = ys[i], xs[i]
        ang = float(f.flow[min(y + 4 * s, f.h - 1), x]) if f.part[min(y + 4 * s, f.h - 1), x] >= 0 else math.pi
        dx, dy = math.cos(ang), math.sin(ang)
        if dx > 0:            # strands lean back toward the tail
            pass
        L = (5 + rnd.random() * 9) * s
        c = col[min(y + 3 * s, f.h - 1), x] * 255
        c = tuple(int(v) for v in np.clip(c * (0.85 + rnd.random() * 0.4), 0, 255))
        items.append(([(x, y + 3 * s), (x + dx * L * 0.5, y - L * 0.35), (x + dx * L, y - L * 0.6)], 1.6, c + (210,)))
    return FP.strokes(im, items)


def main():
    os.makedirs(OUT, exist_ok=True)
    f, tail = build()
    moon = FP.Light((0.55, -0.80, 0.30), "#8c9cec", k=0.95, sharp=0.16, rim=0.9, spec=0.0)
    lantern = FP.Light((-0.80, -0.12, 0.58), "#ffa860", k=2.2, sharp=0.30, rim=0.8, pos=(120, 600, 200), radius=240)
    lure = FP.Light((0, 0.6, 0.8), "#9ab8ff", k=1.5, sharp=0.25, rim=0.7, pos=(326, 318, 70), radius=150)
    bg = FP.night_ground(W, H, SS, top="#0a0c18", bottom="#1c1a2a", horizon=0.62, pool=(60, 760, 520, 160, "#5a3a22", 0.55))
    bg = FP.contact_shadow(bg, SS, 730, G + 2, 330, 18, k=0.8)
    out = f.render([moon, lantern, lure], bg=bg, ambient="#3a4488", amb_k=0.40, bounce="#3a3450", bounce_k=0.45, fur_k=0.55, fur_len=11)
    big = Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").convert("RGBA")
    big = lines(big, f, tail)
    im = big.convert("RGB").resize((W, H), Image.LANCZOS)
    im.save(os.path.join(OUT, "gloamjaw_concept_raw.png"))
    head = big.convert("RGB").crop((150 * SS, 280 * SS, 500 * SS, 708 * SS)).resize((350 * 2, 428 * 2), Image.LANCZOS)
    head.save(os.path.join(OUT, "gloamjaw_concept_head.png"))
    sheet(im, head)
    print("concept done")


PALETTE = [("fur, light family", "#5a5e9c"), ("fur, base", "#2e2c48"), ("fur, shadow family", "#1a1c34"),
           ("belly counter-shade", "#45466e"), ("moon marks", "#9aa6dc"), ("lure", "#dfe8ff"),
           ("eyeshine / pits", "#6af0d0"), ("lantern rim", "#ffa860")]
NOTES = [
    "GLOAMJAW  -  design 6 colour concept (form painter)",
    "Read: a low, heavy-shouldered stalker. Cat skull, fossa body, shoulder blades riding high.",
    "Story: the tail is a fishing rod. The false lantern hangs before its face to lure foragers off the path.",
    "Light: cool moon from above-behind (rim on the back), the lure lights its own face, the player's",
    "    lantern warms only the muzzle and chest - it is turned toward you.",
    "Marks: moon crescents waxing toward the shoulder; eyeshine and sensory pits are the only teal.",
    "Value plan: body stays in the dark third; the lure and eyes are the brightest points (focal).",
]


def sheet(hero, head):
    SW, SH = 1880, 1120
    out = Image.new("RGB", (SW, SH), (14, 14, 22))
    out.paste(hero, (20, 20))
    hd = head.resize((420, 512), Image.LANCZOS)
    out.paste(hd, (1440, 20))
    d = ImageDraw.Draw(out)
    try:
        fb, fs = ImageFont.truetype("arialbd.ttf", 22), ImageFont.truetype("arial.ttf", 17)
    except OSError:
        fb = fs = ImageFont.load_default()
    d.text((1450, 540), "head study: lure-lit face,", font=fs, fill=(200, 204, 224))
    d.text((1450, 562), "deep-set eyeshine, no sclera", font=fs, fill=(200, 204, 224))
    y = 610
    d.text((1450, y), "palette", font=fb, fill=(230, 232, 245))
    for i, (nm, hx) in enumerate(PALETTE):
        yy = y + 36 + i * 44
        d.rectangle((1450, yy, 1500, yy + 34), fill=hx, outline=(70, 72, 96))
        d.text((1512, yy + 7), f"{nm}  {hx}", font=fs, fill=(200, 204, 224))
    for i, t in enumerate(NOTES):
        d.text((30, 862 + i * 34), t, font=fb if i == 0 else fs, fill=(230, 232, 245) if i == 0 else (196, 200, 220))
    out.save(os.path.join(OUT, "gloamjaw_concept_sheet.png"))


if __name__ == "__main__":
    main()
