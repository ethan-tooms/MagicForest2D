"""B10 R-1: Mirror Fen plant kit. Painted with Paintkit v2 at 2x, returned as (canvas, foot) like designs2 / designs3.
  mirror_reeds    clump of tall pale reeds, some with silver seed heads, standing in water
  moonlily        lily pads with notched rims and 0-2 glowing moon-white blooms (sits on the water)
  stilt_tree      pale fen tree raised on arching stilt roots, sparse drooping crown
  drowned_snag    bleached dead trunk with a broken top and a dark waterline
  hummock         moss island with grass tufts and pale flowers
  fenpearl_rice   INGREDIENT: fine arching stems with drooping heads of pearly, softly glowing grains
  drowned_willow  LANDMARK: great willow with its roots arching into the water; root tips and strand tips glow
"""
from __future__ import annotations

import math
import random

import numpy as np

from paintkit2 import Canvas, catmull, ellipse_pts, rough, scallop_pts, tube_pts

PALE_BARK = ("#5e6862", "#141a20", "#a8b4aa")


def _blade(c, M, x0, y0, h, lean, w, seed, col=("#7e8e70", "#18221e", "#c8d4b0")):
    pts = [(x0, y0), (x0 + lean * 0.3, y0 - h * 0.5), (x0 + lean, y0 - h)]
    c.paint2(M(tube_pts(pts, [w, w * 0.7, 0.6])), "straw", base=col[0], shadow=col[1], light=col[2], thickness=2,
             seed=seed, ink=0.45, cast=0.4, rim="#a8c8e0")
    return pts[-1]


def mirror_reeds(scale=1.0, seed=1001, n=26, heads=5):
    c = Canvas(130, 210, scale, seed=seed)
    M = c.mask
    rnd = random.Random(seed)
    G = 198
    c.flat(M(ellipse_pts(65, G, 30, 7, seed=seed)), "#0a1216", 0.55)     # wet base
    tips = []
    order = sorted(range(n), key=lambda k: rnd.random())
    for k in order:
        x0 = 44 + rnd.random() * 42
        h = 90 + rnd.random() * 95
        lean = (x0 - 65) * 0.8 + (rnd.random() - 0.5) * 30
        tone = (("#7e8e70", "#18221e", "#c8d4b0"), ("#6a7e62", "#121c18", "#aac498"), ("#9a9a78", "#22261e", "#dcdcbc"))[k % 3]
        tips.append((_blade(c, M, x0, G, h, lean, 3.6 + rnd.random() * 2.4, seed + k, tone), h))
    for k in range(9):   # flat ribbon leaves bending out of the clump
        x0 = 50 + rnd.random() * 30
        sd = -1 if x0 < 65 else 1
        h = 50 + rnd.random() * 60
        pts = [(x0, G), (x0 + sd * 8, G - h * 0.7), (x0 + sd * (26 + rnd.random() * 16), G - h * 0.75 + 18)]
        c.paint2(M(tube_pts(pts, [5, 4, 0.6])), "leaf", base="#5a7454", shadow="#101a14", light="#a0bc8a", thickness=2,
                 seed=seed + 80 + k, ink=0.45, cast=0.3, rim="#a8c8e0")
    for k, ((tx, ty), h) in enumerate(sorted(tips, key=lambda t: -t[1])[:heads]):   # silver seed heads on the tallest
        hd = M(rough(ellipse_pts(tx, ty + 12, 3.6, 13, rot=0.05, seed=k), 0.6, k))
        c.paint2(hd, "wool", base="#a8acb8", shadow="#2a2e3a", light="#eef2ff", thickness=3, seed=seed + 50 + k, rim="#c8e0ff")
    c.silhouette(1.0)
    c.finish(0.04, 0.05)
    return c, (65, G)


def _pad_pts(x, y, r, notch, seed):
    """Lily pad: flattened circle (dimetric 2:1) with a wedge cut toward its centre."""
    pts = []
    for i in range(36):
        a = notch + 0.35 + i / 35 * (math.tau - 0.7)
        pts.append((x + math.cos(a) * r, y + math.sin(a) * r * 0.46))
    pts.append((x, y))
    return rough(pts, r * 0.04, seed)


