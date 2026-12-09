"""B10 R-1: Moonroot Deep concept still (same camera and grade as VF-B).  python tools/art/paintkit/areas.py deep"""
from __future__ import annotations

import math
import random
import sys

import numpy as np

import areas as AR
import designs_deep as DP
from paintkit2 import hexc, rough, tube_pts

DEEP = dict(AR.HOLLOW, soil=("#26222e", "#2e2a36"), litter=("#3a3446", "#4a425a"), moss=("#2e2648", "#4a3e72"), path="#5e5a6e",
            leaf_cols=("#5a5476", "#6e6890", "#3e3a52", "#8a84a8"), grass="#5a6a9a", flowers=("#e0e8ff", "#c0c8ff", "#d8c8ff"),
            pebble="#6a6a80", amb="#323c78", amb_k=0.72, dapple="#8aa0ff", rim="#a8c0ff", rim_k=0.7, fog="#1c2040", far_k=0.55,
            shaft="#b0c4ff", firefly="#c8d8ff", fireflies=20, fg_tint="#4e5a98", lift=1.1, leaf_n=3000, grass_n=900, moss_bias=0.05,
            water=("#04081a", "#0e1838", "#5a74b8"), refl_tint="#8aa0e0", fg_foliage=("#141a30", "#04060c", "#2a3460", "#6a8ad8"))

PATH = [(-14, 4.4), (-9, 2.8), (-5, 1.6), (-2.4, 0.6), (-0.2, 0.1), (2.2, -0.8), (4.6, -1.6), (7.4, -3.0), (11, -4.4)]


def root_floor(c, X, Z, pathm, wat, rnd):
    """Pale roots snaking across the floor (sunk at the ends), violet moss filling between them."""
    for i in range(46):
        x, y = rnd.random() * 1920, 200 + rnd.random() * 880
        if pathm[int(min(y, 1079)), int(x)] > 0.5:
            continue
        a = rnd.random() * math.pi
        pts = [(x, y)]
        for j in range(5):
            a += (rnd.random() - 0.5) * 0.8
            x, y = x + math.cos(a) * 36, y + math.sin(a) * 14
            pts.append((x, y))
        m = c.mask(rough(tube_pts(pts, [4, 10, 13, 12, 9, 3]), 1.0, i))
        c.paint2(m, "bark", base="#5a5a70", shadow="#10102a", light="#a8acc8", thickness=8, seed=500 + i, cast=1.0, rim="#a8c8ff")
        if i % 3 == 0:
            c.paint2(c.mask(tube_pts([(px, py - 2) for px, py in pts[1:5]], [1.6, 1.6, 1.4, 0.5])) * m, "flesh", thickness=1, cast=0,
                     accents=0, detail=0, ink=0.15, rim=False, seed=600 + i, base="#cfe4ff", shadow="#4a6aa8", light="#ffffff", emit="#4a7aff")


def build():
    rnd = random.Random(31)
    pool = AR.soft_shapes([(1300, 560, 210, 74, 0.0, 1.0)], 6, seed=2)
    ground, pathm, wat = AR.paint_ground(DEEP, rnd, PATH, water=pool, extras=root_floor)
    print("ground done", flush=True)
    sp = []
    add = lambda cf, pos, **kw: sp.append(AR.ASprite(cf, pos, **kw))
    add(DP.moonroot_arch(2.0), (1300, 520), shadow=160, name="moonroot arch", reflect=True)
    add(DP.pool_stones(1.6, seed=3062, n=6, w=260), (1300, 660), shadow=20)
    add(DP.pool_stones(1.4, seed=3063, n=4, w=160), (1110, 590), shadow=20)
    add(DP.pool_stones(1.4, seed=3064, n=4, w=160), (1500, 600), shadow=20)
    for i, (x, y, sc) in enumerate(((240, 420, 1.7), (520, 260, 1.4), (1760, 340, 1.6), (900, 230, 1.2), (80, 880, 1.8), (1880, 900, 1.8),
                                    (1600, 200, 1.2))):
        add(DP.braided_column(sc, seed=3100 + i), (x, y), shadow=80, mirror=i % 2 == 0)
    for i, (x, y, sc, w, h) in enumerate(((560, 760, 1.6, 420, 170), (420, 520, 1.3, 380, 150), (1580, 860, 1.6, 420, 180),
                                          (860, 950, 1.5, 380, 150))):
        add(DP.giant_root(sc, seed=3200 + i, w=w, h=h), (x, y), shadow=60, mirror=i % 2 == 1)
    for i, (x, y) in enumerate(((720, 560), (330, 640), (1080, 760), (1700, 640), (180, 600), (1460, 760), (960, 420), (620, 420),
                                (1200, 900), (300, 980))):
        add(DP.silver_fern(1.6, seed=3300 + i), (x, y), shadow=24, mirror=i % 2 == 0)
    for i, (x, y) in enumerate(((800, 700), (460, 860), (1240, 820), (1820, 740), (140, 740), (1000, 640))):
        add(DP.violet_moss(1.6, seed=3400 + i, n=2 + i % 3), (x, y), shadow=20)
    saps = [(820, 560), (1110, 680)]
    for i, (x, y) in enumerate(saps):
        add(DP.sap_node(1.6, seed=3500 + i), (x, y), shadow=30, mirror=i % 2 == 1)
    sp.append(AR.forager_sprite())
    print("sprites", len(sp), flush=True)
    lights = AR.lantern_lights()
    lights.append((1300, 200, 1300, 520, 360, 170, "#7aa0ff", 0.5, 200))      # arch veins
    lights.append((1300, 520, 1300, 560, 220, 90, "#9ab8ff", 0.35, 40))       # moonpool
    for (gx, gy) in saps:
        lights.append((gx, gy - 30, gx, gy, 100, 50, "#7a9aff", 0.4, 30))
    dap = AR.soft_shapes([(1300, 560, 200, 70, 0.0, 1.0), (600, 640, 90, 34, 0.2, 0.5)], 14, seed=3)
    mist = AR.soft_shapes([(300, 300, 320, 70, 0.0, 1.0), (1600, 260, 340, 70, 0.0, 1.0), (1300, 600, 260, 50, 0.0, 0.6),
                           (900, 200, 300, 60, 0.0, 0.8)], 30, seed=4) * 0.3
    motes = [(1300, 480, "#b8ccff", 40, 380, 300)] + [(x, y, "#a8c0ff", 12, 60, 90) for (x, y) in saps]
    AR.render("deep_still", DEEP, ground, wat, sp, lights, dap, mist, ((1240, 120, 0.16), (1420, 60, 0.08)), motes, rnd)


def kit():
    AR.kit_sheet("deep_kit", [("moonroot_arch (landmark)", DP.moonroot_arch(2.0)), ("giant_root", DP.giant_root(2.0)),
                              ("braided_column", DP.braided_column(2.0)), ("silver_fern", DP.silver_fern(2.0)),
                              ("violet_moss", DP.violet_moss(2.0)), ("sap_node (ingredient)", DP.sap_node(2.0)),
                              ("pool_stones", DP.pool_stones(2.0))])


if __name__ == "__main__":
    kit() if "--kit" in sys.argv else build()
