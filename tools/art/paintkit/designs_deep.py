"""B10 R-1: Moonroot Deep plant kit. Painted with Paintkit v2 at 2x, returned as (canvas, foot).
  moonroot_arch    LANDMARK: two vast pale roots arching overhead into a gate, glowing veins, a curtain of fine hanging roots
  giant_root       a moonroot breaching the floor in a low hump and diving back in, veins glowing
  braided_column   the "trees" of the Deep: a column of braided pale roots rising out of frame
  silver_fern      silver-blue fern with faintly glowing midribs
  violet_moss      domed violet moss cushions with pale tips
  sap_node         INGREDIENT: a root knuckle beaded with luminous moon-sap droplets
  pool_stones      flat pale stones that rim a moonpool
"""
from __future__ import annotations

import math
import random

import numpy as np

from paintkit import catmull as _cm
from paintkit2 import Canvas, catmull, ellipse_pts, rough, scallop_pts, tube_pts

ROOT = ("#6a6a7e", "#12122a", "#b8bcd4")
VEIN = dict(base="#cfe4ff", shadow="#4a6aa8", light="#ffffff", emit="#5a8aff")


def _veins(c, M, paths, clip, seed, w=2.2):
    """Glowing veins along root paths: broken into wandering segments of varying width (never a clean line)."""
    rnd = random.Random(seed)
    vs = []
    for i, p in enumerate(paths):
        cc = _cm(p, closed=False, samples=10)
        j = 0
        while j < len(cc) - 3:
            n = 3 + rnd.randrange(5)                       # segment length (points)
            seg = cc[j:j + n]
            off = (rnd.random() - 0.5) * 10
            pts = [(x + math.sin(k * 1.3 + i + j) * 3 + off * 0.3, y - 3 + off + math.cos(k * 0.9 + j) * 2.5) for k, (x, y) in enumerate(seg)]
            if len(pts) >= 2:
                ww = w * (0.5 + rnd.random() * 0.8)
                vs.append(M(tube_pts(pts, [ww * 0.5] + [ww] * (len(pts) - 2) + [0.4])))
            if rnd.random() < 0.35 and len(pts) > 1:      # a short side branch
                x, y = pts[-1]
                sd = 1 if rnd.random() < 0.5 else -1
                vs.append(M(tube_pts([(x, y), (x + sd * 6, y + 5), (x + sd * 9, y + 10)], [w * 0.5, w * 0.35, 0.3])))
            j += n + 1 + rnd.randrange(4)                  # gap
    c.paint2(c.union(*vs) * clip, "flesh", thickness=1.4, cast=0, accents=0, detail=0, ink=0.0, rim=False, seed=seed,
             base="#a8c4f0", shadow="#3a5a98", light="#e8f2ff", emit="#4a74e0")


def moonroot_arch(scale=1.0, seed=3001):
    c = Canvas(680, 560, scale, seed=seed)
    M = c.mask
    rnd = random.Random(seed)
    G = 530
    left = [(110, G), (96, G - 160), (150, G - 330), (280, G - 440), (400, G - 452)]
    right = [(590, G), (612, G - 150), (560, G - 320), (470, G - 420), (380, G - 450)]
    ml = M(rough(tube_pts(left, [110, 92, 74, 60, 50]), 3.0, seed, freq=6))
    mr = M(rough(tube_pts(right, [100, 86, 70, 58, 50]), 3.0, seed + 1, freq=6))
    feet = []
    for i, (fx, sd) in enumerate(((110, -1), (110, 1), (590, -1), (590, 1))):
        feet.append(M(rough(tube_pts([(fx, G - 40), (fx + sd * 50, G - 6), (fx + sd * 90, G + 6)], [60, 30, 8]), 1.6, i)))
    knobs = []
    for side in (left, right):
        cc = _cm(side, closed=False, samples=6)
        for k in range(5):
            x, y = cc[int((0.15 + k * 0.17) * (len(cc) - 1))]
            knobs.append(M(rough(ellipse_pts(x + (rnd.random() - 0.5) * 30, y + (rnd.random() - 0.5) * 20, 26 + rnd.random() * 14,
                                             18 + rnd.random() * 10, seed=k), 3, k)))
            if k % 2 == 0:   # rootlet curling off the leg
                sd = 1 if x > 350 else -1
                knobs.append(M(tube_pts([(x, y), (x + sd * 40, y + 20), (x + sd * 56, y + 50)], [14, 8, 2])))
    allm = c.union(ml, mr, *feet, *knobs)
    c.paint2(allm, "bark", base=ROOT[0], shadow=ROOT[1], light=ROOT[2], thickness=60, flow="contour", seed=seed, rim="#a8c8ff")
    c.scumble(allm * (np.arange(c.H)[:, None] > (G - 70) * c.s), "#4a3a72", 0.55, 3, 4, 0.7, seed=9)
    for k in range(40):   # braided strand grooves along the arch
        t = k / 40
        side = left if k % 2 == 0 else right
        cc = _cm(side, closed=False, samples=6)
        x, y = cc[int(t * (len(cc) - 1))]
        c.stroke([(x - 30, y + 10), (x, y - 4), (x + 30, y - 12)], 2.4, "#0c0c1e", 0.45, clip=allm)
    _veins(c, M, [left, right] + [[(fx, G - 40), (fx + sd * 50, G - 6), (fx + sd * 90, G + 6)] for fx, sd in
                                  ((110, -1), (110, 1), (590, -1), (590, 1))], allm, seed + 5, w=3.0)
    curtain = []
    for k in range(44):   # fine roots hanging from the arch's underside
        x = 190 + k * 7.2 + rnd.random() * 4
        y0 = G - 420 + abs(x - 390) ** 1.6 * 0.012
        L = 60 + rnd.random() * 150 - abs(x - 390) * 0.25
        pts = [(x + math.sin(j * 0.8 + k) * 2.5, y0 + j * L / 5) for j in range(6)]
        curtain.append(M(tube_pts(pts, [3.4, 3, 2.6, 2, 1.4, 0.6])))
    cm_ = c.union(*curtain)
    c.paint2(cm_, "bark", base="#8a8aa0", shadow="#1a1a34", light="#d8dcf0", thickness=2, flow="angle", flow_angle=90, seed=seed + 9,
             ink=0.35, cast=0)
    c.silhouette(1.5)
    c.finish(0.05, 0.06)
    return c, (350, G)


