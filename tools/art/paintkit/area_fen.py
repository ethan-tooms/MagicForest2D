"""B10 R-1: Mirror Fen concept still (same camera and grade as VF-B).  python tools/art/paintkit/areas.py fen"""
from __future__ import annotations

import random
import sys

import areas as AR
import designs_fen as FN
from forest_still import S

FEN = dict(AR.HOLLOW, soil=("#2c3032", "#343a36"), litter=("#3a3e30", "#565a3e"), moss=("#22423a", "#3e6a52"), path="#6a6c5c",
           leaf_cols=("#7a7a52", "#9a9a66", "#5a5e40", "#b8b48a", "#4a5040"), grass="#6a9a72", flowers=("#e8f0ff", "#bfe8ff", "#d8f8e8"),
           pebble="#5e6470", amb="#3e5286", amb_k=0.9, dapple="#9ab8e8", rim="#a8c4f4", rim_k=0.62, fog="#284260", far_k=0.5,
           shaft="#a8c8ff", firefly="#d0ffe0", fireflies=24, fg_tint="#5a7494", lift=1.14, leaf_n=4000, grass_n=3400,
           water=("#06101a", "#102632", "#3e6a80"), refl_tint="#7a9ec0", moss_bias=0.04,
           fg_foliage=("#14242a", "#04080a", "#2a4a50", "#4a8a9a"))

PATH = [(-14, 5.0), (-9, 3.0), (-5.6, 2.4), (-3.0, 0.6), (-0.4, 0.2), (2.0, -0.6), (4.4, -0.2), (7.0, -2.2), (11, -3.6)]


def build():
    rnd = random.Random(11)
    water = AR.soft_shapes([(330, 640, 330, 120, 0.12, 1.0), (620, 840, 300, 90, -0.05, 1.0), (1500, 360, 360, 100, -0.1, 1.0),
                            (1180, 300, 200, 60, 0.0, 0.9), (1560, 860, 380, 110, 0.08, 1.0), (1180, 900, 160, 50, 0.0, 0.9),
                            (180, 340, 240, 70, 0.0, 0.9)], 10, seed=1)
    ground, pathm, wat = AR.paint_ground(FEN, rnd, PATH, water=water)
    print("ground done", flush=True)
    sp = []
    add = lambda cf, pos, **kw: sp.append(AR.ASprite(cf, pos, **kw))
    add(FN.drowned_willow(2.0), (470, 560), shadow=140, name="drowned willow", reflect=True)
    add(FN.stilt_tree(1.6, seed=1022), (1480, 400), shadow=60, reflect=True)
    add(FN.stilt_tree(1.3, seed=1023), (1720, 300), shadow=40, reflect=True, mirror=True)
    add(FN.stilt_tree(1.5, seed=1024), (180, 900), shadow=60, reflect=True, mirror=True)
    add(FN.drowned_snag(1.5), (760, 860), shadow=30, reflect=True)
    add(FN.drowned_snag(1.2, seed=1032), (1640, 880), shadow=30, reflect=True, mirror=True)
    for i, (x, y, sc) in enumerate(((300, 330, 1.1), (1170, 290, 1.0), (1830, 420, 1.2))):   # back wall: smaller, in fog
        add(FN.stilt_tree(sc, seed=1100 + i), (x, y), shadow=0, reflect=True, mirror=i % 2 == 0)
    reeds = [(620, 700), (700, 690), (240, 560), (980, 840), (1300, 410), (1660, 470), (1880, 800), (1380, 820), (120, 720),
             (900, 360), (560, 900), (1250, 960), (1760, 600), (60, 520)]
    for i, (x, y) in enumerate(reeds):
        add(FN.mirror_reeds(1.6 + (i % 3) * 0.2, seed=1200 + i, n=12 + i % 6), (x, y), shadow=20, reflect=True, mirror=i % 2 == 0)
    glows = []
    for i, (x, y, b) in enumerate(((380, 700, 1), (560, 800, 2), (240, 640, 0), (1420, 340, 1), (1600, 330, 0), (1460, 880, 1),
                                   (1700, 930, 0), (1120, 920, 1), (820, 820, 0))):
        add(FN.moonlily(1.6, seed=1300 + i, n=3 + i % 3, blooms=b), (x, y), shadow=0)
        if b:
            glows.append((x, y - 10))
    for i, (x, y) in enumerate(((700, 620), (1380, 560), (1240, 340), (1060, 780), (300, 500))):   # on the banks, by the water
        add(FN.hummock(1.5, seed=1400 + i), (x, y), shadow=24, reflect=True)
    rice = [(1120, 660), (1190, 690), (830, 540)]
    for i, (x, y) in enumerate(rice):
        add(FN.fenpearl_rice(1.7, seed=1500 + i), (x, y), shadow=18)
    sp.append(AR.forager_sprite())
    print("sprites", len(sp), flush=True)
    lights = AR.lantern_lights()
    for (gx, gy) in glows:
        lights.append((gx, gy - 20, gx, gy, 120, 60, "#9fe8ff", 0.45, 30))
    for (gx, gy) in rice:
        lights.append((gx, gy - 30, gx, gy, 90, 45, "#8ae0d8", 0.35, 30))
    lights.append((470, 300, 470, 560, 300, 140, "#7ae8dc", 0.35, 160))    # willow glow
    dap = AR.soft_shapes([(300, 520, 140, 50, 0.2, 1.0), (760, 330, 110, 40, 0.3, 0.8), (1180, 420, 130, 44, -0.2, 0.9),
                          (1380, 760, 150, 52, 0.1, 1.0), (1700, 560, 120, 46, 0.0, 0.8), (980, 900, 100, 36, 0.2, 0.7)], 14, seed=3)
    mist = AR.soft_shapes([(330, 640, 320, 50, 0.1, 1.0), (1500, 360, 360, 60, 0.0, 1.0), (1560, 860, 300, 50, 0.0, 0.8),
                           (900, 220, 300, 50, 0.0, 0.7)], 30, seed=4) * 0.28
    motes = [(x, y, "#c8f4ff", 18, 110, 140) for (x, y) in glows] + [(x, y, "#bff0e8", 14, 80, 110) for (x, y) in rice]
    AR.render("fen_still", FEN, ground, wat, sp, lights, dap, mist, ((420, 70, 0.10), (1240, 90, 0.09), (1560, 50, 0.06)), motes, rnd)


def kit():
    AR.kit_sheet("fen_kit", [("mirror_reeds", FN.mirror_reeds(2.0)), ("moonlily", FN.moonlily(2.0, blooms=2)),
                             ("stilt_tree", FN.stilt_tree(2.0)), ("drowned_snag", FN.drowned_snag(2.0)), ("hummock", FN.hummock(2.0)),
                             ("fenpearl_rice (ingredient)", FN.fenpearl_rice(2.0)), ("drowned_willow (landmark)", FN.drowned_willow(2.0))])


if __name__ == "__main__":
    kit() if "--kit" in sys.argv else build()
