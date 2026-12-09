"""FS-3b-1: export the forager's view design keys (standing stills) and the review sheets.

Godot:  game/assets/forest/clearing_01/anim/views/char_forager_<view>.png (+ _n, _e, _g) and views.json
        (foot point, glow pad, lantern glass offset from the foot in 1x px for every one of the 8 directions;
        W / SW / NW are E / SE / NE drawn with scale.x = -1, D-037).
Review: docs/slice/fs3b/fs3b_turnaround.png      all 8 directions, large, on one ground line + lantern line
        docs/slice/fs3b/fs3b_turnaround_1x.png   the same at gameplay size (1x, shown x3 nearest-neighbour)
        docs/slice/fs3b/fs3b_profile_face.png    profile and 3/4 faces beside the front face, large and at 1x

Run:    python tools/art/paintkit/export_forager_views.py
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(__file__))
import designs2 as D2  # noqa: E402
import forager_rig as R  # noqa: E402
import forager_views as FV  # noqa: E402
import forager_walk as W  # noqa: E402
from export_forager_anim import GLOW_PAD, K, glow, maps, nrm_img, u8  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(ROOT, "game", "assets", "forest", "clearing_01", "anim", "views")
DOCS = os.path.join(ROOT, "docs", "slice", "fs3b")
SCALE = W.PX_PER_UNIT * 2
FOOT = D2.FORAGER_FOOT
VIEWS = ["s", "se", "e", "ne", "n"]
ORDER = [("s", "s", 1), ("se", "se", 1), ("e", "e", 1), ("ne", "ne", 1), ("n", "n", 1),
         ("nw", "ne", -1), ("w", "e", -1), ("sw", "se", -1)]      # direction, painted view, mirror
BG = (34, 38, 50, 255)


def paint(view, scale):
    if view == "s":
        return R.forager_posed(R.REST, scale)
    return FV.paint_view(view, scale)


def lantern_units(view):
    return FV.LANTERN[view]


def export_godot():
    os.makedirs(OUT, exist_ok=True)
    meta = {"foot": None, "glow_pad": GLOW_PAD, "glow_scale": 2, "px_per_unit": W.PX_PER_UNIT, "views": {}, "directions": {}}
    for v in VIEWS:
        t0 = time.time()
        c = paint(v, SCALE)
        rgb, a, e, n = maps(c)
        key = "char_forager_" + v
        Image.fromarray(np.dstack([u8(rgb), u8(a)]), "RGBA").save(os.path.join(OUT, key + ".png"))
        Image.fromarray(nrm_img(n, a), "RGBA").save(os.path.join(OUT, key + "_n.png"))
        Image.fromarray(u8(e), "RGB").save(os.path.join(OUT, key + "_e.png"))
        glow(e).save(os.path.join(OUT, key + "_g.png"))
        lx, ly = lantern_units(v)
        meta["foot"] = [round(FOOT[0] * W.PX_PER_UNIT, 2), round(FOOT[1] * W.PX_PER_UNIT, 2)]
        meta["views"][v] = {"key": key, "size": [int(a.shape[1]), int(a.shape[0])],
                            "lantern": [round((lx - FOOT[0]) * W.PX_PER_UNIT, 2), round((ly - FOOT[1]) * W.PX_PER_UNIT, 2)],
                            "paint_seconds": round(time.time() - t0, 1)}
        print("%s: %dx%d, %.1f s" % (v, a.shape[1], a.shape[0], time.time() - t0))
    for d, v, m in ORDER:
        lx, ly = meta["views"][v]["lantern"]
        meta["directions"][d] = {"view": v, "mirror": m < 0, "lantern": [round(lx * m, 2), ly]}
    json.dump(meta, open(os.path.join(OUT, "views.json"), "w"), indent=1)
    return meta


def _strip(ims, gap, label_h, labels, scale_px):
    """ims: list of RGBA PIL images, all the same canvas size, foot at the same point."""
    w, h = ims[0].size
    sheet = Image.new("RGBA", (len(ims) * (w + gap) + gap, h + label_h + gap), BG)
    dr = ImageDraw.Draw(sheet)
    fy = FOOT[1] * scale_px
    for i, im in enumerate(ims):
        x = gap + i * (w + gap)
        sheet.alpha_composite(im, (x, 0))
        dr.text((x + w // 2 - 8, h + 4), labels[i], fill=(220, 220, 230, 255))
    dr.line([(0, fy), (sheet.width, fy)], fill=(120, 200, 140, 160), width=1)            # ground line
    return sheet


def sheets():
    os.makedirs(DOCS, exist_ok=True)
    big = 2.2
    painted = {v: paint(v, big).image() for v in VIEWS}
    ims = [painted[v] if m > 0 else painted[v].transpose(Image.FLIP_LEFT_RIGHT) for d, v, m in ORDER]
    s = _strip(ims, 12, 22, [d.upper() for d, _, _ in ORDER], big)
    dr = ImageDraw.Draw(s)
    for i, (d, v, m) in enumerate(ORDER):      # lantern glass marker per direction (what the light follows)
        lx, ly = FV.LANTERN[v]
        w = ims[0].width
        x = 12 + i * (w + 12) + (lx if m > 0 else D2.FORAGER_SIZE[0] - lx) * big
        dr.ellipse([x - 4, ly * big - 4, x + 4, ly * big + 4], outline=(255, 210, 120, 255), width=1)
    s.save(os.path.join(DOCS, "fs3b_turnaround.png"))
    # 1x: painted at 2x the gameplay scale, downsampled (same path as the game textures), shown x3
    one = {}
    for v in VIEWS:
        c = paint(v, SCALE)
        rgb, a, _, _ = maps(c)
        one[v] = Image.fromarray(np.dstack([u8(rgb), u8(a)]), "RGBA")
    ims1 = [one[v] if m > 0 else one[v].transpose(Image.FLIP_LEFT_RIGHT) for d, v, m in ORDER]
    s1 = _strip(ims1, 6, 12, [d.upper() for d, _, _ in ORDER], W.PX_PER_UNIT)
    s1 = s1.resize((s1.width * 3, s1.height * 3), Image.NEAREST)
    s1.save(os.path.join(DOCS, "fs3b_turnaround_1x.png"))
    # faces: crop the heads of S, SE, E at large size and at 1x
    hb = (40, 20, 200, 140)
    row = [painted[v].crop(tuple(int(q * big) for q in hb)) for v in ("s", "se", "e")]
    row1 = [one[v].crop(tuple(int(q * W.PX_PER_UNIT) for q in hb)) for v in ("s", "se", "e")]
    row1 = [r.resize((r.width * 4, r.height * 4), Image.NEAREST) for r in row1]
    fw = max(r.width for r in row) + max(r.width for r in row1) + 36
    fh = sum(max(a.height, b.height) + 12 for a, b in zip(row, row1)) + 12
    f = Image.new("RGBA", (fw, fh), BG)
    y = 12
    for a, b in zip(row, row1):
        f.alpha_composite(a, (12, y))
        f.alpha_composite(b, (24 + a.width, y))
        y += max(a.height, b.height) + 12
    f.save(os.path.join(DOCS, "fs3b_profile_face.png"))


if __name__ == "__main__":
    m = export_godot()
    print(json.dumps(m["directions"], indent=0))
    sheets()
    print("sheets written")
