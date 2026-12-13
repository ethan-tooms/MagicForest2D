"""G-4: turn Godot movie-maker frames (pngNNNNNNNN.png) into a GIF. Usage: frames_to_gif.py <frames_dir> <out.gif> [width] [every]"""
import sys, glob, os
from PIL import Image

d, out = sys.argv[1], sys.argv[2]
width = int(sys.argv[3]) if len(sys.argv) > 3 else 720
every = int(sys.argv[4]) if len(sys.argv) > 4 else 1
fs = sorted(glob.glob(os.path.join(d, "*.png")))[::every]
frames = []
for f in fs:
    im = Image.open(f).convert("RGB")
    h = round(im.height * width / im.width)
    frames.append(im.resize((width, h), Image.LANCZOS).quantize(colors=255, method=Image.Quantize.MEDIANCUT))
os.makedirs(os.path.dirname(out), exist_ok=True)
frames[0].save(out, save_all=True, append_images=frames[1:], duration=round(1000 * every / 30), loop=0, optimize=True)
print(len(frames), "frames ->", out, os.path.getsize(out) // 1024, "KB")
