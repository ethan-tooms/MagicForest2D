"""VX-1R Refinement 2 forest set (D-029): new silhouettes, variants, textured props and two landmarks.

Adds to (does not change) designs2.py. All painted with Paintkit v2 at 2x and returned as (canvas, foot).
  corkscrew_tree   twisting trunk with spiral bark ridges and a thin crown of drooping twigs
  shelf_stump      broken stump stacked with giant shelf mushrooms
  glowmoss_willow  leaning willow whose curtain of moss strands glows faintly at the tips
  fern_sword       upright narrow fronds        fern_lady   wide feathery arching fronds
  bush_broadleaf   big leaf-shaped strokes       bush_bramble  arching thorny canes, pale berries
  strata_rock      layered rock with lichen      moss_cushion  domed moss mounds with lit tops
  shrine_stone     LANDMARK: forager's shrine stone with a carved ladle, offering bowls and a candle
  mushroom_tree    LANDMARK: tall glowing mushroom-tree with stacked caps and glowing gills
"""
from __future__ import annotations

import math
import random

import numpy as np

from paintkit2 import Canvas, catmull, ellipse_pts, rough, scallop_pts, tube_pts

BARK = ("#4a3846", "#160e1e", "#806a7a")


def _leaf_strokes(c, m, n, size, cols, seed, angle=None, droop=0.0):
    """Leaf-shaped strokes inside mask m (foliage texture)."""
    rnd = random.Random(seed)
    ys, xs = np.nonzero(m > 0.5)
    if len(xs) == 0:
        return
    for _ in range(n):
        i = rnd.randrange(len(xs))
        x, y = xs[i] / c.s, ys[i] / c.s
        a = (rnd.random() * math.tau) if angle is None else angle + (rnd.random() - 0.5) * 1.2
        L = size * (0.7 + rnd.random() * 0.6)
        p0 = (x - math.cos(a) * L / 2, y - math.sin(a) * L / 2)
        p1 = (x + math.cos(a) * L / 2, y + math.sin(a) * L / 2 + droop * L)
        mid = ((p0[0] + p1[0]) / 2 - math.sin(a) * L * 0.12, (p0[1] + p1[1]) / 2 + math.cos(a) * L * 0.12)
        col = cols[rnd.randrange(len(cols))]
        c.stroke([p0, mid, p1], L * 0.42, col, 0.85, taper=(0.15, 1.0, 0.1), clip=m)


# ------------------------------------------------------------------ trees
def corkscrew_tree(scale=1.0, seed=701):
    c = Canvas(260, 560, scale, seed=seed)
    M = c.mask
    G = 530
    rnd = random.Random(seed)
    for i, r in enumerate([[(120, G - 12), (78, G + 6), (36, G + 18)], [(142, G - 10), (190, G + 8), (236, G + 16)],
                           [(130, G - 4), (124, G + 22)]]):
        c.paint2(M(rough(tube_pts(r, [34, 18, 4][:len(r)]), 1.2, i)), "bark", base=BARK[0], shadow=BARK[1], light=BARK[2],
                 thickness=9, seed=seed + i)
    tp = [(130 + math.sin(j * 0.9) * 26, G - j * 50) for j in range(12)]
    widths = [70 - j * 2.5 for j in range(12)]
    trunk = M(rough(tube_pts(tp, widths), 2.0, seed, freq=6))
    c.paint2(trunk, "bark", base="#56404e", shadow="#180e1e", light="#9a8090", thickness=30, flow="angle", flow_angle=-60,
             seed=seed + 5, rim="#8fc8e8")
    # spiral ridges: diagonal light/dark bands wrapping the trunk
    for k in range(26):
        y0 = G - 10 - k * 21
        x0 = tp[min(11, int((G - y0) / 50))][0]
        c.stroke([(x0 - 34, y0 + 14), (x0, y0), (x0 + 34, y0 - 16)], 5.0, "#120a16", 0.55, clip=trunk)
        c.stroke([(x0 - 30, y0 + 8), (x0 + 2, y0 - 6), (x0 + 30, y0 - 20)], 2.4, "#b49aa8", 0.35, clip=trunk)
    # a few crooked side twigs growing out of the spiral
    for k, (j, sd) in enumerate(((4, 1), (6, -1), (8, 1), (10, -1))):
        x0, y0 = tp[j][0] + sd * widths[j] * 0.4, tp[j][1]
        pts = [(x0, y0), (x0 + sd * 26, y0 - 18), (x0 + sd * 40, y0 - 8 + rnd.random() * 10)]
        c.paint2(M(tube_pts(pts, [7, 4, 1])), "bark", base="#56404e", shadow="#180e1e", light="#9a8090", thickness=3, seed=seed + 40 + k)
    c.silhouette(1.5)
    c.finish(0.05, 0.06)
    return c, (130, G)


