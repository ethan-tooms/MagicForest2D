"""Parametric forager face rig (VX-1R Refinement 2, D-028).

Three face directions (A refined original, B more distinctive, C more painterly) share one
rig driven by action units (AUs): brow raise / inner lift / arch / pinch, upper-lid cover,
lower-lid (cheek) raise, gaze, pupil size, eye closure, mouth corners / opening / teeth / bite /
grit, cheek raise, jaw drop, head tilt / lean / turn / chin, hood-tip pose and hair flare.

Eyes are lid-shaped openings (no ellipse goggles), brows do most of the acting, the nose is a
real form, the mouth is asymmetric and keeps the gap tooth, warmth comes from skin temperature
(no blush circles). Body is the check-in A "B" body (D-030).

    head_fn = face.make_head("B")                  # plug into designs2.forager_front(head_fn=...)
    face.head_canvas("A", "curious", scale=3.0)    # head + shoulders only, for head sheets
"""
from __future__ import annotations

import math
import random

import numpy as np

from paintkit2 import Canvas, catmull, ellipse_pts, hexc, rough, tube_pts
from designs import PAL
import designs2 as D2

EXPRESSIONS = ["neutral", "curious", "startled", "skeptical", "worried", "determined", "amused", "pleased"]

# ----------------------------------------------------------------------------------------------
# Direction geometry (units are forager canvas units; face centre fc = (hx + 4, hy + 16) + drop)
# eye = (dx, dy, half-width, half-height, iris r); L is image-left (the character's right)
# ----------------------------------------------------------------------------------------------
DIRS = {
    "A": dict(name="Refined original", fx=27.0, fy=25.0, shape="oval", drop=0.0,
              eyeL=(-11.0, 0.0, 6.6, 4.6, 3.8), eyeR=(11.0, -0.5, 6.3, 4.4, 3.7),
              iris="#6a3e22", iris_glaze="#c8902a", white="#efe4d6", lid_w=1.55, lash=1, crease=0.35,
              socket=0.16, brow=("std", 2.4), brow_col="#4a1e22", nose="button", mouth_y=14.8, mouth_w=8.8,
              ink=1.0, wobble=0.0, plane_soft=0.9, plane_amt=0.30, freckles=11, warm=0.20),
    "B": dict(name="More distinctive", fx=28.5, fy=25.5, shape="heart", drop=2.0,
              eyeL=(-13.5, -1.6, 5.5, 4.9, 3.9), eyeR=(13.5, 1.0, 5.8, 3.3, 3.2),
              iris="#2a1612", iris_glaze="#5a3020", white="#e2d4c8", lid_w=1.85, lash=0, crease=0.0,
              socket=0.30, brow=("signature", 2.5), brow_col="#3e1a1c", nose="long", mouth_y=16.5, mouth_w=11.0,
              ink=1.3, wobble=0.45, plane_soft=0.35, plane_amt=0.42, freckles=16, warm=0.18),
    "C": dict(name="More painterly", fx=25.0, fy=26.5, shape="natural", drop=1.5, painterly=1,
              eyeL=(-10.0, 1.5, 5.3, 3.4, 3.0), eyeR=(10.2, 1.0, 5.1, 3.3, 2.95),
              iris="#5e4426", iris_glaze="#7a9a5a", white="#eadfd2", lid_w=1.2, lash=2, crease=0.8,
              socket=0.20, brow=("soft", 2.0), brow_col="#5a2a24", nose="soft", mouth_y=15.0, mouth_w=7.8,
              ink=0.45, wobble=0.15, plane_soft=2.2, plane_amt=0.22, freckles=9, warm=0.30),
}

# ----------------------------------------------------------------------------------------------
# Expression recipes (FACE_AND_FOREST_PLAN.md §5).  brow = (raise, inner, outer, arch, pinch)
# mouth: l/r corner offsets, up = upper-lip centre dy, open = lower-lip gap, teeth 0..1,
#        cx = sideways shift, kind = line | pressed | wavy | bite | grit | open
# ----------------------------------------------------------------------------------------------
EX = {
    "neutral": dict(browL=(0, 0, 0, 0, 0), browR=(0.4, 0, -0.3, 0, 0), lid=(0.38, 0.40), low=(0.1, 0.1), gaze=(0.4, 0.4),
                    mouth=dict(l=(-1, 0.2), r=(1, -1.3), up=0, open=0, kind="line"), tip=-0.10),
    "curious": dict(browL=(4.6, 0.6, 1.4, 1.2, 0), browR=(0.2, -0.2, 0, 0, 0), lid=(0.05, 0.38), low=(0.0, 0.15),
                    gaze=(-2.0, -0.2), pupil=1.1, mouth=dict(l=(5.2, 0.4), r=(-4.2, 0.0), up=-0.8, open=2.6, cx=3.0, kind="pucker"),
                    tilt=-0.15, hdx=-2.0, hdy=1.0, turn=-0.4, tip=0.22),
    "startled": dict(browL=(4.6, 0.8, -0.6, 1.8, 0), browR=(4.4, 0.8, -0.6, 1.8, 0), lid=(-0.22, -0.2), low=(0.0, 0.0),
                     gaze=(0, 0), pupil=0.55, mouth=dict(l=(5.6, 1.4), r=(-5.6, 1.4), up=-0.8, open=6.5, kind="open", teeth=0.25),
                     jaw=3.2, tilt=0.03, hdx=1.0, hdy=-2.4, tip=0.30, hair=1.0),
    "skeptical": dict(browL=(-1.6, -1.4, 0.2, -0.3, 0.6), browR=(3.0, 0.4, 0.6, 1.0, 0), lid=(0.58, 0.48), low=(0.35, 0.25),
                      gaze=(2.4, 0.3), mouth=dict(l=(4.0, 0.6), r=(0.5, -1.0), up=0, open=0, cx=2.4, kind="pressed"),
                      tilt=0.06, hdy=1.4, turn=0.45, chin=-1.0, tip=-0.04),
    "worried": dict(browL=(1.0, 3.6, -1.6, 0, 0.2), browR=(1.0, 3.6, -1.6, 0, 0.2), lid=(0.45, 0.45), low=(0.15, 0.15),
                    gaze=(-1.3, 1.6), mouth=dict(l=(1.6, 1.6), r=(-1.6, 1.2), up=0.4, open=0, kind="bite"),
                    tilt=-0.04, hdy=3.0, tip=-0.32, sweat=1, dimple=1),
    "determined": dict(browL=(-2.2, -2.8, 0.5, 0, 1.6), browR=(-2.2, -2.8, 0.5, 0, 1.6), lid=(0.52, 0.52), low=(0.38, 0.38),
                       gaze=(0, 0.1), pupil=0.9, mouth=dict(l=(1.0, 0.5), r=(-0.5, 0.3), up=0, open=0, kind="grit"),
                       hdx=1.0, hdy=-1.0, chin=1.2, tip=0.12),
    "amused": dict(browL=(1.8, 0.6, 0.2, 0.6, 0), browR=(1.2, 0.4, 0, 0.4, 0), lid=(0.40, 0.66), low=(0.55, 0.75),
                   gaze=(0.7, 0.2), mouth=dict(l=(-0.5, -1.0), r=(1.8, -4.8), up=-0.4, open=3.4, cx=1.0, kind="open", teeth=1.0),
                   cheek=1.0, tilt=0.07, hdy=-1.2, chin=0.8, tip=0.18),
    "pleased": dict(browL=(2.2, 1.2, -0.4, 0.5, 0), browR=(2.0, 1.2, -0.4, 0.5, 0), lid=(1, 1), low=(0.6, 0.6),
                    closed=True, gaze=(0, 0), mouth=dict(l=(-1.6, -3.0), r=(1.4, -3.4), up=0.6, open=2.0, kind="open", teeth=0.6),
                    cheek=1.0, tilt=0.11, hdx=1.0, tip=-0.02, sway=1),
}

