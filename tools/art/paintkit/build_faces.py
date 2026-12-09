"""Check-in F sheets: forager face directions A/B/C x 8 expressions (D-028).

Outputs (docs/vx1/r/faces/):
  head_sheet_A.png / _B / _C   8 expressions each, enlarged (hood ~300 px)
  gameplay_sheet.png           all 24 at 1x full body, plus greyscale and squint (50% + blur)
  gameplay_x2.png              all 24 at x2 nearest neighbour
  confusable_pairs.png         startled/worried, skeptical/determined, amused/pleased per direction, 1x and x3
  quiz.png / quiz_x2.png       24 faces shuffled and unlabelled at 1x and x2 -- answer key in quiz_answers.md
  difference_table.md          regions changed versus neutral, per expression
Run:  python tools/art/paintkit/build_faces.py            (about 3 minutes)
"""
from __future__ import annotations

import os
import random
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

sys.path.insert(0, os.path.dirname(__file__))
import designs2 as D2  # noqa: E402
import face  # noqa: E402
from build_sheet import backdrop, ground_shadow, label  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(ROOT, "docs", "vx1", "r", "faces")
os.makedirs(OUT, exist_ok=True)
GAME_SCALE = 130 / 242.0
DIRS = "ABC"
EXS = face.EXPRESSIONS
HEAD_SCALE = 3.0


def warm_floor(w, h, seed=5):
    """Forest-floor stand-in: dark mossy backdrop with a warm lantern pool."""
    g = np.asarray(backdrop(w, h, seed=seed)).astype(np.float32)
    g[..., :3] *= np.array([0.72, 0.9, 0.82])
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    k = np.exp(-(((xx - w * 0.55) / (w * 0.42)) ** 2 + ((yy - h * 0.82) / (h * 0.28)) ** 2))[..., None]
    g[..., :3] = g[..., :3] * (1 + k * 1.1) + np.array([60, 32, 8]) * k
    return Image.fromarray(np.clip(g, 0, 255).astype(np.uint8), "RGBA")