def shelf_stump(scale=1.0, seed=711):
    c = Canvas(240, 220, scale, seed=seed)
    M = c.mask
    G = 196
    rnd = random.Random(seed)
    stump = M(rough(catmull([(60, G), (66, 110), (84, 70), (100, 86), (116, 54), (136, 78), (150, 64), (166, 108), (176, G),
                             (120, G + 12)], True, 8), 2.0, seed, freq=5))
    c.paint2(stump, "bark", base="#4e3a46", shadow="#160c1a", light="#8a7080", thickness=36, flow="angle", flow_angle=-88,
             seed=seed + 1, rim="#8fc8e8")
    for k in range(10):  # vertical bark fissures
        x = 70 + k * 10 + rnd.random() * 4
        c.line([(x, G - 4), (x + rnd.random() * 4 - 2, 100 + rnd.random() * 20)], 1.0 + rnd.random(), alpha=0.45, clip=stump)
    top = M(rough(catmull([(84, 72), (100, 86), (116, 56), (136, 78), (150, 66), (140, 90), (100, 94)], True, 6), 0.6, 3))
    c.paint2(top, "wood", base="#6a4a3a", shadow="#2a1418", light="#a07a5a", thickness=4, seed=seed + 2)
    # stacked shelf mushrooms, big and small, on both sides
    shelves = [(74, 150, 34, 1), (72, 124, 24, 1), (80, 102, 18, 1), (160, 140, 30, -1), (156, 114, 20, -1), (164, 172, 22, -1)]
    for i, (fx, fy, rx, sd) in enumerate(shelves):
        pts = [(fx - rx * sd * 0.2, fy - rx * 0.1), (fx - rx * sd, fy - rx * 0.05), (fx - rx * sd * 1.1, fy + rx * 0.22),
               (fx - rx * sd * 0.5, fy + rx * 0.32), (fx + rx * sd * 0.3, fy + rx * 0.24)]
        sh = M(rough(catmull(pts, True, 8), 0.8, i))
        c.paint2(sh, "flesh", base="#e6b06a", shadow="#6a3222", light="#fff0c0", thickness=8, seed=seed + 10 + i)
        for k in range(3):
            o = k * rx * 0.08
            c.line([(fx - rx * sd * (0.95 - k * 0.15), fy + o), (fx - rx * sd * 0.2, fy + o + 1)], 0.7, alpha=0.35, clip=sh)
        c.glaze(sh * M(ellipse_pts(fx - rx * sd * 0.6, fy + rx * 0.26, rx * 0.6, rx * 0.12, seed=i)), "#8a4a2a", 0.4, 0.6, mode="mix")
    c.scumble(stump * (np.arange(c.W)[None, :] < 110 * c.s), "#5e7a52", 0.5, 3, 4, 0.6, seed=4)
    c.silhouette(1.4)
    c.finish(0.05, 0.06)
    return c, (118, G + 4)