SKIN = PAL["skin"]           # ("#f2c6a0", "#a8707a", "#fff0da")


def _wob(pts, amp, seed):
    if amp <= 0:
        return pts
    r = random.Random(seed)
    return [(x + (r.random() - 0.5) * amp, y + (r.random() - 0.5) * amp) for x, y in pts]


def _rot(pts, piv, a):
    cs, sn = math.cos(a), math.sin(a)
    return [(piv[0] + (x - piv[0]) * cs - (y - piv[1]) * sn, piv[1] + (x - piv[0]) * sn + (y - piv[1]) * cs) for x, y in pts]


def _tip_pose(tip, angle, sway):
    """Rotate the hood tip progressively from its root; sway adds a curl at the end."""
    out = [tip[0]]
    n = len(tip)
    piv = tip[0]
    for i in range(1, n):
        k = i / (n - 1)
        a = (angle * (0.35 + 0.9 * k) if angle < 0 else angle * 1.5 * k * k) + (0.25 * sway * k * k)
        x, y = _rot([tip[i]], piv, a)[0]
        if y < 8:  # soft clamp: a perked tip flattens against the canvas top instead of leaving it
            y = 8 - (8 - y) * 0.3
        out.append((x, y))
    return out


# ----------------------------------------------------------------------------------------------
# Head painter
# ----------------------------------------------------------------------------------------------
def make_head(direction, blink=0.0):
    def head_fn(c, v, B, ex, seed):
        paint_head(c, v, direction, ex, seed, blink)
    return head_fn


def with_blink(e, blink):
    """Blink layered on any expression: 0 open, ~0.5 half, 1 closed (relaxed lid, not the happy arc)."""
    if blink <= 0 or e.get("closed"):
        return e
    e = dict(e)
    if blink >= 1:
        e["closed"] = "rest"
    else:
        e["lid"] = tuple(cv + (1.0 - cv) * blink * 0.8 for cv in e["lid"])
        e["low"] = tuple(lv + (1.0 - lv) * blink * 0.25 for lv in e["low"])
    return e


def paint_head(c: Canvas, v, direction, ex, seed, blink=0.0):
    d = DIRS[direction]
    e = with_blink(EX[ex], blink)
    M = c.mask
    hx, hy, hrx, hry = v["head"]
    tilt = e.get("tilt", 0.0)
    hdx, hdy = e.get("hdx", 0.0), e.get("hdy", 0.0)
    pivot = (112, hy + hry + 4)

    def R(px, py):
        px, py = px + hdx, py + hdy
        dx, dy = px - pivot[0], py - pivot[1]
        cs, sn = math.cos(tilt), math.sin(tilt)
        return (pivot[0] + dx * cs - dy * sn, pivot[1] + dx * sn + dy * cs)

    def RP(pts):
        return [R(*p) for p in pts]

    rg = v["rough"]
    # ---- hood with acting tip
    body = [(hx - hrx * 1.04, hy + 6), (hx - hrx * 0.86, hy - hry * 0.7), (hx - hrx * 0.2, hy - hry * 1.02),
            (hx + hrx * 0.55, hy - hry * 0.86), (hx + hrx * 0.98, hy - hry * 0.1), (hx + hrx * 0.9, hy + hry * 0.62),
            (hx + hrx * 0.3, hy + hry * 0.98), (hx - hrx * 0.5, hy + hry * 0.96), (hx - hrx * 0.96, hy + hry * 0.55)]
    tip = _tip_pose(v["tip"], e.get("tip", 0.0), e.get("sway", 0))
    hood = c.union(M(RP(rough(catmull(body, True, 10), rg, 8, freq=4))), M(RP(tube_pts(tip, v["tipw"]))))
    c.paint2(hood, "cloth", base=PAL["hood"][0], shadow=PAL["hood"][1], light=PAL["hood"][2], thickness=26,
             bounce="#e09a6a", seed=seed + 50)
    c.line(RP([(112, hy - hry + 4), (109, hy - 20), (112, hy - 6)]), 0.9, color="#2b1636", alpha=0.5, clip=hood)
    for k in range(5):
        px_, py_ = R(110.5 - k * 0.3, hy - hry + 8 + k * 7)
        c.line([(px_ - 2, py_ - 1.2), (px_ + 2, py_ + 1.2)], 0.55, color="#e0b0e0", alpha=0.85, taper=(1, 1))
        c.line([(px_ - 2, py_ + 1.2), (px_ + 2, py_ - 1.2)], 0.55, color="#e0b0e0", alpha=0.85, taper=(1, 1))
    pt = M(RP(rough(ellipse_pts(hx + hrx * 0.62, hy - hry * 0.42, 8, 6.5, rot=0.4, seed=22), 0.6, 22)))
    c.paint2(pt, "cloth", base="#4e6a3a", shadow="#1e2a20", light="#8aa86a", thickness=3, cast=0.4, seed=seed + 55, detail=0.5)
    bx, by = v["bell"]
    # bell hangs from the tip end
    ex0, ey0 = tip[-1]
    bx, by = ex0, ey0 + 3
    bell = M(RP(catmull([(bx - 5, by - 1), (bx, by - 6), (bx + 5, by - 1), (bx + 5.5, by + 5), (bx - 5.5, by + 5)], True, 4)))
    c.paint2(bell, "metal", base=PAL["brass"][0], shadow=PAL["brass"][1], light=PAL["brass"][2], thickness=4, seed=seed + 51)
    c.dot(*R(bx, by + 5.5), 1.3, "#2a1a10", 1.0)

    fx, fy = d["fx"], d["fy"]
    jaw = e.get("jaw", 0.0)
    drop = d["drop"]
    opening = M(RP(rough(ellipse_pts(hx + 3, hy + 12 + drop * 0.5 + jaw * 0.4, fx + 6, fy + 5 + jaw * 0.5, seed=13), 0.8, 13)))
    c.paint2(opening, "cloth", base="#2a1530", shadow="#120818", light="#4a2a50", thickness=8, ink=0, cast=0, accents=0,
             rim=False, detail=0.3)

    # head turn: features slide sideways; chin: up (+) moves features up
    turn = e.get("turn", 0.0)
    chin = e.get("chin", 0.0)
    fc = (hx + 4 + turn * 2.2, hy + 16 + drop - chin * 1.2)
    ox = fc[0] - turn * 2.2   # outline stays put, features slide
    face = M(RP(rough(_face_outline(d, (ox, fc[1] + chin * 1.2), fx, fy, jaw), 0.5, 14)))
    c.paint2(face, "skin", base=SKIN[0], shadow="#9a6070", light=SKIN[2], thickness=16, cast=0.9, seed=seed + 52,
             bounce="#f08a6a", rim_amt=0.25, ink=d["ink"])
    _planes(c, d, e, face, fc, fx, fy, R, RP, ox)
    _hair(c, v, d, e, hx, hy, fx, fy, opening, RP, seed)
    lip = M(RP(rough(tube_pts([(hx - fx - 4, hy + 28), (hx - fx + 2, hy - 2), (hx + 3, hy - fy + 4),
                               (hx + fx + 4, hy - 2), (hx + fx + 10, hy + 26)], [4, 6, 7, 6, 4]), 0.6, 9)))
    c.paint2(lip, "cloth", base="#8a5498", shadow="#43234e", light="#c898c8", thickness=3, cast=0.6, seed=seed + 53, detail=0.5)
    _features(c, d, e, face, fc, R, RP, seed, direction)
    if d.get("painterly"):
        _painterly(c, face, seed)


