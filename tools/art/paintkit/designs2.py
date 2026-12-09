"""VX-1R refined designs (Paintkit v2). Variant "A" = gentle push, "B" = bolder push.

Baseline kept: purple hood, lantern on a forked pole, herb basket, cook's gear, palette.
Pushed: proportions, asymmetry, irregular clothing, odd anatomy, more expressive faces.
"""
from __future__ import annotations

import math
import random

import numpy as np

from paintkit2 import Canvas, INK, catmull, ellipse_pts, hexc, rough, scallop_pts, tube_pts
from designs import PAL, SR, GC, TR  # baseline palette (kept)

FORAGER_SIZE = (236, 266)
FORAGER_FOOT = (112, 254)

V = {
    "A": dict(leg=36, sh=116, head=(112, 82, 52, 45), face=(29, 26), eyeL=(7.2, 9.0), eyeR=(6.0, 7.6),
              tip=[(98, 46), (82, 26), (62, 14), (46, 20), (40, 30)], tipw=[40, 26, 14, 8, 6], bell=(40, 32),
              boot=1.1, mitt=9.5, arm=12, nose=0.4, rough=1.2),
    "B": dict(leg=48, sh=110, head=(112, 76, 50, 43), face=(26.5, 24.5), eyeL=(8.2, 10.0), eyeR=(5.4, 6.9),
              tip=[(96, 40), (76, 16), (52, 6), (34, 14), (30, 30)], tipw=[38, 24, 13, 8, 6], bell=(30, 33),
              boot=1.35, mitt=11.0, arm=10, nose=1.0, rough=2.0),
}


def P2(c, m, key, mat, **kw):
    b, s, l = PAL[key] if key in PAL else key
    kw.setdefault("shadow", s)
    kw.setdefault("light", l)
    return c.paint2(m, mat, base=b, **kw)


def mitten(c, x, y, r, seed, flip=False):
    M = c.mask
    sd = -1 if not flip else 1
    hand = M(rough(catmull([(x - r * 0.72, y - r * 0.6), (x + r * 0.7, y - r * 0.62), (x + r * 0.8, y + r * 0.5),
                            (x + r * 0.2, y + r * 1.0), (x - r * 0.5, y + r * 0.95), (x - r * 0.82, y + r * 0.4)], True, 6),
                   r * 0.05, seed))
    thumb = M(tube_pts([(x + sd * r * 0.5, y - r * 0.1), (x + sd * r * 1.0, y + r * 0.1), (x + sd * r * 0.95, y + r * 0.45)],
                       [r * 0.55, r * 0.45, r * 0.3]))
    P2(c, thumb, ("#a84a3c", "#4a1828", "#e07a60"), "wool", thickness=3, seed=seed + 2)
    P2(c, hand, ("#a84a3c", "#4a1828", "#e07a60"), "wool", thickness=r * 0.5, seed=seed)
    cuff = M(tube_pts([(x - r * 0.8, y - r * 0.62), (x + r * 0.8, y - r * 0.66)], [r * 0.5, r * 0.5]))
    c.paint2(cuff, "wool", base="#e2d2b2", shadow="#7a6a80", light="#fff4dc", thickness=2, cast=0.4, detail=0.5)
    c.line([(x - r * 0.1, y + r * 0.1), (x - r * 0.05, y + r * 0.8)], 0.6, alpha=0.5, clip=hand)


def lantern(c, x, y, seed, dented=True):
    M = c.mask
    c.line([(x, y - 10), (x + 0.6, y)], 0.7, color="#3a2a2a", alpha=0.95, taper=(1, 1))
    ring = M(ellipse_pts(x, y + 1, 2.4, 2.4, seed=1))
    P2(c, ring, "brass", "metal", thickness=1, ink=0.5, cast=0, accents=0, detail=0)
    cap = M(catmull([(x - 9, y + 10), (x - 1, y + 2.5), (x + 8, y + 8.5), (x + 6.5, y + 10.5), (x - 7, y + 11)], True, 4))
    P2(c, cap, "brass", "metal", thickness=4, seed=seed + 30)
    glass = M(rough(catmull([(x - 7, y + 10.5), (x + 7, y + 10), (x + 8.5, y + 27), (x - 8, y + 27.5)], True, 4),
                    0.5 if dented else 0, seed))
    c.paint2(glass, "glass", base="#ffcf70", shadow="#e2843a", light="#fff6d0", thickness=6, rim=False,
             emit="#ffb054", accents=0, ink=0.6, seed=seed + 31)
    c.flat(M(ellipse_pts(x, y + 19.5, 2.6, 4.4, seed=2)), "#ffffff", 0.95)
    for dx in (-4.5, 0, 4.5):
        c.line([(x + dx, y + 10.5), (x + dx * 1.12 + (0.8 if dx == 0 else 0), y + 27)], 0.8, color="#4a2a22", alpha=0.95, taper=(1, 1))
    base = M(catmull([(x - 9.5, y + 27), (x + 9.5, y + 27), (x + 7, y + 32), (x - 7.5, y + 32)], True, 3))
    P2(c, base, "brass", "metal", thickness=3, seed=seed + 32)
    c.line([(x - 6, y + 4.5), (x - 4, y + 6)], 0.6, alpha=0.6)  # dent mark


