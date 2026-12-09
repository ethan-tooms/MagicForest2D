"""FS-3b-1: the forager's directional views (design keys), painted with the approved parts.

Views (D-037): S = the approved front (forager_rig / designs2.forager_front); this module paints
    "n"  back           (facing away)
    "e"  profile        (facing right)
    "se" 3/4 front      (facing down-right), drawn properly, not a turned front
    "ne" 3/4 back       (facing up-right)
W, SW and NW are mirrors of E, SE and NE (scale.x = -1 in game).

Every view keeps the front's canvas (236 x 266 units), foot point (112, 254), shoulder line (sh), hem, head size,
palette, materials and the per-part seeds, so the views read as one character and later animate with the same
pose fields.  Her body, fixed across views: the staff + lantern in her LEFT hand, the basket slung on her RIGHT,
striped stocking on the RIGHT leg, green darned stocking on the LEFT, scarf knot and long tail on her right front,
hood tip drooping to her right, bell on the tip.

    paint_view("n", scale)  -> Canvas
    LANTERN[view]           -> lantern glass centre in units (for the light offset per direction)
"""
from __future__ import annotations

import math

import numpy as np

import designs2 as D2
import forager_rig as R
import face as F
from designs import PAL
from designs2 import P2, lantern, mitten
from paintkit2 import Canvas, catmull, ellipse_pts, rough, tube_pts

V = D2.V["B"]
SH = V["sh"]                     # 110
HEM = 240 - V["leg"]             # 192
HX, HY, HRX, HRY = V["head"]     # 112, 76, 50, 43
K = V["boot"]                    # 1.35
SEED = 11

LANTERN = {"s": (192.0, SH - 44 + 19.5)}   # filled in by each painter (glass centre, units)


def _mx(pts):
    return [(224 - x, y) for x, y in pts]


# ---------------------------------------------------------------------------------------------- posing (FS-3b-2)
# Per view: shoulder -> hand of each arm (her right "barm" = empty mitten, her left "farm" = staff hand), the staff
# hand (pivot of the pole) and the lantern hook.  Legs/boots: leg0/boot0 = her right (striped), leg1/boot1 = her left.
GEO = {
    "n":  dict(barm=((138, SH + 8), (156, SH + 56)), bhand=(158, SH + 61), farm=((86, SH + 8), (70, SH + 40)),
               fhand=(70, SH + 45), hook=(32, SH - 44)),
    "e":  dict(barm=((110, SH + 6), (118, SH + 52)), bhand=(119, SH + 57), farm=((118, SH + 6), (150, SH + 30)),
               fhand=(153, SH + 34), hook=(173, SH - 46)),
    "se": dict(barm=((88, SH + 6), (76, SH + 54)), bhand=(75, SH + 59), farm=((134, SH + 8), (158, SH + 36)),
               fhand=(160, SH + 41), hook=(198, SH - 44)),
    "ne": dict(barm=((134, SH + 6), (148, SH + 50)), bhand=(149, SH + 55), farm=((128, SH + 6), (160, SH + 34)),
               fhand=(162, SH + 39), hook=(191, SH - 44)),
}


def _pv(c, key):
    """A pose value for the head painters (tip, sway, blink); 0 for a plain canvas or a pose without it."""
    P = getattr(c, "P", None)
    return float(P.get(key, 0.0)) if P else 0.0


def _pe(c):
    """FS-5: the pose's expression (face A), neutral when the pose has none."""
    P = getattr(c, "P", None)
    return P.get("expr", "neutral") if P else "neutral"


def _bob(c):
    P = getattr(c, "P", None)
    return P["bob"] if P else 0.0


class ViewCanvas(R.PosedCanvas):
    """PosedCanvas with the view's own arm / staff / lantern geometry.  Rest pose = identity (checked)."""

    def setup_view(self, P, view, only):
        self.setup(P, V, only)
        self.geo = GEO[view]

    def part(self, name):
        if name not in ("barm", "farm", "pole", "lantern", "moth"):
            return super().part(name)
        self.enabled = self.only is None or name in self.only
        self.cur = name
        P, g = self.P, self.geo
        bob = P["bob"]
        if name in ("barm", "farm"):
            a, b = g[name]
            hx, hy = P["bhand"] if name == "barm" else P["fhand"]
            ax, ay = b[0] - a[0], b[1] - a[1]
            L2 = ax * ax + ay * ay

            def xf(p, a=a):
                w = R._clamp01(((p[0] - a[0]) * ax + (p[1] - a[1]) * ay) / L2)
                return (p[0] + w * hx, p[1] + bob + w * hy)
            self.xf = xf
            return
        piv, hook = g["fhand"], g["hook"]
        hx, hy = P["fhand"]
        ang = P["pole_rot"]
        la = P["lantern_rot"]
        mx, my = P["moth"] if name == "moth" else (0.0, 0.0)
        swing = (la - ang) if name in ("lantern", "moth") else None

        def xf(p):
            if swing is not None:
                p = R._rot((p[0] + mx, p[1] + my), hook, swing)
            p = R._rot(p, piv, ang)
            return (p[0] + hx, p[1] + bob + hy)
        self.xf = xf


def _legs(c, groups):
    """Paint leg+boot groups far-to-near by the pose's ground depth (depth0 / depth1, no lift); ties keep the order
    given, which is the accepted still's order."""
    P = c.P
    for _, fn in sorted(groups, key=lambda g: P.get("depth%d" % g[0], 0.0)):
        fn()


def _canvas(size, scale, P, only, view):
    c = ViewCanvas(*size, scale, seed=SEED)
    c.oy = R.anim_pad(size)
    c.setup_view(R.REST if P is None else P, view, only)
    return c


# ---------------------------------------------------------------------------------------------- shared pieces
def stocking(c, top, bot, right_leg, seed, lw=9.0, bend=1.5):
    """Her right leg: cream/red stripes; left leg: dark green with a darned hole."""
    M = c.mask
    mid = ((top[0] + bot[0]) / 2 + bend, (top[1] + bot[1]) / 2)
    leg = M(tube_pts([top, mid, bot], [lw + 1, lw - 1, lw]))
    if right_leg:
        c.paint2(leg, "wool", base="#e2d2b2", shadow="#7a6a80", light="#fff4dc", thickness=4, seed=seed + 5)
        for yy in np.arange(top[1] + 3, bot[1], 6.5):
            c.stroke([(min(top[0], bot[0]) - 10, yy), (max(top[0], bot[0]) + 10, yy + 1.5)], 3.0, "#a83a34", alpha=0.85, clip=leg)
    else:
        c.paint2(leg, "wool", base="#3e5a44", shadow="#16241e", light="#6e9070", thickness=4, seed=seed + 6)
    return leg


def darn(c, x, y):
    M = c.mask
    c.flat(M(ellipse_pts(x, y, 3.2, 2.4, seed=4)), "#e2b896", 1.0)
    for k in range(4):
        c.line([(x - 3.5, y - 2 + k * 1.4), (x + 3.5, y - 1.6 + k * 1.4)], 0.4, color="#c43a30", alpha=0.9, taper=(1, 1))


