"""VX-1R Check-in A: 1080p forest paint-test still in the gameplay camera.

Not in-engine yet: this tests whether the painted direction can make a beautiful,
detailed isometric place. It is built the way the Godot scene will be:
painted ground plate + y-sorted painted sprites (with normal + emission maps)
+ 2D night lighting (ambient multiply, lantern/glow pools, normal-mapped
sprites) + fog, light shafts, particles and a dark foreground frame.

Camera: orthographic, pitch 30 deg, yaw 45 deg, 93.9 px per metre (layout.json).
Output: docs/vx1/r/forest_still.png (+ greyscale, x2 crop, layer breakdown)
"""
from __future__ import annotations

import json
import math
import os
import random
import sys
import time

import numpy as np
from PIL import Image, ImageOps

sys.path.insert(0, os.path.dirname(__file__))
import designs2 as D  # noqa: E402
from paintkit import bilinear  # noqa: E402
from paintkit2 import MATERIALS, Canvas, blur, ellipse_pts, hexc, mix, rough, smoothstep, tube_pts, value_noise  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(ROOT, "docs", "vx1", "r")
LAYOUT = json.load(open(os.path.join(ROOT, "game", "assets", "vx1", "p3", "layout.json"), encoding="utf-8"))
W, H = 1920, 1080
PPU = 1080 / LAYOUT["camera"]["ortho_size_m"]
CX, CY = 960, 600          # screen position of the player's feet
KX, KY = PPU * math.cos(math.radians(45)), PPU * math.cos(math.radians(45)) * 0.5
CHAR_SCALE = 130 / 242.0   # forager px per design unit at 1x


def S(x, z):
    return (CX + (x - z) * KX, CY + (x + z) * KY)


def world_grid():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = (xx - CX) / KX
    v = (yy - CY) / KY
    return (u + v) / 2, (v - u) / 2          # X, Z in metres


SEAMLESS = False   # forest_still2 switches this on; False keeps the check-in A still reproducible


def wnoise(X, Z, cell_m, seed, octaves=3):
    """Noise sampled in world space so it foreshortens with the camera."""
    rng = np.random.default_rng(seed)
    out = np.zeros_like(X)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        g = rng.random((96, 96)).astype(np.float32)
        f = 1.0 / (cell_m / 2 ** o)
        if SEAMLESS:  # tileable grid: no seam where the coordinates wrap (the old version seams along X=0 and Z=0)
            g = np.pad(g[:95, :95], ((1, 2), (1, 2)), mode="wrap")
            out += bilinear(g, (X * f) % 95 + 1, (Z * f) % 95 + 1) * amp
        else:
            out += bilinear(g, (X * f) % 94 + 1, (Z * f) % 94 + 1) * amp
        tot += amp
        amp *= 0.5
    return out / tot


def seg_dist(X, Z, pts):
    d = np.full_like(X, 1e9)
    for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
        vx, vz = bx - ax, bz - az
        t = np.clip(((X - ax) * vx + (Z - az) * vz) / (vx * vx + vz * vz), 0, 1)
        d = np.minimum(d, np.hypot(X - ax - t * vx, Z - az - t * vz))
    return d


# --------------------------------------------------------------------------- ground
def area_k():
    """Scatter counts scale with the canvas area, so a larger plate (FS-1 export) keeps the same density. 1.0 for the 1080p stills."""
    return W * H / (1920 * 1080)