def forager_front(variant="A", scale=2.0, expression="neutral", seed=11, head_fn=None) -> Canvas:
    """head_fn(c, v, B, expression, seed) replaces the default head painter (used by face.py)."""
    v = V[variant]
    B = variant == "B"
    c = Canvas(*FORAGER_SIZE, scale, seed=seed)
    M = c.mask
    hem = 240 - v["leg"]
    sh = v["sh"]
    rg = v["rough"]

    # ---------------- basket (back) with broken weave and things poking out
    bt = -0.12 if B else 0
    def bp(x, y):  # tilt the basket around its bottom
        cx, cy = 62, 150
        return (cx + (x - cx) * math.cos(bt) - (y - cy) * math.sin(bt), cy + (x - cx) * math.sin(bt) + (y - cy) * math.cos(bt))
    basket = M(rough([bp(*p) for p in catmull([(34, sh - 14), (58, sh - 22), (84, sh - 18), (88, sh + 34), (62, sh + 40), (38, sh + 34)], True, 8)], rg, 3))
    for i, (path, w, key) in enumerate([
        ([(44, sh - 14), (34, sh - 36), (22, sh - 52)], [7, 6, 2], "leaf"),
        ([(54, sh - 18), (52, sh - 44), (58, sh - 64)], [8, 7, 2], "leaf"),
        ([(64, sh - 18), (72, sh - 38), (82, sh - 50)], [6, 5, 2], "leaf"),
    ]):
        P2(c, M(tube_pts([bp(*p) for p in path], w)), key, "leaf", thickness=3, ink_w=0.7, seed=seed + 40 + i, flow="contour")
    root = M(tube_pts([bp(*p) for p in [(42, sh - 10), (28, sh - 22), (16, sh - 26), (10, sh - 22)]], [11, 8, 3, 1]))
    c.paint2(root, "hide", base="#9a4a7a", shadow="#3e1838", light="#e08ab0", thickness=5, seed=seed + 44)
    if B:  # a fish tail sticking out: she forages everything
        tail = M(catmull([bp(76, sh - 20), bp(84, sh - 36), bp(94, sh - 44), bp(90, sh - 30), bp(80, sh - 18)], True, 5))
        c.paint2(tail, "flesh", base="#8aa0b8", shadow="#3a4060", light="#e0f0ff", thickness=3, seed=seed + 46)
    shroom = M(ellipse_pts(*bp(74, sh - 20), 10, 6, wobble=0.08, seed=3))
    c.paint2(shroom, "flesh", base="#e8a050", shadow="#7a3a2a", light="#ffd896", thickness=5, seed=seed + 45)
    P2(c, basket, "basket", "straw", thickness=14, flow="angle", flow_angle=0, seed=seed + 1)
    for yy in range(sh - 12, sh + 38, 7):
        c.stroke([bp(36, yy + 1), bp(60, yy - 2), bp(86, yy + 1)], 1.7, "#5a3424", alpha=0.5, clip=basket)
    # broken weave: a torn gap with loose straws
    gx, gy = bp(70, sh + 18)
    c.flat(M(ellipse_pts(gx, gy, 5, 3.4, wobble=0.3, seed=8)) * basket, "#2a1418", 0.9)
    for k in range(3):
        c.line([(gx - 3 + k * 3, gy - 2), (gx - 1 + k * 4, gy + 6 + k)], 0.6, color="#ecc07a", alpha=0.9)
    rim = M(tube_pts([bp(32, sh - 14), bp(58, sh - 23), bp(88, sh - 18)], [7, 7, 6]))
    P2(c, rim, "basket", "straw", thickness=4, seed=seed + 2)

    # ---------------- back arm (thin, long), mitten
    aw = v["arm"]
    barm = M(tube_pts([(86, sh + 8), (74, sh + 34), (68, sh + 56)], [aw + 4, aw, aw - 1]))
    P2(c, barm, "cloak", "cloth", thickness=7, seed=seed + 3)
    mitten(c, 66, sh + 61, v["mitt"], seed + 4)

    # ---------------- legs: mismatched stockings, oversized patched boots
    legs = [((101, hem - 4), (99, 238), 98), ((124, hem - 4), (127, 238), 129)]
    for i, (top, bot, bx) in enumerate(legs):
        lw = 9 if B else 11
        leg = M(tube_pts([top, ((top[0] + bot[0]) / 2 + (1.5 if i else -1.5), (top[1] + bot[1]) / 2), bot], [lw + 1, lw - 1, lw]))
        if i == 0:  # cream/red striped stocking
            c.paint2(leg, "wool", base="#e2d2b2", shadow="#7a6a80", light="#fff4dc", thickness=4, seed=seed + 5)
            for yy in np.arange(top[1] + 3, bot[1], 6.5):
                c.stroke([(top[0] - 8, yy), (top[0] + 8, yy + 1.5)], 3.0, "#a83a34", alpha=0.85, clip=leg)
        else:  # dark green stocking with a darned hole
            c.paint2(leg, "wool", base="#3e5a44", shadow="#16241e", light="#6e9070", thickness=4, seed=seed + 6)
            hx, hy = bot[0] - 1, (top[1] + bot[1]) / 2 + 4
            c.flat(M(ellipse_pts(hx, hy, 3.2, 2.4, seed=4)), "#e2b896", 1.0)
            for k in range(4):
                c.line([(hx - 3.5, hy - 2 + k * 1.4), (hx + 3.5, hy - 1.6 + k * 1.4)], 0.4, color="#c43a30", alpha=0.9, taper=(1, 1))
        k = v["boot"]
        toe = 1 if i else -1
        boot = M(rough(catmull([(bx - 11 * k, 236), (bx + 3 * k * toe, 230), (bx + 13 * k, 236), (bx + 15 * k * (1 if i else 0.9), 244),
                                (bx + (17 * k if i else -17 * k), 249), (bx - 13 * k, 252)], True, 8), 0.6, i + 3))
        P2(c, boot, "boots", "leather", thickness=7, seed=seed + 7 + i)
        sole = M(tube_pts([(bx - 13 * k, 251.5), (bx, 253), (bx + (16 * k if i else -16 * k), 250)], [3.2, 3.2, 2.5]))
        c.paint2(sole, "leather", base="#2e1c1e", shadow="#120a10", light="#5a3a30", thickness=2, cast=0, accents=0, detail=0)
        # patch + stitches
        px_ = bx + (4 if i else -4)
        patch = M(catmull([(px_ - 4, 239), (px_ + 4, 238), (px_ + 5, 245), (px_ - 4, 246)], True, 2))
        c.paint2(patch, "leather", base="#8a5a3a", shadow="#3a2020", light="#c08a5a", thickness=2, cast=0.4, detail=0)
        for t in range(4):
            c.line([(px_ - 5 + t * 3, 237.5), (px_ - 4.5 + t * 3, 239.5)], 0.45, color="#e8d8b0", alpha=0.9, taper=(1, 1))

    # ---------------- cloak: bell with a ragged, uneven hem
    hp = [(84, sh), (112, sh - 6), (140, sh), (152, sh + 32), (166, hem - 2), (158, hem + 8), (147, hem + 3), (140, hem + 12),
          (127, hem + 5), (113, hem + 12), (99, hem + 4), (88, hem + 13), (76, hem + 4), (62, hem + 10), (57, hem - 2), (70, sh + 32)]
    cloak = M(rough(catmull(hp, True, 8), rg * 0.9, 9, freq=9, dents=3))
    P2(c, cloak, "cloak", "cloth", thickness=26, flow="angle", flow_angle=90, bounce="#e09a6a", seed=seed + 9)
    c.scumble(cloak * (np.arange(c.H)[:, None] > (hem - 12) * c.s), "#1a2a34", 0.45, 2.2, 4, 1.2, seed=3)  # grimy hem
    for path in ([(78, sh + 44), (72, hem - 14), (70, hem + 2)], [(148, sh + 44), (154, hem - 12), (158, hem + 2)],
                 [(127, sh + 54), (128, hem - 6), (126, hem + 4)], [(96, sh + 64), (94, hem + 2)]):
        c.line(path, 1.0, color="#101a2a", alpha=0.55, clip=cloak)
        c.stroke([(x + 2.2, y) for x, y in path], 1.8, "#5a96a0", alpha=0.3, clip=cloak)
    for (px_, py_, rot, col) in ((150, sh + 62, 0.1, "#b48a3c"), (74, sh + 72, -0.2, "#7a3a5a")):
        patch = M(rough(ellipse_pts(px_, py_, 7, 6, rot=rot, seed=int(px_)), 0.6, int(py_)))
        c.paint2(patch, "cloth", base=col, thickness=3, cast=0.4, seed=seed + int(px_), detail=0.5)
        for k in range(5):
            a = k / 5 * math.tau
            c.line([(px_ + math.cos(a) * 6.5, py_ + math.sin(a) * 5.5), (px_ + math.cos(a) * 8.5, py_ + math.sin(a) * 7.5)],
                   0.5, color="#f2e4c0", alpha=0.9, taper=(1, 1))

    # ---------------- apron: uneven, longer on one side, knotted string
    ap = [(92, sh + 24), (112, sh + 21), (133, sh + 24), (140, hem - 4), (128, hem + 2), (114, hem - 1), (96, hem + 6), (86, hem - 2)]
    apron = M(rough(catmull(ap, True, 8), rg * 0.6, 12, freq=4))
    P2(c, apron, "apron", "cloth", thickness=10, flow="angle", flow_angle=90, seed=seed + 12)
    pocket = M(rough(catmull([(101, sh + 54), (125, sh + 53), (124, sh + 70), (104, sh + 71)], True, 4), 0.6, 2))
    P2(c, pocket, "apron", "cloth", thickness=4, seed=seed + 13, cast=0.5, detail=0.5)
    c.glaze(M(ellipse_pts(122, sh + 42, 5, 3.5, wobble=0.35, seed=9)), "#7a2a5a", 0.5, 0.8, mode="mix")
    c.glaze(M(ellipse_pts(97, hem - 10, 6, 3, wobble=0.35, seed=10)), "#4a3a3a", 0.4, 1.0, mode="mix")
    c.glaze(M(ellipse_pts(132, hem - 18, 3, 2.2, wobble=0.35, seed=11)), "#c46a2a", 0.4, 0.6, mode="mix")
    P2(c, M(tube_pts([(118, sh + 49), (120, sh + 61)], [2.4, 2.4])), "wood", "wood", thickness=1.5, accents=0, cast=0.3, detail=0)
    P2(c, M(ellipse_pts(117.5, sh + 47.5, 3, 2.2, seed=2)), "wood", "wood", thickness=2, accents=0, detail=0)

    # ---------------- belt, pouches, dented ladle
    belt = M(tube_pts([(84, sh + 30), (112, sh + 35), (141, sh + 29)], [7, 7, 7]))
    P2(c, belt, "leather", "leather", thickness=4, seed=seed + 14)
    P2(c, M(catmull([(107, sh + 30), (117, sh + 30), (117, sh + 39), (107, sh + 39)], True, 3)), "brass", "metal", thickness=3, cast=0.2, detail=0)
    for (px_, py_, rx, ry, col, shd, li) in ((89, sh + 46, 7.5, 10, "#8c3a2a", "#3a1222", "#d06a48"),
                                             (100, sh + 51, 6, 8, "#c49a36", "#5a3a22", "#f4d276")):
        pm = M(rough(ellipse_pts(px_, py_, rx, ry, seed=int(px_)), 0.5, int(px_)))
        c.paint2(pm, "cloth", base=col, shadow=shd, light=li, thickness=6, seed=seed + int(px_))
        c.line([(px_ - rx * 0.6, py_ - ry * 0.55), (px_ + rx * 0.6, py_ - ry * 0.65)], 0.9, alpha=0.9)
        c.line([(px_, py_ - ry * 0.6), (px_ - 2, py_ - ry - 2.5), (px_ - 4, py_ - ry - 1)], 0.6, alpha=0.8)
    P2(c, M(tube_pts([(131, sh + 32), (135, sh + 50), (137, sh + 64)], [3.4, 3.2, 3.0])), "wood", "wood", thickness=2)
    bowl = M(rough(ellipse_pts(138, sh + 72, 9.5, 7.5, rot=-0.15, seed=4), 0.9, 6, dents=1))
    P2(c, bowl, "metal", "metal", thickness=6, seed=seed + 15)
    c.paint2(M(ellipse_pts(138.5, sh + 70.5, 6.4, 3.6, rot=-0.15, seed=5)), "metal", base="#4a4a68", shadow="#22223a",
             light="#8a92aa", thickness=2, cast=0, accents=0, rim=False, detail=0)

    # ---------------- scarf: knit, frayed, uneven ends
    tail = M(rough(tube_pts([(96, sh + 10), (88, sh + 32), (80, sh + 50)], [12, 10, 9]), 0.5, 4))
    P2(c, tail, "scarf", "wool", thickness=6, flow="angle", flow_angle=100, seed=seed + 16)
    for k, x in enumerate((76, 79, 82, 85, 87.5)):
        c.line([(x + 1.5, sh + 50), (x - 0.5, sh + 55 + (k % 3) * 2.5)], 0.9, color="#e2702c", alpha=0.95, taper=(1, 0.4))
    tail2 = M(rough(tube_pts([(132, sh + 10), (140, sh + 22)], [9, 8]), 0.4, 6))
    P2(c, tail2, "scarf", "wool", thickness=5, seed=seed + 19)
    wrap = M(rough(tube_pts([(82, sh + 3), (100, sh + 12), (122, sh + 13), (144, sh + 3)], [14, 16, 15, 13]), 0.7, 5))
    P2(c, wrap, "scarf", "wool", thickness=7, flow="angle", flow_angle=10, seed=seed + 17)
    P2(c, M(rough(ellipse_pts(98, sh + 12, 7.5, 6.5, seed=7), 0.5, 7)), "scarf", "wool", thickness=5, seed=seed + 18)

    # ---------------- front arm, pole, lantern
    pole = M(rough(tube_pts([(138, 240), (150, sh + 44), (165, sh - 24), (172, sh - 52)], [5.2, 4.8, 4.4, 3.8]), 0.35, 2))
    P2(c, pole, "wood", "wood", thickness=2.5, flow="angle", flow_angle=-75, seed=seed + 19)
    P2(c, M(tube_pts([(171, sh - 44), (183, sh - 56), (193, sh - 55)], [3.6, 3.2, 2.6])), "wood", "wood", thickness=2, seed=seed + 20)
    c.line([(166, sh - 30), (160, sh - 34), (158, sh - 40)], 1.0, color="#4a2a22", alpha=0.9)  # knot twig
    lantern(c, 192, sh - 44, seed)
    if B:  # a moth drawn to the light
        mx, my = 204, sh - 52
        for side in (-1, 1):
            w = M(ellipse_pts(mx + side * 3, my, 3.2, 2.0, rot=side * 0.5, seed=side + 5))
            c.paint2(w, "cloth", base="#d8c8a0", shadow="#8a7a6a", light="#fff6d8", thickness=1, cast=0, detail=0, accents=0, ink=0.6)
        c.line([(mx, my - 1.5), (mx, my + 2)], 0.9)
    farm = M(tube_pts([(139, sh + 8), (151, sh + 26), (153, sh + 42)], [aw + 5, aw + 1, aw]))
    P2(c, farm, "cloak", "cloth", thickness=7, seed=seed + 21, bounce="#e09a6a")
    mitten(c, 153, sh + 47, v["mitt"], seed + 22, flip=True)

    # ---------------- head
    (head_fn or _head)(c, v, B, expression, seed)
    c.silhouette(1.5)
    c.finish(grain=0.05, paper=0.06)
    c.glow(7, 1.0)
    return c


