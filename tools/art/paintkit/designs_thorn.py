"""B10 R-1: Thornwood plant kit. Painted with Paintkit v2 at 2x, returned as (canvas, foot).
  thorn_thicket   dense mound of interwoven thorny canes with plum leaves, taller than the forager (an occluder)
  thorn_tree      twisted rust-dark tree with angular thorned branches and sparse plum-crimson foliage
  plum_shrub      rounded shrub of plum and crimson leaves
  thorn_log       fallen log wrapped in thorny canes
  thornberry      INGREDIENT: low arching canes with clusters of glossy, faintly glowing magenta berries
  antler_stone    LANDMARK: lichen-rusted standing stone hung with pale antlers on cords, a ring of canes at its foot
Colours stay off amber (reserved for "you can interact", D-039): plums, crimsons, rust-browns and bone.
"""
from __future__ import annotations

import math
import random

import numpy as np

from designs3 import _leaf_strokes
from paintkit2 import Canvas, catmull, ellipse_pts, rough, scallop_pts, tube_pts

CANE = ("#4a2a36", "#140810", "#8a5a66")
RUST = ("#3e2c30", "#0e080c", "#76585a")
LEAVES = ("#5a2440", "#7a3048", "#3e1a30", "#9a4a5e", "#4a2a3a")
THORN = "#e8d8c8"


def _cane(c, M, pts, w, seed, thorns=6, rnd=None):
    m = M(tube_pts(pts, [w, w * 0.75, w * 0.3]))
    c.paint2(m, "wood", base=CANE[0], shadow=CANE[1], light=CANE[2], thickness=2, seed=seed, ink=0.6, cast=0.5, rim="#a8a0d8")
    cc = __import__("paintkit").catmull(pts, closed=False, samples=6)
    for j in range(thorns):
        t = (j + 0.5) / thorns
        x, y = cc[int(t * (len(cc) - 1))]
        sd = 1 if j % 2 else -1
        c.stroke([(x, y), (x + sd * 3.6, y - 3.2)], 1.0, THORN, 0.85, taper=(1, 0.05))
    return m


def thorn_thicket(scale=1.0, seed=2001, w=300, h=280):
    """A dome of wide arching canes (bramble habit): each cane rises from the middle, arches outward and touches down
    again; leaves cluster along the upper arcs. Back canes, then the leaf mass, then front canes."""
    c = Canvas(w + 40, h + 40, scale, seed=seed)
    M = c.mask
    rnd = random.Random(seed)
    G = h + 22
    cx = (w + 40) / 2
    lo, hi = 10, w + 30

    def arc(front):
        x0 = cx + (rnd.random() - 0.5) * w * 0.45
        sd = (1 if x0 > cx else -1) * (1 if rnd.random() < 0.75 else -1)
        ax = x0 + sd * w * (0.12 + rnd.random() * 0.2)
        ay = G - h * (0.45 + rnd.random() * 0.55)
        tx = min(hi, max(lo, ax + sd * w * (0.12 + rnd.random() * 0.22)))
        ty = G - h * rnd.random() * 0.3 - (0 if front else 10)
        return [(x0, G), ((x0 + ax) / 2 - sd * 6, (G + ay) / 2 - h * 0.12), (ax, ay), ((ax + tx) / 2 + sd * 6, (ay + ty) / 2 - h * 0.06), (tx, ty)]

    back = [arc(False) for _ in range(int(w / 14))]
    for k, pts in enumerate(back):
        _cane(c, M, pts, 5.5 + rnd.random() * 2.5, seed + k, thorns=10)
    clusters = []
    for k, pts in enumerate(back + [arc(False) for _ in range(int(w / 30))]):
        for j in (1, 2, 3):
            x, y = pts[j]
            if rnd.random() < 0.85:
                clusters.append(M(rough(scallop_pts(x + (rnd.random() - 0.5) * 12, y + 8, 22 + rnd.random() * 18, 14 + rnd.random() * 10,
                                                    bumps=8, depth=0.3, seed=seed + k * 5 + j), 3, k + j, freq=8)))
    low = M(rough(catmull([(cx - w * 0.42, G), (cx - w * 0.3, G - h * 0.35), (cx, G - h * 0.45), (cx + w * 0.3, G - h * 0.35),
                           (cx + w * 0.42, G), (cx, G + 6)], True, 8), 6, seed, freq=7))
    body = c.union(low, *clusters)
    c.paint2(body, "foliage", base="#3a1a2c", shadow="#0a0408", light="#6e2e46", thickness=40, seed=seed, rim="#9a8ac8", ink=0.5)
    _leaf_strokes(c, body, int(w * h / 55), 10, ["#4a1e34", "#5e2640", "#2a1020", "#7a3048", "#3a1a2c"], seed + 1, droop=0.25)
    for k in range(int(w / 20)):
        _cane(c, M, arc(True), 5.0 + rnd.random() * 2.0, seed + 300 + k, thorns=10)
    c.silhouette(1.4)
    c.finish(0.05, 0.06)
    return c, (cx, G)


