"""P3 shared designs painted with Paintkit.

Each function paints one design onto its own transparent Canvas and returns it.
Units are design units; `scale` = pixels per unit.
"""
from __future__ import annotations

import math
import random

import numpy as np

from paintkit import Canvas, INK, catmull, ellipse_pts, hexc, scallop_pts, tube_pts

# ---------------------------------------------------------------- palette
PAL = {
    "hood": ("#6b3f7a", "#2b1636", "#b07cb0"),
    "hood_lining": ("#2a1530", "#140a1c", "#4a2a50"),
    "cloak": ("#2f566b", "#152036", "#5a96a0"),
    "apron": ("#d6c4a0", "#6e6280", "#f0e2c2"),
    "scarf": ("#e2702c", "#862a2c", "#ffb866"),
    "skin": ("#f2c6a0", "#a8707a", "#fff0da"),
    "hair": ("#7a3426", "#3a1420", "#b8603a"),
    "trousers": ("#3b3150", "#18122a", "#5d5478"),
    "boots": ("#5e3a2a", "#261420", "#9a6a46"),
    "wood": ("#a4703c", "#40242a", "#dca066"),
    "brass": ("#c8953e", "#5a3224", "#ffe08a"),
    "mitt": ("#c65a48", "#5e2030", "#f29070"),
    "basket": ("#b9844a", "#4e2c2a", "#ecc07a"),
    "leaf": ("#6f9a44", "#24402e", "#b6d86a"),
    "leather": ("#6a3e2a", "#2a1420", "#a8704a"),
    "metal": ("#98a2b4", "#3a3a5a", "#eef4ff"),
}

WARM_BOUNCE = "#e09a6a"


def P(c: Canvas, m, key, **kw):
    b, s, l = PAL[key]
    kw.setdefault("bounce", None)
    return c.paint(m, base=b, shadow=s, light=l, **kw)


# ======================================================================
# Forager — front three-quarter view
# ======================================================================
FORAGER_SIZE = (230, 262)
FORAGER_FOOT = (112, 250)


