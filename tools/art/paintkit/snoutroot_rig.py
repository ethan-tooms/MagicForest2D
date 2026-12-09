"""FS-7: posable snoutroot painter (D-034 method, D-040 views).

`snoutroot(view, P)` is designs2.snoutroot (variant B, the approved design) with pose controls and a view turn.
At view "W" and the rest pose it reproduces the approved still pixel for pixel (check: python snoutroot_rig.py --check).

Views (the still faces west; E / SE / NE are mirrors in game):
  W   side-on (the approved painting)
  SW  3/4 front: the body is turned ~40 deg about the vertical, head toward the camera, both eyes showing
  NW  3/4 back: head away, crop and tail toward the camera, no face
The turn is a ground-plane rotation of every design point (x along the body, z across it: + = the near side),
with depth shown at the iso ratio (0.5); the draw order is per view.

Pose (all default 0, i.e. the still):
  lift      body up (-) / down (+), design px          hunch   extra back hunch, px
  low       alert crouch (0..1 -> 4 px lower, as designs2 "alert")
  legs      {name: (dx, lift)} foot offset along the body and up off the ground, for "fh" "ff" "nh" "nf"
            (far hind, far front, near hind, near front)
  feel      feeler spread (+ = wider)                  twitch  feeler rotation, rad
  snout     snout tip dip (+ = down), px                tendril 0..1 crop sprouts lie -> rise (alert)
  ear       0..1 ears flat -> up (alert)                eye     0 normal, 1 wide (alert)
  tail      tail swing, rad                            sink    0..1 burrowed (body below a soil lip)
"""
from __future__ import annotations

import math
import random
import sys

import numpy as np

from paintkit2 import Canvas, catmull, ellipse_pts, hexc, rough, tube_pts
from designs import PAL
from designs2 import SNOUT_SIZE, SNOUT_FOOT, SV, HIDE

VIEWS = ("W", "SW", "NW")
YAW = {"W": 0.0, "SW": math.radians(-35), "NW": math.radians(35)}
DEPTH = 0.38        # ground depth -> screen y (a little under the iso 0.5, so the turned body doesn't look reared up)
SHIFT = {"W": 0.0, "SW": 3.0, "NW": 5.0}   # keep every view inside the shared 220 x 160 canvas (same grain)
CX = 120.0          # turn axis (design x), the body's middle
# One canvas for every animation frame (like the forager's R.ANIM_SIZE): the approved 220 x 160 plus headroom for the
# raised ears and feelers and the turned views' feet.  Paintkit's grain depends on the canvas size, so all frames share
# it; anim=False paints on the approved canvas (the rest-pose identity check).
ANIM_SIZE = (236, 184)
ANIM_OFF = (10.0, 12.0)
REST = {}


def foot(view):
    """the foot point (ground under the body's middle) in this view's animation canvas, design units"""
    ox, oy = ANIM_OFF
    if view == "W":
        return (SNOUT_FOOT[0] + ox, SNOUT_FOOT[1] + oy)
    yaw = YAW[view]
    X = SNOUT_FOOT[0] - CX
    return (CX + X * math.cos(yaw) + ox, SNOUT_FOOT[1] + X * math.sin(yaw) * DEPTH + SHIFT[view] + oy)


def _lerp_pts(a, b, t):
    return [(pa[0] + (pb[0] - pa[0]) * t, pa[1] + (pb[1] - pa[1]) * t) for pa, pb in zip(a, b)]


