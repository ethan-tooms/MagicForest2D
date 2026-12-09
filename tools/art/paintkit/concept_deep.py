"""Moonroot Deep colour concepts: the three value plans from the notan thumbnails (B arch gate, C hall under the roots,
D two lights) painted in full colour with formpaint, so the owner can read the intent before any area render.
python tools/art/paintkit/concept_deep.py  ->  docs/run/r1/concepts/deep_plan_{b,c,d}.png and deep_concepts_sheet.png"""
from __future__ import annotations

import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import formpaint as FP
from paintkit import blur, catmull, hexc, mix, value_noise

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "..", "docs", "run", "r1", "concepts")
W, H, SS = 960, 540, 2
BARK = dict(base="#2c2a3c")
BARK_FAR = dict(base="#262a44")
MOONROOT = dict(base="#4a5078")
CLOAK = dict(base="#4a3a34")
GJ = dict(base="#1e1c32")


# ---------------------------------------------------------------- painting helpers (all in design pixels)
def grid():
    yy, xx = np.mgrid[0:H * SS, 0:W * SS].astype(np.float32)
    return (xx + 0.5) / SS, (yy + 0.5) / SS


X, Y = grid()


def backdrop(top, mid, floor, horizon, seed):
    t = np.clip((Y / H - horizon + 0.12) / 0.24, 0, 1)[..., None]
    out = mix(hexc(top)[None, None], hexc(mid)[None, None], np.clip(Y / H / horizon, 0, 1)[..., None])
    out = mix(out, hexc(floor)[None, None], t)
    n = value_noise(H * SS, W * SS, 40.0 * SS, seed, octaves=4)
    return (out * (0.86 + 0.28 * n[..., None])).astype(np.float32)


def glow(out, cx, cy, r, color, k, sy=1.0):
    d2 = ((X - cx) / r) ** 2 + ((Y - cy) / (r * sy)) ** 2
    return out + hexc(color)[None, None] * (np.exp(-d2) * k)[..., None]


