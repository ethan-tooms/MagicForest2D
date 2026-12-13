"""G-4: turn Godot movie-maker frames (fNNNNNNNN.png) into a GIF.
Usage: frames_to_gif.py <frames_dir> <out.gif> [width] [every] [crop]
crop = "auto" trims letterbox bars (pure black) found on the first frame, or x0,y0,x1,y1 in frame pixels.
One shared palette (sampled across the clip) and delta frames: a pixel that didn't change from the previous frame is
written transparent, so a mostly still stage compresses to a fraction of a full-frame GIF at full 30 fps timing."""
import sys, glob, os
import numpy as np
from PIL import Image

d, out = sys.argv[1], sys.argv[2]
width = int(sys.argv[3]) if len(sys.argv) > 3 else 720
every = int(sys.argv[4]) if len(sys.argv) > 4 else 1
crop = sys.argv[5] if len(sys.argv) > 5 else ""
fs = sorted(glob.glob(os.path.join(d, "*.png")))[::every]
box = None
if crop == "auto":
    first = Image.open(fs[0]).convert("RGB")
    box = first.point(lambda v: 255 if v > 2 else 0).convert("L").getbbox()
elif crop:
    box = tuple(int(v) for v in crop.split(","))
frames = []
for f in fs:
    im = Image.open(f).convert("RGB")
    if box:
        im = im.crop(box)
    if im.width != width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    frames.append(im)
n = min(12, len(frames))
w, h = frames[0].size
mont = Image.new("RGB", (w, h * n))
for i in range(n):
    mont.paste(frames[i * len(frames) // n], (0, i * h))
CLEAR = 255
pal = mont.quantize(colors=CLEAR, method=Image.Quantize.MEDIANCUT)
palette = pal.getpalette()[:CLEAR * 3] + [255, 0, 255]
out_frames, prev = [], None
for im in frames:
    a = np.asarray(im.quantize(palette=pal, dither=Image.Dither.NONE))
    b = a.copy()
    if prev is not None:
        b[a == prev] = CLEAR
    prev = a
    p = Image.fromarray(b.astype(np.uint8), "P")
    p.putpalette(palette)
    out_frames.append(p)
os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
# GIF delays are whole centiseconds: 3,3,4 averages 1/30 s exactly, so the clip plays at its recorded speed
ms = 1000 * every / 30
pattern = [30, 30, 40] if every == 1 else [round(ms, -1)]
durations = [pattern[i % len(pattern)] for i in range(len(out_frames))]
out_frames[0].save(out, save_all=True, append_images=out_frames[1:], duration=durations, loop=0,
                   optimize=False, disposal=1, transparency=CLEAR)
print(len(out_frames), "frames ->", out, os.path.getsize(out) // 1024, "KB")