def paint_ground(rnd, path=None, branch="default", lift=1.0, extras=None):
    """path/branch: world polylines (branch=None removes it); lift scales soil values; extras(c, X, Z, pathm, rnd) paints more."""
    X, Z = world_grid()
    n1 = wnoise(X, Z, 2.2, 1)
    n2 = wnoise(X, Z, 0.7, 2)
    n3 = wnoise(X, Z, 5.0, 3)
    path = path or [(-14, 4), (-8, 2.2), (-4, 1.0), (-0.6, 0.2), (2.6, 0.7), (5.8, -0.6), (9, -2.2), (14, -3.6)]
    if branch == "default":
        branch = [(-0.6, 0.2), (-1.0, -1.8), (-1.6, -3.0)]
    dp = seg_dist(X, Z, path)
    if branch:
        dp = np.minimum(dp, seg_dist(X, Z, branch) + 0.25)
    pathm = smoothstep(1.05, 0.55, dp + (n2 - 0.5) * 0.7)
    rc = np.sqrt((X / 9.0) ** 2 + (Z / 6.5) ** 2)                # clearing falloff
    edge = smoothstep(0.75, 1.25, rc + (n3 - 0.5) * 0.5)

    soil = mix(hexc("#3a2c32")[None, None], hexc("#44342c")[None, None], n1[..., None])
    moss_amt = smoothstep(0.50, 0.56, n1 * 0.5 + n2 * 0.25 + n3 * 0.25) * (1 - pathm) * (1 - edge * 0.3)
    moss = mix(hexc("#2a4430")[None, None], hexc("#4a7244")[None, None], n2[..., None])
    litter = mix(hexc("#4e3022")[None, None], hexc("#6a4628")[None, None], n2[..., None])
    alb = mix(soil, litter, (smoothstep(0.45, 0.65, n2) * 0.45 + edge * 0.35)[..., None])
    alb = mix(alb, moss, moss_amt[..., None])
    alb = mix(alb, hexc("#74604e")[None, None] * (0.9 + n2[..., None] * 0.2), (pathm * 0.9)[..., None])
    rim_ = smoothstep(0.3, 0.45, pathm) * smoothstep(0.62, 0.45, pathm)
    alb = alb * (1 - rim_[..., None] * 0.2)                      # darker worn edge of the track
    # relief: mounds + path rut, lit by the moon (upper left)
    hgt = (n3 - 0.5) * 0.9 + (n1 - 0.5) * 0.3 - pathm * 0.15
    gy, gx = np.gradient(blur(hgt, 3))
    shade = np.clip(1.0 + (-gx * 0.6 - gy * 0.8) * 120, 0.65, 1.3)
    alb = alb * shade[..., None] * lift

    c = Canvas(W, H, 1.0, seed=5)
    flow_a = math.atan2(KY, KX)
    ang = flow_a + (wnoise(X, Z, 1.5, 7) - 0.5) * 2.2
    fx, fy = np.cos(ang).astype(np.float32), np.sin(ang).astype(np.float32)
    target = np.clip(alb, 0, 1).astype(np.float32)
    from paintkit import kuwahara
    buf = kuwahara(target, 2)
    clip = np.ones((H, W), np.float32)
    lit = np.clip((shade - 0.65) / 0.65, 0, 1)
    mat = dict(MATERIALS["moss"], jitter=0.09, temp=0.07, bristle=0.55)
    seeds = [(x + (rnd.random() - 0.5) * 7, y + (rnd.random() - 0.5) * 7) for y in np.arange(4, H, 7) for x in np.arange(4, W, 7)]
    seeds = [(min(max(x, 0), W - 1), min(max(y, 0), H - 1)) for x, y in seeds]
    rnd.shuffle(seeds)
    c._stroke_pass(buf, target, clip, lit, fx, fy, seeds, 10.0, 12.0, mat, rnd)
    err = np.abs(target - buf).sum(-1)
    seeds = [(x + (rnd.random() - 0.5) * 4, y + (rnd.random() - 0.5) * 4) for y in np.arange(2, H - 2, 4.5) for x in np.arange(2, W - 2, 4.5)
             if err[int(y), int(x)] > 0.06 or rnd.random() < 0.12]
    rnd.shuffle(seeds)
    c._stroke_pass(buf, target, clip, lit, fx, fy, seeds, 4.5, 6.0, mat, rnd, alpha=0.85)
    c.rgb = buf
    c.a[:] = 1

    # leaf litter: small leaf-shaped strokes, dense at the edges, sparse on the path
    dens = 0.15 + 0.85 * (edge * 0.7 + 0.3) * (1 - pathm * 0.85)
    leaf_cols = [hexc(h) for h in ("#8a4a26", "#a8682e", "#6a3020", "#c0903a", "#5a3a2a", "#7a5a3a")]
    for _ in range(int(9000 * area_k())):
        x, y = rnd.random() * W, rnd.random() * H
        if rnd.random() > dens[int(y), int(x)]:
            continue
        a = flow_a + (rnd.random() - 0.5) * 3
        L = 4 + rnd.random() * 5
        col = leaf_cols[rnd.randrange(len(leaf_cols))] * (0.8 + rnd.random() * 0.35)
        p0 = (x - math.cos(a) * L / 2, y - math.sin(a) * L / 4)
        p1 = (x + math.cos(a) * L / 2, y + math.sin(a) * L / 4)
        c.stroke_px([p0, ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2 - 0.8), p1], 2.6 + rnd.random() * 1.6, col, 0.9, taper=(0.2, 1, 0.1))
        if rnd.random() < 0.3:
            c.stroke_px([p0, p1], 0.6, col * 0.5, 0.7, taper=(1, 1))
    # grass clumps (denser on moss and at the path's edge), flowers, tiny mushrooms
    for _ in range(int(2600 * area_k())):
        x, y = rnd.random() * W, rnd.random() * H
        pm_ = pathm[int(y), int(x)]
        if pm_ > 0.6 or rnd.random() > 0.25 + moss_amt[int(y), int(x)] * 0.6 + rim_[int(y), int(x)] * 0.8:
            continue
        g = hexc("#5e8e4a") * (0.65 + rnd.random() * 0.55) + np.array([rnd.random() * 0.06, 0, 0], np.float32)
        for k in range(5 + rnd.randrange(6)):
            dx = (rnd.random() - 0.5) * 12
            hgt = 6 + rnd.random() * 9
            c.stroke_px([(x + dx * 0.3, y), (x + dx * 0.8, y - hgt * 0.6), (x + dx * 1.2, y - hgt)], 1.6,
                        g * (0.8 + rnd.random() * 0.4), 0.9, taper=(1, 0.7, 0.05))
    for _ in range(int(420 * area_k())):
        x, y = rnd.random() * W, rnd.random() * H
        if moss_amt[int(y), int(x)] < 0.4:
            continue
        col = ("#e8e0f0", "#a8b8ff", "#f0d870")[rnd.randrange(3)]
        for k in range(3 + rnd.randrange(4)):
            c.dot(x + (rnd.random() - 0.5) * 14, y + (rnd.random() - 0.5) * 6, 1.3, col, 0.95)
    for _ in range(int(70 * area_k())):
        x, y = rnd.random() * W, rnd.random() * H
        for k in range(1 + rnd.randrange(3)):
            xx_, yy_ = x + k * 6, y + (k % 2) * 3
            c.stroke_px([(xx_, yy_), (xx_ + 0.5, yy_ - 6)], 1.6, hexc("#d8ccb0"), 1.0, taper=(1, 1))
            c.paint2(c.mask(ellipse_pts(xx_, yy_ - 7, 3.6, 2.2, seed=k)), "flesh", base="#9a5a3a", shadow="#3a1a1a",
                     light="#e0a070", thickness=2, cast=0, accents=0, detail=0, ink=0.6)
    for _ in range(int(160 * area_k())):
        x, y = rnd.random() * W, rnd.random() * H
        a = rnd.random() * math.pi
        L = 10 + rnd.random() * 16
        c.stroke_px([(x, y), (x + math.cos(a) * L, y + math.sin(a) * L * 0.5)], 1.6, hexc("#3a2418"), 0.9, taper=(1, 0.8))
        c.stroke_px([(x, y - 0.8), (x + math.cos(a) * L, y + math.sin(a) * L * 0.5 - 0.8)], 0.6, hexc("#8a6a4a"), 0.6, taper=(1, 0.5))
    for _ in range(int(260 * area_k())):  # pebbles
        x, y = rnd.random() * W, rnd.random() * H
        r = 1.5 + rnd.random() * 2.5
        m = c.mask(ellipse_pts(x, y, r, r * 0.6, seed=int(x)))
        c.flat(m, hexc("#5a5866") * (0.8 + rnd.random() * 0.4), 1.0)
        c.dot(x - r * 0.3, y - r * 0.3, r * 0.35, "#a8aab8", 0.8)

    # surface roots from the hero tree, sinking into the soil
    hx, hy = S(-6.6, -3.4)
    for i, pts in enumerate(([(hx + 40, hy + 18), (hx + 100, hy + 44), (hx + 150, hy + 46), (hx + 196, hy + 70)],
                             [(hx - 24, hy + 26), (hx - 50, hy + 66), (hx - 92, hy + 84), (hx - 112, hy + 120)],
                             [(hx + 10, hy + 34), (hx + 30, hy + 80), (hx + 74, hy + 110)])):
        m = c.mask(rough(tube_pts(pts, [34, 24, 14, 4]), 1.0, i))
        c.paint2(m, "bark", base="#4a3846", shadow="#160e1e", light="#806a7a", thickness=12, seed=40 + i, cast=1.2, bounce="#3a4a3a")
        c.scumble(m, "#4a6a44", 0.6, 3, 4, 0.4, seed=i)
    # puddle with the glowcaps reflected in it
    px_, py_ = S(-3.6, 2.6)
    pm = c.mask(rough(ellipse_pts(px_, py_, 78, 30, seed=3), 3, 3))
    c.paint2(pm, "glass", base="#1a2638", shadow="#0a0e18", light="#3a5070", thickness=6, rim=False, cast=0, ink=0.8, accents=0)
    refl = np.zeros((H, W), np.float32)
    for k in range(3):
        refl = np.maximum(refl, c.mask(ellipse_pts(px_ - 30 + k * 24, py_ - 4 + k * 3, 9, 4, seed=k)))
    c.emit = np.maximum(c.emit, (blur(refl, 3) * pm)[..., None] * hexc("#2a8a8a"))
    c.stroke_px([(px_ - 60, py_ - 18), (px_ - 10, py_ - 24), (px_ + 40, py_ - 20)], 2, "#8ab0d0", 0.6)
    # snoutroot dig marks + tracks along the path
    sx_, sy_ = S(2.7, 0.9)
    for k in range(3):
        dx, dy = sx_ - 40 + k * 26, sy_ - 4 + (k % 2) * 8
        c.flat(c.mask(rough(ellipse_pts(dx, dy, 9, 4.5, seed=k), 1.2, k)), "#1a1014", 0.9)
        for j in range(5):
            c.dot(dx - 12 + rnd.random() * 24, dy - 8 + rnd.random() * 4, 1.6, "#6a4a38", 1.0)
    if extras:
        extras(c, X, Z, pathm, rnd)
    for k in range(9 if not extras else 0):
        tx, ty = S(-3.0 + k * 0.6, 1.3 - k * 0.05 + (k % 2) * 0.25)
        for t in (-1, 0, 1):
            c.stroke_px([(tx, ty), (tx + t * 3 - 1, ty + 3)], 1.4, "#2a1a1a", 0.6, taper=(1, 0.2))
    c.finish(0.05, 0.05)
    return c, pathm