def thorn_tree(scale=1.0, seed=2011):
    c = Canvas(340, 540, scale, seed=seed)
    M = c.mask
    rnd = random.Random(seed)
    G = 520
    for i, r in enumerate([[(160, G - 10), (110, G + 4), (70, G + 10)], [(186, G - 8), (236, G + 6), (270, G + 8)]]):
        c.paint2(M(rough(tube_pts(r, [32, 16, 4]), 1.2, i)), "bark", base=RUST[0], shadow=RUST[1], light=RUST[2], thickness=9, seed=seed + i)
    tp = [(172, G), (160, G - 100), (184, G - 200), (162, G - 290), (186, G - 370), (176, G - 430)]
    trunk = M(rough(tube_pts(tp, [62, 50, 42, 34, 24, 12]), 2.4, seed, freq=7))
    limbs = []
    for k, (j, sd, L) in enumerate(((2, -1, 110), (3, 1, 120), (4, -1, 90), (4, 1, 80), (5, -1, 60))):
        x0, y0 = tp[j]
        p1 = (x0 + sd * L * 0.5, y0 - L * 0.35)
        p2 = (x0 + sd * L, y0 - L * 0.2 - rnd.random() * 30)
        limbs.append((x0, y0, p1, p2, sd))
    lm = [M(rough(tube_pts([(x0, y0), p1, p2], [18, 10, 2]), 0.8, k)) for k, (x0, y0, p1, p2, sd) in enumerate(limbs)]
    c.paint2(c.union(trunk, *lm), "bark", base=RUST[0], shadow=RUST[1], light=RUST[2], thickness=26, flow="angle", flow_angle=-80,
             seed=seed + 3, rim="#a89ad8")
    for k in range(18):   # deep bark furrows
        y = G - 20 - k * 24
        c.stroke([(150 + rnd.random() * 20, y), (160 + rnd.random() * 24, y - 18)], 2.2, "#0e0608", 0.6, clip=trunk)
    for (x0, y0, p1, p2, sd) in limbs:   # thorn spikes along the limbs
        for t in np.linspace(0.2, 1.0, 6):
            x, y = x0 + (p2[0] - x0) * t, y0 + (p1[1] - y0) * min(1, t * 2) + (p2[1] - p1[1]) * max(0, t - 0.5) * 2
            c.stroke([(x, y), (x + sd * 3, y - 7)], 1.6, THORN, 0.9, taper=(1, 0.05))
            c.stroke([(x, y), (x - sd * 2, y + 6)], 1.2, THORN, 0.7, taper=(1, 0.05))
    for k in range(16):   # bare thorny twigs fanning from the limbs and crown
        x0, y0 = limbs[k % len(limbs)][3] if k < 10 else tp[-1 - (k % 2)]
        a = -math.pi / 2 + (rnd.random() - 0.5) * 2.4
        L = 24 + rnd.random() * 36
        p1 = (x0 + math.cos(a) * L, y0 + math.sin(a) * L)
        c.paint2(M(tube_pts([(x0, y0), ((x0 + p1[0]) / 2 + 4, (y0 + p1[1]) / 2), p1], [4, 2.4, 0.6])), "bark", base=RUST[0],
                 shadow=RUST[1], light=RUST[2], thickness=2, seed=seed + 60 + k, cast=0.2)
        c.stroke([p1, (p1[0] + 3, p1[1] - 5)], 1.2, THORN, 0.8, taper=(1, 0.05))
    for i, (x, y, rx, ry) in enumerate(((70, 180, 30, 15), (290, 176, 28, 14), (176, 92, 40, 18), (118, 130, 26, 13), (240, 120, 28, 13),
                                        (200, 60, 24, 12))):
        cl = M(rough(scallop_pts(x, y, rx, ry, bumps=7, depth=0.38, seed=seed + i), 4, seed + i, freq=9))
        c.paint2(cl, "foliage", base="#3a162a", shadow="#0a0208", light="#6a2a40", thickness=16, seed=seed + 20 + i, rim="#a890d0")
        _leaf_strokes(c, cl, 55, 7, ["#4a1a30", "#62243c", "#2a0e1e", "#7a2e44"], seed + 30 + i, droop=0.3)
    c.silhouette(1.4)
    c.finish(0.05, 0.06)
    return c, (172, G)