def _bloom(c, M, x, y, r, seed):
    rnd = random.Random(seed)
    for ring, (rr, n, col) in enumerate(((r, 8, ("#d8e8f8", "#5a7a9a", "#ffffff")), (r * 0.62, 6, ("#e8f6ff", "#6a8aa8", "#ffffff")))):
        for i in range(n):
            a = i / n * math.tau + ring * 0.4 + rnd.random() * 0.2
            px, py = x + math.cos(a) * rr * 0.55, y + math.sin(a) * rr * 0.28 - rr * 0.25 * ring
            pet = M(ellipse_pts(px, py - rr * 0.15, rr * 0.34, rr * 0.5, rot=a + math.pi / 2, seed=i))
            c.paint2(pet, "flesh", base=col[0], shadow=col[1], light=col[2], thickness=2, emit="#8fe0f0", cast=0,
                     accents=0, detail=0.4, ink=0.35, rim=False, seed=seed + ring * 10 + i)
    c.dot(x, y - r * 0.35, r * 0.18, "#e8fff0", 1.0)


def moonlily(scale=1.0, seed=1011, n=4, blooms=1):
    c = Canvas(280, 130, scale, seed=seed)
    M = c.mask
    rnd = random.Random(seed)
    pads = [(70 + rnd.random() * 140, 60 + rnd.random() * 36, 26 + rnd.random() * 16) for _ in range(n)]
    for i, (x, y, r) in enumerate(sorted(pads, key=lambda p: p[1])):
        notch = rnd.random() * math.tau
        pm = M(_pad_pts(x, y, r, notch, seed + i))
        c.paint2(pm, "leaf", base="#2c5646", shadow="#0a181a", light="#74a476", thickness=2.5, seed=seed + i, rim="#9ad8e8", ink=0.6)
        for k in range(6):   # radial veins
            a = notch + 0.5 + k / 6 * (math.tau - 1.0)
            c.stroke([(x, y), (x + math.cos(a) * r * 0.85, y + math.sin(a) * r * 0.4)], 0.7, "#163028", 0.5, clip=pm)
    for b in range(blooms):
        x, y, r = pads[b]
        _bloom(c, M, x + 2, y - 2, 16 + rnd.random() * 5, seed + 30 + b)
    c.silhouette(0.9)
    c.finish(0.04, 0.05)
    return c, (140, 92)


def stilt_tree(scale=1.0, seed=1021):
    c = Canvas(320, 540, scale, seed=seed)
    M = c.mask
    rnd = random.Random(seed)
    G, base_y = 516, 440
    roots = []
    for i, gx in enumerate((70, 96, 120, 146, 176, 204, 228, 252)):
        mid = ((gx + 160) / 2 + (rnd.random() - 0.5) * 14, base_y + 8 - abs(gx - 160) * 0.05)
        roots.append(M(rough(tube_pts([(160 + (gx - 160) * 0.2, base_y - 10), mid, (gx, G - (i % 3) * 5)], [24, 16, 9]), 0.8, i)))
    c.paint2(c.union(*roots), "bark", base=PALE_BARK[0], shadow=PALE_BARK[1], light=PALE_BARK[2], thickness=8, seed=seed,
             rim="#9ac8e0")
    tp = [(160, base_y), (152, 350), (166, 260), (156, 180), (168, 120)]
    trunk = M(rough(tube_pts(tp, [62, 52, 44, 34, 20]), 1.6, seed))
    c.paint2(trunk, "bark", base=PALE_BARK[0], shadow=PALE_BARK[1], light=PALE_BARK[2], thickness=20, flow="angle",
             flow_angle=-88, seed=seed + 3, rim="#9ac8e0")
    for k in range(14):   # pale lenticel marks
        y = 120 + k * 20
        c.stroke([(150 + rnd.random() * 14, y), (158 + rnd.random() * 10, y + 1)], 1.4, "#d0dccc", 0.5, clip=trunk)
    c.scumble(c.union(*roots) * (np.arange(c.H)[:, None] > (G - 50) * c.s), "#2e4a3a", 0.6, 3, 4, 0.7, seed=2)   # waterline algae
    for i, (x, y, rx, ry) in enumerate(((96, 150, 70, 36), (232, 146, 74, 38), (110, 104, 84, 42), (214, 96, 88, 42),
                                        (164, 64, 90, 44), (162, 130, 70, 34))):
        cl = M(scallop_pts(x, y, rx, ry, bumps=10, depth=0.22, seed=seed + i))
        c.paint2(cl, "foliage", base="#2a443c", shadow="#08100e", light="#5a7e66", thickness=22, seed=seed + 10 + i, rim="#7ab0c0")
    for k in range(22):   # short drooping twig-strands
        x = 40 + k * 11 + rnd.random() * 5
        y0 = 150 + math.sin(k) * 16
        L = 30 + rnd.random() * 50
        pts = [(x + math.sin(j + k) * 2, y0 + j * L / 4) for j in range(5)]
        c.paint2(M(tube_pts(pts, [4, 3.5, 3, 2, 0.8])), "moss", base="#46624e", shadow="#0e1a16", light="#88a88a", thickness=2,
                 flow="angle", flow_angle=90, seed=seed + 30 + k, ink=0.4, cast=0)
    c.silhouette(1.3)
    c.finish(0.05, 0.06)
    return c, (160, G)


