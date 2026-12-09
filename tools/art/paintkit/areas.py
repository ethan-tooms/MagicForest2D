"""B10 R-1: area stills for the look check, painted exactly like VF-B.

Same camera, painter (Paintkit), ground stroke passes, sprite compositing, grade, atmosphere, foreground and finish as
forest_still.py / forest_still2.py. Only the area's palette, ground features (water, litter, root floor), plant kit and
lights change: a variation inside the approved look, not a new style (ART_BIBLE section 12).

    python tools/art/paintkit/areas.py fen|thorn|deep|all      -> docs/run/r1/<area>_still.png (+ _x2 crop, _grey)
"""
from __future__ import annotations

import math
import os
import random
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageOps

sys.path.insert(0, os.path.dirname(__file__))
import designs2 as D  # noqa: E402
import face  # noqa: E402
import forest_still as F  # noqa: E402
from forest_still import CHAR_SCALE, CX, CY, H, KX, KY, S, W, Sprite, area_k, seg_dist, wnoise, world_grid  # noqa: E402
from paintkit import kuwahara  # noqa: E402
from paintkit2 import MATERIALS, Canvas, blur, ellipse_pts, hexc, mix, rough, smoothstep, tube_pts, value_noise  # noqa: E402

OUT = os.path.join(F.ROOT, "docs", "run", "r1")

# ------------------------------------------------------------------ palettes (VF-B's Glowcap Hollow values for reference)
HOLLOW = dict(soil=("#3a2c32", "#44342c"), litter=("#4e3022", "#6a4628"), moss=("#2a4430", "#4a7244"), path="#74604e",
              leaf_cols=("#8a4a26", "#a8682e", "#6a3020", "#c0903a", "#5a3a2a", "#7a5a3a"), grass="#5e8e4a",
              flowers=("#e8e0f0", "#a8b8ff", "#f0d870"), pebble="#5a5866", amb="#3e4c80", amb_k=0.86, dapple="#8aa0e0",
              rim="#9ab0f0", rim_k=0.55, fog="#26344e", far_k=0.45, shaft="#9ab4ff", firefly="#d8ff8a", fg_tint="#5a6a9a",
              lift=1.18, leaf_n=9000, grass_n=2600)


def soft_shapes(shapes, sigma, seed=0):
    """Hand-placed soft shapes (x, y, rx, ry, rot, strength) in screen px -> 0..1 map (as forest_still2)."""
    m = np.zeros((H, W), np.float32)
    for (x, y, rx, ry, rot, k) in shapes:
        layer = Image.new("L", (W, H), 0)
        pts = rough(ellipse_pts(x, y, rx, ry, n=40, rot=rot, seed=int(x)), max(rx, ry) * 0.12, int(y), freq=4)
        ImageDraw.Draw(layer).polygon(pts, fill=int(255 * k))
        m = np.maximum(m, np.asarray(layer, np.float32) / 255)
    return np.clip(blur(m, sigma), 0, 1)


