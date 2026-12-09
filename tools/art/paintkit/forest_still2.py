"""VX-1R Refinement 2 (D-029): refined forest paint-test still, for the Check-in G before/after.

Same camera, layout anchors, palette, lantern, glowcaps and illustrated style as forest_still.py (the "before",
which still renders unchanged). Changes, per FACE_AND_FOREST_PLAN.md section 8:
  - readability outside the lantern: higher moon ambient, cool moon rim on sprite edges, lighter soil mid-values
  - no light/mist "X": the path no longer crosses a branch at the player; dapples and mist are hand-placed shapes
  - new silhouettes and variants (designs3), hand-made clusters, fewer identical repeats
  - textures: soil clods and root fibres, lit moss cushions, strata rocks with lichen, leaf-stroke foliage
  - landmarks: the forager's shrine stone and a glowing mushroom-tree
  - snoutroot on packed lighter soil beside a glowcap, with a stronger contact shadow
  - forager with the chosen face A (D-031)
Output: docs/vx1/r/forest_still_g.png (+ _grey, _x2)        Run: python tools/art/paintkit/forest_still2.py
"""
from __future__ import annotations

import math
import os
import random
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageOps

sys.path.insert(0, os.path.dirname(__file__))
import designs2 as D  # noqa: E402
import designs3 as D3  # noqa: E402
import face  # noqa: E402
import forest_still as F  # noqa: E402
from forest_still import CHAR_SCALE, CX, CY, H, LAYOUT, OUT, S, W, Sprite  # noqa: E402
from paintkit2 import blur, ellipse_pts, hexc, rough, smoothstep  # noqa: E402

PATH = [(-14, 4.6), (-10, 2.0), (-7, 3.0), (-4.2, 1.5), (-1.8, 1.5), (-0.3, 0.3), (1.6, -0.5), (3.4, -0.2), (5.4, -1.9),
        (8, -1.8), (11, -4)]


def soft_shapes(shapes, sigma, seed=0):
    """Hand-placed soft shapes: (x, y, rx, ry, rot, strength) in screen px -> map in 0..1."""
    m = Image.new("F", (W, H), 0.0)
    rnd = random.Random(seed)
    for (x, y, rx, ry, rot, k) in shapes:
        layer = Image.new("L", (W, H), 0)
        pts = rough(ellipse_pts(x, y, rx, ry, n=40, rot=rot, seed=int(x)), max(rx, ry) * 0.12, int(y), freq=4)
        ImageDraw.Draw(layer).polygon(pts, fill=int(255 * k))
        m = Image.fromarray(np.maximum(np.asarray(m), np.asarray(layer, np.float32) / 255))
        rnd.random()
    return np.clip(blur(np.asarray(m, np.float32), sigma), 0, 1)


