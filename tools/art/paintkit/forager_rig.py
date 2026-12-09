"""FS-3a: posable forager painter.

The approved forager (designs2.forager_front, variant "B" body + face A head) is painted by code at fixed coordinates.
This module re-runs that exact painter, but every point passes through a per-part transform before it is rasterised.
With the rest pose all transforms are the identity, so the rest pose paints the approved sprite (checked by
fs3_rest_check).  Parts are only translated / bent (not rotated) wherever possible, because Paintkit generates brush
texture relative to each part's own bounding box: translation keeps the texture, rotation re-rolls it.

    forager_posed(pose, scale, size=ANIM_SIZE) -> taller canvas for animation frames (room for the forward boot;
                                                  only the paper-grain noise differs from the standard canvas)
    forager_posed(pose, scale)                 -> Canvas of the whole posed figure (method A frames)
    forager_posed(pose, scale, only={"leg0"})  -> one part alone (method B cut-out layers)

The painter source is taken from designs2.forager_front at import time and part markers are inserted, so the
approved painter stays the single source of the design.
"""
from __future__ import annotations

import inspect
import math

import numpy as np

import designs2 as D2
import face
from paintkit2 import Canvas

PARTS = ("basket", "barm", "bmitt", "leg0", "boot0", "leg1", "boot1", "cloak", "apron", "belt", "scarf", "pole", "lantern", "moth",
         "farm", "fmitt", "head")

REST = dict(
    bob=0.0,                       # body up/down (units, + = down)
    foot0=(0.0, 0.0), foot1=(0.0, 0.0),   # image-left / image-right boot offsets (character's right / left)
    bhand=(0.0, 0.0), fhand=(0.0, 0.0),   # back-arm / front-arm hand offsets (relative to the bobbing body)
    pole_rot=0.0,                  # staff rotation about the front hand (rad, + = clockwise on screen)
    lantern_rot=0.0,               # lantern pendulum about its hook (rad)
    hem_dx=0.0, hem_lift=0.0,      # cloak hem sway sideways / lift (+ lifts image-right side)
    scarf_dx=0.0,                  # scarf tail sway
    basket_dy=0.0,                 # basket bounce on top of the bob
    head_dy=0.0,                   # head lag on top of the bob
    tip=0.0, sway=0.0,             # hood tip angle / curl (added to the expression's)
    moth=(0.0, 0.0),
    yaw=0.0,                       # head turn toward image-right (rad): features rotate on a sphere, hood outline stays
    shift=None,                    # {part: (cx, kx, dx, dy)} view offsets: x' = cx + (x - cx) * kx + dx, y' = y + dy
    lean=(0.0, 0.0),               # FS-3b-3: upper-body shear (units at the hood top; 0 at the hem; legs/boots unaffected)
    blink=0.0,                     # FS-3b-3: 0 open, 0.5 half, 1 closed (views that show the eyes)
)


def pose(**kw):
    p = dict(REST)
    p.update(kw)
    return p


# ---------------------------------------------------------------------------------------------- transforms
def _clamp01(t):
    return 0.0 if t < 0 else 1.0 if t > 1 else t


def _rot(p, piv, a):
    if a == 0.0:
        return p
    cs, sn = math.cos(a), math.sin(a)
    x, y = p[0] - piv[0], p[1] - piv[1]
    return (piv[0] + x * cs - y * sn, piv[1] + x * sn + y * cs)