# --------------------------------------------------------------------------- sprites
class Sprite:
    def __init__(self, canvas, foot_units, screen_foot, mirror=False, shadow=1.0, name=""):
        im_rgb = canvas.rgb
        a = canvas.a
        e = canvas.emit
        n = canvas.nrm.copy()
        k = 2  # painted at 2x, shown at 1x
        hh, ww = a.shape[0] // k, a.shape[1] // k

        def down(arr):
            if arr.ndim == 2:
                return np.asarray(Image.fromarray(arr.astype(np.float32), "F").resize((ww, hh), Image.LANCZOS))
            return np.stack([down(arr[..., i]) for i in range(arr.shape[2])], -1)

        self.rgb, self.a, self.e, self.n = down(im_rgb), np.clip(down(a), 0, 1), np.clip(down(e), 0, 1), down(n)
        fx, fy = foot_units[0] * canvas.s / k, foot_units[1] * canvas.s / k
        if mirror:
            self.rgb, self.a, self.e, self.n = self.rgb[:, ::-1], self.a[:, ::-1], self.e[:, ::-1], self.n[:, ::-1].copy()
            self.n[..., 0] *= -1
            fx = ww - fx
        self.x = int(round(screen_foot[0] - fx))
        self.y = int(round(screen_foot[1] - fy))
        self.foot = screen_foot
        self.shadow = shadow
        self.name = name


