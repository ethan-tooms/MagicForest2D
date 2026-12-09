"""Paintkit v2: stroke-based painting on top of Paintkit v1.

The v1 `paint` computed a shaded colour field and filtered it. v2 *paints* that
field with real brush strokes (coarse-to-fine, error-driven, after Hertzmann's
painterly rendering): each stroke follows the form, carries a bristle texture,
runs dry at its end, and is tinted warmer in light / cooler in shadow.
Brush sizes are in design units so the pattern is identical at any scale;
they are tuned to read at 1x gameplay scale (player = 130 px).

Materials set stroke size/length, surface texture, gloss and subsurface glow.
Ink is "lost and found": thin, broken, tinted with the local shadow colour on
inner edges; a separate heavier silhouette pass separates the figure from the world.
"""
from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image, ImageDraw

from paintkit import (INK, Canvas as CanvasV1, blur, catmull, ellipse_pts, hexc, kuwahara, lic, mix,
                      scallop_pts, smoothstep, tube_pts, value_noise)

__all__ = ["Canvas", "MATERIALS", "rough", "hexc", "ellipse_pts", "tube_pts", "catmull", "scallop_pts", "INK",
           "blur", "value_noise", "mix", "smoothstep"]

# --------------------------------------------------------------------------- materials
# brush: (coarse, fine) width in design units; length: (coarse, fine) stroke length in units
MATERIALS = {
    "cloth":   dict(brush=(7.0, 3.6), length=(12, 7), jitter=0.05, temp=0.05, tex="weave", tex_amt=0.10, bristle=0.55),
    "wool":    dict(brush=(5.0, 2.8), length=(6, 4), jitter=0.06, temp=0.05, tex="knit", tex_amt=0.20, bristle=0.45),
    "leather": dict(brush=(5.5, 2.8), length=(9, 5), jitter=0.04, temp=0.04, gloss=0.35, tex="crackle", tex_amt=0.14, bristle=0.35),
    "wood":    dict(brush=(5.0, 2.4), length=(16, 9), jitter=0.05, temp=0.05, gloss=0.1, tex="grain", tex_amt=0.22, bristle=0.75),
    "bark":    dict(brush=(8.0, 3.4), length=(18, 9), jitter=0.07, temp=0.06, tex="ridges", tex_amt=0.38, bristle=0.85),
    "skin":    dict(brush=(5.5, 2.4), length=(8, 4), jitter=0.03, temp=0.07, sss="#e85a44", sss_amt=0.32, bristle=0.25),
    "hide":    dict(brush=(6.5, 3.0), length=(9, 5), jitter=0.07, temp=0.06, tex="mottle", tex_amt=0.16, sss="#c4504a", sss_amt=0.14, bristle=0.5),
    "flesh":   dict(brush=(5.5, 2.6), length=(9, 5), jitter=0.04, temp=0.05, gloss=0.8, sss="#ff9a6a", sss_amt=0.22, tex="speckle", tex_amt=0.10, bristle=0.3),
    "moss":    dict(brush=(3.4, 2.0), length=(3.5, 2.2), jitter=0.11, temp=0.08, tex="stipple", tex_amt=0.28, bristle=0.4, flow="random"),
    "stone":   dict(brush=(8.0, 3.4), length=(7, 4), jitter=0.06, temp=0.05, tex="mottle", tex_amt=0.22, bristle=0.5),
    "metal":   dict(brush=(4.5, 2.2), length=(9, 5), jitter=0.03, temp=0.03, gloss=1.0, bristle=0.3),
    "leaf":    dict(brush=(4.5, 2.2), length=(9, 5), jitter=0.07, temp=0.05, gloss=0.25, bristle=0.5),
    "hair":    dict(brush=(3.6, 1.8), length=(14, 9), jitter=0.05, temp=0.05, gloss=0.3, bristle=0.9),
    "straw":   dict(brush=(3.6, 2.0), length=(12, 7), jitter=0.07, temp=0.06, tex="grain", tex_amt=0.25, bristle=0.8),
    "glass":   dict(brush=(4.0, 2.0), length=(6, 4), jitter=0.02, temp=0.02, bristle=0.15),
    "foliage": dict(brush=(7.0, 3.4), length=(6, 4), jitter=0.10, temp=0.07, tex="mottle", tex_amt=0.15, bristle=0.5, flow="random"),
}