def glowmoss_willow(scale=1.0, seed=721):
    c = Canvas(340, 420, scale, seed=seed)
    M = c.mask
    G = 400
    rnd = random.Random(seed)
    for i, r in enumerate([[(150, G - 10), (110, G + 4), (70, G + 12)], [(176, G - 8), (220, G + 6)]]):
        c.paint2(M(rough(tube_pts(r, [30, 14, 4][:len(r)]), 1.2, i)), "bark", base=BARK[0], shadow=BARK[1], light=BARK[2],
                 thickness=9, seed=seed + i)
    tp = [(164, G), (150, G - 90), (170, G - 170), (204, G - 230), (250, G - 262)]
    trunk = M(rough(tube_pts(tp, [56, 44, 36, 26, 16]), 2.0, seed))
    limb = M(rough(tube_pts([(158, G - 150), (110, G - 220), (70, G - 240)], [26, 16, 8]), 1.2, 2))
    c.paint2(c.union(trunk, limb), "bark", base="#4a3a48", shadow="#140c1a", light="#7e6a7a", thickness=22, seed=seed + 3,
             rim="#8fc8e8")
    # crown mass the strands hang from
    for i, (x, y, rx, ry) in enumerate(((120, 120, 90, 46), (220, 110, 100, 50), (170, 84, 90, 42))):
        cl = M(scallop_pts(x, y, rx, ry, bumps=10, depth=0.2, seed=seed + i))
        c.paint2(cl, "foliage", base="#22382e", shadow="#080e12", light="#4a6a56", thickness=22, seed=seed + 10 + i, rim="#6fa8b8")
    # curtain of hanging moss strands; the tips glow faintly teal
    for k in range(34):
        x = 40 + k * 8.2 + rnd.random() * 5
        y0 = 110 + math.sin(k * 0.7) * 22 + rnd.random() * 10
        L = 90 + rnd.random() * 150 - abs(k - 17) * 3
        pts = [(x + math.sin(j * 0.9 + k) * 3, y0 + j * L / 6) for j in range(7)]
        st = M(tube_pts(pts, [6, 5.5, 5, 4, 3, 2, 0.8]))
        c.paint2(st, "moss", base="#4a6a56", shadow="#121c1c", light="#8ab08a", thickness=2.5, flow="angle", flow_angle=90,
                 seed=seed + 20 + k, ink=0.4)
        tip = M(ellipse_pts(pts[-1][0], pts[-1][1] - 3, 2.6, 4.5, seed=k))
        c.paint2(tip, "flesh", base="#7ff0e0", shadow="#2a6a7a", light="#e0fff8", thickness=2, emit="#3fd8d0", cast=0, accents=0,
                 rim=False, detail=0, ink=0.3)
    c.silhouette(1.4)
    c.finish(0.05, 0.06)
    return c, (164, G)


# ------------------------------------------------------------------ undergrowth variants
def fern_sword(scale=1.0, seed=731, dark=False):
    c = Canvas(130, 150, scale, seed=seed)
    M = c.mask
    rnd = random.Random(seed)
    base = (65, 142)
    col = ("#2e5040", "#0c181a", "#6a9a6a") if not dark else ("#18262a", "#06080c", "#2e4a4a")
    for k in range(8):
        a = math.pi * (0.32 + 0.36 * k / 7) + (rnd.random() - 0.5) * 0.12
        L = 100 + rnd.random() * 34
        tip = (base[0] - math.cos(a) * L * 0.7, base[1] - math.sin(a) * L)
        mid = ((base[0] + tip[0]) / 2, (base[1] + tip[1]) / 2 - 4)
        fr = M(tube_pts([base, mid, tip], [3, 10, 0.5]))
        c.paint2(fr, "leaf", base=col[0], shadow=col[1], light=col[2], thickness=2.5, seed=seed + k, ink=0.5, cast=0.4)
        for j in range(1, 10):
            t = j / 10
            px, py = base[0] + (tip[0] - base[0]) * t, base[1] + (tip[1] - base[1]) * t
            for sd in (-1, 1):
                c.stroke([(px, py), (px + sd * 5 * (1 - t * 0.6), py - 2.5)], 1.8, col[2] if sd < 0 else col[0], 0.6)
    c.silhouette(1.0)
    c.finish(0.04, 0.05)
    return c, base


