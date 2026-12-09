"""B10 R-1 design 5 (research round 4: warm lantern vs cool moon on the body, far limbs merge into shadow, a shielding recoil pose; plus rounds 1-3): the Gloamjaw, redesigned from function and real anatomy (docs/art/ENVIRONMENT_AND_CREATURE_PRINCIPLES.md).

Function: an ambush predator of lightless pockets in Moonroot Deep. It hunts by hearing and touch, and light hurts it.
  -> fossa / mustelid build: long, low, flexible spine; shoulders and hips as real masses; strong grasping forelimbs
     with long root-like fingers (family language) for climbing roots
  -> big, mobile ears and long whiskers; SMALL deep-set eyes with eyeshine (no white sclera)
  -> charming note: soft fur, a curious ear-forward head; unsettling notes: a row of glinting sensory pits along the
     snout, a jaw that opens far too far back, fur that frays into smoke where it is lit
States (gesture first): "stalk" (rest: head low, one forepaw lifted mid-step), "creep" (dim lantern: belly low,
head level and forward, ears pricked, eyeshine bright), "recoil" (bright lantern: weight back, back arched, head
pulled away, ears flat, the long gape open, fur smoking).
"""
from __future__ import annotations

import math
import random

import numpy as np

from paintkit2 import Canvas, catmull, ellipse_pts, hexc, rough, tube_pts

FUR = ("#1a182e", "#030208", "#5a5e94")       # darker mass, read through its rim (chiaroscuro)       # base, shadow, light
FUR_FAR = ("#0e0c1c", "#020106", "#24264a")    # far side sinks into shadow (night: shadows merge)
RIM = "#9aacff"
LURE = "#a8c4ff"
SHINE = "#7af0d8"                              # eyeshine: cold green-cyan


def _fur_strokes(c, m, n, ang, L, cols, seed, alpha=0.32):
    """Short strokes following the fur direction (ang in radians, toward the tail)."""
    rnd = random.Random(seed)
    ys, xs = np.nonzero(m > 0.6)
    if len(xs) == 0:
        return
    for _ in range(n):
        i = rnd.randrange(len(xs))
        x, y = xs[i] / c.s, ys[i] / c.s
        a = ang + (rnd.random() - 0.5) * 0.5
        l = L * (0.6 + rnd.random() * 0.7)
        c.stroke([(x, y), (x + math.cos(a) * l * 0.5, y + math.sin(a) * l * 0.5 + 0.4), (x + math.cos(a) * l, y + math.sin(a) * l + 1.0)],
                 0.5 + rnd.random() * 0.9, cols[rnd.randrange(len(cols))], alpha * (0.5 + rnd.random()), taper=(1, 0.7, 0.05), clip=m)


def _fringe(c, m, ang, L, col, seed, step=3):
    """Fur breaking the outline: strands that start inside the edge and run out past it (no hard cut-out edge)."""
    rnd = random.Random(seed)
    edge = (m > 0.5) & ~(np.roll(m, 3 * int(c.s), 0) > 0.5)        # top edges (pixels whose below-neighbour is... approx)
    ys, xs = np.nonzero(edge)
    if len(xs) == 0:
        return
    order = np.argsort(xs)
    for i in order[:: max(1, int(step * c.s))]:
        x, y = xs[i] / c.s, ys[i] / c.s + 1.5
        a = ang + (rnd.random() - 0.5) * 0.6
        l = L * (0.6 + rnd.random() * 0.8)
        c.stroke([(x, y), (x + math.cos(a) * l * 0.5, y - 1.5), (x + math.cos(a) * l, y - 2.5 - rnd.random() * 2)], 0.8 + rnd.random() * 0.6, col, 0.7,
                 taper=(1, 0.6, 0.05))


def _limb(c, M, pts, widths, near, seed):
    m = M(rough(tube_pts(catmull(pts, False, 6), np.interp(np.linspace(0, 1, (len(pts) - 1) * 6 + 1), np.linspace(0, 1, len(widths)), widths).tolist()), 0.5, seed))
    m = c.union(m, M(ellipse_pts(pts[-1][0] - 2, pts[-1][1] - 2, widths[-1] * 0.9, widths[-1] * 0.6, seed=seed)))
    pal = FUR if near else FUR_FAR
    c.paint2(m, "hair", base=pal[0], shadow=pal[1], light=pal[2], thickness=widths[0] * 0.5, seed=seed, rim=RIM if near else False,
             rim_amt=0.8, ink=0.45, flow="angle", flow_angle=90)
    return m