def _head(c: Canvas, v, B, ex, seed):
    M = c.mask
    hx, hy, hrx, hry = v["head"]
    tilt = {"curious": -0.12, "startled": 0.02, "pleased": 0.07}.get(ex, 0.0)
    pivot = (112, hy + hry + 4)

    def R(px, py):
        dx, dy = px - pivot[0], py - pivot[1]
        cs, sn = math.cos(tilt), math.sin(tilt)
        return (pivot[0] + dx * cs - dy * sn, pivot[1] + dx * sn + dy * cs)

    def RP(pts):
        return [R(*p) for p in pts]

    # asymmetric hood: bulges on the left, flatter on the right; drooping crooked tip
    body = [(hx - hrx * 1.04, hy + 6), (hx - hrx * 0.86, hy - hry * 0.7), (hx - hrx * 0.2, hy - hry * 1.02),
            (hx + hrx * 0.55, hy - hry * 0.86), (hx + hrx * 0.98, hy - hry * 0.1), (hx + hrx * 0.9, hy + hry * 0.62),
            (hx + hrx * 0.3, hy + hry * 0.98), (hx - hrx * 0.5, hy + hry * 0.96), (hx - hrx * 0.96, hy + hry * 0.55)]
    hood = c.union(M(RP(rough(catmull(body, True, 10), v["rough"], 8, freq=4))),
                   M(RP(tube_pts(v["tip"], v["tipw"]))))
    P2(c, hood, "hood", "cloth", thickness=26, bounce="#e09a6a", seed=seed + 50)
    # seams, big cross-stitches, a patch on the hood
    c.line(RP([(112, hy - hry + 4), (109, hy - 20), (112, hy - 6)]), 0.9, color="#2b1636", alpha=0.5, clip=hood)
    for k in range(5):
        px_, py_ = R(110.5 - k * 0.3, hy - hry + 8 + k * 7)
        c.line([(px_ - 2, py_ - 1.2), (px_ + 2, py_ + 1.2)], 0.55, color="#e0b0e0", alpha=0.85, taper=(1, 1))
        c.line([(px_ - 2, py_ + 1.2), (px_ + 2, py_ - 1.2)], 0.55, color="#e0b0e0", alpha=0.85, taper=(1, 1))
    pt = M(RP(rough(ellipse_pts(hx + hrx * 0.62, hy - hry * 0.42, 8, 6.5, rot=0.4, seed=22), 0.6, 22)))
    c.paint2(pt, "cloth", base="#4e6a3a", shadow="#1e2a20", light="#8aa86a", thickness=3, cast=0.4, seed=seed + 55, detail=0.5)
    # bell on the drooping tip
    bx, by = v["bell"]
    bell = M(RP(catmull([(bx - 5, by - 1), (bx, by - 6), (bx + 5, by - 1), (bx + 5.5, by + 5), (bx - 5.5, by + 5)], True, 4)))
    P2(c, bell, "brass", "metal", thickness=4, seed=seed + 51)
    c.dot(*R(bx, by + 5.5), 1.3, "#2a1a10", 1.0)

    fx, fy = v["face"]
    # deep opening: lining shadow is bigger than the face (face sits back in the hood)
    opening = M(RP(rough(ellipse_pts(hx + 3, hy + 12, fx + 6, fy + 5, seed=13), 0.8, 13)))
    c.paint2(opening, "cloth", base="#2a1530", shadow="#120818", light="#4a2a50", thickness=8, ink=0, cast=0, accents=0, rim=False, detail=0.3)
    face_c = (hx + 4, hy + 16)
    face = M(RP(rough(catmull([(face_c[0] - fx, face_c[1] - 2), (face_c[0] - fx * 0.6, face_c[1] - fy * 0.9),
                               (face_c[0] + fx * 0.3, face_c[1] - fy * 1.0), (face_c[0] + fx * 0.98, face_c[1] - fy * 0.4),
                               (face_c[0] + fx * 0.9, face_c[1] + fy * 0.5), (face_c[0] + fx * 0.2, face_c[1] + fy * 1.02),
                               (face_c[0] - fx * 0.7, face_c[1] + fy * 0.8)], True, 8), 0.5, 14)))
    c.paint2(face, "skin", base=PAL["skin"][0], shadow="#9a6070", light=PAL["skin"][2], thickness=16, cast=0.9,
             seed=seed + 52, bounce="#f08a6a", rim_amt=0.25)
    # hood casts a shadow over the top of the face
    c.shade(M(RP(ellipse_pts(face_c[0] - 2, face_c[1] - fy * 0.95, fx * 1.25, fy * 0.42, seed=3))) * face, 0.28, "#3a2040", 1.6)
    blush = 0.6 if ex == "pleased" else 0.35
    for bxx in (face_c[0] - fx * 0.58, face_c[0] + fx * 0.6):
        c.glaze(M(RP(ellipse_pts(bxx, face_c[1] + fy * 0.32, 6, 3.8, seed=int(bxx)))), "#e8605a", blush, 2.0, mode="mix")
    rnd = random.Random(4)
    for _ in range(11):
        ffx, ffy = face_c[0] - fx * 0.75 + rnd.random() * fx * 1.5, face_c[1] + fy * 0.15 + rnd.random() * fy * 0.25
        if abs(ffx - face_c[0]) < 4:
            continue
        c.dot(*R(ffx, ffy), 0.6, "#a8604a", 0.75)
    # scruffy hair: locks under the hood plus a few escaping strands
    locks = [([(hx - 20, hy - 4), (hx - 20, hy + 8), (hx - 27, hy + 20)], [10, 7, 0.5]),
             ([(hx - 10, hy - 8), (hx - 6, hy + 4), (hx - 13, hy + 13)], [12, 8, 0.5]),
             ([(hx + 2, hy - 9), (hx + 9, hy + 1), (hx + 6, hy + 12)], [13, 8, 0.5]),
             ([(hx + 14, hy - 8), (hx + 23, hy + 2), (hx + 22, hy + 11)], [12, 7, 0.5]),
             ([(hx + 26, hy - 3), (hx + 34, hy + 10), (hx + 37, hy + 22)], [9, 6, 0.5])]
    for i, (path, w) in enumerate(locks):
        lk = M(RP(catmull(tube_pts(path, w, samples=10, cap=False), True, 2))) * opening
        P2(c, lk, "hair", "hair", thickness=4, cast=0.7, seed=seed + 60 + i, flow="contour")
        c.stroke(RP([(x - 2, y) for x, y in path[:2]]), 1.3, PAL["hair"][2], 0.5, clip=lk)
    if B:
        for path in ([(hx - fx - 6, hy + 4), (hx - fx - 12, hy + 2), (hx - fx - 16, hy + 8)],
                     [(hx + fx + 8, hy + 2), (hx + fx + 14, hy - 2), (hx + fx + 17, hy + 4)]):
            c.stroke(RP(path), 2.2, PAL["hair"][0], 1.0, taper=(1, 0.8, 0.1))
    # frayed rim of the opening
    lip = M(RP(rough(tube_pts([(hx - fx - 4, hy + 28), (hx - fx + 2, hy - 2), (hx + 3, hy - fy + 4),
                               (hx + fx + 4, hy - 2), (hx + fx + 10, hy + 26)], [4, 6, 7, 6, 4]), 0.6, 9)))
    c.paint2(lip, "cloth", base="#8a5498", shadow="#43234e", light="#c898c8", thickness=3, cast=0.6, seed=seed + 53, detail=0.5)
    _face(c, v, B, ex, R, face_c)