def composite(ground, sprites, rnd):
    alb = ground.rgb.copy()
    emit = ground.emit.copy()
    nrm = np.zeros((H, W, 3), np.float32)
    nrm[..., 2] = 1
    spr = np.zeros((H, W), np.float32)
    gyb = np.tile(np.arange(H, dtype=np.float32)[:, None], (1, W))
    for s in sorted(sprites, key=lambda s: s.foot[1]):
        # contact + moon cast shadow on what is below
        if s.shadow > 0:
            fx, fy = s.foot
            r = s.shadow
            bx0, bx1 = int(max(0, fx - r * 2)), int(min(W, fx + r * 3))
            by0, by1 = int(max(0, fy - r)), int(min(H, fy + r * 1.4))
            if bx1 > bx0 and by1 > by0:
                yy, xx = np.mgrid[by0:by1, bx0:bx1].astype(np.float32)
                sh = np.exp(-(((xx - fx) / r) ** 2 + ((yy - fy) / (r * 0.34)) ** 2) * 2.0)
                cast = np.exp(-(((xx - fx - r * 0.7) / (r * 1.3)) ** 2 + ((yy - fy - r * 0.22) / (r * 0.36)) ** 2) * 2.2)
                k = np.clip(sh * 0.6 + cast * 0.3, 0, 0.7)[..., None]
                alb[by0:by1, bx0:bx1] *= (1 - k * np.array([0.75, 0.7, 0.55], np.float32))
        h_, w_ = s.a.shape
        x0, y0 = max(0, s.x), max(0, s.y)
        x1, y1 = min(W, s.x + w_), min(H, s.y + h_)
        if x1 <= x0 or y1 <= y0:
            continue
        sx0, sy0 = x0 - s.x, y0 - s.y
        a = s.a[sy0:sy0 + (y1 - y0), sx0:sx0 + (x1 - x0)][..., None]
        reg = (slice(y0, y1), slice(x0, x1))
        alb[reg] = alb[reg] * (1 - a) + s.rgb[sy0:sy0 + (y1 - y0), sx0:sx0 + (x1 - x0)] * a
        emit[reg] = emit[reg] * (1 - a) + s.e[sy0:sy0 + (y1 - y0), sx0:sx0 + (x1 - x0)] * a
        nrm[reg] = nrm[reg] * (1 - a) + s.n[sy0:sy0 + (y1 - y0), sx0:sx0 + (x1 - x0)] * a
        spr[reg] = np.maximum(spr[reg], a[..., 0])
        yy = np.arange(y0, y1, dtype=np.float32)[:, None]
        gl = s.foot[1] + (yy - s.foot[1]) * 0.25
        gyb[reg] = gyb[reg] * (1 - a[..., 0]) + np.broadcast_to(gl, (y1 - y0, x1 - x0)) * a[..., 0]
    return alb, emit, nrm, spr, gyb