# ------------------------------------------------------------------ ground
def paint_ground(A, rnd, path, water=None, extras=None):
    """VF-B's ground painter with the area's palette. water: 0..1 map of open water (painted after the soil, kept off
    the path). Returns (canvas, path mask, water mask)."""
    X, Z = world_grid()
    n1, n2, n3 = wnoise(X, Z, 2.2, 1), wnoise(X, Z, 0.7, 2), wnoise(X, Z, 5.0, 3)
    dp = seg_dist(X, Z, path)
    pathm = smoothstep(1.05, 0.55, dp + (n2 - 0.5) * 0.7)
    rc = np.sqrt((X / 9.0) ** 2 + (Z / 6.5) ** 2)
    edge = smoothstep(0.75, 1.25, rc + (n3 - 0.5) * 0.5)
    hx = lambda h: hexc(h)[None, None]
    soil = mix(hx(A["soil"][0]), hx(A["soil"][1]), n1[..., None])
    moss_amt = smoothstep(0.50, 0.56, n1 * 0.5 + n2 * 0.25 + n3 * 0.25 + A.get("moss_bias", 0.0)) * (1 - pathm) * (1 - edge * 0.3)
    moss = mix(hx(A["moss"][0]), hx(A["moss"][1]), n2[..., None])
    litter = mix(hx(A["litter"][0]), hx(A["litter"][1]), n2[..., None])
    alb = mix(soil, litter, (smoothstep(0.45, 0.65, n2) * 0.45 + edge * 0.35)[..., None])
    alb = mix(alb, moss, moss_amt[..., None])
    alb = mix(alb, hx(A["path"]) * (0.9 + n2[..., None] * 0.2), (pathm * 0.9)[..., None])
    rim_ = smoothstep(0.3, 0.45, pathm) * smoothstep(0.62, 0.45, pathm)
    alb = alb * (1 - rim_[..., None] * 0.2)
    wat = np.zeros((H, W), np.float32) if water is None else np.clip(water * (1 - pathm * 1.6), 0, 1)
    hgt = (n3 - 0.5) * 0.9 + (n1 - 0.5) * 0.3 - pathm * 0.15 - wat * 0.6
    gy, gx = np.gradient(blur(hgt, 3))
    shade = np.clip(1.0 + (-gx * 0.6 - gy * 0.8) * 120, 0.65, 1.3)
    alb = alb * shade[..., None] * A["lift"]
    if water is not None:   # wet dark bank where the water meets the soil
        bank = smoothstep(0.05, 0.4, blur(wat, 6)) * (1 - wat)
        alb = alb * (1 - bank[..., None] * 0.45)

    c = Canvas(W, H, 1.0, seed=5)
    flow_a = math.atan2(KY, KX)
    ang = flow_a + (wnoise(X, Z, 1.5, 7) - 0.5) * 2.2
    fx, fy = np.cos(ang).astype(np.float32), np.sin(ang).astype(np.float32)
    target = np.clip(alb, 0, 1).astype(np.float32)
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
    dry = 1 - smoothstep(0.1, 0.4, wat)

    dens = (0.15 + 0.85 * (edge * 0.7 + 0.3) * (1 - pathm * 0.85)) * dry
    leaf_cols = [hexc(h) for h in A["leaf_cols"]]
    for _ in range(int(A["leaf_n"] * area_k())):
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
    for _ in range(int(A["grass_n"] * area_k())):
        x, y = rnd.random() * W, rnd.random() * H
        if pathm[int(y), int(x)] > 0.6 or dry[int(y), int(x)] < 0.5 or \
                rnd.random() > 0.25 + moss_amt[int(y), int(x)] * 0.6 + rim_[int(y), int(x)] * 0.8:
            continue
        g = hexc(A["grass"]) * (0.65 + rnd.random() * 0.55)
        for k in range(5 + rnd.randrange(6)):
            dx = (rnd.random() - 0.5) * 12
            hgt_ = 6 + rnd.random() * 9
            c.stroke_px([(x + dx * 0.3, y), (x + dx * 0.8, y - hgt_ * 0.6), (x + dx * 1.2, y - hgt_)], 1.6,
                        g * (0.8 + rnd.random() * 0.4), 0.9, taper=(1, 0.7, 0.05))
    for _ in range(int(420 * area_k())):
        x, y = rnd.random() * W, rnd.random() * H
        if moss_amt[int(y), int(x)] < 0.4 or dry[int(y), int(x)] < 0.5:
            continue
        col = A["flowers"][rnd.randrange(len(A["flowers"]))]
        for k in range(3 + rnd.randrange(4)):
            c.dot(x + (rnd.random() - 0.5) * 14, y + (rnd.random() - 0.5) * 6, 1.3, col, 0.95)
    for _ in range(int(160 * area_k())):   # twigs
        x, y = rnd.random() * W, rnd.random() * H
        if dry[int(y), int(x)] < 0.5:
            continue
        a = rnd.random() * math.pi
        L = 10 + rnd.random() * 16
        c.stroke_px([(x, y), (x + math.cos(a) * L, y + math.sin(a) * L * 0.5)], 1.6, hexc("#3a2418"), 0.9, taper=(1, 0.8))
        c.stroke_px([(x, y - 0.8), (x + math.cos(a) * L, y + math.sin(a) * L * 0.5 - 0.8)], 0.6, hexc("#8a6a4a"), 0.6, taper=(1, 0.5))
    for _ in range(int(260 * area_k())):   # pebbles
        x, y = rnd.random() * W, rnd.random() * H
        if dry[int(y), int(x)] < 0.5:
            continue
        r = 1.5 + rnd.random() * 2.5
        c.flat(c.mask(ellipse_pts(x, y, r, r * 0.6, seed=int(x))), hexc(A["pebble"]) * (0.8 + rnd.random() * 0.4), 1.0)
        c.dot(x - r * 0.3, y - r * 0.3, r * 0.35, "#a8aab8", 0.8)
    if water is not None:
        paint_water(c, wat, A, rnd)
    if extras:
        extras(c, X, Z, pathm, wat, rnd)
    c.finish(0.05, 0.05)
    return c, pathm, wat


