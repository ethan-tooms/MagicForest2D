"""Check-in F in-context strip: each direction's neutral face in the forest still at the player spot (1x and x2).
Needs the three stills rendered by forest_still.build(forager_fn=..., out_path=...); see FACE_CHECKIN_F notes.
Run:  python tools/art/paintkit/build_faces_context.py <folder with forest_A.png, forest_B.png, forest_C.png>
"""
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
from build_sheet import label  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(ROOT, "docs", "vx1", "r", "faces")
src = sys.argv[1]
box = (790, 440, 1130, 640)            # around the player (foot at 960, 600)
w, h = box[2] - box[0], box[3] - box[1]
items = [("Check-in A face (current)", os.path.join(ROOT, "docs", "vx1", "r", "forest_still.png"))] + \
        [(f"Direction {d}", os.path.join(src, f"forest_{d}.png")) for d in "ABC"]
pad, top = 16, 44
W = (w * 2 + pad) * 2 + pad
out = Image.new("RGB", (W, top + (h * 2 + 40) * 2 + 40 + h + 40), (16, 18, 24))
label(out, (pad, 10), "In context: neutral face at the player spot, lantern-lit forest (top: 1x, below: x2 nearest)", 22, bold=True)
for i, (name, path) in enumerate(items):
    crop = Image.open(path).convert("RGB").crop(box)
    x = pad + i * (w + pad)
    out.paste(crop, (x, top + 26))
    label(out, (x, top + 2), name, 18, bold=True)
y2 = top + h + 70
for i, (name, path) in enumerate(items):
    crop = Image.open(path).convert("RGB").crop(box).resize((w * 2, h * 2), Image.NEAREST)
    x = pad + (i % 2) * (w * 2 + pad)
    y = y2 + (i // 2) * (h * 2 + 40)
    out.paste(crop, (x, y + 26))
    label(out, (x, y), name + "  (x2)", 18, bold=True)
out.save(os.path.join(OUT, "in_context.png"))
print(out.size)