def ground_extras(c, X, Z, pathm, rnd):
    """Soil clods and root fibres, lit moss-cushion tops, packed soil under the snoutroot, tracks to it."""
    # packed, lighter soil where the snoutroot stands (beside the glowcap)
    sx, sy = S(*LAYOUT["snoutroot"]["pos"])
    pk = c.mask(rough(ellipse_pts(sx - 10, sy + 2, 95, 34, seed=5), 6, 5))
    c.glaze(pk, "#8a7462", 0.55, 6, mode="mix")
    for _ in range(int(140 * F.area_k())):
        x, y = sx - 90 + rnd.random() * 170, sy - 26 + rnd.random() * 56
        if pk[int(y), int(x)] < 0.3:
            continue
        c.stroke_px([(x, y), (x + 4 + rnd.random() * 4, y + 0.6)], 1.6, hexc("#a8907a") * (0.85 + rnd.random() * 0.3), 0.7, taper=(0.3, 1, 0.3))
    # tracks from the path to the snoutroot
    for k in range(7):
        tx, ty = S(1.8 + k * 0.24, 0.0 + k * 0.15)
        for t in (-1, 0, 1):
            c.stroke_px([(tx, ty), (tx + t * 3 - 1, ty + 3)], 1.4, "#2a1a1a", 0.6, taper=(1, 0.2))
    # clods: small lumps with a lit top and a dark underside, mostly off the path
    for _ in range(int(900 * F.area_k())):
        x, y = rnd.random() * W, rnd.random() * H
        if pathm[int(y), int(x)] > 0.5 and rnd.random() < 0.8:
            continue
        r = 1.6 + rnd.random() * 3.2
        base = hexc("#4a3a34") * (0.8 + rnd.random() * 0.4)
        c.flat(c.mask(ellipse_pts(x, y + r * 0.3, r * 1.1, r * 0.55, n=16)), "#140c10", 0.6)
        c.flat(c.mask(ellipse_pts(x, y, r, r * 0.6, n=16)), base, 1.0)
        c.dot(x - r * 0.3, y - r * 0.25, r * 0.4, base * 1.6, 0.7)
    # root fibres: thin pale wandering lines
    for _ in range(int(140 * F.area_k())):
        x, y = rnd.random() * W, rnd.random() * H
        pts = [(x, y)]
        a = rnd.random() * math.tau
        for j in range(4):
            a += (rnd.random() - 0.5) * 1.4
            x, y = x + math.cos(a) * 8, y + math.sin(a) * 4
            pts.append((x, y))
        c.stroke_px(pts, 0.9, hexc("#b8a088"), 0.45, taper=(0.2, 1, 1, 1, 0.2))
    # moss cushions: domes with lit tops on the mossy areas
    for _ in range(int(700 * F.area_k())):
        x, y = rnd.random() * W, rnd.random() * H
        if pathm[int(y), int(x)] > 0.3:
            continue
        g = c.rgb[int(y), int(x)]
        if not (g[1] > g[0] * 1.05 and g[1] > g[2]):
            continue
        r = 3 + rnd.random() * 5
        c.flat(c.mask(ellipse_pts(x, y + r * 0.25, r * 1.1, r * 0.5, n=16)), "#0e1a14", 0.5)
        c.flat(c.mask(ellipse_pts(x, y, r, r * 0.55, n=16)), hexc("#3e6a42") * (0.8 + rnd.random() * 0.4), 1.0)
        c.flat(c.mask(ellipse_pts(x - r * 0.2, y - r * 0.22, r * 0.6, r * 0.28, n=16)), "#9ac070", 0.75)