def drowned_snag(scale=1.0, seed=1031):
    c = Canvas(210, 380, scale, seed=seed)
    M = c.mask
    rnd = random.Random(seed)
    G = 360
    trunk = M(rough(catmull([(74, G), (80, 260), (88, 160), (80, 96), (92, 70), (100, 88), (110, 58), (116, 92), (122, 150),
                             (126, 260), (136, G), (104, G + 8)], True, 8), 1.6, seed, freq=6))
    branches = [M(tube_pts([(86, 170), (50, 130), (30, 120)], [12, 6, 2])), M(tube_pts([(120, 200), (160, 160), (176, 168)], [12, 6, 2])),
                M(tube_pts([(112, 120), (140, 96)], [8, 2]))]
    allm = c.union(trunk, *branches)
    c.paint2(allm, "wood", base="#7e7a78", shadow="#1c1a24", light="#d0ccc6", thickness=22, flow="angle", flow_angle=-86,
             seed=seed, rim="#b8d0f0")
    for k in range(16):   # weathered grain: dark split lines with a pale lip
        x = 80 + k * 3.2 + rnd.random() * 3
        y1 = 80 + rnd.random() * 90
        c.line([(x, G - 6), (x + rnd.random() * 6 - 3, (G + y1) / 2), (x + rnd.random() * 8 - 4, y1)], 1.0 + rnd.random() * 0.8,
               alpha=0.55, clip=trunk)
        c.stroke([(x + 1.2, G - 8), (x + 1.2 + rnd.random() * 4 - 2, y1 + 10)], 0.8, "#e4e0d8", 0.3, clip=trunk)
    for k, (kx, ky) in enumerate(((96, 230), (112, 180), (90, 290))):   # knots
        km = M(ellipse_pts(kx, ky, 6, 9, seed=k))
        c.paint2(km, "wood", base="#3a3438", shadow="#0e0c12", light="#8a8080", thickness=4, seed=seed + 60 + k, cast=0.5)
    sad = M(rough(catmull([(78, 176), (90, 160), (112, 166), (126, 180), (104, 188)], True, 8), 1.2, 4))
    c.paint2(sad * allm, "moss", base="#3e6a4a", shadow="#0c1a16", light="#9cc08a", thickness=6, seed=seed + 70, ink=0.4)
    wl = allm * (np.arange(c.H)[:, None] > (G - 26) * c.s)
    c.glaze(wl, "#1a2420", 0.7, 2.0, mode="mix")                  # dark waterline
    c.scumble(allm * (np.arange(c.H)[:, None] > (G - 60) * c.s), "#3e5a46", 0.5, 2.6, 3, 0.6, seed=3)
    c.silhouette(1.2)
    c.finish(0.05, 0.06)
    return c, (105, G)


