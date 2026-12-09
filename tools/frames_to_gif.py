"""FS-6: turn the frame sequences from  godot --path game --fixed-fps 15 -- --fs6-clips  into GIFs (Pillow, no ffmpeg).

Reads docs/slice/<dir>/clips/<name>/0000.png ... and writes docs/slice/<dir>/<dir>_<name>.gif (dir: fs6, fs7, ...).
Run:  python tools/frames_to_gif.py [--dir fs6] [--fps 15] [--width 720] [names...]
"""
import argparse
import os

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ap = argparse.ArgumentParser()
ap.add_argument("--dir", default="fs6")
ap.add_argument("--fps", type=float, default=15)
ap.add_argument("--width", type=int, default=720)
ap.add_argument("--step", type=int, default=1)       # keep every n-th frame (smaller GIF; fps is divided too)
ap.add_argument("names", nargs="*")
a = ap.parse_args()
D = os.path.join(ROOT, "docs", "slice", a.dir)
names = a.names or sorted(os.listdir(os.path.join(D, "clips")))
for n in names:
    src = os.path.join(D, "clips", n)
    files = sorted(f for f in os.listdir(src) if f.endswith(".png"))[::a.step]
    frames = []
    for f in files:
        im = Image.open(os.path.join(src, f)).convert("RGB")
        if im.width > a.width:
            im = im.resize((a.width, round(im.height * a.width / im.width)), Image.LANCZOS)
        frames.append(im.quantize(colors=192, method=Image.MEDIANCUT, dither=Image.Dither.NONE))
    out = os.path.join(D, f"{a.dir}_{n}.gif")
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=round(1000 * a.step / a.fps), loop=0, optimize=True)
    print(out, len(frames), "frames", os.path.getsize(out) // 1024, "KB")
