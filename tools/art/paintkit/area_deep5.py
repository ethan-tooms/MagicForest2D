"""B10 R-1 design 5 (research round 4: night shadows merge into big dark shapes, warm lantern vs cool moon; plus rounds 1-3): Moonroot Deep concept still (same camera and grade as VF-B).  python tools/art/paintkit/areas.py deep"""
from __future__ import annotations

import math
import random
import sys

import numpy as np

import areas as AR
import designs_deep as DP
from paintkit2 import ellipse_pts, hexc, rough, tube_pts

DEEP = dict(AR.HOLLOW, soil=("#26222e", "#2e2a36"), litter=("#3a3446", "#4a425a"), moss=("#2e2648", "#4a3e72"), path="#5e5a6e",
            leaf_cols=("#5a5476", "#6e6890", "#3e3a52", "#8a84a8"), grass="#5a6a9a", flowers=("#e0e8ff", "#c0c8ff", "#d8c8ff"),
            pebble="#6a6a80", amb="#2c3470", amb_k=0.6, dapple="#8aa0ff", rim="#a8c0ff", rim_k=0.7, fog="#1c2040", far_k=0.55,
            shaft="#b0c4ff", firefly="#c8d8ff", fireflies=20, fg_tint="#4e5a98", lift=1.1, leaf_n=3000, grass_n=900, moss_bias=0.05,
            water=("#04081a", "#0e1838", "#5a74b8"), refl_tint="#8aa0e0", fg_foliage=("#141a30", "#04060c", "#2a3460", "#6a8ad8"))

PATH = [(-14, 4.4), (-9, 2.8), (-5, 1.6), (-2.4, 0.6), (-0.2, 0.1), (2.2, -0.8), (4.6, -1.6), (7.4, -3.0), (11, -4.4)]


# The architecture of the Deep is ONE ancient tree's root system: everything radiates from the moonroot arch (the hero).
ARCH = (1300, 520)
# Surface roots leaving the arch's feet. Each is a list of visible runs: the root breaches, runs, dives, breaches again.
ROOTS = [
    # A: left, behind the path, toward the far left wall
    ([(1066, 528), (930, 500), (790, 470), (640, 474), (480, 450), (300, 462), (120, 440)], [54, 44, 34, 26, 18, 12, 6], [(0.0, 0.42), (0.5, 0.78), (0.84, 1.0)]),
    # B: down-left across the path (dives under the worn path) toward the bottom frame
    ([(1076, 540), (1000, 630), (900, 740), (800, 850), (690, 960), (600, 1080)], [56, 46, 36, 30, 24, 18], [(0.0, 0.34), (0.48, 1.0)]),
    # C, D: right, toward the right wall and the bottom-right frame
    ([(1534, 530), (1660, 552), (1780, 600), (1920, 630)], [50, 38, 26, 16], [(0.0, 0.55), (0.66, 1.0)]),
    ([(1526, 546), (1580, 660), (1650, 790), (1720, 930), (1780, 1080)], [52, 42, 32, 24, 18], [(0.0, 0.4), (0.52, 1.0)]),
    # E, F: back, climbing away into the fog behind the arch
    ([(1170, 470), (1090, 400), (980, 330), (840, 280), (700, 250)], [36, 30, 22, 14, 6], [(0.0, 0.6), (0.7, 1.0)]),
    ([(1430, 470), (1530, 392), (1650, 330), (1800, 296)], [34, 28, 20, 8], [(0.0, 1.0)]),
]


def _resample(pts, widths, n=60):
    from paintkit import catmull as _cm
    cc = _cm(pts, closed=False, samples=12)
    cc = np.array(cc)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(cc, axis=0).T))]
    t = d / d[-1]
    ws = np.interp(t, np.linspace(0, 1, len(widths)), widths)
    return cc, t, ws