def forager_front(scale=2.0, expression="neutral", seed=11) -> Canvas:
    c = Canvas(*FORAGER_SIZE, scale, seed=seed)
    M = c.mask

    # --- basket on the back (behind everything)
    basket = M(catmull([(38, 100), (60, 94), (82, 96), (86, 146), (62, 152), (42, 148)], True, 8))
    # herbs / produce poking out of the basket
    for i, (path, w) in enumerate([
        ([(48, 100), (40, 82), (30, 64)], [7, 6, 2]),
        ([(56, 98), (54, 76), (58, 56)], [8, 7, 2]),
        ([(66, 98), (72, 80), (80, 66)], [6, 5, 2]),
    ]):
        leaf = M(tube_pts(path, w))
        P(c, leaf, "leaf", thickness=3, ink_w=1.0, accents=0.3, seed=seed + 40 + i, flow="contour")
        c.line(path, 0.6, color="#24402e", alpha=0.7)
    root = M(tube_pts([(44, 104), (32, 92), (22, 84)], [11, 8, 2]))
    c.paint(root, base="#9a4a7a", shadow="#3e1838", light="#e08ab0", thickness=5, ink_w=1.1, seed=seed + 44)
    for t in (0.3, 0.55, 0.75):
        x, y = 44 - 22 * t, 104 - 20 * t
        c.line([(x - 2, y - 3), (x + 3, y + 2)], 0.5, alpha=0.6)
    shroom = M(ellipse_pts(74, 94, 10, 6, wobble=0.05, seed=3))
    c.paint(shroom, base="#e8a050", shadow="#7a3a2a", light="#ffd896", thickness=5, gloss=0.4, ink_w=1.0, seed=seed + 45)
    P(c, basket, "basket", thickness=14, flow="angle", flow_angle=0, ink_w=1.6, seed=seed + 1)
    # weave
    for yy in range(102, 150, 7):
        c.stroke([(40, yy + 1), (62, yy - 2), (84, yy + 1)], 1.6, "#5a3424", alpha=0.55, clip=basket)
    for xx in range(44, 86, 8):
        c.stroke([(xx, 98), (xx + 1, 124), (xx, 150)], 1.0, "#f0c888", alpha=0.35, clip=basket)
    rim = M(tube_pts([(36, 100), (60, 93), (86, 97)], [7, 7, 6]))
    P(c, rim, "basket", thickness=4, ink_w=1.2, seed=seed + 2)

    # --- back arm
    barm = M(tube_pts([(86, 124), (74, 148), (70, 166)], [17, 14, 13]))
    P(c, barm, "cloak", thickness=8, ink_w=1.4, seed=seed + 3)
    P(c, M(ellipse_pts(69, 170, 8, 7.5, wobble=0.08, seed=5)), "mitt", thickness=5, ink_w=1.2, seed=seed + 4)

    # --- legs and boots
    for i, (path, bx) in enumerate([([(102, 204), (100, 234)], 99), ([(124, 204), (127, 234)], 128)]):
        P(c, M(tube_pts(path, [13, 12])), "trousers", thickness=6, ink_w=1.2, seed=seed + 5 + i, accents=0.2)
        boot = M(catmull([(bx - 11, 236), (bx + 2, 232), (bx + 12, 238), (bx + 12, 246), (bx - 12, 247)], True, 8))
        P(c, boot, "boots", thickness=6, ink_w=1.4, gloss=0.25, seed=seed + 7 + i)
        c.stroke([(bx - 8, 239), (bx + 2, 236)], 1.4, "#c08a5a", alpha=0.7, clip=boot)

    # --- cloak (bell)
    cloak_pts = catmull([(84, 116), (112, 110), (140, 116), (152, 150), (167, 204), (156, 214), (140, 208),
                         (126, 216), (110, 209), (94, 216), (78, 209), (60, 214), (56, 204), (70, 150)], True, 8)
    cloak = M(cloak_pts)
    P(c, cloak, "cloak", thickness=26, flow="angle", flow_angle=90, bounce=WARM_BOUNCE, ink_w=1.8, seed=seed + 9)
    # lining peeking at the hem
    for (x0, x1) in ((60, 78), (140, 156)):
        lip = M(tube_pts([(x0, 211), ((x0 + x1) / 2, 209), (x1, 211)], [3, 4, 3]))
        c.paint(lip, base="#a84a3a", shadow="#4a1a28", light="#e07a5a", thickness=2, ink_w=0.8, cast=0, accents=0)
    # folds
    for path in ([(78, 160), (72, 190), (70, 210)], [(148, 160), (154, 190), (158, 206)],
                 [(126, 170), (128, 196), (126, 214)], [(96, 180), (94, 212)]):
        c.line(path, 1.2, alpha=0.6, clip=cloak)
        c.stroke([(x + 2.2, y) for x, y in path], 1.6, "#5a96a0", alpha=0.35, clip=cloak)
    # patch
    patch = M(catmull([(146, 176), (158, 174), (160, 188), (147, 190)], True, 3))
    c.paint(patch, base="#b48a3c", shadow="#5a3a24", light="#e8c070", thickness=3, ink_w=0.9, seed=seed + 10, cast=0.4)
    for k in range(5):
        y = 176 + k * 3
        c.line([(144.5, y), (146.5, y + 1)], 0.5, color="#f2e4c0", alpha=0.9)

    # --- apron
    apron = M(catmull([(92, 140), (112, 138), (133, 140), (140, 202), (114, 208), (86, 202)], True, 8))
    P(c, apron, "apron", thickness=10, flow="angle", flow_angle=90, ink_w=1.3, seed=seed + 12)
    pocket = M(catmull([(102, 172), (126, 172), (124, 188), (104, 188)], True, 4))
    P(c, pocket, "apron", thickness=4, ink_w=1.0, seed=seed + 13, cast=0.5)
    c.line([(103, 175), (125, 175)], 0.5, alpha=0.5, color="#7c6f86")
    # stains: berry juice + soot (it's a cook's apron)
    c.glaze(M(ellipse_pts(122, 158, 4, 3, wobble=0.3, seed=9)), "#7a2a5a", 0.45, 0.8, mode="mix")
    c.glaze(M(ellipse_pts(97, 194, 5, 2.5, wobble=0.3, seed=10)), "#4a3a3a", 0.35, 1.0, mode="mix")
    # a spoon in the apron pocket
    P(c, M(tube_pts([(118, 166), (120, 178)], [2.4, 2.4])), "wood", thickness=1.5, ink_w=0.7, accents=0, cast=0.3)
    P(c, M(ellipse_pts(117.5, 164.5, 3, 2.2, seed=2)), "wood", thickness=2, ink_w=0.7, accents=0)

    # --- belt, ladle, spice pouches
    belt = M(tube_pts([(84, 146), (112, 151), (141, 145)], [7, 7, 7]))
    P(c, belt, "leather", thickness=4, ink_w=1.1, gloss=0.2, seed=seed + 14)
    P(c, M(catmull([(107, 146), (117, 146), (117, 155), (107, 155)], True, 3)), "brass", thickness=3, ink_w=0.9, gloss=0.6, cast=0.2)
    for (px, py, rx, ry, col, sh, li) in ((90, 162, 7.5, 9.5, "#8c3a2a", "#3a1222", "#d06a48"),
                                          (101, 166, 6.5, 8.5, "#c49a36", "#5a3a22", "#f4d276")):
        pm = M(ellipse_pts(px, py + 2, rx, ry, wobble=0.1, seed=int(px)))
        c.paint(pm, base=col, shadow=sh, light=li, thickness=6, ink_w=1.1, seed=seed + int(px))
        c.line([(px - rx * 0.6, py - ry * 0.55), (px + rx * 0.6, py - ry * 0.6)], 0.9, alpha=0.9)
        c.line([(px, py - ry * 0.6), (px - 2, py - ry - 2)], 0.6, alpha=0.8)
    # ladle hanging on the right hip
    P(c, M(tube_pts([(131, 148), (135, 166), (137, 180)], [3.4, 3.2, 3.0])), "wood", thickness=2, ink_w=1.0)
    bowl = M(ellipse_pts(138, 188, 9, 7, rot=-0.15, seed=4))
    P(c, bowl, "metal", thickness=6, gloss=0.9, ink_w=1.2, seed=seed + 15)
    inner = M(ellipse_pts(138.5, 186.5, 6.2, 3.6, rot=-0.15, seed=5))
    c.paint(inner, base="#4a4a68", shadow="#22223a", light="#8a92aa", thickness=2, ink_w=0.6, cast=0, accents=0, rim=False)
    c.stroke([(133, 190), (139, 193.5)], 1.1, "#ffffff", alpha=0.55)

    # --- scarf
    tail = M(tube_pts([(96, 126), (88, 146), (82, 164)], [12, 10, 8]))
    P(c, tail, "scarf", thickness=6, flow="angle", flow_angle=100, ink_w=1.3, seed=seed + 16)
    for x in (78.5, 81.5, 84.5, 87):
        c.line([(x + 1.5, 163), (x, 170)], 0.9, color="#e2702c", alpha=0.95, taper=(1, 0.5))
    wrap = M(tube_pts([(82, 119), (100, 128), (122, 129), (144, 119)], [14, 15, 15, 13]))
    P(c, wrap, "scarf", thickness=7, flow="angle", flow_angle=10, ink_w=1.4, seed=seed + 17)
    c.line([(90, 121), (110, 127), (132, 124)], 0.8, alpha=0.5, clip=wrap)
    P(c, M(ellipse_pts(98, 128, 7, 6, wobble=0.1, seed=7)), "scarf", thickness=5, ink_w=1.2, seed=seed + 18)

    # --- front arm, pole, lantern
    pole = M(tube_pts([(138, 238), (150, 160), (165, 92), (171, 64)], [4.8, 4.6, 4.2, 3.6]))
    P(c, pole, "wood", thickness=2.5, flow="angle", flow_angle=-75, ink_w=1.1, seed=seed + 19)
    fork = M(tube_pts([(170, 72), (182, 60), (192, 61)], [3.4, 3.0, 2.6]))
    P(c, fork, "wood", thickness=2, ink_w=1.0, seed=seed + 20)
    c.line([(191, 62), (191, 74)], 0.6, color="#3a2a2a", alpha=0.9, taper=(1, 1))
    _lantern(c, 191, 74, seed)
    farm = M(tube_pts([(139, 124), (151, 142), (153, 158)], [17, 14, 13]))
    P(c, farm, "cloak", thickness=8, ink_w=1.4, seed=seed + 21, bounce=WARM_BOUNCE)
    P(c, M(ellipse_pts(153, 162, 8.5, 8, wobble=0.08, seed=6)), "mitt", thickness=5, ink_w=1.2, seed=seed + 22)
    c.line([(146, 160), (160, 159)], 0.7, alpha=0.6)

    # --- head
    _head_front(c, expression, seed)
    c.finish()
    c.glow(7, 1.0)
    return c


