"""FS-1: compare the Godot capture with the approved VF-B still.

Needs docs/slice/fs1/fs1_godot.png (from: godot --path game -- --fs1-capture).
Outputs (docs/slice/fs1/):  fs1_vs_vfb.png        side by side, colour + greyscale (half size)
                            fs1_vs_vfb_crops.png  detail crops at 1:1 (VF-B | Godot)
                            fs1_values.md         value statistics (same measure as Check-in G)
Run:  python tools/art/paintkit/fs1_compare.py
"""
import os
import sys

import numpy as np
from PIL import Image, ImageOps

sys.path.insert(0, os.path.dirname(__file__))
from build_sheet import label  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
D = os.path.join(ROOT, "docs", "slice", "fs1")
vfb = Image.open(os.path.join(ROOT, "docs", "art", "approved", "VF-B_forest_environment.png")).convert("RGB")
god = Image.open(os.path.join(D, sys.argv[1] if len(sys.argv) > 1 else "fs1_godot.png")).convert("RGB")
if god.size != vfb.size:
    print("warning: capture size", god.size, "resized to", vfb.size)
    god = god.resize(vfb.size, Image.LANCZOS)

w, h = 960, 540
out = Image.new("RGB", (w * 2 + 30, (h + 40) * 2 + 20), (16, 18, 24))
for col, (name, im) in enumerate((("VF-B (approved still)", vfb), ("FS-1 Godot, live lighting", god))):
    x = col * (w + 30)
    label(out, (x + 8, 6), name, 22, bold=True)
    out.paste(im.resize((w, h), Image.LANCZOS), (x, 36))
    label(out, (x + 8, h + 46), name + "  ·  greyscale", 22, bold=True)
    out.paste(ImageOps.grayscale(im).convert("RGB").resize((w, h), Image.LANCZOS), (x, h + 76))
out.save(os.path.join(D, "fs1_vs_vfb.png"))

crops = [("forager + lantern pool", (820, 400, 1180, 680)), ("snoutroot", (1030, 650, 1230, 790)),
         ("shrine stone", (480, 250, 700, 480)), ("mushroom-tree", (1360, 60, 1620, 540)),
         ("left mid-ground, outside the lantern", (60, 300, 460, 560))]
tiles = []
for name, box in crops:
    bw, bh = box[2] - box[0], box[3] - box[1]
    t = Image.new("RGB", (bw * 2 + 20, bh + 34), (16, 18, 24))
    label(t, (6, 4), name + "  (VF-B | Godot, 1:1)", 18, bold=True)
    t.paste(vfb.crop(box), (0, 34))
    t.paste(god.crop(box), (bw + 20, 34))
    tiles.append(t)
W = max(t.width for t in tiles)
sheet = Image.new("RGB", (W, sum(t.height + 16 for t in tiles)), (16, 18, 24))
y = 0
for t in tiles:
    sheet.paste(t, (0, y))
    y += t.height + 16
sheet.save(os.path.join(D, "fs1_vs_vfb_crops.png"))


def stats(im):
    g = np.asarray(ImageOps.grayscale(im), np.float32) / 255
    yy, xx = np.mgrid[0:g.shape[0], 0:g.shape[1]]
    pool = ((xx - 1003) / 360) ** 2 + ((yy - 604) / 180) ** 2 < 1
    inner = (xx > 160) & (xx < 1760) & (yy > 140) & (yy < 940)
    o = g[inner & ~pool]
    return {"pool": g[pool].mean(), "mean": o.mean(), "p10": np.percentile(o, 10), "p90": np.percentile(o, 90),
            "ratio": g[pool].mean() / o.mean(), "frame_mean": g.mean()}


a, b = stats(vfb), stats(god)
diff = np.abs(np.asarray(vfb, np.float32) - np.asarray(god, np.float32)).mean() / 255
lines = ["| Measure (greyscale, 0–1) | VF-B | Godot FS-1 | Change |", "|---|---|---|---|"]
for k, name in (("pool", "Lantern pool mean"), ("mean", "Outside pool: mean"), ("p10", "Outside pool: p10"),
                ("p90", "Outside pool: p90"), ("ratio", "Pool / outside ratio"), ("frame_mean", "Whole frame mean")):
    lines.append(f"| {name} | {a[k]:.3f} | {b[k]:.3f} | {(b[k] / a[k] - 1) * 100:+.1f}% |")
lines.append(f"\nMean absolute RGB difference per pixel: {diff:.3f}")
txt = "\n".join(lines)
open(os.path.join(D, "fs1_values.md"), "w", encoding="utf-8").write(txt + "\n")
print(txt)