def light_pool(gyb, cx, cy, rx, ry, power=1.0):
    xx = np.arange(W, dtype=np.float32)[None, :]
    d = ((xx - cx) / rx) ** 2 + ((gyb - cy) / ry) ** 2
    return (np.exp(-d * 1.6) * 0.7 + 1 / (1 + d * 6) * 0.3) ** power


def grade(alb, emit, nrm, spr, gyb, lights, rnd, amb_k=0.62, dap=None, moon_rim=0.0):
    """dap: optional hand-made dapple map (H, W) replacing the noise; moon_rim: cool rim on sprite edges facing the moon."""
    X, Z = world_grid()
    amb = hexc("#3e4c80") * amb_k
    if dap is None:
        dap = smoothstep(0.58, 0.72, wnoise(X + Z * 0.5, Z, 1.6, 31, 2))
    L = np.broadcast_to(amb, alb.shape).copy()
    L += (dap * (1 - spr) * 0.32)[..., None] * hexc("#8aa0e0")
    if moon_rim:
        rim = np.clip(-nrm[..., 0] * 0.6 - nrm[..., 1] * 0.8, 0, 1) ** 1.5 * spr
        L += (rim * moon_rim)[..., None] * hexc("#9ab0f0")
    for (lx, ly, gx, gy, rx, ry, col, power, ht) in lights:
        f = light_pool(gyb, gx, gy, rx, ry)
        # normal-mapped sprites: lit side faces the light
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        dx, dy, dz = lx - xx, ly - yy, np.full_like(xx, ht)
        ln = np.sqrt(dx * dx + dy * dy + dz * dz) + 1e-3
        ndl = np.clip((nrm[..., 0] * dx + nrm[..., 1] * dy + nrm[..., 2] * dz) / ln, 0, 1)
        fac = np.where(spr > 0.05, 0.35 + 0.95 * ndl, 1.0)
        L += (f * fac * power)[..., None] * hexc(col)
    out = alb * L
    # emission + bloom
    g1 = blur(emit, 3)
    g2 = blur(emit, 14)
    g3 = blur(emit, 40)
    out = out + emit * 0.9 + g1 * 0.7 + g2 * 0.6 + g3 * 0.5
    return out