def _lantern(c: Canvas, x, y, seed):
    M = c.mask
    ring = M(ellipse_pts(x, y + 1, 2.4, 2.4, seed=1))
    P(c, ring, "brass", thickness=1, ink_w=0.6, accents=0, cast=0)
    cap = M(catmull([(x - 8, y + 9), (x, y + 3), (x + 8, y + 9), (x + 6, y + 10), (x - 6, y + 10)], True, 4))
    P(c, cap, "brass", thickness=4, gloss=0.7, ink_w=1.0, seed=seed + 30)
    glass = M(catmull([(x - 7, y + 10), (x + 7, y + 10), (x + 8, y + 26), (x - 8, y + 26)], True, 4))
    c.paint(glass, base="#ffd27a", shadow="#e08a3a", light="#fff8d8", thickness=6, ink_w=1.0, rim=False,
            emit="#ffb054", dabs=0.5, accents=0, seed=seed + 31)
    flame = M(ellipse_pts(x, y + 19, 2.6, 4.2, seed=2))
    c.flat(flame, "#ffffff", 0.95)
    for dx in (-4, 0, 4):
        c.line([(x + dx, y + 10), (x + dx * 1.12, y + 26)], 0.7, color="#5a3224", alpha=0.95, taper=(1, 1))
    base = M(catmull([(x - 9, y + 26), (x + 9, y + 26), (x + 7, y + 31), (x - 7, y + 31)], True, 3))
    P(c, base, "brass", thickness=3, gloss=0.6, ink_w=1.0, seed=seed + 32)


def _head_front(c: Canvas, expression, seed):
    M = c.mask
    hx, hy = 112, 86
    tilt = {"curious": -0.10, "startled": 0.0, "pleased": 0.06}.get(expression, 0.0)

    def R(px, py):  # rotate head points around the neck for a slight tilt
        dx, dy = px - 112, py - 132
        cs, sn = math.cos(tilt), math.sin(tilt)
        return (112 + dx * cs - dy * sn, 132 + dx * sn + dy * cs)

    def RP(pts):
        return [R(*p) for p in pts]

    # hood body + crooked tip
    hood = c.union(M(RP(ellipse_pts(hx, hy, 55, 48, wobble=0.035, seed=8))),
                   M(RP(tube_pts([(98, 50), (84, 30), (66, 17), (52, 18)], [40, 26, 13, 7]))))
    P(c, hood, "hood", thickness=26, bounce=WARM_BOUNCE, ink_w=2.0, seed=seed + 50)
    # seam + stitching, crease toward the tip
    c.line(RP([(112, 40), (110, 60), (113, 76)]), 0.9, alpha=0.45, clip=hood)
    c.line(RP([(86, 36), (72, 28), (60, 24)]), 0.8, alpha=0.45, clip=hood)
    for k in range(6):
        px, py = R(114 + k * 0.3, 44 + k * 6)
        c.line([(px - 1.6, py), (px + 1.6, py + 0.8)], 0.45, color="#d9a8d8", alpha=0.8, taper=(1, 1))
    tassel = M(RP(ellipse_pts(50, 19, 5.5, 5.5, wobble=0.15, seed=12)))
    P(c, tassel, "brass", thickness=4, gloss=0.6, ink_w=1.0, seed=seed + 51)

    # opening (lining) + face
    opening = M(RP(ellipse_pts(114, 97, 35, 31, wobble=0.03, seed=13)))
    P(c, opening, "hood_lining", thickness=8, ink_w=0.0, cast=0, accents=0.2, rim=False)
    face = M(RP(ellipse_pts(115, 101, 31, 27.5, wobble=0.02, seed=14)))
    P(c, face, "skin", thickness=16, ink_w=1.3, cast=0.8, seed=seed + 52, bounce="#f08a6a", rim_amt=0.35)
    # blush
    blush = 0.55 if expression == "pleased" else 0.32
    for bx in (98, 132):
        c.glaze(M(RP(ellipse_pts(bx, 109, 6.5, 4, seed=bx))), "#f06a6a", blush, 2.0, mode="mix")
    # freckles
    rnd = random.Random(4)
    for _ in range(9):
        fx, fy = 104 + rnd.random() * 24, 104 + rnd.random() * 6
        if 111 < fx < 118:
            continue
        c.dot(*R(fx, fy), 0.55, "#b8705a", 0.7)
    # hair: a few chunky locks swept to one side, painted with form
    locks = [([(92, 70), (90, 84), (86, 98)], [9, 8, 1]), ([(102, 66), (104, 80), (98, 92)], [11, 10, 1]),
             ([(114, 66), (118, 78), (113, 90)], [12, 10, 1]), ([(126, 68), (132, 80), (128, 90)], [11, 9, 1]),
             ([(136, 72), (142, 86), (142, 98)], [9, 7, 1])]
    for i, (path, w) in enumerate(locks):
        lk = M(RP(tube_pts(path, w))) * opening
        P(c, lk, "hair", thickness=4, flow="contour", ink_w=0.9, cast=0.7, accents=0.4, seed=seed + 60 + i)
        c.stroke(RP([(x - 1.5, y) for x, y in path[:2]]), 1.2, PAL["hair"][2], 0.55, clip=lk)
    # soft fabric lip of the hood opening (rim-lit, lighter than the hood)
    lip = M(RP(tube_pts([(80, 108), (84, 78), (114, 64), (144, 76), (149, 106)], [4, 6, 7, 6, 4])))
    c.paint(lip, base="#8a5498", shadow="#43234e", light="#c898c8", thickness=3, ink_w=1.2, cast=0.6, seed=seed + 53)

    _face(c, expression, R)


