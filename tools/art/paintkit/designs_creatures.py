"""B10 R-1: design stills for the new creatures (rest pose, side view), painted like the snoutroot (Paintkit v2, 2x).

Design rules (ART_BIBLE section 8, informed by the Cult of the Lamb study):
  silhouette first (one signature shape) / a face that acts (eye shapes change per state) / charming base + one unsettling
  detail / Overwood family language: round-to-pear body, odd or extra eyes, something growing on the back, moon-catching
  eyes, root-like toes.

  glasswader(state)   Mirror Fen. Glassy pear body on too-long backward-kneed stilts, S-neck, reed bill, reeds and a
                      moonlily growing on its back. Unsettling: two extra eyes that only open when it is alert.
  brambleback(state)  Thornwood. Deer-sized barrel body, a living bramble growing along its back, antler stubs, soft
                      droopy face. Unsettling: when it charges its mouth opens far too wide, flat teeth showing.
  gloamjaw(state)     Moonroot Deep. Long, low, inky body that frays into smoke; round cat-like head with a cluster of
                      pale eye-glints. Unsettling: a thin pale smile line that splits the whole head when it recoils.
  moth(frame)         Lampwick moth (Glowcap Hollow): fuzzy round body, big dark eyes, feathery antennae, pale wings.
states: "idle" | "alert" | "act" (Glasswader stalks off, Brambleback bluff-charges, Gloamjaw recoils)
"""
from __future__ import annotations

import math
import random

import numpy as np

from paintkit2 import Canvas, catmull, ellipse_pts, rough, scallop_pts, tube_pts


def eye(c, M, x, y, r, open_=1.0, look=(0.0, 0.0), sclera="#eef4ff", iris="#1a1426", glow=None, lid="#3a3a4a", squint=False):
    """Big simple eye. open_ 0..1 lowers a lid over the top; squint draws a closed curve instead."""
    if squint:
        c.stroke([(x - r, y), (x, y - r * 0.5), (x + r, y)], r * 0.35, "#0e0a14", 0.95, taper=(0.4, 1, 0.4))
        return
    em = M(ellipse_pts(x, y, r, r * 1.05, seed=int(x * 7)))
    c.paint2(em, "glass", base=sclera, shadow="#7a84a0", light="#ffffff", thickness=r * 0.5, cast=0, accents=0, detail=0, ink=0.9,
             rim=False, emit=glow)
    px, py = x + look[0] * r * 0.35, y + look[1] * r * 0.3
    c.flat(M(ellipse_pts(px, py, r * 0.55, r * 0.62, seed=1)) * em, iris, 1.0)
    c.dot(px - r * 0.22, py - r * 0.28, r * 0.2, "#ffffff", 0.95)
    if open_ < 1.0:
        top = y - r * 1.1
        edge = y - r + 2 * r * (1 - open_)
        lm = M([(x - r * 1.2, top), (x + r * 1.2, top), (x + r * 1.2, edge + r * 0.2), (x, edge + r * 0.05), (x - r * 1.2, edge + r * 0.2)])
        c.flat(lm * em, lid, 1.0)
        c.stroke([(x - r, edge + r * 0.2), (x, edge), (x + r, edge + r * 0.2)], r * 0.18, "#0e0a14", 0.9)


def root_toes(c, x, y, sd, n=4, L=9.0, col="#1a1220"):
    for t in range(n):
        a = (t - (n - 1) / 2) * 0.45
        c.line([(x, y - 1), (x + sd * math.cos(a) * L * 0.5 + math.sin(a) * L * 0.4, y + 2), (x + sd * math.cos(a) * L + math.sin(a) * L,
                                                                                          y + 3.5)], 1.4, color=col, taper=(1, 0.6, 0.1))


# ------------------------------------------------------------------ Glasswader (Mirror Fen)
GLASS = ("#9ab8c4", "#1e3040", "#e8f8ff")