def _face(c, v, B, ex, R, fc):
    M = c.mask
    cx, cy = fc
    (lrx, lry), (rrx, rry) = v["eyeL"], v["eyeR"]
    eyes = [(cx - 12.5, cy + 1, lrx, lry), (cx + 12, cy - 0.5, rrx, rry)]
    # tired under-eye shading
    for (x, y, rx, ry) in eyes:
        c.glaze(M([R(*p) for p in ellipse_pts(x, y + ry * 0.95, rx * 1.05, ry * 0.45, seed=int(x))]), "#9a5a7a", 0.2, 1.0, mode="mix")
    if ex == "pleased":
        for (x, y, rx, ry) in eyes:
            c.line([R(x - rx, y + 1), R(x, y - ry * 0.6), R(x + rx, y + 1.5)], 1.7)
    else:
        big = 1.18 if ex == "startled" else 1.0
        for i, (x, y, rx, ry) in enumerate(eyes):
            rx, ry = rx * big, ry * big
            white = M([R(*p) for p in rough(ellipse_pts(x, y, rx, ry, seed=i), 0.25, i)])
            c.flat(white, "#f6ecdc", 1.0)
            pr = 0.5 if ex == "startled" else 0.74
            look = (-1.4, 0.4) if ex == "curious" else (0.8, 0.9)
            iris = M([R(*p) for p in ellipse_pts(x + look[0], y + look[1], rx * pr, ry * pr, seed=i + 3)])
            c.flat(iris, "#5a3a20", 1.0)
            c.glaze(iris, "#c8902a", 0.35, 0.6, mode="mix")
            pupil = M([R(*p) for p in ellipse_pts(x + look[0], y + look[1] + 0.6, rx * pr * 0.52, ry * pr * 0.52, seed=i + 5)])
            c.flat(pupil, "#100810", 1.0)
            c.dot(*R(x + look[0] - rx * 0.28, y + look[1] - ry * 0.3), rx * 0.24, "#ffffff", 1.0)
            c.ink_edge(white, 0.8, color=hexc("#3a1a2a"))
            # heavy, slightly droopy upper lid
            c.line([R(x - rx - 1.2, y + 0.5), R(x - rx * 0.3, y - ry - 1.0), R(x + rx * 0.6, y - ry - 0.2), R(x + rx + 1.4, y - 0.5)],
                   2.1, taper=(0.3, 1.0, 1.0, 0.5))
            if ex == "neutral" and B and i == 0:  # half-lidded big eye: sleepy, sly
                lid = M([R(*p) for p in ellipse_pts(x, y - ry * 0.55, rx * 1.05, ry * 0.55, seed=9)]) * white
                c.flat(lid, "#d8a088", 1.0)
                c.line([R(x - rx, y - ry * 0.15), R(x + rx, y - ry * 0.2)], 1.3)
    # nose: B gets a longer, pointy, slightly crooked nose
    nk = v["nose"]
    nose = M([R(*p) for p in catmull([(cx + 1, cy + 4), (cx + 4 + 3 * nk, cy + 9 + 3 * nk), (cx + 1 + 1 * nk, cy + 11 + 2 * nk),
                                       (cx - 2, cy + 10)], True, 6)])
    c.paint2(nose, "skin", base="#f0b896", shadow="#a8687a", light="#fff0dc", thickness=4, cast=0.7, accents=0, detail=0, ink=0.8)
    c.glaze(nose, "#e8705a", 0.25, 0.8, mode="mix")
    my = cy + 15 + 2 * nk
    # mouth: crooked grin with a gap tooth
    if ex == "startled":
        mo = M([R(*p) for p in rough(ellipse_pts(cx + 1, my + 1.5, 3.8, 5.0, seed=9), 0.3, 9)])
        c.flat(mo, "#4a1424", 1.0)
        c.ink_edge(mo, 0.7)
        c.dot(*R(cx + 26, cy - 22), 2.0, "#bfe8ff", 0.9)
    elif ex == "curious":
        mo = M([R(*p) for p in ellipse_pts(cx + 3, my, 2.4, 2.2, seed=9)])
        c.flat(mo, "#5a1a2a", 1.0)
        c.line([R(cx + 6, my - 1), R(cx + 9, my - 2.5)], 0.7, alpha=0.7)
    else:
        wide = 1.3 if ex == "pleased" else 1.0
        mouth = M([R(*p) for p in catmull([(cx - 8 * wide, my - 1.5), (cx, my + 3.5 * wide), (cx + 9 * wide, my - 3.5),
                                           (cx + 1, my + 1)], True, 6)])
        c.flat(mouth, "#5a1a2a", 1.0)
        tooth = M([R(*p) for p in [(cx - 3.5, my), (cx - 0.8, my + 0.4), (cx - 1.0, my + 2.2), (cx - 3.4, my + 1.8)]])
        c.flat(tooth, "#fff6e6", 1.0)
        tooth2 = M([R(*p) for p in [(cx + 1.6, my - 0.2), (cx + 4.2, my - 0.8), (cx + 4.0, my + 1.4), (cx + 1.8, my + 1.8)]])
        c.flat(tooth2, "#fff6e6", 1.0)
        c.line([R(cx - 9 * wide, my - 2), R(cx - 2, my + 2.8 * wide), R(cx + 10 * wide, my - 4)], 1.1, taper=(0.3, 1, 0.5))
        c.line([R(cx + 9.5 * wide, my - 5), R(cx + 11 * wide, my - 2.5)], 0.7, alpha=0.8)  # dimple
    # brows: thick, uneven
    br = {"curious": ([(-19, -12), (-12, -13), (-5, -11)], [(6, -17), (12, -20), (18, -17)]),
          "startled": ([(-19, -15), (-12, -18), (-5, -15)], [(6, -16), (12, -19), (18, -16)])}.get(
        ex, ([(-19, -11), (-12, -12.5), (-5, -10.5)], [(6, -12), (12, -12.5), (17, -10)]))
    for b, w in zip(br, (2.0, 1.6)):
        c.line([R(cx + x, cy + y) for x, y in b], w, color="#4a1e22", taper=(0.4, 1, 0.3))


# ======================================================================
# Snoutroot (refined): lumpy, hunched, lopsided, crop growing out of the hide
# ======================================================================
SNOUT_SIZE = (220, 160)
SNOUT_FOOT = (110, 148)
SV = {
    "A": dict(hind=1.15, eye_big=1.15, warts=6, nodules=3, feel=1.0, hunch=6, rough=1.6),
    "B": dict(hind=1.4, eye_big=1.55, warts=12, nodules=5, feel=1.35, hunch=12, rough=2.6),
}
HIDE = ("#866052", "#2e1c34", "#d6a882")