def _face(c: Canvas, ex, R):
    M = c.mask
    eyes = [(101.5, 100, 7.2, 9.0), (128, 99, 6.6, 8.4)]
    if ex == "pleased":
        for (x, y, rx, ry) in eyes:
            c.line([R(x - rx, y + 1), R(x, y - ry * 0.55), R(x + rx, y + 1)], 1.6)
        c.line([R(104, 112), R(114, 119), R(125, 112)], 1.4)
        mouth = M([R(*p) for p in catmull([(106, 113), (114, 118.5), (123, 113), (114, 116)], True, 4)])
        c.flat(mouth, "#7a2a3a", 0.9)
    else:
        big = 1.18 if ex == "startled" else 1.0
        for i, (x, y, rx, ry) in enumerate(eyes):
            rx, ry = rx * big, ry * big
            white = M([R(*p) for p in ellipse_pts(x, y, rx, ry, seed=i)])
            c.flat(white, "#fff8ee", 1.0)
            pr = 0.55 if ex == "startled" else 0.82
            look = (-1.2, 0.5) if ex == "curious" else (0.6, 0.8)
            iris = M([R(*p) for p in ellipse_pts(x + look[0], y + look[1], rx * pr, ry * pr, seed=i + 3)])
            c.paint(iris, base="#4a2a24", shadow="#1a0c14", light="#a8683a", thickness=4, ink_w=0, cast=0,
                    accents=0, rim=False, dabs=0, smear=0, streak=0)
            pupil = M([R(*p) for p in ellipse_pts(x + look[0], y + look[1] + 0.6, rx * pr * 0.5, ry * pr * 0.5, seed=i + 5)])
            c.flat(pupil, "#120812", 1.0)
            c.dot(*R(x + look[0] - rx * 0.28, y + look[1] - ry * 0.32), rx * 0.26, "#ffffff", 1.0)
            c.dot(*R(x + look[0] + rx * 0.25, y + look[1] + ry * 0.3), rx * 0.11, "#ffffff", 0.9)
            c.ink_edge(white, 0.9)
            # upper lid: a heavier line
            c.line([R(x - rx - 1, y - 1), R(x - rx * 0.3, y - ry - 0.8), R(x + rx * 0.6, y - ry - 0.4), R(x + rx + 1.2, y - 2)],
                   1.9, taper=(0.4, 1.0, 1.0, 0.3))
            if ex != "startled":
                c.line([R(x - rx * 0.6, y + ry + 0.8), R(x + rx * 0.4, y + ry + 1.1)], 0.5, alpha=0.4)
        # mouth
        if ex == "startled":
            mo = M([R(*p) for p in ellipse_pts(115, 116, 3.6, 4.6, seed=9)])
            c.flat(mo, "#5a1a2a", 1.0)
            c.ink_edge(mo, 0.7)
            c.dot(*R(147, 82), 2.0, "#bfe8ff", 0.9)  # sweat bead
            c.line([R(147, 78), R(146, 82)], 0.5, color="#7aa8d8")
        elif ex == "curious":
            mo = M([R(*p) for p in ellipse_pts(116, 115, 2.2, 2.4, seed=9)])
            c.flat(mo, "#6a2a34", 1.0)
        else:
            c.line([R(108, 113.5), R(114, 116), R(121, 113)], 1.1)
    # brows
    if ex == "curious":
        brows = [[(95, 86), (101, 85), (107, 87)], [(122, 82), (128, 79.5), (134, 81)]]
    elif ex == "startled":
        brows = [[(94, 83), (101, 80), (107, 82)], [(122, 81), (128, 78), (134, 80)]]
    else:
        brows = [[(95, 87), (101, 86), (107, 88)], [(122, 86.5), (128, 85.5), (134, 87)]]
    for b in brows:
        c.line([R(*p) for p in b], 1.3, color="#4a1e22", taper=(0.3, 1, 0.3))
    # nose
    c.line([R(115, 106.5), R(117, 109), R(114.5, 110)], 0.8, alpha=0.75)
    c.dot(*R(116.2, 107.8), 0.8, "#ffffff", 0.6)


# ======================================================================
# Forager — back three-quarter view (walking away)
# ======================================================================

def forager_back(scale=2.0, seed=12) -> Canvas:
    c = Canvas(*FORAGER_SIZE, scale, seed=seed)
    M = c.mask
    # pole and lantern now on the viewer's left
    pole = M(tube_pts([(84, 236), (74, 160), (60, 92), (55, 64)], [4.8, 4.6, 4.2, 3.6]))
    P(c, pole, "wood", thickness=2.5, flow="angle", flow_angle=-105, ink_w=1.1, seed=seed + 1)
    P(c, M(tube_pts([(56, 72), (44, 60), (34, 61)], [3.4, 3.0, 2.6])), "wood", thickness=2, ink_w=1.0)
    c.line([(35, 62), (35, 74)], 0.6, color="#3a2a2a", alpha=0.9, taper=(1, 1))
    _lantern(c, 35, 74, seed)
    for i, (path, bx) in enumerate([([(100, 204), (99, 232)], 98), ([(124, 204), (126, 232)], 127)]):
        P(c, M(tube_pts(path, [13, 12])), "trousers", thickness=6, ink_w=1.2, seed=seed + 5 + i)
        sole = M(catmull([(bx - 10, 233), (bx + 10, 233), (bx + 11, 243), (bx - 11, 243)], True, 5))
        P(c, sole, "boots", thickness=5, ink_w=1.3, seed=seed + 7 + i)
    cloak = M(catmull([(84, 112), (112, 106), (140, 112), (154, 150), (168, 204), (156, 214), (140, 208),
                       (126, 216), (110, 209), (94, 216), (78, 209), (58, 214), (56, 204), (70, 150)], True, 8))
    P(c, cloak, "cloak", thickness=26, flow="angle", flow_angle=90, ink_w=1.8, seed=seed + 9, bounce=WARM_BOUNCE)
    for path in ([(80, 170), (74, 208)], [(146, 170), (156, 206)], [(112, 190), (112, 214)]):
        c.line(path, 1.2, alpha=0.55, clip=cloak)
    arm = M(tube_pts([(86, 124), (76, 148), (74, 160)], [17, 14, 13]))
    P(c, arm, "cloak", thickness=8, ink_w=1.4, seed=seed + 10)
    P(c, M(ellipse_pts(73, 163, 8.5, 8, seed=6)), "mitt", thickness=5, ink_w=1.2)
    # basket: the big read from behind
    basket = M(catmull([(80, 106), (112, 100), (146, 106), (148, 168), (114, 176), (80, 168)], True, 8))
    P(c, basket, "basket", thickness=18, flow="angle", flow_angle=0, ink_w=1.8, seed=seed + 11, bounce=WARM_BOUNCE)
    for yy in range(110, 174, 7):
        c.stroke([(80, yy + 1), (114, yy - 3), (148, yy + 1)], 1.7, "#5a3424", alpha=0.55, clip=basket)
    for xx in range(84, 148, 8):
        c.stroke([(xx, 104), (xx + 1, 140), (xx, 176)], 1.0, "#f0c888", alpha=0.35, clip=basket)
    for (sx, sy) in ((92, 104), (134, 104)):
        c.line([(sx, sy), (sx + 2, 130), (sx, 168)], 2.6, color="#6a3e2a", alpha=0.95, taper=(1, 1, 1))
    for i, (path, w) in enumerate([([(92, 104), (86, 82), (80, 62)], [8, 6, 2]), ([(104, 102), (106, 78), (112, 60)], [8, 7, 2]),
                                   ([(130, 102), (140, 84), (150, 72)], [7, 6, 2])]):
        P(c, M(tube_pts(path, w)), "leaf", thickness=3, ink_w=1.0, seed=seed + 40 + i)
    P(c, M(ellipse_pts(120, 100, 11, 6.5, seed=3)), "leaf", thickness=4, ink_w=1.0)
    c.paint(M(ellipse_pts(120, 98, 10, 6, wobble=0.05, seed=3)), base="#e8a050", shadow="#7a3a2a", light="#ffd896",
            thickness=5, gloss=0.4, ink_w=1.0)
    # hood from behind
    hood = c.union(M(ellipse_pts(112, 76, 50, 44, wobble=0.035, seed=8)),
                   M(tube_pts([(126, 40), (140, 22), (158, 12), (172, 14)], [38, 24, 12, 7])))
    P(c, hood, "hood", thickness=26, ink_w=2.0, seed=seed + 50, bounce=WARM_BOUNCE)
    c.line([(112, 34), (110, 76), (112, 112)], 1.0, alpha=0.5, clip=hood)
    for k in range(9):
        c.line([(109.5, 40 + k * 8), (113.5, 41 + k * 8)], 0.45, color="#d9a8d8", alpha=0.8, taper=(1, 1))
    P(c, M(ellipse_pts(174, 15, 5.5, 5.5, wobble=0.15, seed=12)), "brass", thickness=4, gloss=0.6, ink_w=1.0)
    wrap = M(tube_pts([(80, 112), (112, 122), (146, 112)], [12, 13, 11]))
    P(c, wrap, "scarf", thickness=6, ink_w=1.3, seed=seed + 17)
    P(c, M(tube_pts([(132, 118), (146, 140), (152, 162)], [11, 9, 7])), "scarf", thickness=6, ink_w=1.3, seed=seed + 18)
    c.finish()
    c.glow(7, 1.0)
    return c


