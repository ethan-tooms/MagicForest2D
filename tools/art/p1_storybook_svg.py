"""VX-1 / P1 "Ink Storybook" art generator.

Writes SVG art for the forest vignette into game/assets/vx1/p1/ plus a
manifest (rig.json) with foot anchors and joint positions for cutout rigs.

Style recipe (docs/ART_EXPLORATION_PLAN.md R1/R3):
  - hand-wobbled shapes, dark ink contours (thicker on the silhouette)
  - graphic shadow masses clipped inside each shape, a few hatch strokes
  - cool desaturated forest; warm accents only on the player, lantern, glowcaps
  - creatures: one big shape + one strange feature

Run:  python tools/art/p1_storybook_svg.py
Only the Python standard library is used.
"""
from __future__ import annotations

import json
import math
import random
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "game" / "assets" / "vx1" / "p1"

INK = "#140f1f"

# ----------------------------------------------------------------- palette --
P = {
    # forest
    "ground": "#22403d", "ground_dk": "#162b2c", "ground_lt": "#36594d", "path": "#4a6a55",
    "path_lt": "#5f7f60", "moss": "#4f7a3a", "moss_lt": "#7aa14c", "rim": "#0d1a1e",
    "bark": "#3b3049", "bark_dk": "#241c31", "bark_lt": "#5b4a66",
    "leaf": "#1d2d44", "leaf_dk": "#111a2b", "leaf_lt": "#2f4a68", "moon": "#8fd4d0",
    "fern": "#2a4f45", "fern_dk": "#17302c", "fern_lt": "#4d7a5d",
    "stone": "#4a4f63", "stone_dk": "#30334a",
    # glowcap
    "cap": "#2f347a", "cap_dk": "#1e2158", "cap_lt": "#4a55b0", "spot": "#7df5e6",
    "gill": "#ffc65a", "gill_dk": "#ff9636", "stem": "#d9ccb6", "stem_dk": "#a8977f",
    # snoutroot
    "hide": "#7a5660", "hide_dk": "#523845", "hide_lt": "#9c7276", "belly": "#b48c7c",
    "snout": "#8d6660", "root": "#cfa781", "root_dk": "#9a7656", "eye": "#f5edda",
    # player
    "hood": "#6b4c9a", "hood_dk": "#47306f", "hood_lt": "#8a6cb8", "skin": "#f1d3b3",
    "skin_dk": "#c99a82", "scarf": "#d9692b", "scarf_dk": "#a5451d", "apron": "#efe0bf",
    "apron_dk": "#c9b48f", "cloak": "#3f4f7a", "cloak_dk": "#2b3658", "boot": "#3b2418",
    "basket": "#b07a3a", "basket_dk": "#7a5226", "pole": "#6b4a2e", "brass": "#e0a948",
    "lamp": "#ffe3a0",
}


# ----------------------------------------------------------------- helpers --
def fmt(v: float) -> str:
    return f"{v:.1f}"


def blob(cx, cy, rx, ry, n=14, irr=0.12, rng=None, rot=0.0):
    rng = rng or random.Random(1)
    pts = []
    for i in range(n):
        a = rot + i / n * math.tau
        r = 1.0 + rng.uniform(-irr, irr)
        pts.append((cx + math.cos(a) * rx * r, cy + math.sin(a) * ry * r))
    return pts


def jitter(pts, amt, rng):
    return [(x + rng.uniform(-amt, amt), y + rng.uniform(-amt, amt)) for x, y in pts]


def smooth_closed(pts, t=1.0) -> str:
    n = len(pts)
    d = f"M{fmt(pts[0][0])},{fmt(pts[0][1])}"
    for i in range(n):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6 * t, p1[1] + (p2[1] - p0[1]) / 6 * t)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6 * t, p2[1] - (p3[1] - p1[1]) / 6 * t)
        d += f" C{fmt(c1[0])},{fmt(c1[1])} {fmt(c2[0])},{fmt(c2[1])} {fmt(p2[0])},{fmt(p2[1])}"
    return d + " Z"


def smooth_open(pts, t=1.0) -> str:
    n = len(pts)
    d = f"M{fmt(pts[0][0])},{fmt(pts[0][1])}"
    for i in range(n - 1):
        p0 = pts[max(i - 1, 0)]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[min(i + 2, n - 1)]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6 * t, p1[1] + (p2[1] - p0[1]) / 6 * t)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6 * t, p2[1] - (p3[1] - p1[1]) / 6 * t)
        d += f" C{fmt(c1[0])},{fmt(c1[1])} {fmt(c2[0])},{fmt(c2[1])} {fmt(p2[0])},{fmt(p2[1])}"
    return d