def boot_shape(kind, bx, toe=1):
    """Boot outline: 'front' (toe toward us, turned to `toe` side), 'side' (profile, toe to +x), 'heel' (from behind),
    '3q' (3/4 front, toe down-right)."""
    k = K
    if kind == "front":
        return [(bx - 11 * k, 236), (bx + 3 * k * toe, 230), (bx + 13 * k, 236), (bx + 15 * k * (1 if toe > 0 else 0.9), 244),
                (bx + (17 * k if toe > 0 else -17 * k), 249), (bx - 13 * k, 252)]
    if kind == "side":
        return [(bx - 9 * k, 234), (bx - 1 * k, 229), (bx + 6 * k, 234), (bx + 15 * k, 239), (bx + 22 * k, 245),
                (bx + 21 * k, 251), (bx + 4 * k, 253), (bx - 10 * k, 252), (bx - 12 * k, 245)]
    if kind == "heel":
        return [(bx - 11 * k, 237), (bx, 230), (bx + 11 * k, 237), (bx + 12.5 * k, 246), (bx + 8 * k, 252.5),
                (bx - 8 * k, 252.5), (bx - 12.5 * k, 246)]
    if kind == "3q":
        return [(bx - 10 * k, 235), (bx + 1 * k, 229), (bx + 10 * k, 234), (bx + 16 * k, 241), (bx + 21 * k, 248),
                (bx + 15 * k, 253), (bx - 2 * k, 253), (bx - 12 * k, 250), (bx - 12 * k, 243)]
    raise KeyError(kind)


def boot(c, kind, bx, i, toe=1, patch=True):
    M = c.mask
    pts = boot_shape(kind, bx, toe)
    b = M(rough(catmull(pts, True, 8), 0.6, i + 3))
    P2(c, b, "boots", "leather", thickness=7, seed=SEED + 7 + i)
    ys = [p[1] for p in pts]
    xs = [p[0] for p in pts]
    lo = max(ys)
    if kind == "side":
        sole = M(tube_pts([(bx - 11 * K, lo - 1.2), (bx + 4 * K, lo + 0.2), (bx + 20 * K, lo - 2.5)], [3.2, 3.2, 2.5]))
    elif kind == "3q":
        sole = M(tube_pts([(bx - 11 * K, lo - 2.5), (bx + 2 * K, lo + 0.2), (bx + 18 * K, lo - 2)], [3.2, 3.2, 2.5]))
    elif kind == "heel":
        sole = M(tube_pts([(bx - 9 * K, lo - 0.8), (bx, lo + 0.4), (bx + 9 * K, lo - 0.8)], [3.4, 3.6, 3.4]))
    else:
        sole = M(tube_pts([(bx - 13 * K, 251.5), (bx, 253), (bx + (16 * K if toe > 0 else -16 * K), 250)], [3.2, 3.2, 2.5]))
    c.paint2(sole, "leather", base="#2e1c1e", shadow="#120a10", light="#5a3a30", thickness=2, cast=0, accents=0, detail=0)
    if patch:
        px_ = (min(xs) + max(xs)) / 2 + (2 if kind != "heel" else 0)
        py_ = 241
        pm = M(catmull([(px_ - 4, py_ - 2), (px_ + 4, py_ - 3), (px_ + 5, py_ + 4), (px_ - 4, py_ + 5)], True, 2))
        c.paint2(pm, "leather", base="#8a5a3a", shadow="#3a2020", light="#c08a5a", thickness=2, cast=0.4, detail=0)
        for t in range(4):
            c.line([(px_ - 5 + t * 3, py_ - 3.5), (px_ - 4.5 + t * 3, py_ - 1.5)], 0.45, color="#e8d8b0", alpha=0.9, taper=(1, 1))
    return b


def cloak_paint(c, pts, seed_off=9, folds=(), patches=()):
    M = c.mask
    cloak = M(rough(catmull(pts, True, 8), V["rough"] * 0.9, 9, freq=9, dents=3))
    P2(c, cloak, "cloak", "cloth", thickness=26, flow="angle", flow_angle=90, bounce="#e09a6a", seed=SEED + seed_off)
    c.scumble(cloak * (np.arange(c.H)[:, None] > (HEM - 12 + _bob(c) + c.oy) * c.s), "#1a2a34", 0.45, 2.2, 4, 1.2, seed=3)
    for path in folds:
        c.line(path, 1.0, color="#101a2a", alpha=0.55, clip=cloak)
        c.stroke([(x + 2.2, y) for x, y in path], 1.8, "#5a96a0", alpha=0.3, clip=cloak)
    for (px_, py_, rot, col) in patches:
        patch = M(rough(ellipse_pts(px_, py_, 7, 6, rot=rot, seed=int(px_)), 0.6, int(py_)))
        c.paint2(patch, "cloth", base=col, thickness=3, cast=0.4, seed=SEED + int(px_), detail=0.5)
        for k in range(5):
            a = k / 5 * math.tau
            c.line([(px_ + math.cos(a) * 6.5, py_ + math.sin(a) * 5.5), (px_ + math.cos(a) * 8.5, py_ + math.sin(a) * 7.5)],
                   0.5, color="#f2e4c0", alpha=0.9, taper=(1, 1))
    return cloak


def basket(c, cx, cy, w, h, tilt, seed, forage=True, back=False):
    """The herb basket: woven body, rim, a torn gap, forage poking out the top (leaves, the pink root, a mushroom)."""
    M = c.mask

    def bp(x, y):
        return (cx + (x * math.cos(tilt) - y * math.sin(tilt)), cy + (x * math.sin(tilt) + y * math.cos(tilt)))
    if forage:
        for i, (path, wd) in enumerate([([(-18, -h * 0.55), (-28, -h * 0.55 - 22), (-40, -h * 0.55 - 38)], [7, 6, 2]),
                                        ([(-8, -h * 0.6), (-10, -h * 0.6 - 26), (-4, -h * 0.6 - 46)], [8, 7, 2]),
                                        ([(2, -h * 0.6), (10, -h * 0.6 - 20), (20, -h * 0.6 - 32)], [6, 5, 2])]):
            D2.P2(c, M(tube_pts([bp(*p) for p in path], wd)), "leaf", "leaf", thickness=3, ink_w=0.7, seed=seed + 40 + i, flow="contour")
        root = M(tube_pts([bp(*p) for p in [(-20, -h * 0.5), (-34, -h * 0.5 - 12), (-46, -h * 0.5 - 16), (-52, -h * 0.5 - 12)]], [11, 8, 3, 1]))
        c.paint2(root, "hide", base="#9a4a7a", shadow="#3e1838", light="#e08ab0", thickness=5, seed=seed + 44)
        shroom = M(ellipse_pts(*bp(12, -h * 0.55), 10, 6, wobble=0.08, seed=3))
        c.paint2(shroom, "flesh", base="#e8a050", shadow="#7a3a2a", light="#ffd896", thickness=5, seed=seed + 45)
    body = M(rough([bp(*p) for p in catmull([(-w, -h * 0.5), (-w * 0.1, -h * 0.6), (w * 0.9, -h * 0.52), (w * 1.0, h * 0.48),
                                             (0, h * 0.58), (-w * 0.9, h * 0.48)], True, 8)], V["rough"], 3))
    P2(c, body, "basket", "straw", thickness=14, flow="angle", flow_angle=0, seed=seed + 1)
    for yy in np.arange(-h * 0.4, h * 0.5, 7):
        c.stroke([bp(-w * 1.05, yy + 1), bp(0, yy - 2), bp(w * 1.05, yy + 1)], 1.7, "#5a3424", alpha=0.5, clip=body)
    gx, gy = bp(w * 0.35, h * 0.2)
    c.flat(M(ellipse_pts(gx, gy, 5, 3.4, wobble=0.3, seed=8)) * body, "#2a1418", 0.9)
    for k in range(3):
        c.line([(gx - 3 + k * 3, gy - 2), (gx - 1 + k * 4, gy + 6 + k)], 0.6, color="#ecc07a", alpha=0.9)
    rim = M(tube_pts([bp(-w * 1.05, -h * 0.5), bp(-w * 0.1, -h * 0.62), bp(w * 0.98, -h * 0.52)], [7, 7, 6]))
    P2(c, rim, "basket", "straw", thickness=4, seed=seed + 2)
    return body