def pool(out, cx, cy, rx, ry, color, k):
    """Light falling on the ground: tints the ground by multiply-and-add so it reads as light, not paint."""
    d2 = ((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2
    a = np.exp(-d2 * 1.4)[..., None] * k
    return out + out * hexc(color)[None, None] * a * 3.0 + hexc(color)[None, None] * a * 0.08


def poly_mask(polys, soft):
    im = Image.new("L", (W * SS, H * SS), 0)
    d = ImageDraw.Draw(im)
    for p in polys:
        d.polygon([(x * SS, y * SS) for x, y in p], fill=255)
    return blur(np.asarray(im, np.float32) / 255.0, soft * SS)


def path_mask(pts, widths, soft=6):
    from paintkit import tube_pts
    return poly_mask([tube_pts(pts, widths)], soft)


def ground_path(out, pts, widths, color="#5e5a74", k=0.55, seed=4):
    m = path_mask(pts, widths)
    n = value_noise(H * SS, W * SS, 14.0 * SS, seed, octaves=3)
    m = m * (0.6 + 0.6 * n)
    return mix(out, out * 0.4 + hexc(color)[None, None] * 0.6, np.clip(m * k, 0, 1)[..., None])


def shafts(out, polys, color, k, soft=18):
    m = poly_mask(polys, soft)
    fade = np.clip(1.15 - Y / H, 0.2, 1)
    return out + hexc(color)[None, None] * (m * fade * k)[..., None]


def motes(out, rnd, n, box, color, k=0.8):
    em = np.zeros(out.shape, np.float32)
    x0, y0, x1, y1 = box
    for _ in range(n):
        x, y, r = rnd.uniform(x0, x1), rnd.uniform(y0, y1), rnd.uniform(0.8, 2.0)
        em = glow(em, x, y, r, color, rnd.uniform(0.3, 1.0) * k)
    return out + em


def vignette(out, k=0.55):
    d = ((X / W - 0.5) / 0.62) ** 2 + ((Y / H - 0.5) / 0.6) ** 2
    return out * (1 - np.clip(d - 0.35, 0, 1) * k)[..., None]


def layer(out, build, lights, fog="#1a1e38", fog_k=0.0, shadow=0.45, **kw):
    """Paint one depth layer of constructed forms over `out`: drop shadow on the ground, then the lit forms, then fog."""
    f = FP.Form(W, H, ss=SS, seed=kw.pop("seed", 7))
    f.normal_blur = kw.pop("normal_blur", 2.0)
    f.breakup = kw.pop("breakup", 0.3)
    f.flat = kw.pop("flat", 0.5)
    f.painterly = kw.pop("painterly", 0.8)
    build(f)
    m = (f.part >= 0).astype(np.float32)
    if shadow > 0:
        sh = blur(np.roll(m, 7 * SS, axis=0), 9 * SS)
        out = out * (1 - sh * shadow)[..., None]
    kw.setdefault("ambient", "#2c3466")
    kw.setdefault("amb_k", 0.35)
    kw.setdefault("bounce", "#2e2a44")
    kw.setdefault("fur_k", 0.4)
    kw.setdefault("fur_len", 16)
    f.render(lights, bg=out, **kw)
    a = f.alpha_final[..., None]
    col = mix(np.clip(f.col, 0, 1.5), hexc(fog)[None, None], fog_k)
    return mix(out, col, a) + f.emit * (1 - a), f


def lines(out, items):
    """Thin painted lines (hanging rootlets, veins, fern fronds): items = [(pts, width, rgb, alpha)]; emissive lines add light."""
    im = Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").convert("RGBA")
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for pts, w, rgb, al in items:
        d.line([(x * SS, y * SS) for x, y in pts], fill=tuple(int(v) for v in rgb) + (int(al * 255),), width=max(1, int(w * SS)),
               joint="curve")
    im.alpha_composite(lay)
    return np.asarray(im.convert("RGB"), np.float32) / 255.0


def emissive_lines(out, items, k=1.0):
    em = Image.new("RGB", (W * SS, H * SS), (0, 0, 0))
    d = ImageDraw.Draw(em)
    for pts, w, rgb in items:
        d.line([(x * SS, y * SS) for x, y in pts], fill=tuple(int(v) for v in rgb), width=max(1, int(w * SS)), joint="curve")
    e = np.asarray(em, np.float32) / 255.0
    return out + (e * 0.9 + blur(e, 4 * SS) * 1.6) * k


def hanging(rnd, x0, x1, ytop, ybot, n, near_light=None):
    """A curtain of rootlets in clumps (never an even comb): dark strands, the ones near the light catch it."""
    items = []
    clumps = [rnd.uniform(x0, x1) for _ in range(max(1, n // 6))]
    for _ in range(n):
        cx = rnd.choice(clumps) + rnd.gauss(0, 9)
        y0 = ytop + rnd.uniform(-6, 10)
        L = rnd.uniform(0.35, 1.0) * (ybot - ytop)
        sway = rnd.uniform(-6, 6)
        pts = [(cx + sway * (t ** 2) + math.sin(t * 5 + cx) * 1.5, y0 + L * t) for t in np.linspace(0, 1, 10)]
        lit = 0.0
        if near_light:
            lx, ly, lr = near_light
            lit = math.exp(-((cx - lx) ** 2 + ((y0 + L * 0.6) - ly) ** 2) / (lr * lr))
        rgb = mix(hexc("#101018"), hexc("#3e4a88"), lit) * 255
        items.append((pts, rnd.uniform(0.8, 1.8), rgb, 0.85))
    return items


def fern(rnd, x, y, s, lit, flip=1):
    """A clustered silver fern: fronds arching out of one crown, brightness from the light that reaches it."""
    items = []
    base = mix(hexc("#1e2234"), hexc("#a8b8e0"), lit) * 255
    for k in range(rnd.randint(7, 10)):
        a = -math.pi / 2 + flip * (k - 3) * 0.32 + rnd.gauss(0, 0.08)
        L = s * rnd.uniform(0.75, 1.15)
        pts = [(x + math.cos(a) * L * t + flip * 0.25 * L * t * t * math.copysign(1, math.cos(a) + 1e-3),
                y + math.sin(a) * L * t + 0.55 * L * t * t) for t in np.linspace(0, 1, 9)]
        items.append((pts, 1.8, base, 0.95))
        for t in np.linspace(0.2, 0.9, 6):     # leaflets
            i = int(t * 8)
            px, py = pts[i]
            for sg in (-1, 1):
                items.append(([(px, py), (px + sg * 7 * (1 - t) + 1, py + 4)], 1.3, base * 0.85, 0.85))
    return items


# ---------------------------------------------------------------- figures (small, built from volumes like the concept)
def forager(f, x, y, sc=1.0):
    """Placeholder hooded figure (the approved Forager design is used in the real render)."""
    f.ellipsoid(x, y - 26 * sc, 14 * sc, 24 * sc, depth=14 * sc, z0=40, mat=CLOAK, flow=math.pi / 2, blend=8)
    f.ellipsoid(x + 2 * sc, y - 54 * sc, 10 * sc, 10 * sc, depth=10 * sc, z0=46, mat=CLOAK, blend=6)
    f.capsule([(x + 8 * sc, y - 36 * sc), (x + 22 * sc, y - 30 * sc)], [4 * sc, 3 * sc], z0=50, mat=CLOAK)


def gloamjaw(f, x, y, sc=1.0, face=-1):
    """Small Gloamjaw: low body, high shoulders, rod tail arcing forward over the back; face = -1 looks left."""
    def P(dx, dy):
        return (x + face * -dx * sc, y + dy * sc)
    f.capsule([P(30, -24), P(6, -28), P(-16, -32)], [10 * sc, 9 * sc, 12 * sc], z0=20, mat=GJ, blend=8)   # body, withers high
    f.capsule([P(-18, -32), P(-30, -24), P(-38, -17)], [9 * sc, 7.5 * sc, 7 * sc], z0=22, mat=GJ, blend=8)   # neck dropping low
    f.ellipsoid(*P(-42, -16), 8.5 * sc, 7 * sc, depth=8 * sc, z0=24, mat=GJ, blend=6)                      # cat skull
    f.capsule([P(-48, -14), P(-54, -12)], [5 * sc, 3.5 * sc], z0=26, mat=GJ, blend=4)                       # muzzle
    f.capsule([P(-40, -22), P(-38, -30)], [3 * sc, 0.8 * sc], z0=26, mat=GJ)                                # ear
    for a, b, c in (((-16, -24), (-20, -12), (-24, 0)), ((26, -20), (34, -10), (28, 0))):                   # legs, elbows/hocks
        f.capsule([P(*a), P(*b), P(*c)], [5 * sc, 3.6 * sc, 2.8 * sc], z0=30, mat=GJ)
    f.capsule([P(34, -26), P(46, -46), P(30, -66), P(-4, -70), P(-34, -58), P(-48, -44)],
              [4.5 * sc, 3.6 * sc, 3 * sc, 2.4 * sc, 2 * sc, 1.5 * sc], z0=10, mat=GJ, samples=8)
    ex, ey = P(-45, -17)
    f.glow(ex, ey, 1.6 * sc, "#6af0d0", 1.4)
    f.glow(ex, ey, 5 * sc, "#2a8a7a", 0.3)
    lx, ly = P(-56, -32)
    return (lx, ly)


def lure(out, x, y, sc=1.0):
    out = glow(out, x, y, 26 * sc, "#4a6cd8", 0.45)
    out = glow(out, x, y, 8 * sc, "#bcd0ff", 0.9)
    return glow(out, x, y, 2.6 * sc, "#ffffff", 1.4)


# ---------------------------------------------------------------- plan B: the arch gate
def plan_b():
    rnd = random.Random(21)
    out = backdrop("#06070f", "#0e1124", "#171828", 0.58, 3)
    AX, AY = 600, 250                                                   # heart of the moonroot arch
    out = glow(out, AX, AY, 230, "#1c2a6a", 0.55)                       # the arch lights the air behind it
    moon = FP.Light((0.35, -0.75, 0.55), "#6c7cc8", k=0.55, sharp=0.18, rim=0.35)
    arch_l = FP.Light((0, 0, 1), "#8aa8ff", k=1.6, sharp=0.3, rim=1.1, pos=(AX, AY + 40, 60), radius=210)
    lant = FP.Light((0, 0, 1), "#ffa860", k=2.2, sharp=0.3, rim=0.8, pos=(214, 440, 40), radius=150)

    def far(f):    # the root wall: tall braided trunk-roots fading into the dark
        for i, x in enumerate([90, 170, 300, 380, 820, 880, 940]):
            r = 26 + (i * 7) % 18
            f.capsule([(x + rnd.uniform(-20, 20), -20), (x + rnd.uniform(-14, 14), 180), (x + rnd.uniform(-30, 30), 360)],
                      [r * 0.8, r, r * 1.5], z0=-200, mat=BARK_FAR, samples=6)
    out, _ = layer(out, far, [moon, arch_l], fog="#0c1026", fog_k=0.72, shadow=0.0, seed=3)
    out = ground_path(out, [(180, 560), (250, 470), (380, 420), (520, 400), (600, 388)], [70, 56, 44, 34, 26])
    out = pool(out, AX, 392, 230, 60, "#5a78e0", 0.35)
    out = pool(out, 214, 470, 150, 55, "#ff9a50", 0.6)

    def arch(f):
        f.capsule([(470, 410), (482, 300), (530, 190), (600, 150)], [44, 34, 26, 22], z0=-20, mat=MOONROOT, samples=8, blend=20)
        f.capsule([(740, 410), (720, 300), (676, 190), (600, 150)], [48, 36, 26, 22], z0=-20, mat=MOONROOT, samples=8, blend=20)
        f.ellipsoid(470, 404, 60, 22, depth=20, z0=-20, mat=MOONROOT, blend=20)       # root flare where it meets the ground
        f.ellipsoid(744, 404, 66, 24, depth=20, z0=-20, mat=MOONROOT, blend=20)
        f.ellipsoid(600, 156, 40, 30, depth=26, z0=-14, mat=MOONROOT, blend=20)
        # the arch's roots run out across the floor (it feeds here: placement by ecology), thinning as they go
        for path, r in (([(450, 410), (380, 430), (300, 424), (250, 440)], 14), ([(760, 410), (820, 440), (900, 450)], 15),
                        ([(500, 418), (520, 460), (500, 520), (520, 560)], 11), ([(720, 418), (700, 470), (730, 540)], 12)):
            f.capsule(path, [r, r * 0.7, r * 0.4, r * 0.2][:len(path)], z0=-30, mat=MOONROOT, samples=6, blend=12)
    out, af = layer(out, arch, [moon, arch_l], seed=5, fur_k=0.5, fur_len=18)
    veins = []
    for side, pts in ((1, [(478, 400), (488, 300), (534, 196), (598, 158)]), (-1, [(732, 400), (716, 300), (672, 196), (604, 158)])):
        cc = catmull(pts, closed=False, samples=10)
        for o in (-12, 0, 10):
            veins.append(([(x + side * o * 0.6 + math.sin(y * 0.05 + o) * 3, y) for x, y in cc], 1.3, (120, 170, 255)))
    out = emissive_lines(out, veins, 0.4)
    out = lines(out, hanging(rnd, 520, 690, 160, 330, 46, near_light=(AX, AY, 90)))
    out = glow(out, AX, 300, 70, "#9ab8ff", 0.35, sy=1.6)               # the opening itself: the brightest value in the frame

    def frame(f):  # near frame roots, darkest values, cut by the edges
        f.capsule([(-40, 120), (60, 260), (90, 420), (40, 560)], [70, 64, 72, 90], z0=40, mat=BARK, samples=8)
        f.capsule([(1000, 80), (900, 250), (870, 420), (930, 560)], [74, 66, 74, 92], z0=40, mat=BARK, samples=8)
        f.capsule([(-20, 520), (180, 500), (320, 545)], [30, 26, 18], z0=60, mat=BARK, samples=6)
        f.ellipsoid(840, 430, 70, 40, depth=30, z0=50, mat=BARK, blend=30)    # den mound under the right root
        f.carve(822, 440, 34, 20, 26)
        forager(f, 214, 462, 0.9)
    out, ff = layer(out, frame, [moon, lant, arch_l], seed=9, fur_k=0.35)
    out = glow(out, 804, 436, 1.6, "#6af0d0", 1.4)                       # eyeshine in the den: the danger, foreshadowed
    out = glow(out, 816, 438, 1.6, "#6af0d0", 1.4)
    out = glow(out, 236, 428, 36, "#ff9040", 0.45)                       # the lantern
    out = glow(out, 236, 428, 6, "#ffe0b0", 1.2)
    out = lines(out, fern(rnd, 420, 416, 62, 0.55) + fern(rnd, 780, 424, 56, 0.6, -1) + fern(rnd, 330, 486, 48, 0.3)
                     + fern(rnd, 560, 420, 40, 0.75) + fern(rnd, 120, 530, 60, 0.12))
    out = motes(out, rnd, 40, (480, 160, 720, 400), "#a8c0ff", 0.7)
    return vignette(out)


# ---------------------------------------------------------------- plan C: the hall under the roots
def plan_c():
    rnd = random.Random(31)
    out = backdrop("#05060d", "#0c0f20", "#151626", 0.5, 7)
    FX, FY = 480, 230                                                     # far moonroot at the end of the hall
    out = glow(out, FX, FY, 160, "#22347a", 0.6)
    moon = FP.Light((-0.3, -0.8, 0.5), "#7a8cd8", k=0.6, sharp=0.18, rim=0.5)
    far_l = FP.Light((0, 0, 1), "#8aa8ff", k=1.8, sharp=0.3, rim=1.0, pos=(FX, FY + 30, -40), radius=200)
    lant = FP.Light((0, 0, 1), "#ffa860", k=2.4, sharp=0.3, rim=0.8, pos=(486, 470, 60), radius=150)

    def far(f):    # receding vault ribs, each smaller and foggier
        for i, s in enumerate((0.45, 0.62)):
            w = 300 * s
            f.capsule([(FX - w * 1.1, 330 + 60 * s), (FX - w, 140), (FX, 120 - 40 * s), (FX + w, 140), (FX + w * 1.1, 330 + 60 * s)],
                      [16 * s * 2, 14 * s * 2, 12 * s * 2, 14 * s * 2, 16 * s * 2], z0=-200 + i * 40, mat=BARK_FAR, samples=8)
        for dx, bend in ((-16, -10), (-4, 6), (8, -4), (18, 10)):
            f.capsule([(FX + dx * 1.6, FY + 100), (FX + dx + bend, FY + 50), (FX + dx * 0.4, FY)], [9, 7, 4], z0=-180,
                      mat=MOONROOT, samples=6, blend=8)
    out, _ = layer(out, far, [moon, far_l], fog="#0e1430", fog_k=0.6, shadow=0.0, seed=4)
    out = emissive_lines(out, [([(FX - 6, FY + 96), (FX - 2, FY + 40), (FX + 4, FY + 6)], 1.2, (140, 180, 255)),
                               ([(FX + 10, FY + 96), (FX + 8, FY + 50)], 1.0, (140, 180, 255))], 0.9)
    out = glow(out, FX, FY + 40, 40, "#bcd0ff", 0.5, sy=1.5)
    out = ground_path(out, [(486, 560), (470, 470), (490, 400), (478, 330)], [110, 80, 50, 26], seed=8)
    out = pool(out, FX, 330, 120, 30, "#5a78e0", 0.4)
    out = pool(out, 486, 490, 150, 50, "#ff9a50", 0.6)
    # moonlight shafts through gaps in the vault
    out = shafts(out, [[(250, -10), (300, -10), (420, 540), (330, 540)], [(640, -10), (676, -10), (600, 540), (548, 540)]],
                 "#4a5aa0", 0.16, soft=14)

    def ribs(f):   # the near vault: huge roots spanning the hall from wall to wall
        f.capsule([(-80, 560), (40, 300), (200, 60), (480, -40), (760, 60), (920, 300), (1040, 560)],
                  [80, 70, 60, 50, 60, 70, 80], z0=-40, mat=BARK, samples=10)
        f.capsule([(60, 560), (150, 380), (300, 230), (480, 180), (660, 230), (810, 380), (900, 560)],
                  [36, 30, 22, 18, 22, 30, 36], z0=-90, mat=BARK, samples=10)
        f.capsule([(-20, 420), (90, 430), (170, 470), (210, 540)], [40, 34, 26, 20], z0=-30, mat=BARK, samples=8)   # alcove lip
        f.capsule([(280, 560), (330, 520), (390, 506), (420, 480), (440, 462)], [24, 20, 14, 9, 5], z0=-20, mat=BARK, samples=8)
        f.capsule([(720, 560), (670, 530), (640, 500), (600, 490), (574, 470)], [26, 20, 14, 9, 5], z0=-20, mat=BARK, samples=8)
        lx, ly = gloamjaw(f, 150, 470, 1.1, face=1)                                     # in the alcove, facing the path
        f._lure = (lx, ly)
        forager(f, 486, 500, 1.1)
    out, rf = layer(out, ribs, [moon, far_l, lant], seed=12, fur_k=0.4)
    out = lure(out, *rf._lure, 0.9)
    out = glow(out, 506, 452, 40, "#ff9040", 0.45)
    out = glow(out, 506, 452, 6, "#ffe0b0", 1.2)
    out = lines(out, hanging(rnd, 300, 660, 150, 300, 60, near_light=(FX, FY, 120)) + hanging(rnd, 20, 220, 40, 220, 30))
    out = lines(out, fern(rnd, 380, 476, 56, 0.4) + fern(rnd, 620, 486, 60, 0.45, -1) + fern(rnd, 860, 530, 70, 0.15, -1)
                     + fern(rnd, 440, 340, 34, 0.6) + fern(rnd, 530, 344, 30, 0.6, -1))
    out = motes(out, rnd, 50, (250, 60, 700, 540), "#a0b4f0", 0.6)
    return vignette(out)


# ---------------------------------------------------------------- plan D: two lights (and a false third)
def plan_d():
    rnd = random.Random(41)
    out = backdrop("#06070f", "#0d1022", "#17182a", 0.52, 11)
    MX, MY = 760, 180                                                     # moonroot (cool, true, far)
    LX, LY = 230, 400                                                     # lantern (warm, the player)
    out = glow(out, MX, MY, 220, "#1e2e74", 0.6)
    moon = FP.Light((0.4, -0.8, 0.45), "#6c7cc8", k=0.5, sharp=0.18, rim=0.4)
    mr = FP.Light((0, 0, 1), "#8aa8ff", k=2.0, sharp=0.3, rim=1.1, pos=(MX, MY + 60, 40), radius=260)
    lant = FP.Light((0, 0, 1), "#ffa860", k=2.8, sharp=0.3, rim=1.1, pos=(LX + 20, LY + 10, 60), radius=220)

    def far(f):
        for x in (40, 130, 560, 640, 900):
            f.capsule([(x, -20), (x + rnd.uniform(-20, 20), 200), (x + rnd.uniform(-40, 40), 340)], [26, 32, 46], z0=-220,
                      mat=BARK_FAR, samples=6)
        f.capsule([(700, 330), (720, 220), (760, 150)], [30, 24, 18], z0=-150, mat=MOONROOT, samples=6, blend=10)
        f.capsule([(830, 330), (800, 230), (764, 150)], [32, 24, 18], z0=-150, mat=MOONROOT, samples=6, blend=10)
    out, _ = layer(out, far, [moon, mr], fog="#0c1026", fog_k=0.65, shadow=0.0, seed=6)
    out = glow(out, MX, MY + 80, 50, "#b4c8ff", 0.45, sy=1.6)
    out = ground_path(out, [(120, 560), (210, 440), (420, 390), (620, 350), (766, 330)], [80, 60, 44, 32, 22], seed=13)
    out = pool(out, LX + 10, LY + 50, 220, 80, "#ff9a50", 0.7)
    out = pool(out, MX, 340, 200, 50, "#5a78e0", 0.45)

    def mid(f):    # the root ridge that splits warm from cool, and the Gloamjaw crouched on it between the lights
        f.capsule([(320, 560), (400, 470), (440, 420), (520, 380), (560, 330), (600, 300), (630, 290)], [62, 50, 40, 32, 22, 12, 5],
                  z0=-20, mat=BARK, samples=8)
        f.capsule([(540, 560), (560, 500), (610, 470), (660, 456), (700, 460)], [40, 30, 20, 10, 4], z0=-10, mat=BARK, samples=6)
        lx, ly = gloamjaw(f, 520, 376, 1.5, face=-1)
        f._lure = (lx, ly)
        f.capsule([(-60, 100), (40, 260), (60, 560)], [70, 64, 90], z0=40, mat=BARK, samples=8)
        f.capsule([(1020, 160), (930, 330), (960, 560)], [60, 70, 96], z0=40, mat=BARK, samples=8)
        forager(f, LX, LY + 52, 1.0)
    out, mf = layer(out, mid, [moon, mr, lant], seed=15, fur_k=0.4)
    out = lure(out, *mf._lure, 1.3)                                       # the false third light, set between the true two
    out = glow(out, LX + 20, LY + 10, 50, "#ff9040", 0.5)
    out = glow(out, LX + 20, LY + 10, 7, "#ffe0b0", 1.3)
    out = lines(out, hanging(rnd, 700, 820, 140, 300, 34, near_light=(MX, MY + 60, 80)))
    out = lines(out, fern(rnd, 330, 480, 60, 0.55) + fern(rnd, 690, 356, 50, 0.5, -1) + fern(rnd, 120, 510, 64, 0.45)
                     + fern(rnd, 820, 340, 44, 0.55, -1))
    out = motes(out, rnd, 30, (620, 100, 900, 360), "#a8c0ff", 0.6)
    out = motes(out, rnd, 20, (120, 320, 360, 520), "#ffc080", 0.5)
    return vignette(out)


# ---------------------------------------------------------------- output
def save(out, name):
    im = Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").resize((W, H), Image.LANCZOS)
    im.save(os.path.join(OUT, name))
    return im


CAPTIONS = {
    "b": ("B  -  The arch gate", "The moonroot arch is the brightest shape; the path pulls the eye from the lantern to it.",
          "Frame roots are the darkest values. Eyeshine in the den under the right root foreshadows the Gloamjaw."),
    "c": ("C  -  Hall under the roots  (recommended)", "Vault ribs span the hall and recede into fog toward a far moonroot.",
          "Moonlight falls in shafts through the gaps. The Gloamjaw's lure glows in the left alcove, beside the path."),
    "d": ("D  -  Two lights", "Warm lantern (the player) lower left against the cool moonroot upper right.",
          "The Gloamjaw crouches on the dividing ridge; its lure is a false third light set between the true two."),
}


def sheet(ims):
    SW, SH = 1960, 1300
    out = Image.new("RGB", (SW, SH), (14, 14, 22))
    d = ImageDraw.Draw(out)
    try:
        fb, fs = ImageFont.truetype("arialbd.ttf", 22), ImageFont.truetype("arial.ttf", 16)
    except OSError:
        fb = fs = ImageFont.load_default()
    pos = {"b": (20, 20), "c": (1000, 20), "d": (20, 660)}
    for k, im in ims.items():
        x, y = pos[k]
        out.paste(im, (x, y))
        t, a, b = CAPTIONS[k]
        d.text((x, y + H + 8), t, font=fb, fill=(232, 234, 246))
        d.text((x, y + H + 36), a, font=fs, fill=(196, 200, 220))
        d.text((x, y + H + 56), b, font=fs, fill=(196, 200, 220))
    notes = ["MOONROOT DEEP  -  colour concepts of the value plans",
             "Painted with the form painter: roots are built volumes lit by",
             "the moon (cool, from above), the moonroot (cool, local) and",
             "the forager's lantern (warm, local).",
             "",
             "Shared rules (research rounds 1-5):",
             " - one focal light per frame; the frame edges stay darkest",
             " - values recede into blue fog with depth",
             " - placement follows ecology: ferns where light reaches,",
             "   rootlets hang in clumps, the den sits in deep shadow",
             " - the Gloamjaw is always foreshadowed before it is seen",
             "   (eyeshine, lure), never placed in the open",
             "",
             "The forager here is a placeholder silhouette; the approved",
             "Forager design is used in the real area render."]
    for i, t in enumerate(notes):
        d.text((1010, 680 + i * 30), t, font=fb if i == 0 else fs, fill=(232, 234, 246) if i == 0 else (196, 200, 220))
    out.save(os.path.join(OUT, "deep_concepts_sheet.png"))


def main():
    import sys
    os.makedirs(OUT, exist_ok=True)
    which = sys.argv[1:] or ["b", "c", "d"]
    fns = {"b": plan_b, "c": plan_c, "d": plan_d}
    ims = {}
    for k in which:
        ims[k] = save(fns[k](), f"deep_plan_{k}.png")
        print("plan", k, "done")
    if len(ims) == 3:
        sheet(ims)


if __name__ == "__main__":
    main()
