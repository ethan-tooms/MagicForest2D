"""VX-1R Check-in A sheets: refined A/B designs, expressions, material swatches, game-scale strips.

Outputs (docs/vx1/r/):
  refined_sheet.png       A/B forager, snoutroot, glowcaps + expressions
  materials.png           Paintkit v2 material library swatches
  game_scale_AB.png       1x gameplay scale A vs B, greyscale, x2
Run:  python tools/art/paintkit/build_sheet2.py
"""
from __future__ import annotations

import os
import sys
import time

import numpy as np
from PIL import Image, ImageOps

sys.path.insert(0, os.path.dirname(__file__))
import designs2 as D  # noqa: E402
from build_sheet import backdrop, ground_shadow, label  # noqa: E402
from paintkit2 import MATERIALS, Canvas, ellipse_pts, rough  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(ROOT, "docs", "vx1", "r")
os.makedirs(OUT, exist_ok=True)
GAME_SCALE = 130 / 242.0   # forager v2 is ~242 units tall (hood tip to sole)


def place(sheet, c, xc, yf, foot, shadow=True):
    if shadow:
        ground_shadow(sheet, xc, yf, 44 * c.s, 7 * c.s)
    sheet.alpha_composite(c.image(), (int(xc - foot[0] * c.s), int(yf - foot[1] * c.s)))


def refined_sheet():
    W, H = 2560, 1700
    sh = backdrop(W, H)
    label(sh, (60, 32), "VX-1R  ·  Check-in A  ·  refined designs (A = gentle push, B = bolder push)", 42, (244, 226, 190), True)
    label(sh, (62, 88), "Painted with Paintkit v2: real brush strokes, materials, warm-light / cool-shadow, lost-and-found edges.",
          23, (170, 180, 190))
    for i, var in enumerate("AB"):
        f = D.forager_front(var, 2.4)
        place(sh, f, 300 + i * 560, 760, D.FORAGER_FOOT)
        label(sh, (170 + i * 560, 780), f"Forager  {var}", 34, bold=True)
    label(sh, (60, 830), "A: thinner legs, mismatched stockings, patched boots, gap-toothed grin, asymmetric hood, broken basket weave.",
          20, (190, 196, 204))
    label(sh, (60, 856), "B: all of A pushed further: longer legs, smaller face deeper in the hood, lopsided sleepy eye, pointy nose,",
          20, (190, 196, 204))
    label(sh, (60, 882), "    drooping hood tip, huge boots and mittens, fish tail in the basket, a moth at the lantern.", 20, (190, 196, 204))
    # expressions, both variants
    label(sh, (1180, 140), "Expressions", 30, bold=True)
    for r, var in enumerate("AB"):
        v = D.V[var]
        hx, hy, hrx, hry = v["head"]
        for i, ex in enumerate(("neutral", "curious", "startled", "pleased")):
            c = D.forager_front(var, 1.45, ex)
            crop = c.image().crop((int((hx - 66) * c.s), int((hy - hry - 34) * c.s), int((hx + 66) * c.s), int((hy + hry + 26) * c.s)))
            x, y = 1180 + i * 205, 190 + r * 230
            sh.alpha_composite(crop, (x, y))
            if r == 1:
                label(sh, (x + 60, y + 196), ex, 20, (210, 200, 180))
        label(sh, (1140, 260 + r * 230), var, 34, bold=True)
    # snoutroot
    label(sh, (1180, 660), "Snoutroot", 30, bold=True)
    for i, (var, st) in enumerate((("A", "idle"), ("B", "idle"), ("B", "alert"))):
        s = D.snoutroot(var, 1.75, st)
        place(sh, s, 1290 + i * 390, 1010, D.SNOUT_FOOT)
        label(sh, (1200 + i * 390, 1030), f"{var} · {st}", 22, (210, 200, 180))
    # glowcaps
    for i, var in enumerate("AB"):
        g = D.glowcaps(var, 1.6)
        place(sh, g, 260 + i * 330, 1250, D.GLOW_FOOT, shadow=False)
        label(sh, (200 + i * 330, 1262), f"Glowcaps {var}", 22, (210, 200, 180))
    g = D.glowcaps("B", 1.6, picked=1, n=4)
    place(sh, g, 920, 1250, D.GLOW_FOOT, shadow=False)
    label(sh, (840, 1262), "after picking", 22, (210, 200, 180))
    label(sh, (60, 1310), "Glowcaps: lopsided caps, one bitten, glow dripping from the gills, twisted stems on a mossy foot.",
          20, (190, 196, 204))
    sh.convert("RGB").save(os.path.join(OUT, "refined_sheet.png"), optimize=True)