def snoutroot(variant="A", scale=2.0, state="idle", seed=21) -> Canvas:
    v = SV[variant]
    B = variant == "B"
    c = Canvas(*SNOUT_SIZE, scale, seed=seed)
    M = c.mask
    alert = state == "alert"
    low = 4 if alert else 0   # alert: freezes low and tense
    hb = v["hunch"]
    G = 146

    def leg(top, hind, near, k):
        lx, ly = top
        if hind:
            knee = (lx + 10 * v["hind"], ly + 10 * v["hind"])
            ankle = (lx + 2, G - 12)
            path, w = [(lx, ly), knee, ankle, (lx - 3, G - 1)], [16, 9, 6, 5]
        else:
            path, w = [(lx, ly), (lx - 2, ly + 14), (lx, G - 1)], [12, 7, 5]
        m = M(tube_pts(path, w))
        c.paint2(m, "hide", base=HIDE[0], shadow="#1c1222" if not near else HIDE[1], light=HIDE[2], thickness=5, seed=seed + k)
        if not near:
            c.shade(m, 0.4)
        fx = path[-1][0]
        for t in (-1, 0, 1, 2):
            c.line([(fx + t * 1.6, G - 2), (fx + t * 4.5 - 1, G + 3), (fx + t * 6 - 1, G + 4)], 1.3, taper=(1, 0.6, 0.1))

    by = 94 + low
    # far legs
    leg((156, by + 14 - hb * 0.3), True, False, 1)
    leg((80, by + 18), False, False, 2)
    tail = M(tube_pts([(182, by - 14 - hb * 0.5), (196, by - 22 - hb), (200, by - 36 - hb), (192, by - 42 - hb)], [9, 6, 4, 2]))
    c.paint2(tail, "hide", base=HIDE[0], shadow=HIDE[1], light=HIDE[2], thickness=4)
    if alert:
        ear_far = M(catmull([(88, by - 30), (92, by - 66), (101, by - 70), (103, by - 32)], True, 6))
    else:
        ear_far = M(catmull([(92, by - 30), (112, by - 38), (126, by - 28), (114, by - 20)], True, 6))
    c.paint2(ear_far, "hide", base=HIDE[0], shadow=HIDE[1], light=HIDE[2], thickness=6, seed=seed + 3)

    # body: lumpy hunched tuber, higher at the rear
    bp = [(62, by + 2), (70, by - 14), (88, by - 22), (110, by - 30 - hb * 0.4), (136, by - 42 - hb), (160, by - 44 - hb),
          (178, by - 30 - hb), (186, by - 6), (178, by + 16), (152, by + 30), (124, by + 34), (96, by + 26), (74, by + 16)]
    body = M(rough(catmull(bp, True, 10), v["rough"], seed, freq=6, dents=3))
    c.paint2(body, "hide", base=HIDE[0], shadow=HIDE[1], light=HIDE[2], thickness=32, bounce="#6a5a4a", seed=seed + 4)
    # lighter belly (greyscale fix) + root-vein stripes
    belly = M(rough(ellipse_pts(118, by + 20, 44, 10, seed=2), 1.0, 2))
    c.glaze(belly * body, hexc("#e8c8a4"), 0.5, 3.0, mode="mix")
    for k in range(5):
        x = 96 + k * 15
        c.stroke([(x - 4, by - 32 - hb * (k / 5)), (x + 3, by - 14), (x - 1, by + 4)], 3.4, "#3a2236", 0.4, taper=(0.6, 1, 0.1), clip=body)
    rnd = random.Random(seed)
    for _ in range(v["warts"]):  # warts with a highlight
        x, y = 80 + rnd.random() * 90, by - 24 + rnd.random() * 40
        if body[int(y * c.s), int(x * c.s)] < 0.9:
            continue
        r = 1.6 + rnd.random() * 1.8
        w = M(ellipse_pts(x, y, r, r * 0.85, seed=int(x)))
        c.paint2(w, "hide", base="#9a7060", shadow="#3a2234", light="#f0c8a0", thickness=1.5, cast=0.5, detail=0, accents=0, ink=0.6)
    for k in range(v["nodules"]):  # root nodules dangling from the belly
        x = 96 + k * 16 + rnd.random() * 6
        y = by + 26 + rnd.random() * 3
        c.line([(x, y), (x + 1, y + 5 + rnd.random() * 4), (x - 1, y + 9 + rnd.random() * 4)], 0.9, taper=(1, 0.7, 0.1))
        c.dot(x + 1, y + 5, 1.4, "#b07a5a", 0.9)

    # crop: tubers bursting out of the hide, crooked sprouts with leaf pairs
    crop = [(112, by - 32 - hb * 0.4, 10, 7.5, ("#c4844e", "#5a2a2a", "#f4be7a")),
            (140, by - 44 - hb, 13, 10, ("#8e4e86", "#361634", "#d48ac0")),
            (166, by - 40 - hb, 9, 7, ("#c4844e", "#5a2a2a", "#f4be7a"))]
    for i, (tx, ty, rx, ry, pal) in enumerate(crop):
        sx, sy = tx + 1, ty - ry + 2
        bend = (i - 1) * (5 if alert else 8)
        path = ([(sx, sy), (sx + bend * 0.6, sy - 14), (sx + bend, sy - 27)] if alert
                else [(sx, sy), (sx + bend + 4, sy - 9), (sx + bend * 2 + 2, sy - 14), (sx + bend * 2 + 7, sy - 12)])
        c.line(path, 1.8, color="#2e2a22", taper=(1, 0.8, 0.4))
        c.line(path, 0.6, color="#b8d880", alpha=0.7, taper=(1, 0.8, 0.2))
        lx, ly = path[-1]
        for side in (-1, 1):
            lf = M(rough(tube_pts([(lx, ly), (lx + side * 6, ly - 4), (lx + side * 11, ly - 1)], [1.5, 6, 0.8]), 0.3, i + side))
            c.paint2(lf, "leaf", base=PAL["leaf"][0], shadow=PAL["leaf"][1], light=PAL["leaf"][2], thickness=2, cast=0.3, seed=seed + 60 + i + side)
        # torn hide collar where the tuber pushes out
        collar = M(rough(ellipse_pts(tx, ty + ry * 0.55, rx * 1.15, ry * 0.5, seed=i), 0.8, i + 30))
        c.paint2(collar, "hide", base="#6a4a44", shadow="#24141e", light="#b08a70", thickness=3, cast=0.5, detail=0.5)
        tm = M(rough(ellipse_pts(tx, ty, rx, ry, rot=0.3 * (i - 1), seed=i + 7), 0.7, i + 7))
        c.paint2(tm, "flesh", base=pal[0], shadow=pal[1], light=pal[2], thickness=8, seed=seed + 70 + i, gloss=0.35)
        c.line([(tx - rx * 0.4, ty + ry * 0.1), (tx - rx * 0.1, ty + ry * 0.05)], 0.8, alpha=0.7)
        for k in range(3):  # hair roots on the tuber
            a = rnd.random() * math.pi
            c.line([(tx + math.cos(a) * rx * 0.8, ty + math.sin(a) * ry * 0.5), (tx + math.cos(a) * rx * 1.15, ty + math.sin(a) * ry * 0.9)], 0.4, alpha=0.8)

    # head
    hx, hy = 64, by - 8
    head = M(rough(catmull([(hx - 26, hy + 2), (hx - 18, hy - 20), (hx + 6, hy - 26), (hx + 28, hy - 12), (hx + 26, hy + 16),
                            (hx + 4, hy + 24), (hx - 18, hy + 18)], True, 8), 1.0, seed + 1))
    c.paint2(head, "hide", base=HIDE[0], shadow=HIDE[1], light=HIDE[2], thickness=18, bounce="#6a5a4a", seed=seed + 8)
    if alert:
        sp = [(hx - 18, hy + 4), (hx - 32, hy - 2), (hx - 42, hy - 12), (hx - 46, hy - 22)]
    else:
        sp = [(hx - 18, hy + 8), (hx - 32, hy + 14), (hx - 42, hy + 24), (hx - 45, hy + 34)]
    snout = M(rough(tube_pts(sp, [18, 13, 10, 9]), 0.5, 3))
    c.paint2(snout, "hide", base=HIDE[0], shadow=HIDE[1], light=HIDE[2], thickness=7, seed=seed + 9)
    for k in range(1, 6):  # wrinkles
        t = k / 6
        i = min(int(t * (len(sp) - 1)), len(sp) - 2)
        f = t * (len(sp) - 1) - i
        x = sp[i][0] + (sp[i + 1][0] - sp[i][0]) * f
        y = sp[i][1] + (sp[i + 1][1] - sp[i][1]) * f
        dx, dy = sp[i + 1][0] - sp[i][0], sp[i + 1][1] - sp[i][1]
        l = math.hypot(dx, dy)
        nx, ny = -dy / l, dx / l
        w = 6.5 - k * 0.7
        c.line([(x + nx * w, y + ny * w), (x - nx * w * 0.4, y - ny * w * 0.4)], 0.8, alpha=0.55, clip=snout)
    nx_, ny_ = sp[-1]
    ny_ += -2 if alert else 3
    fl = 9.0 * v["feel"]
    for k in range(9 if B else 7):
        a = math.tau * k / (9 if B else 7) + 0.3
        fk = fl * (0.65 + ((k * 37) % 10) / 14)
        fx, fy = nx_ + math.cos(a) * fk, ny_ + math.sin(a) * fk * 0.9
        curl = 2.5 if B else 0
        fe = M(tube_pts([(nx_ + math.cos(a) * 3, ny_ + math.sin(a) * 3), (fx + curl * math.sin(a), fy - curl * math.cos(a))], [3.6, 2.0]))
        c.paint2(fe, "flesh", base="#e48a86", shadow="#7a3040", light="#ffc2b0", thickness=1.5, cast=0.2, accents=0, detail=0, ink=0.7)
    nose = M(ellipse_pts(nx_, ny_, 5, 4.4, wobble=0.1, seed=4))
    c.paint2(nose, "flesh", base="#e48a86", shadow="#7a3040", light="#ffc2b0", thickness=4, seed=seed + 10)
    c.dot(nx_ - 1.6, ny_ + 0.6, 0.9, "#3a1020", 1.0)
    c.dot(nx_ + 1.6, ny_ + 0.6, 0.9, "#3a1020", 1.0)

    # eyes: lopsided, one big bulging near eye, a small far eye peeking
    ex, ey = hx - 8, hy - 8
    eb = v["eye_big"]
    c.flat(M(ellipse_pts(hx + 8, hy - 14, 2.0, 2.2, seed=5)), "#120812", 1.0)   # far eye
    socket = M(ellipse_pts(ex, ey, 5.5 * eb, 5.8 * eb, seed=6))
    c.paint2(socket, "hide", base="#5a3a40", shadow="#1a0e18", light="#9a7a7a", thickness=3, cast=0.6, detail=0, accents=0, ink=0.8)
    if alert:
        ew = M(ellipse_pts(ex, ey, 5.0 * eb, 5.4 * eb, seed=3))
        c.flat(ew, "#fff2dc", 1.0)
        c.dot(ex - 1.0, ey + 0.4, 1.4 * eb, "#120812", 1.0)
        c.dot(ex - 1.8, ey - 0.6, 0.6 * eb, "#ffffff", 1.0)
        c.ink_edge(ew, 0.8)
        c.line([(ex - 7 * eb, ey - 7 * eb), (ex + 1, ey - 9 * eb), (ex + 6 * eb, ey - 7 * eb)], 1.1)
    else:
        ew = M(ellipse_pts(ex, ey, 4.4 * eb, 4.6 * eb, seed=3))
        c.flat(ew, "#f2e2c8", 1.0)
        c.dot(ex - 0.6, ey + 0.8, 2.4 * eb, "#120812", 1.0)
        c.dot(ex - 1.6, ey - 0.2, 0.8 * eb, "#ffffff", 1.0)
        lid = M(ellipse_pts(ex, ey - 2.6 * eb, 4.8 * eb, 2.8 * eb, seed=8)) * ew
        c.flat(lid, "#7a5650", 1.0)
        c.line([(ex - 5 * eb, ey - 0.8 * eb), (ex + 5 * eb, ey - 1.4 * eb)], 1.4, taper=(0.4, 1, 0.5))
        c.ink_edge(ew, 0.7)
    # ears
    if alert:
        ear = M(catmull([(hx + 2, hy - 22), (hx + 6, hy - 58), (hx + 16, hy - 66), (hx + 20, hy - 24)], True, 6))
        inner = M(catmull([(hx + 7, hy - 28), (hx + 10, hy - 52), (hx + 15, hy - 58), (hx + 16, hy - 28)], True, 6))
    else:
        ear = M(rough(catmull([(hx + 8, hy - 22), (hx + 24, hy - 26), (hx + 42, hy - 14), (hx + 46, hy), (hx + 32, hy - 6), (hx + 16, hy - 12)], True, 6), 0.6, 3))
        inner = M(catmull([(hx + 14, hy - 21), (hx + 25, hy - 23), (hx + 39, hy - 13), (hx + 41, hy - 4), (hx + 30, hy - 9), (hx + 18, hy - 14)], True, 6))
    c.paint2(ear, "hide", base=HIDE[0], shadow=HIDE[1], light=HIDE[2], thickness=6, seed=seed + 11)
    c.paint2(inner, "flesh", base="#d87a7a", shadow="#6a2a3a", light="#f8b0a0", thickness=3, ink=0, cast=0, accents=0.2, seed=seed + 12)
    if B:  # notch bitten out of the near ear
        pass
    # near legs
    leg((170, by + 8 - hb * 0.4), True, True, 5)
    leg((92, by + 20), False, True, 6)
    c.silhouette(1.4)
    c.finish(grain=0.05, paper=0.06)
    return c


# ======================================================================
# Glowcaps (refined): lopsided, one bitten, dripping glow, twisted stems
# ======================================================================
GLOW_SIZE = (180, 150)
GLOW_FOOT = (90, 132)
CAP = ("#2f5aa8", "#131848", "#7cb4f0")
GILL = ("#f2c49a", "#8a5a6a", "#fff0d0")
STEM = ("#e6dcc2", "#6a6690", "#fffbea")


GLOW_SHROOMS = [(64, 130, 48, 25, -0.2, 0.15), (102, 132, 70, 33, 0.08, -0.12), (132, 130, 38, 20, 0.3, 0.25),
                (44, 134, 22, 12, -0.35, -0.2), (86, 136, 16, 9, -0.05, 0.3)]


def glowcap_caps(variant="B", n=5):
    """FS-5: per-cap data in canvas units: [(i, x, ground_y, cap_centre_x, cap_centre_y, rx)], and the pick order
    (front to back: the cap whose foot is lowest on screen first)."""
    C = variant == "C"
    out = []
    for i, (x, gy, hgt, rx, lean, tilt) in enumerate(GLOW_SHROOMS[:n]):
        if C:
            hgt, rx = hgt * 0.68, rx * 1.18
        top = (x + lean * hgt, gy - hgt)
        out.append((i, x, gy, top[0], top[1] - rx * 0.12, rx))
    order = [t[0] for t in sorted(out, key=lambda t: (-t[2], t[1]))]
    return out, order