def fern_lady(scale=1.0, seed=741, dark=False):
    c = Canvas(190, 110, scale, seed=seed)
    M = c.mask
    rnd = random.Random(seed)
    base = (95, 102)
    col = ("#3a5a3e", "#0e181a", "#7aa86a") if not dark else ("#1a282a", "#06080c", "#30504a")
    for k in range(11):
        a = math.pi * (0.04 + 0.92 * k / 10) + (rnd.random() - 0.5) * 0.15
        L = 70 + rnd.random() * 26
        tip = (base[0] - math.cos(a) * L, base[1] - math.sin(a) * L * 0.55 + 8)   # arches up then droops
        mid = ((base[0] + tip[0]) / 2, (base[1] + tip[1]) / 2 - 18 - math.sin(a) * 10)
        fr = M(tube_pts([base, mid, tip], [3, 13, 1]))
        c.paint2(fr, "leaf", base=col[0], shadow=col[1], light=col[2], thickness=2.5, seed=seed + k, ink=0.45, cast=0.4)
        _leaf_strokes(c, fr, 16, 6, (col[2], col[0], "#9ac07a" if not dark else "#3a5a50"), seed + k)
    c.silhouette(1.0)
    c.finish(0.04, 0.05)
    return c, base


def bush_broadleaf(scale=1.0, seed=751):
    c = Canvas(180, 130, scale, seed=seed)
    M = c.mask
    for i, (x, y, rx, ry) in enumerate(((62, 90, 46, 30), (118, 84, 50, 36), (90, 60, 44, 32))):
        cl = M(scallop_pts(x, y, rx, ry, bumps=7, depth=0.25, seed=i + seed))
        c.paint2(cl, "foliage", base="#2e4a3a", shadow="#0a141a", light="#5e8a62", thickness=20, seed=seed + i, rim="#6fa8b8")
        _leaf_strokes(c, cl, 60, 13, ("#5e8a62", "#3e6248", "#7aa070", "#24402e"), seed + i, angle=-0.6, droop=0.15)
    c.silhouette(1.2)
    c.finish(0.04, 0.05)
    return c, (90, 122)


def bush_bramble(scale=1.0, seed=761):
    c = Canvas(180, 120, scale, seed=seed)
    M = c.mask
    rnd = random.Random(seed)
    for k in range(9):
        x0 = 60 + rnd.random() * 60
        a = math.pi * (0.15 + 0.7 * rnd.random())
        L = 60 + rnd.random() * 40
        pts = [(x0, 112), (x0 - math.cos(a) * L * 0.5, 112 - math.sin(a) * L * 0.9), (x0 - math.cos(a) * L, 112 - math.sin(a) * L * 0.5)]
        cane = M(tube_pts(pts, [5, 4, 1.5]))
        c.paint2(cane, "wood", base="#5a3442", shadow="#1a0c16", light="#9a6a7a", thickness=2, seed=seed + k, ink=0.6)
        for j in range(6):  # thorns + small leaves
            t = (j + 0.5) / 6
            px = pts[0][0] + (pts[2][0] - pts[0][0]) * t
            py = pts[0][1] + (pts[1][1] - pts[0][1]) * min(1, t * 2) * (1 - max(0, t - 0.5)) + (pts[2][1] - pts[1][1]) * max(0, t - 0.5) * 2
            c.stroke([(px, py), (px + 3, py - 3)], 0.8, "#e8d0c0", 0.8, taper=(1, 0.1))
            if j % 2 == 0:
                c.stroke([(px, py), (px - 6, py - 4), (px - 10, py - 2)], 4.5, "#3e5a40", 0.9, taper=(0.2, 1, 0.1))
    for k in range(12):
        x, y = 40 + rnd.random() * 100, 30 + rnd.random() * 60
        c.dot(x, y, 2.4, "#e8e0f8", 1.0)
        c.dot(x - 0.6, y - 0.6, 0.8, "#ffffff", 0.9)
    c.silhouette(1.1)
    c.finish(0.04, 0.05)
    return c, (90, 114)