def glasswader(state="idle", scale=2.0, seed=4001):
    c = Canvas(260, 330, scale, seed=seed)
    M = c.mask
    rnd = random.Random(seed)
    G = 314
    alert, act = state == "alert", state == "act"
    tilt = 10 if act else 0
    bx, by = 120 + tilt, 170 - (8 if alert else 0)
    # far leg, then near leg: thigh down-forward, knee bending BACK, long shin, root toes
    for k, (hx, near) in enumerate(((bx + 10, False), (bx - 6, True))):
        stride = (18 if k == 0 else -14) if act else (4 if k == 0 else -4)
        knee = (hx + 14 + stride * 0.3, by + 56)
        ankle = (hx + stride - 2, G - 14)
        lm = M(tube_pts([(hx, by + 14), knee, ankle, (hx + stride - 4, G - 2)], [12, 6, 4.5, 4]))
        c.paint2(lm, "hide", base="#5a6a74" if not near else "#7a8c96", shadow="#121a22", light="#c0d0d8", thickness=4,
                 seed=seed + k, rim="#a8d8f0")
        c.dot(knee[0], knee[1], 3.4, "#3a4a54", 0.9)
        root_toes(c, hx + stride - 4, G - 1, -1, n=4, L=12)
    # tail: drooping reed-frond plumes
    for k in range(5):
        c.paint2(M(tube_pts([(bx + 40, by + 2), (bx + 62, by + 12 + k * 4), (bx + 78 + k * 3, by + 30 + k * 7)], [6, 4, 0.8])),
                 "straw", base="#8a9e90", shadow="#1a2620", light="#d8e8d8", thickness=2, seed=seed + 10 + k, cast=0.2)
    # body: glassy pear, heavier at the rear
    # neck path first so body + neck are one painted shape (no seam)
    if alert:
        neck = [(bx - 30, by - 14), (bx - 44, by - 60), (bx - 40, by - 100), (bx - 46, by - 124)]
    elif act:
        neck = [(bx - 30, by - 10), (bx - 58, by - 30), (bx - 74, by - 50), (bx - 96, by - 54)]
    else:
        neck = [(bx - 30, by - 14), (bx - 54, by - 48), (bx - 40, by - 76), (bx - 52, by - 96)]
    pear = M(rough(catmull([(bx - 36, by - 4), (bx - 30, by - 24), (bx - 6, by - 36), (bx + 26, by - 36), (bx + 52, by - 14),
                            (bx + 58, by + 14), (bx + 36, by + 36), (bx, by + 38), (bx - 28, by + 22)], True, 10), 1.2, seed))
    body = c.union(pear, M(tube_pts(neck, [30, 15, 11, 10])))
    c.paint2(body, "glass", base=GLASS[0], shadow=GLASS[1], light=GLASS[2], thickness=26, seed=seed + 20, rim="#c8f0ff", gloss=0.5)
    for k in range(9):   # thigh plumes hanging over the leg tops
        x = bx - 16 + k * 6
        c.paint2(M(tube_pts([(x, by + 26), (x + 2, by + 40), (x - 1 + k % 3, by + 52 + (k % 2) * 6)], [6, 4, 0.6])), "straw",
                 base="#9ab0b8", shadow="#1e3040", light="#e0f0f4", thickness=2, seed=seed + 60 + k, cast=0.2)
    c.glaze(body * M(ellipse_pts(bx + 4, by + 4, 26, 16, seed=3)), "#6ad8e0", 0.35, 6, mode="add")       # inner moon-glow
    for k in range(6):   # faint glass facets
        x = bx - 30 + k * 13
        c.stroke([(x, by - 28), (x + 6, by + 24)], 1.0, "#e8faff", 0.25, clip=body)
    # back garden: a moss patch with a clump of reeds leaning every way, and a tiny moonlily
    moss = M(rough(ellipse_pts(bx + 10, by - 34, 22, 6, seed=8), 1.2, 8))
    c.paint2(moss, "moss", base="#3e6a52", shadow="#0c1a16", light="#9cc08a", thickness=4, seed=seed + 29, ink=0.4)
    for k in range(7):
        x0 = bx - 4 + k * 5 + rnd.random() * 3
        h = 14 + rnd.random() * 26 + (8 if alert else 0)
        lean = (rnd.random() - 0.5) * 22
        c.paint2(M(tube_pts([(x0, by - 34), (x0 + lean * 0.3, by - 34 - h * 0.6), (x0 + lean, by - 34 - h)], [2.8, 2.0, 0.4])), "straw",
                 base="#7e8e70", shadow="#18221e", light="#c8d4b0", thickness=1.5, seed=seed + 30 + k, cast=0.2)
    pad = M(ellipse_pts(bx + 30, by - 28, 10, 4, seed=4))
    c.paint2(pad, "leaf", base="#2c5646", shadow="#0a181a", light="#74a476", thickness=2, seed=seed + 40)
    for i in range(6):
        a = i / 6 * math.tau
        c.paint2(M(ellipse_pts(bx + 30 + math.cos(a) * 3.4, by - 32 + math.sin(a) * 1.6, 2.4, 3.6, rot=a + 1.57, seed=i)), "flesh",
                 base="#e0f0ff", shadow="#5a7a9a", light="#ffffff", thickness=1.5, emit="#8fe0f0", cast=0, accents=0, detail=0, ink=0.3, rim=False)
    hx, hy = neck[-1]
    head = M(rough(ellipse_pts(hx, hy, 17, 14, seed=5), 0.6, 5))
    c.paint2(head, "glass", base="#b0ccd6", shadow=GLASS[1], light="#f4fcff", thickness=12, seed=seed + 51, rim="#c8f0ff", gloss=0.5)
    # reed bill: long, thin, ringed
    bl = 46
    ang = -0.15 if alert else (0.25 if act else 0.05)
    tip = (hx - 14 - bl * math.cos(ang), hy + 4 + bl * math.sin(ang))
    bm = M(tube_pts([(hx - 12, hy + 2), ((hx - 12 + tip[0]) / 2, (hy + 2 + tip[1]) / 2), tip], [7, 4, 0.8]))
    c.paint2(bm, "wood", base="#c8c4a8", shadow="#3a3828", light="#f4f0dc", thickness=3, seed=seed + 52)
    for k in range(4):
        t = 0.2 + k * 0.18
        x, y = hx - 12 + (tip[0] - hx + 12) * t, hy + 2 + (tip[1] - hy - 2) * t
        c.stroke([(x, y - 3), (x + 1, y + 3)], 1.0, "#4a4630", 0.7, clip=bm)
    # eyes: two big moon-white eyes; two extra small ones above that open only when alert
    op = 0.45 if state == "idle" else 1.0
    eye(c, M, hx - 2, hy - 2, 6.2, open_=op, look=(-0.6, 0.2 if act else 0), glow="#4ab8c8", lid="#8aa6b0", squint=False)
    eye(c, M, hx + 8, hy - 4, 4.2, open_=op, look=(-0.6, 0), glow="#4ab8c8", lid="#8aa6b0")
    for k, (ex, ey) in enumerate(((hx - 2, hy - 13), (hx + 6, hy - 14))):
        if alert:
            eye(c, M, ex, ey, 2.6, look=(-0.4, 0), glow="#7ae8f0", lid="#8aa6b0")
        else:
            c.stroke([(ex - 2.4, ey), (ex + 2.4, ey)], 0.9, "#3a5260", 0.8)
    c.silhouette(1.3)
    c.finish(0.04, 0.05)
    return c, (bx, G)