def _glow_stub(c, M, x, gy, rx, seed):
    """FS-5: what a picked cap leaves: a short cut stem with a pale cut face and torn moss round it."""
    sh = rx * 0.32
    stem = M(rough(tube_pts([(x, gy), (x, gy - sh)], [rx * 0.42, rx * 0.36]), 0.3, seed))
    c.paint2(stem, "flesh", base=STEM[0], shadow=STEM[1], light=STEM[2], thickness=rx * 0.2, flow="angle", flow_angle=90,
             bounce="#5ff0e0", emit="#05181a", seed=seed, gloss=0.1)
    cut = M(rough(ellipse_pts(x, gy - sh, rx * 0.36, rx * 0.13, seed=seed), 0.25, seed + 1))
    c.paint(cut, base="#f4ecd2", shadow="#b8a888", light="#fffbea", thickness=1, ink=0.4, cast=0, accents=0, dabs=0, smear=0,
            streak=0, rim=False, emit="#0c3436", seed=seed + 2)
    ring = M(ellipse_pts(x, gy - sh, rx * 0.24, rx * 0.08, seed=seed + 3))
    c.glaze(ring, "#c8b48a", 0.5, 0.3, mode="mix")
    rnd = random.Random(seed)
    for k in range(5):
        a = math.pi * (0.1 + 0.8 * k / 4) + rnd.random() * 0.3
        tx, ty = x + math.cos(a) * rx * 0.55, gy + 1 - math.sin(a) * rx * 0.08
        c.line([(tx, ty), (tx + (rnd.random() - 0.5) * 3, ty - 2 - rnd.random() * 2)], 0.8, color="#2c4a30", alpha=0.8,
               taper=(1, 0.2))


def glowcaps(variant="A", scale=2.0, seed=31, n=5, picked=-1) -> Canvas:
    """picked: an int leaves that cap as a dark hole (the old P3 sheets); a set/list/tuple of cap indices leaves cut
    stubs (FS-5 pick states).  Variant "C" (FS-5) is the flat-cap form: shorter, wider caps, paler gills."""
    B = variant in ("B", "C")
    C = variant == "C"
    stubs = set(picked) if isinstance(picked, (set, list, tuple, frozenset)) else set()
    c = Canvas(*GLOW_SIZE, scale, seed=seed)
    M = c.mask
    mound = M(rough(ellipse_pts(90, 132, 64, 14, seed=seed), 1.6, seed))
    c.paint2(mound, "moss", base="#3e6a3e", shadow="#16282a", light="#7aa85a", thickness=8, seed=seed)
    for k in range(20):
        x = 32 + k * 5.8
        c.line([(x, 134), (x + 1.5, 125 - (k % 3) * 2.5)], 0.7, color="#9ac46a", alpha=0.6, taper=(1, 0.1))
    shrooms = GLOW_SHROOMS[:n]
    if C:
        shrooms = [(x, gy, hgt * 0.68, rx * 1.18, lean * 0.6, tilt * 0.5) for (x, gy, hgt, rx, lean, tilt) in shrooms]
    gill = ("#f6dcbc", "#9a7078", "#fff6e2") if C else GILL
    rnd = random.Random(seed)
    for i, (x, gy, hgt, rx, lean, tilt) in sorted(enumerate(shrooms), key=lambda t: t[1][1]):
        if i in stubs:
            # use up this cap's random draws so the other caps paint exactly as in the full cluster
            for _ in range(3 * int(6 + rx * 0.25) + (3 if B else 2) + 4):
                rnd.random()
            _glow_stub(c, M, x, gy, rx, seed + 60 + i)
            continue
        if i == picked:
            hole = M(ellipse_pts(x, gy - 1, rx * 0.3, rx * 0.12, seed=i))
            c.flat(hole, "#1a1010", 0.9)
            continue
        tw = (2.5 if B else 1.2) * (rx / 25)
        top = (x + lean * hgt, gy - hgt)
        stem_path = [(x, gy), (x + lean * hgt * 0.3 + tw * 2, gy - hgt * 0.35), (x + lean * hgt * 0.65 - tw * 2, gy - hgt * 0.7), top]
        stem = M(rough(tube_pts(stem_path, [rx * 0.5, rx * 0.36, rx * 0.34, rx * 0.36]), 0.4, i))
        c.paint2(stem, "flesh", base=STEM[0], shadow=STEM[1], light=STEM[2], thickness=rx * 0.3, flow="angle", flow_angle=90,
                 bounce="#5ff0e0", emit="#0e3a40", seed=seed + i, gloss=0.2)
        foot = M(rough(ellipse_pts(x, gy - rx * 0.1, rx * 0.36, rx * 0.17, seed=i + 50), 0.4, i))
        c.paint2(foot, "moss", base="#4a7a44", shadow="#16282a", light="#8ab86a", thickness=2, cast=0.2, detail=0.5)
        sk = M(rough(ellipse_pts(top[0] - lean * hgt * 0.25, gy - hgt * 0.74, rx * 0.38, rx * 0.12, seed=i), 0.4, i + 3))
        c.paint2(sk, "flesh", base=STEM[0], shadow=STEM[1], light=STEM[2], thickness=2, accents=0, detail=0)
        cx, cy = top[0], top[1] - rx * 0.12
        under = M(rough(ellipse_pts(cx, cy + rx * 0.12, rx * 0.98, rx * 0.36, rot=lean * 0.4 + tilt, seed=i + 20), 0.5, i))
        c.paint2(under, "flesh", base=gill[0], shadow=gill[1], light=gill[2], thickness=3, flow="radial", seed=seed + 20 + i)
        for k in range(15):
            a = math.pi * (0.08 + 0.84 * k / 14)
            c.line([(cx, cy + rx * 0.05), (cx - math.cos(a) * rx * 0.92, cy + rx * 0.12 + math.sin(a) * rx * 0.3)],
                   0.4, color="#8a5a5a", alpha=0.6, taper=(0.3, 1), clip=under)
        # lopsided cap
        cp = [(cx - rx, cy + rx * (0.08 + tilt * 0.4)), (cx - rx * 0.72, cy - rx * (0.5 - tilt * 0.3)), (cx - rx * 0.1, cy - rx * 0.74),
              (cx + rx * 0.7, cy - rx * (0.46 + tilt * 0.3)), (cx + rx, cy + rx * (0.06 - tilt * 0.4)), (cx, cy + rx * 0.2)]
        if C:   # flat caps: squash the dome toward the gill line
            cp = [(px, cy + (py - cy) * (0.62 if py < cy else 1.0)) for (px, py) in cp]
        cap = M(rough(catmull(cp, True, 10), rx * 0.04, i + 40, freq=4))
        if i == 1:  # bitten: something took a mouthful
            bite = c.union(M(ellipse_pts(cx + rx * 0.82, cy - rx * 0.32, rx * 0.26, rx * 0.2, seed=1)),
                           M(ellipse_pts(cx + rx * 0.68, cy - rx * 0.5, rx * 0.18, rx * 0.15, seed=2)))
            cap = np.clip(cap - bite, 0, 1)
        spots = np.zeros_like(cap)
        for k in range(int(6 + rx * 0.25)):
            sx = cx + (rnd.random() - 0.5) * rx * 1.5
            sy = cy - rx * 0.1 + (rnd.random() - 0.6) * rx * 0.6
            sr = rx * (0.05 + rnd.random() * 0.08)
            spots = np.maximum(spots, M(rough(ellipse_pts(sx, sy, sr, sr * 0.75, seed=k), sr * 0.12, k)))
        c.paint2(cap, "flesh", base=CAP[0], shadow=CAP[1], light=CAP[2], thickness=rx * 0.55, bounce="#5ff0e0", rim="#9ff4ff",
                 emit="#0a2a5a", seed=seed + 30 + i, gloss=0.75)
        if i == 1:  # pale bitten flesh
            fl = np.clip(blur_ring(bite, c), 0, 1) * cap
            c.glaze(fl, "#dff0ff", 0.8, 0.3, mode="mix")
        c.paint(spots * cap, base="#bffcf0", shadow="#5ad6d0", light="#ffffff", thickness=1.5, ink=0, cast=0, accents=0,
                dabs=0, smear=0, streak=0, rim=False, emit="#4fe8d8", seed=seed + 40 + i)
        c.stroke([(cx - rx * 0.95, cy + rx * 0.1), (cx, cy + rx * 0.22), (cx + rx * 0.95, cy + rx * 0.08)], 1.2, "#9ff4ff", 0.7, taper=(0.2, 1, 0.2))
        # glow dripping from the gills
        for k in range(3 if B else 2):
            dx = cx + (rnd.random() - 0.5) * rx * 1.2
            dy = cy + rx * 0.3
            drip = M(catmull([(dx - 1.2, dy), (dx + 1.2, dy), (dx + 1.4, dy + 3 + k), (dx, dy + 5 + k * 1.5), (dx - 1.4, dy + 3 + k)], True, 4))
            c.paint(drip, base="#aefff0", shadow="#40c8c0", light="#ffffff", thickness=1, ink=0, cast=0, accents=0, dabs=0,
                    smear=0, streak=0, rim=False, emit="#4fe8d8")
        for k in range(2):
            ddx = cx + (rnd.random() - 0.5) * rx
            ddy = cy - rx * (0.2 + rnd.random() * 0.3)
            c.dot(ddx, ddy, rx * 0.05 + 0.6, "#eaffff", 0.9)
    for k, (lx, ly, rot) in enumerate(((32, 136, 0.4), (138, 138, -0.3), (118, 140, 1.2))):
        lf = M(ellipse_pts(lx, ly, 6, 2.6, rot=rot, seed=k))
        c.paint2(lf, "leaf", base="#8a4a2a", shadow="#3a1a20", light="#d08a4a", thickness=1.5, cast=0.3, detail=0)
    c.silhouette(1.2)
    c.finish(grain=0.05, paper=0.06)
    c.glow(10, 2.0)
    return c


def blur_ring(mask, c):
    from paintkit import blur as _b
    b = _b(mask, 1.2 * c.s)
    return np.clip((b - 0.05) * 3.0, 0, 1)


# ======================================================================
# Environment props (VX-1R forest)
# ======================================================================
BARK = ("#4e3a4a", "#1a1024", "#8a7484")
BARK_PALE = ("#9a9488", "#3a3448", "#e0d8c4")