def render_all():
    heads, bodies = {}, {}
    for d in DIRS:
        for ex in EXS:
            t = time.time()
            c = face.head_canvas(d, ex, HEAD_SCALE)
            x0, y0, x1, y1 = [int(v * c.s) for v in face.HEAD_BOX]
            heads[d, ex] = c.image().crop((x0, y0, x1, y1))
            b = face.forager(d, ex, GAME_SCALE * 2)
            im = b.image()
            bodies[d, ex] = (im.resize((im.width // 2, im.height // 2), Image.LANCZOS), b.s / 2)
            print(d, ex, round(time.time() - t, 1), flush=True)
    return heads, bodies


def head_sheets(heads):
    for d in DIRS:
        tw, th = heads[d, EXS[0]].size
        pad, top = 18, 70
        W, H = tw * 4 + pad * 5, (th + 44) * 2 + top + pad * 2
        s = backdrop(W, H, seed=11)
        label(s, (pad, 16), f"Direction {d} · {face.DIRS[d]['name']}  —  8 expressions (enlarged; not final)", 30, bold=True)
        for i, ex in enumerate(EXS):
            x = pad + (i % 4) * (tw + pad)
            y = top + (i // 4) * (th + 44)
            s.alpha_composite(heads[d, ex], (x, y))
            label(s, (x + 8, y + th + 6), ex, 24, bold=True)
        s.convert("RGB").save(os.path.join(OUT, f"head_sheet_{d}.png"))


def _cell_paste(sheet, body, x, yfoot):
    im, s = body
    ground_shadow(sheet, x, yfoot, 22, 5, alpha=120)
    sheet.alpha_composite(im, (int(x - D2.FORAGER_FOOT[0] * s), int(yfoot - D2.FORAGER_FOOT[1] * s)))


def gameplay(bodies):
    cw, ch, lw, top = 150, 170, 60, 56
    W = lw + cw * 8
    block_h = ch * 3 + 34
    strip = warm_floor(W, ch * 3 + 34)
    for r, d in enumerate(DIRS):
        for i, ex in enumerate(EXS):
            _cell_paste(strip, bodies[d, ex], lw + cw * i + cw // 2, 34 + ch * r + ch - 14)
    for i, ex in enumerate(EXS):
        label(strip, (lw + cw * i + 10, 6), ex, 18, bold=True)
    for r, d in enumerate(DIRS):
        label(strip, (16, 34 + ch * r + ch // 2 - 16), d, 30, bold=True)
    grey = ImageOps.grayscale(strip.convert("RGB")).convert("RGBA")
    sq = strip.resize((W // 2, block_h // 2), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.1))
    out = Image.new("RGBA", (W, top + block_h * 2 + 60 + block_h // 2 + 20), (16, 18, 24, 255))
    label(out, (12, 12), "Gameplay scale 1x (character ~130 px)  ·  colour, greyscale, squint (50% + blur)", 24, bold=True)
    out.alpha_composite(strip, (0, top))
    out.alpha_composite(grey, (0, top + block_h + 30))
    label(out, (12, top + block_h * 2 + 34), "squint test: 50% size + blur", 20, bold=True)
    out.alpha_composite(sq, (0, top + block_h * 2 + 60))
    out.convert("RGB").save(os.path.join(OUT, "gameplay_sheet.png"))
    big = strip.resize((W * 2, block_h * 2), Image.NEAREST)
    big.convert("RGB").save(os.path.join(OUT, "gameplay_x2.png"))
    return strip


def confusable(bodies, heads):
    pairs = [("startled", "worried"), ("skeptical", "determined"), ("amused", "pleased")]
    cw, ch = 150, 170
    hw = 150
    hh = int(heads["A", "neutral"].height * hw / heads["A", "neutral"].width)
    W = 60 + (cw * 2 + 40) * 3
    H = 60 + (ch + hh + 40) * 3
    out = Image.new("RGBA", (W, H), (16, 18, 24, 255))
    label(out, (12, 12), "Confusable pairs · 1x full body (top) and x3-size head (below)", 24, bold=True)
    for r, d in enumerate(DIRS):
        y0 = 60 + r * (ch + hh + 40)
        label(out, (14, y0 + ch // 2), d, 30, bold=True)
        for p, (a, b) in enumerate(pairs):
            x0 = 60 + p * (cw * 2 + 40)
            fl = warm_floor(cw * 2, ch, seed=r * 3 + p)
            for k, ex in enumerate((a, b)):
                _cell_paste(fl, bodies[d, ex], cw * k + cw // 2, ch - 14)
                label(fl, (cw * k + 8, 4), ex, 16, bold=True)
            out.alpha_composite(fl, (x0, y0))
            for k, ex in enumerate((a, b)):
                out.alpha_composite(heads[d, ex].resize((hw, hh), Image.LANCZOS), (x0 + k * cw, y0 + ch + 4))
    out.convert("RGB").save(os.path.join(OUT, "confusable_pairs.png"))


def quiz(bodies):
    items = [(d, ex) for d in DIRS for ex in EXS]
    random.Random(2026).shuffle(items)
    cw, ch = 150, 170
    W, rows = cw * 8, 3
    strip = warm_floor(W, ch * rows)
    for n, (d, ex) in enumerate(items):
        x, y = cw * (n % 8) + cw // 2, ch * (n // 8) + ch - 14
        _cell_paste(strip, bodies[d, ex], x, y)
        label(strip, (x - cw // 2 + 8, y - ch + 18), str(n + 1), 20, bold=True)
    out = Image.new("RGBA", (W, 50 + ch * rows), (16, 18, 24, 255))
    label(out, (12, 12), "Blind quiz: name each face (neutral, curious, startled, skeptical, worried, determined, amused, pleased)", 20, bold=True)
    out.alpha_composite(strip, (0, 50))
    out.convert("RGB").save(os.path.join(OUT, "quiz.png"))
    strip.resize((W * 2, ch * rows * 2), Image.NEAREST).convert("RGB").save(os.path.join(OUT, "quiz_x2.png"))
    with open(os.path.join(OUT, "quiz_answers.md"), "w", encoding="utf-8") as f:
        f.write("# Blind quiz answer key (Check-in F)\n\nDon't read this before trying `quiz.png`.\n\n| # | Direction | Expression |\n|---|---|---|\n")
        for n, (d, ex) in enumerate(items):
            f.write(f"| {n + 1} | {d} | {ex} |\n")


def difference_table():
    regions = {
        "brows": lambda e: (e["browL"], e["browR"]),
        "lids / gaze": lambda e: (e["lid"], e["low"], e.get("gaze"), e.get("pupil", 1), e.get("closed", False)),
        "mouth": lambda e: e["mouth"],
        "cheeks / jaw": lambda e: (e.get("cheek", 0), e.get("jaw", 0), e.get("dimple", 0)),
        "head / hood": lambda e: (e.get("tilt", 0), e.get("hdx", 0), e.get("hdy", 0), e.get("turn", 0), e.get("chin", 0),
                                  e.get("tip", 0), e.get("sway", 0), e.get("hair", 0)),
    }
    n0 = face.EX["neutral"]
    lines = ["| Expression | " + " | ".join(regions) + " | Regions changed | Pass (>=3) |", "|---" * (len(regions) + 3) + "|"]
    for ex in EXS[1:]:
        e = face.EX[ex]
        ch = [regions[r](e) != regions[r](n0) for r in regions]
        lines.append(f"| {ex} | " + " | ".join("x" if c else "" for c in ch) + f" | {sum(ch)} | {'yes' if sum(ch) >= 3 else 'NO'} |")
    txt = "\n".join(lines) + "\n"
    with open(os.path.join(OUT, "difference_table.md"), "w", encoding="utf-8") as f:
        f.write("# Difference table: regions changed versus neutral (generated from face.EX)\n\n" + txt)
    return txt


if __name__ == "__main__":
    t0 = time.time()
    heads, bodies = render_all()
    head_sheets(heads)
    gameplay(bodies)
    confusable(bodies, heads)
    quiz(bodies)
    print(difference_table())
    print("done", round(time.time() - t0, 1))
