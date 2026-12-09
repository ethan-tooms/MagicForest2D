"""B10 R-1: creature design sheets for the look check.  python tools/art/paintkit/creature_sheets.py
Per creature: idle / alert / act at game size x1.5, its solid silhouette (the silhouette-first test) and the forager's
silhouette for scale. Moths: the 4-frame flap at x2.  -> docs/run/r1/creature_<name>.png"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(__file__))
import designs2 as D  # noqa: E402
import designs_creatures as C  # noqa: E402
import face  # noqa: E402
from forest_still import CHAR_SCALE  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "..", "..", "docs", "run", "r1")
BG = (24, 28, 40)
K = 1.5


def img(cv, k=K):
    im = cv.image()
    return im.resize((int(im.width / 2 * k), int(im.height / 2 * k)), Image.LANCZOS)


def black(im):
    a = np.asarray(im)[..., 3]
    out = np.zeros((im.height, im.width, 4), np.uint8)
    out[..., 3] = a
    out[..., :3] = 4
    return Image.fromarray(out, "RGBA")


def sheet(name, fn, titles, states=("idle", "alert", "act")):
    ims = [img(fn(s)[0]) for s in states]
    sil = black(ims[0])
    fr = black(img(face.forager("A", "neutral", CHAR_SCALE * 2)))
    cols = ims + [sil, fr]
    W = sum(i.width for i in cols) + 40 * (len(cols) + 1)
    H = max(i.height for i in cols) + 70
    s = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(s)
    x = 40
    for im, t in zip(cols, titles + ["silhouette test", "forager (scale)"]):
        s.paste(im, (x, H - 20 - im.height), im)
        d.text((x, 10), t, fill=(210, 215, 235))
        x += im.width + 40
    s.save(os.path.join(OUT, f"creature_{name}.png"))


os.makedirs(OUT, exist_ok=True)
if "--design" in sys.argv:            # python creature_sheets.py --design 3  ->  docs/run/r1/versions/gloamjaw_d3.png
    import importlib
    n = sys.argv[sys.argv.index("--design") + 1]
    GJ = importlib.import_module(f"designs_gloamjaw{n}")
    sheet(f"gloamjaw_d{n}", GJ.gloamjaw, ["stalking (rest)", "creeping in (dim lantern)", "recoil from light"], ("stalk", "creep", "recoil"))
    os.replace(os.path.join(OUT, f"creature_gloamjaw_d{n}.png"), os.path.join(OUT, "versions", f"gloamjaw_d{n}.png"))
    sys.exit(0)
if "--gloamjaw" in sys.argv:
    import designs_gloamjaw as GJ
    sheet("gloamjaw_v2", GJ.gloamjaw, ["stalking (rest)", "creeping in (dim lantern)", "recoil from light"], ("stalk", "creep", "recoil"))
    sys.exit(0)
sheet("glasswader", C.glasswader, ["idle (eyes half-lidded)", "alert (neck up, extra eyes open)", "stalking off"])
sheet("brambleback", C.brambleback, ["grazing calm", "alert (ears + bramble up)", "bluff charge (too-wide mouth)"])
sheet("gloamjaw", C.gloamjaw, ["lurking", "creeping in (dim lantern)", "recoil from light (the smile)"])
ims = [img(C.moth(f)[0], 2) for f in range(4)]
s = Image.new("RGB", (sum(i.width for i in ims) + 200, max(i.height for i in ims) + 60), BG)
x = 40
for i, im in enumerate(ims):
    s.paste(im, (x, 40), im)
    ImageDraw.Draw(s).text((x, 10), f"flap {i}", fill=(210, 215, 235))
    x += im.width + 40
s.save(os.path.join(OUT, "creature_moths.png"))
print("sheets done")