def leaf_path(base, tip, width, bend=0.0) -> str:
    """Pointed leaf / blade from base to tip."""
    bx, by = base
    tx, ty = tip
    mx, my = (bx + tx) / 2, (by + ty) / 2
    dx, dy = tx - bx, ty - by
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    c1 = (mx + nx * width + dx * bend, my + ny * width + dy * bend)
    c2 = (mx - nx * width * 0.7 + dx * bend, my - ny * width * 0.7 + dy * bend)
    return (f"M{fmt(bx)},{fmt(by)} Q{fmt(c1[0])},{fmt(c1[1])} {fmt(tx)},{fmt(ty)} "
            f"Q{fmt(c2[0])},{fmt(c2[1])} {fmt(bx)},{fmt(by)} Z")


class Svg:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.defs: list[str] = []
        self.body: list[str] = []
        self._id = 0

    def uid(self, p="c"):
        self._id += 1
        return f"{p}{self._id}"

    def path(self, d, fill="none", stroke=None, sw=0.0, op=1.0, extra=""):
        s = f'<path d="{d}" fill="{fill}"'
        if stroke:
            s += f' stroke="{stroke}" stroke-width="{fmt(sw)}" stroke-linejoin="round" stroke-linecap="round"'
        if op < 1.0:
            s += f' opacity="{op:.2f}"'
        self.body.append(s + f" {extra}/>")

    def inked(self, d, fill, shade=None, light=None, sw=3.2, hatch=None):
        """Filled shape + clipped shadow/light masses + ink contour."""
        cid = self.uid()
        self.defs.append(f'<clipPath id="{cid}"><path d="{d}"/></clipPath>')
        self.path(d, fill=fill)
        if shade or light or hatch:
            self.body.append(f'<g clip-path="url(#{cid})">')
            if shade:
                for sd, col in shade:
                    self.path(sd, fill=col)
            if light:
                for ld, col in light:
                    self.path(ld, fill=col)
            if hatch:
                for hd in hatch:
                    self.path(hd, stroke=INK, sw=1.3, op=0.55)
            self.body.append("</g>")
        self.path(d, stroke=INK, sw=sw)

    def raw(self, s):
        self.body.append(s)

    def save(self, name):
        OUT.mkdir(parents=True, exist_ok=True)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
               f'viewBox="0 0 {self.w} {self.h}"><defs>{"".join(self.defs)}</defs>'
               f'{"".join(self.body)}</svg>')
        (OUT / f"{name}.svg").write_text(svg, encoding="utf-8")


def hatches(x0, y0, x1, y1, n, ang_deg=50, length=10, rng=None):
    rng = rng or random.Random(3)
    out = []
    a = math.radians(ang_deg)
    for _ in range(n):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        l = length * rng.uniform(0.6, 1.2)
        out.append(f"M{fmt(x)},{fmt(y)} L{fmt(x + math.cos(a) * l)},{fmt(y + math.sin(a) * l)}")
    return out


MANIFEST: dict = {}


