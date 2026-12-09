"""Paintkit: a small raster painting toolkit (numpy + Pillow).

Assets are painted, not described: every part gets a silhouette, an inflated
height field (form), light-driven shading in soft painterly bands, brush streaks
that follow the form, visible accent strokes, a variable-weight ink line and
cast shadows onto what is underneath.

Coordinates: design units (u). A Canvas renders at `scale` pixels per unit, so
the same painting script can produce a 2x game asset or a large sheet preview.
"""
from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFont

# ------------------------------------------------------------------ basics

def hexc(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float32)


def mix(a, b, t):
    return a + (b - a) * t


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0 + 1e-9), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def _box(a: np.ndarray, r: int, axis: int) -> np.ndarray:
    if r < 1:
        return a
    pad = [(0, 0)] * a.ndim
    pad[axis] = (r + 1, r)
    p = np.pad(a, pad, mode="edge")
    c = np.cumsum(p, axis=axis, dtype=np.float64)
    n = a.shape[axis]
    hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=axis)
    lo = np.take(c, np.arange(0, n), axis=axis)
    return ((hi - lo) / (2 * r + 1)).astype(np.float32)


def blur(a: np.ndarray, sigma: float) -> np.ndarray:
    """Gaussian-ish blur (3 box passes) over the first two axes."""
    if sigma < 0.4:
        return a.astype(np.float32)
    r = max(1, int(round((math.sqrt(4 * sigma * sigma + 1) - 1) / 2)))
    out = a.astype(np.float32)
    for _ in range(3):
        out = _box(out, r, 0)
        out = _box(out, r, 1)
    return out


def resize_f(a: np.ndarray, w: int, h: int) -> np.ndarray:
    return np.asarray(Image.fromarray(a.astype(np.float32), "F").resize((w, h), Image.BICUBIC))


def value_noise(h: int, w: int, cell: float, seed: int, octaves: int = 3, persistence: float = 0.5) -> np.ndarray:
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32)
    amp, total = 1.0, 0.0
    for o in range(octaves):
        c = max(1.0, cell / (2 ** o))
        gh, gw = int(h / c) + 3, int(w / c) + 3
        g = rng.random((gh, gw)).astype(np.float32)
        big = resize_f(g, int(gw * c), int(gh * c))
        out += big[:h, :w] * amp
        total += amp
        amp *= persistence
    return np.clip(out / total, 0, 1)


