"""FS-5: small item art for the game UI, painted with Paintkit.
usage: python tools/art/paintkit/export_items.py
Writes game/assets/ui/icon_glowcap.png (HUD basket icon, 48 px, painted at 4x and reduced)."""
from __future__ import annotations

import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
import designs2 as D  # noqa: E402
from paintkit2 import Canvas  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(ROOT, "game", "assets", "ui")


def icon_glowcap(px=48):
    k = 4
    c = Canvas(24, 24, px * k / 24.0, seed=7)
    D.held_cap(c, 11.0, 19.0, 9.0, seed=5)
    c.finish(grain=0.03, paper=0.0)
    a = np.clip(c.a, 0, 1)
    rgb = np.clip(c.rgb + c.emit * 0.6, 0, 1)
    img = Image.fromarray(np.dstack([(rgb * 255).astype(np.uint8), (a * 255).astype(np.uint8)]), "RGBA")
    return img.resize((px, px), Image.LANCZOS)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    icon_glowcap().save(os.path.join(OUT, "icon_glowcap.png"))
    print("icon ->", OUT)
