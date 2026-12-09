"""Sketch-first workflow (docs/art/DRAWING_TECHNIQUE_STUDY.md): value thumbnails (notan) and construction drawings, made BEFORE
any render so the owner sees the intent.  python tools/art/paintkit/sketches.py  ->  docs/run/r1/sketches/"""
from __future__ import annotations

import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from paintkit import catmull, ellipse_pts, tube_pts

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "..", "docs", "run", "r1", "sketches")
PAPER = (214, 208, 196)
GRAPH = (54, 50, 48)
RED = (178, 60, 48)
BLUE = (70, 96, 150)
V3 = {"d": (34, 32, 40), "m": (112, 108, 114), "l": (226, 222, 214)}      # notan: dark, mid, light


def font(n):
    for f in ("C:/Windows/Fonts/segoepr.ttf", "C:/Windows/Fonts/segoeui.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, n)
    return ImageFont.load_default()


def paper(w, h, seed=1):
    rnd = np.random.default_rng(seed)
    n = rnd.normal(0, 4, (h // 4 + 1, w // 4 + 1))
    n = np.asarray(Image.fromarray(n.astype(np.float32)).resize((w, h), Image.BILINEAR))
    arr = np.clip(np.array(PAPER, np.float32)[None, None] + n[..., None], 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGB")


def pencil(d, pts, w=2, col=GRAPH, passes=2, jit=1.6, seed=0, closed=False):
    """A hand line: the path drawn 2-3 times with small drift, like a pencil going over a stroke."""
    rnd = random.Random(seed)
    cc = catmull(pts, closed=closed, samples=8) if len(pts) > 2 else pts
    for p in range(passes):
        ox, oy = (rnd.random() - 0.5) * jit, (rnd.random() - 0.5) * jit
        q = [(x + ox + math.sin(i * 0.7 + p) * jit * 0.4, y + oy + math.cos(i * 0.5 + p) * jit * 0.4) for i, (x, y) in enumerate(cc)]
        d.line(q, fill=col, width=max(1, int(w - p * 0.5)), joint="curve")


def blob(d, pts, col):
    d.polygon([(float(x), float(y)) for x, y in pts], fill=col)


def tube(d, path, widths, col):
    blob(d, tube_pts(path, widths), col)


def hatch(img, mask_poly, ang=0.8, gap=7, col=GRAPH, w=1, seed=0):
    """Shadow-family hatching inside a polygon (a sketch convention for 'this side is in shadow')."""
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).polygon([(float(x), float(y)) for x, y in mask_poly], fill=255)
    lay = Image.new("RGB", img.size, col)
    lines = Image.new("L", img.size, 0)
    dl = ImageDraw.Draw(lines)
    W, H = img.size
    rnd = random.Random(seed)
    for k in range(-H, W + H, gap):
        x0 = k + rnd.random() * 2
        dl.line([(x0, 0), (x0 + H * math.tan(ang), H)], fill=150, width=w)
    from PIL import ImageChops
    img.paste(lay, (0, 0), ImageChops.multiply(m, lines))


# ---------------------------------------------------------------- Moonroot Deep: value thumbnails (notan, 3 values)
def notan_from_render(path, size):
    im = ImageOps.grayscale(Image.open(path)).resize(size, Image.LANCZOS).filter(ImageFilter.GaussianBlur(2))
    a = np.asarray(im, np.float32)
    lo, hi = np.percentile(a, 55), np.percentile(a, 93)
    out = np.where(a < lo, 0, np.where(a < hi, 1, 2))
    pal = np.array([V3["d"], V3["m"], V3["l"]], np.uint8)
    return Image.fromarray(pal[out], "RGB")


def thumb_arch_gate(w, h):
    """B: the arch is the gate. One huge light shape (moonpool + mist through the arch) framed by the arch's dark legs;
    dark root masses sweep from the bottom-left foreground toward it; the path is a light thread leading in."""
    im = Image.new("RGB", (w, h), V3["m"])
    d = ImageDraw.Draw(im)
    blob(d, [(0, 0), (w, 0), (w, h * 0.30), (0, h * 0.38)], V3["d"])                                     # far dark wall
    blob(d, ellipse_pts(w * 0.67, h * 0.46, w * 0.13, h * 0.20), V3["l"])                                 # glow through the arch
    blob(d, ellipse_pts(w * 0.66, h * 0.62, w * 0.17, h * 0.07), V3["l"])                                 # moonpool
    tube(d, [(w * 0.44, h * 0.82), (w * 0.43, h * 0.40), (w * 0.52, h * 0.12), (w * 0.66, h * 0.06)], [44, 34, 26, 22], V3["d"])
    tube(d, [(w * 0.90, h * 0.80), (w * 0.92, h * 0.40), (w * 0.82, h * 0.12), (w * 0.66, h * 0.06)], [44, 34, 26, 22], V3["d"])
    tube(d, [(-20, h * 0.98), (w * 0.14, h * 0.80), (w * 0.30, h * 0.74), (w * 0.44, h * 0.80)], [90, 60, 40, 30], V3["d"])   # fg root sweep
    tube(d, [(w * 0.20, h * 1.05), (w * 0.38, h * 0.92), (w * 0.56, h * 0.86)], [70, 40, 18], V3["d"])
    blob(d, [(0, h * 0.5), (w * 0.12, h * 0.42), (w * 0.10, h), (0, h)], V3["d"])                         # left frame
    d.line(catmull([(w * 0.18, h), (w * 0.34, h * 0.84), (w * 0.48, h * 0.70), (w * 0.62, h * 0.62)], False, 8), fill=V3["l"], width=7)
    d.ellipse([w * 0.30 - 22, h * 0.70 - 12, w * 0.30 + 22, h * 0.70 + 12], fill=V3["l"])                 # lantern pool
    return im


def thumb_root_hall(w, h):
    """C: a hall under the roots. The top third is a dark ceiling of roots; ONE shaft of moonlight falls through a gap
    into the moonpool (the brightest shape); the floor is calm mid value; dark corners frame the bottom."""
    im = Image.new("RGB", (w, h), V3["m"])
    d = ImageDraw.Draw(im)
    blob(d, [(0, 0), (w, 0), (w, h * 0.36), (w * 0.7, h * 0.28), (w * 0.45, h * 0.40), (w * 0.2, h * 0.30), (0, h * 0.40)], V3["d"])
    for x0, x1, wd in ((0.08, 0.18, 26), (0.30, 0.26, 18), (0.84, 0.92, 30)):                             # root columns
        tube(d, [(w * x0, h * 0.30), (w * (x0 + x1) / 2, h * 0.6), (w * x1, h * 0.86)], [wd, wd * 0.8, wd * 1.4], V3["d"])
    blob(d, [(w * 0.56, h * 0.0), (w * 0.64, h * 0.0), (w * 0.74, h * 0.62), (w * 0.52, h * 0.62)], V3["l"])   # moon shaft
    blob(d, ellipse_pts(w * 0.63, h * 0.64, w * 0.15, h * 0.065), V3["l"])
    blob(d, [(0, h), (0, h * 0.78), (w * 0.16, h * 0.92), (w * 0.22, h)], V3["d"])
    blob(d, [(w, h), (w, h * 0.74), (w * 0.82, h * 0.94), (w * 0.76, h)], V3["d"])
    d.ellipse([w * 0.34 - 24, h * 0.74 - 12, w * 0.34 + 24, h * 0.74 + 12], fill=V3["l"])
    return im


def thumb_two_lights(w, h):
    """D: two lights in tension. Mostly dark; the warm lantern pool (centre-left) and, in the dark beyond it, the Gloamjaw's
    cold false lantern by the den. The arch is a DARK silhouette against glowing mist (inverted: dark on light)."""
    im = Image.new("RGB", (w, h), V3["d"])
    d = ImageDraw.Draw(im)
    blob(d, ellipse_pts(w * 0.72, h * 0.30, w * 0.26, h * 0.22), V3["m"])                                 # mist glow behind
    blob(d, ellipse_pts(w * 0.72, h * 0.30, w * 0.13, h * 0.12), V3["l"])
    tube(d, [(w * 0.56, h * 0.66), (w * 0.57, h * 0.30), (w * 0.64, h * 0.10), (w * 0.74, h * 0.07)], [30, 24, 18, 16], V3["d"])
    tube(d, [(w * 0.90, h * 0.66), (w * 0.90, h * 0.30), (w * 0.84, h * 0.10), (w * 0.74, h * 0.07)], [30, 24, 18, 16], V3["d"])
    blob(d, ellipse_pts(w * 0.38, h * 0.70, w * 0.20, h * 0.13), V3["m"])                                 # lantern pool falloff
    blob(d, ellipse_pts(w * 0.38, h * 0.70, w * 0.09, h * 0.06), V3["l"])
    d.ellipse([w * 0.18 - 4, h * 0.36 - 4, w * 0.18 + 4, h * 0.36 + 4], fill=V3["l"])                    # the lure
    blob(d, ellipse_pts(w * 0.18, h * 0.36, w * 0.05, h * 0.03), (60, 58, 66))
    d.ellipse([w * 0.18 - 3, h * 0.36 - 3, w * 0.18 + 3, h * 0.36 + 3], fill=V3["l"])
    return im


def deep_thumbs():
    W, H = 640, 360
    sheet = paper(2 * W + 60, 2 * H + 260, seed=3)
    d = ImageDraw.Draw(sheet)
    f, fs = font(26), font(17)
    d.text((20, 12), "Moonroot Deep: value thumbnails (3 values: dark, mid, light). Pick one before any render.", fill=GRAPH, font=f)
    panels = [
        ("A. Design 5 as built, reduced to 3 values", "Diagnosis: scattered small lights, no big shapes. The eye has nowhere to rest.",
         notan_from_render(os.path.join(OUT, "..", "versions", "deep_d5.png"), (W, H))),
        ("B. The arch as a gate", "One big light (pool + mist) framed by the arch; dark roots sweep from the foreground and lead in.",
         thumb_arch_gate(W, H)),
        ("C. Hall under the roots", "Dark root ceiling; a single moonbeam into the pool. Calm floor, framed corners.",
         thumb_root_hall(W, H)),
        ("D. Two lights", "Mostly dark: warm lantern vs the Gloamjaw's cold false lantern; arch dark against glowing mist.",
         thumb_two_lights(W, H)),
    ]
    for i, (t, note, im) in enumerate(panels):
        x, y = 20 + (i % 2) * (W + 20), 60 + (i // 2) * (H + 100)
        sheet.paste(im, (x, y))
        d.rectangle([x - 1, y - 1, x + W, y + H], outline=GRAPH, width=2)
        d.text((x, y + H + 6), t, fill=GRAPH, font=f.font_variant(size=19))
        import textwrap
        for j, line in enumerate(textwrap.wrap(note, 70)):
            d.text((x, y + H + 32 + j * 20), line, fill=(84, 78, 74), font=fs)
    sheet.save(os.path.join(OUT, "deep_value_thumbnails.png"))


# ---------------------------------------------------------------- Gloamjaw: silhouette exploration + construction
def gj_silhouette(d, ox, oy, k, tail="over", neck=0.0, fore=1.0, legs=1.0, ear=1.0, mane=False, seed=0):
    """A quick silhouette, built from the same masses as the construction drawing. k = scale."""
    S = lambda x, y: (ox + x * k, oy + y * k)
    c = V3["d"]
    withers, hip = S(60, -44 - fore * 6), S(140, -44)
    blob(d, ellipse_pts(*S(64, -36), 34 * k * fore, 22 * k * fore, rot=-0.15), c)          # chest / shoulders
    blob(d, ellipse_pts(*S(104, -34), 36 * k, 16 * k), c)                                  # waist
    blob(d, ellipse_pts(*S(140, -38), 26 * k, 20 * k), c)                                  # haunch
    hx, hy = S(18 - neck * 10, -40 - neck * 26)
    tube(d, [S(52, -40), ((S(52, -40)[0] + hx) / 2, (S(52, -40)[1] + hy) / 2), (hx, hy)], [30 * k, 24 * k, 20 * k], c)
    blob(d, ellipse_pts(hx, hy, 18 * k, 14 * k), c)
    tube(d, [(hx - 4 * k, hy + 2 * k), (hx - 26 * k, hy + 8 * k)], [16 * k, 8 * k], c)       # muzzle
    for ex in (2, 9):
        tube(d, [(hx + ex * k, hy - 8 * k), (hx + (ex + 2) * k, hy - 30 * k * ear)], [11 * k, 1 * k], c)
    for (x0, y0), sx in ((withers, -1), (hip, 1)):                                            # legs
        for dx in (0, 10):
            tube(d, [(x0 + dx * k, y0 + 10 * k), (x0 + (dx - 10 * sx) * k, y0 + 30 * k * legs),
                     (x0 + (dx - 4) * k, y0 + 44 * k * legs)], [14 * k, 8 * k, 6 * k], c)
    if tail == "over":
        tp = [S(160, -40), S(184, -70), S(176, -110), S(130, -128), S(96, -116)]
    elif tail == "low":
        tp = [S(160, -40), S(200, -30), S(240, -34), S(268, -50), S(284, -40)]
    elif tail == "coil":
        tp = [S(160, -40), S(196, -50), S(206, -80), S(186, -96), S(168, -84)]
    else:   # "forward": held far over the head like a fishing rod
        tp = [S(160, -40), S(180, -96), S(130, -150), S(40, -150), S(-10, -116)]
    tube(d, tp, [22 * k, 16 * k, 11 * k, 6 * k, 3 * k], c)
    lx, ly = tp[-1]
    d.ellipse([lx - 6 * k, ly - 2 * k, lx + 6 * k, ly + 12 * k], fill=(240, 236, 226))         # the lure reads in silhouette (light)
    if mane:
        rnd = random.Random(seed)
        for _ in range(26):
            x = withers[0] + rnd.random() * 70 * k
            pencil(d, [(x, withers[1] + 4 * k), (x + 4 * k, withers[1] - 14 * k - rnd.random() * 14 * k),
                       (x + 10 * k, withers[1] - 26 * k - rnd.random() * 10 * k)], w=max(1, int(3 * k)), col=c, passes=1)


def gj_construction(img, ox, oy, k):
    """Construction drawing: gesture line (red), skeleton (graphite), masses (blue), light families (hatched shadow side)."""
    d = ImageDraw.Draw(img)
    S = lambda x, y: (ox + x * k, oy + y * k)
    # masses (blue): skull, ribcage, pelvis, shoulder blade, thigh, neck tube, tail
    for (x, y, rx, ry, rot) in ((18, -40, 18, 14, 0), (64, -36, 34, 22, -0.15), (140, -38, 26, 20, 0), (58, -48, 12, 18, 0.4),
                                (138, -30, 14, 20, -0.4)):
        pencil(d, ellipse_pts(*S(x, y), rx * k, ry * k, rot=rot, n=40), w=2, col=BLUE, passes=1, closed=True, seed=x)
    pencil(d, tube_pts([S(40, -40), S(28, -42), S(18, -40)], [26 * k, 22 * k, 20 * k]), w=1, col=BLUE, passes=1, closed=True)
    # shadow family hatched (moon from top-right: underside and left/back planes in shadow)
    hatch(img, ellipse_pts(*S(64, -26), 30 * k, 12 * k, rot=-0.15), gap=6, col=(90, 86, 84))
    hatch(img, ellipse_pts(*S(140, -28), 22 * k, 10 * k), gap=6, col=(90, 86, 84))
    hatch(img, ellipse_pts(*S(14, -34), 12 * k, 7 * k), gap=5, col=(90, 86, 84))
    # skeleton (graphite): spine, skull, jaw line running far back, ribs, pelvis, limbs with joints
    spine = [S(26, -46), S(50, -54), S(70, -50), S(100, -44), S(130, -48), S(156, -44), S(180, -96), S(130, -150), S(40, -150), S(-10, -116)]
    pencil(d, spine, w=3, passes=2, seed=4)
    pencil(d, [S(-8, -34), S(10, -30), S(30, -32)], w=2, passes=2, seed=5)                    # the long gape
    for r in range(6):
        x = 50 + r * 7
        pencil(d, [S(x, -50), S(x + 4, -36), S(x - 2, -18)], w=1, passes=1, seed=10 + r)
    joints = {"fore": [S(52, -42), S(60, -16), S(48, 0), S(40, 6)], "hind": [S(140, -40), S(124, -16), S(148, 0), S(140, 6)]}
    for name, pts in joints.items():
        pencil(d, pts, w=2, passes=2, seed=len(name))
        for (x, y) in pts:
            d.ellipse([x - 3, y - 3, x + 3, y + 3], outline=GRAPH, width=2)
    lx, ly = S(-10, -116)                                       # the lure: hangs on a filament, in front of and above the face
    pencil(d, [(lx, ly), (lx - 2, ly + 30 * k)], w=1, passes=1)
    d.ellipse([lx - 9, ly + 30 * k, lx + 9, ly + 30 * k + 24], outline=GRAPH, width=2, fill=(240, 236, 226))
    hx, hy = S(18, -40)                                         # small deep-set eye with shine (no sclera)
    d.ellipse([hx - 16, hy - 8, hx - 6, hy - 1], fill=GRAPH)
    # gesture line (red): one S-curve through the whole animal -- low head, raised shoulder blades, dipping back, tail arc forward
    pencil(d, [S(-30, -30), S(10, -44), S(58, -64), S(100, -46), S(150, -52), S(188, -100), S(136, -160), S(40, -160), S(-14, -124)],
           w=3, col=RED, passes=1, seed=9)
    f = font(15)
    notes = [(S(-40, -76), "low head: stalking", RED), (S(50, -96), "shoulder blades ride high", RED),
             (S(150, -176), "lure tail: a fishing-rod arc; the lure hangs before the face", RED), (S(-36, -10), "gape runs back under the eye", GRAPH),
             (S(66, 22), "fingers splay; long, root-like", GRAPH), (S(86, -8), "shadow family: hatched", (90, 86, 84))]
    for (x, y), t, col in notes:
        d.text((x, y), t, fill=col, font=f)


def gloamjaw_sketches():
    W, H = 1500, 1320
    sheet = paper(W, H, seed=7)
    d = ImageDraw.Draw(sheet)
    f = font(26)
    d.text((20, 12), "Gloamjaw: silhouette exploration, then the construction of the chosen direction.", fill=GRAPH, font=f)
    variants = [("1 lure over back (design 5)", dict(tail="over")), ("2 lure held forward, rod", dict(tail="forward")),
                ("3 heavy forequarters", dict(tail="over", fore=1.35)), ("4 long neck, periscope", dict(tail="low", neck=1.0)),
                ("5 tail coiled at rest", dict(tail="coil")), ("6 long legs, gaunt", dict(tail="over", legs=1.35, fore=0.85)),
                ("7 smoke mane", dict(tail="over", mane=True)), ("8 big ears, low tail", dict(tail="low", ear=1.5))]
    for i, (t, kw) in enumerate(variants):
        x, y = 60 + (i % 4) * 360, 240 + (i // 4) * 260
        gj_silhouette(d, x + 30, y, 0.9, seed=i, **kw)
        d.text((x, y + 40), t, fill=GRAPH, font=f.font_variant(size=17))
    d.text((20, 560), "Chosen: 2 + 3 (rod lure held forward over the head, heavier shoulders). Reasons: the lure hangs IN FRONT of the face, "
           "so the false lantern is what you see first;", fill=RED, font=f.font_variant(size=17))
    d.text((20, 584), "heavier forequarters read 'grasping ambusher', not 'rat'.  Construction below: gesture (red), skeleton (graphite), "
           "masses (blue), shadow family (hatched).", fill=RED, font=f.font_variant(size=17))
    gj_construction(sheet, 600, 1200, 2.5)
    sheet.save(os.path.join(OUT, "gloamjaw_sketches.png"))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    deep_thumbs()
    gloamjaw_sketches()
    print("sketches done")
