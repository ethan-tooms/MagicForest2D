"""FS-7: snoutroot animation sheets from the posable painter (snoutroot_rig.py).

Writes game/assets/forest/clearing_01/anim/snoutroot/:
  <kind>_<view>.png / _n.png   one row of frames (colour RGBA, normal with Godot +Y up), 118 x 92 per frame at 1x
  snoutroot.json               per kind: frames, fps or cycle_px (distance-driven), extra; per view: foot (1x px)
Kinds: idle (16, loop, frame 0 = the still), walk (12 / cycle, distance), alert (6, then held), flee (8 / cycle, distance),
       burrow (14), emerge (18: burrow reversed + a shake-off).
Cached: a set is repainted only when its poses or the painter's source changed (anim/snoutroot/cache.json).
Run:  python tools/art/paintkit/export_snoutroot.py [--force] [--sheet out.png]
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
import snoutroot_rig as R  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(ROOT, "game", "assets", "forest", "clearing_01", "anim", "snoutroot")
K = 2                       # painted at 2x, stored at 1x
FW, FH = R.ANIM_SIZE[0] // K, R.ANIM_SIZE[1] // K

WALK_S, WALK_DUTY = 12.0, 0.6         # design px: foot travel either side of its hip; fraction of the cycle on the ground
FLEE_S, FLEE_DUTY = 16.0, 0.4


def _foot_cycle(ph, S, duty, lift_h):
    """(dx, lift) of one foot at cycle phase ph: planted and sliding back under the body, then a lifted swing forward.
    The body faces -x (west), so 'forward' is -x."""
    ph %= 1.0
    if ph < duty:
        return (-S + 2 * S * ph / duty, 0.0)
    u = (ph - duty) / (1 - duty)
    return (S - 2 * S * (0.5 - 0.5 * math.cos(math.pi * u)), lift_h * math.sin(math.pi * u))


def poses(kind):
    out = []
    if kind == "idle":
        n = 16
        for k in range(n):
            t = math.tau * k / n
            out.append(dict(twitch=0.14 * math.sin(2 * t), feel=0.12 * math.sin(3 * t), snout=3.0 * math.sin(t / 2) ** 2,
                            lift=0.7 * math.sin(t)))
    elif kind == "walk":
        n = 12
        for k in range(n):
            ph = k / n
            a = _foot_cycle(ph, WALK_S, WALK_DUTY, 5.0)
            b = _foot_cycle(ph + 0.5, WALK_S, WALK_DUTY, 5.0)
            out.append(dict(legs={"nf": a, "fh": a, "ff": b, "nh": b}, lift=-0.9 * abs(math.sin(math.tau * ph)),
                            tail=0.08 * math.sin(math.tau * ph), snout=1.0))
    elif kind == "flee":
        n = 8
        for k in range(n):
            ph = k / n
            fr = _foot_cycle(ph, FLEE_S, FLEE_DUTY, 9.0)
            hd = _foot_cycle(ph + 0.5, FLEE_S, FLEE_DUTY, 9.0)
            out.append(dict(legs={"nf": fr, "ff": (fr[0] - 3, fr[1]), "nh": hd, "fh": (hd[0] - 3, hd[1])},
                            lift=-4.0 * math.sin(math.tau * ph) ** 2 + 2.0, low=0.6, tail=0.35, feel=-0.25, eye=1,
                            snout=-2.0))
    elif kind == "alert":
        n = 6
        for k in range(n):
            t = k / (n - 1)
            e = t * t * (3 - 2 * t)
            out.append(dict(low=e, tendril=e, ear=e, eye=1 if t >= 0.5 else 0, feel=0.25 * e))
    elif kind in ("burrow", "emerge"):
        n = 14
        seq = []
        for k in range(n):
            t = k / (n - 1)
            dig = min(1.0, t / 0.25)
            sink = max(0.0, (t - 0.2) / 0.8)
            sink = sink * sink * (3 - 2 * sink)
            seq.append(dict(snout=6.0 * dig, low=dig, sink=sink, tail=0.2 * math.sin(k * 1.7) * (1 - sink),
                            legs={"nf": (-4 * dig, 2 * abs(math.sin(k * 2.1))), "ff": (-4 * dig, 2 * abs(math.cos(k * 2.1)))}))
        if kind == "burrow":
            out = seq
        else:
            out = seq[::-1] + [dict(tail=0.3 * s, twitch=0.3 * s, lift=-1.0 * abs(s), feel=0.2 * abs(s))
                               for s in (1.0, -1.0, 0.6, 0.0)]
    return out


KINDS = {"idle": {"fps": 6}, "walk": {"cycle_px": None}, "alert": {"fps": 14}, "flee": {"cycle_px": None},
         "burrow": {"fps": 18}, "emerge": {"fps": 16}}


def cycle_px(kind):
    """ground px (1x) the body travels in one cycle: the planted foot's slide, so the feet don't skate"""
    S, duty = (WALK_S, WALK_DUTY) if kind == "walk" else (FLEE_S, FLEE_DUTY)
    return round(2 * S / duty / K, 2)


def _paint(task):
    view, P = task
    c = R.snoutroot(view, P, 1.0)
    hh, ww = c.a.shape[0] // K, c.a.shape[1] // K

    def down(arr):
        if arr.ndim == 2:
            return np.asarray(Image.fromarray(arr.astype(np.float32), "F").resize((ww, hh), Image.LANCZOS))
        return np.stack([down(arr[..., i]) for i in range(arr.shape[2])], -1)

    rgb, a, n = down(np.clip(c.rgb, 0, 1)), np.clip(down(c.a), 0, 1), down(c.nrm)
    n = n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-4)
    nn = n * 0.5 + 0.5
    nn[..., 1] = 1 - nn[..., 1]
    u8 = lambda x: (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)  # noqa: E731
    return np.dstack([u8(rgb), u8(a)]), np.dstack([u8(nn), u8(a)])


def _src_hash():
    h = hashlib.sha1()
    for f in ("snoutroot_rig.py", "designs2.py", "paintkit2.py", "paintkit.py"):
        h.update(open(os.path.join(os.path.dirname(__file__), f), "rb").read())
    return h.hexdigest()[:16]


def export(force=False):
    os.makedirs(OUT, exist_ok=True)
    cache_p = os.path.join(OUT, "cache.json")
    cache = json.load(open(cache_p)) if os.path.exists(cache_p) and not force else {}
    src = _src_hash()
    jobs, todo = [], []
    for kind in KINDS:
        ps = poses(kind)
        for view in R.VIEWS:
            key = f"{kind}_{view}"
            hsh = hashlib.sha1((src + json.dumps(ps, sort_keys=True) + view).encode()).hexdigest()[:16]
            if cache.get(key) == hsh and os.path.exists(os.path.join(OUT, key + ".png")):
                continue
            todo.append((key, hsh, len(ps)))
            jobs += [(view, P) for P in ps]
    if jobs:
        print(f"painting {len(jobs)} frames in {len(todo)} sets ...")
        with Pool() as pool:
            res = pool.map(_paint, jobs, chunksize=2)
        i = 0
        for key, hsh, nf in todo:
            col = np.concatenate([r[0] for r in res[i:i + nf]], 1)
            nrm = np.concatenate([r[1] for r in res[i:i + nf]], 1)
            i += nf
            Image.fromarray(col, "RGBA").save(os.path.join(OUT, key + ".png"))
            Image.fromarray(nrm, "RGBA").save(os.path.join(OUT, key + "_n.png"))
            cache[key] = hsh
        json.dump(cache, open(cache_p, "w"), indent=1)
    meta = {"frame": [FW, FH], "views": {}, "kinds": {}, "mirror": {"E": "W", "SE": "SW", "NE": "NW"}}
    for v in R.VIEWS:
        fx, fy = R.foot(v)
        meta["views"][v] = {"foot": [round(fx / K, 2), round(fy / K, 2)]}
    for kind, d in KINDS.items():
        m = {"frames": len(poses(kind))}
        if "fps" in d:
            m["fps"] = d["fps"]
        else:
            m["cycle_px"] = cycle_px(kind)
        meta["kinds"][kind] = m
    json.dump(meta, open(os.path.join(OUT, "snoutroot.json"), "w"), indent=1)
    print("sets current:", len(KINDS) * len(R.VIEWS), " repainted:", len(todo))


def props():
    """burrow mound (colour + normal), home-patch decal (colour + normal), track print (multiply), at 1x"""
    import random
    from paintkit2 import Canvas, ellipse_pts, rough
    c = Canvas(120, 70, 1.0, seed=77)
    mound = c.mask(rough(ellipse_pts(60, 44, 44, 16, seed=3), 2.2, 11))
    c.paint2(mound, "stone", base="#6a5040", shadow="#22161a", light="#a8885e", thickness=10, seed=78)
    rim = c.mask(rough(ellipse_pts(60, 40, 30, 9, seed=5), 1.2, 12))
    c.paint2(rim, "stone", base="#7a5e46", shadow="#2a1c1e", light="#b89468", thickness=5, seed=79)
    hole = c.mask(rough(ellipse_pts(60, 40, 18, 5.5, seed=6), 0.8, 13))
    c.flat(hole, "#0e080c", 0.95)
    rnd = random.Random(5)
    for _ in range(14):
        a = rnd.random() * math.tau
        r = 34 + rnd.random() * 18
        c.dot(60 + math.cos(a) * r, 46 + math.sin(a) * r * 0.36, 1.0 + rnd.random() * 1.4, "#5a4232", 0.9)
    c.silhouette(1.0)
    c.finish(grain=0.05, paper=0.06)
    col, nrm = _maps(c)
    Image.fromarray(col, "RGBA").save(os.path.join(OUT, "burrow.png"))
    Image.fromarray(nrm, "RGBA").save(os.path.join(OUT, "burrow_n.png"))
    # home patch: packed, paler soil with a soft, ragged edge (ground decal, 1x)
    w, h = 300, 150
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    rng = np.random.default_rng(9)
    noise = sum(np.asarray(Image.fromarray((rng.random((h // s_ + 1, w // s_ + 1)) * 255).astype(np.uint8)).resize(
        (w, h), Image.BICUBIC), np.float32) / 255 * k for s_, k in ((30, 0.5), (10, 0.3), (3, 0.2)))
    d = ((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2 + (noise - 0.5) * 0.5
    a = np.clip((1.0 - d) / 0.45, 0, 1) ** 1.5 * 0.42
    base = np.array([0.56, 0.47, 0.36], np.float32)
    rgb = base[None, None] * (0.88 + 0.24 * noise[..., None])
    u8 = lambda x: (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)  # noqa: E731
    Image.fromarray(np.dstack([u8(rgb), u8(a)]), "RGBA").save(os.path.join(OUT, "home_patch.png"))
    nn = np.zeros((h, w, 3), np.float32)
    nn[..., 0] = 0.5
    nn[..., 1] = 0.5 + 0.35        # the ground faces up (Godot +Y up), like the ground plate
    nn[..., 2] = 0.5 + 0.35
    Image.fromarray(np.dstack([u8(nn), u8(a)]), "RGBA").save(os.path.join(OUT, "home_patch_n.png"))
    # track: four root-toe marks, white = no change (drawn with multiply)
    tr = np.ones((8, 10, 3), np.float32)
    for k, (x, y) in enumerate(((2, 5), (4, 3), (6, 3), (8, 5))):
        tr[y - 1:y + 2, x - 1:x + 1] = 0.55 if k in (1, 2) else 0.65
    Image.fromarray(u8(tr), "RGB").resize((20, 16), Image.BILINEAR).save(os.path.join(OUT, "track.png"))
    print("props: burrow, home_patch, track")


def _maps(c):
    hh, ww = c.a.shape[0] // K, c.a.shape[1] // K

    def down(arr):
        if arr.ndim == 2:
            return np.asarray(Image.fromarray(arr.astype(np.float32), "F").resize((ww, hh), Image.LANCZOS))
        return np.stack([down(arr[..., i]) for i in range(arr.shape[2])], -1)

    rgb, a, n = down(np.clip(c.rgb, 0, 1)), np.clip(down(c.a), 0, 1), down(c.nrm)
    n = n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-4)
    nn = n * 0.5 + 0.5
    nn[..., 1] = 1 - nn[..., 1]
    u8 = lambda x: (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)  # noqa: E731
    return np.dstack([u8(rgb), u8(a)]), np.dstack([u8(nn), u8(a)])


def sheet(path):
    rows = []
    for kind in KINDS:
        for v in R.VIEWS:
            rows.append(Image.open(os.path.join(OUT, f"{kind}_{v}.png")))
    w = max(r.width for r in rows)
    out = Image.new("RGBA", (w, sum(r.height for r in rows)), (40, 44, 52, 255))
    y = 0
    for r in rows:
        out.alpha_composite(r, (0, y))
        y += r.height
    out.resize((out.width * 2, out.height * 2), Image.NEAREST).save(path)


if __name__ == "__main__":
    export("--force" in sys.argv)
    if "--props" in sys.argv:
        props()
    for a in sys.argv:
        if a.startswith("--sheet="):
            sheet(a.split("=", 1)[1])