def _hand(c, x, y, sd, curl=0.0, n=4, L=16.0, col="#0a0814"):
    """Long root-like fingers splayed on the ground (or curled when lifted)."""
    for t in range(n):
        a = (t - (n - 1) / 2) * 0.32
        ex = x + sd * (L * math.cos(a)) * (1 - curl * 0.5)
        ey = y + 2 + L * math.sin(a) * 0.25 + curl * 6
        c.line([(x, y - 1), (x + sd * L * 0.45, y + 1 + curl * 3), (ex, ey)], 2.6 - t * 0.2, color=col, taper=(1, 0.7, 0.3))
        c.stroke([(ex, ey), (ex + sd * 3, ey + 1.2)], 1.0, "#9aa0c0", 0.85, taper=(1, 0.05))     # pale claw


def gloamjaw(state="stalk", scale=2.0, seed=4401):
    c = Canvas(440, 240, scale, seed=seed)
    M = c.mask
    rnd = random.Random(seed)
    G = 222
    creep, recoil = state == "creep", state == "recoil"
    dy = 12 if creep else 0                       # creep: whole body lower
    lean = -14 if recoil else 0                   # recoil: weight shifts back (toward +x? head is at -x, so back = +x)
    arch = 22 if recoil else 0
    ox = 30
    # --- spine / outline landmarks (side view, facing left) ---
    withers = (ox + 150 - lean * 0.2, (116 if not recoil else 128) + dy - arch * 0.5)    # shoulder blades high (stalk)
    back = (ox + 205 - lean * 0.6, (133 if not recoil else 136) + dy - arch)          # spine dips behind them
    hip = (ox + 258 - lean, 128 + dy - arch * 0.4)
    rump = (ox + 290 - lean, 140 + dy)
    if recoil:
        head = (ox + 110, 112)          # pulled back and up, turned partly away
    elif creep:
        head = (ox + 70, 160 + dy * 0.6)
    else:
        head = (ox + 84, 170)
    # --- far limbs (darker), tail, then body, near limbs, head ---
    # far hind
    _limb(c, M, [(hip[0] + 6, hip[1] + 16), (hip[0] - 8, 186 + dy * 0.3), (hip[0] + 16, 206), (hip[0] + 8, G - 2)], [30, 14, 8, 6], False, seed + 1)
    _hand(c, hip[0] + 8, G - 2, -1, n=3, L=11, col="#05040a")
    # far fore: lifted mid-step when stalking, braced forward in the recoil
    if recoil:
        ff = [(withers[0] - 4, withers[1] + 22), (withers[0] - 28, 176), (withers[0] - 56, 202), (withers[0] - 66, G - 2)]
        _limb(c, M, ff, [24, 12, 8, 6], False, seed + 2)
        _hand(c, ff[-1][0], G - 2, -1, n=4, L=12, col="#05040a")
    else:
        ff = [(withers[0] + 2, withers[1] + 22), (withers[0] + 6, 176 + dy * 0.5), (withers[0] - 12, 186 + dy * 0.3), (withers[0] - 22, 190)]
        _limb(c, M, ff, [24, 12, 8, 6], False, seed + 2)
        _hand(c, ff[-1][0], 190, -1, curl=1.0, n=4, L=10, col="#05040a")
    # tail: long, heavy at the root (which starts inside the body), low, tip lifting and fraying
    if recoil:     # lure doused, tail lashed out behind
        tail = [(rump[0] - 20, rump[1] + 8), (rump[0] + 40, rump[1] + 4), (rump[0] + 84, rump[1] - 4 - arch * 0.5), (rump[0] + 112, rump[1] - 26 - arch),
                (rump[0] + 118, rump[1] - 48 - arch)]
    else:
        tail = [(rump[0] - 20, rump[1] + 6), (rump[0] + 22, rump[1] - 30), (rump[0] + 14, rump[1] - 84 - dy), (rump[0] - 40, rump[1] - 112 - dy),
                (rump[0] - 100, rump[1] - 104 - dy), (rump[0] - 122, rump[1] - 82 - dy)]
    tm = M(rough(tube_pts(tail, [26, 20, 14, 9, 4.5, 2.2][:len(tail)]), 1.0, seed))
    # body: chest deep, waist tucked, haunch strong
    neck_base = (withers[0] - 34, withers[1] + 6)
    body_pts = [neck_base, (withers[0] - 8, withers[1] - 2), ((withers[0] + back[0]) / 2, back[1] - 4), back, hip, rump, (rump[0] + 2, rump[1] + 18),
                (hip[0] + 10, 176 + dy), (hip[0] - 22, 172 + dy), (back[0], 170 + dy), (withers[0] + 20, 184 + dy), (withers[0] - 14, 184 + dy),
                (neck_base[0] - 10, neck_base[1] + 30)]
    body = M(rough(catmull(body_pts, True, 10), 1.4, seed, freq=7))
    neck = M(tube_pts([(withers[0] - 6, withers[1] + 16), ((withers[0] + head[0]) / 2 + 4, (withers[1] + head[1]) / 2 + 6), (head[0] + 18, head[1] + 2)],
                      [50, 44, 34]))
    # upper limbs are part of the body mass: shoulder + upper arm, thigh
    if recoil:
        up_f = [(withers[0] - 10, withers[1] + 20), (withers[0] - 36, 182)]
    else:
        up_f = [(withers[0] - 8, withers[1] + 20), (withers[0] + 4, 184 + dy * 0.3)]
    up_h = [(hip[0] - 2, hip[1] + 12), (hip[0] - 20, 184 + dy * 0.3)]
    torso = c.union(body, neck, M(tube_pts(up_f, [40, 22])), M(tube_pts(up_h, [50, 24])))
    c.paint2(torso, "hair", base=FUR[0], shadow=FUR[1], light=FUR[2], thickness=34, seed=seed + 5, rim=RIM, rim_amt=0.9, ink=0.45,
             bounce="#2a2448")
    # anatomy cues: shoulder blade, last ribs, haunch, as soft value shapes
    c.glaze(torso * M(ellipse_pts(withers[0] + 4, withers[1] + 22, 22, 26, rot=0.3, seed=1)), "#3e3e70", 0.35, 5, mode="mix")
    for k in range(3):
        rx = back[0] - 18 + k * 9
        c.stroke([(rx, back[1] + 14), (rx + 4, back[1] + 26), (rx + 2, 162 + dy)], 2.0, "#0a0814", 0.35, clip=torso)
    c.glaze(torso * M(ellipse_pts(hip[0] - 2, hip[1] + 20, 26, 22, seed=2)), "#3a3a6a", 0.35, 5, mode="mix")
    # fur direction: along the spine toward the tail, down the flanks
    xx = np.arange(c.W)[None, :] / c.s
    front = np.clip(1 - (xx - (withers[0] + 10)) / 120, 0, 1) * np.ones((c.H, 1))      # 1 at the shoulders, 0 at the hips
    _fur_strokes(c, torso * (front > 0.5), 300, 0.15, 10, ["#40427a", "#0c0a18", "#6a70a8"], seed + 6, alpha=0.38)
    _fur_strokes(c, torso * (front <= 0.5), 110, 0.15, 13, ["#3e4070", "#0c0a18"], seed + 16, alpha=0.2)
    # ruff: a thicker collar of fur on the neck/shoulders (the mass the eye reads first)
    _fringe(c, torso * (front > 0.6), -0.3, 12, "#4a4c80", seed + 41, step=2)
    _fringe(c, torso, 0.05, 9, "#3c3e6e", seed + 40)
    # the mark: pale crescent moon-phases along the flank, waxing toward the shoulder (the Overwood's moon mythos)
    for k in range(5):
        mx = hip[0] - 14 - k * 22
        my = (back[1] + 170 + dy) / 2 - 4 + abs(k - 2) * 2
        r = 5.0 + k * 0.4
        moon = M(ellipse_pts(mx, my, r, r, seed=60 + k))
        bite = M(ellipse_pts(mx + r * (1.6 - k * 0.4), my - 0.5, r, r, seed=70 + k)) if k < 4 else 0
        c.flat(torso * np.clip(moon - bite, 0, 1), "#8a94cc", 0.38)
    # the tail, drawn over the haunch
    c.paint2(tm, "hair", base=FUR[0], shadow=FUR[1], light=FUR[2], thickness=10, seed=seed + 3, rim=RIM, rim_amt=1.0, ink=0.45)
    _fur_strokes(c, tm, 50, 0.1, 9, ["#3a3c66", "#0c0a18"], seed + 4, alpha=0.25)
    # blend the tail root into the haunch (no seam): fur painted back across the join
    join = M(ellipse_pts(tail[0][0] + 14, tail[0][1] - 10, 22, 20, seed=95)) * c.union(torso, tm)
    c.glaze(join, FUR[0], 0.8, 4, mode="mix")
    _fur_strokes(c, join, 60, -0.9, 8, ["#40427a", "#0c0a18"], seed + 96, alpha=0.4)
    # the lure: a hairless, pale tip that glows cold and faint (it hates light, yet carries a false lantern of its own)
    tx, ty = tail[-1]
    lure = M(rough(ellipse_pts(tx - 1, ty + 5, 4.6, 6.4, rot=0.3, seed=90), 0.5, 9))
    if not recoil:   # fine filaments trailing from the lure, like a moth's lamp-wick
        for k in range(4):
            c.stroke([(tx - 2 + k * 1.5, ty + 9), (tx - 3 + k * 2, ty + 16 + k * 2), (tx - 5 + k * 2.5, ty + 22 + k * 3)], 0.6, "#c8d6ff", 0.5,
                     taper=(1, 0.5, 0.05))
    if recoil:
        c.paint2(lure, "skin", base="#4a4a68", shadow="#0a0a18", light="#8a8aa8", thickness=4, cast=0, seed=seed + 50, ink=0.6)
    else:
        c.glaze(M(ellipse_pts(tx - 2, ty + 6, 22, 24, seed=91)), LURE, 0.16, 8, mode="add")
        c.paint2(lure, "glass", base="#9ab0e8", shadow="#2a3a78", light="#ffffff", thickness=4, emit=LURE, cast=0, accents=0, detail=0.2,
                 ink=0.5, rim=False, seed=seed + 50)
    # belly fringe fraying into smoke (and the back too when it recoils)
    wisps = []
    for k in range(60 if recoil else 36):
        if recoil and k % 2 == 0:
            x0 = withers[0] + rnd.random() * (rump[0] - withers[0])
            t = (x0 - withers[0]) / max(1, rump[0] - withers[0])
            y0 = withers[1] + (back[1] - withers[1]) * min(1, t * 2) - 2
            up = -1
        else:
            x0 = withers[0] + 10 + rnd.random() * (hip[0] - withers[0])
            y0 = 168 + dy + rnd.random() * 6
            up = 1 if not recoil else -0.3
        h = 10 + rnd.random() * (26 if recoil else 14)
        cv = (rnd.random() - 0.5) * 14
        wisps.append(([(x0, y0), (x0 + cv * 0.4, y0 + up * h * 0.5), (x0 + cv, y0 + up * h * 0.9), (x0 + cv * 1.4 + 3, y0 + up * h)],
                      2.0 + rnd.random() * 3, 0.18 + rnd.random() * 0.25))
    # near hind: strong thigh, backward hock, long foot
    nh = [(hip[0] - 4, hip[1] + 18), (hip[0] - 20, 184 + dy * 0.3), (hip[0] + 6, 206), (hip[0] - 4, G - 2)]
    nhm = _limb(c, M, nh[1:], [16, 9, 7], True, seed + 7)
    _fur_strokes(c, nhm, 20, 1.4, 6, ["#3e4070"], seed + 8, alpha=0.2)
    _hand(c, hip[0] - 4, G - 2, -1, n=3, L=12)
    # near fore: planted, elbow back, wrist, long grasping fingers
    if recoil:
        nf = [(withers[0] - 10, withers[1] + 24), (withers[0] - 34, 170), (withers[0] - 56, 150), (withers[0] - 64, 136)]
    else:
        nf = [(withers[0] - 8, withers[1] + 24), (withers[0] + 4, 184 + dy * 0.3), (withers[0] - 14, 208), (withers[0] - 22, G - 2)]
    nfm = _limb(c, M, nf[1:], [16, 9, 7], True, seed + 9)
    _fur_strokes(c, nfm, 20, 1.5, 6, ["#3e4070"], seed + 10, alpha=0.2)
    if recoil:
        _hand(c, nf[-1][0], nf[-1][1], -1, curl=1.0, n=4, L=14)        # fingers splayed against the glare
    else:
        _hand(c, nf[-1][0], G - 2, -1, n=4, L=14)
    # --- head: cranium + long muzzle, big mobile ears ---
    hx, hy = head
    turn = 0.85 if recoil else 1.0
    cran = M(rough(ellipse_pts(hx + 6, hy - 2, 26 * turn, 20, rot=-0.1, seed=3), 0.8, 3))
    snout = M(tube_pts([(hx - 2, hy + 1), (hx - 18 * turn, hy + 6), (hx - 32 * turn, hy + 9)], [30, 20, 13]))
    jaw_open = recoil
    if jaw_open:
        jaw = M(tube_pts([(hx + 10, hy + 10), (hx - 16, hy + 26), (hx - 36, hy + 30)], [16, 10, 6]))
        mouth = M([(hx + 22, hy + 6), (hx - 40, hy + 12), (hx - 34, hy + 28), (hx - 10, hy + 22), (hx + 16, hy + 12)])
        c.flat(mouth, "#140612", 1.0)
        for k in range(14):      # fine needle teeth along a gape that runs far too far back
            x = hx - 36 + k * 4.2
            yt = hy + 11 + k * -0.15
            c.stroke([(x, yt), (x + 0.6, yt + 4.5)], 1.1, "#dfe2f2", 0.95, taper=(1, 0.05))
            c.stroke([(x + 1.4, hy + 25 - k * 0.45), (x + 1.8, hy + 21 - k * 0.45)], 1.0, "#c8ccdc", 0.85, taper=(1, 0.05))
        head_m = c.union(cran, snout, jaw)
    else:
        head_m = c.union(cran, snout)
    c.paint2(head_m, "hair", base="#26243e", shadow=FUR[1], light="#62669a", thickness=16, seed=seed + 11, rim=RIM, rim_amt=0.9, ink=0.5)
    _fur_strokes(c, head_m, 200, 0.05, 4, ["#4a4c80", "#0c0a18", "#7a80b8"], seed + 12, alpha=0.5)
    # nose pad
    c.paint2(M(ellipse_pts(hx - 32 * turn, hy + 9, 5, 4, seed=4)), "skin", base="#2a2236", shadow="#06040a", light="#7a7098", thickness=3,
             cast=0, seed=seed + 13, gloss=0.6)
    if not jaw_open:     # the closed lip line: long, running back under the eye (a hint of the gape)
        c.stroke([(hx - 30 * turn, hy + 14), (hx - 14, hy + 16), (hx + 12, hy + 12)], 1.1, "#0a0614", 0.85, taper=(0.4, 1, 0.3))
    # ears: large, rounded-pointed, forward (curious) / flat back (recoil)
    for k, (dx, near) in enumerate(((10, False), (0, True))):
        if recoil:
            ep = [(hx + 14 + dx, hy - 14), (hx + 34 + dx, hy - 20), (hx + 52 + dx, hy - 14)]
            w = [12, 14, 2]
        else:
            ep = [(hx + 18 + dx, hy - 14), (hx + 16 + dx - (5 if creep else 0), hy - 30), (hx + 12 + dx - (9 if creep else 0), hy - 44)]
            w = [18, 11, 1]
            if near:   # dark tuft at the tip
                tx, ty = ep[2]
                c.stroke([(tx, ty + 4), (tx - 1, ty - 4), (tx - 4, ty - 11)], 1.6, "#05040c", 0.9, taper=(1, 0.6, 0.05))
        em = M(rough(tube_pts(ep, w), 0.6, k))
        c.paint2(em, "hair", base=FUR[0] if near else FUR_FAR[0], shadow=FUR[1], light=FUR[2], thickness=6, seed=seed + 14 + k,
                 rim=RIM, rim_amt=0.9, ink=0.5)
        if near and not recoil:   # thin inner ear catching a little light
            c.glaze(em * M(tube_pts([(ep[0][0] - 2, ep[0][1] - 2), (ep[1][0] - 1, ep[1][1]), (ep[2][0], ep[2][1] + 6)], [5, 8, 1])),
                    "#5a4a78", 0.6, 1.5, mode="mix")
    # eye: small, deep-set, eyeshine (no sclera); squeezed shut in the recoil
    ex, ey = hx - 10 * turn, hy - 4
    c.flat(M(ellipse_pts(ex, ey + 1, *((4.6, 2.2) if recoil else (7, 4.6)), rot=-0.15, seed=5)), "#06040c", 0.9)  # socket (no skull hole when squeezed)
    if recoil:
        c.stroke([(ex - 6, ey + 1), (ex, ey - 1.6), (ex + 5, ey + 1)], 1.6, "#02010a", 0.95)
    else:
        r = 3.4 if creep else 2.8
        c.glaze(M(ellipse_pts(ex, ey, r * 3.2, r * 2.6, seed=7)), SHINE, 0.18 if creep else 0.1, r * 1.6, mode="add")
        c.paint2(M(ellipse_pts(ex, ey, r * 1.3, r * 0.85, rot=-0.15, seed=6)), "glass", base="#3a8a8a", shadow="#06141a", light="#d8fff4",
                 thickness=2, emit=SHINE, cast=0, accents=0, detail=0, ink=0.8, rim=False, seed=seed + 20)
        c.dot(ex - r * 0.4, ey - r * 0.35, r * 0.3, "#ffffff", 0.9)
    # sensory pits along the snout: small glints (the extra-eyes note, but anatomical)
    for k in range(4):
        px, py = hx - 18 * turn - k * 6 * turn, hy + 1 + k * 1.6
        if recoil:
            c.dot(px, py, 0.9, "#1a1830", 0.9)
        else:
            c.paint2(M(ellipse_pts(px, py, 1.4, 1.0, seed=10 + k)), "glass", base="#4a9a9a", shadow="#06141a", light="#e8fff8", thickness=1,
                     emit=SHINE, cast=0, accents=0, detail=0, ink=0.6, rim=False, seed=seed + 30 + k)
    # whiskers: long, fine, fanned forward, catching the moon
    for k in range(7):
        a = math.pi + (k - 3) * 0.16 + (0.25 if recoil else 0)
        L = 34 + rnd.random() * 22
        x0, y0 = hx - 26 * turn, hy + 8 + (k - 3) * 0.8
        c.stroke([(x0, y0), (x0 + math.cos(a) * L * 0.55, y0 + math.sin(a) * L * 0.55 + 2), (x0 + math.cos(a) * L, y0 + math.sin(a) * L + 6)],
                 0.7, "#b8c4f0", 0.55, taper=(1, 0.6, 0.05))
    # smoke: soft translucent wisps where the fur frays (drawn last, over the body edge)
    for pts, w, al in wisps:
        c.stroke(pts, w * 1.6, "#1c1a38", al * 0.8, taper=(1, 0.8, 0.4, 0.05))
        c.stroke(pts, w, "#34345e", al, taper=(1, 0.8, 0.4, 0.05))
        c.stroke(pts[1:], w * 0.45, "#8a94d8", al * 0.6, taper=(1, 0.4, 0.05))
    for k in range(10 if recoil else 0):   # the doused tail tip smokes
        x0, y0 = tail[-1][0] - 4 + rnd.random() * 8, tail[-1][1] + rnd.random() * 10
        c.stroke([(x0, y0), (x0 + 4 + rnd.random() * 8, y0 - 8 - rnd.random() * 10), (x0 + 6 + rnd.random() * 12, y0 - 18 - rnd.random() * 12)],
                 2.0 + rnd.random() * 2, "#2a2a52", 0.25, taper=(1, 0.5, 0.05))
    if state in ("creep", "recoil"):
        # warm lantern light on the lantern-facing (left/front) edges, cool moon rim stays on top: warm vs cool, the strongest opposition
        a = np.clip(c.a, 0, 1)
        sh = int(8 * c.s)
        left = a * (1 - np.pad(a, ((0, 0), (sh, 0)))[:, :-sh])
        from PIL import Image, ImageFilter
        left = np.asarray(Image.fromarray((left * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2 * c.s)), np.float32) / 255 * a
        left = left * (1 - M(ellipse_pts(tail[-1][0], tail[-1][1] + 5, 18, 20, seed=99)))     # the lure keeps its own cold light
        c.glaze(np.clip(left * 1.6, 0, 1), "#f0a868", 0.55, 1, mode="mix")
    c.silhouette(1.1, color="#020106")
    c.finish(0.04, 0.05)
    return c, (ox + 200, G)