def staff(c, pole_pts, hook_pts, seed=SEED, knot=None):
    M = c.mask
    pole = M(rough(tube_pts(pole_pts, [5.2, 4.8, 4.4, 3.8][:len(pole_pts)]), 0.35, 2))
    P2(c, pole, "wood", "wood", thickness=2.5, flow="angle", flow_angle=-75, seed=seed + 19)
    P2(c, M(tube_pts(hook_pts, [3.6, 3.2, 2.6])), "wood", "wood", thickness=2, seed=seed + 20)
    if knot:
        c.line(knot, 1.0, color="#4a2a22", alpha=0.9)
    return pole


def arm(c, pts, aw, seed_off, bounce=False):
    m = c.mask(tube_pts(pts, [aw + 4, aw, aw - 1]))
    kw = {"bounce": "#e09a6a"} if bounce else {}
    P2(c, m, "cloak", "cloth", thickness=7, seed=SEED + seed_off, **kw)
    return m


def scarf_wrap(c, pts, widths):
    M = c.mask
    wrap = M(rough(tube_pts(pts, widths), 0.7, 5))
    P2(c, wrap, "scarf", "wool", thickness=7, flow="angle", flow_angle=10, seed=SEED + 17)
    return wrap


def scarf_tail(c, pts, widths, fringe=True, seed_off=16):
    M = c.mask
    t = M(rough(tube_pts(pts, widths), 0.5, 4))
    P2(c, t, "scarf", "wool", thickness=6, flow="angle", flow_angle=100, seed=SEED + seed_off)
    if fringe:
        ex, ey = pts[-1]
        for k, dx in enumerate((-4, -1.5, 1, 3.5)):
            c.line([(ex + dx, ey), (ex + dx - 1, ey + 5 + (k % 3) * 2.5)], 0.9, color="#e2702c", alpha=0.95, taper=(1, 0.4))
    return t


def bell(c, x, y):
    M = c.mask
    b = M(catmull([(x - 5, y - 1), (x, y - 6), (x + 5, y - 1), (x + 5.5, y + 5), (x - 5.5, y + 5)], True, 4))
    c.paint2(b, "metal", base=PAL["brass"][0], shadow=PAL["brass"][1], light=PAL["brass"][2], thickness=4, seed=SEED + 51)
    c.dot(x, y + 5.5, 1.3, "#2a1a10", 1.0)


def moth(c, mx, my):
    M = c.mask
    for side in (-1, 1):
        w = M(ellipse_pts(mx + side * 3, my, 3.2, 2.0, rot=side * 0.5, seed=side + 5))
        c.paint2(w, "cloth", base="#d8c8a0", shadow="#8a7a6a", light="#fff6d8", thickness=1, cast=0, detail=0, accents=0, ink=0.6)
    c.line([(mx, my - 1.5), (mx, my + 2)], 0.9)


def finish(c):
    c.silhouette(1.5)
    c.finish(grain=0.05, paper=0.06)
    c.glow(7, 1.0)
    return c


# ---------------------------------------------------------------------------------------------- N: back
def hood_back(c, tip_angle=-0.10, mirror=True, dx=0.0, seam_dx=0.0):
    """Hood seen from behind (from face.head_back_canvas): seam with cross-stitches, darts, a patch, tip + bell."""
    M = c.mask
    hx, hy, hrx, hry = HX + dx, HY, HRX, HRY
    MX = (lambda pts: [(2 * hx - x, y) for x, y in pts]) if mirror else (lambda pts: pts)
    body = [(hx - hrx * 1.04, hy + 6), (hx - hrx * 0.86, hy - hry * 0.7), (hx - hrx * 0.2, hy - hry * 1.02),
            (hx + hrx * 0.55, hy - hry * 0.86), (hx + hrx * 0.98, hy - hry * 0.1), (hx + hrx * 0.9, hy + hry * 0.62),
            (hx + hrx * 0.4, hy + hry * 0.86), (hx - hrx * 0.5, hy + hry * 0.84), (hx - hrx * 0.96, hy + hry * 0.5)]
    tip = [(x + dx, y) for x, y in V["tip"]]
    tp = F._tip_pose(tip, tip_angle + _pv(c, "tip"), _pv(c, "sway"))
    hood = c.union(M(MX(rough(catmull(body, True, 10), V["rough"], 8, freq=4))), M(MX(tube_pts(tp, V["tipw"]))))
    c.paint2(hood, "cloth", base=PAL["hood"][0], shadow=PAL["hood"][1], light=PAL["hood"][2], thickness=28,
             bounce="#e09a6a", seed=SEED + 50)
    sd = -seam_dx if mirror else seam_dx
    c.line(MX([(hx + sd * 0.6, hy - hry + 4), (hx - 1 + sd, hy), (hx + sd * 0.8, hy + hry * 0.84)]), 1.0, color="#2b1636", alpha=0.6, clip=hood)
    for k in range(8):
        f = 0.6 + 0.4 * math.sin(min(1.0, k / 4) * math.pi / 2)
        px_, py_ = MX([(hx - 0.5 - k * 0.1 + sd * f, hy - hry + 8 + k * 9)])[0]
        c.line([(px_ - 2, py_ - 1.2), (px_ + 2, py_ + 1.2)], 0.55, color="#e0b0e0", alpha=0.85, taper=(1, 1))
        c.line([(px_ - 2, py_ + 1.2), (px_ + 2, py_ - 1.2)], 0.55, color="#e0b0e0", alpha=0.85, taper=(1, 1))
    for path in ([(hx - 20, hy + hry * 0.95), (hx - 16, hy + 18)], [(hx + 22, hy + hry * 0.95), (hx + 18, hy + 20)]):
        c.line(path, 0.8, color="#2b1636", alpha=0.45, clip=hood)
    # the green patch sits on her left side of the hood (front view: image-right) -> image-left from behind
    pt = M(MX(rough(ellipse_pts(hx + hrx * 0.62, hy - hry * 0.42, 8, 6.5, rot=-0.4, seed=22), 0.6, 22)))
    c.paint2(pt, "cloth", base="#4e6a3a", shadow="#1e2a20", light="#8aa86a", thickness=3, cast=0.4, seed=SEED + 55, detail=0.5)
    ex0, ey0 = MX([tp[-1]])[0]
    bell(c, ex0, ey0 + 3)
    return hood


