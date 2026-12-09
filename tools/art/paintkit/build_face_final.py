"""Final forager face A sheet (D-031): full-body front at 2x, the 8 expressions, blink sequence, back of head.
Output: docs/vx1/r/faces/face_A_final.png
Run:  python tools/art/paintkit/build_face_final.py   (about 2 minutes)
"""
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
import designs2 as D2  # noqa: E402
import face  # noqa: E402
from build_faces import GAME_SCALE, _cell_paste, warm_floor  # noqa: E402
from build_sheet import backdrop, ground_shadow, label  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(ROOT, "docs", "vx1", "r", "faces")


def crop(c, box):
    return c.image().crop(tuple(int(v * c.s) for v in box))


def main():
    W, H = 2400, 1420
    s = backdrop(W, H, seed=21)
    label(s, (24, 16), "Forager face A · final basis (D-031)  —  B body, open to later changes", 34, bold=True)
    # full body front, 2x
    body = face.forager("A", "neutral", 2.6)
    im = body.image()
    ground_shadow(s, 300, 1330, 120, 22, alpha=140)
    s.alpha_composite(im, (int(300 - D2.FORAGER_FOOT[0] * body.s), int(1330 - D2.FORAGER_FOOT[1] * body.s)))
    label(s, (40, 1370), "front, neutral", 24, bold=True)
    # expressions, head size
    hs = 1.7
    x0, y0 = 620, 80
    for i, ex in enumerate(face.EXPRESSIONS):
        h = crop(face.head_canvas("A", ex, hs), face.HEAD_BOX)
        x, y = x0 + (i % 4) * (h.width + 16), y0 + (i // 4) * (h.height + 40)
        s.alpha_composite(h, (x, y))
        label(s, (x + 6, y + h.height + 2), ex, 22, bold=True)
    # blink sequence on neutral + blink layered on two other expressions
    yb = y0 + 2 * (h.height + 40) + 30
    label(s, (x0, yb - 6), "blink (any expression):  open → half → closed → half → open", 24, bold=True)
    seq = [("neutral", 0), ("neutral", 0.5), ("neutral", 1), ("determined", 1), ("amused", 0.5)]
    names = ["open", "half", "closed", "determined + closed", "amused + half"]
    hb = 1.25
    for i, ((ex, b), nm) in enumerate(zip(seq, names)):
        h = crop(face.head_canvas("A", ex, hb, blink=b), face.HEAD_BOX)
        x = x0 + i * (h.width + 12)
        s.alpha_composite(h, (x, yb + 30))
        label(s, (x + 4, yb + 34 + h.height), nm, 20)
    # back of head
    bk = crop(face.head_back_canvas(hb), face.HEAD_BOX_BACK)
    xk = x0 + 5 * (h.width + 12)
    s.alpha_composite(bk, (xk, yb + 30))
    label(s, (xk + 4, yb + 34 + bk.height), "back of head", 20, bold=True)
    # 1x gameplay strip incl. blink
    strip = warm_floor(150 * 6, 170)
    for i, (ex, b) in enumerate([("neutral", 0), ("neutral", 1), ("curious", 0), ("startled", 0), ("determined", 0), ("pleased", 0)]):
        bb = face.forager("A", ex, GAME_SCALE * 2, blink=b)
        im = bb.image()
        _cell_paste(strip, (im.resize((im.width // 2, im.height // 2), Image.LANCZOS), bb.s / 2), 75 + i * 150, 156)
        label(strip, (8 + i * 150, 4), ex + (" (blink)" if b else ""), 16, bold=True)
    ys = yb + 30 + h.height + 110
    label(s, (x0, ys - 34), "1x gameplay", 24, bold=True)
    s.alpha_composite(strip, (x0, ys))
    s.convert("RGB").save(os.path.join(OUT, "face_A_final.png"))


if __name__ == "__main__":
    main()