# ------------------------------------------------------------------ ground --
def ground():
    rng = random.Random(10)
    W, H = 2600, 1500
    s = Svg(W, H)
    cx, cy = W / 2, H / 2
    # dimetric clearing: ellipse with 2:1 ratio, ragged edge
    outer = blob(cx, cy, 1180, 590, n=40, irr=0.08, rng=rng)
    s.path(smooth_closed(outer), fill=P["rim"])
    mid = blob(cx, cy + 10, 1100, 545, n=40, irr=0.06, rng=rng)
    s.inked(smooth_closed(mid), P["ground"],
            shade=[(smooth_closed(blob(cx - 260, cy + 260, 900, 330, 24, 0.15, rng)), P["ground_dk"])],
            light=[(smooth_closed(blob(cx + 180, cy - 140, 420, 170, 24, 0.22, rng)), P["ground_lt"])],
            sw=5)
    # worn walking path through the middle
    path_pts = blob(cx + 40, cy + 20, 620, 250, n=24, irr=0.18, rng=rng, rot=0.3)
    s.path(smooth_closed(path_pts), fill=P["path"], op=0.45)
    s.path(smooth_closed(blob(cx + 120, cy - 20, 300, 110, 18, 0.25, rng)), fill=P["path_lt"], op=0.25)
    # leaf litter: many small leaves in muted autumn-night tones break up the flat floor
    litter = ["#2f4a3f", "#3c3550", "#4d4a3a", "#26383a", "#5a4a3e", "#33504a"]
    for _ in range(520):
        x, y = cx + rng.uniform(-1080, 1080), cy + rng.uniform(-520, 520)
        if ((x - cx) / 1090) ** 2 + ((y - cy) / 540) ** 2 > 0.97:
            continue
        a = rng.uniform(0, math.tau)
        l = rng.uniform(9, 18)
        s.path(leaf_path((x, y), (x + math.cos(a) * l, y + math.sin(a) * l * 0.5), l * 0.32),
               fill=rng.choice(litter), op=rng.uniform(0.55, 0.9))
    # moss patches
    for _ in range(14):
        x = cx + rng.uniform(-950, 950)
        y = cy + rng.uniform(-420, 420)
        if ((x - cx) / 1050) ** 2 + ((y - cy) / 520) ** 2 > 0.95:
            continue
        s.path(smooth_closed(blob(x, y, rng.uniform(40, 110), rng.uniform(18, 45), 12, 0.3, rng)),
               fill=P["moss"], op=0.75)
    # roots crawling over the floor
    for _ in range(9):
        x, y = cx + rng.uniform(-900, 900), cy + rng.uniform(-380, 380)
        pts = [(x, y)]
        ang = rng.uniform(0, math.tau)
        for _ in range(5):
            ang += rng.uniform(-0.6, 0.6)
            x += math.cos(ang) * 60
            y += math.sin(ang) * 30
            pts.append((x, y))
        d = smooth_open(pts)
        s.path(d, stroke=INK, sw=15)              # ink contour
        s.path(d, stroke=P["bark"], sw=11)        # root body
        s.path(smooth_open([(px + 1, py - 3) for px, py in pts]), stroke=P["bark_lt"], sw=3, op=0.7)  # moonlit top edge
    # pebbles and grass tufts
    for _ in range(40):
        x, y = cx + rng.uniform(-1000, 1000), cy + rng.uniform(-470, 470)
        if ((x - cx) / 1080) ** 2 + ((y - cy) / 540) ** 2 > 0.9:
            continue
        if rng.random() < 0.35:
            s.inked(smooth_closed(blob(x, y, rng.uniform(8, 18), rng.uniform(5, 10), 8, 0.2, rng)),
                    P["stone"], shade=[(smooth_closed(blob(x - 3, y + 4, 14, 6, 8, 0.2, rng)), P["stone_dk"])], sw=2)
        else:
            for k in range(rng.randint(3, 6)):
                a = math.radians(-90 + rng.uniform(-45, 45))
                l = rng.uniform(10, 24)
                s.path(f"M{fmt(x + k * 3)},{fmt(y)} Q{fmt(x + k * 3 + math.cos(a) * l * 0.3)},{fmt(y - l * 0.6)} "
                       f"{fmt(x + k * 3 + math.cos(a) * l)},{fmt(y + math.sin(a) * l)}",
                       stroke=P["moss_lt"], sw=2.2)
    s.save("ground")
    MANIFEST["ground"] = {"size": [W, H], "anchor": [cx, cy]}