def strata_rock(scale=1.0, seed=771, w=56, h=36):
    c = Canvas(w + 24, h + 24, scale, seed=seed)
    M = c.mask
    rnd = random.Random(seed)
    m = M(rough(catmull([(12, h + 12), (14, 18), (w * 0.35, 12), (w * 0.7, 9), (w + 10, 18), (w + 12, h + 12)], True, 8), 1.4, seed, freq=3))
    c.paint2(m, "stone", base="#6e6a7c", shadow="#1c1c2a", light="#b8b8c8", thickness=h * 0.6, seed=seed)
    for k in range(5):  # strata
        y = 16 + k * (h - 4) / 5 + rnd.random() * 2
        c.stroke([(10, y + 2), (w * 0.4, y - 1 + rnd.random() * 2), (w * 0.8, y + 1), (w + 14, y - 1)], 1.1, "#24202e", 0.6, clip=m)
        c.stroke([(10, y + 3.4), (w * 0.5, y + 2.2), (w + 14, y + 2.4)], 1.4, "#a8a6b8", 0.3, clip=m)
    for k in range(int(w * 0.4)):  # lichen
        x, y = 14 + rnd.random() * w, 12 + rnd.random() * h * 0.6
        c.dot(x, y, 0.8 + rnd.random() * 1.4, ("#b8c46a", "#d8d890", "#8aa05a")[k % 3], 0.85)
    c.scumble(m * (np.arange(c.H)[:, None] < (h * 0.45) * c.s), "#5e8a52", 0.55, 2.4, 3, 0.7, seed=seed)
    c.silhouette(1.2)
    c.finish(0.05, 0.06)
    return c, ((w + 24) / 2, h + 12)


def moss_cushion(scale=1.0, seed=781, n=3):
    c = Canvas(120, 70, scale, seed=seed)
    M = c.mask
    rnd = random.Random(seed)
    for i in range(n):
        x, y = 30 + i * 28 + rnd.random() * 8, 50 - (i % 2) * 8
        rx, ry = 22 - i * 3 + rnd.random() * 4, 14 - i + rnd.random() * 3
        cu = M(scallop_pts(x, y, rx, ry, bumps=12, depth=0.08, seed=seed + i))
        c.paint2(cu, "moss", base="#3e6a42", shadow="#0e1a18", light="#9ac070", thickness=ry * 1.2, seed=seed + i, ink=0.5)
        c.glaze(cu * M(ellipse_pts(x - rx * 0.2, y - ry * 0.45, rx * 0.6, ry * 0.4, seed=i)), "#c8e08a", 0.35, 1.0, mode="mix")
        for k in range(18):
            px, py = x + (rnd.random() - 0.5) * rx * 1.6, y + (rnd.random() - 0.6) * ry * 1.2
            c.stroke([(px, py), (px + 0.4, py - 2.5)], 0.7, "#c8e08a", 0.6, clip=cu, taper=(1, 0.2))
    c.silhouette(1.0)
    c.finish(0.04, 0.05)
    return c, (60, 62)