def hero_tree(scale=1.0, seed=41):
    """Ancient gnarled tree: trunk rises out of frame; roots, knot-face, fungi, hollow with a nest."""
    c = Canvas(420, 560, scale, seed=seed)
    M = c.mask
    G = 520
    roots = [[(200, G - 30), (150, G - 8), (96, G + 6), (40, G + 16), (10, G + 30)],
             [(236, G - 28), (290, G - 6), (346, G + 8), (404, G + 24)],
             [(214, G - 14), (220, G + 12), (204, G + 34)],
             [(186, G - 18), (150, G + 18), (128, G + 36)],
             [(250, G - 16), (300, G + 26), (318, G + 40)]]
    for i, r in enumerate(roots):
        m = M(rough(tube_pts(r, [44, 30, 18, 8, 3][:len(r)]), 1.4, i))
        c.paint2(m, "bark", base=BARK[0], shadow=BARK[1], light=BARK[2], thickness=12, seed=seed + 10 + i, bounce="#4a5a4a")
    tp = [(218, G - 10), (200, G - 120), (226, G - 220), (196, G - 330), (222, G - 440), (210, G - 560)]
    trunk = M(rough(tube_pts(tp, [150, 112, 100, 96, 88, 84]), 3.0, seed, freq=7))
    bough = M(rough(tube_pts([(206, G - 330), (270, G - 400), (330, G - 430), (400, G - 440)], [54, 36, 22, 12]), 1.5, 3))
    bough2 = M(rough(tube_pts([(214, G - 260), (150, G - 330), (100, G - 350), (40, G - 344)], [48, 32, 18, 8]), 1.5, 4))
    wood = c.union(trunk, bough, bough2)
    c.paint2(wood, "bark", base=BARK[0], shadow=BARK[1], light=BARK[2], thickness=50, flow="angle", flow_angle=-85,
             seed=seed + 20, bounce="#5a5a6a", rim="#7fb8d8")
    rnd = random.Random(seed)
    for k in range(22):  # twisting ridges
        off = (k - 11) * 6.4
        pts = [(x + off * (1 - j / 10) + math.sin(j * 1.1 + k) * 4, y) for j, (x, y) in enumerate(tp)]
        c.line(pts, 1.2 + rnd.random(), color="#120a18", alpha=0.35 + rnd.random() * 0.3, clip=trunk)
    # knot-face
    for (kx, ky, r) in ((184, G - 250, 11), (226, G - 258, 8)):
        kn = M(rough(ellipse_pts(kx, ky, r, r * 1.25, seed=int(kx)), 1.0, int(ky)))
        c.paint2(kn, "bark", base="#160c1c", shadow="#06040a", light="#3a2a3a", thickness=5, cast=0, accents=0, rim=False, detail=0)
        c.stroke([(kx - r, ky - r * 1.2), (kx, ky - r * 1.6), (kx + r, ky - r * 1.1)], 3.0, "#8a7a8a", 0.5)
    c.line([(176, G - 214), (192, G - 208), (204, G - 216), (220, G - 206)], 2.4)
    # hollow at the base with a nest of twigs and speckled eggs
    hol = M(rough(ellipse_pts(224, G - 64, 24, 30, seed=7), 1.5, 7))
    c.paint2(hol, "bark", base="#120a16", shadow="#05030a", light="#2a1a2a", thickness=10, cast=0, accents=0, rim=False, detail=0)
    nest = M(rough(ellipse_pts(224, G - 44, 20, 9, seed=8), 1.2, 8))
    c.paint2(nest, "straw", base="#7a5a3a", shadow="#2a1a18", light="#c09a60", thickness=5, seed=seed + 40)
    for k in range(10):
        a = rnd.random() * math.pi
        c.line([(224 - math.cos(a) * 22, G - 46 + math.sin(a) * 4), (224 + math.cos(a + 0.4) * 18, G - 40 - math.sin(a) * 3)], 0.9, color="#3a2414", alpha=0.8)
    for k, (ex, ey) in enumerate(((216, G - 50), (226, G - 52), (234, G - 48))):
        egg = M(ellipse_pts(ex, ey, 4.5, 5.6, seed=k))
        c.paint2(egg, "flesh", base="#cfe8e0", shadow="#5a7a8a", light="#ffffff", thickness=3, cast=0.4, emit="#1a4a48", detail=0)
        for j in range(4):
            c.dot(ex - 2 + rnd.random() * 4, ey - 2 + rnd.random() * 4, 0.7, "#3a5a6a", 0.9)
    # shelf fungi
    for i, (fx, fy, rx) in enumerate(((160, G - 150, 26), (150, G - 128, 18), (266, G - 300, 22), (258, G - 282, 15))):
        sh = M(rough(catmull([(fx - rx, fy), (fx - rx * 0.6, fy - rx * 0.45), (fx, fy - rx * 0.55), (fx + rx * 0.7, fy - rx * 0.35),
                              (fx + rx, fy + 2), (fx, fy + rx * 0.25)], True, 8), 0.8, i))
        c.paint2(sh, "flesh", base="#e0a058", shadow="#6a3222", light="#ffe0a0", thickness=8, seed=seed + 30 + i)
        for k in range(3):
            c.line([(fx - rx * 0.8 + k * 4, fy - rx * 0.15 - k * 4), (fx + rx * 0.8 - k * 4, fy - rx * 0.12 - k * 4)], 0.7, alpha=0.4, clip=sh)
    # moss on the north side + hanging strands
    c.scumble(trunk * (np.arange(c.W)[None, :] < 200 * c.s), "#5e7a52", 0.55, 4, 5, 0.6, seed=5)
    for i, (mx, my, ln) in enumerate(((340, G - 430, 110), (380, G - 438, 80), (80, G - 348, 90), (120, G - 340, 60))):
        pts = [(mx + math.sin(j * 0.8 + i) * 3, my + j * ln / 6) for j in range(7)]
        st = M(tube_pts(pts, [9, 8, 6, 5, 4, 2, 1]))
        c.paint2(st, "moss", base="#5e7a52", shadow="#1e2a2a", light="#a8c07a", thickness=3, flow="angle", flow_angle=90, seed=seed + 40 + i)
    # little glowcaps climbing a root
    for (gx, gy) in ((112, G + 4), (124, G + 10), (102, G + 12), (300, G + 16)):
        cap = M(ellipse_pts(gx, gy, 6, 3.4, seed=int(gx)))
        c.paint2(cap, "flesh", base="#5ad6d0", shadow="#1a4a6a", light="#cffff4", thickness=2, cast=0.2, emit="#3fd8d0", accents=0, rim=False, detail=0)
    c.silhouette(1.6)
    c.finish(0.05, 0.06)
    return c, (214, G)


def pale_tree(scale=1.0, seed=51):
    """'Lantern birch': pale, peeling, leaning, with dark eye-like bark scars."""
    c = Canvas(220, 560, scale, seed=seed)
    M = c.mask
    G = 530
    for i, r in enumerate([[(100, G - 10), (60, G + 8), (24, G + 20)], [(124, G - 10), (168, G + 6), (204, G + 18)]]):
        c.paint2(M(rough(tube_pts(r, [28, 16, 4]), 1, i)), "bark", base=BARK_PALE[0], shadow=BARK_PALE[1], light=BARK_PALE[2], thickness=8, seed=seed + i)
    tp = [(112, G), (104, G - 140), (120, G - 280), (130, G - 420), (122, G - 560)]
    trunk = M(rough(tube_pts(tp, [62, 50, 46, 42, 40]), 1.5, seed))
    c.paint2(trunk, "bark", base=BARK_PALE[0], shadow=BARK_PALE[1], light=BARK_PALE[2], thickness=26, flow="angle", flow_angle=-88,
             seed=seed + 5, tex_amt=0.15, rim="#9fd8f0")
    rnd = random.Random(seed)
    for k in range(16):  # dark scars, eye-like
        y = G - 30 - k * 32 - rnd.random() * 10
        x = 104 + (k * 7 % 20) - 10 + (tp[min(4, int((G - y) / 140))][0] - 112)
        w = 10 + rnd.random() * 14
        c.stroke([(x - w / 2, y), (x, y - 2), (x + w / 2, y + 1)], 2.6 + rnd.random() * 1.5, "#2a2230", 0.85, clip=trunk)
    for k in range(6):  # peeling curls
        y = G - 60 - k * 80
        c.stroke([(126, y), (136, y - 4), (138, y + 4)], 2.4, "#f4ecd8", 0.9)
    c.silhouette(1.4)
    c.finish(0.05, 0.06)
    return c, (112, G)


def mossy_log(scale=1.0, seed=61):
    c = Canvas(380, 170, scale, seed=seed)
    M = c.mask
    body = M(rough(tube_pts([(30, 120), (140, 96), (260, 76), (350, 64)], [66, 64, 60, 56]), 1.6, seed))
    c.paint2(body, "bark", base="#5a4450", shadow="#1c1222", light="#9a8090", thickness=30, flow="contour", seed=seed + 1)
    end = M(rough(ellipse_pts(352, 64, 18, 28, rot=-0.15, seed=2), 1.0, 2))
    c.paint2(end, "wood", base="#b08a5a", shadow="#4a2a24", light="#e8c08a", thickness=8, seed=seed + 2)
    for r in (6, 12, 18):
        c.line(ellipse_pts(352, 64, r * 0.62, r, rot=-0.15, n=24)[:-6], 0.7, color="#5a3424", alpha=0.6)
    holl = M(ellipse_pts(352, 64, 9, 15, rot=-0.15, seed=3))
    c.flat(holl, "#150c14", 1.0)
    mossm = body * (np.arange(c.H)[:, None] < (np.linspace(108, 56, c.W)[None, :] * c.s))
    c.paint2(np.clip(mossm, 0, 1), "moss", base="#3a5e3e", shadow="#122020", light="#6e9a5a", thickness=6, seed=seed + 3, ink=0.3)
    for i, (fx, fy) in enumerate(((150, 112), (170, 106), (250, 92))):
        sh = M(catmull([(fx - 12, fy), (fx - 6, fy - 6), (fx + 6, fy - 6), (fx + 12, fy), (fx, fy + 4)], True, 6))
        c.paint2(sh, "flesh", base="#e0a058", shadow="#6a3222", light="#ffe0a0", thickness=4, seed=seed + 10 + i)
    c.silhouette(1.4)
    c.finish(0.05, 0.06)
    return c, (190, 132)


def stone(scale=1.0, seed=71, w=46, h=30):
    c = Canvas(w + 20, h + 20, scale, seed=seed)
    M = c.mask
    m = M(rough(catmull([(10, h + 10), (12, 14), (w * 0.5, 8), (w + 8, 16), (w + 10, h + 10)], True, 8), 1.2, seed, freq=3))
    c.paint2(m, "stone", base="#6a6878", shadow="#1e1e2c", light="#b0b2c0", thickness=h * 0.6, seed=seed)
    c.scumble(m * (np.arange(c.H)[:, None] < (h * 0.6) * c.s), "#5e8a52", 0.6, 2.4, 3, 0.8, seed=seed)
    c.silhouette(1.2)
    c.finish(0.05, 0.06)
    return c, ((w + 20) / 2, h + 10)