# -------------------------------------------------------------------- tree --
def tree(name, seed, w=560, h=820, lean=0.0, knot_eye=True):
    rng = random.Random(seed)
    s = Svg(w, h)
    fx, fy = w / 2, h - 40
    # roots splaying on the ground (dimetric ellipse footprint)
    for i in range(6):
        a = math.pi * (0.05 + i / 5 * 0.9) + rng.uniform(-0.15, 0.15)
        ex, ey = fx + math.cos(a) * rng.uniform(110, 170) * (1 if i % 2 else -1), fy + rng.uniform(-6, 22)
        d = leaf_path((fx + (ex - fx) * 0.1, fy - 30), (ex, ey), rng.uniform(16, 24), 0.05)
        s.inked(d, P["bark"], shade=[(leaf_path((fx, fy - 20), (ex, ey + 6), 10), P["bark_dk"])], sw=3)
    # twisted trunk as a tapered ribbon
    pts_l, pts_r = [], []
    top = 300
    for i in range(12):
        t = i / 11
        y = fy - 20 - (fy - 20 - top) * t
        sway = math.sin(t * 3.2 + seed) * 28 + lean * t * 120
        half = 62 * (1 - t) + 26 * t + math.sin(t * 9 + seed) * 5
        pts_l.append((fx + sway - half, y))
        pts_r.append((fx + sway + half, y))
    trunk = smooth_open(pts_l) + " L" + smooth_open(list(reversed(pts_r)))[1:] + " Z"
    shade_strip = [(fx + math.sin(i / 11 * 3.2 + seed) * 28 + lean * i / 11 * 120 - 62 * (1 - i / 11) - 26 * i / 11 + 4,
                    fy - 20 - (fy - 20 - top) * i / 11) for i in range(12)]
    shade_d = smooth_open(shade_strip) + " L" + smooth_open(
        [(x + 34, y) for x, y in reversed(shade_strip)])[1:] + " Z"
    hatch = []
    for i in range(14):
        t = rng.uniform(0.05, 0.9)
        y = fy - 20 - (fy - 20 - top) * t
        x = fx + math.sin(t * 3.2 + seed) * 28 + lean * t * 120 + rng.uniform(-30, 30)
        hatch.append(f"M{fmt(x)},{fmt(y)} Q{fmt(x + 6)},{fmt(y - 18)} {fmt(x + 2)},{fmt(y - 40)}")
    s.inked(trunk, P["bark"], shade=[(shade_d, P["bark_dk"])],
            light=[(smooth_closed(blob(fx + 30, (fy + top) / 2, 14, 140, 10, 0.2, rng)), P["bark_lt"])],
            sw=4.5, hatch=hatch)
    if knot_eye:
        kx, ky = fx + math.sin(0.5 * 3.2 + seed) * 28 + lean * 60 + 10, (fy + top) / 2 + 10
        s.inked(smooth_closed(blob(kx, ky, 22, 13, 10, 0.1, rng)), P["bark_dk"], sw=3)
        s.path(smooth_closed(blob(kx + 3, ky, 7, 7, 8, 0.05, rng)), fill=P["moon"], op=0.9)  # unsettling glint
    # shelf fungi glowing on trunk
    for k in range(3):
        sx = fx + math.sin((0.25 + k * 0.12) * 3.2 + seed) * 28 - 40 + k * 6
        sy = fy - 140 - k * 26
        d = f"M{fmt(sx)},{fmt(sy)} q-26,-4 -30,10 q18,6 30,0 z"
        s.inked(d, P["spot"], sw=2)
    # canopy: clumped dark masses with moonlit rim on the upper right
    cxx = fx + math.sin(3.2 + seed) * 28 + lean * 120
    clumps = []
    for i in range(7):
        a = rng.uniform(math.pi * 1.05, math.pi * 1.95)
        r = rng.uniform(60, 150)
        clumps.append((cxx + math.cos(a) * r * 1.4, top + math.sin(a) * r * 0.8 - 40, rng.uniform(80, 120)))
    clumps.append((cxx, top - 30, 140))
    for (x, y, r) in clumps:
        pts = blob(x, y, r, r * 0.78, 16, 0.14, rng)
        rim = [(px + 14, py - 12) for px, py in pts]
        s.inked(smooth_closed(pts), P["leaf"],
                shade=[(smooth_closed(blob(x - r * 0.25, y + r * 0.35, r * 0.95, r * 0.55, 14, 0.18, rng)), P["leaf_dk"])],
                light=[(smooth_closed(blob(x + r * 0.35, y - r * 0.4, r * 0.55, r * 0.35, 12, 0.2, rng)), P["leaf_lt"])],
                sw=4)
        s.path(smooth_open(rim[10:15]), stroke=P["moon"], sw=2.4, op=0.7)
    # hanging moss strands
    for _ in range(8):
        x = cxx + rng.uniform(-170, 170)
        y = top + rng.uniform(20, 90)
        l = rng.uniform(40, 110)
        s.path(f"M{fmt(x)},{fmt(y)} q{fmt(rng.uniform(-8, 8))},{fmt(l / 2)} {fmt(rng.uniform(-4, 4))},{fmt(l)}",
               stroke=P["fern_lt"], sw=3, op=0.85)
    s.save(name)
    MANIFEST[name] = {"size": [w, h], "anchor": [fx, fy]}


# --------------------------------------------------------------------- fern --
def fern(name, seed, w=240, h=170, col="fern"):
    rng = random.Random(seed)
    s = Svg(w, h)
    fx, fy = w / 2, h - 12
    for i in range(9):
        a = math.radians(-160 + i * 17 + rng.uniform(-6, 6))
        l = rng.uniform(80, 120)
        tip = (fx + math.cos(a) * l, fy + math.sin(a) * l * 0.85)
        d = leaf_path((fx, fy), tip, rng.uniform(14, 20), 0.1)
        s.inked(d, P[col], shade=[(leaf_path((fx, fy + 4), tip, 7), P[col + "_dk"])], sw=2.4)
        s.path(f"M{fmt(fx)},{fmt(fy)} L{fmt(tip[0])},{fmt(tip[1])}", stroke=P[col + "_lt"], sw=1.4, op=0.8)
    s.save(name)
    MANIFEST[name] = {"size": [w, h], "anchor": [fx, fy]}