def build(out_name="forest_still_g"):
    F.SEAMLESS = True
    t0 = time.time()
    rnd = random.Random(7)
    ground, pathm = F.paint_ground(rnd, path=PATH, branch=None, lift=1.18, extras=ground_extras)
    print("ground", round(time.time() - t0, 1), flush=True)
    sp = []
    add = lambda cf, pos, **kw: sp.append(Sprite(cf[0], cf[1], pos, **kw))
    # --- kept anchors (hero tree, pale trees, log)
    add(D.hero_tree(0.87 * 2), S(-6.6, -3.4), shadow=150, name="hero tree")
    add(D.pale_tree(0.8 * 2), S(6.8, -4.6), shadow=60)
    add(D.hero_tree(0.7 * 2, seed=44), S(-8.8, 3.4), mirror=True, shadow=120)
    add(D.pale_tree(0.62 * 2, seed=55), S(-1.0, -8.0), shadow=50)
    add(D.mossy_log(0.8 * 2), S(-1.4, -3.9), shadow=150)
    # --- new silhouettes + landmarks
    add(D3.mushroom_tree(0.74 * 2), S(2.8, -5.2), shadow=110, name="mushroom tree")
    add(D3.shrine_stone(0.9 * 2), S(-5.0, 0.6), shadow=90, name="shrine")
    add(D3.corkscrew_tree(0.72 * 2), S(-9.6, -1.0), shadow=90)
    add(D3.glowmoss_willow(0.78 * 2), S(7.6, -1.2), shadow=130)
    add(D3.shelf_stump(0.8 * 2), S(-2.4, 5.4), shadow=80)
    # --- stones become strata rocks with lichen
    for i, (x, z) in enumerate(LAYOUT["stones"]):
        add(D3.strata_rock(1.0 * 2, seed=771 + i, w=40 + (i % 3) * 14, h=26 + (i % 2) * 8), S(x, z), shadow=34)
    glows = []
    for i, g in enumerate(LAYOUT["glowcaps"]):
        pos = S(*g["pos"])
        add((D.glowcaps("B", 0.55 * 2, seed=31 + i, n=5 - i), D.GLOW_FOOT), pos, shadow=45)
        glows.append(pos)
    add((D.snoutroot("B", 0.5 * 2, "idle"), D.SNOUT_FOOT), S(*LAYOUT["snoutroot"]["pos"]), shadow=75)
    add((face.forager("A", "neutral", CHAR_SCALE * 2), D.FORAGER_FOOT), S(0, 0), shadow=36)
    pods = []
    for (x, z, kind) in ((-3.6, -2.2, "pod"), (4.6, -3.0, "pod"), (-0.6, 3.4, "vine"), (5.6, 2.2, "frond"), (-6.6, -0.8, "frond"),
                         (2.4, -2.6, "vine")):
        if kind == "pod":
            cf = D.lantern_pod(0.9 * 2, seed=int(x * 10) + 90)
            pods.append(S(x, z))
        elif kind == "vine":
            cf = D.bladder_vine(0.8 * 2, seed=int(x * 10) + 100)
        else:
            cf = D.whisper_frond(0.85 * 2, seed=int(x * 10) + 110)
        add(cf, S(x, z), shadow=26)

    # undergrowth palette: 4 ferns, 3 bushes, moss; each call has its own seed so no sprite repeats
    kinds = ["fern", "fern_sword", "fern_lady", "berry", "broadleaf", "bramble", "moss"]
    counter = {"n": 0}

    def plant(kind, sc, pos, mirror=False, shadow=30):
        counter["n"] += 1
        sd = 900 + counter["n"] * 7
        cf = {"fern": lambda: D.fern(sc * 2, seed=sd), "fern_sword": lambda: D3.fern_sword(sc * 2, seed=sd),
              "fern_lady": lambda: D3.fern_lady(sc * 2, seed=sd), "berry": lambda: D.berry_bush(sc * 2, seed=sd),
              "broadleaf": lambda: D3.bush_broadleaf(sc * 2, seed=sd), "bramble": lambda: D3.bush_bramble(sc * 2, seed=sd),
              "moss": lambda: D3.moss_cushion(sc * 2, seed=sd, n=2 + sd % 3)}[kind]()
        add(cf, pos, mirror=mirror, shadow=shadow)

    # hand-made clusters hugging trees, log, stones and landmarks
    clusters = [
        ((-6.6, -3.4), [("fern_lady", 0.8, 70, 30), ("moss", 0.9, -60, 40), ("fern_sword", 0.7, 130, 10)]),
        ((-1.4, -3.9), [("bramble", 0.7, -150, 20), ("moss", 0.8, 120, 26), ("fern", 0.6, 170, 14)]),
        ((-5.0, 0.6), [("moss", 0.8, -70, 16), ("fern_sword", 0.6, 70, 6)]),
        ((2.8, -5.2), [("fern_lady", 0.7, -90, 20), ("moss", 0.9, 80, 24), ("broadleaf", 0.6, 150, -10)]),
        ((7.6, -1.2), [("fern_sword", 0.8, -100, 30), ("moss", 0.8, 60, 30)]),
        ((-2.4, 5.4), [("fern_lady", 0.8, 90, 16), ("bramble", 0.7, -100, 10)]),
        ((6.8, -4.6), [("berry", 0.7, 60, 20), ("fern", 0.6, -70, 14)]),
        ((-8.8, 3.4), [("broadleaf", 0.9, 90, 20), ("fern_sword", 0.8, -40, 40)]),
        ((-3.9, -1.0), [("moss", 0.6, 40, 12)]),
        ((4.0, 2.6), [("fern_lady", 0.6, 60, 8), ("moss", 0.6, -50, 10)]),
    ]
    for (wx, wz), items in clusters:
        bx, by = S(wx, wz)
        for k, (kind, sc, dx, dy) in enumerate(items):
            plant(kind, sc, (bx + dx, by + dy), mirror=(k + int(wx)) % 2 == 0)
    # forest wall at the back: trunks of mixed species receding into the fog
    for i in range(13):
        x = -40 + i * 160 + (rnd.random() - 0.5) * 70
        y = 120 + rnd.random() * 110 + (40 if 600 < x < 1300 else 0)
        if 560 < x < 900 or 1380 < x < 1600:
            continue
        r = rnd.random()
        if r < 0.35:
            cf = D.pale_tree((0.45 + rnd.random() * 0.2) * 2, seed=500 + i)
        elif r < 0.65:
            cf = D.hero_tree((0.38 + rnd.random() * 0.15) * 2, seed=520 + i)
        else:
            cf = D3.corkscrew_tree((0.45 + rnd.random() * 0.15) * 2, seed=560 + i)
        add(cf, (x, y), mirror=rnd.random() < 0.5, shadow=0)
        plant(kinds[(i * 3) % 6], 0.8, (x + 70, y + 20), mirror=i % 3 == 0, shadow=0)
    # outer undergrowth ring, mixed variants, gaps left open so it doesn't read as a fence
    for i in range(24):
        a = i / 24 * math.tau + rnd.random() * 0.2
        ex, ey = 960 + math.cos(a) * (900 + rnd.random() * 120), 540 + math.sin(a) * (470 + rnd.random() * 80)
        if 0 < ey < 160 or rnd.random() < 0.15:
            continue
        plant(kinds[rnd.randrange(6)], 0.7 + rnd.random() * 0.3, (ex, ey), mirror=rnd.random() < 0.5, shadow=45)
    print("sprites", len(sp), round(time.time() - t0, 1), flush=True)

    alb, emit, nrm, spr, gyb = F.composite(ground, sp, rnd)
    lx, ly = CX + 43, CY - 92
    lights = [(lx, ly, lx, CY + 4, 360, 180, "#ffb066", 1.55, 90)]
    for (gx, gy) in glows:
        lights.append((gx, gy - 30, gx, gy, 170, 85, "#4ee6d8", 0.85, 50))
    for (px_, py_) in pods:
        lights.append((px_, py_ - 80, px_, py_, 110, 55, "#ff9a4a", 0.5, 60))
    mx, my = S(2.8, -5.2)
    lights.append((mx, my - 300, mx, my, 260, 120, "#5ad8e8", 0.42, 160))     # mushroom-tree glow
    sx_, sy_ = S(-5.0, 0.6)
    lights.append((sx_ + 30, sy_ - 60, sx_, sy_, 120, 60, "#ffb050", 0.45, 40))  # shrine candle
    wx_, wy_ = S(7.6, -1.2)
    lights.append((wx_, wy_ - 120, wx_, wy_, 200, 90, "#4ee6d8", 0.25, 120))  # willow tips
    lights.append((lx, ly, lx, CY + 4, 900, 450, "#ff9a5a", 0.18, 200))
    # hand-placed moon dapples (canopy gaps), scattered, never in a line
    dap = soft_shapes([(330, 560, 120, 46, 0.2, 1.0), (520, 830, 140, 50, -0.1, 0.9), (760, 330, 110, 40, 0.3, 0.8),
                       (1180, 420, 130, 44, -0.2, 0.9), (1380, 880, 150, 52, 0.1, 1.0), (1700, 560, 120, 46, 0.0, 0.8),
                       (230, 900, 100, 40, 0.0, 0.7), (1010, 900, 90, 34, 0.25, 0.6), (1600, 340, 90, 34, -0.1, 0.6),
                       (560, 640, 70, 28, 0.0, 0.6)], 14, seed=3)
    out = F.grade(alb, emit, nrm, spr, gyb, lights, rnd, amb_k=0.86, dap=dap, moon_rim=0.55)
    mist = soft_shapes([(300, 260, 300, 60, 0.0, 1.0), (1500, 230, 340, 70, 0.0, 1.0), (180, 700, 160, 50, 0.0, 0.8),
                        (1780, 760, 180, 50, 0.0, 0.8), (900, 200, 260, 50, 0.0, 0.7)], 30, seed=4) * 0.24
    out = F.atmosphere(out, rnd, mist=mist, far_k=0.45, shafts_list=((420, 70, 0.08), (1240, 90, 0.07), (1560, 50, 0.05)))
    out = F.particles(out, rnd, glows + [(mx, my - 200)])
    out = F.foreground(out, rnd)
    out = F.finish(out)
    img = Image.fromarray((out * 255 + 0.5).astype(np.uint8), "RGB")
    img.save(os.path.join(OUT, out_name + ".png"))
    ImageOps.grayscale(img).save(os.path.join(OUT, out_name + "_grey.png"))
    img.crop((CX - 480, CY - 330, CX + 480, CY + 210)).resize((1920, 1080), Image.NEAREST).save(os.path.join(OUT, out_name + "_x2.png"))
    print("done", round(time.time() - t0, 1))


if __name__ == "__main__":
    build()