def fern(scale=1.0, seed=81, dark=False, size=1.0):
    c = Canvas(160 * size, 120 * size, scale, seed=seed)
    M = c.mask
    rnd = random.Random(seed)
    base = (80 * size, 112 * size)
    col = ("#2e4a3a", "#0e1a1c", "#5a8a5a") if not dark else ("#18242a", "#06080c", "#2e4a4a")
    for k in range(9):
        a = math.pi * (0.12 + 0.76 * k / 8) + (rnd.random() - 0.5) * 0.2
        L = (60 + rnd.random() * 30) * size
        tip = (base[0] - math.cos(a) * L, base[1] - math.sin(a) * L * 0.75)
        mid = ((base[0] + tip[0]) / 2 - math.cos(a + 0.4) * 10 * size, (base[1] + tip[1]) / 2 - 14 * size)
        frond = M(tube_pts([base, mid, tip], [4 * size, 14 * size, 1]))
        c.paint2(frond, "leaf", base=col[0], shadow=col[1], light=col[2], thickness=3, seed=seed + k, ink=0.6, cast=0.4)
        for j in range(1, 7):  # leaflets
            t = j / 7
            px = base[0] + (mid[0] - base[0]) * t * 2 if t < 0.5 else mid[0] + (tip[0] - mid[0]) * (t * 2 - 1)
            py = base[1] + (mid[1] - base[1]) * t * 2 if t < 0.5 else mid[1] + (tip[1] - mid[1]) * (t * 2 - 1)
            for sd in (-1, 1):
                c.stroke([(px * 1, py), (px + sd * 6 * size * (1 - t * 0.5), py - 4 * size)], 2.2 * size, col[2] if sd < 0 else col[0], 0.6)
    c.silhouette(1.0)
    c.finish(0.04, 0.05)
    return c, base


def lantern_pod(scale=1.0, seed=91):
    """Unusual plant: a crooked stalk hanging warm glowing seed-pods (moths love it)."""
    c = Canvas(130, 200, scale, seed=seed)
    M = c.mask
    st = M(rough(tube_pts([(64, 192), (58, 140), (70, 90), (60, 40), (44, 24)], [8, 6, 5, 4, 2]), 0.4, seed))
    c.paint2(st, "leaf", base="#4a5a3a", shadow="#141c18", light="#8aa060", thickness=3, seed=seed)
    for k, (x, y, r) in enumerate(((44, 30, 7), (70, 92, 8.5), (56, 130, 6.5), (78, 60, 6))):
        c.line([(x, y - r - 6), (x + 1, y - r)], 0.9)
        pod = M(rough(catmull([(x, y - r), (x + r * 0.9, y - r * 0.1), (x + r * 0.5, y + r), (x - r * 0.5, y + r), (x - r * 0.9, y - r * 0.1)], True, 6), 0.4, k))
        c.paint2(pod, "glass", base="#ffb44a", shadow="#b04a2a", light="#fff0b0", thickness=4, emit="#ff9a3a", rim=False, seed=seed + k)
        c.line([(x - r * 0.3, y - r * 0.6), (x - r * 0.35, y + r * 0.6)], 0.6, color="#8a3a1a", alpha=0.7)
    for k, (x, y) in enumerate(((60, 186), (66, 180))):
        lf = M(tube_pts([(64, 190), (x + (k * 2 - 1) * 26, y - 14), (x + (k * 2 - 1) * 40, y - 4)], [2, 10, 1]))
        c.paint2(lf, "leaf", base="#3e5a3a", shadow="#101a16", light="#7a9a5a", thickness=3)
    c.silhouette(1.0)
    c.finish(0.04, 0.05)
    return c, (64, 192)


def bladder_vine(scale=1.0, seed=101):
    """Unusual plant: curling vine with translucent breathing bladders."""
    c = Canvas(150, 120, scale, seed=seed)
    M = c.mask
    path = [(20, 110), (40, 80), (76, 70), (100, 48), (96, 26), (80, 24), (82, 36)]
    vine = M(tube_pts(path, [7, 6, 5, 4, 3, 2, 1]))
    c.paint2(vine, "leaf", base="#5a4a6a", shadow="#1a1426", light="#9a8ab0", thickness=3, seed=seed)
    for k, (x, y, r) in enumerate(((44, 92, 11), (70, 80, 9), (106, 62, 8), (118, 98, 13))):
        b = M(rough(ellipse_pts(x, y, r, r * 0.85, seed=k), 0.5, k))
        c.paint2(b, "glass", base="#b8a0e0", shadow="#4a3a7a", light="#f4eaff", thickness=r * 0.7, gloss=0.9, emit="#3a2a6a", seed=seed + k)
        c.line([(x - r * 0.5, y), (x + r * 0.5, y - r * 0.2)], 0.5, color="#4a3a7a", alpha=0.6)
    c.silhouette(1.0)
    c.finish(0.04, 0.05)
    return c, (60, 112)


def whisper_frond(scale=1.0, seed=111):
    """Unusual plant: tall fronds ending in tight fiddlehead curls that lean toward sound."""
    c = Canvas(120, 220, scale, seed=seed)
    M = c.mask
    for k, (tx, lean) in enumerate(((40, -18), (62, 4), (84, 22))):
        pts = [(60, 214), (60 + lean * 0.3, 150), (tx + lean * 0.6, 80), (tx + lean, 40)]
        f = M(tube_pts(pts, [6, 5, 4, 3]))
        c.paint2(f, "leaf", base="#3a6a5a", shadow="#0e2020", light="#7ab09a", thickness=3, seed=seed + k)
        cx, cy = tx + lean, 34
        curl = [(cx + math.cos(a) * (10 - a * 1.2), cy + math.sin(a) * (10 - a * 1.2)) for a in np.linspace(0, 5.5, 14)]
        cm = M(tube_pts([pts[-1]] + curl, [3.5] + [3.5 - i * 0.2 for i in range(14)]))
        c.paint2(cm, "leaf", base="#4a8a6a", shadow="#0e2020", light="#a8e0c0", thickness=2, seed=seed + 10 + k, emit="#0a3a30")
        for j in range(5):
            y = 200 - j * 30
            x = 60 + (tx + lean - 60) * (214 - y) / 180
            c.stroke([(x, y), (x - 8, y - 6)], 2.0, "#4a7a6a", 0.8)
            c.stroke([(x, y), (x + 8, y - 6)], 2.0, "#2a5a4a", 0.8)
    c.silhouette(1.0)
    c.finish(0.04, 0.05)
    return c, (60, 214)


def berry_bush(scale=1.0, seed=121):
    c = Canvas(170, 120, scale, seed=seed)
    M = c.mask
    for i, (x, y, rx, ry) in enumerate(((60, 80, 44, 32), (110, 74, 46, 36), (86, 54, 40, 30))):
        cl = M(scallop_pts(x, y, rx, ry, bumps=8, depth=0.18, seed=i + seed))
        c.paint2(cl, "foliage", base="#2a4436", shadow="#0a141a", light="#557a5a", thickness=20, seed=seed + i, rim="#6fa8b8")
    rnd = random.Random(seed)
    for k in range(14):
        x, y = 40 + rnd.random() * 100, 50 + rnd.random() * 50
        c.dot(x, y, 2.6, "#b03a5a", 1.0)
        c.dot(x - 0.8, y - 0.8, 0.8, "#ffd0e0", 0.9)
    c.silhouette(1.2)
    c.finish(0.04, 0.05)
    return c, (85, 112)


def held_cap(c, x, y, r=9.0, seed=5):
    """FS-5: a picked glowcap held in a mitten at (x, y) (units, the mitten centre): a short stem going into the mitten
    and the glowing cap above it.  Paint after the figure with the canvas transforms set to the hand (c.part("bmitt"))."""
    M = c.mask
    stem = M(rough(tube_pts([(x, y + r * 0.2), (x + r * 0.1, y - r * 0.75)], [r * 0.32, r * 0.26]), 0.25, seed))
    c.paint2(stem, "flesh", base=STEM[0], shadow=STEM[1], light=STEM[2], thickness=r * 0.2, bounce="#5ff0e0",
             emit="#0e3a40", seed=seed)
    cx, cy = x + r * 0.15, y - r * 0.95
    under = M(ellipse_pts(cx, cy + r * 0.14, r * 0.95, r * 0.32, seed=seed + 1))
    c.paint2(under, "flesh", base=GILL[0], shadow=GILL[1], light=GILL[2], thickness=2, seed=seed + 2)
    cp = [(cx - r, cy + r * 0.1), (cx - r * 0.7, cy - r * 0.5), (cx, cy - r * 0.72), (cx + r * 0.72, cy - r * 0.46),
          (cx + r, cy + r * 0.08), (cx, cy + r * 0.2)]
    cap = M(rough(catmull(cp, True, 8), r * 0.05, seed + 3, freq=4))
    c.paint2(cap, "flesh", base=CAP[0], shadow=CAP[1], light=CAP[2], thickness=r * 0.5, bounce="#5ff0e0", rim="#9ff4ff",
             emit="#0a2a5a", seed=seed + 4, gloss=0.75)
    rnd = random.Random(seed)
    spots = np.zeros_like(cap)
    for k in range(5):
        sx, sy = cx + (rnd.random() - 0.5) * r * 1.3, cy - r * 0.15 + (rnd.random() - 0.6) * r * 0.5
        sr = r * (0.07 + rnd.random() * 0.07)
        spots = np.maximum(spots, M(ellipse_pts(sx, sy, sr, sr * 0.75, seed=k)))
    c.paint(spots * cap, base="#bffcf0", shadow="#5ad6d0", light="#ffffff", thickness=1.5, ink=0, cast=0, accents=0,
            dabs=0, smear=0, streak=0, rim=False, emit="#4fe8d8", seed=seed + 5)
    c.ink_edge(np.clip(cap + under + stem, 0, 1), 1.0, seed=seed + 6, breaks=0.3)
