"""Check-in G before/after sheets for the forest refinement (D-029).

Needs docs/vx1/r/forest_still.png (before, check-in A) and forest_still_g.png (after, forest_still2.py).
Outputs (docs/vx1/r/):  checkin_g_before_after.png  (colour + greyscale, side by side)
                        checkin_g_details.png       (forager, snoutroot, shrine, mushroom-tree crops, x2)
and prints value statistics outside the lantern pool for the notes.
Run:  python tools/art/paintkit/build_checkin_g.py
"""
import os
import sys

import numpy as np
from PIL import Image, ImageOps

sys.path.insert(0, os.path.dirname(__file__))
from build_sheet import label  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
R = os.path.join(ROOT, "docs", "vx1", "r")
before = Image.open(os.path.join(R, "forest_still.png")).convert("RGB")
after = Image.open(os.path.join(R, "forest_still_g.png")).convert("RGB")

# --- side by side, half size
w, h = 960, 540
out = Image.new("RGB", (w * 2 + 30, (h + 40) * 2 + 20), (16, 18, 24))
for col, (name, im) in enumerate((("BEFORE (check-in A)", before), ("AFTER (refinement 2)", after))):
    x = col * (w + 30)
    label(out, (x + 8, 6), name, 22, bold=True)
    out.paste(im.resize((w, h), Image.LANCZOS), (x, 36))
    label(out, (x + 8, h + 46), name + "  ·  greyscale", 22, bold=True)
    out.paste(ImageOps.grayscale(im).convert("RGB").resize((w, h), Image.LANCZOS), (x, h + 76))
out.save(os.path.join(R, "checkin_g_before_after.png"))

# --- detail crops at x2 (before | after)
crops = [("forager", (860, 440, 1060, 620)), ("snoutroot", (1030, 650, 1230, 790)),
         ("shrine stone (new landmark)", (480, 250, 700, 480)), ("mushroom-tree (new landmark)", (1360, 60, 1620, 540)),
         ("left mid-ground, outside the lantern", (60, 300, 460, 560))]
tiles = []
for name, box in crops:
    bw, bh = box[2] - box[0], box[3] - box[1]
    k = 2 if bh <= 300 else 1
    t = Image.new("RGB", (bw * k * 2 + 20, bh * k + 34), (16, 18, 24))
    label(t, (6, 4), name + ("  (before | after, x2)" if k == 2 else "  (before | after)"), 18, bold=True)
    t.paste(before.crop(box).resize((bw * k, bh * k), Image.NEAREST), (0, 34))
    t.paste(after.crop(box).resize((bw * k, bh * k), Image.NEAREST), (bw * k + 20, 34))
    tiles.append(t)
W = max(t.width for t in tiles)
sheet = Image.new("RGB", (W, sum(t.height + 16 for t in tiles)), (16, 18, 24))
y = 0
for t in tiles:
    sheet.paste(t, (0, y))
    y += t.height + 16
sheet.save(os.path.join(R, "checkin_g_details.png"))


# --- value statistics: luminance outside the lantern pool (ellipse around the player), excluding the frame edges
def stats(im):
    g = np.asarray(ImageOps.grayscale(im), np.float32) / 255
    yy, xx = np.mgrid[0:g.shape[0], 0:g.shape[1]]
    pool = ((xx - 1003) / 360) ** 2 + ((yy - 604) / 180) ** 2 < 1
    inner = (xx > 160) & (xx < 1760) & (yy > 140) & (yy < 940)
    o = g[inner & ~pool]
    return g[pool].mean(), o.mean(), np.percentile(o, 10), np.percentile(o, 90)


for name, im in (("before", before), ("after", after)):
    p, m, lo, hi = stats(im)
    print(f"{name}: lantern pool mean {p:.3f} | outside: mean {m:.3f}, p10 {lo:.3f}, p90 {hi:.3f}, pool/outside {p / m:.2f}")
