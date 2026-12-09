"""FS-3a map helpers for the forager's rendered frames: Canvas -> 1x colour / normal / emission / glow.

FS-3a exported the front walk two ways here (A rendered frames, B cut-out); D-034 chose A and FS-3b-2 moved the export
to export_forager_views.py (--walk, every view).  Method B and its exporter were retired in FS-3b-2 (git history).
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
import designs2 as D2  # noqa: E402
import forager_rig as R  # noqa: E402
import forager_walk as W  # noqa: E402
from paintkit import blur  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(ROOT, "game", "assets", "forest", "clearing_01", "anim")
SCALE = W.PX_PER_UNIT * 2          # painted at 2x, exported at 1x (same as export_forest)
K = 2
FOOT = D2.FORAGER_FOOT
GLOW_PAD = 120


def u8(a):
    return (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)


def down(arr, ww, hh):
    if arr.ndim == 2:
        return np.asarray(Image.fromarray(arr.astype(np.float32), "F").resize((ww, hh), Image.LANCZOS))
    return np.stack([down(arr[..., i], ww, hh) for i in range(arr.shape[2])], -1)


def maps(c):
    """Canvas -> 1x float maps (rgb, a, emission, normal)."""
    hh, ww = c.a.shape[0] // K, c.a.shape[1] // K
    rgb, a = down(c.rgb, ww, hh), np.clip(down(c.a, ww, hh), 0, 1)
    e, n = np.clip(down(c.emit, ww, hh), 0, 1), down(c.nrm, ww, hh)
    n = n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-4)
    return rgb, a, e * a[..., None], n


def nrm_img(n, a):
    nn = n * 0.5 + 0.5
    nn[..., 1] = 1 - nn[..., 1]       # Godot convention: +Y up
    return np.dstack([u8(nn), u8(a)])


def glow(e):
    ep = np.pad(e, ((GLOW_PAD, GLOW_PAD), (GLOW_PAD, GLOW_PAD), (0, 0)))
    g = blur(ep, 3) * 0.7 + blur(ep, 14) * 0.6 + blur(ep, 40) * 0.5
    gi = Image.fromarray(u8(g), "RGB")
    return gi.resize((max(1, gi.width // 2), max(1, gi.height // 2)), Image.LANCZOS)


def bbox(a, pad=2):
    ys, xs = np.nonzero(a > 1 / 255)
    return max(0, ys.min() - pad), ys.max() + pad + 1, max(0, xs.min() - pad), xs.max() + pad + 1


def u2px(p):
    """Design units -> 1x px relative to the foot point."""
    return [round((p[0] - FOOT[0]) * W.PX_PER_UNIT, 3), round((p[1] - FOOT[1]) * W.PX_PER_UNIT, 3)]


# The FS-3a exporters (method A front sheet, method B cut-out parts) are retired: D-034 chose A, and FS-3b-2 exports
# every view's walk with export_forager_views.py --walk.  This module keeps the shared map helpers it imports.
