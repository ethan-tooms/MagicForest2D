"""Form painter (research round 5, DRAWING_TECHNIQUE_STUDY.md U1-U4, U6): paints from CONSTRUCTED VOLUMES, not inflated outlines.

  U1  Construction height: every part is a real primitive (ellipsoid mass, capsule along a path with varying radius) with its own
      depth (z0). Parts meet by height: whichever surface is in front owns the pixel, and the seams between them become
      creases (occlusion) instead of pasted outlines.
  U2  Light and shadow families: an explicit terminator per light (sharpness per light), a core-shadow band just past it, and
      reflected light that stays inside the shadow family. Fur/texture is strongest in the light family, quiet in shadow.
  U3  Edge hierarchy: no uniform ink. The silhouette is hard where it is lit and soft/lost where it is in shadow.
  U4  Occlusion: creases and contacts darken from the height field (where a neighbour stands higher).
  U6  Hue shift: shadows cool and desaturate, lights take the light's colour.

Units: callers work in 1x "design pixels"; everything is computed at `ss` x supersampling and downsampled for clean edges.
"""
from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image, ImageDraw

from paintkit import blur, catmull, hexc, mix, smoothstep, value_noise


def _n(v):
    v = np.asarray(v, np.float32)
    return v / np.linalg.norm(v)


class Light:
    def __init__(self, direction, color, k=1.0, sharp=0.12, rim=0.0, spec=0.0, pos=None, radius=None):
        self.pos, self.radius = (None if pos is None else np.asarray(pos, np.float32)), radius
        self.d = _n(direction)          # x right, y DOWN (image), z toward the viewer
        self.c = hexc(color) if isinstance(color, str) else np.asarray(color, np.float32)
        self.k, self.sharp, self.rim, self.spec = k, sharp, rim, spec