# ------------------------------------------------------------------ Brambleback (Thornwood)
HIDE_B = ("#6a4a44", "#1a0e14", "#b08a78")


def brambleback(state="idle", scale=2.0, seed=4101):
    c = Canvas(320, 260, scale, seed=seed)
    M = c.mask
    rnd = random.Random(seed)
    G = 244
    alert, act = state == "alert", state == "act"
    drop = 10 if act else 0
    bx, by = 170, 150

    def leg(x, near, k, hind):
        top = (x, by + 4)
        if hind:   # thick thigh, backward hock, thin cannon
            path = [top, (x + 10, by + 34), (x - 4, by + 62), (x + (12 if act else 0), G - 2)]
            w = [34, 20, 9, 7]
        else:
            path = [top, (x - 2, by + 40), (x - 6 if act else x, by + 66), (x - (14 if act else 2), G - 2)]
            w = [28, 14, 9, 7]
        m = M(tube_pts(path, w))
        c.paint2(m, "hide", base=HIDE_B[0] if near else "#4a3236", shadow=HIDE_B[1], light=HIDE_B[2], thickness=8, seed=seed + k,
                 rim="#a898d8")
        c.dot(path[2][0], path[2][1], 4.0, "#3a2228", 0.8)   # joint
        root_toes(c, path[-1][0], G - 1, -1, n=3, L=10)
        root_toes(c, path[-1][0], G - 1, 1, n=2, L=7)
    for k, (x, hind) in enumerate(((bx + 50, True), (bx - 44, False))):
        leg(x + 10, False, k, hind)
    tail = M(tube_pts([(bx + 70, by - 14), (bx + 84, by - 8 - (10 if alert else 0)), (bx + 88, by + 6)], [10, 7, 3]))
    c.paint2(tail, "hide", base=HIDE_B[0], shadow=HIDE_B[1], light=HIDE_B[2], thickness=4, seed=seed + 5)
    if alert:
        hx, hy = bx - 96, by - 66
    elif act:
        hx, hy = bx - 104, by + 4
    else:
        hx, hy = bx - 94, by - 40
    torso = M(rough(catmull([(bx - 66, by + 6 + drop), (bx - 70, by - 20 + drop), (bx - 46, by - 44 + drop * 0.5), (bx - 14, by - 40),
                             (bx + 20, by - 30), (bx + 54, by - 34), (bx + 80, by - 14), (bx + 76, by + 18), (bx + 50, by + 30),
                             (bx + 10, by + 28), (bx - 30, by + 32)], True, 10), 1.6, seed, freq=6))
    neckm = M(tube_pts([(bx - 54, by - 20 + drop), ((bx - 54 + hx) / 2 - 4, (by - 26 + hy) / 2), (hx + 10, hy + 4)], [52, 34, 26]))
    body = c.union(torso, neckm)
    c.paint2(body, "hide", base=HIDE_B[0], shadow=HIDE_B[1], light=HIDE_B[2], thickness=40, seed=seed + 6, rim="#a898d8", bounce="#4a3a3a")
    belly = M(ellipse_pts(bx, by + 22, 52, 10, seed=2))
    c.glaze(belly * body, "#d8b8a0", 0.45, 3, mode="mix")
    for k in range(6):   # soft dappled spots
        c.dot(bx - 30 + k * 17 + rnd.random() * 6, by - 6 + rnd.random() * 14, 3.0, "#b89a88", 0.5)
    # the bramble growing along its back: canes, plum leaves, pale thorns, a few berries; bristles up when alert
    rise = 14 if alert or act else 0
    for k in range(18):
        x0 = bx - 44 + k * 6.5 + rnd.random() * 5
        y0 = by - 36 + (6 if bx - 10 < x0 < bx + 30 else 0)
        a = math.pi * (0.15 + 0.7 * rnd.random())
        L = 18 + rnd.random() * 34 + rise
        pts = [(x0, y0), (x0 - math.cos(a) * L * 0.5, y0 - math.sin(a) * L), (x0 - math.cos(a) * L, y0 - math.sin(a) * L * 0.7)]
        c.paint2(M(tube_pts(pts, [4.6, 3.4, 1.0])), "wood", base="#4a2a36", shadow="#140810", light="#8a5a66", thickness=2,
                 seed=seed + 20 + k, ink=0.6, cast=0.4)
        for j in range(3):
            t = (j + 1) / 4
            x, y = pts[0][0] + (pts[2][0] - pts[0][0]) * t, pts[0][1] + (pts[1][1] - pts[0][1]) * min(1, t * 1.7)
            c.stroke([(x, y), (x + 2.6, y - 3.4)], 0.9, "#e8d8c8", 0.85, taper=(1, 0.05))
        if k % 3 == 0:
            lx, ly = pts[1]
            c.stroke([(lx, ly), (lx + 6, ly - 4), (lx + 11, ly - 1)], 5.0, ("#5a2440", "#7a3048")[k % 2], 0.9, taper=(0.2, 1, 0.1))
        if k % 5 == 2:
            c.dot(pts[2][0], pts[2][1] + 3, 3.0, "#8a1e4a", 1.0)
            c.dot(pts[2][0] - 1, pts[2][1] + 2, 1.0, "#ffd8ec", 0.9)
    for k, (x, hind) in enumerate(((bx + 46, True), (bx - 50, False))):
        leg(x, True, 10 + k, hind)
    head = M(rough(catmull([(hx + 20, hy - 14), (hx - 4, hy - 18), (hx - 22, hy - 8), (hx - 40, hy + 4), (hx - 42, hy + 12), (hx - 30, hy + 18),
                            (hx + 2, hy + 16), (hx + 22, hy + 8)], True, 10), 0.8, seed + 3))
    c.paint2(head, "hide", base="#7a5650", shadow=HIDE_B[1], light="#c8a090", thickness=16, seed=seed + 41, rim="#a898d8")
    muzzle = M(ellipse_pts(hx - 32, hy + 10, 10, 7, seed=6))
    c.paint2(muzzle * head, "skin", base="#c89a8a", shadow="#5a3a3a", light="#f4d0c0", thickness=4, seed=seed + 42, cast=0)
    c.dot(hx - 39, hy + 7, 2.0, "#1a0e14", 1.0)
    if act:   # the too-wide mouth: splits back past the eye, flat pale teeth
        mm = M([(hx - 36, hy + 12), (hx + 10, hy + 6), (hx + 12, hy + 12), (hx - 4, hy + 22), (hx - 30, hy + 20)])
        c.flat(mm, "#2a0a14", 1.0)
        for k in range(7):
            x = hx - 30 + k * 6
            c.flat(M([(x, hy + 11 - k * 0.6), (x + 5, hy + 10.5 - k * 0.6), (x + 5, hy + 15 - k * 0.6), (x, hy + 15.5 - k * 0.6)]), "#efe4d4", 1.0)
    else:
        c.stroke([(hx - 32, hy + 14), (hx - 22, hy + 16), (hx - 14, hy + 14)], 1.2, "#2a1418", 0.8)
    # ears: soft and droopy at idle, up when alert, pinned back when charging
    ear_pts = {"idle": [(hx + 8, hy - 10), (hx + 28, hy - 2), (hx + 36, hy + 8)], "alert": [(hx + 6, hy - 12), (hx + 24, hy - 24), (hx + 36, hy - 28)],
               "act": [(hx + 8, hy - 8), (hx + 30, hy - 14), (hx + 44, hy - 12)]}[state]
    c.paint2(M(tube_pts(ear_pts, [6, 11, 2])), "hide", base="#8a625a", shadow=HIDE_B[1], light="#d8b0a0", thickness=4, seed=seed + 43)
    # antler stubs (one snapped: the mismatched note)
    for k, (dx, L) in enumerate(((-2, 16), (8, 7))):
        c.paint2(M(tube_pts([(hx + dx, hy - 14), (hx + dx - 3, hy - 14 - L * 0.6), (hx + dx - 1, hy - 14 - L)], [5, 3.6, 2.4 if k else 1.0])),
                 "stone", base="#cfc4b4", shadow="#4a4038", light="#f4ece0", thickness=3, seed=seed + 44 + k)
    # eyes: big soft eye (half-lidded at idle), smaller far eye; squeezed narrow when charging
    eye(c, M, hx - 10, hy - 2, 6.6, open_=0.55 if state == "idle" else 1.0, look=(-0.5, 0.1), sclera="#f4ece4", glow="#3a1a2a",
        lid="#7a5650", squint=False)
    if act:
        c.stroke([(hx - 18, hy - 9), (hx - 4, hy - 5)], 2.0, "#1a0e14", 0.95)      # brow pulled down over it
    c.dot(hx + 4, hy - 4, 2.2, "#1a0e14", 0.95)
    c.dot(hx + 3.4, hy - 4.6, 0.7, "#ffffff", 0.9)
    if act:   # breath puffs
        for k in range(3):
            c.dot(hx - 44 - k * 7, hy + 12 - k * 3, 3.0 + k, "#d8d8f0", 0.35)
    c.silhouette(1.4)
    c.finish(0.04, 0.05)
    return c, (bx, G)


