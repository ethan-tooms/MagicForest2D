"""FS-3a: export the forager's front walk cycle for both animation methods.

Method A (rendered frames): every pose painted in full -> one sheet (colour, _n, _e, _g) + JSON.
Method B (cut-out):         every part painted once at rest, alone -> part layers + JSON with pivots;
                            Godot poses the parts with the same walk_pose (scripts/forest/forager_anim.gd).

Output: game/assets/forest/clearing_01/anim/
Run:    python tools/art/paintkit/export_forager_anim.py [--only-a | --only-b]
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
import designs2 as D2  # noqa: E402
import forager_rig as R  # noqa: E402
import forager_walk as W  # noqa: E402
from paintkit import blur  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(ROOT, "game", "assets", "forest", "clearing_01", "anim")
SCALE = W.PX_PER_UNIT * 2          # painted at 2x, exported at 1x (same as export_forest)
K = 2
FOOT = D2.FORAGER_FOOT
GLOW_PAD = 120


def u8(a):
    return (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)


def down(arr, ww, hh):
    if arr.ndim == 2:
        return np.asarray(Image.fromarray(arr.astype(np.float32), "F").resize((ww, hh), Image.LANCZOS))
    return np.stack([down(arr[..., i], ww, hh) for i in range(arr.shape[2])], -1)


def maps(c):
    """Canvas -> 1x float maps (rgb, a, emission, normal)."""
    hh, ww = c.a.shape[0] // K, c.a.shape[1] // K
    rgb, a = down(c.rgb, ww, hh), np.clip(down(c.a, ww, hh), 0, 1)
    e, n = np.clip(down(c.emit, ww, hh), 0, 1), down(c.nrm, ww, hh)
    n = n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-4)
    return rgb, a, e * a[..., None], n


def nrm_img(n, a):
    nn = n * 0.5 + 0.5
    nn[..., 1] = 1 - nn[..., 1]       # Godot convention: +Y up
    return np.dstack([u8(nn), u8(a)])


def glow(e):
    ep = np.pad(e, ((GLOW_PAD, GLOW_PAD), (GLOW_PAD, GLOW_PAD), (0, 0)))
    g = blur(ep, 3) * 0.7 + blur(ep, 14) * 0.6 + blur(ep, 40) * 0.5
    gi = Image.fromarray(u8(g), "RGB")
    return gi.resize((max(1, gi.width // 2), max(1, gi.height // 2)), Image.LANCZOS)


def bbox(a, pad=2):
    ys, xs = np.nonzero(a > 1 / 255)
    return max(0, ys.min() - pad), ys.max() + pad + 1, max(0, xs.min() - pad), xs.max() + pad + 1


def u2px(p):
    """Design units -> 1x px relative to the foot point."""
    return [round((p[0] - FOOT[0]) * W.PX_PER_UNIT, 3), round((p[1] - FOOT[1]) * W.PX_PER_UNIT, 3)]


# ------------------------------------------------------------------------------------------- method A
def export_a():
    poses = W.cycle()
    t0 = time.time()
    frames = [maps(R.forager_posed(p, SCALE, size=R.ANIM_SIZE)) for p in poses]
    paint_s = (time.time() - t0) / len(frames)
    union = np.max([f[1] for f in frames], axis=0)
    y0, y1, x0, x1 = bbox(union)
    fw, fh = x1 - x0, y1 - y0
    n = len(frames)
    col = np.zeros((fh, fw * n, 4), np.uint8)
    nrm = np.zeros((fh, fw * n, 4), np.uint8)
    emi = np.zeros((fh, fw * n, 3), np.uint8)
    glows = []
    for i, (rgb, a, e, nn) in enumerate(frames):
        sl = (slice(y0, y1), slice(x0, x1))
        col[:, i * fw:(i + 1) * fw] = np.dstack([u8(rgb[sl]), u8(a[sl])])
        nrm[:, i * fw:(i + 1) * fw] = nrm_img(nn[sl], a[sl])
        emi[:, i * fw:(i + 1) * fw] = u8(e[sl])
        glows.append(glow(e[sl]))
    gw, gh = glows[0].size
    gsheet = Image.new("RGB", (gw * n, gh))
    for i, g in enumerate(glows):
        gsheet.paste(g, (i * gw, 0))
    os.makedirs(OUT, exist_ok=True)
    key = "char_forager_walk_s"
    Image.fromarray(col, "RGBA").save(os.path.join(OUT, key + ".png"))
    Image.fromarray(nrm, "RGBA").save(os.path.join(OUT, key + "_n.png"))
    Image.fromarray(emi, "RGB").save(os.path.join(OUT, key + "_e.png"))
    gsheet.save(os.path.join(OUT, key + "_g.png"))
    fx, fy = FOOT[0] * W.PX_PER_UNIT - x0, FOOT[1] * W.PX_PER_UNIT - y0
    # planted-boot check: where the planted sole is in each frame (sprite px), vs where the ground has moved it
    meta = {
        "key": key, "frames": n, "frame_size": [int(fw), int(fh)], "foot": [round(fx, 2), round(fy, 2)],
        "cycle_ground_px": W.cycle_ground_px(), "vertical_factor": W.VERTICAL_FACTOR,
        "glow_pad": GLOW_PAD, "glow_scale": 2, "paint_seconds_per_frame": round(paint_s, 2),
        "rest_frame_note": "idle uses the static sprite char_forager_neutral_s",
    }
    json.dump(meta, open(os.path.join(OUT, key + ".json"), "w"), indent=1)
    print("A: %d frames %dx%d, %.1f s/frame" % (n, fw, fh, paint_s))
    return meta


# ------------------------------------------------------------------------------------------- method B
def export_b():
    sh, hem = D2.V["B"]["sh"], 240 - D2.V["B"]["leg"]
    parts = []
    t0 = time.time()
    for name in R.PARTS:
        if name == "moth":       # tiny; painted with the lantern layer
            continue
        only = {name, "moth"} if name == "lantern" else {name}
        c = R.forager_posed(R.REST, SCALE, only=only, size=R.ANIM_SIZE)
        rgb, a, e, nn = maps(c)
        if a.max() < 0.01:
            continue
        y0, y1, x0, x1 = bbox(a)
        sl = (slice(y0, y1), slice(x0, x1))
        d = os.path.join(OUT, "cutout")
        os.makedirs(d, exist_ok=True)
        Image.fromarray(np.dstack([u8(rgb[sl]), u8(a[sl])]), "RGBA").save(os.path.join(d, name + ".png"))
        Image.fromarray(nrm_img(nn[sl], a[sl]), "RGBA").save(os.path.join(d, name + "_n.png"))
        part = {"name": name, "size": [int(x1 - x0), int(y1 - y0)],
                "origin": [round(x0 - FOOT[0] * W.PX_PER_UNIT, 2), round(y0 - FOOT[1] * W.PX_PER_UNIT, 2)],
                "emission": False}
        if e.max() > 2 / 255:
            Image.fromarray(u8(e[sl]), "RGB").save(os.path.join(d, name + "_e.png"))
            glow(e[sl]).save(os.path.join(d, name + "_g.png"))
            part.update(emission=True)
        parts.append(part)
    paint_s = time.time() - t0
    rig = {   # pivots in 1x px relative to the foot, matching forager_rig.PosedCanvas.part()
        "barm": {"a": u2px((86, sh + 8)), "b": u2px((68, sh + 56))},
        "farm": {"a": u2px((139, sh + 8)), "b": u2px((153, sh + 42))},
        "leg0": {"top": u2px((101, hem - 4)), "low": u2px((99, 228))},
        "leg1": {"top": u2px((124, hem - 4)), "low": u2px((127, 228))},
        "hem": {"y0": u2px((112, sh + 40))[1], "y1": u2px((112, hem + 12))[1]},
        "scarf_y0": u2px((112, sh + 12))[1],
        "fhand": u2px((153, sh + 47)), "hook": u2px((192, sh - 44)),
    }
    walk = {"step_units_px": round(W.step_units() * W.PX_PER_UNIT, 3), "contact": W.CONTACT,
            "lift_px": round(W.LIFT * W.PX_PER_UNIT, 3), "cycle_ground_px": W.cycle_ground_px(),
            "px_per_unit": W.PX_PER_UNIT}
    meta = {"parts": parts, "rig": rig, "walk": walk, "glow_pad": GLOW_PAD, "glow_scale": 2,
            "paint_seconds_total": round(paint_s, 1),
            "note": "parts in paint order; each painted alone at rest (own outline, no cast shadows from other parts)"}
    json.dump(meta, open(os.path.join(OUT, "cutout.json"), "w"), indent=1)
    print("B: %d parts, %.1f s total" % (len(parts), paint_s))
    return meta


if __name__ == "__main__":
    if "--only-b" not in sys.argv:
        export_a()
    if "--only-a" not in sys.argv:
        export_b()