class Form:
    def __init__(self, W, H, ss=2, seed=1):
        self.W, self.H, self.ss = W, H, ss
        self.w, self.h = W * ss, H * ss
        self.z = np.full((self.h, self.w), -1e4, np.float32)
        self.part = np.full((self.h, self.w), -1, np.int32)
        self.flow = np.zeros((self.h, self.w), np.float32)      # fur/grain direction (radians) of the owning part
        self.mats = []
        self.emit = np.zeros((self.h, self.w, 3), np.float32)
        self.seed = seed
        self.breakup = 1.0
        self.painterly = 0.7
        self.normal_blur = 0.9   # larger = broader, simpler planes (fewer small shadow shapes)
        self.flat = 0.0          # 0 = smooth (rendered) light family, 1 = flat painted planes with one designed half-tone step
        yy, xx = np.mgrid[0:self.h, 0:self.w]
        self.X, self.Y = (xx + 0.5) / ss, (yy + 0.5) / ss           # design-pixel coordinates

    # ---------------------------------------------------------------- construction (U1)
    def _commit(self, sl, zp, inside, flow, mat, blend=0.0):
        idx = len(self.mats)
        self.mats.append(mat)
        zc = self.z[sl]
        own = inside & (zp > zc)
        if blend > 0:      # polynomial smooth-max where both surfaces exist: the join swells like muscle/fur, no seam
            both = inside & (zc > -1e3)
            hh = np.clip(blend - np.abs(zc - zp), 0, None) / blend
            sm = np.maximum(zc, zp) + hh * hh * blend * 0.25
            zc[both] = sm[both]
        zc[own] = np.maximum(zc[own], zp[own])
        self.part[sl][own] = idx
        if np.ndim(flow):
            self.flow[sl][own] = flow[own]
        else:
            self.flow[sl][own] = flow
        return idx

    def _box(self, x0, y0, x1, y1):
        s = self.ss
        a, b = max(0, int(y0 * s) - 2), min(self.h, int(y1 * s) + 2)
        c, d = max(0, int(x0 * s) - 2), min(self.w, int(x1 * s) + 2)
        return (slice(a, b), slice(c, d))

    def ellipsoid(self, cx, cy, rx, ry, *, rot=0.0, depth=None, z0=0.0, mat, flow=0.0, blend=0.0):
        r = max(rx, ry) + 2
        sl = self._box(cx - r, cy - r, cx + r, cy + r)
        X, Y = self.X[sl] - cx, self.Y[sl] - cy
        ca, sa = math.cos(rot), math.sin(rot)
        u, v = X * ca + Y * sa, -X * sa + Y * ca
        q = (u / rx) ** 2 + (v / ry) ** 2
        inside = q < 1.0
        depth = min(rx, ry) if depth is None else depth
        zp = z0 + depth * np.sqrt(np.clip(1 - q, 0, 1))
        return self._commit(sl, zp, inside, flow, mat, blend)

    def capsule(self, path, radii, *, z0=0.0, depth_k=1.0, mat, samples=6, flow_along=True, flow_off=0.0, blend=0.0):
        """A limb / neck / tail / root: radius varies along the path; cross-section is round (depth_k flattens it)."""
        pts = np.array(catmull(path, closed=False, samples=samples) if len(path) > 2 else path, np.float32)
        seg = np.diff(pts, axis=0)
        L = np.r_[0, np.cumsum(np.hypot(seg[:, 0], seg[:, 1]))]
        t = L / max(L[-1], 1e-6)
        rr = np.interp(t, np.linspace(0, 1, len(radii)), radii).astype(np.float32)
        R = float(rr.max()) + 2
        sl = self._box(pts[:, 0].min() - R, pts[:, 1].min() - R, pts[:, 0].max() + R, pts[:, 1].max() + R)
        X, Y = self.X[sl], self.Y[sl]
        best = np.full(X.shape, 1e9, np.float32)
        rad = np.zeros(X.shape, np.float32)
        ang = np.zeros(X.shape, np.float32)
        for i in range(len(seg)):
            p, dv = pts[i], seg[i]
            l2 = float(dv @ dv) + 1e-9
            u = np.clip(((X - p[0]) * dv[0] + (Y - p[1]) * dv[1]) / l2, 0, 1)
            dx, dy = X - (p[0] + u * dv[0]), Y - (p[1] + u * dv[1])
            dd = np.sqrt(dx * dx + dy * dy)
            r = rr[i] + (rr[i + 1] - rr[i]) * u
            score = dd - r                                    # signed distance to this segment's skin
            better = score < best
            best = np.where(better, score, best)
            rad = np.where(better, r, rad)
            ang = np.where(better, math.atan2(dv[1], dv[0]), ang)
        dist = best + rad
        inside = best < 0
        zp = z0 + depth_k * rad * np.sqrt(np.clip(1 - (dist / np.maximum(rad, 1e-3)) ** 2, 0, 1))
        return self._commit(sl, zp, inside, (ang + flow_off) if flow_along else flow_off, mat, blend)

    def bump(self, cx, cy, rx, ry, depth, rot=0.0, flow=None):
        """A muscle/bone mass that swells OUT OF the surface already there (shoulder blade, haunch, cheek): smooth falloff, no rim."""
        r = max(rx, ry) + 2
        sl = self._box(cx - r, cy - r, cx + r, cy + r)
        X, Y = self.X[sl] - cx, self.Y[sl] - cy
        ca, sa = math.cos(rot), math.sin(rot)
        u, v = X * ca + Y * sa, -X * sa + Y * ca
        q = (u / rx) ** 2 + (v / ry) ** 2
        own = (q < 1) & (self.part[sl] >= 0)
        self.z[sl][own] += depth * (1 - q[own]) ** 2
        if flow is not None:
            self.flow[sl][own] = flow

    def carve(self, cx, cy, rx, ry, depth, rot=0.0):
        """Press a hollow into existing surfaces (eye socket, nostril, ear bowl)."""
        r = max(rx, ry) + 2
        sl = self._box(cx - r, cy - r, cx + r, cy + r)
        X, Y = self.X[sl] - cx, self.Y[sl] - cy
        ca, sa = math.cos(rot), math.sin(rot)
        u, v = X * ca + Y * sa, -X * sa + Y * ca
        q = (u / rx) ** 2 + (v / ry) ** 2
        own = (q < 1) & (self.part[sl] >= 0)
        self.z[sl][own] -= depth * (1 - q[own]) ** 1.5

    def glow(self, cx, cy, r, color, k=1.0):
        sl = self._box(cx - r * 3, cy - r * 3, cx + r * 3, cy + r * 3)
        d2 = ((self.X[sl] - cx) ** 2 + (self.Y[sl] - cy) ** 2) / (r * r)
        self.emit[sl] += hexc(color)[None, None] * (np.exp(-d2) * k)[..., None]

    # ---------------------------------------------------------------- painting (U2, U3, U4, U6)
    def render(self, lights, *, bg, ambient="#1a1c30", amb_k=0.35, bounce="#2a2438", bounce_k=0.35, ao_k=0.7,
               fur_k=0.22, fur_len=9, edge_soft=1.0):
        s = self.ss
        alpha = (self.part >= 0).astype(np.float32)
        zmin = float(self.z[self.part >= 0].min()) if alpha.any() else 0.0
        zf = np.where(alpha > 0, self.z, zmin - 30).astype(np.float32)
        zs = blur(zf, self.normal_blur * s)
        gy, gx = np.gradient(zs)
        nx, ny, nz = -gx * s, -gy * s, np.ones_like(zs)                # gradients in design-pixel units
        ln = np.sqrt(nx * nx + ny * ny + nz * nz)
        N = np.stack([nx / ln, ny / ln, nz / ln], -1)

        base = np.zeros((self.h, self.w, 3), np.float32)
        tex = np.ones((self.h, self.w), np.float32)
        for i, m in enumerate(self.mats):
            own = self.part == i
            if not own.any():
                continue
            base[own] = hexc(m["base"])
            if "tex" in m:                                          # callable(X, Y) -> rgb, alpha (markings painted on the surface)
                rgb, a = m["tex"](self.X, self.Y)
                base[own] = mix(base[own], rgb[own], a[own][:, None])
        base = blur(base, 3.0 * s) * alpha[..., None] + base * (1 - alpha[..., None])   # soften colour seams between parts
        patches = value_noise(self.h, self.w, 38.0 * s, self.seed + 11, octaves=3) - 0.5
        base = base * (1 + patches[..., None] * np.array([0.30, 0.26, 0.20], np.float32) * self.breakup)

        key = lights[0]
        dk = (N * key.d).sum(-1)
        lit_key = smoothstep(-key.sharp, key.sharp, dk)
        # shadow family: cool, desaturated version of the base under ambient light (U6)
        lum = base.mean(-1, keepdims=True)
        sh_base = mix(base, lum, 0.35) * hexc(ambient)[None, None] / max(hexc(ambient).max(), 1e-3)
        col = sh_base * amb_k
        # core shadow: the darkest band just past the key terminator (U2)
        core = np.exp(-((dk + key.sharp * 1.8) / (key.sharp * 1.6 + 0.06)) ** 2) * (1 - lit_key)
        col = col * (1 - 0.55 * core[..., None])
        # reflected light from the ground into downward-facing shadow planes, capped below the light family
        refl = np.clip(N[..., 1], 0, 1) ** 1.5 * (1 - lit_key)
        col = col + hexc(bounce)[None, None] * base * (refl * bounce_k)[..., None]
        # light family, per light (warm/cool from the light colours)
        for L in lights:
            if L.pos is not None:      # point light: per-pixel direction and a soft distance falloff
                vx, vy, vz = L.pos[0] - self.X, L.pos[1] - self.Y, L.pos[2] - zf
                dl = np.sqrt(vx * vx + vy * vy + vz * vz) + 1e-3
                Ld = np.stack([vx / dl, vy / dl, vz / dl], -1)
                d = (N * Ld).sum(-1)
                fall = 1.0 / (1.0 + (dl / L.radius) ** 2)
                rdx, rdy = vx / dl, vy / dl
            else:
                d = (N * L.d).sum(-1)
                fall = 1.0
                rdx, rdy = L.d[0], L.d[1]
            grad = np.clip(d * 0.6 + 0.4, 0, 1)
            lit = smoothstep(-L.sharp, L.sharp, d) * mix(grad, 0.75 + 0.25 * smoothstep(0.55, 0.65, d), self.flat) * fall
            col = col + base * L.c[None, None] * (lit * L.k)[..., None]
            if L.rim > 0:                                             # rim: grazing planes facing the light (silhouette accent)
                rim = (1 - np.clip(N[..., 2], 0, 1)) ** 2.2 * np.clip(N[..., 0] * rdx + N[..., 1] * rdy, 0, 1) * fall
                col = col + L.c[None, None] * (smoothstep(0.15, 0.6, rim) * L.rim)[..., None]
            if L.spec > 0:
                hv = _n(L.d + np.array([0, 0, 1], np.float32))
                sp = np.clip((N * hv).sum(-1), 0, 1) ** 40
                col = col + L.c[None, None] * (sp * L.spec)[..., None]
        # occlusion: creases and contacts (U4)
        ao = np.clip((blur(zf, 5 * s) - zf) / 10.0, 0, 1) + np.clip((blur(zf, 14 * s) - zf) / 40.0, 0, 1) * 0.6
        col = col * (1 - np.clip(ao, 0, 1) * ao_k)[..., None]
        from paintkit import kuwahara
        col = mix(col, kuwahara(np.clip(col, 0, 1.5), max(1, int(3 * s))), (alpha * self.painterly)[..., None])
        # fur / grain: line-integral streaks along the flow, strongest in the light family (U2: detail lives in the light)
        if fur_k > 0:
            rng = np.random.default_rng(self.seed)
            fine = rng.random((self.h, self.w)).astype(np.float32)
            clump = np.asarray(Image.fromarray(rng.random((self.h // 4 + 1, self.w // 4 + 1)).astype(np.float32)).resize((self.w, self.h),
                               Image.BILINEAR), np.float32)
            noise = fine * 0.45 + clump * 0.55
            fx, fy = np.cos(self.flow), np.sin(self.flow)
            acc = noise.copy()
            yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
            steps = int(fur_len * s / 1.5)
            for sgn in (1, -1):
                px, py = xx.copy(), yy.copy()
                for _ in range(steps):
                    px = np.clip(px + sgn * fx * 1.5, 0, self.w - 1)
                    py = np.clip(py + sgn * fy * 1.5, 0, self.h - 1)
                    acc += noise[py.astype(np.int32), px.astype(np.int32)]
            acc /= (2 * steps + 1)
            streak = (acc - blur(acc, 3 * s)) * 6.0
            col = col * (1 + streak[..., None] * fur_k * (0.35 + 0.65 * lit_key)[..., None])
        col = col + self.emit
        # edge hierarchy (U3): hard silhouette where lit, soft/lost where in shadow
        a_hard = blur(alpha, 0.5 * s)
        a_soft = blur(alpha, 2.2 * s * edge_soft)
        litness = blur(lit_key * alpha, 2 * s)
        a = mix(a_soft, a_hard, np.clip(litness * 1.6, 0, 1))
        a = np.maximum(a, alpha * 0.0)
        bgc = np.asarray(bg, np.float32)
        out = mix(bgc, np.clip(col, 0, 1.5), a[..., None]) + self.emit * (1 - a[..., None])
        self.alpha_final, self.col = a, col
        return out

    def to_image(self, out):
        im = Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")
        return im.resize((self.W, self.H), Image.LANCZOS)


def night_ground(W, H, ss, top="#0c0e1c", bottom="#1a1a2c", horizon=0.55, pool=None, seed=3):
    """A plain painted ground for concept sheets: a dark back wall fading to a floor plane, an optional warm lantern pool."""
    w, h = W * ss, H * ss
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    t = np.clip((yy / h - horizon + 0.15) / 0.3, 0, 1)[..., None]
    out = mix(hexc(top)[None, None], hexc(bottom)[None, None], t)
    n = value_noise(h, w, 60.0 * ss, seed, octaves=4)
    out = out * (0.9 + 0.2 * n[..., None])
    if pool is not None:
        cx, cy, rx, ry, colr, k = pool
        d2 = ((xx / ss - cx) / rx) ** 2 + ((yy / ss - cy) / ry) ** 2
        out = out + hexc(colr)[None, None] * (np.exp(-d2 * 1.6) * k)[..., None]
    return out.astype(np.float32)


def contact_shadow(out, ss, cx, cy, rx, ry, k=0.75):
    h, w = out.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d2 = ((xx / ss - cx) / rx) ** 2 + ((yy / ss - cy) / ry) ** 2
    return out * (1 - np.exp(-d2 * 2.2) * k)[..., None]


def strokes(im, items):
    """Fine anti-aliased line work painted at the supersampled size: items = [(pts, width, rgba)]."""
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for pts, wdt, rgba in items:
        d.line([tuple(p) for p in pts], fill=rgba, width=max(1, int(wdt)), joint="curve")
    im.alpha_composite(lay)
    return im