class PosedCanvas(Canvas):
    """Canvas whose mask() and stroke() pass points through the current part's transform."""

    xf = None
    enabled = True
    oy = 0.0                       # FS-3b-3: whole-figure vertical offset (units): headroom on the animation canvas

    def setup(self, P, v, only):
        self.P, self.v, self.only = P, v, only
        sh = v["sh"]
        self.hem = 240 - v["leg"]
        self.sh = sh

    # -- part transforms ------------------------------------------------------------------------
    def part(self, name):
        self.enabled = self.only is None or name in self.only
        self.cur = name
        P, sh, hem = self.P, self.sh, self.hem
        bob = P["bob"]
        if name is None:
            self.xf = None
            return
        if name == "basket":
            dy = bob + P["basket_dy"]
            self.xf = lambda p: (p[0], p[1] + dy)
        elif name in ("barm", "farm"):
            a = (86, sh + 8) if name == "barm" else (139, sh + 8)
            b = (68, sh + 56) if name == "barm" else (153, sh + 42)
            hx, hy = P["bhand"] if name == "barm" else P["fhand"]
            ax, ay = b[0] - a[0], b[1] - a[1]
            L2 = ax * ax + ay * ay

            def xf(p, a=a, ax=ax, ay=ay, L2=L2, hx=hx, hy=hy):
                w = _clamp01(((p[0] - a[0]) * ax + (p[1] - a[1]) * ay) / L2)
                return (p[0] + w * hx, p[1] + bob + w * hy)
            self.xf = xf
        elif name in ("bmitt", "fmitt"):
            hx, hy = P["bhand"] if name == "bmitt" else P["fhand"]
            self.xf = lambda p: (p[0] + hx, p[1] + bob + hy)
        elif name in ("leg0", "leg1"):
            fx, fy = P["foot0"] if name == "leg0" else P["foot1"]
            top, low = hem - 4, 228.0
            kx = (P.get("knee") or (0.0, 0.0))[0 if name == "leg0" else 1]   # FS-5: knee bend (units, sideways)

            def xf(p):
                w = _clamp01((p[1] - top) / (low - top))
                return (p[0] + w * fx + kx * 4.0 * w * (1.0 - w), p[1] + (1 - w) * bob + w * fy)
            self.xf = xf
        elif name in ("boot0", "boot1"):
            fx, fy = P["foot0"] if name == "boot0" else P["foot1"]
            self.xf = lambda p: (p[0] + fx, p[1] + fy)
        elif name in ("cloak", "apron", "belt"):
            dx, lift = P["hem_dx"], P["hem_lift"]
            y0, y1 = sh + 40, hem + 12

            def xf(p):
                w = _clamp01((p[1] - y0) / (y1 - y0)) ** 2
                side = max(-1.0, min(1.0, (p[0] - 112) / 50.0))
                return (p[0] + dx * w, p[1] + bob - lift * w * side)
            self.xf = xf
        elif name == "scarf":
            sdx = P["scarf_dx"]

            def xf(p):
                w = _clamp01((p[1] - (sh + 12)) / 40.0)
                return (p[0] + sdx * w, p[1] + bob)
            self.xf = xf
        elif name in ("pole", "lantern", "moth"):
            piv = (153, sh + 47)
            hx, hy = P["fhand"]
            ang = P["pole_rot"]
            hook = (192, sh - 44)
            la = P["lantern_rot"]
            mx, my = P["moth"] if name == "moth" else (0.0, 0.0)
            # the lantern keeps hanging (counter-rotate the pole's tilt, then swing)
            swing = (la - ang) if name in ("lantern", "moth") else None

            def xf(p):
                if swing is not None:
                    p = _rot((p[0] + mx, p[1] + my), hook, swing)
                p = _rot(p, piv, ang)
                return (p[0] + hx, p[1] + bob + hy)
            self.xf = xf
        elif name == "head":
            dy = bob + P["head_dy"]
            yaw = P.get("yaw", 0.0)
            if yaw == 0.0:
                self.xf = lambda p: (p[0], p[1] + dy)
            else:
                hx, hy = self.v["head"][0], self.v["head"][1]
                cx, cy, rf, fall = hx + 4, hy + 16, 34.0, 50.0

                def xf(p):
                    u = max(-1.0, min(1.0, (p[0] - cx) / rf))
                    a = math.asin(u) + yaw
                    u2 = math.sin(min(a, math.pi / 2))
                    d = math.hypot(p[0] - cx, (p[1] - cy) * 0.9) / fall
                    w = max(0.0, 1.0 - d ** 3)
                    return (p[0] + w * rf * (u2 - u), p[1] + dy)
                self.xf = xf
        else:
            raise KeyError(name)
        sh_ = (P.get("shift") or {}).get(name)
        if sh_ is not None:
            base = self.xf or (lambda p: p)
            cx_, kx_, dx_, dy_ = sh_
            self.xf = lambda p: (lambda q: (cx_ + (q[0] - cx_) * kx_ + dx_, q[1] + dy_))(base(p))

    # -- lean (FS-3b-3): the upper body shears forward, scaled by height above the hem -----------
    def _lean(self, pts):
        lx, ly = self.P.get("lean", (0.0, 0.0))
        if (lx == 0.0 and ly == 0.0) or getattr(self, "cur", None) in (None, "leg0", "leg1", "boot0", "boot1"):
            return pts
        y0, y1 = self.hem + 12.0, self.sh - 70.0          # 0 at the hem line, 1 at the top of the hood
        out = []
        for x, y in pts:
            w = _clamp01((y0 - y) / (y0 - y1))
            out.append((x + lx * w, y + ly * w))
        return out

    # -- drawing hooks --------------------------------------------------------------------------
    def mask(self, pts, ss=3):
        if not self.enabled:
            return np.zeros((self.H, self.W), np.float32)
        if self.xf is not None:
            pts = self._lean([self.xf(p) for p in pts])
        if self.oy:
            pts = [(x, y + self.oy) for x, y in pts]
        return super().mask(pts, ss)

    def stroke(self, pts_units, width_units, color, alpha=1.0, taper=(0.2, 1.0, 0.25), clip=None):
        if not self.enabled:
            return
        if self.xf is not None:
            pts_units = self._lean([self.xf(p) for p in pts_units])
        if self.oy:
            pts_units = [(x, y + self.oy) for x, y in pts_units]
        super().stroke(pts_units, width_units, color, alpha, taper, clip)