def bilinear(img: np.ndarray, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    h, w = img.shape[:2]
    x = np.clip(x, 0, w - 1.001)
    y = np.clip(y, 0, h - 1.001)
    x0 = x.astype(np.int32)
    y0 = y.astype(np.int32)
    fx = x - x0
    fy = y - y0
    if img.ndim == 3:
        fx = fx[..., None]
        fy = fy[..., None]
    a = img[y0, x0]
    b = img[y0, x0 + 1]
    c = img[y0 + 1, x0]
    d = img[y0 + 1, x0 + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def lic(src: np.ndarray, fx: np.ndarray, fy: np.ndarray, length: int, step: float = 1.0) -> np.ndarray:
    """Line-integral convolution: smear src along the (fx, fy) flow."""
    h, w = fx.shape
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    acc = src.astype(np.float32).copy()
    n = 1.0
    for sign in (1.0, -1.0):
        px, py = xs.copy(), ys.copy()
        for i in range(length):
            vx = bilinear(fx, px, py)
            vy = bilinear(fy, px, py)
            px += sign * vx * step
            py += sign * vy * step
            wgt = 1.0 - i / (length + 1.0)
            acc += bilinear(src, px, py) * wgt
            n += wgt
    return acc / n


def kuwahara(img: np.ndarray, r: int) -> np.ndarray:
    """Classic 4-quadrant Kuwahara filter: flattens colour into painterly patches."""
    H, W, C = img.shape
    lum = img.mean(-1, keepdims=True)
    data = np.concatenate([img, lum * lum, lum], -1).astype(np.float64)
    p = np.pad(data, ((r, r), (r, r), (0, 0)), mode="edge")
    S = np.zeros((p.shape[0] + 1, p.shape[1] + 1, p.shape[2]))
    S[1:, 1:] = p.cumsum(0).cumsum(1)
    k = r + 1
    best_var = None
    out = None
    for dy in (0, r):
        for dx in (0, r):
            ssum = (S[dy + k:dy + k + H, dx + k:dx + k + W] - S[dy:dy + H, dx + k:dx + k + W]
                    - S[dy + k:dy + k + H, dx:dx + W] + S[dy:dy + H, dx:dx + W]) / (k * k)
            mean = ssum[..., :C]
            var = ssum[..., C] - ssum[..., C + 1] ** 2
            if out is None:
                out, best_var = mean.copy(), var
            else:
                sel = var < best_var
                out[sel] = mean[sel]
                best_var = np.where(sel, var, best_var)
    return out.astype(np.float32)


# ------------------------------------------------------------------ curves

def catmull(points, closed=True, samples=10):
    pts = list(points)
    n = len(pts)
    out = []
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        p0 = pts[(i - 1) % n] if closed else pts[max(i - 1, 0)]
        p1 = pts[i]
        p2 = pts[(i + 1) % n] if closed else pts[min(i + 1, n - 1)]
        p3 = pts[(i + 2) % n] if closed else pts[min(i + 2, n - 1)]
        for s in range(samples):
            t = s / samples
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    if not closed:
        out.append(pts[-1])
    return out


def ellipse_pts(cx, cy, rx, ry, n=48, rot=0.0, wobble=0.0, seed=0):
    rnd = random.Random(seed)
    ph = [rnd.random() * 6.28 for _ in range(3)]
    out = []
    cr, sr = math.cos(rot), math.sin(rot)
    for i in range(n):
        a = i / n * math.tau
        k = 1 + wobble * (0.5 * math.sin(3 * a + ph[0]) + 0.3 * math.sin(5 * a + ph[1]) + 0.2 * math.sin(7 * a + ph[2]))
        x, y = math.cos(a) * rx * k, math.sin(a) * ry * k
        out.append((cx + x * cr - y * sr, cy + x * sr + y * cr))
    return out


def scallop_pts(cx, cy, rx, ry, bumps=9, depth=0.16, seed=0, n=140):
    """Leaf-cluster outline: an ellipse made of rounded bumps."""
    rnd = random.Random(seed)
    ph = rnd.random() * math.tau
    amp = [0.7 + rnd.random() * 0.6 for _ in range(bumps)]
    out = []
    for i in range(n):
        a = i / n * math.tau
        k = int((a + ph) / math.tau * bumps) % bumps
        b = abs(math.sin((a + ph) * bumps / 2))
        r = 1 - depth + depth * b ** 0.6 * amp[k]
        out.append((cx + math.cos(a) * rx * r, cy + math.sin(a) * ry * r))
    return out


def tube_pts(path, widths, samples=8, cap=True):
    """Closed outline of a tapered tube along an open path (design units)."""
    c = catmull(path, closed=False, samples=samples)
    n = len(c)
    ws = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(widths)), widths)
    left, right = [], []
    for i in range(n):
        a = c[max(i - 1, 0)]
        b = c[min(i + 1, n - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        l = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / l, dx / l
        left.append((c[i][0] + nx * ws[i] / 2, c[i][1] + ny * ws[i] / 2))
        right.append((c[i][0] - nx * ws[i] / 2, c[i][1] - ny * ws[i] / 2))
    out = left + right[::-1]
    if cap:
        # round the end caps a little
        return catmull(out[:: max(1, len(out) // 60)], closed=True, samples=4)
    return out


# ------------------------------------------------------------------ canvas

INK = hexc("#1a1024")


class Canvas:
    def __init__(self, w_units, h_units, scale, seed=1, bg=None):
        self.s = scale
        self.W = int(round(w_units * scale))
        self.H = int(round(h_units * scale))
        self.rgb = np.zeros((self.H, self.W, 3), np.float32)
        self.a = np.zeros((self.H, self.W), np.float32)
        self.emit = np.zeros((self.H, self.W, 3), np.float32)
        self.nrm = np.zeros((self.H, self.W, 3), np.float32)
        self.nrm[..., 2] = 1.0
        self.seed = seed
        if bg is not None:
            self.rgb[:] = bg
            self.a[:] = 1.0
        # light rig (image space: +x right, +y down, +z toward viewer)
        self.key = np.array([-0.55, -0.65, 0.52], np.float32)
        self.key /= np.linalg.norm(self.key)
        self.rim_dir = np.array([0.85, -0.25], np.float32)
        self.rim_dir /= np.linalg.norm(self.rim_dir)
        self.grain = value_noise(self.H, self.W, 2.0 * max(1.0, scale), seed + 7, octaves=2)
        self.paper = value_noise(self.H, self.W, 30.0 * scale, seed + 11, octaves=4)

    # -- geometry -> pixels
    def mask(self, pts, ss=3) -> np.ndarray:
        im = Image.new("L", (self.W * ss, self.H * ss), 0)
        d = ImageDraw.Draw(im)
        d.polygon([(x * self.s * ss, y * self.s * ss) for x, y in pts], fill=255)
        im = im.resize((self.W, self.H), Image.BOX)
        return np.asarray(im, np.float32) / 255.0

    def union(self, *masks):
        out = np.zeros((self.H, self.W), np.float32)
        for m in masks:
            out = np.maximum(out, m)
        return out

    # -- form
    def height(self, m, thickness):
        r = max(1.0, thickness * self.s)
        b = blur(m, r * 0.55)
        h = np.clip((b - 0.5) * 2.0, 0, 1)
        h = np.sqrt(h)
        return h * m

    def normals(self, h, depth_px):
        gy, gx = np.gradient(blur(h, 1.0) * depth_px)
        n = np.stack([-gx, -gy, np.ones_like(gx)], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        return n

    # -- the main painting call
    def paint(self, m, *, base, shadow=None, light=None, rim=None, thickness=10.0, depth=1.0,
              flow="contour", flow_angle=0.0, streak=0.5, smear=4, bands=(0.15, 0.6),
              breakup=0.3, dabs=1.0, jitter=0.07, accents=0.5, ink=1.0, ink_w=1.5, cast=1.0,
              bounce=None, emit=None, emit_mask=None, gloss=0.0, seed=None, height=None,
              texture=None, ink_color=None, tint_noise=0.10, rim_amt=0.75):
        """Paint mask m (full-canvas array). Work happens on the mask's bounding box."""
        seed = self.seed if seed is None else seed
        rnd = np.random.default_rng(seed)
        cv = lambda c, d=None: hexc(c) if isinstance(c, str) else (np.asarray(c, np.float32) if c is not None else d)
        base = cv(base)
        shadow = cv(shadow, base * np.array([0.40, 0.38, 0.56], np.float32))
        light = cv(light, np.clip(base * 1.25 + np.array([0.08, 0.06, 0.0], np.float32), 0, 1))
        rim = cv(rim, hexc("#8fe3ff")) if rim is not False else None
        bounce = cv(bounce)
        ink_color = cv(ink_color, INK)

        ys, xs = np.nonzero(m > 0.003)
        if len(xs) == 0:
            return None, None
        pad = int((thickness + 12) * self.s)
        y0, y1 = max(0, ys.min() - pad), min(self.H, ys.max() + pad + 1)
        x0, x1 = max(0, xs.min() - pad), min(self.W, xs.max() + pad + 1)
        sl = (slice(y0, y1), slice(x0, x1))
        mm = m[sl]
        H, W = mm.shape

        if cast > 0:
            self._cast_shadow(mm, sl, cast)

        h = self.height(mm, thickness) if height is None else height[sl]
        n = self.normals(h, thickness * self.s * depth)
        dif = np.clip((n * self.key).sum(-1), -1, 1)

        nz = value_noise(H, W, 9.0 * self.s, seed + 3, octaves=3)
        v = dif + (nz - 0.5) * breakup
        t1 = smoothstep(bands[0] - 0.06, bands[0] + 0.06, v)
        t2 = smoothstep(bands[1] - 0.05, bands[1] + 0.05, v)
        col = mix(shadow[None, None], base[None, None], t1[..., None])
        col = mix(col, light[None, None], t2[..., None] * 0.9)
        if texture is not None:
            tx = texture[sl]
            col = col * (tx[..., None] if tx.ndim == 2 else tx)

        drift = value_noise(H, W, 40.0 * self.s, seed + 5, octaves=2) - 0.5
        col = col * (1 + drift[..., None] * tint_noise * np.array([1.0, 0.5, -0.9], np.float32))

        if bounce is not None:
            down = np.clip(n[..., 1], 0, 1) * (1 - t1)
            col = mix(col, bounce[None, None], (down * 0.5)[..., None])

        if rim is not None:
            rimf = np.clip(n[..., 0] * self.rim_dir[0] + n[..., 1] * self.rim_dir[1], 0, 1)
            rimf = smoothstep(0.35, 0.75, rimf * (1 - n[..., 2]) * 2.2)
            col = mix(col, rim[None, None], (rimf * rim_amt)[..., None])

        if gloss > 0:
            hv = np.array([-0.35, -0.55, 1.0], np.float32)
            hv /= np.linalg.norm(hv)
            sp = np.clip((n * hv).sum(-1), 0, 1) ** 40
            sp = smoothstep(0.35, 0.6, sp + (nz - 0.5) * 0.25)
            col = mix(col, np.array([1, 1, 0.95], np.float32)[None, None], (sp * gloss)[..., None])

        # flow field
        gy, gx = np.gradient(blur(h, 2.0 * self.s))
        mag = np.sqrt(gx * gx + gy * gy) + 1e-6
        ang = math.radians(flow_angle)
        dfx, dfy = math.cos(ang), math.sin(ang)
        if flow in ("contour", "radial"):
            w = np.clip(mag * 40.0 / self.s, 0, 1)
            ux, uy = ((-gy / mag), (gx / mag)) if flow == "contour" else ((gx / mag), (gy / mag))
            fx = ux * w + dfx * (1 - w)
            fy = uy * w + dfy * (1 - w)
        else:
            fx = np.full_like(h, dfx)
            fy = np.full_like(h, dfy)
        ln = np.sqrt(fx * fx + fy * fy) + 1e-6
        fx, fy = (fx / ln).astype(np.float32), (fy / ln).astype(np.float32)

        # paint dabs: jitter colour in clumps, flatten into patches, drag along the form
        if dabs > 0:
            j = np.stack([value_noise(H, W, 2.5 * self.s, seed + 30 + k, 2) for k in range(3)], -1) - 0.5
            lum = (value_noise(H, W, 3.5 * self.s, seed + 40, 2) - 0.5)[..., None]
            col = col * (1 + lum * jitter * 2.2) + j * jitter
            col = kuwahara(col, max(1, int(round(1.6 * self.s * dabs))))
        if smear > 0:
            col = lic(col, fx, fy, max(2, int(smear * self.s * 0.5)), 1.0)
        if streak > 0:
            hf = blur(rnd.random((H, W)).astype(np.float32), 0.45 * self.s)
            st = lic(hf, fx, fy, max(3, int(4 * self.s)), 1.0)
            st = (st - st.mean()) / (st.std() + 1e-6)
            col = col * (1 + st[..., None] * streak * 0.06)

        col = np.clip(col, 0, 1)
        a3 = mm[..., None]
        self.rgb[sl] = self.rgb[sl] * (1 - a3) + col * a3
        self.a[sl] = self.a[sl] + mm * (1 - self.a[sl])
        self.nrm[sl] = mix(self.nrm[sl], n, a3)

        if accents > 0:
            self._accents(mm, (y0, x0), t1, t2, fx, fy, base, shadow, light, accents, rnd)

        if emit is not None:
            e = cv(emit)
            em = mm if emit_mask is None else emit_mask[sl] * mm
            self.emit[sl] = np.maximum(self.emit[sl], em[..., None] * e[None, None])

        if ink > 0:
            self.ink_edge(m, ink_w * ink, color=ink_color, seed=seed, region=sl)
        hf_full = np.zeros((self.H, self.W), np.float32)
        hf_full[sl] = h
        return hf_full, n

    def shade(self, m, amount=0.5, color="#1a1030", soft=3.0, offset=(0, 0)):
        """Painted occlusion/shadow glaze: darken what is already there inside m."""
        k = blur(m, soft * self.s)
        if offset != (0, 0):
            k = np.roll(np.roll(k, int(offset[1] * self.s), 0), int(offset[0] * self.s), 1)
        col = hexc(color) if isinstance(color, str) else color
        k = (k * amount)[..., None]
        self.rgb = self.rgb * (1 - k) + self.rgb * col * 2.0 * k

    def glaze(self, m, color, amount=0.5, soft=2.0, mode="add"):
        k = blur(m, soft * self.s)[..., None] * amount
        col = hexc(color) if isinstance(color, str) else color
        if mode == "add":
            self.rgb = np.clip(self.rgb + col * k, 0, 1)
        else:
            self.rgb = self.rgb * (1 - k) + col * k

    # -- compositing
    def _comp(self, col, a):
        a3 = a[..., None]
        self.rgb = self.rgb * (1 - a3) + col * a3
        self.a = self.a + a * (1 - self.a)

    def _cast_shadow(self, mm, sl, strength):
        off = int(round(3.0 * self.s))
        sh = np.roll(np.roll(blur(mm, 2.2 * self.s), off, 0), off, 1)
        ao = blur(mm, 5.0 * self.s)
        k = np.clip(sh * 0.45 + ao * 0.25, 0, 0.6) * strength * (1 - mm)
        tint = np.array([0.20, 0.12, 0.32], np.float32)
        reg = self.rgb[sl]
        self.rgb[sl] = mix(reg, reg * tint * 1.6, (k * (self.a[sl] > 0.01))[..., None])

    def _accents(self, m, origin, t1, t2, fx, fy, base, shadow, light, amount, rnd):
        oy, ox = origin
        H, W = m.shape
        area = float(m.sum())
        count = int(area / (90.0 * self.s * self.s) * amount)
        if count <= 0:
            return
        ys, xs = np.nonzero(m > 0.9)
        if len(xs) == 0:
            return
        idx = rnd.integers(0, len(xs), size=count)
        for i in idx:
            x, y = float(xs[i]), float(ys[i])
            lit = t2[ys[i], xs[i]]
            dark = 1 - t1[ys[i], xs[i]]
            if lit > 0.6:
                c = np.clip(light * 1.12 + 0.03, 0, 1)
                al = 0.55
            elif dark > 0.6:
                c = shadow * 0.8
                al = 0.45
            else:
                c = mix(base, light, 0.45)
                al = 0.35
            length = (3.0 + rnd.random() * 6.0) * self.s
            width = (1.1 + rnd.random() * 1.4) * self.s
            pts = [(x, y)]
            px, py = x, y
            for _ in range(5):
                vx = float(bilinear(fx, np.array(px), np.array(py)))
                vy = float(bilinear(fy, np.array(px), np.array(py)))
                px += vx * length / 5
                py += vy * length / 5
                pts.append((px, py))
            full = np.zeros((self.H, self.W), np.float32)
            full[oy:oy + H, ox:ox + W] = m
            self.stroke_px([(p[0] + ox, p[1] + oy) for p in pts], width, c, al, clip=full)

    # -- strokes (pixel coordinates)
    def stroke_px(self, pts, width, color, alpha=1.0, taper=(0.2, 1.0, 0.25), clip=None, ss=3):
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        pad = width * 2 + 2
        x0, y0 = int(max(0, min(xs) - pad)), int(max(0, min(ys) - pad))
        x1, y1 = int(min(self.W, max(xs) + pad)), int(min(self.H, max(ys) + pad))
        if x1 <= x0 or y1 <= y0:
            return
        c = catmull(pts, closed=False, samples=4) if len(pts) > 2 else pts
        n = len(c)
        ws = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(taper)), taper) * width
        left, right = [], []
        for i in range(n):
            a = c[max(i - 1, 0)]
            b = c[min(i + 1, n - 1)]
            dx, dy = b[0] - a[0], b[1] - a[1]
            l = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / l, dx / l
            left.append((c[i][0] + nx * ws[i] / 2, c[i][1] + ny * ws[i] / 2))
            right.append((c[i][0] - nx * ws[i] / 2, c[i][1] - ny * ws[i] / 2))
        poly = left + right[::-1]
        bw, bh = x1 - x0, y1 - y0
        im = Image.new("L", (bw * ss, bh * ss), 0)
        ImageDraw.Draw(im).polygon([((x - x0) * ss, (y - y0) * ss) for x, y in poly], fill=255)
        mk = np.asarray(im.resize((bw, bh), Image.BOX), np.float32) / 255.0
        # bristle breakup
        g = self.grain[y0:y1, x0:x1]
        mk = mk * np.clip(0.55 + g * 0.9, 0, 1)
        if clip is not None:
            mk = mk * clip[y0:y1, x0:x1]
        mk *= alpha
        col = hexc(color) if isinstance(color, str) else np.asarray(color, np.float32)
        reg = self.rgb[y0:y1, x0:x1]
        self.rgb[y0:y1, x0:x1] = reg * (1 - mk[..., None]) + col[None, None] * mk[..., None]
        self.a[y0:y1, x0:x1] = np.maximum(self.a[y0:y1, x0:x1], mk if clip is None else self.a[y0:y1, x0:x1])

    def stroke(self, pts_units, width_units, color, alpha=1.0, taper=(0.2, 1.0, 0.25), clip=None):
        self.stroke_px([(x * self.s, y * self.s) for x, y in pts_units], width_units * self.s, color, alpha, taper, clip)

    def line(self, pts_units, width_units=1.2, color=None, alpha=0.95, taper=(0.15, 1.0, 0.15), clip=None):
        self.stroke(pts_units, width_units, INK if color is None else color, alpha, taper, clip)

    def dot(self, x, y, r, color, alpha=1.0):
        m = self.mask(ellipse_pts(x, y, r, r, 24))
        col = hexc(color) if isinstance(color, str) else color
        self._comp(np.broadcast_to(col, self.rgb.shape), m * alpha)
        return m

    def flat(self, m, color, alpha=1.0):
        col = hexc(color) if isinstance(color, str) else np.asarray(color, np.float32)
        self._comp(np.broadcast_to(col, self.rgb.shape).astype(np.float32), m * alpha)

    def ink_edge(self, m, width_units, color=None, seed=0, breaks=0.35, region=None):
        color = INK if color is None else color
        if region is None:
            ys, xs = np.nonzero(m > 0.003)
            if len(xs) == 0:
                return
            p = int(6 * self.s)
            region = (slice(max(0, ys.min() - p), min(self.H, ys.max() + p + 1)),
                      slice(max(0, xs.min() - p), min(self.W, xs.max() + p + 1)))
        full_m = m
        m = m[region]
        mb = blur(m, 0.8 * self.s)
        gy, gx = np.gradient(mb)
        g = np.sqrt(gx * gx + gy * gy) + 1e-6
        dist = np.abs(mb - 0.5) / g
        # outward normal = -grad; shadow side faces away from the key light
        ox, oy = -gx / g, -gy / g
        facing = ox * self.key[0] + oy * self.key[1]
        nz = value_noise(m.shape[0], m.shape[1], 6.0 * self.s, seed + 21, 2)
        w = width_units * self.s * (0.75 + 0.9 * np.clip(-facing, 0, 1) + (nz - 0.5) * 0.6)
        a = np.clip(1.0 - (dist - w * 0.5), 0, 1)
        a *= (g > 0.002)
        lit_break = (facing > 0.4) & (nz > 1 - breaks * 0.5)
        a = np.where(lit_break, a * 0.25, a)[..., None]
        self.rgb[region] = self.rgb[region] * (1 - a) + color * a
        self.a[region] = self.a[region] + a[..., 0] * (1 - self.a[region])

    # -- finishing
    def finish(self, grain=0.06, paper=0.08):
        g = (self.grain - 0.5) * grain + (self.paper - 0.5) * paper
        self.rgb = np.clip(self.rgb * (1 + g[..., None]), 0, 1)

    def glow(self, sigma_units=6.0, strength=1.0):
        e = self.emit
        g1 = blur(e, sigma_units * self.s * 0.4)
        g2 = blur(e, sigma_units * self.s * 1.6)
        add = (g1 * 0.6 + g2 * 0.9) * strength
        self.rgb = np.clip(self.rgb + add * (1 - self.rgb), 0, 1)
        self.a = np.clip(np.maximum(self.a, np.clip(add.max(-1) * 1.5, 0, 1) * 0.0 + self.a), 0, 1)

    def image(self) -> Image.Image:
        rgba = np.dstack([self.rgb, self.a])
        return Image.fromarray((np.clip(rgba, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")

    def normal_image(self) -> Image.Image:
        n = self.nrm * 0.5 + 0.5
        n[..., 1] = 1 - n[..., 1]  # Godot expects +Y up in normal maps
        return Image.fromarray((np.dstack([n, self.a]) * 255 + 0.5).astype(np.uint8), "RGBA")

    def emission_image(self) -> Image.Image:
        return Image.fromarray((np.clip(self.emit, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")


def paste(dst: Image.Image, src: Image.Image, x: int, y: int):
    dst.alpha_composite(src, (int(x), int(y)))


def font(size, bold=False):
    for name in (("georgiab.ttf" if bold else "georgia.ttf"), "seguisb.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype("C:/Windows/Fonts/" + name, size)
        except OSError:
            continue
    return ImageFont.load_default()