# ------------------------------------------------------------------ Gloamjaw (Moonroot Deep)
INK = ("#1e1a34", "#04030a", "#4a4478")


def gloamjaw(state="idle", scale=2.0, seed=4201):
    c = Canvas(380, 200, scale, seed=seed)
    M = c.mask
    rnd = random.Random(seed)
    G = 184
    alert, act = state == "alert", state == "act"
    low = 10 if alert else 0
    arch = 26 if act else 0
    bx, by = 200, 126 + low
    # smoke tendrils fraying off the back and tail
    smoke = []
    for k in range(26):   # soft curling wisps rising off the back: many thin, translucent, tapering strokes
        x0 = bx - 50 + k * 6 + rnd.random() * 4
        y0 = by - 18 - arch * math.sin(min(1.0, max(0.0, (x0 - bx + 70) / 160)) * math.pi)
        h = 18 + rnd.random() * 34
        cv = (rnd.random() - 0.3) * 16
        smoke.append(([(x0, y0 + 4), (x0 + cv * 0.4, y0 - h * 0.45), (x0 + cv, y0 - h * 0.8), (x0 + cv * 1.6 + 4, y0 - h)],
                      3 + rnd.random() * 4, 0.25 + rnd.random() * 0.35))
    for pts, w, al in smoke:
        c.stroke(pts, w, "#2a2650", al, taper=(1, 0.8, 0.4, 0.05))
        c.stroke(pts[1:], w * 0.4, "#6a70c0", al * 0.5, taper=(1, 0.4, 0.05))
    tail = [(bx + 80, by - 6), (bx + 120, by - 20), (bx + 150, by - 10), (bx + 170, by - 30)]
    c.paint2(M(tube_pts(tail, [18, 12, 8, 1])), "hair", base=INK[0], shadow=INK[1], light=INK[2], thickness=5, seed=seed + 20,
             rim="#6a7ad8", ink=0.3)
    # long, low body (arched in the recoil)
    sp = [(bx - 74, by + 2), (bx - 40, by - 16 - arch * 0.7), (bx + 10, by - 20 - arch), (bx + 60, by - 16 - arch * 0.6),
          (bx + 96, by - 2), (bx + 70, by + 14), (bx + 10, by + 16), (bx - 50, by + 14)]
    body = M(rough(catmull(sp, True, 10), 2.6, seed, freq=9, dents=4))
    c.paint2(body, "hair", base=INK[0], shadow=INK[1], light=INK[2], thickness=30, seed=seed + 21, rim="#7a8af0", rim_amt=0.9, ink=0.4)
    # long thin legs ending in root-fingers
    for k, (x, near) in enumerate(((bx + 60, False), (bx - 40, False), (bx + 50, True), (bx - 52, True))):
        knee = (x + 14, by + 30 - arch * 0.3)
        m = M(tube_pts([(x, by + 8), knee, (x + 4, G - 2)], [14, 6, 4]))
        c.paint2(m, "hair", base=INK[0] if near else "#141026", shadow=INK[1], light=INK[2], thickness=4, seed=seed + 30 + k, rim="#6a7ad8")
        root_toes(c, x + 4, G - 1, -1, n=4, L=14, col="#04030a")
    # round, cat-like head
    hx, hy = bx - 92, by - 14 - (6 if act else 0)
    head = M(rough(catmull([(hx + 30, hy - 20), (hx, hy - 30), (hx - 30, hy - 16), (hx - 34, hy + 10), (hx - 10, hy + 26), (hx + 24, hy + 20),
                            (hx + 36, hy)], True, 10), 1.2, seed + 3))
    c.paint2(head, "hair", base="#262040", shadow=INK[1], light="#5a5490", thickness=20, seed=seed + 40, rim="#8a9aff", rim_amt=0.9, ink=0.4)
    for k, sd in enumerate((-1, 1)):   # small swept ears
        c.paint2(M(tube_pts([(hx + sd * 8 + 6, hy - 26), (hx + sd * 6 + 18, hy - 36 + (8 if act else 0)), (hx + sd * 4 + 30, hy - 38 + (12 if act else 0))],
                            [10, 6, 0.6])), "hair", base=INK[0], shadow=INK[1], light=INK[2], thickness=3, seed=seed + 41 + k, rim="#8a9aff")
    # eye-glints: two big round eyes and a cluster of four small ones; wide when creeping, squeezed in the recoil
    glow = "#9ac8ff"
    if act:
        for (ex, ey, r) in ((hx - 14, hy - 4, 6), (hx + 6, hy - 8, 6)):
            eye(c, M, ex, ey, r, squint=True)
    else:
        op = 0.5 if state == "idle" else 1.0
        eye(c, M, hx - 14, hy - 4, 7.0 if alert else 6.0, open_=op, look=(-0.7, 0.1), sclera="#e8f2ff", iris="#0a0a1e", glow=glow, lid="#262040")
        eye(c, M, hx + 6, hy - 8, 5.0, open_=op, look=(-0.7, 0.1), sclera="#e8f2ff", iris="#0a0a1e", glow=glow, lid="#262040")
    for k, (ex, ey) in enumerate(((hx - 4, hy - 20), (hx + 8, hy - 22), (hx + 18, hy - 16), (hx + 20, hy - 6))):
        r = 1.6 + (0.6 if alert else 0)
        c.paint2(M(ellipse_pts(ex, ey, r, r, seed=k)), "glass", base="#e8f2ff", shadow="#4a6aa8", light="#ffffff", thickness=1,
                 emit=glow if not act else None, cast=0, accents=0, detail=0, ink=0.5, rim=False)
    # the smile line: a thin pale seam; in the recoil it opens across the whole head
    if act:
        sm = M([(hx - 32, hy + 6), (hx - 10, hy + 14), (hx + 20, hy + 10), (hx + 34, hy + 2), (hx + 20, hy + 20), (hx - 10, hy + 24)])
        c.flat(sm, "#08040e", 1.0)
        c.stroke([(hx - 32, hy + 6), (hx - 10, hy + 14), (hx + 20, hy + 10), (hx + 34, hy + 2)], 1.0, "#c8d4ff", 0.8)
        for k in range(9):
            x = hx - 26 + k * 6.5
            c.stroke([(x, hy + 11 + math.sin(k) * 1.2), (x + 1.2, hy + 16)], 1.3, "#dde4ff", 0.9, taper=(1, 0.1))
    else:
        c.stroke([(hx - 30, hy + 8), (hx - 8, hy + 14), (hx + 18, hy + 10)], 0.9, "#a8b8f0", 0.55)
    c.silhouette(1.0, color="#020106")
    c.finish(0.04, 0.05)
    return c, (bx, G)