# ---------------------------------------------------------------------------------------------- painter source
def _build_painter():
    src = inspect.getsource(D2.forager_front)
    lines = src.splitlines()
    out = []
    marks = [
        ("# ---------------- basket", 'c.part("basket")'),
        ("# ---------------- back arm", 'c.part("barm")'),
        ("mitten(c, 66, sh + 61", 'c.part("bmitt")'),
        ("# ---------------- cloak", 'c.part("cloak")'),
        ("# ---------------- apron", 'c.part("apron")'),
        ("# ---------------- belt", 'c.part("belt")'),
        ("# ---------------- scarf", 'c.part("scarf")'),
        ("# ---------------- front arm, pole", 'c.part("pole")'),
        ("lantern(c, 192, sh - 44", 'c.part("lantern")'),
        ("if B:  # a moth", 'c.part("moth")'),
        ("farm = M(tube_pts", 'c.part("farm")'),
        ("mitten(c, 153, sh + 47", 'c.part("fmitt")'),
        ("(head_fn or _head)(c", 'c.part("head")'),
        ("c.silhouette(1.5)", "c.part(None)"),
    ]
    found = set()
    for ln in lines:
        s = ln.strip()
        ind = ln[: len(ln) - len(ln.lstrip())]
        for key, call in marks:
            if s.startswith(key) and key not in found:
                out.append(ind + call)
                found.add(key)
                break
        if s.startswith("def forager_front("):
            ln = ('def _posed(P, variant="B", scale=2.0, expression="neutral", seed=11, head_fn=None, only=None, '
                  'size=FORAGER_SIZE) -> Canvas:')
        elif s.startswith("c = Canvas(*FORAGER_SIZE"):
            ln = ind + "c = PosedCanvas(*size, scale, seed=seed)\n" + ind + "c.oy = _anim_pad(size)\n" + ind + "c.setup(P, V[variant], only)"
        elif "(hem - 12) * c.s" in s:
            ln = ln.replace("(hem - 12) * c.s", '(hem - 12 + c.P["bob"] + c.oy) * c.s')
        out.append(ln)
        if s.startswith("for i, (top, bot, bx) in enumerate(legs):"):
            out.append(ind + '    c.part("leg%d" % i)')
        if s.startswith('k = v["boot"]'):
            out.insert(len(out) - 1, ind + 'c.part("boot%d" % i)')
    missing = [k for k, _ in marks if k not in found]
    if missing:
        raise RuntimeError("forager_front changed; markers not found: %s" % missing)
    ns = dict(vars(D2))
    ns["PosedCanvas"] = PosedCanvas
    ns["_anim_pad"] = lambda size: anim_pad(size)
    exec(compile("\n".join(out), "<forager_rig:_posed>", "exec"), ns)
    return ns["_posed"]


_POSED = _build_painter()


# Animation canvas (FS-3b-3): 34 units of room below for the forward boot, and ANIM_PAD units of headroom above (the
# figure is drawn ANIM_PAD lower) so the hood curl isn't clipped when she rises in the run.  24.2 units = 26 px at the
# export scale (PX_PER_UNIT x 2) = 13 px in game, so the shift lands on whole pixels.
ANIM_PAD = 24.2
ANIM_SIZE = (D2.FORAGER_SIZE[0], D2.FORAGER_SIZE[1] + 34 + 25)


def anim_pad(size):
    return ANIM_PAD if tuple(size) == ANIM_SIZE else 0.0


def forager_posed(P, scale, expression="neutral", seed=11, blink=0.0, only=None, size=D2.FORAGER_SIZE):
    """The approved forager (face A, neutral) in pose P.  Hood tip/curl come from the pose on top of the expression."""
    ex = P.get("expr", expression)        # FS-5: a pose may carry its expression (harvest: determined -> pleased)
    expression = ex
    if P["tip"] or P["sway"]:
        e = dict(face.EX[expression])
        e["tip"] = e.get("tip", 0.0) + P["tip"]
        e["sway"] = e.get("sway", 0.0) + P["sway"]
        ex = "_fs3_pose"
        face.EX[ex] = e
    blink = blink or P.get("blink", 0.0)
    return _POSED(P, "B", scale, ex, seed, head_fn=face.make_head("A", blink), only=only,
                  size=size)