def paint_n(scale, size=D2.FORAGER_SIZE, P=None, only=None):
    c = _canvas(size, scale, P, only, "n")
    M = c.mask
    # staff in her left hand: in front of her, so from behind only the top (with the lantern) and foot show
    c.part("pole")
    pole = [(86, 240), (74, SH + 44), (59, SH - 24), (52, SH - 52)]
    staff(c, pole, [(53, SH - 44), (41, SH - 56), (31, SH - 55)], knot=[(58, SH - 30), (64, SH - 34), (66, SH - 40)])
    c.part("lantern")
    lantern(c, 32, SH - 44, SEED)
    c.part("moth")
    moth(c, 20, SH - 52)
    LANTERN["n"] = (32.0, SH - 44 + 19.5)
    # her right arm (empty mitten) hangs at her right side: image-right from behind, mostly behind the cloak
    c.part("barm")
    arm(c, [(138, SH + 8), (150, SH + 34), (156, SH + 56)], V["arm"], 3)
    c.part("bmitt")
    mitten(c, 158, SH + 61, V["mitt"], SEED + 4, flip=True)
    # legs from behind: right (striped) on image-right
    def right_leg():
        c.part("leg0")
        stocking(c, (123, HEM - 4), (125, 238), True, SEED, bend=1.5)
        c.part("boot0")
        boot(c, "heel", 127, 0)

    def left_leg():
        c.part("leg1")
        stocking(c, (100, HEM - 4), (97, 238), False, SEED, bend=-1.5)
        darn(c, 99, (HEM + 238) / 2 + 2)
        c.part("boot1")
        boot(c, "heel", 95, 1)
    if c.P.get("depth0", 0.0) == c.P.get("depth1", 0.0):     # the accepted still's order (legs, then both boots)
        c.part("leg0")
        stocking(c, (123, HEM - 4), (125, 238), True, SEED, bend=1.5)
        c.part("leg1")
        stocking(c, (100, HEM - 4), (97, 238), False, SEED, bend=-1.5)
        darn(c, 99, (HEM + 238) / 2 + 2)
        c.part("boot1")
        boot(c, "heel", 95, 1)
        c.part("boot0")
        boot(c, "heel", 127, 0)
    else:
        _legs(c, [(1, left_leg), (0, right_leg)])
    # cloak from behind: the same ragged bell, mirrored
    c.part("cloak")
    hp = _mx([(84, SH), (112, SH - 6), (140, SH), (152, SH + 32), (166, HEM - 2), (158, HEM + 8), (147, HEM + 3), (140, HEM + 12),
              (127, HEM + 5), (113, HEM + 12), (99, HEM + 4), (88, HEM + 13), (76, HEM + 4), (62, HEM + 10), (57, HEM - 2), (70, SH + 32)])
    cloak_paint(c, hp, folds=([(146, SH + 44), (152, HEM - 14), (154, HEM + 2)], [(76, SH + 44), (70, HEM - 12), (66, HEM + 2)],
                              [(112, SH + 10), (111, HEM - 6), (113, HEM + 6)], [(128, SH + 64), (130, HEM + 2)]),
                patches=((96, SH + 70, 0.2, "#7a3a5a"),))
    # her left mitten on the staff peeks out at the cloak's left edge
    c.part("farm")
    arm(c, [(86, SH + 8), (74, SH + 26), (70, SH + 40)], V["arm"], 21, bounce=True)
    c.part("fmitt")
    mitten(c, 70, SH + 45, V["mitt"], SEED + 22)
    # basket slung on her right: image-right from behind, sitting against the cloak
    c.part("basket")
    strap = M(tube_pts([(98, SH - 2), (122, SH + 12), (146, SH + 34)], [5, 5, 5]))
    P2(c, strap, "leather", "leather", thickness=3, seed=SEED + 14)
    basket(c, 158, SH + 34, 26, 50, 0.12, SEED)
    # scarf: only the wrap shows from behind
    c.part("scarf")
    scarf_wrap(c, [(84, SH - 2), (104, SH + 4), (124, SH + 4), (142, SH - 2)], [13, 14, 14, 12])
    c.part("head")
    hood_back(c)
    c.part(None)
    return finish(c)


def paint_view(view, scale, size=D2.FORAGER_SIZE, P=None, only=None):
    """view in n/e/se/ne; P = a forager_rig pose (None = the accepted still); only = set of parts (cut-outs)."""
    return {"n": paint_n, "e": paint_e, "se": paint_se, "ne": paint_ne}[view](scale, size=size, P=P, only=only)


# ---------------------------------------------------------------------------------------------- E: profile
EX_PROFILE = dict(F.EX["neutral"])
D_A = F.DIRS["A"]