def hummock(scale=1.0, seed=1041):
    c = Canvas(170, 90, scale, seed=seed)
    M = c.mask
    rnd = random.Random(seed)
    G = 72
    mound = M(rough(catmull([(22, G - 4), (34, G - 26), (62, G - 40), (100, G - 42), (132, G - 30), (150, G - 6), (85, G + 4)],
                            True, 8), 1.6, seed, freq=7))
    c.paint2(mound, "moss", base="#3a6a4c", shadow="#0c1a18", light="#9cc08a", thickness=20, seed=seed, ink=0.5, rim="#8ac0d0")
    c.glaze(mound * M(ellipse_pts(72, G - 20, 38, 9, seed=1)), "#c8e09a", 0.3, 1.0, mode="mix")
    for t in range(11):
        x = 34 + rnd.random() * 104
        for k in range(8):
            dx = (rnd.random() - 0.5) * 12
            hh = 10 + rnd.random() * 14
            gy0 = G - 8 - 34 * math.sin(min(1.0, max(0.0, (x - 22) / 128)) * math.pi)
            c.stroke([(x + dx * 0.3, gy0), (x + dx, gy0 - hh * 0.6), (x + dx * 1.3, gy0 - hh)], 1.3,
                     ("#7aa070", "#a8c088", "#5a8058")[k % 3], 0.9, taper=(1, 0.6, 0.05))
    for k in range(7):
        c.dot(46 + rnd.random() * 80, G - 18 - rnd.random() * 10, 1.4, ("#e8f0ff", "#c8e8ff")[k % 2], 1.0)
    c.silhouette(1.0)
    c.finish(0.04, 0.05)
    return c, (85, G)


def fenpearl_rice(scale=1.0, seed=1051, n=7):
    c = Canvas(120, 120, scale, seed=seed)
    M = c.mask
    rnd = random.Random(seed)
    G = 108
    beads = []
    for k in range(n):
        x0 = 44 + rnd.random() * 32
        h = 46 + rnd.random() * 40
        side = 1 if rnd.random() < 0.5 else -1
        pts = [(x0, G), (x0 + side * 6, G - h * 0.7), (x0 + side * (18 + rnd.random() * 10), G - h + 10)]
        c.paint2(M(tube_pts(pts, [2.2, 1.6, 0.8])), "straw", base="#7e9068", shadow="#1a2418", light="#c8d8a8", thickness=1.5,
                 seed=seed + k, ink=0.4, cast=0)
        nb = 7 + rnd.randrange(5)
        for j in range(nb):   # drooping head: grains strung along an arc bending down from the stem tip
            t = j / nb
            a = -0.3 + t * 1.9
            bx = pts[2][0] + side * math.cos(a) * 12 * t * 1.6
            by = pts[2][1] + math.sin(a) * 14 * t + t * 4
            for e in (-1, 1):
                beads.append(M(ellipse_pts(bx + e * 1.6, by + e * 0.8, 1.5, 1.9, seed=k * 10 + j + e)))
        for j in range(2):   # a blade leaf
            lx = x0 + (rnd.random() - 0.5) * 6
            c.stroke([(lx, G), (lx - side * 10, G - 24), (lx - side * 22, G - 30)], 2.4, "#5e7a54", 0.85, taper=(1, 0.8, 0.05))
    c.paint2(c.union(*beads), "glass", base="#cfe2dc", shadow="#4a6a70", light="#f4fffc", thickness=2, emit="#3a9a96",
             cast=0, accents=0, detail=0.3, ink=0.3, rim=False, seed=seed + 99)
    c.silhouette(0.8)
    c.finish(0.04, 0.05)
    return c, (60, G)


