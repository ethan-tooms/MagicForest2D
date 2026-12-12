"""Cut a generated prop sheet (objects on a flat dark background) into separate transparent sprites.

    python tools/art/cut_kit.py "docs/art/generated/glowcap assets.png" game/assets/kit/hollow

Background = median colour of the border. Alpha ramps with colour distance from it, so glow halos stay soft.
Pieces = connected regions of the (downsampled, dilated) foreground mask. Writes piece_NN.png and pieces.json (boxes).
"""
import json, sys, os
from collections import deque
import numpy as np
from PIL import Image

src, out = sys.argv[1], sys.argv[2]
T0, T1 = float(os.environ.get("T0", 22)), float(os.environ.get("T1", 70))   # colour distance: transparent .. opaque
os.makedirs(out, exist_ok=True)
im = np.asarray(Image.open(src).convert("RGB")).astype(np.float32)
H, W, _ = im.shape
border = np.concatenate([im[:6].reshape(-1, 3), im[-6:].reshape(-1, 3), im[:, :6].reshape(-1, 3), im[:, -6:].reshape(-1, 3)])
bg = np.median(border, axis=0)
dist = np.sqrt(((im - bg) ** 2).sum(axis=2))
alpha = np.clip((dist - T0) / (T1 - T0), 0, 1)
# dark outlines and shadowed leaves sit close to the background colour: anything not reachable from the
# sheet's edge through background is inside an object, so make it solid
from PIL import ImageDraw
CLOSE = int(os.environ.get("CLOSE", 5))                  # px: gaps narrower than ~2x this between leaves get filled
def _grow(b, n, op):
    for _ in range(n):
        g = b.copy()
        g[1:] = op(g[1:], b[:-1]); g[:-1] = op(g[:-1], b[1:]); g[:, 1:] = op(g[:, 1:], b[:, :-1]); g[:, :-1] = op(g[:, :-1], b[:, 1:])
        b = g
    return b
fg = np.pad(alpha > 0.3, CLOSE + 2)
big = _grow(fg, CLOSE, np.logical_or)
m = Image.fromarray((big * 255).astype(np.uint8)).copy()  # copy: a fromarray image can be read-only (floodfill silently no-ops)
ImageDraw.floodfill(m, (0, 0), 128, thresh=0)
filled = np.asarray(m) != 128                             # the grown objects plus every hole they enclose
inside = _grow(filled, CLOSE, np.logical_and)[CLOSE + 2:-(CLOSE + 2), CLOSE + 2:-(CLOSE + 2)]
alpha = np.maximum(alpha, inside.astype(np.float32))
# un-mix the background out of soft edge pixels, so halos keep their own colour, not navy
a3 = np.maximum(alpha, 1e-3)[..., None]
im = np.clip((im - (1 - a3) * bg) / a3, 0, 255)

# label on a coarse grid (no scipy here): a cell is solid if any pixel in it is clearly foreground
S = 4
h, w = H // S, W // S
solid = (alpha[:h * S, :w * S].reshape(h, S, w, S) > 0.5).any(axis=(1, 3))
grow = solid.copy()                                    # dilate 2 cells so a mushroom and its own leaves stay together
for _ in range(2):
    g = grow.copy()
    g[1:] |= grow[:-1]; g[:-1] |= grow[1:]; g[:, 1:] |= grow[:, :-1]; g[:, :-1] |= grow[:, 1:]
    grow = g
lab = np.zeros((h, w), np.int32)
boxes = []
for y in range(h):
    for x in range(w):
        if grow[y, x] and not lab[y, x]:
            n = len(boxes) + 1
            q = deque([(y, x)]); lab[y, x] = n
            y0, y1, x0, x1, cnt = y, y, x, x, 0
            while q:
                cy, cx = q.popleft(); cnt += 1
                y0, y1, x0, x1 = min(y0, cy), max(y1, cy), min(x0, cx), max(x1, cx)
                for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                    if 0 <= ny < h and 0 <= nx < w and grow[ny, nx] and not lab[ny, nx]:
                        lab[ny, nx] = n; q.append((ny, nx))
            boxes.append((n, x0 * S, y0 * S, (x1 + 1) * S, (y1 + 1) * S, cnt))
pieces = []
rgba = np.dstack([im, alpha * 255]).astype(np.uint8)
for n, x0, y0, x1, y1, cnt in sorted(boxes, key=lambda b: (b[2] // 200, b[1])):
    if cnt < 60:
        continue                                        # specks
    keep = np.kron((lab == n).astype(np.uint8), np.ones((S, S), np.uint8))[y0:y1, x0:x1]
    crop = rgba[y0:y1, x0:x1].copy()
    crop[..., 3] = (crop[..., 3] * keep[:crop.shape[0], :crop.shape[1]]).astype(np.uint8)
    name = "piece_%02d" % len(pieces)
    Image.fromarray(crop).save(os.path.join(out, name + ".png"))
    pieces.append({"name": name, "box": [int(x0), int(y0), int(x1), int(y1)]})
json.dump(pieces, open(os.path.join(out, "pieces.json"), "w"), indent=1)
print(len(pieces), "pieces; bg", bg.round())
for p in pieces:
    print(p["name"], p["box"])