def paint_water(c, wat, A, rnd):
    """Still, dark water: glassy body, a pale band of reflected sky, ripple lines, a soft moonlit edge."""
    deep, mid, sky = (hexc(h) for h in A["water"])
    yy = np.arange(H, dtype=np.float32)[:, None]
    n = value_noise(H, W, 90, 61, 3)
    body = mix(mid[None, None], deep[None, None], np.clip(smoothstep(0.3, 1.0, wat) * 0.8 + (n - 0.5) * 0.3, 0, 1)[..., None])
    band = (smoothstep(0.35, 0.6, value_noise(H, W, 220, 62, 2)) * 0.5 * smoothstep(1000, 200, yy))[..., None]
    body = mix(body, np.broadcast_to(sky, body.shape), band)
    a = smoothstep(0.25, 0.55, wat)[..., None]
    c.rgb = c.rgb * (1 - a) + body * a
    for _ in range(int(900 * area_k())):         # horizontal ripple glints
        x, y = rnd.random() * W, rnd.random() * H
        if wat[int(y), int(x)] < 0.7:
            continue
        L = 6 + rnd.random() * 22
        c.stroke_px([(x, y), (x + L, y + 0.3)], 1.0, sky * (1.2 + rnd.random() * 0.4), 0.35 + rnd.random() * 0.3, taper=(0.2, 1, 0.2))
    edge = smoothstep(0.2, 0.5, wat) * smoothstep(0.75, 0.5, wat)   # moonlit lip where water meets bank
    c.rgb = c.rgb + (edge * 0.25)[..., None] * sky
    c.emit = np.maximum(c.emit, (smoothstep(0.6, 1.0, wat) * band[..., 0] * 0.06)[..., None] * sky)


# ------------------------------------------------------------------ sprites with reflections
class ASprite(Sprite):
    def __init__(self, cf, pos, mirror=False, shadow=30.0, name="", reflect=False):
        super().__init__(cf[0], cf[1], pos, mirror=mirror, shadow=shadow, name=name)
        self.reflect = reflect


def composite(ground, sprites, wat, A):
    """forest_still.composite plus reflections (D-042): a sprite standing in or beside water draws a copy flipped about
    its foot, masked to the water, rippled, darker and cooler. Emission reflects too."""
    alb = ground.rgb.copy()
    emit = ground.emit.copy()
    if wat is not None:
        tint = hexc(A.get("refl_tint", "#7a9ab8"))
        rip = value_noise(H, W, 14, 71, 2) - 0.5
        for s in sprites:
            if not s.reflect:
                continue
            fy = int(round(s.foot[1]))
            fr = fy - s.y                       # foot row inside the sprite
            if fr <= 0:
                continue
            h_, w_ = s.a.shape
            rows = min(fr, H - fy)
            for d in range(rows):
                sy = fr - d
                yy = fy + d
                if sy >= h_ or sy < 0:
                    continue
                shift = int(rip[yy, min(W - 1, max(0, int(s.foot[0])))] * (2 + d * 0.05) * 6)
                x0 = s.x + shift
                xa, xb = max(0, x0), min(W, x0 + w_)
                if xb <= xa:
                    continue
                sl = slice(xa - x0, xb - x0)
                a = s.a[sy, sl] * wat[yy, xa:xb] * 0.7 * (1 - d / max(rows, 1) * 0.5)
                alb[yy, xa:xb] = alb[yy, xa:xb] * (1 - a[:, None]) + (s.rgb[sy, sl] * tint * 0.55) * a[:, None]
                emit[yy, xa:xb] = emit[yy, xa:xb] + s.e[sy, sl] * a[:, None] * 0.6
    g = type("G", (), {})()
    g.rgb, g.emit = alb, emit
    return F.composite(g, sprites, None)


