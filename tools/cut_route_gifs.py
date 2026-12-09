"""Cut a route movie (Godot --write-movie MJPEG AVI) into review GIFs, cropped around the forager (checkpoint only).
usage: python tools/cut_route_gifs.py movie.avi route_log.json outdir                 FS-3b-3 route (named legs)
       python tools/cut_route_gifs.py movie.avi route_log.json outdir --prefix=fs4 [--fps=30] [--gif_fps=15] [--zoom=2] [--legs=a,b]
           one GIF per leg in the log (or the listed legs), whole leg"""
import io
import json
import os
import struct
import sys

from PIL import Image

avi, logp, out = sys.argv[1:4]
data = open(avi, "rb").read()
frames = []
i = data.find(b"movi")
while True:
    j = data.find(b"00db", i)
    if j < 0:
        break
    n = struct.unpack("<I", data[j + 4:j + 8])[0]
    if data[j + 8:j + 10] == b"\xff\xd8":
        frames.append((j + 8, n))
    i = j + 8 + n
print("frames", len(frames))
legs = {l["leg"]: l["frames"] for l in json.load(open(logp))["legs"]}
os.makedirs(out, exist_ok=True)


def gif(name, a, b, step=2):
    b = min(b, len(frames))
    ims = []
    for k in range(a, b, step):
        off, n = frames[k]
        ims.append(Image.open(io.BytesIO(data[off:off + n])).convert("RGB"))
    if not ims:
        return
    W, H = ims[0].size
    cx, cy = W // 2, int(H * 0.56)
    box = (cx - 160, cy - 230, cx + 160, cy + 50)
    ims = [im.crop(box).quantize(colors=200, method=Image.Quantize.MEDIANCUT) for im in ims]
    ims[0].save(os.path.join(out, "fs3b3_%s.gif" % name), save_all=True, append_images=ims[1:],
                duration=int(1000 / 60 * step), loop=0)
    print(name, len(ims))


opt = {a.split("=")[0][2:]: a.split("=")[1] for a in sys.argv[4:] if "=" in a}
if "prefix" in opt:
    movie_fps = int(opt.get("fps", 30))
    want = opt["legs"].split(",") if "legs" in opt else list(legs)
    for name in want:
        a, b = legs[name]
        b = min(b, len(frames))
        ims = []
        step = max(1, round(movie_fps / float(opt.get("gif_fps", 30))))
        for k in range(a, b, step):
            off, n = frames[k]
            ims.append(Image.open(io.BytesIO(data[off:off + n])).convert("RGB"))
        if not ims:
            continue
        W, H = ims[0].size
        cx, cy = W // 2, int(H * 0.56)
        box = (cx - 200, cy - 260, cx + 200, cy + 80)
        if "zoom" in opt:          # FS-5: a tight crop round her, scaled up (nearest) so a pick reads
            z = float(opt["zoom"])
            hw, hh = int(200 / z), int(170 / z)
            box = (cx - hw, cy - 60 - hh, cx + hw, cy - 60 + hh)
            ims = [im.crop(box).resize((400, 340), Image.NEAREST) for im in ims]
            box = (0, 0, 400, 340)
        ims = [im.crop(box).quantize(colors=200, method=Image.Quantize.MEDIANCUT) for im in ims]
        ims[0].save(os.path.join(out, "%s_%s.gif" % (opt["prefix"], name)), save_all=True, append_images=ims[1:],
                    duration=int(1000 * step / movie_fps), loop=0)
        print(name, len(ims))
    sys.exit(0)
for d in ["s", "n", "e", "w", "se", "nw", "ne", "sw"]:
    a, b = legs["run_" + d]
    gif("run_" + d, a + 24, b)                                    # skip the speed-up
for nm, idle_name, idle_s in [("stop_walk_se", "idle_se", 4.5), ("stop_run_e", "idle_e", 4.5),
                              ("stop_walk_n", "idle_n", 2.6), ("stop_walk_s", "idle_s", 12.0), ("stop_run_nw", None, 0)]:
    a, b = legs[nm]
    sa, sb = legs[nm + "_stop"]
    gif(nm.replace("stop_", "stop_"), b - 30, sa + 60)            # last half second of motion, the settle, 0.5 s idle
    if idle_name:
        gif(idle_name, sa + 30, min(sb, sa + 30 + int(idle_s * 60)), step=3)
for nm in ["ramp_s", "hover_out", "hover_out_nohyst"]:
    a, b = legs[nm]
    gif(nm, a, b)
