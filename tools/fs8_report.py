"""FS-8: frame-time graph and slow-frame breakdown from game/benchmarks/fs8_<tag>.json.
Run:  python tools/fs8_report.py <tag> [<tag> ...]   ->  docs/slice/fs8/fs8_frametime_<tag>.png (+ printed summary)"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for tag in sys.argv[1:]:
    r = json.load(open(os.path.join(ROOT, "game", "benchmarks", f"fs8_{tag}.json")))
    f = np.array(r["frame_ms"], np.float32)
    sc = np.array(r.get("script_ms", []), np.float32)
    # slow frames by leg
    t = np.cumsum(f) / 1000.0 + 2.0
    legs = r["legs"]
    bounds = [l["t"] for l in legs]
    leg_of = np.searchsorted(bounds, t)
    slow = f > 1000 / 75
    print(tag, "frames", len(f), "over 13.3 ms:", int(slow.sum()), " over 16.7:", int((f > 16.7).sum()))
    for i, l in enumerate(legs):
        m = leg_of == i
        if m.sum():
            print(f"  {l['leg']:28s} avg {1000 / f[m].mean():6.1f} fps  1%low {1000 / np.sort(f[m])[-max(1, m.sum() // 100):].mean():6.1f}"
                  f"  slow {int((slow & m).sum()):4d}" + (f"  script {sc[m].mean():.2f} ms" if len(sc) == len(f) else ""))
    W, H = 1600, 360
    im = Image.new("RGB", (W, H), (22, 24, 30))
    dr = ImageDraw.Draw(im)
    ymax = 40.0
    for ms, col in ((1000 / 60, (120, 60, 60)), (1000 / 75, (110, 100, 50)), (1000 / 100, (60, 90, 60))):
        y = H - 20 - ms / ymax * (H - 40)
        dr.line([(0, y), (W, y)], fill=col)
        dr.text((4, y - 12), f"{1000 / ms:.0f} fps", fill=col)
    n = len(f)
    for x in range(W):
        a, b = int(x * n / W), max(int((x + 1) * n / W), int(x * n / W) + 1)
        hi, mean = f[a:b].max(), f[a:b].mean()
        dr.line([(x, H - 20), (x, H - 20 - min(hi, ymax) / ymax * (H - 40))], fill=(90, 120, 200))
        dr.point((x, H - 20 - min(mean, ymax) / ymax * (H - 40)), fill=(230, 230, 230))
        if len(sc) == n:
            dr.point((x, H - 20 - min(sc[a:b].mean(), ymax) / ymax * (H - 40)), fill=(240, 170, 60))
    for l in legs:
        x = int(np.searchsorted(t, l["t"]) / n * W)
        dr.line([(x, 0), (x, H)], fill=(60, 60, 70))
    dr.text((8, 4), f"FS-8 {tag}: frame ms (blue = max per column, white = mean, orange = script); avg {r['avg_fps']} fps, "
                    f"1% low {r['one_percent_low_fps']}", fill=(230, 230, 230))
    os.makedirs(os.path.join(ROOT, "docs", "slice", "fs8"), exist_ok=True)
    im.save(os.path.join(ROOT, "docs", "slice", "fs8", f"fs8_frametime_{tag}.png"))
