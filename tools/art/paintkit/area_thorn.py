"""B10 R-1: Thornwood concept still (same camera and grade as VF-B).  python tools/art/paintkit/areas.py thorn"""
from __future__ import annotations

import random
import sys

import areas as AR
import designs_thorn as TH

THORN = dict(AR.HOLLOW, soil=("#2e2228", "#3a2a2a"), litter=("#4a2a2a", "#6a3a30"), moss=("#2a3a2e", "#405a3a"), path="#6a5446",
             leaf_cols=("#6a2a34", "#8a3a3a", "#4a1e2a", "#9a5a3a", "#5a2a40", "#7a4a3a"), grass="#5a7a44",
             flowers=("#e8d8f0", "#c8a8e8", "#f0c8d8"), pebble="#5e5660", amb="#3e4478", amb_k=0.8, dapple="#9a98d8", rim="#a8a8f0",
             rim_k=0.55, fog="#2a2638", far_k=0.5, shaft="#a8a4ff", firefly="#e8ffa0", fireflies=30, fg_tint="#5a5488", lift=1.12,
             leaf_n=14000, grass_n=1400, moss_bias=-0.03, fg_foliage=("#1e1420", "#060306", "#3a2a3e", "#6a5a9a"))

PATH = [(-14, 4.0), (-9, 2.6), (-5.4, 1.8), (-2.6, 0.4), (-0.3, 0.2), (2.0, -1.0), (4.0, -1.6), (6.4, -3.4), (11, -4.6)]


def build():
    rnd = random.Random(21)
    ground, pathm, wat = AR.paint_ground(THORN, rnd, PATH)
    print("ground done", flush=True)
    sp = []
    add = lambda cf, pos, **kw: sp.append(AR.ASprite(cf, pos, **kw))
    add(TH.antler_stone(2.0), (420, 470), shadow=100, name="antler stone")
    walls = [  # overlapping thickets forming two tangled walls either side of the path, plus a back wall
        (720, 430, 1.6, 300, 250), (560, 470, 1.5, 260, 220), (880, 380, 1.4, 260, 220), (1060, 330, 1.4, 280, 230),
        (1180, 740, 1.7, 320, 270), (1380, 820, 1.7, 300, 260), (1580, 760, 1.6, 300, 250), (1780, 840, 1.7, 300, 260),
        (980, 860, 1.8, 320, 270), (760, 960, 1.8, 320, 260), (500, 900, 1.7, 300, 260), (260, 860, 1.7, 300, 260),
        (60, 760, 1.6, 280, 240), (1460, 470, 1.6, 300, 250), (1680, 520, 1.5, 280, 240), (1880, 600, 1.5, 260, 230),
        (1300, 300, 1.4, 260, 220), (1560, 280, 1.4, 280, 220), (100, 520, 1.5, 260, 240), (260, 640, 1.3, 220, 200)]
    for i, (x, y, sc, w, h) in enumerate(walls):
        add(TH.thorn_thicket(sc, seed=2100 + i, w=w, h=h), (x, y), shadow=90, mirror=i % 2 == 0)
    for i, (x, y, sc) in enumerate(((560, 300, 1.7), (1340, 280, 1.8), (1800, 420, 1.6), (180, 330, 1.5), (960, 230, 1.3))):
        add(TH.thorn_tree(sc, seed=2200 + i), (x, y), shadow=70, mirror=i % 2 == 1)
    for i, (x, y) in enumerate(((880, 560), (1300, 480), (700, 640), (1520, 700), (380, 680), (1660, 600))):
        add(TH.plum_shrub(1.5, seed=2300 + i), (x, y), shadow=40, mirror=i % 2 == 0)
    add(TH.thorn_log(1.6), (1260, 580), shadow=80)
    berries = [(1080, 650), (860, 500), (1120, 520)]
    for i, (x, y) in enumerate(berries):
        add(TH.thornberry(1.6, seed=2400 + i), (x, y), shadow=24, mirror=i % 2 == 1)
    sp.append(AR.forager_sprite())
    print("sprites", len(sp), flush=True)
    lights = AR.lantern_lights()
    for (gx, gy) in berries:
        lights.append((gx, gy - 30, gx, gy, 90, 45, "#d05a9a", 0.3, 30))
    dap = AR.soft_shapes([(330, 560, 100, 40, 0.2, 0.8), (1000, 420, 110, 40, -0.1, 0.8), (1380, 880, 120, 44, 0.1, 0.8),
                          (1650, 460, 90, 34, 0.0, 0.6)], 14, seed=3)
    mist = AR.soft_shapes([(300, 280, 300, 60, 0.0, 1.0), (1500, 240, 340, 70, 0.0, 1.0), (900, 200, 260, 50, 0.0, 0.7)], 30, seed=4) * 0.2
    motes = [(x, y, "#f0a8d8", 8, 60, 70) for (x, y) in berries]
    AR.render("thorn_still", THORN, ground, None, sp, lights, dap, mist, ((420, 50, 0.06), (1260, 60, 0.05)), motes, rnd)


def kit():
    AR.kit_sheet("thorn_kit", [("thorn_thicket", TH.thorn_thicket(2.0)), ("thorn_tree", TH.thorn_tree(2.0)), ("plum_shrub", TH.plum_shrub(2.0)),
                               ("thorn_log", TH.thorn_log(2.0)), ("thornberry (ingredient)", TH.thornberry(2.0)),
                               ("antler_stone (landmark)", TH.antler_stone(2.0))])


if __name__ == "__main__":
    kit() if "--kit" in sys.argv else build()