# ------------------------------------------------------------------ landmarks
def shrine_stone(scale=1.0, seed=791):
    """The forager's shrine: a mossy standing stone with a carved ladle, offering bowls and a stub of candle."""
    c = Canvas(200, 230, scale, seed=seed)
    M = c.mask
    G = 206
    rnd = random.Random(seed)
    base = M(rough(catmull([(30, G + 6), (36, G - 16), (164, G - 18), (172, G + 6), (100, G + 16)], True, 6), 1.2, 1))
    c.paint2(base, "stone", base="#5e5a6c", shadow="#1a1826", light="#a8a8b8", thickness=10, seed=seed + 1)
    st = M(rough(catmull([(58, G - 10), (54, 110), (66, 48), (92, 18), (120, 26), (140, 70), (146, 130), (142, G - 10)], True, 8),
                 1.6, seed, freq=4))
    c.paint2(st, "stone", base="#706c80", shadow="#1c1a2a", light="#c0bed0", thickness=40, seed=seed + 2, rim="#9fd0f0")
    for k in range(4):
        y = 70 + k * 30
        c.stroke([(56, y + 2), (100, y - 2), (146, y + 1)], 1.0, "#24202e", 0.5, clip=st)
    # carved ladle glyph + ring of dots (painted as incised: dark cut with a lit lower lip)
    lad = [(100, 64), (100, 120)]
    c.stroke(lad, 3.2, "#1a1626", 0.9)
    c.stroke([(101.2, 64), (101.2, 120)], 1.2, "#c8c6d8", 0.6)
    bowl = M(ellipse_pts(100, 128, 11, 8, seed=2))
    c.flat(bowl * (1 - M(ellipse_pts(100, 126, 8, 5.5, seed=3))), "#1a1626", 0.9)
    for k in range(10):
        a = k / 10 * math.tau
        c.dot(100 + math.cos(a) * 26, 96 + math.sin(a) * 40, 1.6, "#1a1626", 0.8)
    # moss cap and creeping moss
    cap = st * M(rough(ellipse_pts(96, 34, 48, 30, seed=4), 2.0, 4))
    c.paint2(cap, "moss", base="#3e6a42", shadow="#0e1a18", light="#9ac070", thickness=6, seed=seed + 3, ink=0.4)
    c.scumble(st * (np.arange(c.W)[None, :] < 80 * c.s), "#4e7a4a", 0.5, 3, 4, 0.6, seed=5)
    # offering bowls with forage: berries, a glowcap, a mushroom
    for i, (bx, by, rx, fill) in enumerate(((62, G - 8, 16, "berries"), (104, G - 2, 19, "glow"), (146, G - 8, 15, "shroom"))):
        bw = M(catmull([(bx - rx, by - 6), (bx + rx, by - 6), (bx + rx * 0.7, by + 4), (bx - rx * 0.7, by + 4)], True, 5))
        c.paint2(bw, "wood", base="#8a5a3a", shadow="#2a1418", light="#d0a070", thickness=5, seed=seed + 10 + i)
        rim_ = M(ellipse_pts(bx, by - 6, rx, 3.6, seed=i))
        c.paint2(rim_, "wood", base="#a8784a", shadow="#3a2018", light="#e8c090", thickness=2, seed=seed + 20 + i, cast=0.3)
        if fill == "berries":
            for k in range(7):
                c.dot(bx - 9 + rnd.random() * 18, by - 9 + rnd.random() * 4, 2.6, "#b03a5a", 1.0)
                c.dot(bx - 9 + rnd.random() * 18, by - 10 + rnd.random() * 3, 0.8, "#ffd0e0", 0.9)
        elif fill == "glow":
            cap_ = M(ellipse_pts(bx, by - 13, 9, 5, seed=7))
            c.paint2(M(tube_pts([(bx, by - 6), (bx, by - 12)], [4, 3])), "flesh", base="#d8f0e8", shadow="#4a7a7a", light="#ffffff", thickness=2)
            c.paint2(cap_, "flesh", base="#5ad6d0", shadow="#1a4a6a", light="#cffff4", thickness=3, emit="#3fd8d0", rim=False, detail=0)
        else:
            sh = M(ellipse_pts(bx, by - 11, 9, 5, seed=8))
            c.paint2(sh, "flesh", base="#e0a058", shadow="#6a3222", light="#ffe0a0", thickness=4, seed=seed + 30)
    # candle stub with a small warm flame
    cn = M(tube_pts([(126, G - 22), (126, G - 38)], [6, 6]))
    c.paint2(cn, "flesh", base="#efe0c0", shadow="#8a7060", light="#fff8e8", thickness=3, cast=0.4, detail=0)
    fl = M(catmull([(126, G - 50), (129, G - 42), (126, G - 38), (123, G - 42)], True, 5))
    c.paint2(fl, "glass", base="#ffd070", shadow="#ff8a30", light="#fff8d0", thickness=2, emit="#ffb050", rim=False, ink=0, cast=0)
    c.silhouette(1.4)
    c.finish(0.05, 0.06)
    return c, (100, G + 8)