def snoutroot(view="W", P=None, scale=1.0, seed=21, variant="B", anim=True) -> Canvas:
    P = dict(P or {})
    v = SV[variant]
    B = variant == "B"
    c = Canvas(*(ANIM_SIZE if anim else SNOUT_SIZE), scale, seed=seed)
    yaw = YAW[view]
    cy_, sy_ = math.cos(yaw), math.sin(yaw)
    side = view == "W"
    ox, oy = ANIM_OFF if anim else (0.0, 0.0)

    def T(pts, z=0.0):
        """design points of a part at depth z -> this view (identity for W on the approved canvas)"""
        if side:
            return [(x + ox, y + oy) for x, y in pts] if anim else pts
        out = []
        for x, y in pts:
            X = x - CX
            gx = X * cy_ - z * sy_
            gz = X * sy_ + z * cy_
            out.append((CX + gx + ox, y + (gz - z) * DEPTH + SHIFT[view] + oy))
        return out

    def M(pts, z=0.0):
        return c.mask(T(pts, z))

    def pt(x, y, z=0.0):
        return T([(x, y)], z)[0]

    low = 4 * float(P.get("low", 0.0))
    hb = v["hunch"] + float(P.get("hunch", 0.0))
    G = 146
    legs = P.get("legs", {})
    by = 94 + low + float(P.get("lift", 0.0))
    sink = float(P.get("sink", 0.0))
    sink_px = sink * 110.0
    by += sink_px
    tw = float(P.get("tendril", 0.0))
    er = float(P.get("ear", 0.0))
    wide = float(P.get("eye", 0.0)) >= 0.5

    def leg(top, hind, near, k, name):
        lx, ly = top
        dx, up = legs.get(name, (0.0, 0.0))
        z = 12.0 if near else -12.0
        g = G - up
        if hind:
            knee = (lx + 10 * v["hind"] + dx * 0.3, ly + 10 * v["hind"] - up * 0.3)
            ankle = (lx + 2 + dx * 0.8, g - 12)
            path, w = [(lx, ly), knee, ankle, (lx - 3 + dx, g - 1)], [16, 9, 6, 5]
        else:
            path, w = [(lx, ly), (lx - 2 + dx * 0.5, ly + 14 - up * 0.4), (lx + dx, g - 1)], [12, 7, 5]
        m = M(tube_pts(path, w), z)
        c.paint2(m, "hide", base=HIDE[0], shadow="#1c1222" if not near else HIDE[1], light=HIDE[2], thickness=5, seed=seed + k)
        if not near:
            c.shade(m, 0.4)
        fx = path[-1][0]
        for t in (-1, 0, 1, 2):
            c.line(T([(fx + t * 1.6, g - 2), (fx + t * 4.5 - 1, g + 3), (fx + t * 6 - 1, g + 4)], z), 1.3, taper=(1, 0.6, 0.1))

    # ---------------------------------------------------------------- parts (closures, drawn in a per-view order)
    def far_legs():
        leg((156, by + 14 - hb * 0.3), True, False, 1, "fh")
        leg((80, by + 18), False, False, 2, "ff")

    def tail():
        base = (182, by - 14 - hb * 0.5)
        pts = [base, (196, by - 22 - hb), (200, by - 36 - hb), (192, by - 42 - hb)]
        a = float(P.get("tail", 0.0))
        if a:
            ca, sa = math.cos(a), math.sin(a)
            pts = [(base[0] + (x - base[0]) * ca - (y - base[1]) * sa, base[1] + (x - base[0]) * sa + (y - base[1]) * ca)
                   for x, y in pts]
        m = M(tube_pts(pts, [9, 6, 4, 2]), 0)
        c.paint2(m, "hide", base=HIDE[0], shadow=HIDE[1], light=HIDE[2], thickness=4)

    def far_ear():
        idle = [(92, by - 30), (112, by - 38), (126, by - 28), (114, by - 20)]
        up = [(88, by - 30), (92, by - 66), (101, by - 70), (103, by - 32)]
        pts = idle if er <= 0 else _lerp_pts(idle, up, er)
        m = M(catmull(pts, True, 6), -8)
        c.paint2(m, "hide", base=HIDE[0], shadow=HIDE[1], light=HIDE[2], thickness=6, seed=seed + 3)

    body_m = {}

    def body():
        bp = [(62, by + 2), (70, by - 14), (88, by - 22), (110, by - 30 - hb * 0.4), (136, by - 42 - hb), (160, by - 44 - hb),
              (178, by - 30 - hb), (186, by - 6), (178, by + 16), (152, by + 30), (124, by + 34), (96, by + 26), (74, by + 16)]
        bm = M(rough(catmull(bp, True, 10), v["rough"], seed, freq=6, dents=3), 0)
        body_m["m"] = bm
        c.paint2(bm, "hide", base=HIDE[0], shadow=HIDE[1], light=HIDE[2], thickness=32, bounce="#6a5a4a", seed=seed + 4)
        belly = M(rough(ellipse_pts(118, by + 20, 44, 10, seed=2), 1.0, 2), 4)
        c.glaze(belly * bm, hexc("#e8c8a4"), 0.5, 3.0, mode="mix")
        for k in range(5):
            x = 96 + k * 15
            c.stroke(T([(x - 4, by - 32 - hb * (k / 5)), (x + 3, by - 14), (x - 1, by + 4)], 6), 3.4, "#3a2236", 0.4,
                     taper=(0.6, 1, 0.1), clip=bm)
        rnd = random.Random(seed)
        for _ in range(v["warts"]):
            x, y = 80 + rnd.random() * 90, by - 24 + rnd.random() * 40
            qx, qy = pt(x, y, 8)
            if not (0 <= int(qy * c.s) < bm.shape[0] and 0 <= int(qx * c.s) < bm.shape[1]) or bm[int(qy * c.s), int(qx * c.s)] < 0.9:
                continue
            r = 1.6 + rnd.random() * 1.8
            w = M(ellipse_pts(x, y, r, r * 0.85, seed=int(x)), 8)
            c.paint2(w, "hide", base="#9a7060", shadow="#3a2234", light="#f0c8a0", thickness=1.5, cast=0.5, detail=0, accents=0, ink=0.6)
        for k in range(v["nodules"]):
            x = 96 + k * 16 + rnd.random() * 6
            y = by + 26 + rnd.random() * 3
            l2 = [(x, y), (x + 1, y + 5 + rnd.random() * 4), (x - 1, y + 9 + rnd.random() * 4)]
            c.line(T(l2, 4), 0.9, taper=(1, 0.7, 0.1))
            q = pt(x + 1, y + 5, 4)
            c.dot(q[0], q[1], 1.4, "#b07a5a", 0.9)
        body_m["rnd"] = rnd

    def crop():
        rnd = body_m["rnd"]
        crop_ = [(112, by - 32 - hb * 0.4, 10, 7.5, ("#c4844e", "#5a2a2a", "#f4be7a")),
                 (140, by - 44 - hb, 13, 10, ("#8e4e86", "#361634", "#d48ac0")),
                 (166, by - 40 - hb, 9, 7, ("#c4844e", "#5a2a2a", "#f4be7a"))]
        for i, (tx, ty, rx, ry, pal) in enumerate(crop_):
            sx, sy = tx + 1, ty - ry + 2
            if tw <= 0:
                bend = (i - 1) * 8
                path = [(sx, sy), (sx + bend + 4, sy - 9), (sx + bend * 2 + 2, sy - 14), (sx + bend * 2 + 7, sy - 12)]
            else:
                b0, b1 = (i - 1) * 8, (i - 1) * 5
                p0 = [(sx, sy), (sx + b0 + 4, sy - 9), (sx + b0 * 2 + 2, sy - 14), (sx + b0 * 2 + 7, sy - 12)]
                p1 = [(sx, sy), (sx + b1 * 0.3, sy - 7), (sx + b1 * 0.6, sy - 14), (sx + b1, sy - 27)]
                path = _lerp_pts(p0, p1, tw)
            c.line(T(path, 0), 1.8, color="#2e2a22", taper=(1, 0.8, 0.4))
            c.line(T(path, 0), 0.6, color="#b8d880", alpha=0.7, taper=(1, 0.8, 0.2))
            lx, ly = path[-1]
            for sd in (-1, 1):
                lf = M(rough(tube_pts([(lx, ly), (lx + sd * 6, ly - 4), (lx + sd * 11, ly - 1)], [1.5, 6, 0.8]), 0.3, i + sd), 0)
                c.paint2(lf, "leaf", base=PAL["leaf"][0], shadow=PAL["leaf"][1], light=PAL["leaf"][2], thickness=2, cast=0.3,
                         seed=seed + 60 + i + sd)
            collar = M(rough(ellipse_pts(tx, ty + ry * 0.55, rx * 1.15, ry * 0.5, seed=i), 0.8, i + 30), 0)
            c.paint2(collar, "hide", base="#6a4a44", shadow="#24141e", light="#b08a70", thickness=3, cast=0.5, detail=0.5)
            tm = M(rough(ellipse_pts(tx, ty, rx, ry, rot=0.3 * (i - 1), seed=i + 7), 0.7, i + 7), 0)
            c.paint2(tm, "flesh", base=pal[0], shadow=pal[1], light=pal[2], thickness=8, seed=seed + 70 + i, gloss=0.35)
            c.line(T([(tx - rx * 0.4, ty + ry * 0.1), (tx - rx * 0.1, ty + ry * 0.05)], 0), 0.8, alpha=0.7)
            for k in range(3):
                a = rnd.random() * math.pi
                c.line(T([(tx + math.cos(a) * rx * 0.8, ty + math.sin(a) * ry * 0.5),
                          (tx + math.cos(a) * rx * 1.15, ty + math.sin(a) * ry * 0.9)], 0), 0.4, alpha=0.8)

    hx, hy = 64, by - 8

    def head():
        hd = M(rough(catmull([(hx - 26, hy + 2), (hx - 18, hy - 20), (hx + 6, hy - 26), (hx + 28, hy - 12), (hx + 26, hy + 16),
                              (hx + 4, hy + 24), (hx - 18, hy + 18)], True, 8), 1.0, seed + 1), 0)
        c.paint2(hd, "hide", base=HIDE[0], shadow=HIDE[1], light=HIDE[2], thickness=18, bounce="#6a5a4a", seed=seed + 8)
        if view == "NW":
            c.shade(hd, 0.3)                         # the back of the head, turned away


    def snout_feelers():
        dip = float(P.get("snout", 0.0))
        al = float(P.get("ear", 0.0))       # the alert pose also lifts the snout (designs2)
        idle = [(hx - 18, hy + 8), (hx - 32, hy + 14), (hx - 42, hy + 24), (hx - 45, hy + 34)]
        up = [(hx - 18, hy + 4), (hx - 32, hy - 2), (hx - 42, hy - 12), (hx - 46, hy - 22)]
        sp = idle if al <= 0 else _lerp_pts(idle, up, al)
        if dip:
            sp = [(x, y + dip * k / 3) for k, (x, y) in enumerate(sp)]
        sn = M(rough(tube_pts(sp, [18, 13, 10, 9]), 0.5, 3), 0)
        c.paint2(sn, "hide", base=HIDE[0], shadow=HIDE[1], light=HIDE[2], thickness=7, seed=seed + 9)
        for k in range(1, 6):
            t = k / 6
            i = min(int(t * (len(sp) - 1)), len(sp) - 2)
            f = t * (len(sp) - 1) - i
            x = sp[i][0] + (sp[i + 1][0] - sp[i][0]) * f
            y = sp[i][1] + (sp[i + 1][1] - sp[i][1]) * f
            dx, dy = sp[i + 1][0] - sp[i][0], sp[i + 1][1] - sp[i][1]
            l = math.hypot(dx, dy)
            nx, ny = -dy / l, dx / l
            w = 6.5 - k * 0.7
            c.line(T([(x + nx * w, y + ny * w), (x - nx * w * 0.4, y - ny * w * 0.4)], 0), 0.8, alpha=0.55, clip=sn)
        nx_, ny_ = sp[-1]
        ny_ += 3 - 5 * al
        fl = 9.0 * v["feel"] * (1.0 + float(P.get("feel", 0.0)))
        twk = float(P.get("twitch", 0.0))
        nf = 9 if B else 7
        for k in range(nf):
            a = math.tau * k / nf + 0.3 + (twk * (1 if k % 2 else -0.7) if twk else 0.0)
            fk = fl * (0.65 + ((k * 37) % 10) / 14)
            fx, fy = nx_ + math.cos(a) * fk, ny_ + math.sin(a) * fk * 0.9
            curl = 2.5 if B else 0
            fe = M(tube_pts([(nx_ + math.cos(a) * 3, ny_ + math.sin(a) * 3), (fx + curl * math.sin(a), fy - curl * math.cos(a))],
                            [3.6, 2.0]), 0)
            c.paint2(fe, "flesh", base="#e48a86", shadow="#7a3040", light="#ffc2b0", thickness=1.5, cast=0.2, accents=0, detail=0, ink=0.7)
        nose = M(ellipse_pts(nx_, ny_, 5, 4.4, wobble=0.1, seed=4), 0)
        c.paint2(nose, "flesh", base="#e48a86", shadow="#7a3040", light="#ffc2b0", thickness=4, seed=seed + 10)
        for d in (-1.6, 1.6):
            q = pt(nx_ + d, ny_ + 0.6, 0)
            c.dot(q[0], q[1], 0.9, "#3a1020", 1.0)

    def eye(ex, ey, z, eb):
        q = pt(ex, ey, z)
        ex, ey = q
        socket = c.mask(ellipse_pts(ex, ey, 5.5 * eb, 5.8 * eb, seed=6))
        c.paint2(socket, "hide", base="#5a3a40", shadow="#1a0e18", light="#9a7a7a", thickness=3, cast=0.6, detail=0, accents=0, ink=0.8)
        if wide:
            ew = c.mask(ellipse_pts(ex, ey, 5.0 * eb, 5.4 * eb, seed=3))
            c.flat(ew, "#fff2dc", 1.0)
            c.dot(ex - 1.0, ey + 0.4, 1.4 * eb, "#120812", 1.0)
            c.dot(ex - 1.8, ey - 0.6, 0.6 * eb, "#ffffff", 1.0)
            c.ink_edge(ew, 0.8)
            c.line([(ex - 7 * eb, ey - 7 * eb), (ex + 1, ey - 9 * eb), (ex + 6 * eb, ey - 7 * eb)], 1.1)
        else:
            ew = c.mask(ellipse_pts(ex, ey, 4.4 * eb, 4.6 * eb, seed=3))
            c.flat(ew, "#f2e2c8", 1.0)
            c.dot(ex - 0.6, ey + 0.8, 2.4 * eb, "#120812", 1.0)
            c.dot(ex - 1.6, ey - 0.2, 0.8 * eb, "#ffffff", 1.0)
            lid = c.mask(ellipse_pts(ex, ey - 2.6 * eb, 4.8 * eb, 2.8 * eb, seed=8)) * ew
            c.flat(lid, "#7a5650", 1.0)
            c.line([(ex - 5 * eb, ey - 0.8 * eb), (ex + 5 * eb, ey - 1.4 * eb)], 1.4, taper=(0.4, 1, 0.5))
            c.ink_edge(ew, 0.7)

    def eyes():
        eb = v["eye_big"]
        if view == "NW":
            return                                   # facing away
        q = pt(hx + 8, hy - 14, -10)
        r = 1.0 if view == "W" else 1.35          # the far eye peeks out a little more when she's turned toward us
        c.flat(c.mask(ellipse_pts(q[0], q[1], 2.0 * r, 2.2 * r, seed=5)), "#120812", 1.0)
        eye(hx - 8, hy - 8, 10, eb)

    def ear():
        idle = [(hx + 8, hy - 22), (hx + 24, hy - 26), (hx + 42, hy - 14), (hx + 46, hy), (hx + 32, hy - 6), (hx + 16, hy - 12)]
        up4 = [(hx + 2, hy - 22), (hx + 6, hy - 58), (hx + 16, hy - 66), (hx + 20, hy - 24)]
        up = [up4[0], _lerp_pts([up4[0]], [up4[1]], 0.5)[0], up4[1], up4[2], _lerp_pts([up4[2]], [up4[3]], 0.5)[0], up4[3]]
        iidle = [(hx + 14, hy - 21), (hx + 25, hy - 23), (hx + 39, hy - 13), (hx + 41, hy - 4), (hx + 30, hy - 9), (hx + 18, hy - 14)]
        iu4 = [(hx + 7, hy - 28), (hx + 10, hy - 52), (hx + 15, hy - 58), (hx + 16, hy - 28)]
        iup = [iu4[0], _lerp_pts([iu4[0]], [iu4[1]], 0.5)[0], iu4[1], iu4[2], _lerp_pts([iu4[2]], [iu4[3]], 0.5)[0], iu4[3]]
        if er <= 0:
            em = M(rough(catmull(idle, True, 6), 0.6, 3), 8)
            im = M(catmull(iidle, True, 6), 8)
        else:
            em = M(rough(catmull(_lerp_pts(idle, up, er), True, 6), 0.6, 3), 8)
            im = M(catmull(_lerp_pts(iidle, iup, er), True, 6), 8)
        c.paint2(em, "hide", base=HIDE[0], shadow=HIDE[1], light=HIDE[2], thickness=6, seed=seed + 11)
        if view != "NW":
            c.paint2(im, "flesh", base="#d87a7a", shadow="#6a2a3a", light="#f8b0a0", thickness=3, ink=0, cast=0, accents=0.2, seed=seed + 12)

    def near_legs():
        leg((170, by + 8 - hb * 0.4), True, True, 5, "nh")
        leg((92, by + 20), False, True, 6, "nf")

    if view == "NW":    # head away: face parts first, the back, crop and tail toward the camera
        order = [far_legs, snout_feelers, head, far_ear, ear, body, near_legs, crop, tail]
    else:
        order = [far_legs, tail, far_ear, body, crop, head, snout_feelers, eyes, ear, near_legs]
    for f in order:
        f()

    if sink > 0:
        _burrow(c, sink, G, seed, ox, oy)
    c.silhouette(1.4)
    c.finish(grain=0.05, paper=0.06)
    return c