def _painterly(c, face, seed):
    """C only: lose edges inside the face (Kuwahara patches blended in) and add broken-colour scumble."""
    from paintkit import blur, kuwahara
    ys, xs = np.nonzero(face > 0.01)
    p = int(2 * c.s)
    sl = (slice(max(0, ys.min() - p), ys.max() + p), slice(max(0, xs.min() - p), xs.max() + p))
    k = kuwahara(c.rgb[sl], max(1, int(round(0.7 * c.s))))
    a = (blur(face, 1.0 * c.s)[sl] * 0.55)[..., None]
    c.rgb[sl] = c.rgb[sl] * (1 - a) + k * a
    c.scumble(face, "#f4c0a8", 0.12, 1.6, 3.0, 0.8, seed=seed + 5)
    c.scumble(face, "#b07a9a", 0.08, 1.4, 2.6, 0.5, seed=seed + 6)


def _face_outline(d, fc, fx, fy, jaw):
    cx, cy = fc
    if d["shape"] == "oval":     # oval with a slightly squared jaw
        p = [(-1.0, -0.08), (-0.62, -0.92), (0.3, -1.0), (0.98, -0.4), (0.94, 0.42), (0.6, 0.84), (0.08, 1.0), (-0.52, 0.9), (-0.9, 0.52)]
    elif d["shape"] == "heart":  # wide cheekbones, narrow pointed chin
        p = [(-1.04, -0.12), (-0.72, -0.9), (0.25, -1.0), (1.0, -0.36), (1.04, 0.14), (0.62, 0.62), (0.14, 1.06), (-0.42, 0.72), (-0.94, 0.3)]
    else:                        # natural, soft jaw
        p = [(-1.0, -0.08), (-0.6, -0.9), (0.3, -1.0), (0.98, -0.4), (0.9, 0.5), (0.4, 0.92), (-0.12, 0.98), (-0.66, 0.8), (-0.95, 0.4)]
    pts = []
    for (a, b) in p:
        y = cy + b * fy + (jaw * max(0.0, b - 0.3) / 0.7 if b > 0.3 else 0)
        pts.append((cx + a * fx, y))
    return catmull(pts, True, 8)


def _planes(c, d, e, face, fc, fx, fy, R, RP, ox):
    """Painted cheek/jaw planes, hood shadow, skin temperature (no blush circles)."""
    M = c.mask
    cx, cy = fc
    cheek = e.get("cheek", 0.0)
    # shadow side (lantern is to the right of the image)
    sp = [(ox - fx * 1.2, cy - fy * 0.6), (ox - fx * 0.55, cy - fy * 0.45), (ox - fx * 0.48, cy + fy * 0.05),
          (ox - fx * 0.30, cy + fy * 0.55), (ox - fx * 0.05, cy + fy * 0.9), (ox - fx * 0.1, cy + fy * 1.5), (ox - fx * 1.3, cy + fy * 1.2)]
    if d["shape"] == "heart":
        sp[2] = (ox - fx * 0.62, cy + fy * 0.12)
    c.shade(M(RP(catmull(sp, True, 6))) * face, d["plane_amt"], "#6a4670", d["plane_soft"])
    # hood casts a shadow over the brow line
    c.shade(M(RP(ellipse_pts(cx - 2, cy - fy * 0.95, fx * 1.3, fy * 0.42, seed=3))) * face, 0.30, "#3a2040", 1.6)
    # lit cheek plane
    c.glaze(M(RP(ellipse_pts(cx + fx * 0.48, cy + fy * 0.22 - cheek * 2.5, fx * 0.3, fy * 0.22, rot=-0.3, seed=5))) * face,
            "#fff0d8", 0.16, 1.4, mode="mix")
    # skin temperature: warm broad band across nose and cheekbones (not circles), stronger when cheeks lift
    warm = d["warm"] + cheek * 0.08
    band = M(RP(catmull([(cx - fx * 0.85, cy + fy * 0.18 - cheek * 2), (cx, cy + fy * 0.05 - cheek * 2), (cx + fx * 0.85, cy + fy * 0.12 - cheek * 2),
                         (cx + fx * 0.7, cy + fy * 0.42 - cheek * 2), (cx, cy + fy * 0.35 - cheek * 2), (cx - fx * 0.7, cy + fy * 0.48 - cheek * 2)], True, 5)))
    c.glaze(band * face, "#e06a58", warm, 2.6, mode="mix")
    # lit chin form, so the lower face isn't an empty plane
    c.glaze(M(RP(ellipse_pts(cx + 1.5, cy + fy * 0.8 + e.get("jaw", 0) * 0.8, fx * 0.2, fy * 0.1, seed=7))) * face, "#fff0dc", 0.14, 1.0, mode="mix")
    # cool chin/jaw underside
    c.glaze(M(RP(ellipse_pts(cx - 1, cy + fy * 0.95 + e.get("jaw", 0), fx * 0.45, fy * 0.18, seed=6))) * face, "#8a6a9a", 0.18, 1.5, mode="mix")