# -------------------------------------------------------------------- bush --
def bush(name, seed, w=300, h=200):
    rng = random.Random(seed)
    s = Svg(w, h)
    fx, fy = w / 2, h - 14
    clumps = [(fx + rng.uniform(-90, 90), fy - rng.uniform(40, 90), rng.uniform(46, 70)) for _ in range(5)]
    clumps.sort(key=lambda c: c[1])
    for x, y, r in clumps:
        pts = blob(x, y, r, r * 0.72, 14, 0.16, rng)
        s.inked(smooth_closed(pts), P["leaf"],
                shade=[(smooth_closed(blob(x - r * 0.2, y + r * 0.35, r, r * 0.5, 12, 0.2, rng)), P["leaf_dk"])],
                light=[(smooth_closed(blob(x + r * 0.3, y - r * 0.35, r * 0.5, r * 0.28, 10, 0.25, rng)), P["leaf_lt"])],
                sw=3.4)
        s.path(smooth_open([(px + 10, py - 8) for px, py in pts[9:13]]), stroke=P["moon"], sw=2, op=0.6)
    # a few pale berries: something to notice (and maybe forage later)
    for _ in range(rng.randint(3, 6)):
        x, y = fx + rng.uniform(-80, 80), fy - rng.uniform(30, 100)
        s.inked(smooth_closed(blob(x, y, 5, 5, 8, 0.1, rng)), "#d7c6e8", sw=1.8)
    s.save(name)
    MANIFEST[name] = {"size": [w, h], "anchor": [fx, fy]}


# ----------------------------------------------------------------- glowcap --
def glowcap():
    rng = random.Random(7)
    w, h = 200, 190
    s = Svg(w, h)
    fx, fy = w / 2, h - 12
    caps = [(-48, 70, 30), (8, 120, 44), (52, 60, 24), (-14, 46, 18), (30, 34, 14)]
    for dx, height, r in sorted(caps, key=lambda c: -c[1]):
        bx, by = fx + dx, fy - 4
        tx, ty = bx + rng.uniform(-10, 10), by - height
        stem = (f"M{fmt(bx - r * 0.18)},{fmt(by)} Q{fmt(bx - r * 0.3)},{fmt((by + ty) / 2)} {fmt(tx - r * 0.12)},{fmt(ty)} "
                f"L{fmt(tx + r * 0.12)},{fmt(ty)} Q{fmt(bx + r * 0.1)},{fmt((by + ty) / 2)} {fmt(bx + r * 0.18)},{fmt(by)} Z")
        s.inked(stem, P["stem"], shade=[(f"M{fmt(bx)},{fmt(by)} L{fmt(tx)},{fmt(ty)} L{fmt(tx + r * 0.2)},{fmt(ty)} L{fmt(bx + r * 0.3)},{fmt(by)} Z", P["stem_dk"])], sw=2.2)
        # glowing gills (underside, visible from the elevated camera as a crescent)
        gills = smooth_closed(blob(tx, ty + 2, r * 0.95, r * 0.28, 12, 0.05, rng))
        s.path(gills, fill=P["gill"])
        for k in range(7):
            gx = tx - r * 0.8 + k * r * 0.27
            s.path(f"M{fmt(tx)},{fmt(ty - 2)} L{fmt(gx)},{fmt(ty + r * 0.2)}", stroke=P["gill_dk"], sw=1.2)
        # cap dome
        cap = (f"M{fmt(tx - r)},{fmt(ty)} C{fmt(tx - r)},{fmt(ty - r * 1.1)} {fmt(tx + r)},{fmt(ty - r * 1.1)} "
               f"{fmt(tx + r)},{fmt(ty)} Q{fmt(tx)},{fmt(ty - r * 0.18)} {fmt(tx - r)},{fmt(ty)} Z")
        spots = [(smooth_closed(blob(tx + rng.uniform(-r * 0.6, r * 0.6), ty - rng.uniform(r * 0.25, r * 0.7),
                                     r * rng.uniform(0.08, 0.15), r * 0.07, 8, 0.2, rng)), P["spot"]) for _ in range(5)]
        s.inked(cap, P["cap"],
                shade=[(smooth_closed(blob(tx - r * 0.4, ty - r * 0.1, r * 0.8, r * 0.4, 10, 0.1, rng)), P["cap_dk"])],
                light=[(smooth_closed(blob(tx + r * 0.3, ty - r * 0.65, r * 0.4, r * 0.18, 10, 0.1, rng)), P["cap_lt"])] + spots,
                sw=2.8)
    s.save("glowcap")
    MANIFEST["glowcap"] = {"size": [w, h], "anchor": [fx, fy]}


# --------------------------------------------------------------- snoutroot --
SNOUT_W, SNOUT_H = 190, 130
SNOUT_FOOT = (88, 122)


def _part(name):
    return Svg(SNOUT_W, SNOUT_H), random.Random(sum(map(ord, name)))