def rough(pts, amp, seed=0, freq=5.0, dents=2):
    """Break up a smooth outline: low-frequency wobble along the normals plus a few dents."""
    rnd = random.Random(seed)
    n = len(pts)
    ph = [rnd.random() * math.tau for _ in range(3)]
    dent_at = [(rnd.random(), 0.02 + rnd.random() * 0.04, (rnd.random() * 2 - 1)) for _ in range(dents)]
    out = []
    for i in range(n):
        a, b = pts[(i - 1) % n], pts[(i + 1) % n]
        dx, dy = b[0] - a[0], b[1] - a[1]
        l = math.hypot(dx, dy) or 1.0
        nx, ny = dy / l, -dx / l
        t = i / n
        k = (math.sin(t * math.tau * freq + ph[0]) * 0.5 + math.sin(t * math.tau * freq * 2.3 + ph[1]) * 0.3
             + math.sin(t * math.tau * freq * 4.1 + ph[2]) * 0.2)
        for (pos, width, sgn) in dent_at:
            d = min(abs(t - pos), 1 - abs(t - pos))
            if d < width:
                k += sgn * 1.6 * (1 - d / width)
        out.append((pts[i][0] + nx * amp * k, pts[i][1] + ny * amp * k))
    return out


_BR = None


def _bristles():
    global _BR
    if _BR is None:
        r = np.random.default_rng(5).random(96).astype(np.float32)
        r = np.clip(r * 1.5 - 0.25, 0, 1)
        r = (r + np.roll(r, 1) * 0.5) / 1.5
        _BR = r
    return _BR