def _hair(c, v, d, e, hx, hy, fx, fy, opening, RP, seed):
    M = c.mask
    fl = e.get("hair", 0.0)
    # fringe kept short so the brows sit on skin (they are the main actors); side locks stay long
    locks = [([(hx - 20, hy - 4), (hx - 21 - fl * 3, hy + 8), (hx - 27 - fl * 5, hy + 20 - fl * 3)], [10, 7, 0.5]),
             ([(hx - 2, hy - 11 - fl * 2), (hx - 9, hy - 7), (hx - 15, hy - 1)], [9, 6, 0.5]),
             ([(hx - 13, hy - 10), (hx - 4, hy - 5), (hx + 5, hy - 1.5), (hx + 11, hy + 0.5)], [9, 8, 5, 0.5]),
             ([(hx + 6, hy - 12 - fl * 2), (hx + 14, hy - 7), (hx + 20, hy - 1)], [10, 6, 0.5]),
             ([(hx + 26, hy - 3), (hx + 34 + fl * 3, hy + 10), (hx + 37 + fl * 5, hy + 22 - fl * 3)], [9, 6, 0.5])]
    for i, (path, w) in enumerate(locks):
        lk = M(RP(catmull(tube_pts(path, w, samples=10, cap=False), True, 2))) * opening
        c.paint2(lk, "hair", base=PAL["hair"][0], shadow=PAL["hair"][1], light=PAL["hair"][2], thickness=4, cast=0.7,
                 seed=seed + 60 + i, flow="contour", ink=d["ink"])
        c.stroke(RP([(x - 2, y) for x, y in path[:2]]), 1.3, PAL["hair"][2], 0.5, clip=lk)
    strays = [[(hx - fx - 6, hy + 4), (hx - fx - 12 - fl * 4, hy + 2 - fl * 4), (hx - fx - 16 - fl * 5, hy + 8 - fl * 6)],
              [(hx + fx + 8, hy + 2), (hx + fx + 14 + fl * 4, hy - 2 - fl * 4), (hx + fx + 17 + fl * 5, hy + 4 - fl * 6)]]
    for path in []:  # side strays removed: at 1x they read as extra brows
        c.stroke(RP(path), 2.2, PAL["hair"][0], 1.0, taper=(1, 0.8, 0.1))


# ----------------------------------------------------------------------------------------------
# Features
# ----------------------------------------------------------------------------------------------
def _features(c, d, e, face, fc, R, RP, seed, direction):
    cx, cy = fc
    eyes = []
    for side, key in ((-1, "eyeL"), (1, "eyeR")):
        dx, dy, w, h, ir = d[key]
        k = 0 if side < 0 else 1
        turn = e.get("turn", 0.0)
        # far eye narrows a little when turning
        far = (turn > 0 and side < 0) or (turn < 0 and side > 0)
        w2 = w * (1 - abs(turn) * 0.18 if far else 1)
        eyes.append((side, cx + dx, cy + dy, w2, h, ir, k))
    for side, x, y, w, h, ir, k in eyes:
        _socket(c, d, x, y, w, h, face, RP)
    for side, x, y, w, h, ir, k in eyes:
        _eye(c, d, e, side, x, y, w, h, ir, k, face, R, RP, seed)
    for side, x, y, w, h, ir, k in eyes:
        _brow(c, d, e, side, x, y, w, h, k, RP, seed)
    _nose(c, d, e, cx, cy, face, R, RP, seed)
    _mouth(c, d, e, cx, cy, face, R, RP, seed)
    _freckles(c, d, e, cx, cy, R)
    if e.get("sweat"):
        sx, sy = cx + d["fx"] * 0.82, cy - d["fy"] * 0.45
        drop = c.mask(RP(catmull([(sx, sy - 3.2), (sx + 1.8, sy + 0.6), (sx, sy + 2.0), (sx - 1.8, sy + 0.6)], True, 4)))
        c.flat(drop, "#cfe6ff", 0.9)
        c.ink_edge(drop, 0.4, color=hexc("#3a4a7a"))
        c.dot(*R(sx + 0.5, sy + 0.4), 0.5, "#ffffff", 1.0)


def _socket(c, d, x, y, w, h, face, RP):
    """Eye socket and brow shelf as painted forms (cool shadow above and at the inner corner)."""
    M = c.mask
    s = M(RP(ellipse_pts(x, y - h * 0.55, w * 1.35, h * 1.25, seed=int(x))))
    c.shade(s * face, d["socket"], "#5a3a6a", 1.6)
    c.glaze(M(RP(ellipse_pts(x, y + h * 1.05, w * 1.0, h * 0.42, seed=int(x) + 1))) * face, "#9a5a7a", 0.12, 1.2, mode="mix")


def _eye_curves(x, y, w, h, side, cover, low):
    """Upper and lower lid curves, inner corner -> outer corner.  side -1 = image-left eye."""
    inner = -side            # inner corner is toward the face centre
    hu = h * 1.25 * (1 - cover)
    hl = h * 0.78 * (1 - low)
    ix, ox = x + inner * w, x - inner * w
    upper = [(ix, y + 0.4), (x + inner * 0.35 * w, y - hu), (x - inner * 0.45 * w, y - hu * 0.86), (ox, y - 0.5)]
    lower = [(ox, y - 0.5), (x - inner * 0.2 * w, y + hl), (x + inner * 0.55 * w, y + hl * 0.7), (ix, y + 0.4)]
    return upper, lower, hu, hl