def snoutroot():
    rig = {"size": [SNOUT_W, SNOUT_H], "foot": list(SNOUT_FOOT), "parts": {}}

    def save(svg, name, joint, z):
        svg.save(f"snoutroot_{name}")
        rig["parts"][name] = {"joint": list(joint), "z": z}

    # legs: stubby, back pair darker
    for name, (x, col, z) in {"leg_bl": (60, "hide_dk", 0), "leg_br": (112, "hide_dk", 0),
                              "leg_fl": (72, "hide", 3), "leg_fr": (124, "hide", 3)}.items():
        s, rng = _part(name)
        d = (f"M{x - 9},86 Q{x - 12},108 {x - 8},{SNOUT_FOOT[1] - 2} L{x + 8},{SNOUT_FOOT[1] - 2} "
             f"Q{x + 11},104 {x + 9},86 Z")
        s.inked(d, P[col], sw=2.6)
        for k in range(3):  # root-claws
            s.path(f"M{x - 6 + k * 6},{SNOUT_FOOT[1] - 2} q{-3 + k * 3},6 {-5 + k * 5},8", stroke=P["root_dk"], sw=2)
        save(s, name, (x, 88), z)
    # tail rootlet
    s, rng = _part("tail")
    s.path("M34,70 Q14,60 12,40 Q10,28 20,22", stroke=INK, sw=6)
    s.path("M34,70 Q14,60 12,40 Q10,28 20,22", stroke=P["root"], sw=3.5)
    save(s, "tail", (36, 70), 1)
    # body: one big potato shape, mossy back, hairy rootlets
    s, rng = _part("body")
    body = blob(88, 74, 56, 34, 16, 0.07, rng)
    hatch = hatches(50, 80, 110, 100, 14, 60, 9, rng)
    s.inked(smooth_closed(body), P["hide"],
            shade=[(smooth_closed(blob(80, 96, 60, 20, 12, 0.1, rng)), P["hide_dk"])],
            light=[(smooth_closed(blob(98, 60, 26, 10, 10, 0.2, rng)), P["hide_lt"])],
            sw=3.6, hatch=hatch)
    s.inked(smooth_closed(blob(84, 50, 40, 14, 14, 0.25, rng)), P["moss"],
            light=[(smooth_closed(blob(92, 46, 18, 5, 8, 0.2, rng)), P["moss_lt"])], sw=2.4)
    for k in range(6):  # sprouting rootlets on the back
        x = 60 + k * 10
        s.path(f"M{x},44 q{rng.uniform(-6, 6)},-10 {rng.uniform(-4, 4)},-18", stroke=P["root"], sw=2)
    save(s, "body", (88, 88), 2)
    # head
    s, rng = _part("head")
    s.inked(smooth_closed(blob(134, 66, 24, 22, 12, 0.06, rng)), P["hide"],
            shade=[(smooth_closed(blob(128, 80, 22, 10, 10, 0.1, rng)), P["hide_dk"])], sw=3.2)
    save(s, "head", (124, 70), 4)
    # ears: leaf-like
    for name, (bx, by, tx, ty, z) in {"ear_b": (126, 50, 108, 26, 1), "ear_f": (138, 50, 140, 22, 6)}.items():
        s, rng = _part(name)
        s.inked(leaf_path((bx, by), (tx, ty), 9, 0.05), P["hide_lt"] if z > 3 else P["hide_dk"],
                shade=[(leaf_path((bx, by), (tx, ty), 3), P["belly"])], sw=2.4)
        save(s, name, (bx, by), z)
    # snout: the "one strange feature" — long, drooping, rooty, with feeler tendrils
    s, rng = _part("snout")
    sn = "M146,62 C164,58 178,70 180,88 C181,98 176,106 170,104 C168,92 160,80 146,78 Z"
    s.inked(sn, P["snout"], shade=[("M150,78 C162,84 170,94 170,104 C176,100 178,92 176,84 Z", P["hide_dk"])],
            hatch=["M156,66 q4,3 2,8", "M164,70 q4,3 2,8", "M171,78 q4,3 2,7"], sw=3)
    for k in range(4):
        s.path(f"M{172 + k * 2},{102 + k}  q{-4 + k * 3},10 {-8 + k * 5},14", stroke=P["root"], sw=1.8)
    s.path(smooth_closed(blob(176, 100, 3.5, 2.5, 6, 0.1, rng)), fill=INK)
    save(s, "snout", (148, 70), 5)
    # eyes: calm (heavy-lidded) and alert (huge, white) — two states
    for name, big in {"eyes_calm": False, "eyes_alert": True}.items():
        s, rng = _part(name)
        for ex in (132, 146):
            if big:
                s.inked(smooth_closed(blob(ex, 62, 7.5, 8.5, 10, 0.05, rng)), P["eye"], sw=2.2)
                s.path(smooth_closed(blob(ex + 1.5, 62, 2, 2, 6, 0.05, rng)), fill=INK)
            else:
                s.inked(f"M{ex - 6},63 Q{ex},57 {ex + 6},63 Q{ex},66 {ex - 6},63 Z", P["eye"], sw=2)
                s.path(f"M{ex - 7},61 Q{ex},55 {ex + 7},61", stroke=INK, sw=2.6)
        save(s, name, (138, 62), 6)
    MANIFEST["snoutroot"] = rig