# ======================================================================
# Snoutroot
# ======================================================================
SNOUT_SIZE = (210, 150)
SNOUT_FOOT = (105, 138)

SR = {
    "hide": ("#7d5a52", "#32203a", "#c8987a"),
    "belly": ("#c9a184", "#6a4a5a", "#f2d4b0"),
    "tuber": ("#c4844e", "#5a2a2a", "#f4be7a"),
    "tuber2": ("#8e4e86", "#361634", "#d48ac0"),
    "nose": ("#e48a86", "#7a3040", "#ffc2b0"),
    "ear_in": ("#d87a7a", "#6a2a3a", "#f8b0a0"),
}


def SP(c, m, key, **kw):
    b, s, l = SR[key] if key in SR else PAL[key]
    kw.setdefault("shadow", s)
    return c.paint(m, base=b, light=l, **kw)


def snoutroot(scale=2.0, state="idle", seed=21) -> Canvas:
    c = Canvas(*SNOUT_SIZE, scale, seed=seed)
    M = c.mask
    alert = state == "alert"
    lift = -5 if alert else 0
    bx, by = 118, 76 + lift

    def leg(lx, top, near, k):
        knee = (lx + (4 if near else 3), top + 18)
        foot = (lx - 1, 134)
        m = M(tube_pts([(lx, top), knee, foot], [13, 7, 5]))
        SP(c, m, "hide", thickness=5, ink_w=1.3 if near else 1.1, seed=seed + k, accents=0.2,
           shadow="#20142a" if not near else SR["hide"][1])
        if not near:
            c.shade(m, 0.35)
        for t in (-1, 0, 1):  # split root toes
            c.line([(foot[0] + t * 1.5, 133), (foot[0] + t * 5, 139), (foot[0] + t * 6.5, 140)], 1.3, taper=(1, 0.6, 0.1))

    leg(144, 96 + lift, False, 1)
    leg(84, 98 + lift, False, 2)
    tail = M(tube_pts([(170, 72 + lift), (184, 62 + lift), (188, 48 + lift), (180, 42 + lift)], [9, 6, 4, 2]))
    SP(c, tail, "hide", thickness=4, ink_w=1.0)
    if alert:
        ear_far = M(catmull([(88, 52 + lift), (92, 16), (100, 12), (102, 50 + lift)], True, 6))
    else:
        ear_far = M(catmull([(92, 52), (112, 44), (126, 54), (114, 62)], True, 6))
    SP(c, ear_far, "hide", thickness=6, ink_w=1.2, seed=seed + 3)

    # body: a lumpy tuber
    body = c.union(M(ellipse_pts(bx, by, 56, 33, wobble=0.08, seed=seed)),
                   M(ellipse_pts(bx + 30, by - 6, 26, 22, wobble=0.1, seed=seed + 2)))
    SP(c, body, "hide", thickness=30, flow="contour", bounce="#7a6a9a", ink_w=1.9, seed=seed + 4)
    c.glaze(M(ellipse_pts(110, by + 20, 38, 10, wobble=0.05, seed=2)), hexc(SR["belly"][0]), 0.35, 4.0, mode="mix")
    # root-vein stripes across the back (its "markings")
    for k in range(5):
        x = 92 + k * 14
        c.stroke([(x - 4, by - 30), (x + 2, by - 14), (x - 2, by + 2)], 3.2, "#3a2236", 0.45, taper=(0.6, 1, 0.1), clip=body)
        c.stroke([(x - 1, by - 28), (x + 4, by - 14)], 1.2, "#e4b08a", 0.35, clip=body)
    rnd = random.Random(seed)
    for _ in range(22):
        x, y = 74 + rnd.random() * 96, by - 18 + rnd.random() * 40
        c.line([(x, y), (x + 1.8, y + 0.6)], 0.9, color="#3a2030", alpha=0.5, clip=body)
    for _ in range(8):
        x, y = 84 + rnd.random() * 70, by + 28 + rnd.random() * 4
        c.line([(x, y), (x - 1 + rnd.random() * 2, y + 6 + rnd.random() * 4)], 0.5, alpha=0.7)

    # crop on its back: tubers with sprouting leaf pairs
    for i, (tx, ty, rx, ry, key) in enumerate(((102, 52, 11, 8, "tuber"), (126, 46, 13, 9.5, "tuber2"),
                                                 (148, 52, 9, 7, "tuber"))):
        ty += lift
        sx, sy = tx + 1, ty - ry + 2
        if alert:
            path = [(sx, sy), (sx + (i - 1) * 5, sy - 14), (sx + (i - 1) * 9, sy - 26)]
        else:
            path = [(sx, sy), (sx + (i - 1) * 7 + 3, sy - 10), (sx + (i - 1) * 13 + 8, sy - 15)]
        c.line(path, 1.7, color="#2e2a22", taper=(1, 0.8, 0.4))
        c.line(path, 0.6, color="#b8d880", alpha=0.7, taper=(1, 0.8, 0.2))
        lx, ly = path[-1]
        for side in (-1, 1):
            lf = M(tube_pts([(lx, ly), (lx + side * 6, ly - 4), (lx + side * 11, ly - 2)], [1.5, 5.5, 0.8]))
            P(c, lf, "leaf", thickness=2, ink_w=0.8, accents=0.2, cast=0.3, seed=seed + 60 + i + side)
        tm = M(ellipse_pts(tx, ty, rx, ry, rot=0.3 * (i - 1), wobble=0.12, seed=i + 7))
        SP(c, tm, key, thickness=8, gloss=0.35, ink_w=1.3, seed=seed + 70 + i)
        c.line([(tx - rx * 0.4, ty + ry * 0.1), (tx - rx * 0.1, ty + ry * 0.05)], 0.8, alpha=0.7)
        c.line([(tx + rx * 0.2, ty + ry * 0.4), (tx + rx * 0.45, ty + ry * 0.35)], 0.7, alpha=0.6)

    # head
    hx, hy = 66, 72 + lift
    head = M(ellipse_pts(hx, hy, 28, 24, wobble=0.05, seed=seed + 1))
    SP(c, head, "hide", thickness=18, ink_w=1.8, seed=seed + 8, bounce="#7a6a9a")
    if alert:
        sp = [(46, 78 + lift), (32, 74 + lift), (22, 66 + lift), (18, 58 + lift)]
    else:
        sp = [(46, 82), (32, 88), (22, 96), (18, 104)]
    snout = M(tube_pts(sp, [18, 13, 10, 9]))
    SP(c, snout, "hide", thickness=7, flow="contour", ink_w=1.5, seed=seed + 9)
    for k in range(1, 5):
        t = k / 5
        i = min(int(t * (len(sp) - 1)), len(sp) - 2)
        f = t * (len(sp) - 1) - i
        x = sp[i][0] + (sp[i + 1][0] - sp[i][0]) * f
        y = sp[i][1] + (sp[i + 1][1] - sp[i][1]) * f
        dx, dy = sp[i + 1][0] - sp[i][0], sp[i + 1][1] - sp[i][1]
        l = math.hypot(dx, dy)
        nx, ny = -dy / l, dx / l
        w = 6 - k * 0.7
        c.line([(x + nx * w, y + ny * w), (x - nx * w * 0.5, y - ny * w * 0.5)], 0.7, alpha=0.5, clip=snout)
    # star-nose: fleshy feelers around a pink nose pad
    nx_, ny_ = sp[-1]
    ny_ += -2 if alert else 3
    for k in range(7):
        a = math.tau * k / 7 + 0.3
        fx, fy = nx_ + math.cos(a) * 8.5, ny_ + math.sin(a) * 7.5
        fe = M(tube_pts([(nx_ + math.cos(a) * 3, ny_ + math.sin(a) * 3), (fx, fy)], [3.6, 2.2]))
        SP(c, fe, "nose", thickness=1.5, ink_w=0.7, accents=0, cast=0.2, seed=seed + 80 + k)
    nose = M(ellipse_pts(nx_, ny_, 5, 4.4, wobble=0.08, seed=4))
    SP(c, nose, "nose", thickness=4, gloss=0.9, ink_w=1.1, seed=seed + 10)
    c.dot(nx_ - 1.6, ny_ + 0.6, 0.9, "#3a1020", 1.0)
    c.dot(nx_ + 1.6, ny_ + 0.6, 0.9, "#3a1020", 1.0)
    for k in range(4):
        c.line([(72 + k * 3, 92 + lift), (68 + k * 3.5, 99 + lift)], 0.7, alpha=0.7, taper=(1, 0.1))

    ex, ey = 58, 66 + lift
    if alert:
        ew = M(ellipse_pts(ex, ey, 6, 6.8, seed=3))
        c.flat(ew, "#fff6e8", 1.0)
        c.ink_edge(ew, 0.8)
        c.dot(ex - 0.8, ey + 0.4, 2.0, "#120812", 1.0)
        c.dot(ex - 1.6, ey - 0.8, 0.7, "#ffffff", 1.0)
        c.line([(ex - 7, ey - 9), (ex + 1, ey - 11), (ex + 6, ey - 9)], 1.0)
    else:
        eb = M(ellipse_pts(ex, ey, 4.0, 3.6, seed=3))
        c.flat(eb, "#120812", 1.0)
        c.dot(ex - 1.2, ey - 1.1, 1.1, "#ffffff", 1.0)
        c.line([(ex - 5.5, ey - 3.6), (ex + 4.5, ey - 4.6)], 1.4, taper=(0.4, 1, 0.5))
    if alert:
        ear = M(catmull([(68, 54 + lift), (72, 18), (82, 10), (86, 52 + lift)], True, 6))
        inner = M(catmull([(73, 48 + lift), (76, 24), (81, 18), (82, 48 + lift)], True, 6))
    else:
        ear = M(catmull([(68, 54), (86, 54), (102, 70), (94, 78), (76, 66)], True, 6))
        inner = M(catmull([(74, 57), (86, 58), (96, 70), (90, 73), (78, 64)], True, 6))
    SP(c, ear, "hide", thickness=6, ink_w=1.4, seed=seed + 11)
    SP(c, inner, "ear_in", thickness=3, ink_w=0, cast=0, accents=0.2, seed=seed + 12)

    leg(154, 94 + lift, True, 5)
    leg(94, 98 + lift, True, 6)
    c.finish()
    return c