def _eye(c, d, e, side, x, y, w, h, ir, k, face, R, RP, seed):
    M = c.mask
    inner = -side
    ink = "#2a1220"
    lid_w = d["lid_w"]
    if e.get("closed") == "rest":
        # relaxed closed lid (blink): the lid line sags slightly, lashes point down, crease above
        lid = [(x + inner * w, y + 0.4), (x + inner * 0.3 * w, y + h * 0.32), (x - inner * 0.45 * w, y + h * 0.3), (x - inner * w * 1.05, y - 0.2)]
        lidf = M(RP(catmull(lid + [(x - inner * 0.5 * w, y - h * 0.9), (x + inner * 0.4 * w, y - h * 0.95)], True, 5)))
        c.glaze(lidf * face, "#d89a8a", 0.3, 0.7, mode="mix")
        c.stroke(RP(lid), lid_w * 1.1, ink, 1.0, taper=(0.3, 1.0, 1.0, 0.6))
        ox_, oy_ = lid[-1]
        for j in range(max(1, d["lash"])):
            c.stroke(RP([(ox_ + inner * (0.8 + j * 1.5), oy_ + 0.6 + j * 0.3), (ox_ - inner * (0.8 - j * 0.4), oy_ + 1.8 + j * 0.6)]), 0.55, ink, 0.85, taper=(1, 0.2))
        if d["crease"] > 0:
            c.stroke(RP([(px, py - h * 0.75 - d["crease"]) for px, py in lid[:-1]]), 0.5, "#8a4a5a", 0.4, taper=(0.1, 1, 0.2))
        return
    if e.get("closed"):
        # closed happy eye: an upward-arched lid with thickness, lashes at the outer end, cheek pushed up underneath
        arc = [(x + inner * w, y + 1.0), (x + inner * 0.3 * w, y - h * 0.55), (x - inner * 0.45 * w, y - h * 0.5), (x - inner * w * 1.05, y + 0.8)]
        c.stroke(RP(arc), lid_w * 1.25, ink, 1.0, taper=(0.35, 1.0, 1.0, 0.55))
        lidf = M(RP(catmull(arc + [(x - inner * 0.4 * w, y - h * 1.15), (x + inner * 0.4 * w, y - h * 1.2)], True, 5)))
        c.glaze(lidf * face, "#d08a80", 0.25, 0.8, mode="mix")
        ox_, oy_ = x - inner * w * 1.05, y + 0.8
        for j in range(1 + (d["lash"] > 0)):
            c.stroke(RP([(ox_ + inner * j * 1.2, oy_ - 0.2 - j * 0.6), (ox_ - inner * (1.6 + j * 0.4), oy_ + 0.6 - j * 1.4)]), 0.7, ink, 0.9, taper=(1, 0.2))
        c.stroke(RP([(x + inner * 0.7 * w, y + h * 0.75), (x, y + h * 0.95), (x - inner * 0.8 * w, y + h * 0.6)]), 0.9, "#fff0dc", 0.45, taper=(0.2, 1, 0.2))
        return
    cover = e["lid"][k]
    low = e["low"][k]
    upper, lower, hu, hl = _eye_curves(x, y, w, h, side, cover, low)
    opening = M(RP(catmull(upper + lower[1:-1], True, 6)))
    opening = opening * face
    c.flat(opening, d["white"], 1.0)
    c.shade(M(RP(ellipse_pts(x, y - h * 0.9, w * 1.3, h * 0.9, seed=7))) * opening, 0.45, "#6a5a7a", 0.9)   # lid shadow on the white
    gx, gy = e.get("gaze", (0, 0))
    ps = e.get("pupil", 1.0)
    ixc, iyc = x + gx, y + gy + 0.3
    iris = M(RP(ellipse_pts(ixc, iyc, ir, ir * 1.02, seed=k + 3))) * opening
    c.flat(iris, d["iris"], 1.0)
    c.glaze(iris * M(RP(ellipse_pts(ixc + 0.3, iyc + ir * 0.45, ir * 0.8, ir * 0.55, seed=4))), d["iris_glaze"], 0.55, 0.5, mode="mix")
    pup = M(RP(ellipse_pts(ixc, iyc + 0.2, ir * 0.46 * ps, ir * 0.48 * ps, seed=k + 5))) * opening
    c.flat(pup, "#0e0810", 1.0)
    c.shade(M(RP(ellipse_pts(x, y - hu, w * 1.2, ir * 0.75, seed=8))) * iris, 0.6, "#1a1020", 0.6)          # upper lid shade on iris
    c.dot(*R(ixc + ir * 0.38, iyc - ir * 0.36), max(0.45, ir * 0.2), "#fffaf0", 0.95)                       # small off-centre catchlight
    # upper lid: painted thickness above the line, then a heavy tapered lid line (thicker to the outer corner)
    lid_top = [(px, py - 1.6 - d["crease"] * 0.6) for px, py in upper]
    lidm = M(RP(catmull(upper + lid_top[::-1], True, 5))) * face
    c.glaze(lidm, "#d4907e", 0.32, 0.6, mode="mix")
    c.stroke(RP(_wob(upper, d["wobble"], seed + k)), lid_w, ink, 1.0, taper=(0.35, 0.8, 1.0, 0.7))
    ox_, oy_ = upper[-1]
    if d["lash"]:
        for j in range(d["lash"]):
            c.stroke(RP([(ox_ + inner * (0.6 + j * 1.4), oy_ - 0.2 - j * 0.5), (ox_ - inner * (1.5 - j * 0.2), oy_ - 0.9 - j * 1.1)]),
                     0.6, ink, 0.9, taper=(1, 0.15))
    if d["crease"] > 0 and cover < 0.9:
        cr = [(px, py - 1.8 - d["crease"] - (1.2 if cover < 0 else 0)) for px, py in upper[:-1]]
        c.stroke(RP(cr), 0.55, "#8a4a5a", 0.35 + d["crease"] * 0.3, taper=(0.1, 1.0, 0.2))
    # lower lid: lost-and-found, only the outer half
    lw = 0.55 if d["ink"] < 0.8 else 0.7
    c.stroke(RP(lower[:3]), lw, "#6a3040", 0.55, taper=(0.6, 1.0, 0.1))
    if low > 0.4:  # cheek pushes up: a lit bulge under the eye and a soft crease
        c.stroke(RP([(x - inner * w * 0.9, y + hl + 1.6), (x, y + hl + 2.4), (x + inner * w * 0.8, y + hl + 1.4)]), 1.2, "#fff0dc", 0.4,
                 taper=(0.2, 1, 0.2))
        c.stroke(RP([(x - inner * w * 0.8, y + hl + 3.4), (x, y + hl + 3.9), (x + inner * w * 0.5, y + hl + 3.0)]), 0.45, "#9a5a6a", 0.45,
                 taper=(0.2, 1, 0.2))
    if d["ink"] > 1.1:  # B: dark tired socket ring
        c.stroke(RP([(x - inner * w * 1.05, y + 0.6), (x - inner * 0.1 * w, y + hl + 1.5), (x + inner * w * 0.9, y + hl * 0.6 + 0.8)]), 0.9,
                 "#6a3a5a", 0.45, taper=(0.2, 1, 0.3))


def _brow(c, d, e, side, x, y, w, h, k, RP, seed):
    inner = -side
    rz, inn, out, arch, pinch = e["browL" if side < 0 else "browR"]
    base = h + 3.4
    pi = (x + inner * (w * 0.95 + pinch), y - base + 0.4 - inn - rz)
    pm = (x + inner * 0.05 * w, y - base - 1.4 - rz - arch - (inn + out) * 0.35)
    po = (x - inner * w * 1.2, y - base + 0.6 - out - rz)
    pts = [pi, pm, po]
    kind, bw = d["brow"]
    col = d["brow_col"]
    if kind == "std":
        c.stroke(RP(pts), bw, col, 1.0, taper=(0.75, 1.0, 0.25))
        c.stroke(RP([(px, py - 0.4) for px, py in pts[:2]]), bw * 0.35, "#8a4a3a", 0.5, taper=(0.3, 1, 0.3))
    elif kind == "signature":
        if side < 0:   # bushy, unruly
            c.stroke(RP(_wob(pts, 0.6, seed)), bw * 1.45, col, 1.0, taper=(0.85, 1.0, 0.45))
            r = random.Random(seed + 9)
            for j in range(7):
                t = j / 6
                bx_ = pi[0] + (po[0] - pi[0]) * t
                by_ = pi[1] + (po[1] - pi[1]) * t - math.sin(t * math.pi) * (pi[1] - pm[1] + 1.2)
                c.stroke(RP([(bx_, by_ + 1.0), (bx_ - inner * (0.8 + r.random()), by_ - 1.6 - r.random())]), 0.7, col, 0.95, taper=(1, 0.2))
        else:          # a nick (scar gap) a third of the way out
            a = pts[0]
            b = ((pm[0] + pi[0]) / 2, (pm[1] + pi[1]) / 2)
            b2 = (b[0] - inner * 1.6, b[1] - 0.4)
            c.stroke(RP([a, b]), bw, col, 1.0, taper=(0.8, 1.0, 0.7))
            c.stroke(RP([b2, pm, po]), bw * 0.95, col, 1.0, taper=(0.8, 1.0, 0.2))
    else:  # soft painterly
        c.stroke(RP(pts), bw * 1.6, col, 0.35, taper=(0.6, 1.0, 0.3))
        c.stroke(RP(pts), bw * 0.9, col, 0.85, taper=(0.7, 1.0, 0.2))
        r = random.Random(seed + 11)
        for j in range(5):
            t = 0.1 + j * 0.17
            bx_ = pi[0] + (po[0] - pi[0]) * t
            by_ = pi[1] + (po[1] - pi[1]) * t - math.sin(t * math.pi) * (pi[1] - pm[1] + 1)
            c.stroke(RP([(bx_, by_ + 0.6), (bx_ - inner * (1.2 + r.random()), by_ - 0.6)]), 0.45, "#8a4a3a", 0.6, taper=(1, 0.2))