def drowned_willow(scale=1.0, seed=1061):
    c = Canvas(560, 560, scale, seed=seed)
    M = c.mask
    rnd = random.Random(seed)
    G = 530
    roots, paths = [], []
    for i, (ex, ey) in enumerate(((40, G - 6), (110, G + 4), (190, G + 10), (360, G + 10), (440, G + 2), (520, G - 8))):
        mid = ((ex + 280) / 2, G - 70 - rnd.random() * 30)
        path = [(280 + (ex - 280) * 0.15, G - 110), mid, (ex, ey)]
        paths.append(path)
        roots.append(M(rough(tube_pts(path, [36, 22, 8]), 1.0, i)))
    rm = c.union(*roots)
    c.paint2(rm, "bark", base="#4e4a54", shadow="#120e1a", light="#8a8296", thickness=14, seed=seed, rim="#9ad8e8")
    veins = []
    for i, path in enumerate(paths):   # glowing veins running along the top of each root arch
        vp = [(x, y - 6 + j * 2) for j, (x, y) in enumerate(path)]
        veins.append(M(tube_pts(vp, [2.4, 1.8, 0.6])))
    c.paint2(c.union(*veins) * rm, "flesh", base="#c8fff4", shadow="#3a7a7a", light="#ffffff", thickness=1.5, emit="#7ae8dc",
             cast=0, accents=0, detail=0, ink=0.2, rim=False, seed=seed + 7)
    tp = [(280, G - 100), (268, G - 200), (288, G - 290), (322, G - 350), (372, G - 380)]
    trunk = M(rough(tube_pts(tp, [92, 74, 58, 42, 24]), 2.4, seed))
    limb = M(rough(tube_pts([(276, G - 260), (210, G - 330), (150, G - 352)], [36, 22, 10]), 1.4, 2))
    c.paint2(c.union(trunk, limb), "bark", base="#4a3e4c", shadow="#120a18", light="#7e6c80", thickness=30, seed=seed + 3,
             rim="#9ad8e8")
    for i, (x, y, rx, ry) in enumerate(((190, 160, 120, 54), (330, 140, 130, 58), (260, 104, 120, 50), (420, 186, 80, 40))):
        cl = M(scallop_pts(x, y, rx, ry, bumps=11, depth=0.2, seed=seed + i))
        c.paint2(cl, "foliage", base="#20362e", shadow="#070c10", light="#46685a", thickness=24, seed=seed + 10 + i, rim="#7ab8c8")
    for k in range(52):   # strand curtain, tips glow moon-white
        x = 70 + k * 8.6 + rnd.random() * 5
        y0 = 150 + math.sin(k * 0.6) * 26 + rnd.random() * 10
        L = 110 + rnd.random() * 170 - abs(k - 26) * 3.2
        amp = 4 + rnd.random() * 6
        pts = [(x + math.sin(j * 0.8 + k * 1.7) * amp + j * (k - 26) * 0.25, y0 + j * L / 6) for j in range(7)]
        wd = 5 + rnd.random() * 4
        st = M(tube_pts(pts, [wd, wd * 0.95, wd * 0.85, wd * 0.7, wd * 0.5, wd * 0.3, 0.8]))
        c.paint2(st, "moss", base="#4a6a5a", shadow="#101c1c", light="#8ab096",
                 thickness=2.5, flow="angle", flow_angle=90, seed=seed + 20 + k, ink=0.4, cast=0)
        for j in range(1, 6):   # small leaf dabs breaking the outline
            lx, ly = pts[j]
            c.stroke([(lx, ly), (lx + (rnd.random() - 0.5) * 8, ly + 5)], 3.0, ("#5a7e68", "#3a5648")[j % 2], 0.8, taper=(0.3, 1, 0.1))
        tip = M(ellipse_pts(pts[-1][0], pts[-1][1] - 3, 2.6, 4.6, seed=k))
        c.paint2(tip, "flesh", base="#d8fff6", shadow="#4a8a8a", light="#ffffff", thickness=2, emit="#9ff0e6", cast=0, accents=0,
                 rim=False, detail=0, ink=0.3)
    c.silhouette(1.4)
    c.finish(0.05, 0.06)
    return c, (280, G)