def plum_shrub(scale=1.0, seed=2021):
    c = Canvas(200, 150, scale, seed=seed)
    M = c.mask
    rnd = random.Random(seed)
    G = 136
    for i, (x, y, rx, ry) in enumerate(((70, G - 34, 52, 34), (130, G - 30, 50, 32), (100, G - 62, 56, 36))):
        cl = M(scallop_pts(x, y, rx, ry, bumps=11, depth=0.18, seed=seed + i))
        c.paint2(cl, "foliage", base="#401a30", shadow="#0c0208", light="#76324a", thickness=30, seed=seed + i, rim="#a890d0")
        _leaf_strokes(c, cl, 70, 8, list(LEAVES), seed + 10 + i, droop=0.2)
    for k in range(5):   # a few pale leaf undersides catching the moon
        x, y = 50 + rnd.random() * 100, G - 90 + rnd.random() * 50
        c.stroke([(x, y), (x + 6, y - 3), (x + 11, y)], 3.4, "#c08aa0", 0.7, taper=(0.2, 1, 0.1))
    c.silhouette(1.1)
    c.finish(0.04, 0.05)
    return c, (100, G)


def thorn_log(scale=1.0, seed=2031):
    c = Canvas(340, 140, scale, seed=seed)
    M = c.mask
    rnd = random.Random(seed)
    G = 120
    log = M(rough(catmull([(30, G - 8), (40, G - 56), (300, G - 74), (318, G - 40), (306, G - 16), (50, G + 4)], True, 8), 1.6, seed))
    c.paint2(log, "bark", base=RUST[0], shadow=RUST[1], light=RUST[2], thickness=40, flow="angle", flow_angle=-8, seed=seed, rim="#a89ad8")
    end = M(ellipse_pts(310, G - 44, 13, 28, rot=0.1, seed=1))
    c.paint2(end, "wood", base="#7a5848", shadow="#2a1414", light="#b08a6a", thickness=4, seed=seed + 1)
    for k in range(3):   # growth rings on the cut end
        c.stroke([(310 + math.cos(a) * (3 + k * 3.5), G - 44 + math.sin(a) * (7 + k * 7)) for a in np.linspace(0, math.tau, 14)],
                 0.8, "#3a2020", 0.5, clip=end)
    for k in range(10):   # canes wrapping the log
        x0 = 40 + k * 26 + rnd.random() * 10
        pts = [(x0, G), (x0 + 10, G - 66 - rnd.random() * 16), (x0 + 30 + rnd.random() * 10, G - 40)]
        _cane(c, M, pts, 4.0, seed + 10 + k, thorns=5)
    c.scumble(log * (np.arange(c.H)[:, None] < (G - 50) * c.s), "#3a4a36", 0.4, 3, 4, 0.6, seed=2)
    c.silhouette(1.2)
    c.finish(0.05, 0.06)
    return c, (170, G)


def thornberry(scale=1.0, seed=2041, n=5):
    c = Canvas(160, 140, scale, seed=seed)
    M = c.mask
    rnd = random.Random(seed)
    G = 128
    berries = []
    for k in range(n):
        x0 = 60 + rnd.random() * 40
        a = math.pi * (0.25 + 0.5 * rnd.random())
        L = 60 + rnd.random() * 40
        pts = [(x0, G), (x0 - math.cos(a) * L * 0.5, G - math.sin(a) * L * 0.9), (x0 - math.cos(a) * L, G - math.sin(a) * L * 0.5)]
        _cane(c, M, pts, 3.6, seed + k, thorns=5)
        for j in range(2):   # leaves
            t = 0.35 + j * 0.3
            lx = pts[0][0] + (pts[2][0] - pts[0][0]) * t
            ly = pts[0][1] + (pts[1][1] - pts[0][1]) * min(1, t * 1.6)
            c.stroke([(lx, ly), (lx - 7, ly - 5), (lx - 13, ly - 2)], 5.0, LEAVES[(k + j) % 5], 0.9, taper=(0.2, 1, 0.1))
        bx, by = pts[2]
        for j in range(5 + rnd.randrange(3)):   # a hanging cluster
            ox, oy = (rnd.random() - 0.5) * 10, rnd.random() * 9
            berries.append((bx + ox, by + 4 + oy, 3.0 + rnd.random() * 0.8))
    bm = c.union(*[M(ellipse_pts(x, y, r, r * 1.05, seed=i)) for i, (x, y, r) in enumerate(berries)])
    c.paint2(bm, "flesh", base="#8a1e4a", shadow="#2a0618", light="#e05a8a", thickness=3, emit="#7a1a5a", cast=0.3, accents=0.2,
             detail=0.3, ink=0.6, rim="#d8a0f0", seed=seed + 50)
    for (x, y, r) in berries:
        c.dot(x - r * 0.35, y - r * 0.35, r * 0.28, "#ffd8ec", 0.9)
    c.silhouette(0.9)
    c.finish(0.04, 0.05)
    return c, (80, G)