def materials_sheet():
    mats = [m for m in MATERIALS]
    cols = {"cloth": ("#2f566b", "#152036", "#5a96a0"), "wool": ("#e2702c", "#862a2c", "#ffb866"),
            "leather": ("#5e3a2a", "#261420", "#9a6a46"), "wood": ("#a4703c", "#40242a", "#dca066"),
            "bark": ("#4e3a4a", "#1c1226", "#86707a"), "skin": ("#f2c6a0", "#9a6070", "#fff0da"),
            "hide": ("#866052", "#2e1c34", "#d6a882"), "flesh": ("#2f5aa8", "#131848", "#7cb4f0"),
            "moss": ("#3e6a3e", "#16282a", "#7aa85a"), "stone": ("#6a6a7a", "#22222e", "#a8aab8"),
            "metal": ("#c8953e", "#5a3224", "#ffe08a"), "leaf": ("#6f9a44", "#24402e", "#b6d86a"),
            "hair": ("#7a3426", "#3a1420", "#b8603a"), "straw": ("#b9844a", "#4e2c2a", "#ecc07a"),
            "glass": ("#ffcf70", "#e2843a", "#fff6d0"), "foliage": ("#2c4a5c", "#0e1828", "#5a8aa0")}
    n = len(mats)
    per = 8
    rows = (n + per - 1) // per
    cw, ch = 300, 330
    sheet = backdrop(cw * per + 80, ch * rows + 140)
    label(sheet, (40, 26), "Paintkit v2 material library (same light, each material's own strokes / texture / response)", 30,
          (244, 226, 190), True)
    for i, m in enumerate(mats):
        c = Canvas(110, 110, 2.4, seed=i + 3)
        blob = c.mask(rough(ellipse_pts(55, 55, 44, 40, seed=i), 1.4, i, freq=3))
        b, s_, l = cols[m]
        c.paint2(blob, m, base=b, shadow=s_, light=l, thickness=30, seed=i + 10)
        c.silhouette(1.2)
        c.finish(0.05, 0.06)
        x = 40 + (i % per) * cw
        y = 90 + (i // per) * ch
        sheet.alpha_composite(c.image(), (x + 18, y))
        label(sheet, (x + 110, y + 272), m, 24, (220, 210, 190), True)
    sheet.convert("RGB").save(os.path.join(OUT, "materials.png"), optimize=True)


def game_scale():
    gs2 = GAME_SCALE * 2
    strip_w, strip_h = 960, 250

    def strip(var):
        s = Image.new("RGBA", (strip_w, strip_h))
        g = np.asarray(backdrop(strip_w, strip_h, seed=9)).astype(np.float32)
        g[..., :3] *= np.array([0.75, 0.95, 0.8])
        s.alpha_composite(Image.fromarray(g.astype(np.uint8), "RGBA"))
        items = [(D.forager_front(var, gs2), D.FORAGER_FOOT, 260), (D.snoutroot(var, gs2 * 0.95, "idle"), D.SNOUT_FOOT, 560),
                 (D.glowcaps(var, gs2 * 0.9), D.GLOW_FOOT, 120), (D.glowcaps(var, gs2 * 0.9, seed=33, n=3), D.GLOW_FOOT, 800)]
        for c, foot, x in items:
            im = c.image()
            im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
            ground_shadow(s, x, 218, 26, 5, alpha=120)
            s.alpha_composite(im, (int(x - foot[0] * c.s / 2), int(218 - foot[1] * c.s / 2)))
        return s

    sa, sb = strip("A"), strip("B")
    out = Image.new("RGBA", (strip_w * 2 + 20, strip_h * 4 + 60), (16, 18, 24, 255))
    out.alpha_composite(sa, (0, 0))
    out.alpha_composite(sb, (strip_w + 20, 0))
    out.alpha_composite(ImageOps.grayscale(sa.convert("RGB")).convert("RGBA"), (0, strip_h + 20))
    out.alpha_composite(ImageOps.grayscale(sb.convert("RGB")).convert("RGBA"), (strip_w + 20, strip_h + 20))
    big = sb.resize((strip_w * 2, strip_h * 2), Image.NEAREST)
    out.alpha_composite(big.crop((0, 0, strip_w * 2 + 20, strip_h * 2)), (0, strip_h * 2 + 50))
    label(out, (10, 6), "A  ·  1x gameplay scale", 20, bold=True)
    label(out, (strip_w + 30, 6), "B  ·  1x gameplay scale", 20, bold=True)
    label(out, (10, strip_h + 26), "A greyscale", 18)
    label(out, (strip_w + 30, strip_h + 26), "B greyscale", 18)
    label(out, (10, strip_h * 2 + 56), "B  ·  x2 nearest neighbour", 20, bold=True)
    out.convert("RGB").save(os.path.join(OUT, "game_scale_AB.png"))


if __name__ == "__main__":
    t = time.time()
    refined_sheet()
    print("sheet", round(time.time() - t, 1))
    materials_sheet()
    print("materials", round(time.time() - t, 1))
    game_scale()
    print("game scale", round(time.time() - t, 1))