def giant_root(scale=1.0, seed=3011, w=420, h=170):
    c = Canvas(w + 40, h + 60, scale, seed=seed)
    M = c.mask
    G = h + 40
    path = [(20, G + 4), (w * 0.2, G - h * 0.7), (w * 0.5, G - h), (w * 0.8, G - h * 0.6), (w + 20, G + 4)]
    m = M(rough(tube_pts(path, [40, 58, 64, 54, 36]), 2.4, seed, freq=6))
    c.paint2(m, "bark", base=ROOT[0], shadow=ROOT[1], light=ROOT[2], thickness=40, seed=seed, rim="#a8c8ff")
    rnd = random.Random(seed)
    for k in range(18):
        cc = _cm(path, closed=False, samples=6)
        x, y = cc[int(k / 18 * (len(cc) - 1))]
        c.stroke([(x - 10, y + 22), (x + 6, y - 22)], 2.0, "#0c0c1e", 0.45, clip=m)
    _veins(c, M, [path], m, seed + 3, w=2.6)
    c.scumble(m * (np.arange(c.H)[:, None] > (G - 30) * c.s), "#4a3a6a", 0.5, 3, 4, 0.6, seed=3)   # violet moss at the soil line
    c.silhouette(1.4)
    c.finish(0.05, 0.06)
    return c, ((w + 40) / 2, G)


def braided_column(scale=1.0, seed=3021):
    c = Canvas(260, 600, scale, seed=seed)
    M = c.mask
    rnd = random.Random(seed)
    G = 580
    strands, paths = [], []
    for s_ in range(4):   # strands twisting round each other
        ph = s_ * math.pi / 2
        p = [(130 + math.sin(j * 0.55 + ph) * (22 - j * 0.8), G - j * 46) for j in range(13)]
        p[0] = (130 + math.sin(ph) * 50, G)
        paths.append(p)
        strands.append(M(rough(tube_pts(p, [40 - j * 1.2 for j in range(13)]), 1.4, s_)))
    for k, sd in enumerate((-1, 1, -1, 1)):   # flaring feet
        p = [(130 + sd * 20, G - 40), (130 + sd * 70, G - 6), (130 + sd * (100 + k * 6), G + 4)]
        paths.append(p)
        strands.append(M(rough(tube_pts(p, [34, 16, 4]), 1.2, 10 + k)))
    for i, st in enumerate(strands):
        c.paint2(st, "bark", base=ROOT[0], shadow=ROOT[1], light=ROOT[2], thickness=22, flow="angle", flow_angle=-70 + i * 20,
                 seed=seed + i, rim="#a8c8ff")
    _veins(c, M, paths[:2], c.union(*strands), seed + 7, w=2.2)
    c.silhouette(1.4)
    c.finish(0.05, 0.06)
    return c, (130, G)