# ------------------------------------------------------------------ Lampwick moth (Glowcap Hollow)
def moth(frame=0, scale=3.0, seed=4301):
    c = Canvas(70, 60, scale, seed=seed)
    M = c.mask
    x, y = 35, 30
    up = [0.9, 0.3, -0.4, 0.3][frame % 4]
    for sd in (-1, 1):   # wings: forewing + hindwing, pale with soft lilac dusting
        fw = M(catmull([(x, y - 2), (x + sd * 14, y - 12 - up * 14), (x + sd * 28, y - 8 - up * 18), (x + sd * 24, y + 2 - up * 8),
                        (x + sd * 6, y + 2)], True, 8))
        hw = M(catmull([(x, y + 2), (x + sd * 18, y + 4 - up * 6), (x + sd * 20, y + 14 - up * 4), (x + sd * 6, y + 10)], True, 8))
        c.paint2(c.union(fw, hw), "cloth", base="#e8e0f0", shadow="#6a6488", light="#ffffff", thickness=2, seed=seed + sd, rim=False, cast=0)
        c.dot(x + sd * 18, y - 8 - up * 12, 2.6, "#b8a8e0", 0.6)
    body = M(ellipse_pts(x, y + 2, 6, 9, seed=1))
    c.paint2(body, "wool", base="#cfc4dc", shadow="#4a4462", light="#f8f4ff", thickness=6, seed=seed + 5, emit="#5ac8c0", cast=0)
    head = M(ellipse_pts(x, y - 8, 5, 4.4, seed=2))
    c.paint2(head, "wool", base="#dcd4e8", shadow="#4a4462", light="#ffffff", thickness=4, seed=seed + 6, cast=0)
    for sd in (-1, 1):
        c.dot(x + sd * 2.6, y - 8.4, 2.0, "#141020", 1.0)
        c.dot(x + sd * 2.6 - 0.6, y - 9.2, 0.6, "#ffffff", 0.9)
        ant = [(x + sd * 2, y - 12), (x + sd * 7, y - 20), (x + sd * 12, y - 22)]
        c.line(ant, 0.8, color="#3a3450", taper=(1, 0.8, 0.3))
        for k in range(4):
            px, py = x + sd * (3 + k * 2.4), y - 14 - k * 2
            c.line([(px, py), (px + sd * 2, py - 2.4)], 0.5, color="#6a6488")
    c.silhouette(0.8)
    c.finish(0.03, 0.04)
    return c, (x, 58)
