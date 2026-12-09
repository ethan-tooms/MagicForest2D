"""FS-4 offline sorting checks (seconds, no Godot).

    python tools/checks/check_sort.py [--list]

  foot     every sprite's foot point vs the bottom of its opaque base (lowest alpha > 0.5 row in a band around the foot
           x); flags a foot more than 10 px above or 3 px below that base, unless the clearing data justifies it
           ("foot_note")
  footprint  collision footprint centre within 12 px of the foot
  strips   sprites with a sort_line: the strips cover the sprite exactly once, and each strip's sort point lies on the line
--list prints every sprite's numbers, not just the flagged ones.
"""
import json
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CL = os.path.join(ROOT, "game", "assets", "forest", "clearing_01")
fails = 0


def report(ok, msg):
    global fails
    fails += 0 if ok else 1
    print(("PASS  " if ok else "FAIL  ") + msg)


def base_bottom(a, fx):
    w = a.shape[1]
    band = max(6, int(w * 0.15))
    x0, x1 = max(0, int(fx) - band), min(w, int(fx) + band + 1)
    rows = np.nonzero((a[:, x0:x1] > 127).any(axis=1))[0]
    return int(rows.max()) + 1 if len(rows) else None


def strips_for(s):
    """The strips the game builds from a sort_line (same rule as clearing_builder.gd): n equal-width columns of the
    sprite; each strip sorts at the line's y at the strip's centre x."""
    sl = s["sort_line"]
    w = s["size"][0]
    n = int(sl["strips"])
    out = []
    for i in range(n):
        x0, x1 = round(w * i / n), round(w * (i + 1) / n)
        cx = (x0 + x1) / 2 - s["foot"][0]                   # relative to the foot, in sprite px
        (ax, ay), (bx, by) = sl["a"], sl["b"]
        t = min(1.0, max(0.0, (cx - ax) / (bx - ax)))
        out.append((x0, x1, ay + (by - ay) * t))
    return out


def main():
    d = json.load(open(os.path.join(CL, "clearing_01.json")))
    listing = "--list" in sys.argv
    bad_foot, bad_fp = [], []
    for s in d["sprites"]:
        if s["cat"] == "player":
            continue
        a = np.asarray(Image.open(os.path.join(CL, "sprites", s["key"] + ".png")))[..., 3]
        fx, fy = s["foot"]
        bb = base_bottom(a, fx)
        dy = None if bb is None else fy - bb                # < 0: foot above the base bottom
        flag = dy is None or dy < -10 or dy > 3
        if flag and not s.get("foot_note"):
            bad_foot.append("%s (foot %.1f, base %s, %+.1f px)" % (s["key"], fy, bb, dy if dy is not None else float("nan")))
        fp = s.get("footprint")
        off = 0.0
        if fp and fp.get("type") == "ellipse":
            off = float(np.hypot(*fp["center"]))
        elif fp and fp.get("type") == "polygon":
            pts = np.array(fp["points"])
            off = float(np.hypot(*((pts.min(0) + pts.max(0)) / 2)))
        if off > 12 and not s.get("foot_note"):
            bad_fp.append("%s (footprint centre %.1f px from the foot)" % (s["key"], off))
        if listing:
            print("      %-28s foot %6.1f  base %5s  %+6.1f  fp %.1f %s" % (s["key"], fy, bb, dy or 0, off, s.get("foot_note", "")))
    report(not bad_foot, "foot: %d sprites, foot points on their base%s" % (len(d["sprites"]) - 1,
           "" if not bad_foot else "; flagged:\n        " + "\n        ".join(bad_foot)))
    report(not bad_fp, "footprint: centred on the foot%s" % ("" if not bad_fp else "; flagged:\n        " + "\n        ".join(bad_fp)))
    lined = [s for s in d["sprites"] if s.get("sort_line")]
    for s in lined:
        st = strips_for(s)
        cover = sum(x1 - x0 for x0, x1, _ in st) == s["size"][0] and all(st[i][1] == st[i + 1][0] for i in range(len(st) - 1))
        report(cover, "strips %s: %d strips cover the sprite exactly; sort y %s" % (
            s["key"], len(st), ", ".join("%+.1f" % y for _, _, y in st)))
    print("ALL PASS" if fails == 0 else "%d FAILED" % fails)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