# ------------------------------------------------------------------ player --
PL_W, PL_H = 200, 230
PL_FOOT = (96, 222)


def player():
    rig = {"size": [PL_W, PL_H], "foot": list(PL_FOOT), "parts": {}}

    def save(svg, name, joint, z):
        svg.save(f"player_{name}")
        rig["parts"][name] = {"joint": list(joint), "z": z}

    rng = random.Random(42)
    # basket on the back (behind everything)
    s = Svg(PL_W, PL_H)
    bk = "M46,104 L84,98 L86,150 Q66,158 48,150 Z"
    weave = [f"M47,{y} L85,{y - 4}" for y in range(112, 150, 9)] + [f"M{x},101 L{x + 2},152" for x in range(54, 84, 8)]
    s.inked(bk, P["basket"], shade=[("M46,104 L60,102 L60,154 Q52,153 48,150 Z", P["basket_dk"])], hatch=weave, sw=3)
    for k in range(3):  # herbs poking out of the basket
        s.inked(leaf_path((54 + k * 10, 102), (44 + k * 12, 78 - k * 4), 6, 0.05), P["moss"], sw=2)
    save(s, "basket", (70, 112), 0)
    # back arm
    s = Svg(PL_W, PL_H)
    s.inked("M70,108 Q60,124 62,140 L72,140 Q72,124 80,110 Z", P["cloak_dk"], sw=2.6)
    s.inked(smooth_closed(blob(67, 142, 6, 6, 8, 0.1, rng)), P["skin_dk"], sw=2)
    save(s, "arm_back", (76, 108), 1)
    # legs + boots
    for name, (x, z) in {"leg_back": (86, 2), "leg_front": (104, 4)}.items():
        s = Svg(PL_W, PL_H)
        s.inked(f"M{x - 7},170 L{x - 7},206 L{x + 7},206 L{x + 7},170 Z", P["cloak_dk"], sw=2.6)
        s.inked(f"M{x - 10},202 Q{x - 11},{PL_FOOT[1]} {x - 6},{PL_FOOT[1]} L{x + 14},{PL_FOOT[1]} "
                f"Q{x + 16},210 {x + 6},202 Z", P["boot"], sw=2.8)
        save(s, name, (x, 172), z)
    # body: bell-shaped cloak, apron, scarf (warm accent that pops in the cool forest)
    s = Svg(PL_W, PL_H)
    cloak = "M72,100 Q60,140 56,178 Q96,190 136,176 Q130,138 118,100 Q96,92 72,100 Z"
    s.inked(cloak, P["cloak"],
            shade=[("M56,178 Q60,140 72,100 Q80,98 84,99 Q74,140 76,184 Z", P["cloak_dk"])],
            light=[("M112,104 Q124,140 128,172 L124,174 Q118,140 108,104 Z", "#5a6ca0")], sw=3.6)
    apron = "M84,118 Q82,150 86,180 Q104,184 122,178 Q120,148 116,118 Q100,114 84,118 Z"
    s.inked(apron, P["apron"], shade=[("M84,118 Q82,150 86,180 L94,181 Q92,150 92,117 Z", P["apron_dk"])], sw=2.6)
    s.path("M92,150 q8,4 18,0", stroke=P["apron_dk"], sw=2)  # pocket
    scarf = "M74,98 Q96,112 120,98 Q124,106 118,112 Q96,122 76,110 Q70,104 74,98 Z"
    s.inked(scarf, P["scarf"], shade=[("M76,110 Q96,122 118,112 L118,116 Q96,124 76,114 Z", P["scarf_dk"])], sw=2.8)
    s.inked("M80,110 Q74,130 70,140 L80,142 Q84,128 88,114 Z", P["scarf"], sw=2.4)  # scarf tail
    save(s, "body", (96, 168), 3)
    # head: oversized hood with a long floppy tip — the silhouette signature
    s = Svg(PL_W, PL_H)
    hood = ("M58,72 C54,40 76,18 104,20 C128,22 144,44 140,72 C138,92 124,104 100,104 "
            "C76,104 60,94 58,72 Z")
    tip = "M70,34 C52,20 34,22 20,40 C14,48 16,58 24,58 C30,46 46,40 66,50 Z"
    s.inked(tip, P["hood_dk"], sw=3.2)
    s.path(smooth_closed(blob(22, 56, 5, 5, 8, 0.1, rng)), fill=P["brass"])  # little bell on the tip
    s.path(smooth_closed(blob(22, 56, 5, 5, 8, 0.1, rng)), stroke=INK, sw=1.8)
    face_hole = "M86,62 C88,46 118,42 128,58 C134,70 130,92 110,96 C94,98 84,84 86,62 Z"
    s.inked(hood, P["hood"],
            shade=[("M58,72 C56,52 64,36 76,28 C70,48 72,80 90,102 C74,100 60,92 58,72 Z", P["hood_dk"])],
            light=[("M112,24 C126,28 136,40 138,54 C132,44 122,34 110,30 Z", P["hood_lt"])], sw=4)
    s.inked(face_hole, P["skin"], shade=[("M86,62 C88,50 100,46 112,46 C100,52 96,60 94,70 Z", "#1c1430")], sw=3)
    # big storybook eyes and a tiny mouth
    for ex, ey in ((104, 70), (121, 68)):
        s.inked(smooth_closed(blob(ex, ey, 6.5, 8, 10, 0.04, rng)), "#fbf6ea", sw=2)
        s.path(smooth_closed(blob(ex + 2, ey + 1, 2.8, 3.4, 8, 0.05, rng)), fill=INK)
        s.path(smooth_closed(blob(ex + 3, ey - 1, 1, 1, 6, 0.05, rng)), fill="#ffffff")
    s.path("M110,86 q4,3 8,0", stroke=INK, sw=2)
    s.path(smooth_closed(blob(98, 80, 5, 3, 8, 0.1, rng)), fill="#e8a08a", op=0.6)  # cheek
    save(s, "head", (98, 100), 5)
    # front arm holding the lantern pole
    s = Svg(PL_W, PL_H)
    s.inked("M150,24 L154,26 L128,134 L123,132 Z", P["pole"], sw=2.4)  # pole
    s.inked("M146,22 Q156,14 162,24 L158,28 Q154,22 150,26 Z", P["brass"], sw=2)  # hook
    s.inked("M112,106 Q126,118 128,130 L120,136 Q112,122 104,112 Z", P["cloak"], sw=2.8)
    s.inked(smooth_closed(blob(124, 132, 7, 6.5, 8, 0.1, rng)), P["skin"], sw=2.2)
    save(s, "arm_front", (108, 108), 6)
    # lantern (hangs from the hook, swings with follow-through)
    s = Svg(PL_W, PL_H)
    s.path("M160,26 L160,34", stroke=INK, sw=2)
    lamp = "M150,36 L170,36 L172,60 Q160,66 148,60 Z"
    s.inked(lamp, P["lamp"], shade=[("M150,36 L156,36 L155,62 Q150,62 148,60 Z", P["brass"])], sw=2.6)
    s.inked("M147,32 L173,32 L170,38 L150,38 Z", P["brass"], sw=2.2)
    s.inked("M150,60 L170,60 L168,66 L152,66 Z", P["brass"], sw=2.2)
    s.path(smooth_closed(blob(160, 48, 4, 6, 8, 0.1, rng)), fill="#fff6d8")
    save(s, "lantern", (160, 28), 7)
    MANIFEST["player"] = rig


# ---------------------------------------------------------------- glow dot --
def glow():
    s = Svg(256, 256)
    s.defs.append('<radialGradient id="g"><stop offset="0" stop-color="#fff" stop-opacity="1"/>'
                  '<stop offset="0.35" stop-color="#fff" stop-opacity="0.45"/>'
                  '<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>')
    s.raw('<circle cx="128" cy="128" r="128" fill="url(#g)"/>')
    s.save("glow")


def main():
    ground()
    tree("tree_a", 3, lean=0.15)
    tree("tree_b", 8, w=520, h=760, lean=-0.2, knot_eye=False)
    tree("tree_c", 13, w=600, h=880, lean=0.05)
    fern("fern_a", 1)
    fern("fern_b", 2, w=200, h=150)
    bush("bush_a", 21)
    bush("bush_b", 22, w=260, h=180)
    glowcap()
    snoutroot()
    player()
    glow()
    (OUT / "rig.json").write_text(json.dumps(MANIFEST, indent=2), encoding="utf-8")
    print("wrote", len(list(OUT.glob('*.svg'))), "svg files to", OUT)


if __name__ == "__main__":
    main()