def _nose(c, d, e, cx, cy, face, R, RP, seed):
    M = c.mask
    kind = d["nose"]
    if kind == "button":
        c.glaze(M(RP(tube_pts([(cx - 1.4, cy - 3), (cx - 2.4, cy + 5.5)], [2.2, 2.6]))) * face, "#a8687a", 0.35, 0.9, mode="mix")
        tipm = M(RP(ellipse_pts(cx + 0.6, cy + 7.4, 3.6, 2.9, seed=5)))
        c.paint2(tipm, "skin", base="#f0b896", shadow="#a8687a", light="#fff0dc", thickness=4, cast=0.6, accents=0, detail=0,
                 ink=0.55, rim=False)
        c.glaze(tipm, "#e8705a", 0.25, 0.8, mode="mix")
        c.shade(M(RP(ellipse_pts(cx - 0.4, cy + 10.6, 4.0, 1.3, seed=6))) * face, 0.35, "#6a3a4a", 0.7)
        c.dot(*R(cx - 1.4, cy + 8.7), 0.75, "#5a2430", 0.9)
        c.dot(*R(cx + 2.3, cy + 8.9), 0.55, "#5a2430", 0.6)
        c.dot(*R(cx + 1.6, cy + 6.5), 0.75, "#fff6e8", 0.8)
    elif kind == "long":
        # long, slightly upturned, bulbous rosy-tipped nose: the B signature
        nose = M(RP(rough(catmull([(cx - 1.4, cy - 4.5), (cx + 1.2, cy - 4.5), (cx + 2.2, cy + 1.5), (cx + 5.6, cy + 5.2),
                                   (cx + 7.6, cy + 8.6), (cx + 6.2, cy + 12.2), (cx + 2.6, cy + 13.4), (cx - 1.0, cy + 12.6),
                                   (cx - 2.8, cy + 10.0), (cx - 2.0, cy + 4.0)], True, 6), 0.25, 5)))
        bulb = M(RP(ellipse_pts(cx + 3.2, cy + 9.6, 4.6, 3.6, rot=-0.35, seed=5))) * nose
        c.paint2(nose, "skin", base="#f0b490", shadow="#a0607a", light="#fff0dc", thickness=6, cast=1.0, accents=0, detail=0,
                 ink=0.7, rim_amt=0.3)
        c.glaze(M(RP(tube_pts([(cx - 1.6, cy - 3), (cx - 1.4, cy + 6)], [1.6, 2.2]))) * nose, "#a0607a", 0.35, 0.5, mode="mix")
        c.glaze(bulb, "#e05a4a", 0.42, 1.0, mode="mix")
        c.dot(*R(cx + 0.8, cy + 11.4), 0.9, "#4a1a26", 0.95)
        c.dot(*R(cx + 5.0, cy + 11.4), 0.6, "#4a1a26", 0.6)
        c.dot(*R(cx + 5.2, cy + 7.4), 0.9, "#fff6e8", 0.85)
    else:
        c.glaze(M(RP(tube_pts([(cx - 1.2, cy - 3), (cx - 2.0, cy + 5.6)], [2.4, 2.8]))) * face, "#a8707a", 0.32, 1.3, mode="mix")
        c.glaze(M(RP(ellipse_pts(cx + 0.7, cy + 7.0, 2.6, 2.0, seed=5))) * face, "#fff0dc", 0.38, 0.9, mode="mix")
        c.glaze(M(RP(ellipse_pts(cx + 0.2, cy + 7.6, 3.4, 2.4, seed=6))) * face, "#e07a60", 0.28, 1.0, mode="mix")
        c.shade(M(RP(ellipse_pts(cx - 0.6, cy + 9.6, 3.8, 1.3, seed=7))) * face, 0.45, "#6a3a4a", 0.8)
        c.shade(M(RP(tube_pts([(cx - 2.4, cy + 1), (cx - 3.0, cy + 7.5)], [1.4, 2.0]))) * face, 0.3, "#6a3a5a", 0.7)
        c.dot(*R(cx - 1.1, cy + 8.5), 0.8, "#6a2a38", 0.8)
        c.dot(*R(cx + 2.0, cy + 8.6), 0.5, "#6a2a38", 0.45)
        c.stroke(RP([(cx - 2.6, cy + 6.8), (cx - 2.8, cy + 8.2), (cx - 1.6, cy + 9.0)]), 0.5, "#8a4a5a", 0.5, taper=(0.2, 1, 0.3))