def _burrow(c, sink, G, seed, ox=0.0, oy=0.0):
    """everything below the soil line is gone; a soil lip and crumbs in front"""
    line = G - 6 + oy
    yy = np.arange(c.H)[:, None] / c.s
    keep = (yy < line).astype(np.float32)
    for arr in (c.rgb, c.emit, c.nrm):
        arr *= keep[..., None]
    c.a *= keep
    w = 46 + 26 * min(1.0, sink * 1.6)
    lip = c.mask(rough(ellipse_pts(120 + ox, line + 2, w, 9 + 4 * sink, seed=7), 1.6, seed + 40))
    c.paint2(lip, "stone", base="#5a4232", shadow="#1e1418", light="#9a7a5a", thickness=6, seed=seed + 41)
    hole = c.mask(ellipse_pts(120 + ox, line - 1, w * 0.55, 3.0 + 2 * sink, seed=8)) * lip
    c.flat(hole, "#140c12", 0.85 * min(1.0, sink * 2))
    rnd = random.Random(seed + int(sink * 100))
    for _ in range(8):
        x = 120 + ox + (rnd.random() - 0.5) * w * 2
        c.dot(x, line + 4 + rnd.random() * 6, 1.2 + rnd.random(), "#6a5038", 0.9)


if __name__ == "__main__" and "--check" in sys.argv:
    from designs2 import snoutroot as approved
    a = approved("B", 1.0, "idle")
    b = snoutroot("W", {}, 1.0, anim=False)
    d = max(np.abs(a.rgb - b.rgb).max(), np.abs(a.a - b.a).max())
    print("rest pose vs approved still: max difference", d, "PASS" if d == 0 else "FAIL")
