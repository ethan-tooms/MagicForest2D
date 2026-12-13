"""G-4: a still contact sheet for a rig: every cut part (named, on a checker so halos show) beside the assembled
rest pose with its joints. Usage: rig_sheet.py <parts_dir> <rest_pose.png> <out.png>
(the rest pose still comes from tools/art/record_rig.sh <dir> <rest.png> --rest)."""
import json, os, sys
from PIL import Image, ImageDraw

parts_dir, rest_path, out = sys.argv[1], sys.argv[2], sys.argv[3]
meta = json.load(open(os.path.join(parts_dir, "parts.json")))
names = list(meta)
CELL, COLS = 132, 6
rows = (len(names) + COLS - 1) // COLS
rest = Image.open(rest_path).convert("RGB")
W = COLS * CELL + rest.width + 24
H = max(rows * CELL + 40, rest.height + 40)
sheet = Image.new("RGB", (W, H), (22, 24, 38))
d = ImageDraw.Draw(sheet)
d.text((10, 10), "parts (cut from the part sheet; checker shows any halo)", fill=(230, 220, 180))
d.text((COLS * CELL + 24, 10), "assembled rest pose + joints", fill=(230, 220, 180))
for i, n in enumerate(names):
    x, y = (i % COLS) * CELL, 32 + (i // COLS) * CELL
    for cy in range(0, CELL - 4, 8):              # checker
        for cx in range(0, CELL - 4, 8):
            c = (70, 70, 84) if (cx // 8 + cy // 8) % 2 else (96, 96, 110)
            d.rectangle([x + cx, y + cy, x + cx + 7, y + cy + 7], fill=c)
    im = Image.open(os.path.join(parts_dir, n + ".png")).convert("RGBA")
    s = min(1.0, (CELL - 22) / max(im.size))
    im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    sheet.paste(im, (x + (CELL - 4 - im.width) // 2, y + 14 + (CELL - 18 - im.height) // 2), im)
    d.text((x + 3, y + 2), n, fill=(255, 230, 90))
sheet.paste(rest, (COLS * CELL + 16, 32))
sheet.save(out)
print("->", out, sheet.size)