def _mouth(c, d, e, cx, cy, face, R, RP, seed):
    M = c.mask
    m = e["mouth"]
    kind = m["kind"]
    W = d["mouth_w"]
    mx = cx + m.get("cx", 0.0) + (1.0 if d["nose"] == "long" else 0.0)
    my = cy + d["mouth_y"]
    lc = (mx - W + m["l"][0], my + m["l"][1])
    rc = (mx + W + m["r"][0], my + m["r"][1])
    midx = (lc[0] + rc[0]) / 2
    up = my + m.get("up", 0.0) + (lc[1] + rc[1] - 2 * my) * 0.25
    ink = "#3a1220"
    lw = 1.0 + 0.25 * (d["ink"] > 1.1)
    if d["ink"] < 0.8:
        lw = 0.8
    lip_col = "#c0686a"
    # lower-lip light and shadow below (form, not outline)
    lo_y = up + max(m.get("open", 0), 0)
    c.glaze(M(RP(ellipse_pts(midx + 0.5, lo_y + 2.2, W * 0.42, 1.2, seed=3))) * face, "#fff0dc", 0.25, 0.6, mode="mix")
    c.shade(M(RP(ellipse_pts(midx, lo_y + 4.2, W * 0.4, 1.4, seed=4))) * face, 0.22, "#6a3a5a", 0.8)
    if kind in ("line", "pressed", "wavy", "bite", "grit"):
        if kind == "line":
            pts = [lc, (midx - W * 0.3, up + 0.5), (midx + W * 0.35, up + 0.1), rc]
            c.stroke(RP(_wob(pts, d["wobble"], seed)), lw, ink, 1.0, taper=(0.25, 1.0, 0.8, 0.4))
            c.stroke(RP([rc, (rc[0] + 1.4, rc[1] - 1.2)]), 0.6, ink, 0.7, taper=(1, 0.2))          # one-sided curl
            c.glaze(M(RP(ellipse_pts(midx, up - 1.0, W * 0.55, 1.0, seed=5))) * face, lip_col, 0.22, 0.5, mode="mix")
        elif kind == "pressed":
            pts = [lc, (midx - W * 0.2, up + 0.2), (midx + W * 0.3, up - 0.2), rc]
            c.stroke(RP(pts), lw * 1.45, ink, 1.0, taper=(0.5, 1.0, 1.0, 0.6))
            for corner, s in ((lc, -1), (rc, 1)):
                c.stroke(RP([(corner[0] + s * 0.3, corner[1] - 1.2), (corner[0] + s * 0.6, corner[1] + 1.0)]), 0.6, ink, 0.6, taper=(0.3, 1, 0.3))
            c.shade(M(RP(ellipse_pts(midx, up + 2.0, W * 0.35, 1.1, seed=6))) * face, 0.2, "#6a3a5a", 0.6)   # tight chin
        elif kind == "bite":
            pts = [lc, (midx - W * 0.45, up + 0.9), (midx - W * 0.1, up - 0.3), (midx + W * 0.3, up + 0.7), rc]
            c.stroke(RP(pts), lw, ink, 1.0, taper=(0.3, 1.0, 1.0, 1.0, 0.4))
            teeth = M(RP([(midx - 2.2, up + 0.2), (midx + 1.2, up - 0.1), (midx + 1.1, up + 1.2), (midx - 2.0, up + 1.3)]))
            c.flat(teeth, "#f6ece0", 1.0)
            c.stroke(RP([(midx - 0.5, up + 0.1), (midx - 0.5, up + 1.25)]), 0.4, ink, 0.8, taper=(1, 1))      # gap tooth
            c.stroke(RP([(midx - 2.8, up + 2.0), (midx + 1.6, up + 1.8)]), 0.5, "#8a3a4a", 0.7, taper=(0.3, 1, 0.3))
            c.glaze(M(RP(ellipse_pts(midx - 0.4, up + 2.8, 3.2, 1.0, seed=7))) * face, "#d86a6a", 0.35, 0.4, mode="mix")
        elif kind == "grit":
            pts = [lc, (midx - W * 0.25, up + 0.3), (midx + W * 0.2, up), rc]
            c.stroke(RP(pts), lw * 1.2, ink, 1.0, taper=(0.5, 1.0, 1.0, 0.5))
            # teeth gritted on one side (the right)
            gl, gr = midx + W * 0.05, rc[0] - 0.8
            gl = midx - W * 0.25
            slit = M(RP(catmull([(gl, up - 0.1), ((gl + gr) / 2, up - 1.5), (gr, rc[1] - 0.8), ((gl + gr) / 2, up + 2.0)], True, 4)))
            c.flat(slit, "#f2e6da", 1.0)
            for t in (0.25, 0.5, 0.75):
                xx = gl + (gr - gl) * t
                c.stroke(RP([(xx, up - 1.3), (xx, up + 1.7)]), 0.4, ink, 0.8, taper=(1, 1))
            c.stroke(RP([(gl, up + 0.15), (gr, rc[1] - 0.3)]), 0.35, "#8a6a6a", 0.6, taper=(1, 1))
            c.ink_edge(slit, 0.5, color=hexc(ink))
        if e.get("dimple"):
            c.stroke(RP([(midx - 1.6, up + 5.0), (midx, up + 5.6), (midx + 1.6, up + 5.0)]), 0.5, "#8a4a5a", 0.5, taper=(0.2, 1, 0.2))
        return
    # open shapes: pucker / open
    op = m.get("open", 0.0)
    if kind == "pucker":
        mo = M(RP(rough(ellipse_pts(midx, up + op * 0.5, (rc[0] - lc[0]) / 2, op * 0.55 + 0.6, seed=9), 0.25, 9)))
        c.flat(mo, "#4a1424", 1.0)
        c.ink_edge(mo, 0.55 * max(d["ink"], 0.6), color=hexc(ink))
        ring = M(RP(ellipse_pts(midx, up + op * 0.5, (rc[0] - lc[0]) / 2 + 1.6, op * 0.55 + 2.0, seed=10))) * (1 - mo)
        c.glaze(ring * face, lip_col, 0.35, 0.5, mode="mix")
        c.stroke(RP([(rc[0] + 1.0, up - 0.5), (rc[0] + 2.6, up - 1.6)]), 0.5, ink, 0.6, taper=(1, 0.2))
        return
    lo = up + op
    sag = (rc[0] - lc[0]) * 0.08
    # smiles: corners up and the lower lip curves down; open "O": rounder
    pts = [lc, (lc[0] + (midx - lc[0]) * 0.5, up - 0.3), (midx, up - 0.1 + 0.15 * (lc[1] + rc[1] - 2 * my)),
           (rc[0] - (rc[0] - midx) * 0.45, up - 0.3), rc,
           (rc[0] - (rc[0] - midx) * 0.4, lo + sag * 0.6), (midx, lo + sag), (lc[0] + (midx - lc[0]) * 0.45, lo + sag * 0.7)]
    mo = M(RP(rough(catmull(pts, True, 6), 0.2 + d["wobble"] * 0.4, seed + 9)))
    c.flat(mo, "#4a1424", 1.0)
    c.glaze(mo * M(RP(ellipse_pts(midx + 0.5, lo + sag - 0.5, (rc[0] - lc[0]) * 0.3, op * 0.35 + 0.4, seed=11))), "#c04a58", 0.75, 0.4, mode="mix")
    t = m.get("teeth", 0.0)
    if t > 0:
        band = M(RP([(lc[0] - 2, up - 3), (rc[0] + 2, rc[1] - 3), (rc[0] + 2, up + 0.2 + t * 1.0), (lc[0] - 2, up + 0.2 + t * 1.0)])) * mo
        c.flat(band, "#f6ece0", 1.0)
        c.shade(band * M(RP(ellipse_pts(midx, up - 1.2, W * 1.2, 1.4, seed=12))), 0.25, "#8a6a7a", 0.4)
        gxp = midx - 0.6                                       # the gap tooth signature
        c.stroke(RP([(gxp, up - 0.6), (gxp + 0.1, up + 0.2 + t * 1.0)]), 0.5, "#2a0a14", 1.0, taper=(1, 1))
    c.ink_edge(mo, 0.6 * max(d["ink"], 0.55), color=hexc(ink))
    c.stroke(RP(pts[:5]), lw * 0.9, ink, 0.9, taper=(0.3, 1.0, 0.9, 1.0, 0.3))     # upper lip line
    if e.get("cheek", 0) > 0:                                                       # smile folds
        for corner, s in ((lc, -1), (rc, 1)):
            c.stroke(RP([(corner[0] + s * 0.6, corner[1] - 3.2), (corner[0] + s * 1.7, corner[1] - 0.6), (corner[0] + s * 0.9, corner[1] + 1.4)]),
                     0.55, "#8a4a5a", 0.5, taper=(0.2, 1, 0.2))


def _freckles(c, d, e, cx, cy, R):
    rnd = random.Random(4)
    cheek = e.get("cheek", 0.0)
    for _ in range(d["freckles"]):
        fx_ = cx - d["fx"] * 0.75 + rnd.random() * d["fx"] * 1.5
        fy_ = cy + d["fy"] * 0.12 + rnd.random() * d["fy"] * 0.24 - cheek * 2
        if abs(fx_ - cx) < 3.5:
            continue
        c.dot(*R(fx_, fy_), 0.45 + rnd.random() * 0.3, "#a8604a", 0.55 if d["ink"] < 0.8 else 0.75)