def antler_stone(scale=1.0, seed=2051):
    c = Canvas(340, 460, scale, seed=seed)
    M = c.mask
    rnd = random.Random(seed)
    G = 430
    stone = M(rough(catmull([(110, G), (100, 300), (112, 190), (138, 120), (176, 108), (206, 140), (222, 240), (232, G), (170, G + 10)],
                            True, 10), 3.0, seed, freq=6))
    c.paint2(stone, "stone", base="#3e3a46", shadow="#0e0c14", light="#7a7488", thickness=44, seed=seed, rim="#b0b8e8")
    cap = M(rough(catmull([(116, 196), (136, 124), (176, 110), (206, 142), (214, 190), (170, 168)], True, 8), 2.4, 3))
    c.paint2(cap * stone, "moss", base="#34523c", shadow="#0a1410", light="#7aa070", thickness=8, seed=seed + 5, ink=0.4)
    for k in range(80):   # rust and bone lichen
        x, y = 112 + rnd.random() * 110, 180 + rnd.random() * 230
        c.dot(x, y, 1.0 + rnd.random() * 2.4, ("#7a3a30", "#9a5a3e", "#c8c0b0", "#5a2a2e")[k % 4], 0.8)
    for k in range(5):   # worn carved spiral marks
        cy_ = 230 + k * 34
        c.stroke([(124, cy_), (150, cy_ - 8), (176, cy_ - 2), (204, cy_ + 6)], 2.0, "#141018", 0.5, clip=stone)
        c.stroke([(124, cy_ + 2.4), (204, cy_ + 8.4)], 1.0, "#8a8498", 0.25, clip=stone)

    def antler(bx, by, sd, sc, up=True):
        d = -1 if up else 1
        beam = [(bx, by), (bx + sd * 22 * sc, by + d * 26 * sc), (bx + sd * 30 * sc, by + d * 58 * sc)]
        parts = [M(tube_pts(beam, [7 * sc, 5 * sc, 1.8 * sc]))]
        for t, L in ((0.3, 26), (0.55, 22), (0.8, 16)):
            px = beam[0][0] + (beam[2][0] - beam[0][0]) * t * 0.9
            py = beam[0][1] + (beam[2][1] - beam[0][1]) * t
            parts.append(M(tube_pts([(px, py), (px + sd * L * 0.7 * sc, py + d * L * 0.3 * sc), (px + sd * L * sc, py + d * L * 0.5 * sc)],
                                    [3.6 * sc, 2.4 * sc, 0.8])))
        return c.union(*parts)

    crown = [antler(168, 124, -1, 1.25), antler(174, 124, 1, 1.25), antler(150, 134, -1, 0.9), antler(194, 136, 1, 0.9)]
    c.stroke([(140, 140), (170, 130), (206, 142)], 2.4, "#5a4234", 0.95, taper=(1, 1))     # lashing cord
    hang = []
    for k, (ax, ay, sd) in enumerate(((108, 250, -1), (230, 270, 1))):
        c.stroke([(170, 140), (ax, ay)], 1.2, "#5a4234", 0.9, taper=(1, 1))
        hang.append(antler(ax, ay, sd, 0.85, up=False))
    c.paint2(c.union(*crown, *hang), "stone", base="#cfc4b4", shadow="#4a4038", light="#f4ece0", thickness=5, seed=seed + 10, rim="#c8d0f0")
    for k in range(14):   # ring of canes at the foot
        x0 = 50 + k * 18 + rnd.random() * 8
        a = math.pi * (0.3 + 0.4 * rnd.random())
        pts = [(x0, G + 6), (x0 - math.cos(a) * 30, G - 46 - rnd.random() * 24), (x0 - math.cos(a) * 60, G - 14)]
        _cane(c, M, pts, 4.4, seed + 30 + k, thorns=5)
    c.silhouette(1.4)
    c.finish(0.05, 0.06)
    return c, (170, G)