def root_floor(c, X, Z, pathm, wat, rnd):
    """Radiating surface roots: breaching and diving (soil heaves at each end), worn away under the path, moss in their lee,
    rootlets branching off. Purposeful: they lead the eye from the frame edges to the arch."""
    soft_path = np.clip((pathm - 0.35) / 0.4, 0, 1)
    for i, (pts, widths, runs) in enumerate(ROOTS):
        cc, t, ws = _resample(pts, widths)
        for k, (t0, t1) in enumerate(runs):
            sel = (t >= t0) & (t <= t1)
            seg = cc[sel]
            if len(seg) < 3:
                continue
            u = (t[sel] - t0) / max(1e-3, t1 - t0)
            dive = np.clip(np.minimum(u, 1 - u) / 0.12, 0, 1) ** 0.6 if t0 > 0 else np.clip((1 - u) / 0.12, 0, 1) ** 0.6
            w = ws[sel] * 1.45 * (0.2 + 0.8 * dive)
            sp = [tuple(p) for p in seg[:: max(1, len(seg) // 14)]]
            wl = list(np.interp(np.linspace(0, 1, len(sp)), np.linspace(0, 1, len(w)), w))
            from PIL import Image as _I, ImageFilter as _F
            cut = np.asarray(_I.fromarray((soft_path * 255).astype(np.uint8)).filter(_F.GaussianBlur(10)), np.float32) / 255
            m = c.mask(rough(tube_pts(sp, wl), 1.6, 50 + i * 7 + k, freq=6)) * (1 - np.clip(cut * 1.3, 0, 1))
            if m.max() < 0.5:
                continue
            # soil heave where the root breaches and dives (darker, crumbly rim) -- painted before the root
            for e in ([sp[0]] if t0 > 0 else []) + ([sp[-1]] if t1 < 1 else []):
                ew = wl[0] if e == sp[0] else wl[-1]
                hv = c.mask(rough(ellipse_pts(e[0], e[1] + 2, ew * 1.6 + 10, ew * 0.7 + 5, seed=i * 10 + k), 2.2, i + k))
                c.scumble(hv, "#16121e", 0.65, 3, 4, 0.7, seed=i * 13 + k)
                c.scumble(hv, "#3a3448", 0.35, 2, 3, 0.5, seed=i * 17 + k)
            c.paint2(m, "bark", base="#4e4e64", shadow="#0c0c22", light="#8a8ea8", thickness=float(max(wl)) * 1.1, flow="contour",
                     seed=500 + i * 7 + k, cast=1.6, rim="#a8c8ff")
            top = c.mask(tube_pts([(x, y - ww * 0.3) for (x, y), ww in zip(sp, wl)], [ww * 0.22 for ww in wl])) * m
            c.glaze(top, "#9aa2c8", 0.5, 2, mode="mix")
            under = c.mask(tube_pts([(x, y + ww * 0.32) for (x, y), ww in zip(sp, wl)], [ww * 0.36 for ww in wl])) * m
            c.glaze(under, "#06061a", 0.6, 3, mode="mix")      # rounded: shaded underside, lit top (no flat planks)
            for q in range(1, len(sp) - 1, 2):     # bark grain across the run
                (x, y), ww = sp[q], wl[q]
                c.stroke([(x - 4, y - ww * 0.4), (x + 2, y), (x - 2, y + ww * 0.4)], 1.4, "#0a0a1e", 0.35, clip=m)
            # moss gathers in the root's lee (the downhill/shaded lower flank)
            lee = c.mask(tube_pts([(x, y + ww * 0.42) for (x, y), ww in zip(sp, wl)], [ww * 0.4 for ww in wl])) * m
            c.scumble(lee, "#3a2e62", 0.6, 3, 4, 0.7, seed=700 + i * 7 + k)
            c.scumble(lee, "#6a5aa0", 0.25, 2, 3, 0.5, seed=800 + i * 7 + k)
            # glowing veins only on the thick runs near the arch
            if t0 == 0.0 and i < 2:
                DP._veins(c, c.mask, [sp[: max(3, len(sp) * 2 // 3)]], m, 900 + i, w=2.0)
            # rootlets: a few, branching from the run toward the soil, ending sunk
            for r in range(3):
                q = rnd.randrange(2, max(3, len(sp) - 1))
                x, y = sp[q]
                sd = 1 if r % 2 == 0 else -1
                a = rnd.random() * 0.6 + (0.9 if sd > 0 else 2.2)
                L = 30 + rnd.random() * 40
                rp = [(x, y), (x + math.cos(a) * L * 0.5, y + math.sin(a) * L * 0.3 + 4), (x + math.cos(a) * L, y + math.sin(a) * L * 0.45 + 8)]
                rm = c.mask(tube_pts(rp, [wl[q] * 0.3, wl[q] * 0.18, 1.0])) * (1 - soft_path)
                c.paint2(rm, "bark", base="#56566c", shadow="#0e0e26", light="#9a9ebc", thickness=4, seed=1000 + i * 10 + r, cast=0.8)


def den(c, rnd, x=706, y=262):
    hole = c.mask(rough(ellipse_pts(x, y + 4, 40, 15, seed=77), 2.0, 7))
    c.scumble(c.mask(rough(ellipse_pts(x, y + 8, 62, 24, seed=78), 3, 8)), "#120e18", 0.6, 3, 4, 0.7, seed=81)   # spoil heap
    c.flat(hole, "#020104", 0.95)
    for k in range(6):   # claw scrapes leading out of it
        sx = x - 30 + k * 11
        c.stroke([(sx, y + 22), (sx - 4, y + 34 + rnd.random() * 6), (sx - 8, y + 44 + rnd.random() * 8)], 1.4, "#060408", 0.55, taper=(1, 0.6, 0.1))
    for ex in (x - 8, x + 6):    # a pair of eyeshine glints in the dark
        g = c.mask(ellipse_pts(ex, y + 2, 2.4, 1.6, seed=int(ex)))
        c.paint2(g, "glass", base="#3a8a8a", shadow="#06141a", light="#d8fff4", thickness=1, emit="#7af0d8", cast=0, accents=0, detail=0,
                 ink=0.0, rim=False, seed=int(ex))


def night_merge(out):
    """Night: little bounce light, so shadow shapes merge and detail vanishes in the darks (Gurney / Johnson). Darks below a threshold
    are pulled together toward one deep blue-violet; then the periphery softens (Ori)."""
    lum = out.mean(-1, keepdims=True)
    k = np.clip((0.16 - lum) / 0.12, 0, 1) * 0.55
    deep = np.array([0.035, 0.035, 0.075], np.float32)
    out = out * (1 - k) + deep * k
    return AR.soft_periphery(out, k=0.65, sat=0.7)


def build():
    rnd = random.Random(31)
    pool = AR.soft_shapes([(1300, 566, 200, 66, 0.0, 1.0), (1180, 600, 70, 26, 0.0, 0.8)], 6, seed=2)
    ground, pathm, wat = AR.paint_ground(DEEP, rnd, PATH, water=pool, extras=lambda c, X, Z, pm, w, r: (root_floor(c, X, Z, pm, w, r), den(c, r)))
    print("ground done", flush=True)
    sp = []
    add = lambda cf, pos, **kw: sp.append(AR.ASprite(cf, pos, **kw))
    # HERO: the arch over the moonpool, right of centre; brightest thing after the lantern
    add(DP.moonroot_arch(2.0, fine=True), ARCH, shadow=160, name="moonroot arch", reflect=True)
    # FRAME: braided columns only at the edges (dark), one far column behind the arch for depth; the centre stays open
    for i, (x, y, sc) in enumerate(((150, 430, 1.8), (60, 960, 2.0), (1820, 380, 1.7), (1900, 1000, 2.0), (1640, 210, 1.1), (520, 230, 1.0))):
        add(DP.braided_column(sc, seed=3100 + i, veins=i >= 4), (x, y), shadow=80, mirror=i % 2 == 0)
    # one huge root breaching in the bottom-left foreground: the dark frame mass
    add(DP.giant_root(2.0, seed=3203, w=520, h=190), (330, 1075), shadow=60)
    # stepping stones: the approach from the path to the pool's near shore (varied sizes, one cluster), and two across the water
    add(DP.pool_stones(1.6, seed=3062, n=3, w=110), (1120, 640), shadow=20)
    add(DP.pool_stones(1.3, seed=3064, n=2, w=70), (1470, 612), shadow=20)
    # ferns: damp ground, so they cluster at the pool's edge and in the arch feet's shade (groups of 2-4, never scattered)
    ferns = [(1080, 592, 1.5), (1046, 610, 1.2), (1100, 624, 1.0),          # near shore, beside the stones
             (1548, 580, 1.6), (1590, 598, 1.2), (1520, 620, 1.0),          # far shore under the right foot
             (1240, 640, 1.1), (1290, 650, 0.9),                            # front lip of the pool
             (240, 520, 1.4), (200, 540, 1.0)]                              # at the left column's foot (shade)
    for i, (x, y, sc) in enumerate(ferns):
        add(DP.silver_fern(sc * 1.1, seed=3300 + i), (x, y), shadow=24, mirror=i % 2 == 0)
    # moss cushions in the crooks: arch feet, column feet, where roots leave the arch
    for i, (x, y, n) in enumerate(((1010, 540, 3), (1600, 546, 2), (1180, 492, 2), (210, 452, 3), (1760, 400, 2), (140, 990, 2))):
        add(DP.violet_moss(1.6, seed=3400 + i, n=n), (x, y), shadow=20)
    # the ingredient: sap beads where a root is wounded beside the path (readable, on the walk to the arch)
    saps = [(940, 690), (800, 476)]
    for i, (x, y) in enumerate(saps):
        add(DP.sap_wound(1.6, seed=3500 + i), (x, y), shadow=30, mirror=i % 2 == 1)
    # the Gloamjaw creeping in at the edge of the lantern's reach, out of the shade of the left wall (its habitat: dark pockets)
    add(DP.offering_cairn(1.7), (1190, 478), shadow=40, name="offering cairn")      # framed inside the arch, not hidden by the player
    import designs_gloamjaw5 as GJ
    add(GJ.gloamjaw("creep"), (520, 640), shadow=40, mirror=True, name="gloamjaw")
    sp.append(AR.forager_sprite())
    print("sprites", len(sp), flush=True)
    lights = AR.lantern_lights()
    lights.append((1300, 200, 1300, 520, 380, 180, "#7aa0ff", 0.78, 200))      # arch veins: the focal glow
    lights.append((1300, 540, 1300, 570, 240, 90, "#9ab8ff", 0.45, 40))       # moonpool
    for (gx, gy) in saps:
        lights.append((gx, gy - 30, gx, gy, 110, 54, "#7a9aff", 0.45, 30))
    dap = AR.soft_shapes([(1300, 570, 210, 70, 0.0, 1.0), (1300, 420, 140, 60, 0.0, 0.5)], 14, seed=3)
    mist = AR.soft_shapes([(260, 300, 360, 80, 0.0, 1.0), (1650, 250, 360, 80, 0.0, 1.0), (1300, 610, 240, 40, 0.0, 0.5),
                           (800, 230, 360, 70, 0.0, 0.9)], 30, seed=4) * 0.34
    motes = [(1300, 470, "#b8ccff", 46, 380, 300)] + [(x, y, "#a8c0ff", 12, 60, 90) for (x, y) in saps]
    AR.render("deep_d5", DEEP, ground, wat, sp, lights, dap, mist, ((1240, 120, 0.18), (1420, 60, 0.09)), motes, rnd, post=night_merge)


def kit():
    AR.kit_sheet("deep_kit", [("moonroot_arch (landmark)", DP.moonroot_arch(2.0)), ("giant_root", DP.giant_root(2.0)),
                              ("braided_column", DP.braided_column(2.0)), ("silver_fern", DP.silver_fern(2.0)),
                              ("violet_moss", DP.violet_moss(2.0)), ("sap_node (ingredient)", DP.sap_node(2.0)),
                              ("pool_stones", DP.pool_stones(2.0))])


if __name__ == "__main__":
    kit() if "--kit" in sys.argv else build()