def head_profile(c, dx=0.0, look=1.2):
    """Face A in profile, facing right: the hood seen from the side (tip trailing back), the face set back inside its
    opening, forehead / brow ridge / one heavy-lidded almond eye / lit button nose / gap-tooth mouth corner / chin."""
    M = c.mask
    hx, hy, hrx, hry = HX + dx - 6, HY, HRX * 0.94, HRY
    e = F.with_blink(EX_PROFILE if _pe(c) == "neutral" else dict(F.EX[_pe(c)]), _pv(c, "blink"))
    # hood: rounder at the back, the front edge more upright where the opening is
    body = [(hx - hrx * 1.0, hy + 8), (hx - hrx * 0.9, hy - hry * 0.62), (hx - hrx * 0.25, hy - hry * 1.02),
            (hx + hrx * 0.55, hy - hry * 0.9), (hx + hrx * 0.92, hy - hry * 0.35), (hx + hrx * 0.98, hy + hry * 0.25),
            (hx + hrx * 0.8, hy + hry * 0.8), (hx + hrx * 0.1, hy + hry * 0.98), (hx - hrx * 0.6, hy + hry * 0.9)]
    tip = [(x + dx - 6, y) for x, y in V["tip"]]
    tp = F._tip_pose(tip, e.get("tip", -0.1) + _pv(c, "tip"), _pv(c, "sway"))
    hood = c.union(M(rough(catmull(body, True, 10), V["rough"], 8, freq=4)), M(tube_pts(tp, V["tipw"])))
    c.paint2(hood, "cloth", base=PAL["hood"][0], shadow=PAL["hood"][1], light=PAL["hood"][2], thickness=26,
             bounce="#e09a6a", seed=SEED + 50)
    # side seam with cross-stitches running over the crown
    seam = [(hx - 6, hy - hry + 3), (hx - 14, hy - 18), (hx - 18, hy + 4), (hx - 16, hy + hry * 0.8)]
    c.line(seam, 0.9, color="#2b1636", alpha=0.5, clip=hood)
    for k in range(5):
        t = 0.1 + k * 0.18
        px_ = seam[0][0] + (seam[2][0] - seam[0][0]) * t
        py_ = seam[0][1] + (seam[2][1] - seam[0][1]) * t
        c.line([(px_ - 2, py_ - 1.2), (px_ + 2, py_ + 1.2)], 0.55, color="#e0b0e0", alpha=0.85, taper=(1, 1))
        c.line([(px_ - 2, py_ + 1.2), (px_ + 2, py_ - 1.2)], 0.55, color="#e0b0e0", alpha=0.85, taper=(1, 1))
    ex0, ey0 = tp[-1]
    bell(c, ex0, ey0 + 3)
    # the opening: dark lining seen at an angle, then the face in front of it
    ox, oy = hx + hrx * 0.62, hy + 12
    opening = M(rough(ellipse_pts(ox, oy, 15, 29, rot=0.08, seed=13), 0.8, 13))
    c.paint2(opening, "cloth", base="#2a1530", shadow="#120818", light="#4a2a50", thickness=8, ink=0, cast=0, accents=0,
             rim=False, detail=0.3)
    fx0 = ox - 10      # back edge of the visible face (hidden under the hood side)
    pts = [(fx0, hy - 4), (fx0 + 10, hy - 6), (fx0 + 17, hy + 0), (fx0 + 19.5, hy + 7), (fx0 + 18.5, hy + 11.5),
           (fx0 + 20.5, hy + 16), (fx0 + 25, hy + 19.5), (fx0 + 26.5, hy + 22.5), (fx0 + 23, hy + 25), (fx0 + 22, hy + 27),
           (fx0 + 22.8, hy + 29), (fx0 + 21, hy + 31), (fx0 + 21.8, hy + 33), (fx0 + 19, hy + 38), (fx0 + 12, hy + 41.5),
           (fx0 + 2, hy + 41), (fx0 - 3, hy + 30), (fx0 - 3, hy + 6)]
    face = M(rough(catmull(pts, True, 6), 0.35, 14))
    c.paint2(face, "skin", base=PAL["skin"][0], shadow="#9a6070", light=PAL["skin"][2], thickness=14, cast=0.9,
             seed=SEED + 52, bounce="#f08a6a", rim_amt=0.25, ink=D_A["ink"])
    # planes: hood shadow over the brow, shadow toward the back of the cheek, warm band across nose + cheek, lit chin
    c.shade(M(ellipse_pts(fx0 + 8, hy - 2, 20, 8, seed=3)) * face, 0.32, "#3a2040", 1.6)
    c.shade(M(ellipse_pts(fx0 - 2, hy + 22, 7, 20, seed=4)) * face, 0.28, "#6a4670", 1.4)
    c.glaze(M(catmull([(fx0 + 2, hy + 16), (fx0 + 20, hy + 15), (fx0 + 25, hy + 20), (fx0 + 18, hy + 24), (fx0 + 3, hy + 25)],
                      True, 5)) * face, "#e06a58", D_A["warm"], 2.4, mode="mix")
    c.glaze(M(ellipse_pts(fx0 + 15, hy + 37, 4, 2.2, seed=7)) * face, "#fff0dc", 0.14, 1.0, mode="mix")
    c.glaze(M(ellipse_pts(fx0 + 8, hy + 40, 9, 3, seed=6)) * face, "#8a6a9a", 0.18, 1.5, mode="mix")
    # hair: a lock of fringe under the rim, and one at the temple
    for i, (path, w) in enumerate([([(fx0 + 1, hy - 6), (fx0 + 10, hy - 3), (fx0 + 15, hy + 2)], [8, 6, 0.5]),
                                   ([(fx0 - 2, hy - 2), (fx0 - 1, hy + 8), (fx0 - 5, hy + 16)], [8, 6, 0.5])]):
        lk = M(catmull(tube_pts(path, w, samples=10, cap=False), True, 2)) * c.union(opening, face)
        c.paint2(lk, "hair", base=PAL["hair"][0], shadow=PAL["hair"][1], light=PAL["hair"][2], thickness=4, cast=0.7,
                 seed=SEED + 60 + i, flow="contour", ink=D_A["ink"])
    # eye (side view: the almond's front half, heavy upper lid, iris toward the front) + brow
    R = lambda x, y: (x, y)
    RP = lambda p: list(p)
    ex_, ey_ = fx0 + 11.5, hy + 11
    e2 = dict(e)
    e2["gaze"] = (look, 0.3)
    F._socket(c, D_A, ex_, ey_, 3.6, 4.4, face, RP)
    F._eye(c, D_A, e2, -1, ex_, ey_, 3.6, 4.4, 3.0, 0, face, R, RP, SEED)
    F._brow(c, D_A, e2, -1, ex_, ey_, 3.8, 4.4, 0, RP, SEED)
    # button nose: the lit round tip breaks the profile line
    tipm = M(ellipse_pts(fx0 + 24, hy + 21, 3.4, 2.9, seed=5))
    c.paint2(tipm, "skin", base="#f0b896", shadow="#a8687a", light="#fff0dc", thickness=4, cast=0.6, accents=0, detail=0,
             ink=0.55, rim=False)
    c.glaze(tipm, "#e8705a", 0.25, 0.8, mode="mix")
    c.dot(fx0 + 22, hy + 23.4, 0.75, "#5a2430", 0.9)
    c.dot(fx0 + 25, hy + 19.8, 0.75, "#fff6e8", 0.8)
    # mouth corner: short asymmetric line, lifted at the front, a hint of the gap tooth
    c.stroke([(fx0 + 22, hy + 29.2), (fx0 + 18, hy + 29.8), (fx0 + 15.5, hy + 29.3)], 0.95, "#3a1220", 1.0, taper=(0.3, 1.0, 0.4))
    c.stroke([(fx0 + 15.5, hy + 29.3), (fx0 + 14.6, hy + 28.2)], 0.55, "#3a1220", 0.7, taper=(1, 0.2))
    c.glaze(M(ellipse_pts(fx0 + 19, hy + 28.2, 3.2, 0.9, seed=5)) * face, "#c0686a", 0.22, 0.5, mode="mix")
    c.glaze(M(ellipse_pts(fx0 + 19.5, hy + 31.6, 2.6, 1.0, seed=3)) * face, "#fff0dc", 0.22, 0.5, mode="mix")
    # freckles over the cheek and the bridge of the nose
    import random as _r
    rnd = _r.Random(4)
    for _ in range(8):
        c.dot(fx0 + 6 + rnd.random() * 14, hy + 16.5 + rnd.random() * 5, 0.45 + rnd.random() * 0.3, "#a8604a", 0.75)
    # frayed rim of the hood opening, over the back edge of the face
    lip = M(rough(tube_pts([(ox - 4, hy + hry * 0.9), (ox - 13, hy + 22), (ox - 11, hy - 4), (ox + 2, hy - 18),
                            (ox + 13, hy - 12)], [4, 6, 7, 6, 4]), 0.6, 9))
    c.paint2(lip, "cloth", base="#8a5498", shadow="#43234e", light="#c898c8", thickness=3, cast=0.6, seed=SEED + 53, detail=0.5)
    return hood


def paint_e(scale, size=D2.FORAGER_SIZE, P=None, only=None):
    c = _canvas(size, scale, P, only, "e")
    M = c.mask
    aw = V["arm"]
    # staff ahead of her, gripped by her far (left) hand
    c.part("pole")
    staff(c, [(158, 240), (156, SH + 40), (152, SH - 24), (150, SH - 50)], [(150, SH - 44), (163, SH - 58), (174, SH - 57)],
          knot=[(153, SH - 30), (147, SH - 34), (146, SH - 40)])
    c.part("lantern")
    lantern(c, 173, SH - 46, SEED)
    c.part("moth")
    moth(c, 186, SH - 54)
    LANTERN["e"] = (173.0, SH - 46 + 19.5)
    c.part("farm")
    arm(c, [(118, SH + 6), (136, SH + 22), (150, SH + 30)], aw, 21, bounce=True)
    c.part("fmitt")
    mitten(c, 153, SH + 34, V["mitt"], SEED + 22, flip=True)
    # legs: far (left, green) a little back, near (right, striped) forward
    c.part("leg1")
    stocking(c, (104, HEM - 4), (102, 238), False, SEED, bend=-1.0)
    darn(c, 101, (HEM + 238) / 2 + 2)
    c.part("boot1")
    boot(c, "side", 100, 1)
    c.part("leg0")
    stocking(c, (116, HEM - 4), (118, 238), True, SEED, bend=1.0)
    c.part("boot0")
    boot(c, "side", 116, 0)
    # cloak from the side: the back bells out, the front falls straighter
    c.part("cloak")
    hp = [(100, SH - 4), (122, SH - 2), (132, SH + 16), (140, SH + 44), (150, HEM - 4), (152, HEM + 6), (141, HEM + 3),
          (130, HEM + 11), (117, HEM + 4), (104, HEM + 12), (90, HEM + 5), (76, HEM + 11), (64, HEM + 2), (70, SH + 50),
          (84, SH + 12)]
    cloak_paint(c, hp, folds=([(84, SH + 40), (76, HEM - 12), (72, HEM + 4)], [(104, SH + 30), (100, HEM - 6), (98, HEM + 6)],
                              [(126, SH + 40), (132, HEM - 8), (134, HEM + 4)]),
                patches=((80, SH + 70, -0.2, "#7a3a5a"),))
    # the apron shows as a sliver down her front, the belt runs round her side
    c.part("apron")
    apron = M(rough(tube_pts([(132, SH + 24), (139, SH + 50), (145, HEM + 2)], [6, 8, 9]), 0.6, 12))
    P2(c, apron, "apron", "cloth", thickness=6, flow="angle", flow_angle=90, seed=SEED + 12)
    c.part("belt")
    belt = M(tube_pts([(96, SH + 27), (116, SH + 31), (137, SH + 32)], [7, 7, 6]))
    P2(c, belt, "leather", "leather", thickness=4, seed=SEED + 14)
    for (px_, py_, rx, ry, col, shd, li) in ((114, SH + 45, 7.5, 10, "#8c3a2a", "#3a1222", "#d06a48"),
                                             (126, SH + 48, 6, 8, "#c49a36", "#5a3a22", "#f4d276")):
        pm = M(rough(ellipse_pts(px_, py_, rx, ry, seed=int(px_)), 0.5, int(px_)))
        c.paint2(pm, "cloth", base=col, shadow=shd, light=li, thickness=6, seed=SEED + int(px_))
        c.line([(px_ - rx * 0.6, py_ - ry * 0.55), (px_ + rx * 0.6, py_ - ry * 0.65)], 0.9, alpha=0.9)
    # basket slung on her right (near) side, riding at her back
    c.part("basket")
    strap = M(tube_pts([(112, SH - 2), (100, SH + 10), (88, SH + 22)], [5, 5, 5]))
    P2(c, strap, "leather", "leather", thickness=3, seed=SEED + 14)
    basket(c, 78, SH + 36, 24, 48, -0.10, SEED)
    # scarf: wrap, knot on her right front, the long frayed tail
    c.part("scarf")
    scarf_wrap(c, [(102, SH - 4), (114, SH + 4), (128, SH + 8), (136, SH + 2)], [13, 15, 14, 12])
    P2(c, M(rough(ellipse_pts(128, SH + 9, 7, 6.5, seed=7), 0.5, 7)), "scarf", "wool", thickness=5, seed=SEED + 18)
    scarf_tail(c, [(127, SH + 12), (123, SH + 32), (119, SH + 50)], [11, 10, 9])
    # near (right) arm, empty mitten, hanging slightly forward
    c.part("barm")
    arm(c, [(110, SH + 6), (114, SH + 30), (118, SH + 52)], aw, 3)
    c.part("bmitt")
    mitten(c, 119, SH + 57, V["mitt"], SEED + 4)
    c.part("head")
    head_profile(c)
    c.part(None)
    return finish(c)