def atmosphere(out, rnd, mist=None, far_k=0.55, shafts_list=None):
    """mist: optional hand-made mist map replacing the stretched noise."""
    X, Z = world_grid()
    yy = np.arange(H, dtype=np.float32)[:, None]
    far = smoothstep(420, -40, yy) * far_k
    if mist is None:
        mist = smoothstep(0.5, 0.8, wnoise(X * 0.6, Z * 1.6, 3.0, 41, 3)) * 0.22
    fogc = hexc("#26344e")
    amt = np.clip(far + mist, 0, 0.75)
    out = mix(out, np.broadcast_to(fogc, out.shape), amt[..., None])
    # moon shafts slanting down-right through the canopy
    xx = np.arange(W, dtype=np.float32)[None, :]
    shafts = np.zeros((H, W), np.float32)
    for (x0, w, s) in (shafts_list or ((420, 70, 0.10), (640, 40, 0.07), (1240, 90, 0.08), (1540, 50, 0.06))):
        u = (xx - x0) - (yy * 0.55)
        shafts += np.exp(-(u / w) ** 2) * s * smoothstep(900, 0, yy)
    shafts *= 0.6 + 0.8 * value_noise(H, W, 60, 51, 2)
    out = out + shafts[..., None] * hexc("#9ab4ff")
    return out


def particles(out, rnd, glows):
    emit = np.zeros_like(out)
    for _ in range(38):  # fireflies
        x, y = rnd.random() * W, 120 + rnd.random() * 820
        r = 1.2 + rnd.random()
        yy0, xx0 = int(y), int(x)
        emit[max(0, yy0 - 1):yy0 + 2, max(0, xx0 - 1):xx0 + 2] = hexc("#d8ff8a") * (0.6 + rnd.random() * 0.6)
    for (gx, gy) in glows:  # spores drifting up from glowcaps
        for _ in range(26):
            x = gx + (rnd.random() - 0.5) * 120
            y = gy - rnd.random() * 160
            emit[int(y), int(x)] = hexc("#7ff0e8") * (0.5 + rnd.random() * 0.5)
    out = out + emit + blur(emit, 2) * 2.5 + blur(emit, 7) * 2.0
    return out


def foreground(out, rnd):
    """Dark, slightly soft framing: canopy overhang above, ferns and a branch near the camera."""
    c = Canvas(W, H, 1.0, seed=77)
    M = c.mask
    for i in range(16):  # canopy overhang across the top
        x = -60 + i * 130 + rnd.random() * 60
        y = -40 + rnd.random() * 70 + (60 if 520 < x < 1300 else 0) * 0
        if 640 < x < 1240 and rnd.random() < 0.6:
            continue
        cl = M(D.scallop_pts(x, y, 120 + rnd.random() * 60, 70 + rnd.random() * 40, bumps=9, depth=0.22, seed=i))
        c.paint2(cl, "foliage", base="#16222c", shadow="#05080c", light="#2e4a56", thickness=40, seed=i, rim="#4a7a9a",
                 cast=0, ink=0.4, rim_amt=0.6)
    # hanging moss from the overhang
    for k in range(14):
        x = rnd.random() * W
        if 700 < x < 1220:
            continue
        L = 60 + rnd.random() * 110
        pts = [(x + math.sin(j) * 3, 40 + j * L / 6) for j in range(7)]
        c.paint2(M(tube_pts(pts, [8, 7, 6, 5, 3, 2, 1])), "moss", base="#2a3a34", shadow="#0a1010", light="#5a7a6a",
                 thickness=3, cast=0, ink=0.4)
    # big near-camera ferns, bottom corners
    for (bx, by, sc, flip) in ((120, 1130, 3.4, False), (1820, 1140, 3.0, True), (520, 1150, 2.0, False)):
        f, foot = D.fern(sc, seed=int(bx), dark=True)
        im = f.image()
        if flip:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        x = int(bx - foot[0] * sc)
        y = int(by - foot[1] * sc)
        layer = Image.fromarray((np.dstack([c.rgb, c.a]) * 255).astype(np.uint8), "RGBA")
        layer.alpha_composite(im, (x, y)) if x >= 0 else layer.alpha_composite(im.crop((-x, 0, im.width, im.height)), (0, y))
        arr = np.asarray(layer).astype(np.float32) / 255
        c.rgb, c.a = arr[..., :3], arr[..., 3]
    fg = c.rgb * hexc("#5a6a9a") * 0.55
    a = c.a
    soft = blur(np.dstack([fg * a[..., None], a]), 1.4)
    a2 = np.clip(soft[..., 3], 0, 1)
    col = soft[..., :3] / np.maximum(a2[..., None], 1e-3)
    return out * (1 - a2[..., None]) + col * a2[..., None]