# ======================================================================
# Glowcap cluster
# ======================================================================
GLOW_SIZE = (170, 140)
GLOW_FOOT = (85, 122)

GC = {
    "cap": ("#2f5aa8", "#141a4e", "#7cb4f0"),
    "gill": ("#f2c49a", "#8a5a6a", "#fff0d0"),
    "stem": ("#e8e2cc", "#6e6a92", "#fffdf2"),
    "moss": ("#3e6a3e", "#16282a", "#7aa85a"),
}


def GP(c, m, key, **kw):
    b, s, l = GC[key]
    return c.paint(m, base=b, shadow=s, light=l, **kw)


def glowcap_cluster(scale=2.0, seed=31, n=5) -> Canvas:
    c = Canvas(*GLOW_SIZE, scale, seed=seed)
    M = c.mask
    # mossy mound
    mound = M(ellipse_pts(85, 122, 62, 14, wobble=0.12, seed=seed))
    GP(c, mound, "moss", thickness=8, flow="angle", flow_angle=0, ink_w=1.2, seed=seed)
    for k in range(18):
        x = 30 + k * 6.2
        c.line([(x, 124), (x + 1.5, 116 - (k % 3) * 2)], 0.6, color="#9ac46a", alpha=0.6, taper=(1, 0.1))
    shrooms = [  # x, ground y, stem height, cap rx, lean
        (60, 120, 46, 24, -0.18),
        (98, 122, 66, 32, 0.06),
        (126, 120, 36, 19, 0.25),
        (40, 124, 22, 12, -0.3),
        (80, 126, 16, 9, -0.05),
    ][:n]
    # paint back to front
    for i, (x, gy, hgt, rx, lean) in sorted(enumerate(shrooms), key=lambda t: t[1][1]):
        top = (x + lean * hgt, gy - hgt)
        stem = M(tube_pts([(x, gy), ((x + top[0]) / 2 + lean * 3, gy - hgt * 0.5), top], [rx * 0.42, rx * 0.34, rx * 0.36]))
        GP(c, stem, "stem", thickness=rx * 0.3, flow="angle", flow_angle=90, ink_w=1.1, seed=seed + i, bounce="#5ff0e0",
           emit="#0e3a40")
        bulb = M(ellipse_pts(x, gy - rx * 0.12, rx * 0.3, rx * 0.16, seed=i + 50))
        GP(c, bulb, "stem", thickness=2, ink_w=0.9, accents=0, cast=0.2)
        for k in (-1, 1):
            c.line([(x + k * rx * 0.08, gy - 2), (top[0] + k * rx * 0.08, top[1] + rx * 0.3)], 0.4, color="#9a96b8", alpha=0.5, clip=stem)
        # skirt ring
        sk = M(ellipse_pts(top[0] - lean * hgt * 0.3, gy - hgt * 0.7, rx * 0.36, rx * 0.12, seed=i))
        GP(c, sk, "stem", thickness=2, ink_w=0.8, accents=0, seed=seed + 10 + i)
        cx, cy = top[0], top[1] - rx * 0.12
        # underside: warm gills (appetising)
        under = M(ellipse_pts(cx, cy + rx * 0.12, rx * 0.98, rx * 0.36, rot=lean * 0.4, seed=i + 20))
        GP(c, under, "gill", thickness=3, ink_w=1.0, flow="radial", accents=0.2, seed=seed + 20 + i)
        for k in range(14):
            a = math.pi * (0.08 + 0.84 * k / 13)
            c.line([(cx, cy + rx * 0.05), (cx - math.cos(a) * rx * 0.92, cy + rx * 0.12 + math.sin(a) * rx * 0.3)],
                   0.35, color="#8a5a5a", alpha=0.6, taper=(0.3, 1), clip=under)
        # cap: plump dome seen from above
        cap = M(catmull([(cx - rx, cy + rx * 0.08), (cx - rx * 0.7, cy - rx * 0.5), (cx, cy - rx * 0.72),
                         (cx + rx * 0.75, cy - rx * 0.48), (cx + rx, cy + rx * 0.06), (cx, cy + rx * 0.2)], True, 10))
        spots = np.zeros_like(cap)
        rnd = random.Random(seed + i)
        for k in range(int(5 + rx * 0.25)):
            sx = cx + (rnd.random() - 0.5) * rx * 1.5
            sy = cy - rx * 0.1 + (rnd.random() - 0.6) * rx * 0.6
            sr = rx * (0.06 + rnd.random() * 0.07)
            spots = np.maximum(spots, M(ellipse_pts(sx, sy, sr, sr * 0.75, wobble=0.2, seed=k)))
        h, _ = GP(c, cap, "cap", thickness=rx * 0.55, gloss=0.85, ink_w=1.4, seed=seed + 30 + i, bounce="#5ff0e0",
                  rim="#9ff4ff", emit="#0a2a5a")
        c.paint(spots * cap, base="#bffcf0", shadow="#5ad6d0", light="#ffffff", thickness=1.5, ink=0, cast=0,
                accents=0, dabs=0, smear=0, streak=0, rim=False, emit="#4fe8d8", seed=seed + 40 + i)
        # rim glow line along the cap edge (luminous margin)
        c.stroke([(cx - rx * 0.95, cy + rx * 0.1), (cx, cy + rx * 0.22), (cx + rx * 0.95, cy + rx * 0.08)], 1.2,
                 "#9ff4ff", 0.7, taper=(0.2, 1, 0.2))
        # dew drops
        for k in range(2):
            dx = cx + (rnd.random() - 0.5) * rx
            dy = cy - rx * (0.2 + rnd.random() * 0.3)
            c.dot(dx, dy, rx * 0.05 + 0.6, "#eaffff", 0.9)
    # fallen leaves at the base
    for k, (lx, ly, rot) in enumerate(((30, 126, 0.4), (130, 128, -0.3), (112, 130, 1.2))):
        lf = M(ellipse_pts(lx, ly, 6, 2.6, rot=rot, seed=k))
        c.paint(lf, base="#8a4a2a", shadow="#3a1a20", light="#d08a4a", thickness=1.5, ink_w=0.7, cast=0.3)
        c.line([(lx - 5 * math.cos(rot), ly - 5 * math.sin(rot)), (lx + 5 * math.cos(rot), ly + 5 * math.sin(rot))], 0.4, alpha=0.6)
    c.finish()
    c.glow(10, 2.0)
    return c