# ---------------------------------------------------------------------------------------------- SE: 3/4 front
def head_3q(c, k=0.85, look=(1.4, 0.5)):
    """Face A turned ~40 deg to the image-right (her left): the hood turns with her (seam and patch slide right, the
    opening moves right), the near cheek widens, the far eye narrows and sits by the outline, the nose and mouth move
    toward the far edge and the button nose breaks the far cheek line.  k = how far round (0 front .. 1 profile)."""
    M = c.mask
    d = F.DIRS["A"]
    e = dict(F.with_blink(F.EX[_pe(c)], _pv(c, "blink")))
    e["gaze"] = look
    hx, hy, hrx, hry = HX, HY, HRX, HRY
    R = lambda x, y: (x, y)
    RP = lambda p: list(p)
    sh_ = k * 11.0                       # how far the front of the head slides right
    body = [(hx - hrx * 1.04, hy + 6), (hx - hrx * 0.88, hy - hry * 0.68), (hx - hrx * 0.22, hy - hry * 1.02),
            (hx + hrx * 0.55, hy - hry * 0.88), (hx + hrx * 0.98, hy - hry * 0.12), (hx + hrx * 0.94, hy + hry * 0.6),
            (hx + hrx * 0.35, hy + hry * 0.98), (hx - hrx * 0.5, hy + hry * 0.96), (hx - hrx * 0.98, hy + hry * 0.55)]
    tp = F._tip_pose(V["tip"], e.get("tip", -0.1) - k * 0.12 + _pv(c, "tip"), _pv(c, "sway"))
    tp = [(x - k * 4, y) for x, y in tp]
    hood = c.union(M(rough(catmull(body, True, 10), V["rough"], 8, freq=4)), M(tube_pts(tp, V["tipw"])))
    c.paint2(hood, "cloth", base=PAL["hood"][0], shadow=PAL["hood"][1], light=PAL["hood"][2], thickness=26,
             bounce="#e09a6a", seed=SEED + 50)
    # the centre seam has turned toward her left (image-left of centre now runs over the crown toward the back)
    seam = [(hx - 6 - sh_, hy - hry + 4), (hx - 12 - sh_, hy - 20), (hx - 13 - sh_, hy - 6)]
    c.line(seam, 0.9, color="#2b1636", alpha=0.5, clip=hood)
    for j in range(5):
        px_, py_ = hx - 7.5 - sh_ - j * 1.3, hy - hry + 8 + j * 7
        c.line([(px_ - 2, py_ - 1.2), (px_ + 2, py_ + 1.2)], 0.55, color="#e0b0e0", alpha=0.85, taper=(1, 1))
        c.line([(px_ - 2, py_ + 1.2), (px_ + 2, py_ - 1.2)], 0.55, color="#e0b0e0", alpha=0.85, taper=(1, 1))
    # the patch on her left side is now round toward the far edge
    pt = M(rough(ellipse_pts(hx + hrx * 0.78, hy - hry * 0.38, 6.0, 6.5, rot=0.5, seed=22), 0.6, 22)) * hood
    c.paint2(pt, "cloth", base="#4e6a3a", shadow="#1e2a20", light="#8aa86a", thickness=3, cast=0.4, seed=SEED + 55, detail=0.5)
    bell(c, tp[-1][0], tp[-1][1] + 3)

    fx, fy = d["fx"], d["fy"]
    # opening: shifted right and narrower on the far side
    ocx = hx + 3 + sh_
    opening = M(rough(catmull([(ocx - fx - 8, hy + 10), (ocx - fx * 0.6, hy - fy + 0), (ocx + fx * 0.4, hy - fy - 2),
                               (ocx + fx * 0.95, hy + 0), (ocx + fx * 0.9, hy + 26), (ocx + fx * 0.3, hy + fy + 16),
                               (ocx - fx * 0.6, hy + fy + 14), (ocx - fx - 6, hy + 30)], True, 8), 0.8, 13))
    c.paint2(opening, "cloth", base="#2a1530", shadow="#120818", light="#4a2a50", thickness=8, ink=0, cast=0, accents=0,
             rim=False, detail=0.3)
    # face outline: near (image-left) cheek full and round, far side flattened, with the chin moved right
    cx, cy = hx + 4 + sh_, hy + 16
    far = 1 - k * 0.38
    fo = [(-1.0, -0.1), (-0.66, -0.92), (0.2, -1.02), (0.86 * far + 0.08, -0.5), (0.9 * far + 0.06, 0.0),
          (0.86 * far + 0.08, 0.38), (0.62 * far + 0.12, 0.8), (0.22, 1.0), (-0.38, 0.92), (-0.86, 0.56)]
    face = M(rough(catmull([(cx + a * fx, cy + b * fy) for a, b in fo], True, 8), 0.5, 14))
    c.paint2(face, "skin", base=F.SKIN[0], shadow="#9a6070", light=F.SKIN[2], thickness=16, cast=0.9, seed=SEED + 52,
             bounce="#f08a6a", rim_amt=0.25, ink=d["ink"])
    # features: centre line moves toward the far edge
    fcx = cx + k * 11.0
    F._planes(c, d, e, face, (fcx, cy), fx, fy, R, RP, cx - k * 3)
    # a lit plane on the near cheek (it faces the camera now)
    c.glaze(M(ellipse_pts(cx - fx * 0.45, cy + fy * 0.2, fx * 0.32, fy * 0.3, seed=5)) * face, "#fff0d8", 0.12, 1.6, mode="mix")
    F._hair(c, V, d, e, hx + sh_ * 0.8, hy, fx, fy, opening, RP, SEED)
    lip = M(rough(tube_pts([(ocx - fx - 7, hy + 28), (ocx - fx - 1, hy - 2), (ocx, hy - fy + 3),
                            (ocx + fx * 0.85, hy - 2), (ocx + fx * 0.9 + 3, hy + 24)], [4, 6, 7, 6, 4]), 0.6, 9))
    c.paint2(lip, "cloth", base="#8a5498", shadow="#43234e", light="#c898c8", thickness=3, cast=0.6, seed=SEED + 53, detail=0.5)
    # eyes: near eye full, slid toward centre; far eye narrowed, against the far outline
    eyes = []
    for side, key in ((-1, "eyeL"), (1, "eyeR")):
        dx, dy, w, h, ir = d[key]
        if side < 0:
            eyes.append((side, fcx + dx * (1 - k * 0.12), cy + dy, w, h, ir, 0))
        else:
            eyes.append((side, fcx + dx * (1 - k * 0.42), cy + dy, w * (1 - k * 0.5), h, ir * (1 - k * 0.15), 1))
    for side, x, y, w, h, ir, kk in eyes:
        F._socket(c, d, x, y, w, h, face, RP)
    for side, x, y, w, h, ir, kk in eyes:
        F._eye(c, d, e, side, x, y, w, h, ir, kk, face, R, RP, SEED)
    for side, x, y, w, h, ir, kk in eyes:
        F._brow(c, d, e, side, x, y, w, h, kk, RP, SEED)
    # nose: the bridge shadow on the far side of the centre line, the tip a little past it
    F._nose(c, d, e, fcx + 1.5, cy, face, R, RP, SEED)
    e2 = dict(e)
    m = dict(e["mouth"])
    m["l"] = (m["l"][0] + 1.5, m["l"][1])         # near half of the mouth longer, far half foreshortened
    m["r"] = (m["r"][0] - 3.2, m["r"][1])
    e2["mouth"] = m
    F._mouth(c, d, e2, fcx + 0.5, cy, face, R, RP, SEED)
    F._freckles(c, d, e, fcx - 2, cy, R)
    return hood