def finish(out):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    v = ((xx / W - 0.5) ** 2 * 1.1 + (yy / H - 0.52) ** 2 * 1.5)
    out = out * (1 - np.clip(v * 0.9, 0, 0.55))[..., None]
    out = out / (1 + out * 0.35) * 1.18               # soft tonemap
    g = value_noise(H, W, 2.0, 91, 2) - 0.5
    out = out * (1 + g[..., None] * 0.06)
    return np.clip(out, 0, 1)


def build(forager_fn=None, out_path=None):
    """forager_fn(scale) -> Canvas swaps the player sprite; out_path saves only the final still there."""
    t0 = time.time()
    rnd = random.Random(7)
    ground, pathm = paint_ground(rnd)
    print("ground", round(time.time() - t0, 1))
    sp = []
    tree, foot = D.hero_tree(0.87 * 2)
    sp.append(Sprite(tree, foot, S(-6.6, -3.4), shadow=150, name="hero tree"))
    tree2, foot2 = D.pale_tree(0.8 * 2)
    sp.append(Sprite(tree2, foot2, S(6.8, -4.6), shadow=60))
    tree3, foot3 = D.hero_tree(0.7 * 2, seed=44)
    sp.append(Sprite(tree3, foot3, S(-8.8, 3.4), mirror=True, shadow=120))
    tree4, foot4 = D.pale_tree(0.62 * 2, seed=55)
    sp.append(Sprite(tree4, foot4, S(-1.0, -8.0), shadow=50))
    log, lf = D.mossy_log(0.8 * 2)
    sp.append(Sprite(log, lf, S(-1.4, -3.9), shadow=150))
    for i, (x, z) in enumerate(LAYOUT["stones"]):
        st, sf = D.stone(1.0 * 2, seed=71 + i, w=40 + (i % 3) * 14, h=26 + (i % 2) * 8)
        sp.append(Sprite(st, sf, S(x, z), shadow=30))
    glows = []
    for i, g in enumerate(LAYOUT["glowcaps"]):
        gc = D.glowcaps("B", 0.55 * 2, seed=31 + i, n=5 - i)
        pos = S(*g["pos"])
        sp.append(Sprite(gc, D.GLOW_FOOT, pos, shadow=45))
        glows.append(pos)
    sr = D.snoutroot("B", 0.5 * 2, "idle")
    sp.append(Sprite(sr, D.SNOUT_FOOT, S(*LAYOUT["snoutroot"]["pos"]), shadow=40))
    fo = forager_fn(CHAR_SCALE * 2) if forager_fn else D.forager_front("B", CHAR_SCALE * 2)
    sp.append(Sprite(fo, D.FORAGER_FOOT, S(0, 0), shadow=36))
    pods = []
    for (x, z, kind) in ((-3.6, -2.2, "pod"), (4.2, -3.8, "pod"), (-0.6, 3.4, "vine"), (5.6, 2.2, "frond"), (-5.8, -0.4, "frond"),
                         (2.4, -2.6, "vine")):
        if kind == "pod":
            pl, pf = D.lantern_pod(0.9 * 2, seed=int(x * 10) + 90)
            pods.append(S(x, z))
        elif kind == "vine":
            pl, pf = D.bladder_vine(0.8 * 2, seed=int(x * 10) + 100)
        else:
            pl, pf = D.whisper_frond(0.85 * 2, seed=int(x * 10) + 110)
        sp.append(Sprite(pl, pf, S(x, z), shadow=26))
    # forest wall at the back: trunks receding into the fog
    for i in range(13):
        x = -40 + i * 160 + (rnd.random() - 0.5) * 70
        y = 120 + rnd.random() * 110 + (40 if 600 < x < 1300 else 0)
        if 560 < x < 900:
            continue
        if rnd.random() < 0.5:
            t_, f_ = D.pale_tree((0.45 + rnd.random() * 0.2) * 2, seed=500 + i)
        else:
            t_, f_ = D.hero_tree((0.38 + rnd.random() * 0.15) * 2, seed=520 + i)
        sp.append(Sprite(t_, f_, (x, y), mirror=rnd.random() < 0.5, shadow=0))
        bb, bf = D.berry_bush(0.9 * 2, seed=540 + i) if i % 2 else D.fern(1.1 * 2, seed=540 + i)
        sp.append(Sprite(bb, bf, (x + 70, y + 20), mirror=i % 3 == 0, shadow=0))
    # inner ring of undergrowth: groups that hug trees, log and stones
    for i in range(22):
        a = i / 22 * math.tau + rnd.random() * 0.2
        ex, ey = 960 + math.cos(a) * (640 + rnd.random() * 90), 560 + math.sin(a) * (330 + rnd.random() * 50)
        if abs(ex - 960) < 260 and abs(ey - 600) < 120:
            continue
        pl, pf = D.fern((0.6 + rnd.random() * 0.4) * 2, seed=600 + i) if rnd.random() < 0.6 else D.berry_bush(0.7 * 2, seed=620 + i)
        sp.append(Sprite(pl, pf, (ex, ey), mirror=rnd.random() < 0.5, shadow=36))
    # undergrowth ring (screen-space ellipse around the clearing)
    for i in range(30):
        a = i / 30 * math.tau + rnd.random() * 0.15
        ex, ey = 960 + math.cos(a) * (900 + rnd.random() * 120), 540 + math.sin(a) * (470 + rnd.random() * 80)
        if 0 < ey < 160:
            continue
        if rnd.random() < 0.55:
            pl, pf = D.fern(0.9 * 2, seed=200 + i)
        else:
            pl, pf = D.berry_bush(0.85 * 2, seed=300 + i)
        sp.append(Sprite(pl, pf, (ex, ey), mirror=rnd.random() < 0.5, shadow=50))
    for i, (x, z) in enumerate(((-3.0, -0.6), (1.6, 1.8), (3.6, -1.6), (-1.6, 2.2), (6.4, -0.6))):
        pl, pf = D.fern(0.62 * 2, seed=400 + i)
        sp.append(Sprite(pl, pf, S(x, z), mirror=i % 2 == 0, shadow=30))
    print("sprites", round(time.time() - t0, 1))
    alb, emit, nrm, spr, gyb = composite(ground, sp, rnd)
    lx, ly = CX + 43, CY - 92
    lights = [(lx, ly, lx, CY + 4, 360, 180, "#ffb066", 1.55, 90)]
    for (gx, gy) in glows:
        lights.append((gx, gy - 30, gx, gy, 170, 85, "#4ee6d8", 0.85, 50))
    for (px_, py_) in pods:
        lights.append((px_, py_ - 80, px_, py_, 110, 55, "#ff9a4a", 0.5, 60))
    lights.append((lx, ly, lx, CY + 4, 900, 450, "#ff9a5a", 0.18, 200))  # faint wide lantern spill
    out = grade(alb, emit, nrm, spr, gyb, lights, rnd)
    out = atmosphere(out, rnd)
    out = particles(out, rnd, glows)
    out = foreground(out, rnd)
    out = finish(out)
    img = Image.fromarray((out * 255 + 0.5).astype(np.uint8), "RGB")
    if out_path:
        img.save(out_path)
        print("done", round(time.time() - t0, 1))
        return img
    img.save(os.path.join(OUT, "forest_still.png"))
    ImageOps.grayscale(img).save(os.path.join(OUT, "forest_still_grey.png"))
    img.crop((CX - 480, CY - 330, CX + 480, CY + 210)).resize((1920, 1080), Image.NEAREST).save(os.path.join(OUT, "forest_still_x2.png"))
    # layer breakdown (albedo only, before night lighting) for the workflow notes
    Image.fromarray((np.clip(alb, 0, 1) * 255).astype(np.uint8), "RGB").resize((960, 540), Image.LANCZOS).save(
        os.path.join(OUT, "forest_albedo_unlit.png"))
    print("done", round(time.time() - t0, 1))


if __name__ == "__main__":
    build()