def silver_fern(scale=1.0, seed=3031):
    c = Canvas(170, 120, scale, seed=seed)
    M = c.mask
    rnd = random.Random(seed)
    G = 112
    ribs = []
    for k in range(7):
        a = math.pi * (0.12 + 0.76 * k / 6) + (rnd.random() - 0.5) * 0.15
        L = 60 + rnd.random() * 26 - abs(k - 3) * 4
        p0 = (85, G)
        p1 = (85 - math.cos(a) * L * 0.55, G - math.sin(a) * L * 0.85)
        p2 = (85 - math.cos(a) * L, G - math.sin(a) * L * 0.55)
        ribs.append([p0, p1, p2])
        cc = _cm([p0, p1, p2], closed=False, samples=6)
        for j in range(2, len(cc) - 1):   # pinnae
            x, y = cc[j]
            t = j / len(cc)
            ln = 11 * (1 - t * 0.7)
            for sd in (-1, 1):
                c.stroke([(x, y), (x + sd * ln * 0.6 - math.cos(a) * 2, y - ln * 0.5), (x + sd * ln, y - ln * 0.2)], 3.2,
                         ("#7a8ab0", "#9aaad0", "#5a6a94")[(j + k) % 3], 0.9, taper=(0.4, 1, 0.1))
    c.paint2(c.union(*[M(tube_pts(r, [2.0, 1.4, 0.4])) for r in ribs]), "flesh", thickness=1.2, cast=0, accents=0, detail=0, ink=0.2,
             rim=False, seed=seed, base="#cfe0ff", shadow="#4a5a8a", light="#ffffff", emit="#3a5ac8")
    c.silhouette(0.9)
    c.finish(0.04, 0.05)
    return c, (85, G)


def violet_moss(scale=1.0, seed=3041, n=3):
    c = Canvas(130, 76, scale, seed=seed)
    M = c.mask
    rnd = random.Random(seed)
    for i in range(n):
        x, y = 32 + i * 30 + rnd.random() * 8, 56 - (i % 2) * 8
        rx, ry = 24 - i * 3 + rnd.random() * 4, 15 - i + rnd.random() * 3
        cu = M(scallop_pts(x, y, rx, ry, bumps=12, depth=0.08, seed=seed + i))
        c.paint2(cu, "moss", base="#4a3a72", shadow="#0e0a22", light="#9a8ad0", thickness=ry * 1.2, seed=seed + i, ink=0.5, rim="#b0c0ff")
        for k in range(16):
            px, py = x + (rnd.random() - 0.5) * rx * 1.6, y + (rnd.random() - 0.6) * ry * 1.2
            c.stroke([(px, py), (px + 0.4, py - 2.6)], 0.7, "#d8d0ff", 0.6, clip=cu, taper=(1, 0.2))
    c.silhouette(1.0)
    c.finish(0.04, 0.05)
    return c, (65, 66)


def sap_node(scale=1.0, seed=3051):
    c = Canvas(150, 120, scale, seed=seed)
    M = c.mask
    rnd = random.Random(seed)
    G = 104
    knuckle = M(rough(catmull([(30, G), (40, G - 30), (66, G - 52), (96, G - 50), (118, G - 26), (124, G), (76, G + 8)], True, 10), 2, seed))
    c.paint2(knuckle, "bark", base=ROOT[0], shadow=ROOT[1], light=ROOT[2], thickness=30, seed=seed, rim="#a8c8ff")
    for k, sd in enumerate((-1, 1)):
        c.paint2(M(rough(tube_pts([(76 + sd * 40, G - 8), (76 + sd * 62, G + 2), (76 + sd * 74, G + 6)], [20, 10, 3]), 1, k)), "bark",
                 base=ROOT[0], shadow=ROOT[1], light=ROOT[2], thickness=10, seed=seed + 1 + k)
    drops = []
    for k in range(9):   # luminous sap beading from cracks
        x, y = 50 + rnd.random() * 56, G - 46 + rnd.random() * 34
        r = 2.4 + rnd.random() * 2.2
        drops.append(M(ellipse_pts(x, y + r * 0.3, r, r * 1.25, seed=k)))
        c.stroke([(x, y - r * 2.6), (x + 0.5, y - r)], 1.0, "#1a1a30", 0.6, clip=knuckle)
    c.paint2(c.union(*drops), "glass", base="#d8e6ff", shadow="#5a6ab0", light="#ffffff", emit="#6a9aff", thickness=3, cast=0, accents=0,
             detail=0.3, ink=0.35, rim=False, seed=seed + 20)
    c.silhouette(1.0)
    c.finish(0.04, 0.05)
    return c, (76, G)


def pool_stones(scale=1.0, seed=3061, n=5, w=200):
    c = Canvas(w + 40, 80, scale, seed=seed)
    M = c.mask
    rnd = random.Random(seed)
    for i in range(n):
        x = 30 + i * (w / n) + rnd.random() * 10
        rx, ry = 16 + rnd.random() * 10, 7 + rnd.random() * 4
        st = M(rough(ellipse_pts(x, 50, rx, ry, seed=seed + i), 1.2, i))
        c.paint2(st, "stone", base="#6a6a80", shadow="#16162a", light="#c0c4dc", thickness=ry, seed=seed + i, rim="#b0c8ff")
        c.scumble(st * (np.arange(c.H)[:, None] < 48 * c.s), "#5a4a8a", 0.5, 2, 3, 0.6, seed=i)
    c.silhouette(1.0)
    c.finish(0.04, 0.05)
    return c, ((w + 40) / 2, 56)