def paint_se(scale, size=D2.FORAGER_SIZE, P=None, only=None):
    """3/4 front, redrawn: she has turned toward the image-right.  Near side = her right (scarf tail, basket strap,
    empty mitten, striped leg); far side = her left (staff + lantern ahead of her, green leg).  Boots and cloak in 3/4."""
    c = _canvas(size, scale, P, only, "se")
    M = c.mask
    aw = V["arm"]
    sh = SH
    # basket on her right hip/back: image-left and a little behind, seen at an angle (narrower)
    c.part("basket")
    basket(c, 64, sh + 12, 22, 48, -0.16, SEED)
    # staff: out in front of her far side
    c.part("pole")
    staff(c, [(150, 240), (160, sh + 44), (172, sh - 24), (177, sh - 52)], [(176, sh - 44), (188, sh - 56), (198, sh - 55)],
          knot=[(170, sh - 30), (164, sh - 34), (162, sh - 40)])
    c.part("lantern")
    lantern(c, 198, sh - 44, SEED)
    c.part("moth")
    moth(c, 211, sh - 52)
    LANTERN["se"] = (198.0, sh - 44 + 19.5)
    # legs: far (left, green) a little up and right, near (right, striped) forward
    def left_leg():
        c.part("leg1")
        stocking(c, (122, HEM - 4), (125, 236), False, SEED, bend=1.0)
        darn(c, 124, (HEM + 236) / 2 + 2)
        c.part("boot1")
        boot(c, "3q", 126, 1)

    def right_leg():
        c.part("leg0")
        stocking(c, (100, HEM - 4), (99, 238), True, SEED, bend=-1.0)
        c.part("boot0")
        boot(c, "3q", 97, 0)
    _legs(c, [(1, left_leg), (0, right_leg)])
    # cloak in 3/4: the near (image-left) side is wider, the far side narrows and the front opening shows the apron
    c.part("cloak")
    hp = [(86, sh - 2), (114, sh - 7), (138, sh - 1), (148, sh + 30), (160, HEM - 2), (154, HEM + 7), (143, HEM + 3),
          (134, HEM + 11), (121, HEM + 4), (108, HEM + 12), (93, HEM + 4), (80, HEM + 13), (67, HEM + 4), (56, HEM + 9),
          (52, HEM - 3), (66, sh + 32)]
    cloak_paint(c, hp, folds=([(70, sh + 44), (63, HEM - 12), (60, HEM + 2)], [(90, sh + 40), (86, HEM - 8), (84, HEM + 4)],
                              [(146, sh + 44), (152, HEM - 12)]),
                patches=((74, sh + 66, -0.2, "#7a3a5a"),))
    # the far arm reaches forward to the staff (behind the body line)
    c.part("farm")
    arm(c, [(134, sh + 8), (148, sh + 24), (158, sh + 36)], aw, 21, bounce=True)
    c.part("fmitt")
    mitten(c, 160, sh + 41, V["mitt"], SEED + 22, flip=True)
    # apron: turned, so it sits right of centre and is narrower on the far side
    c.part("apron")
    ap = [(100, sh + 24), (118, sh + 21), (136, sh + 25), (143, HEM - 4), (132, HEM + 2), (119, HEM - 1), (104, HEM + 6), (95, HEM - 2)]
    apron = M(rough(catmull(ap, True, 8), V["rough"] * 0.6, 12, freq=4))
    P2(c, apron, "apron", "cloth", thickness=10, flow="angle", flow_angle=90, seed=SEED + 12)
    pocket = M(rough(catmull([(108, sh + 54), (128, sh + 53), (128, sh + 70), (111, sh + 71)], True, 4), 0.6, 2))
    P2(c, pocket, "apron", "cloth", thickness=4, seed=SEED + 13, cast=0.5, detail=0.5)
    c.glaze(M(ellipse_pts(127, sh + 42, 4.5, 3.5, wobble=0.35, seed=9)), "#7a2a5a", 0.5, 0.8, mode="mix")
    c.glaze(M(ellipse_pts(104, HEM - 10, 6, 3, wobble=0.35, seed=10)), "#4a3a3a", 0.4, 1.0, mode="mix")
    P2(c, M(tube_pts([(123, sh + 49), (125, sh + 61)], [2.4, 2.4])), "wood", "wood", thickness=1.5, accents=0, cast=0.3, detail=0)
    P2(c, M(ellipse_pts(122.5, sh + 47.5, 3, 2.2, seed=2)), "wood", "wood", thickness=2, accents=0, detail=0)
    # belt wraps round: brass buckle right of centre, pouches on her right hip (near side), ladle at the far hip
    c.part("belt")
    belt = M(tube_pts([(80, sh + 29), (102, sh + 34), (122, sh + 35), (142, sh + 29)], [7, 7, 7, 6]))
    P2(c, belt, "leather", "leather", thickness=4, seed=SEED + 14)
    P2(c, M(catmull([(113, sh + 30), (122, sh + 30), (122, sh + 39), (113, sh + 39)], True, 3)), "brass", "metal", thickness=3,
       cast=0.2, detail=0)
    for (px_, py_, rx, ry, col, shd, li) in ((84, sh + 45, 7.5, 10, "#8c3a2a", "#3a1222", "#d06a48"),
                                             (97, sh + 50, 6, 8, "#c49a36", "#5a3a22", "#f4d276")):
        pm = M(rough(ellipse_pts(px_, py_, rx, ry, seed=int(px_)), 0.5, int(px_)))
        c.paint2(pm, "cloth", base=col, shadow=shd, light=li, thickness=6, seed=SEED + int(px_))
        c.line([(px_ - rx * 0.6, py_ - ry * 0.55), (px_ + rx * 0.6, py_ - ry * 0.65)], 0.9, alpha=0.9)
        c.line([(px_, py_ - ry * 0.6), (px_ - 2, py_ - ry - 2.5), (px_ - 4, py_ - ry - 1)], 0.6, alpha=0.8)
    P2(c, M(tube_pts([(136, sh + 32), (139, sh + 50), (140, sh + 63)], [3.2, 3.0, 2.8])), "wood", "wood", thickness=2)
    bowl = M(rough(ellipse_pts(141, sh + 70, 7.5, 7.0, rot=-0.15, seed=4), 0.9, 6, dents=1))
    P2(c, bowl, "metal", "metal", thickness=6, seed=SEED + 15)
    c.paint2(M(ellipse_pts(140, sh + 68.5, 5.0, 3.6, rot=-0.15, seed=5)), "metal", base="#4a4a68", shadow="#22223a",
             light="#8a92aa", thickness=2, cast=0, accents=0, rim=False, detail=0)
    # basket strap: over her near (right) shoulder and down to the basket at her hip
    c.part("basket")
    strap = M(tube_pts([(104, sh - 4), (88, sh + 6), (72, sh + 18)], [5, 5, 5]))
    P2(c, strap, "leather", "leather", thickness=3, seed=SEED + 14)
    # scarf: wrap turned with her, knot on her right front (near side, image-left of centre), long tail forward
    c.part("scarf")
    scarf_tail(c, [(100, sh + 10), (93, sh + 32), (87, sh + 50)], [12, 10, 9])
    P2(c, M(rough(tube_pts([(140, sh + 8), (146, sh + 20)], [8, 7]), 0.4, 6)), "scarf", "wool", thickness=5, seed=SEED + 19)
    scarf_wrap(c, [(86, sh + 2), (104, sh + 11), (126, sh + 12), (146, sh + 3)], [14, 16, 15, 12])
    P2(c, M(rough(ellipse_pts(102, sh + 12, 7.5, 6.5, seed=7), 0.5, 7)), "scarf", "wool", thickness=5, seed=SEED + 18)
    # near arm (her right): hangs at the near side, the empty mitten in front of the cloak edge
    c.part("barm")
    arm(c, [(88, sh + 6), (80, sh + 32), (76, sh + 54)], aw, 3)
    c.part("bmitt")
    mitten(c, 75, sh + 59, V["mitt"], SEED + 4)
    c.part("head")
    head_3q(c)
    c.part(None)
    return finish(c)