# ------------------------------------------------------------------ grade, atmosphere, particles, foreground (VF-B's, coloured)
def grade(A, alb, emit, nrm, spr, gyb, lights, dap):
    amb = hexc(A["amb"]) * A["amb_k"]
    L = np.broadcast_to(amb, alb.shape).copy()
    L += (dap * (1 - spr) * 0.32)[..., None] * hexc(A["dapple"])
    rim = np.clip(-nrm[..., 0] * 0.6 - nrm[..., 1] * 0.8, 0, 1) ** 1.5 * spr
    L += (rim * A["rim_k"])[..., None] * hexc(A["rim"])
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    for (lx, ly, gx, gy, rx, ry, col, power, ht) in lights:
        f = F.light_pool(gyb, gx, gy, rx, ry)
        dx, dy, dz = lx - xx, ly - yy, np.full_like(xx, ht)
        ln = np.sqrt(dx * dx + dy * dy + dz * dz) + 1e-3
        ndl = np.clip((nrm[..., 0] * dx + nrm[..., 1] * dy + nrm[..., 2] * dz) / ln, 0, 1)
        fac = np.where(spr > 0.05, 0.35 + 0.95 * ndl, 1.0)
        L += (f * fac * power)[..., None] * hexc(col)
    out = alb * L
    out = out + emit * 0.9 + blur(emit, 3) * 0.7 + blur(emit, 14) * 0.6 + blur(emit, 40) * 0.5
    return out


def atmosphere(A, out, mist, shafts):
    yy = np.arange(H, dtype=np.float32)[:, None]
    far = smoothstep(420, -40, yy) * A["far_k"]
    amt = np.clip(far + mist, 0, 0.75)
    out = mix(out, np.broadcast_to(hexc(A["fog"]), out.shape), amt[..., None])
    xx = np.arange(W, dtype=np.float32)[None, :]
    sh = np.zeros((H, W), np.float32)
    for (x0, w, s) in shafts:
        u = (xx - x0) - (yy * 0.55)
        sh += np.exp(-(u / w) ** 2) * s * smoothstep(900, 0, yy)
    sh *= 0.6 + 0.8 * value_noise(H, W, 60, 51, 2)
    return out + sh[..., None] * hexc(A["shaft"])


def particles(A, out, rnd, motes):
    """motes: [(x, y, colour, n, spread_x, rise)] drifting up from glowing things; plus the area's fireflies."""
    emit = np.zeros_like(out)
    for _ in range(A.get("fireflies", 38)):
        x, y = rnd.random() * W, 120 + rnd.random() * 820
        emit[max(0, int(y) - 1):int(y) + 2, max(0, int(x) - 1):int(x) + 2] = hexc(A["firefly"]) * (0.6 + rnd.random() * 0.6)
    for (gx, gy, col, n, sx, rise) in motes:
        for _ in range(n):
            x, y = gx + (rnd.random() - 0.5) * sx, gy - rnd.random() * rise
            if 0 <= x < W and 0 <= y < H:
                emit[int(y), int(x)] = hexc(col) * (0.5 + rnd.random() * 0.5)
    return out + emit + blur(emit, 2) * 2.5 + blur(emit, 7) * 2.0


def foreground(A, out, rnd):
    """VF-B's dark framing (canopy overhang, hanging moss, near-camera ferns) in the area's colours."""
    c = Canvas(W, H, 1.0, seed=77)
    M = c.mask
    fol = A.get("fg_foliage", ("#16222c", "#05080c", "#2e4a56", "#4a7a9a"))
    for i in range(16):
        x = -60 + i * 130 + rnd.random() * 60
        y = -40 + rnd.random() * 70
        if 640 < x < 1240 and rnd.random() < 0.6:
            continue
        cl = M(D.scallop_pts(x, y, 120 + rnd.random() * 60, 70 + rnd.random() * 40, bumps=9, depth=0.22, seed=i))
        c.paint2(cl, "foliage", base=fol[0], shadow=fol[1], light=fol[2], thickness=40, seed=i, rim=fol[3], cast=0, ink=0.4, rim_amt=0.6)
    for k in range(A.get("fg_strands", 14)):
        x = rnd.random() * W
        if 700 < x < 1220:
            continue
        L = 60 + rnd.random() * 110
        pts = [(x + math.sin(j) * 3, 40 + j * L / 6) for j in range(7)]
        c.paint2(M(tube_pts(pts, [8, 7, 6, 5, 3, 2, 1])), "moss", base="#2a3a34", shadow="#0a1010", light="#5a7a6a", thickness=3, cast=0, ink=0.4)
    for (bx, by, sc, flip) in A.get("fg_plants", ((120, 1130, 3.4, False), (1820, 1140, 3.0, True), (520, 1150, 2.0, False))):
        f, foot = A.get("fg_plant_fn", lambda s, sd: D.fern(s, seed=sd, dark=True))(sc, int(bx))
        im = f.image()
        if flip:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        x, y = int(bx - foot[0] * sc), int(by - foot[1] * sc)
        layer = Image.fromarray((np.dstack([c.rgb, c.a]) * 255).astype(np.uint8), "RGBA")
        layer.alpha_composite(im, (x, y)) if x >= 0 else layer.alpha_composite(im.crop((-x, 0, im.width, im.height)), (0, y))
        arr = np.asarray(layer).astype(np.float32) / 255
        c.rgb, c.a = arr[..., :3], arr[..., 3]
    fg = c.rgb * hexc(A["fg_tint"]) * 0.55
    soft = blur(np.dstack([fg * c.a[..., None], c.a]), 1.4)
    a2 = np.clip(soft[..., 3], 0, 1)
    col = soft[..., :3] / np.maximum(a2[..., None], 1e-3)
    return out * (1 - a2[..., None]) + col * a2[..., None]