class Canvas(CanvasV1):
    """v1 canvas + stroke painting."""

    # ----------------------------------------------------------- surface textures
    def _texture(self, kind, H, W, seed, fx, fy):
        s = self.s
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        if kind == "weave":
            p = 2.2 * s
            return np.sin(xx / p * math.tau) * np.sin(yy / p * math.tau) * 0.5 + (value_noise(H, W, 6 * s, seed, 2) - 0.5)
        if kind == "knit":
            p = 3.2 * s
            fr = (xx / p) % 1.0
            v = np.sin((yy / p + np.abs(fr - 0.5)) * math.tau)
            return v * 0.6 + (value_noise(H, W, 5 * s, seed, 2) - 0.5) * 0.6
        if kind == "grain":
            n = np.random.default_rng(seed).random((H, W)).astype(np.float32)
            g = lic(blur(n, 0.5 * s), fx, fy, max(4, int(8 * s)))
            return (g - g.mean()) / (g.std() + 1e-6) * 0.5
        if kind == "ridges":
            n = value_noise(H, W, 2.2 * s, seed, 2)
            g = lic(n, fx, fy, max(4, int(9 * s)))
            g = (g - g.mean()) / (g.std() + 1e-6)
            return -np.abs(g) * 0.9 + 0.4
        if kind == "crackle":
            n = value_noise(H, W, 4 * s, seed, 2)
            return -smoothstep(0.0, 0.05, -np.abs(n - 0.5) + 0.04) * 1.0 + (value_noise(H, W, 8 * s, seed + 1, 2) - 0.5) * 0.4
        if kind == "speckle":
            r = np.random.default_rng(seed).random((H, W))
            return -(blur((r > 0.985).astype(np.float32), 0.5 * s) * 3.0) + (value_noise(H, W, 6 * s, seed, 2) - 0.5) * 0.5
        if kind == "stipple":
            r = np.random.default_rng(seed).random((H, W))
            d = blur((r > 0.97).astype(np.float32), 0.6 * s) * 2.5
            return d - 0.3 + (value_noise(H, W, 5 * s, seed, 3) - 0.5)
        if kind == "mottle":
            return (value_noise(H, W, 7 * s, seed, 4) - 0.5) * 1.6
        return np.zeros((H, W), np.float32)

    # ----------------------------------------------------------- strokes into a local buffer
    def _stamp(self, buf, pts, width, color, alpha, clip, bristle, rnd):
        H, W = clip.shape
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        pad = width + 2
        x0, y0 = int(max(0, min(xs) - pad)), int(max(0, min(ys) - pad))
        x1, y1 = int(min(W, max(xs) + pad + 1)), int(min(H, max(ys) + pad + 1))
        if x1 - x0 < 2 or y1 - y0 < 2:
            return
        c = catmull(pts, closed=False, samples=3) if len(pts) > 2 else pts
        n = len(c)
        taper = np.interp(np.linspace(0, 1, n), [0, 0.18, 0.7, 1.0], [0.3, 1.0, 0.95, 0.35]) * width
        left, right = [], []
        for i in range(n):
            a = c[max(i - 1, 0)]
            b = c[min(i + 1, n - 1)]
            dx, dy = b[0] - a[0], b[1] - a[1]
            l = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / l, dx / l
            left.append((c[i][0] + nx * taper[i] / 2 - x0, c[i][1] + ny * taper[i] / 2 - y0))
            right.append((c[i][0] - nx * taper[i] / 2 - x0, c[i][1] - ny * taper[i] / 2 - y0))
        bw, bh = x1 - x0, y1 - y0
        ss = 2
        im = Image.new("L", (bw * ss, bh * ss), 0)
        ImageDraw.Draw(im).polygon([(x * ss, y * ss) for x, y in left + right[::-1]], fill=255)
        mk = np.asarray(im.resize((bw, bh), Image.BOX), np.float32) / 255.0
        # bristle streaks along the stroke + paint running dry towards the end
        dx, dy = pts[-1][0] - pts[0][0], pts[-1][1] - pts[0][1]
        L = math.hypot(dx, dy) or 1.0
        dx, dy = dx / L, dy / L
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        across = (xx - pts[0][0]) * (-dy) + (yy - pts[0][1]) * dx
        along = ((xx - pts[0][0]) * dx + (yy - pts[0][1]) * dy) / L
        br = _bristles()
        idx = ((across / max(width, 1.0)) * 22 + rnd.random() * 96).astype(np.int32) % 96
        mk *= (1 - bristle) + bristle * br[idx]
        mk *= 1 - 0.55 * np.clip(along, 0, 1) ** 2
        mk *= clip[y0:y1, x0:x1] * alpha
        m3 = mk[..., None]
        buf[y0:y1, x0:x1] = buf[y0:y1, x0:x1] * (1 - m3) + color * m3

    def _trace(self, x, y, fx, fy, length, steps, rnd):
        H, W = fx.shape
        sgn = 1 if rnd.random() < 0.5 else -1
        pts = [(x, y)]
        for _ in range(steps):
            ix, iy = int(min(max(x, 0), W - 1)), int(min(max(y, 0), H - 1))
            x += sgn * fx[iy, ix] * length / steps
            y += sgn * fy[iy, ix] * length / steps
            pts.append((x, y))
        return pts

    def _stroke_pass(self, buf, target, clip, lit, fx, fy, seeds, width, length, mat, rnd, alpha=0.92):
        jit = mat.get("jitter", 0.05)
        temp = mat.get("temp", 0.05)
        bristle = mat.get("bristle", 0.5)
        H, W = clip.shape
        for (x, y) in seeds:
            ix, iy = int(x), int(y)
            col = target[iy, ix].copy()
            v = (rnd.random() - 0.5) * 2 * jit
            col = col * (1 + v)
            t = (lit[iy, ix] - 0.5) * 2 * temp * (0.5 + rnd.random())
            col = np.clip(col + np.array([t, t * 0.25, -t], np.float32), 0, 1)
            w = width * (0.8 + rnd.random() * 0.4)
            pts = self._trace(x, y, fx, fy, length * (0.7 + rnd.random() * 0.6), 4, rnd)
            self._stamp(buf, pts, w, col, alpha, clip, bristle, rnd)

    # ----------------------------------------------------------- main call
    def paint2(self, m, mat="cloth", *, base, shadow=None, light=None, rim=None, thickness=10.0, depth=1.0,
               flow=None, flow_angle=0.0, bands=(0.12, 0.58), breakup=0.32, bounce=None, emit=None,
               emit_mask=None, cast=1.0, ink=1.0, ink_w=0.9, seed=None, height=None, gloss=None, rim_amt=0.7,
               accents=0.5, detail=1.0, tex_amt=None, sss=None, sss_amt=None, coarse=None, fine=None):
        M = MATERIALS[mat]
        seed = self.seed if seed is None else seed
        rnd = random.Random(seed)
        cv = lambda c, d=None: hexc(c) if isinstance(c, str) else (np.asarray(c, np.float32) if c is not None else d)
        base = cv(base)
        shadow = cv(shadow, base * np.array([0.40, 0.38, 0.56], np.float32))
        light = cv(light, np.clip(base * 1.25 + np.array([0.08, 0.06, 0.0], np.float32), 0, 1))
        rim = None if rim is False else cv(rim, hexc("#8fd8f0"))
        bounce = cv(bounce)
        gloss = M.get("gloss", 0.0) if gloss is None else gloss
        sss = cv(sss) if sss is not None else (hexc(M["sss"]) if "sss" in M else None)
        sss_amt = M.get("sss_amt", 0.0) if sss_amt is None else sss_amt
        flow = flow or M.get("flow", "contour")
        tex_amt = M.get("tex_amt", 0.0) if tex_amt is None else tex_amt

        ys, xs = np.nonzero(m > 0.003)
        if len(xs) == 0:
            return None
        pad = int((thickness + 14) * self.s)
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
        nz = value_noise(H, W, 10.0 * self.s, seed + 3, octaves=3)
        v = dif + (nz - 0.5) * breakup
        t1 = smoothstep(bands[0] - 0.08, bands[0] + 0.08, v)
        t2 = smoothstep(bands[1] - 0.07, bands[1] + 0.07, v)
        col = mix(shadow[None, None], base[None, None], t1[..., None])
        col = mix(col, light[None, None], t2[..., None] * 0.9)
        # organic colour drift: big soft temperature swings
        drift = value_noise(H, W, 26.0 * self.s, seed + 5, octaves=3) - 0.5
        col = col * (1 + drift[..., None] * np.array([0.20, 0.08, -0.16], np.float32))
        if sss is not None and sss_amt > 0:  # warm saturated band at the terminator (subsurface)
            term = np.exp(-((v - bands[0] - 0.04) / 0.09) ** 2)
            col = mix(col, sss[None, None], (term * sss_amt)[..., None])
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
            sp = np.clip((n * hv).sum(-1), 0, 1) ** 36
            sp = smoothstep(0.3, 0.6, sp + (nz - 0.5) * 0.3)
            col = mix(col, np.array([1, 0.98, 0.92], np.float32)[None, None], (sp * gloss)[..., None])

        # flow
        gy, gx = np.gradient(blur(h, 2.0 * self.s))
        mag = np.sqrt(gx * gx + gy * gy) + 1e-6
        ang = math.radians(flow_angle)
        dfx, dfy = math.cos(ang), math.sin(ang)
        if flow in ("contour", "radial"):
            w = np.clip(mag * 40.0 / self.s, 0, 1)
            ux, uy = ((-gy / mag), (gx / mag)) if flow == "contour" else ((gx / mag), (gy / mag))
            fx, fy = ux * w + dfx * (1 - w), uy * w + dfy * (1 - w)
        elif flow == "random":
            a = value_noise(H, W, 6 * self.s, seed + 77, 2) * math.tau * 2
            fx, fy = np.cos(a), np.sin(a)
        else:
            fx, fy = np.full_like(h, dfx), np.full_like(h, dfy)
        ln = np.sqrt(fx * fx + fy * fy) + 1e-6
        fx, fy = (fx / ln).astype(np.float32), (fy / ln).astype(np.float32)

        if tex_amt > 0 and M.get("tex"):
            tx = self._texture(M["tex"], H, W, seed + 9, fx, fy)
            col = col * (1 + tx[..., None] * tex_amt)
        target = np.clip(col, 0, 1).astype(np.float32)

        # underpainting (toned, flattened) then coarse and fine strokes
        buf = kuwahara(target, max(1, int(1.5 * self.s)))
        clip = np.clip(mm * 1.0, 0, 1)
        wc = (coarse or M["brush"][0]) * self.s
        wf = (fine or M["brush"][1]) * self.s
        lc, lf = M["length"][0] * self.s, M["length"][1] * self.s
        inside = mm > 0.4
        sp = max(2.0, wc * 0.7)
        seeds = []
        for yy in np.arange(sp / 2, H, sp):
            for xx in np.arange(sp / 2, W, sp):
                jx, jy = xx + (rnd.random() - 0.5) * sp, yy + (rnd.random() - 0.5) * sp
                if 0 <= jx < W and 0 <= jy < H and inside[int(jy), int(jx)]:
                    seeds.append((jx, jy))
        rnd.shuffle(seeds)
        self._stroke_pass(buf, target, clip, t2 * 0.6 + t1 * 0.4, fx, fy, seeds, wc, lc, M, rnd)
        if detail > 0:
            err = np.abs(target - buf).sum(-1)
            sp2 = max(1.5, wf * 0.8)
            seeds = []
            for yy in np.arange(sp2 / 2, H, sp2):
                for xx in np.arange(sp2 / 2, W, sp2):
                    jx, jy = xx + (rnd.random() - 0.5) * sp2, yy + (rnd.random() - 0.5) * sp2
                    if 0 <= jx < W and 0 <= jy < H and inside[int(jy), int(jx)]:
                        if err[int(jy), int(jx)] > 0.07 or rnd.random() < 0.22 * detail:
                            seeds.append((jx, jy))
            rnd.shuffle(seeds)
            self._stroke_pass(buf, target, clip, t2 * 0.6 + t1 * 0.4, fx, fy, seeds, wf, lf, M, rnd, alpha=0.85)
        if accents > 0:  # crisp broken highlights on the lit planes
            ys2, xs2 = np.nonzero((t2 > 0.65) & inside)
            k = int(len(xs2) / (40.0 * self.s * self.s) * accents)
            for i in rnd.sample(range(len(xs2)), min(k, len(xs2))):
                x, y = float(xs2[i]), float(ys2[i])
                c = np.clip(light * 1.1 + np.array([0.05, 0.03, -0.01], np.float32), 0, 1)
                pts = self._trace(x, y, fx, fy, lf * 0.8, 3, rnd)
                self._stamp(buf, pts, wf * 0.6, c, 0.7, clip, 0.4, rnd)

        a3 = mm[..., None]
        self.rgb[sl] = self.rgb[sl] * (1 - a3) + buf * a3
        self.a[sl] = self.a[sl] + mm * (1 - self.a[sl])
        self.nrm[sl] = mix(self.nrm[sl], n, a3)
        if emit is not None:
            e = cv(emit)
            em = mm if emit_mask is None else emit_mask[sl] * mm
            self.emit[sl] = np.maximum(self.emit[sl], em[..., None] * e[None, None])
        if ink > 0:  # lost-and-found inner line in the local dark colour
            ic = mix(shadow * 0.55, INK, 0.45)
            self.ink_edge(m, ink_w * ink, color=ic, seed=seed, region=sl, breaks=0.7)
        full = np.zeros((self.H, self.W), np.float32)
        full[sl] = h
        return full

    def silhouette(self, width=1.5, color=None, seed=3):
        """Heavier outer contour that separates the whole figure from the world."""
        self.ink_edge(np.clip(self.a, 0, 1), width, color=INK if color is None else hexc(color), seed=seed, breaks=0.3)

    def scumble(self, m, color, amount=0.25, width=3.0, length=5.0, density=1.0, seed=0):
        """Dry-brush a broken layer of another colour over what's there (inside m)."""
        rnd = random.Random(seed)
        ys, xs = np.nonzero(m > 0.5)
        if len(xs) == 0:
            return
        col = hexc(color) if isinstance(color, str) else np.asarray(color, np.float32)
        k = int(len(xs) / (width * width * self.s * self.s * 2.5) * density)
        a = value_noise(self.H, self.W, 6 * self.s, seed + 1, 2) * math.tau * 2
        fx, fy = np.cos(a).astype(np.float32), np.sin(a).astype(np.float32)
        for i in rnd.sample(range(len(xs)), min(k, len(xs))):
            x, y = float(xs[i]), float(ys[i])
            pts = self._trace(x, y, fx, fy, length * self.s, 3, rnd)
            self._stamp(self.rgb, pts, width * self.s * (0.7 + rnd.random() * 0.6),
                        np.clip(col * (0.9 + rnd.random() * 0.2), 0, 1), amount, m, 0.8, rnd)
