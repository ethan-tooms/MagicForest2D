"""FS-8: texture memory by asset group (uncompressed RGBA8 in VRAM = w * h * 4; mipmaps off in 2D).
Run:  python tools/fs8_memory.py   -> prints a markdown table"""
import glob
import os
from collections import defaultdict

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
A = os.path.join(ROOT, "game", "assets")
groups = defaultdict(float)


def group(p):
    r = os.path.relpath(p, A).replace("\\", "/")
    if "/anim/snoutroot/" in r:
        return "snoutroot (sheets, burrow, home patch, tracks)"
    if "/anim/" in r:
        return "forager: " + r.split("/anim/")[1].split("/")[0]
    if "/sprites/" in r:
        suf = os.path.splitext(r)[0].rsplit("_", 1)[-1]
        return "world sprites: " + {"n": "normal", "e": "emission", "g": "bloom"}.get(suf, "colour")
    if "/debug/" in r:
        return "debug only (reference image)"
    if r.startswith("forest/"):
        return "ground, fx, atmosphere"
    return r.split("/")[0]


for p in glob.glob(os.path.join(A, "**", "*.png"), recursive=True):
    if "vx1" in p.replace("\\", "/").split("/assets/")[1].split("/")[0]:
        continue
    with Image.open(p) as im:
        ch = 4 if im.mode in ("RGBA", "LA", "P") else 3
        groups[group(p)] += im.width * im.height * 4 / 2 ** 20
tot = 0.0
print("| Group | MB |\n|---|---|")
for g, mb in sorted(groups.items(), key=lambda x: -x[1]):
    print(f"| {g} | {mb:.1f} |")
    if not g.startswith("debug"):
        tot += mb
print(f"| **Total (excluding debug)** | **{tot:.1f}** |")