# ======================================================================
# Hero tree (gnarled)
# ======================================================================
TREE_SIZE = (340, 440)

TR = {
    "bark": ("#4e3a4a", "#1c1226", "#86707a"),
    "fungus": ("#e0a058", "#6a3222", "#ffe0a0"),
    "moss": ("#5e7a52", "#1e2a2a", "#a8c07a"),
    "canopy": ("#24384a", "#0c1220", "#45708a"),
}


def TP(c, m, key, **kw):
    b, s, l = TR[key]
    return c.paint(m, base=b, shadow=s, light=l, **kw)


def hero_tree(scale=1.0, seed=41) -> Canvas:
    c = Canvas(*TREE_SIZE, scale, seed=seed)
    M = c.mask
    # canopy clumps behind
    for i, (x, y, rx, ry) in enumerate(((120, 70, 70, 46), (220, 60, 80, 50), (170, 28, 66, 34), (270, 110, 52, 36),
                                         (80, 120, 48, 32))):
        cl = M(scallop_pts(x, y, rx, ry, bumps=int(rx / 9), depth=0.2, seed=i + seed))
        TP(c, cl, "canopy", thickness=26, flow="contour", ink_w=1.6, seed=seed + i, rim="#6fa8c8", accents=0.8)
        rnd = random.Random(i)
        for k in range(int(rx / 4)):  # inner leaf clusters: small scalloped dabs, lit on top
            a = rnd.random() * math.tau
            rr = rnd.random() ** 0.5
            px, py = x + math.cos(a) * rx * 0.7 * rr, y + math.sin(a) * ry * 0.65 * rr
            sub = M(scallop_pts(px, py, 9 + rnd.random() * 6, 6 + rnd.random() * 4, bumps=5, depth=0.25, seed=k)) * cl
            c.paint(sub, base="#2c4a5c", shadow="#0e1828", light="#5a8aa0", thickness=5, ink=0.35, ink_w=1.0,
                    cast=0.6, accents=0, smear=2, rim="#6fa8c8", seed=seed + 100 + k)
    # roots
    for i, path in enumerate(([(160, 392), (120, 410), (80, 418), (50, 430)], [(196, 394), (236, 410), (280, 418), (316, 432)],
                              [(176, 400), (180, 420), (170, 436)], [(150, 396), (126, 424), (110, 438)])):
        root = M(tube_pts(path, [34, 22, 12, 4]))
        TP(c, root, "bark", thickness=10, flow="contour", ink_w=1.6, seed=seed + 10 + i)
    # twisted, leaning trunk
    trunk_path = [(178, 400), (158, 340), (170, 280), (146, 220), (170, 160), (196, 110)]
    trunk = M(tube_pts(trunk_path, [96, 64, 56, 52, 44, 36]))
    # boughs
    b1 = M(tube_pts([(186, 150), (226, 110), (262, 96), (290, 100)], [36, 22, 14, 6]))
    b2 = M(tube_pts([(176, 170), (136, 130), (106, 110), (84, 112)], [34, 22, 12, 5]))
    b3 = M(tube_pts([(196, 120), (196, 80), (186, 52)], [30, 18, 8]))
    wood = c.union(trunk, b1, b2, b3)
    TP(c, wood, "bark", thickness=34, flow="angle", flow_angle=-80, ink_w=2.2, seed=seed + 20, bounce="#7a6a9a",
       rim="#7fb8d8")
    # bark grain: twisting ink strands
    rnd = random.Random(seed)
    for k in range(16):
        off = (k - 8) * 4.2
        pts = [(x + off * (1 - j / 8) + math.sin(j * 0.9 + k) * 3, y) for j, (x, y) in enumerate(trunk_path)]
        c.line(pts, 1.0 + rnd.random() * 0.8, alpha=0.35 + rnd.random() * 0.3, clip=trunk)
        if k % 3 == 0:
            c.stroke([(x + 2, y) for x, y in pts], 1.6, "#9a8a9a", 0.25, clip=trunk)
    # knot-face: two hollows and a crooked crack (subtle, Don't-Starve eerie)
    for (kx, ky, r) in ((150, 250, 8), (176, 244, 6.5)):
        kn = M(ellipse_pts(kx, ky, r, r * 1.2, wobble=0.15, seed=int(kx)))
        c.paint(kn, base="#120a18", shadow="#06040a", light="#3a2a3a", thickness=4, ink_w=1.4, cast=0, accents=0, rim=False)
        c.stroke([(kx - r, ky - r * 1.2), (kx, ky - r * 1.5), (kx + r, ky - r * 1.1)], 2.0, "#8a7a8a", 0.5)
    c.line([(146, 282), (156, 278), (164, 284), (174, 276)], 1.8)
    # shelf fungi
    for i, (fx, fy, rx) in enumerate(((132, 318, 18), (124, 334, 13), (204, 214, 15))):
        sh = M(catmull([(fx - rx, fy), (fx - rx * 0.6, fy - rx * 0.45), (fx, fy - rx * 0.55),
                        (fx + rx * 0.7, fy - rx * 0.35), (fx + rx, fy + 2), (fx, fy + rx * 0.25)], True, 8))
        TP(c, sh, "fungus", thickness=8, gloss=0.4, ink_w=1.3, seed=seed + 30 + i)
        for k in range(3):
            c.line([(fx - rx * 0.8 + k * 3, fy - rx * 0.15 - k * 3), (fx + rx * 0.8 - k * 3, fy - rx * 0.12 - k * 3)],
                   0.5, alpha=0.4, clip=sh)
    # hanging moss
    for i, (mx, my, ln) in enumerate(((236, 108, 60), (262, 100, 44), (120, 118, 52), (100, 112, 36), (196, 70, 30))):
        pts = [(mx + math.sin(j * 0.8 + i) * 2.5, my + j * ln / 6) for j in range(7)]
        strand = M(tube_pts(pts, [7, 6, 5, 4, 3, 2, 1]))
        TP(c, strand, "moss", thickness=3, flow="angle", flow_angle=90, ink_w=0.9, seed=seed + 40 + i, accents=0.2)
    # glowing mushrooms climbing the root (ties the tree to the ingredient)
    for (gx, gy) in ((106, 414), (114, 420), (96, 421)):
        cap = M(ellipse_pts(gx, gy, 4.5, 2.6, seed=int(gx)))
        c.paint(cap, base="#5ad6d0", shadow="#1a4a6a", light="#cffff4", thickness=2, ink_w=0.8, cast=0.2,
                emit="#3fd8d0", accents=0, rim=False)
    c.finish()
    c.glow(6, 1.0)
    return c