def mushroom_tree(scale=1.0, seed=801):
    """Vertical landmark: a giant pale stalk with stacked glowing caps (glowing gills underneath)."""
    c = Canvas(300, 640, scale, seed=seed)
    M = c.mask
    G = 620
    rnd = random.Random(seed)
    for i, r in enumerate([[(140, G - 10), (96, G + 4), (52, G + 10)], [(164, G - 10), (214, G + 6), (256, G + 10)]]):
        c.paint2(M(rough(tube_pts(r, [30, 16, 4]), 1.0, i)), "flesh", base="#c8c0d0", shadow="#3a3450", light="#f4f0ff",
                 thickness=8, seed=seed + i)
    tp = [(152, G), (146, G - 160), (160, G - 320), (150, G - 470), (156, G - 560)]
    stalk = M(rough(tube_pts(tp, [64, 52, 44, 36, 30]), 1.6, seed))
    c.paint2(stalk, "flesh", base="#d0c8dc", shadow="#3a3452", light="#fbf8ff", thickness=26, flow="angle", flow_angle=-88,
             seed=seed + 3, rim="#9fe8f0")
    for k in range(18):  # fibrous stalk streaks
        x = 128 + k * 3 + rnd.random() * 2
        c.line([(x, G - 10), (x + rnd.random() * 10 - 5, G - 540)], 0.8, color="#6a6080", alpha=0.3, clip=stalk)
    ring = M(rough(tube_pts([(118, G - 250), (154, G - 262), (192, G - 248)], [10, 12, 10]), 0.8, 2))
    c.paint2(ring, "flesh", base="#e8e0f0", shadow="#5a5070", light="#ffffff", thickness=4, seed=seed + 4)
    caps = [(156, G - 560, 120, 52), (150, G - 420, 84, 34), (160, G - 330, 62, 26)]
    for i, (x, y, rx, ry) in enumerate(caps):
        gill = M(ellipse_pts(x, y + ry * 0.35, rx * 0.92, ry * 0.42, seed=i))
        c.paint2(gill, "flesh", base="#6af0e6", shadow="#1a6a7a", light="#dffff8", thickness=4, emit="#3fe0d8", rim=False,
                 cast=0, accents=0, detail=0, ink=0.4)
        for k in range(24):
            a = math.pi * (k / 23)
            c.line([(x, y + ry * 0.2), (x - math.cos(a) * rx * 0.9, y + ry * 0.35 + math.sin(a) * ry * 0.3)], 0.5, color="#1a6a7a", alpha=0.5, clip=gill)
        cap = M(rough(catmull([(x - rx, y + ry * 0.3), (x - rx * 0.8, y - ry * 0.5), (x - rx * 0.2, y - ry), (x + rx * 0.4, y - ry * 0.95),
                               (x + rx * 0.95, y - ry * 0.3), (x + rx, y + ry * 0.3), (x, y + ry * 0.15)], True, 10), 1.4, i))
        c.paint2(cap, "flesh", base="#4a5aa0", shadow="#141a40", light="#9ab0f0", thickness=ry * 0.9, seed=seed + 10 + i, rim="#9fe8f0")
        for k in range(int(rx / 6)):  # pale spots
            sx, sy = x - rx * 0.7 + rnd.random() * rx * 1.4, y - ry * 0.75 + rnd.random() * ry * 0.7
            c.dot(sx, sy, 1.5 + rnd.random() * 2.5, "#cfe8ff", 0.85)
        c.glaze(cap * M(ellipse_pts(x, y + ry * 0.1, rx, ry * 0.25, seed=5)), "#3fe0d8", 0.25, 1.5, mode="mix")
    # small glowing caps at the foot
    for (gx, gy, r) in ((96, G + 2, 9), (112, G + 8, 6), (206, G + 4, 8)):
        c.paint2(M(ellipse_pts(gx, gy, r, r * 0.55, seed=int(gx))), "flesh", base="#5ad6d0", shadow="#1a4a6a", light="#cffff4",
                 thickness=2, emit="#3fd8d0", rim=False, detail=0, accents=0)
    c.silhouette(1.5)
    c.finish(0.05, 0.06)
    return c, (152, G)


