"""Build the P3 check-in 1 deliverables.

Outputs:
  docs/vx1/p3/design_sheet.png         shared designs, large
  docs/vx1/p3/game_scale_strip.png     1x game scale, x2 enlargement, greyscale
  game/assets/vx1/p3/shared/*.png      finished forager asset (2x source): colour, normal, emission
Run:  python tools/art/paintkit/build_sheet.py
"""
from __future__ import annotations

import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageOps

sys.path.insert(0, os.path.dirname(__file__))
from paintkit import Canvas, blur, font, hexc, value_noise  # noqa: E402
import designs as D  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
DOCS = os.path.join(ROOT, "docs", "vx1", "p3")
ASSETS = os.path.join(ROOT, "game", "assets", "vx1", "p3", "shared")
os.makedirs(DOCS, exist_ok=True)
os.makedirs(ASSETS, exist_ok=True)

GAME_PLAYER_PX = 130
FORAGER_UNITS_TALL = 238  # hood tip to sole
GAME_SCALE = GAME_PLAYER_PX / FORAGER_UNITS_TALL  # px per unit on screen at 1x


def backdrop(w, h, seed=3):
    """Dark painted backdrop: mossy blue-green with a soft vignette and paper."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    v = 1 - (((xx / w - 0.5) ** 2) * 1.2 + ((yy / h - 0.45) ** 2) * 1.6)
    n = value_noise(h, w, 90, seed, 4)
    base = np.array([0.075, 0.10, 0.13], np.float32)
    top = np.array([0.13, 0.17, 0.19], np.float32)
    rgb = base + (top - base) * np.clip(v, 0, 1)[..., None] + (n[..., None] - 0.5) * 0.05
    return Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8), "RGB").convert("RGBA")


def label(img, xy, text, size=26, color=(232, 214, 180), bold=False):
    ImageDraw.Draw(img).text(xy, text, font=font(size, bold), fill=color)


def ground_shadow(img, cx, cy, rx, ry, alpha=110):
    sh = Image.new("L", img.size, 0)
    ImageDraw.Draw(sh).ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=alpha)
    sh = Image.fromarray((blur(np.asarray(sh, np.float32), ry * 0.5)).astype(np.uint8))
    black = Image.new("RGBA", img.size, (8, 6, 16, 255))
    img.paste(black, (0, 0), sh)


def place(sheet, canvas, x_center, y_foot, foot_units, shadow=True):
    im = canvas.image()
    fx, fy = foot_units
    x = int(x_center - fx * canvas.s)
    y = int(y_foot - fy * canvas.s)
    if shadow:
        ground_shadow(sheet, x_center, y_foot, 46 * canvas.s, 7 * canvas.s)
    sheet.alpha_composite(im, (x, y))


def downsample(canvas: Canvas, factor=2) -> Image.Image:
    im = canvas.image()
    return im.resize((im.width // factor, im.height // factor), Image.LANCZOS)


def main():
    t0 = time.time()
    W, H = 2560, 1640
    sheet = backdrop(W, H)
    label(sheet, (60, 36), "Night Market Forager  ·  P3 shared design sheet", 46, (244, 226, 190), True)
    label(sheet, (62, 96), "Painted with Paintkit (raster brush engine). One design, to be rendered three ways: "
                           "P3-A 2D · P3-B hybrid · P3-C 3D.", 24, (170, 180, 190))

    # --- forager, front (hero)
    s_hero = 2.5
    f = D.forager_front(s_hero, "neutral")
    place(sheet, f, 330, 800, D.FORAGER_FOOT)
    label(sheet, (120, 820), "The Forager  ·  front ¾", 30, bold=True)
    label(sheet, (120, 858), "Cook's gear tells you who they are: ladle, spice pouches,", 21, (190, 196, 204))
    label(sheet, (120, 884), "apron with berry stains, herb basket, lantern on a forked pole.", 21, (190, 196, 204))

    # --- forager, back
    b = D.forager_back(1.7)
    place(sheet, b, 760, 800, D.FORAGER_FOOT)
    label(sheet, (650, 820), "back ¾ (walking away)", 24, bold=True)
    label(sheet, (650, 852), "basket + hood tip carry the read", 20, (190, 196, 204))

    # --- expressions
    label(sheet, (1000, 150), "Expressions (read at ~130 px)", 28, bold=True)
    hx0, hy0, hx1, hy1 = 50, 6, 178, 138
    for i, ex in enumerate(("neutral", "curious", "startled", "pleased")):
        c = D.forager_front(1.55, ex, seed=11)
        crop = c.image().crop((int(hx0 * c.s), int(hy0 * c.s), int(hx1 * c.s), int(hy1 * c.s)))
        x = 1000 + i * 214
        sheet.alpha_composite(crop, (x, 196))
        label(sheet, (x + 60, 412), ex, 22, (210, 200, 180))

    # --- snoutroot idle / alert
    label(sheet, (1000, 470), "Snoutroot  ·  a skittish forager beast with a crop on its back", 28, bold=True)
    for i, st in enumerate(("idle", "alert")):
        sr = D.snoutroot(2.0, st)
        place(sheet, sr, 1210 + i * 440, 790, D.SNOUT_FOOT)
        label(sheet, (1150 + i * 440, 808), "idle: sniffing, sleepy lids" if st == "idle" else "alert: ears up, roots bristle",
              21, (190, 196, 204))

    # --- glowcaps
    g = D.glowcap_cluster(2.2)
    place(sheet, g, 2280, 470, D.GLOW_FOOT, shadow=False)
    label(sheet, (2110, 490), "Glowcaps", 28, bold=True)
    label(sheet, (2060, 524), "plump, dewy, warm gills: they should", 20, (190, 196, 204))
    label(sheet, (2060, 548), "look like something you'd cook", 20, (190, 196, 204))

    # --- hero tree
    tr = D.hero_tree(0.94)
    trim = tr.image()
    sheet.alpha_composite(trim, (2120, 592))
    label(sheet, (2140, 1005), "Hero tree  ·  gnarled, knot-face", 24, bold=True)

    # --- palette
    label(sheet, (1000, 880), "Palette", 24, bold=True)
    sw = [D.PAL["hood"][0], D.PAL["cloak"][0], D.PAL["scarf"][0], D.PAL["apron"][0], D.PAL["skin"][0],
          D.PAL["basket"][0], D.SR["hide"][0], D.SR["tuber2"][0], D.GC["cap"][0], "#4fe8d8", "#ffb054", "#1a1024"]
    for i, hx in enumerate(sw):
        col = tuple(int(v * 255) for v in hexc(hx))
        ImageDraw.Draw(sheet).rounded_rectangle([1000 + i * 62, 918, 1050 + i * 62, 968], 8, fill=col,
                                                outline=(20, 16, 30), width=2)

    # --- game scale strip (1x, painted at 2x then downsampled)
    strip_w, strip_h = 900, 230
    strip = Image.new("RGBA", (strip_w, strip_h), (0, 0, 0, 0))
    ground = backdrop(strip_w, strip_h, seed=9)
    gnd = np.asarray(ground).astype(np.float32)
    gnd[..., :3] *= np.array([0.75, 0.95, 0.8])
    strip.alpha_composite(Image.fromarray(gnd.astype(np.uint8), "RGBA"))
    gs2 = GAME_SCALE * 2
    items = [
        (D.forager_front(gs2, "neutral"), D.FORAGER_FOOT, 250),
        (D.snoutroot(gs2, "idle"), D.SNOUT_FOOT, 520),
        (D.glowcap_cluster(gs2), D.GLOW_FOOT, 120),
        (D.glowcap_cluster(gs2, seed=33, n=3), D.GLOW_FOOT, 720),
    ]
    for c, foot, x in items:
        im = downsample(c)
        foot_y = 200
        ground_shadow(strip, x, foot_y, 26, 5, alpha=120)
        strip.alpha_composite(im, (int(x - foot[0] * c.s / 2), int(foot_y - foot[1] * c.s / 2)))
    strip.save(os.path.join(DOCS, "game_scale_strip_1x.png"))
    big = strip.resize((strip_w * 2, strip_h * 2), Image.NEAREST)
    grey = ImageOps.grayscale(strip.convert("RGB")).convert("RGBA")

    label(sheet, (60, 1040), f"At game scale: 1× (player {GAME_PLAYER_PX} px tall at 1080p)", 26, bold=True)
    sheet.alpha_composite(strip, (60, 1080))
    label(sheet, (60, 1325), "Greyscale readability preview (1×)", 22, (200, 200, 200))
    sheet.alpha_composite(grey.resize((450, 115), Image.LANCZOS), (60, 1360))
    label(sheet, (990, 1040), "×2 enlarged (nearest neighbour)", 26, bold=True)
    sheet.alpha_composite(big.crop((0, 0, 1500, 460)), (990, 1080))
    sheet.convert("RGB").save(os.path.join(DOCS, "design_sheet.png"), optimize=True)

    # game-scale comparison image on its own (x2 + greyscale)
    out = Image.new("RGBA", (strip_w * 2, strip_h * 3 + 20), (16, 18, 24, 255))
    out.alpha_composite(strip, (0, 0))
    out.alpha_composite(grey, (strip_w, 0))
    out.alpha_composite(big, (0, strip_h + 20))
    out.convert("RGB").save(os.path.join(DOCS, "game_scale_strip.png"))

    # --- finished asset: forager at 2x source with normal + emission maps
    fa = D.forager_front(gs2, "neutral")
    fa.image().save(os.path.join(ASSETS, "forager_front_2x.png"))
    fa.normal_image().save(os.path.join(ASSETS, "forager_front_2x_n.png"))
    fa.emission_image().save(os.path.join(ASSETS, "forager_front_2x_e.png"))
    print(f"done in {time.time() - t0:.1f}s; game scale {GAME_SCALE:.3f} px/unit")


if __name__ == "__main__":
    main()