# ---------------------------------------------------------------------------------------------- NE: 3/4 back
def paint_ne(scale, size=D2.FORAGER_SIZE, P=None, only=None):
    """3/4 back: she faces up-right, away from us.  Near side = her left (staff arm reaching ahead to the image-right,
    green leg); far side = her right.  The basket rides on her back; a sliver of cheek and the nose tip show past the hood."""
    c = _canvas(size, scale, P, only, "ne")
    M = c.mask
    aw = V["arm"]
    sh = SH
    # staff ahead of her (image-right, further away than she is: drawn first)
    c.part("pole")
    staff(c, [(152, 236), (158, sh + 44), (166, sh - 24), (170, sh - 52)], [(169, sh - 44), (181, sh - 56), (191, sh - 55)],
          knot=[(164, sh - 30), (158, sh - 34), (156, sh - 40)])
    c.part("lantern")
    lantern(c, 191, sh - 44, SEED)
    c.part("moth")
    moth(c, 204, sh - 52)
    LANTERN["ne"] = (191.0, sh - 44 + 19.5)
    # far (right) arm: mostly hidden, its mitten peeks out at the far side
    c.part("barm")
    arm(c, [(134, sh + 6), (144, sh + 30), (148, sh + 50)], aw, 3)
    c.part("bmitt")
    mitten(c, 149, sh + 55, V["mitt"], SEED + 4, flip=True)
    # legs from behind at an angle: far (right, striped) higher and to the right, near (left, green) lower-left
    def right_leg():
        c.part("leg0")
        stocking(c, (124, HEM - 4), (127, 236), True, SEED, bend=1.0)
        c.part("boot0")
        boot(c, "heel", 128, 0)

    def left_leg():
        c.part("leg1")
        stocking(c, (101, HEM - 4), (99, 238), False, SEED, bend=-1.2)
        darn(c, 100, (HEM + 238) / 2 + 2)
        c.part("boot1")
        boot(c, "heel", 98, 1)
    _legs(c, [(0, right_leg), (1, left_leg)])
    # cloak from behind, turned: the near (image-left) side wider
    c.part("cloak")
    hp = [(80, sh), (110, sh - 6), (136, sh - 1), (148, sh + 30), (158, HEM - 2), (151, HEM + 7), (140, HEM + 3), (130, HEM + 11),
          (117, HEM + 4), (103, HEM + 12), (89, HEM + 4), (75, HEM + 13), (62, HEM + 4), (54, HEM + 8), (52, HEM - 4), (66, sh + 32)]
    cloak_paint(c, hp, folds=([(70, sh + 44), (63, HEM - 12), (60, HEM + 2)], [(106, sh + 10), (104, HEM - 6), (106, HEM + 6)],
                              [(138, sh + 44), (146, HEM - 12)]),
                patches=((84, sh + 70, 0.2, "#7a3a5a"),))
    # near (left) arm reaching forward to the staff: the sleeve runs from her shoulder out to the image-right
    c.part("farm")
    arm(c, [(128, sh + 6), (146, sh + 24), (160, sh + 34)], aw, 21, bounce=True)
    c.part("fmitt")
    mitten(c, 162, sh + 39, V["mitt"], SEED + 22, flip=True)
    # basket on her back, a little toward her right (image-right of centre), strap over the left shoulder
    c.part("basket")
    strap = M(tube_pts([(96, sh - 4), (104, sh + 14), (110, sh + 24)], [5, 5, 5]))
    P2(c, strap, "leather", "leather", thickness=3, seed=SEED + 14)
    basket(c, 118, sh + 32, 24, 46, 0.06, SEED)
    c.part("scarf")
    scarf_wrap(c, [(82, sh - 2), (102, sh + 4), (122, sh + 4), (138, sh - 2)], [13, 14, 14, 12])
    c.part("head")
    hood = hood_back(c, dx=-8.0, seam_dx=-10.0)
    # cheek, nose tip and a lock of hair just past the hood's far edge (painted after, clipped to outside the hood)
    out = 1.0 - hood
    cx, cy = HX + HRX * 0.86 - 2, HY + 22
    cheek = M(rough(catmull([(cx - 8, cy - 14), (cx + 3, cy - 12), (cx + 7, cy - 2), (cx + 10, cy + 3), (cx + 6, cy + 6),
                             (cx + 5, cy + 14), (cx - 4, cy + 20), (cx - 10, cy + 6)], True, 6), 0.35, 14)) * out
    c.paint2(cheek, "skin", base=F.SKIN[0], shadow="#9a6070", light=F.SKIN[2], thickness=5, cast=0.3, seed=SEED + 52,
             rim_amt=0.3, ink=1.0)
    c.glaze(M(ellipse_pts(cx + 4, cy + 2, 6, 4, seed=5)) * cheek, "#e06a58", 0.25, 1.6, mode="mix")
    tipm = M(ellipse_pts(cx + 9, cy + 1.5, 2.8, 2.5, seed=5)) * out
    c.paint2(tipm, "skin", base="#f0b896", shadow="#a8687a", light="#fff0dc", thickness=3, cast=0.5, accents=0, detail=0, ink=0.55,
             rim=False)
    lock = M(tube_pts([(cx + 1, cy - 16), (cx + 4, cy - 8), (cx + 2, cy - 2)], [5, 4, 0.5])) * out
    c.paint2(lock, "hair", base=PAL["hair"][0], shadow=PAL["hair"][1], light=PAL["hair"][2], thickness=3, cast=0.5,
             seed=SEED + 60, flow="contour", ink=1.0)
    c.part(None)
    return finish(c)