ALL = dict(corkscrew_tree=corkscrew_tree, shelf_stump=shelf_stump, glowmoss_willow=glowmoss_willow, fern_sword=fern_sword,
           fern_lady=fern_lady, bush_broadleaf=bush_broadleaf, bush_bramble=bush_bramble, strata_rock=strata_rock,
           moss_cushion=moss_cushion, shrine_stone=shrine_stone, mushroom_tree=mushroom_tree)


# ------------------------------------------------------------------ FS-1 refinement: canopy crowns
def tree_crown(scale=1.0, seed=901, w=160.0, trunk_w=30.0):
    """Dark canopy mass that finishes a trunk whose sprite is cut at the top (hero, pale and corkscrew trees were
    painted for VF-B, where their tops sat above the frame). Same foliage language as the bushes, darker and cooler
    because it is high in the canopy; a few hanging moss strands. foot = the trunk-top attach point."""
    rnd = random.Random(seed)
    W, H = w * 1.25 + 40, w * 0.95 + 70
    c = Canvas(W, H, scale, seed=seed)
    M = c.mask
    cx, ay = W / 2, H - 70          # attach point: where the trunk top enters the crown
    clusters = []
    n = 4 + int(w / 70)
    for i in range(n):
        t = i / max(1, n - 1)
        x = cx + (t - 0.5) * w * 0.85 + (rnd.random() - 0.5) * w * 0.15
        y = ay - 10 - rnd.random() * w * 0.35 - (1 - abs(t - 0.5) * 2) * w * 0.18
        r = w * (0.20 + rnd.random() * 0.10)
        clusters.append((y, x, r))
    clusters.append((ay - 6, cx, max(trunk_w * 1.1, w * 0.2)))  # always cover the cut
    for k, (y, x, r) in enumerate(sorted(clusters)):
        cl = M(scallop_pts(x, y, r, r * 0.72, bumps=8, depth=0.24, seed=seed + k))
        c.paint2(cl, "foliage", base="#223a30", shadow="#081016", light="#4e7258", thickness=24, seed=seed + k, rim="#6fa8b8",
                 rim_amt=0.55)
        _leaf_strokes(c, cl, int(r * 1.6), 12, ("#4e7258", "#2e4c3c", "#62886a", "#1a3026"), seed + k, angle=-0.5, droop=0.2)
    for k in range(3 + rnd.randrange(3)):  # hanging moss
        x = cx + (rnd.random() - 0.5) * w * 0.5
        y0 = ay - 26 + rnd.random() * 8
        L = 25 + rnd.random() * 45
        pts = [(x + math.sin(j * 0.9 + k) * 2.5, y0 + j * L / 5) for j in range(6)]
        c.paint2(M(tube_pts(pts, [5, 4.5, 4, 3, 2, 1])), "moss", base="#2e4a3c", shadow="#0a1410", light="#5e8270", thickness=3,
                 cast=0, ink=0.5)
    c.silhouette(1.1)
    c.finish(0.04, 0.05)
    return c, (cx, ay)