def forager_sprite():
    return ASprite((face.forager("A", "neutral", CHAR_SCALE * 2), D.FORAGER_FOOT), S(0, 0), shadow=36, name="forager", reflect=True)


def lantern_lights():
    lx, ly = CX + 43, CY - 92
    return [(lx, ly, lx, CY + 4, 360, 180, "#ffb066", 1.55, 90), (lx, ly, lx, CY + 4, 900, 450, "#ff9a5a", 0.18, 200)]


def soft_periphery(out, k=0.55, sat=0.8):
    """Sharp where the player looks, soft at the edges (Ori): blend toward a blurred, slightly desaturated copy by distance from centre."""
    from PIL import ImageFilter
    img = Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), "RGB").filter(ImageFilter.GaussianBlur(2.2))
    bl = np.asarray(img, np.float32) / 255
    g = bl.mean(-1, keepdims=True)
    bl = g + (bl - g) * sat
    yy, xx = np.mgrid[0:out.shape[0], 0:out.shape[1]]
    d = np.hypot((xx - CX) / (out.shape[1] * 0.5), (yy - CY) / (out.shape[0] * 0.55))
    m = np.clip((d - 0.55) / 0.45, 0, 1)[..., None] * k
    return out * (1 - m) + bl * m


def render(name, A, ground, wat, sprites, lights, dap, mist, shafts, motes, rnd, post=None):
    t0 = time.time()
    alb, emit, nrm, spr, gyb = composite(ground, sprites, wat, A)
    out = grade(A, alb, emit, nrm, spr, gyb, lights, dap)
    out = atmosphere(A, out, mist, shafts)
    out = particles(A, out, rnd, motes)
    out = foreground(A, out, rnd)
    if post is not None:
        out = post(out)
    out = F.finish(out)
    img = Image.fromarray((out * 255 + 0.5).astype(np.uint8), "RGB")
    os.makedirs(OUT, exist_ok=True)
    img.save(os.path.join(OUT, name + ".png"))
    ImageOps.grayscale(img).save(os.path.join(OUT, name + "_grey.png"))
    img.crop((CX - 480, CY - 330, CX + 480, CY + 210)).resize((1920, 1080), Image.NEAREST).save(os.path.join(OUT, name + "_x2.png"))
    pool = np.asarray(ImageOps.grayscale(img), np.float32)
    inside = pool[CY - 60:CY + 40, CX - 160:CX + 160].mean()
    outside = np.concatenate([pool[200:900, 80:400].ravel(), pool[200:900, 1520:1840].ravel()]).mean()
    print(f"{name}: lantern pool / outside = {inside / outside:.2f}  ({time.time() - t0:.0f} s to grade)", flush=True)


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    for a in (["fen", "thorn", "deep"] if which == "all" else [which]):
        mod = __import__("area_" + a)
        mod.build()


def kit_sheet(name, items, cols=4, cell=(420, 420)):
    """Quick look at a plant kit: each painted canvas (1x, as in game) on the night ground colour, with its foot marked."""
    rows = (len(items) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell[0], rows * cell[1]), (26, 30, 40))
    d = ImageDraw.Draw(sheet)
    for i, (label, (cv, foot)) in enumerate(items):
        im = cv.image()
        im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
        if im.width > cell[0] - 10 or im.height > cell[1] - 30:
            k = min((cell[0] - 10) / im.width, (cell[1] - 30) / im.height)
            im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)
        x0, y0 = (i % cols) * cell[0], (i // cols) * cell[1]
        sheet.paste(im, (x0 + (cell[0] - im.width) // 2, y0 + cell[1] - 20 - im.height), im)
        d.text((x0 + 6, y0 + 4), label, fill=(200, 210, 230))
    os.makedirs(OUT, exist_ok=True)
    sheet.save(os.path.join(OUT, name + ".png"))