# ----------------------------------------------------------------------------------------------
# Renderers
# ----------------------------------------------------------------------------------------------
HEAD_BOX = (8, 0, 196, 140)
HEAD_BOX_BACK = (28, 0, 216, 140)   # units: x0, y0, x1, y1 of the head-sheet crop


def forager(direction, expression, scale=2.0, seed=11, blink=0.0):
    return D2.forager_front("B", scale, expression, seed, head_fn=make_head(direction, blink))


def head_canvas(direction, expression, scale=3.0, seed=11, blink=0.0):
    """Head + shoulders only, for enlarged head sheets."""
    v = D2.V["B"]
    c = Canvas(236, 150, scale, seed=seed)
    M = c.mask
    sh = v["sh"]
    cloak = M(rough(catmull([(70, sh + 2), (112, sh - 8), (154, sh + 2), (176, 150), (48, 150)], True, 8), 1.2, 9))
    c.paint2(cloak, "cloth", base=PAL["cloak"][0], shadow=PAL["cloak"][1], light=PAL["cloak"][2], thickness=20,
             flow="angle", flow_angle=90, bounce="#e09a6a", seed=seed + 9)
    wrap = M(rough(tube_pts([(82, sh + 3), (100, sh + 12), (122, sh + 13), (144, sh + 3)], [14, 16, 15, 13]), 0.7, 5))
    c.paint2(wrap, "wool", base=PAL["scarf"][0], shadow=PAL["scarf"][1], light=PAL["scarf"][2], thickness=7,
             flow="angle", flow_angle=10, seed=seed + 17)
    paint_head(c, v, direction, expression, seed, blink)
    c.silhouette(1.5)
    c.finish(grain=0.05, paper=0.06)
    return c


def head_back_canvas(scale=3.0, seed=11, tip=-0.10):
    """Back of the head and shoulders (seen walking away): hood from behind, tip drooping to the other side."""
    v = D2.V["B"]
    c = Canvas(236, 150, scale, seed=seed)
    M = c.mask
    hx, hy, hrx, hry = v["head"]
    MX = lambda pts: [(224 - x, y) for x, y in pts]
    sh = v["sh"]
    cloak = M(rough(catmull([(70, sh + 2), (112, sh - 8), (154, sh + 2), (176, 150), (48, 150)], True, 8), 1.2, 9))
    c.paint2(cloak, "cloth", base=PAL["cloak"][0], shadow=PAL["cloak"][1], light=PAL["cloak"][2], thickness=20,
             flow="angle", flow_angle=90, bounce="#e09a6a", seed=seed + 9)
    c.line([(112, sh + 4), (113, 150)], 0.9, color="#101a2a", alpha=0.5, clip=cloak)
    body = [(hx - hrx * 1.04, hy + 6), (hx - hrx * 0.86, hy - hry * 0.7), (hx - hrx * 0.2, hy - hry * 1.02),
            (hx + hrx * 0.55, hy - hry * 0.86), (hx + hrx * 0.98, hy - hry * 0.1), (hx + hrx * 0.9, hy + hry * 0.62),
            (hx + hrx * 0.4, hy + hry * 0.86), (hx - hrx * 0.5, hy + hry * 0.84), (hx - hrx * 0.96, hy + hry * 0.5)]
    tp = _tip_pose(v["tip"], tip, 0)
    hood = c.union(M(MX(rough(catmull(body, True, 10), v["rough"], 8, freq=4))), M(MX(tube_pts(tp, v["tipw"]))))
    c.paint2(hood, "cloth", base=PAL["hood"][0], shadow=PAL["hood"][1], light=PAL["hood"][2], thickness=28,
             bounce="#e09a6a", seed=seed + 50)
    # centre-back seam with cross-stitches, two darts, the bell
    c.line(MX([(112, hy - hry + 4), (111, hy), (112, hy + hry * 0.84)]), 1.0, color="#2b1636", alpha=0.6, clip=hood)
    for k in range(8):
        px_, py_ = 224 - (111.5 - k * 0.1), hy - hry + 8 + k * 9
        c.line([(px_ - 2, py_ - 1.2), (px_ + 2, py_ + 1.2)], 0.55, color="#e0b0e0", alpha=0.85, taper=(1, 1))
        c.line([(px_ - 2, py_ + 1.2), (px_ + 2, py_ - 1.2)], 0.55, color="#e0b0e0", alpha=0.85, taper=(1, 1))
    for path in ([(92, hy + hry * 0.95), (96, hy + 18)], [(134, hy + hry * 0.95), (130, hy + 20)]):
        c.line(path, 0.8, color="#2b1636", alpha=0.45, clip=hood)
    patch = M(MX(rough(ellipse_pts(hx - hrx * 0.5, hy + hry * 0.2, 9, 7, rot=-0.3, seed=24), 0.6, 24)))
    c.paint2(patch, "cloth", base="#b48a3c", shadow="#5a3a22", light="#e8c070", thickness=3, cast=0.4, seed=seed + 56, detail=0.5)
    for k in range(6):
        a = k / 6 * math.tau
        px_, py_ = 224 - (hx - hrx * 0.5), hy + hry * 0.2
        c.line([(px_ + math.cos(a) * 8.5, py_ + math.sin(a) * 6.5), (px_ + math.cos(a) * 10.5, py_ + math.sin(a) * 8.5)],
               0.5, color="#f2e4c0", alpha=0.9, taper=(1, 1))
    ex0, ey0 = MX([tp[-1]])[0]
    bell = M(catmull([(ex0 - 5, ey0 + 2), (ex0, ey0 - 3), (ex0 + 5, ey0 + 2), (ex0 + 5.5, ey0 + 8), (ex0 - 5.5, ey0 + 8)], True, 4))
    c.paint2(bell, "metal", base=PAL["brass"][0], shadow=PAL["brass"][1], light=PAL["brass"][2], thickness=4, seed=seed + 51)
    c.dot(ex0, ey0 + 8.5, 1.3, "#2a1a10", 1.0)
    wrap = M(rough(tube_pts([(84, sh - 2), (104, sh + 4), (124, sh + 4), (142, sh - 2)], [13, 14, 14, 12]), 0.7, 5))
    c.paint2(wrap, "wool", base=PAL["scarf"][0], shadow=PAL["scarf"][1], light=PAL["scarf"][2], thickness=7,
             flow="angle", flow_angle=10, seed=seed + 17)
    knot = M(rough(ellipse_pts(122, sh + 5, 6.5, 5.5, seed=3), 0.5, 3))
    c.paint2(knot, "wool", base=PAL["scarf"][0], shadow=PAL["scarf"][1], light=PAL["scarf"][2], thickness=5, seed=seed + 18)
    for path in ([(120, sh + 9), (117, sh + 26), (119, sh + 40)], [(125, sh + 9), (130, sh + 24), (131, sh + 34)]):
        c.paint2(M(rough(tube_pts(path, [7, 6, 5]), 0.4, 4)), "wool", base=PAL["scarf"][0], shadow=PAL["scarf"][1],
                 light=PAL["scarf"][2], thickness=4, seed=seed + 19)
    c.silhouette(1.5)
    c.finish(grain=0.05, paper=0.06)
    return c
