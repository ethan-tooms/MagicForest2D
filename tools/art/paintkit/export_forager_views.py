"""FS-3b-1: export the forager's view design keys (standing stills) and the review sheets.

Godot:  game/assets/forest/clearing_01/anim/views/char_forager_<view>.png (+ _n, _e, _g) and views.json
        (foot point, glow pad, lantern glass offset from the foot in 1x px for every one of the 8 directions;
        W / SW / NW are E / SE / NE drawn with scale.x = -1, D-037).
Review: docs/slice/fs3b/fs3b_turnaround.png      all 8 directions, large, on one ground line + lantern line
        docs/slice/fs3b/fs3b_turnaround_1x.png   the same at gameplay size (1x, shown x3 nearest-neighbour)
        docs/slice/fs3b/fs3b_profile_face.png    profile and 3/4 faces beside the front face, large and at 1x

FS-3b-2 walk sheets: game/assets/forest/clearing_01/anim/walk/char_forager_walk_<view>.png (+ _n, _e, _g), walk.json;
        review strip docs/slice/fs3b/fs3b2_walk_frames.png

Run:    python tools/art/paintkit/export_forager_views.py            (stills + sheets, FS-3b-1)
        python tools/art/paintkit/export_forager_views.py --walk [--views=s,e] [--strips]
        python tools/art/paintkit/export_forager_views.py --run|--idle|--settle [--views=s,e]   (FS-3b-3)
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(__file__))
import designs2 as D2  # noqa: E402
import forager_rig as R  # noqa: E402
import forager_views as FV  # noqa: E402
import forager_walk as W  # noqa: E402
from export_forager_anim import GLOW_PAD, K, glow, maps, nrm_img, u8  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(ROOT, "game", "assets", "forest", "clearing_01", "anim", "views")
DOCS = os.path.join(ROOT, "docs", "slice", "fs3b")
SCALE = W.PX_PER_UNIT * 2
FOOT = D2.FORAGER_FOOT
VIEWS = ["s", "se", "e", "ne", "n"]
ORDER = [("s", "s", 1), ("se", "se", 1), ("e", "e", 1), ("ne", "ne", 1), ("n", "n", 1),
         ("nw", "ne", -1), ("w", "e", -1), ("sw", "se", -1)]      # direction, painted view, mirror
BG = (34, 38, 50, 255)


def paint(view, scale, size=None):
    """size=None: the review canvas.  The Godot stills use R.ANIM_SIZE (FS-3b-3) so their brush noise matches every
    animation frame exactly (value noise and streak normalisation depend on the canvas height)."""
    size = size or D2.FORAGER_SIZE
    if view == "s":
        return R.forager_posed(R.REST, scale, size=size)
    return FV.paint_view(view, scale, size=size)


def lantern_units(view):
    return FV.LANTERN[view]


def export_godot():
    os.makedirs(OUT, exist_ok=True)
    meta = {"foot": None, "glow_pad": GLOW_PAD, "glow_scale": 2, "px_per_unit": W.PX_PER_UNIT, "views": {}, "directions": {}}
    for v in VIEWS:
        t0 = time.time()
        c = paint(v, SCALE, R.ANIM_SIZE)
        rgb, a, e, n = maps(c)
        key = "char_forager_" + v
        Image.fromarray(np.dstack([u8(rgb), u8(a)]), "RGBA").save(os.path.join(OUT, key + ".png"))
        Image.fromarray(nrm_img(n, a), "RGBA").save(os.path.join(OUT, key + "_n.png"))
        Image.fromarray(u8(e), "RGB").save(os.path.join(OUT, key + "_e.png"))
        glow(e).save(os.path.join(OUT, key + "_g.png"))
        lx, ly = lantern_units(v)
        meta["foot"] = [round(FOOT[0] * W.PX_PER_UNIT, 2), round((FOOT[1] + R.ANIM_PAD) * W.PX_PER_UNIT, 2)]
        meta["views"][v] = {"key": key, "size": [int(a.shape[1]), int(a.shape[0])],
                            "lantern": [round((lx - FOOT[0]) * W.PX_PER_UNIT, 2), round((ly - FOOT[1]) * W.PX_PER_UNIT, 2)],
                            "paint_seconds": round(time.time() - t0, 1)}
        print("%s: %dx%d, %.1f s" % (v, a.shape[1], a.shape[0], time.time() - t0))
    for d, v, m in ORDER:
        lx, ly = meta["views"][v]["lantern"]
        meta["directions"][d] = {"view": v, "mirror": m < 0, "lantern": [round(lx * m, 2), ly]}
    json.dump(meta, open(os.path.join(OUT, "views.json"), "w"), indent=1)
    return meta


def _strip(ims, gap, label_h, labels, scale_px):
    """ims: list of RGBA PIL images, all the same canvas size, foot at the same point."""
    w, h = ims[0].size
    sheet = Image.new("RGBA", (len(ims) * (w + gap) + gap, h + label_h + gap), BG)
    dr = ImageDraw.Draw(sheet)
    fy = FOOT[1] * scale_px
    for i, im in enumerate(ims):
        x = gap + i * (w + gap)
        sheet.alpha_composite(im, (x, 0))
        dr.text((x + w // 2 - 8, h + 4), labels[i], fill=(220, 220, 230, 255))
    dr.line([(0, fy), (sheet.width, fy)], fill=(120, 200, 140, 160), width=1)            # ground line
    return sheet


def sheets():
    os.makedirs(DOCS, exist_ok=True)
    big = 2.2
    painted = {v: paint(v, big).image() for v in VIEWS}
    ims = [painted[v] if m > 0 else painted[v].transpose(Image.FLIP_LEFT_RIGHT) for d, v, m in ORDER]
    s = _strip(ims, 12, 22, [d.upper() for d, _, _ in ORDER], big)
    dr = ImageDraw.Draw(s)
    for i, (d, v, m) in enumerate(ORDER):      # lantern glass marker per direction (what the light follows)
        lx, ly = FV.LANTERN[v]
        w = ims[0].width
        x = 12 + i * (w + 12) + (lx if m > 0 else D2.FORAGER_SIZE[0] - lx) * big
        dr.ellipse([x - 4, ly * big - 4, x + 4, ly * big + 4], outline=(255, 210, 120, 255), width=1)
    s.save(os.path.join(DOCS, "fs3b_turnaround.png"))
    # 1x: painted at 2x the gameplay scale, downsampled (same path as the game textures), shown x3
    one = {}
    for v in VIEWS:
        c = paint(v, SCALE)
        rgb, a, _, _ = maps(c)
        one[v] = Image.fromarray(np.dstack([u8(rgb), u8(a)]), "RGBA")
    ims1 = [one[v] if m > 0 else one[v].transpose(Image.FLIP_LEFT_RIGHT) for d, v, m in ORDER]
    s1 = _strip(ims1, 6, 12, [d.upper() for d, _, _ in ORDER], W.PX_PER_UNIT)
    s1 = s1.resize((s1.width * 3, s1.height * 3), Image.NEAREST)
    s1.save(os.path.join(DOCS, "fs3b_turnaround_1x.png"))
    # faces: crop the heads of S, SE, E at large size and at 1x
    hb = (40, 20, 200, 140)
    row = [painted[v].crop(tuple(int(q * big) for q in hb)) for v in ("s", "se", "e")]
    row1 = [one[v].crop(tuple(int(q * W.PX_PER_UNIT) for q in hb)) for v in ("s", "se", "e")]
    row1 = [r.resize((r.width * 4, r.height * 4), Image.NEAREST) for r in row1]
    fw = max(r.width for r in row) + max(r.width for r in row1) + 36
    fh = sum(max(a.height, b.height) + 12 for a, b in zip(row, row1)) + 12
    f = Image.new("RGBA", (fw, fh), BG)
    y = 12
    for a, b in zip(row, row1):
        f.alpha_composite(a, (12, y))
        f.alpha_composite(b, (24 + a.width, y))
        y += max(a.height, b.height) + 12
    f.save(os.path.join(DOCS, "fs3b_profile_face.png"))


WALK_OUT = os.path.join(ROOT, "game", "assets", "forest", "clearing_01", "anim", "walk")


def _posed(view, P, scale):
    if view == "s":
        return R.forager_posed(P, scale, size=R.ANIM_SIZE)
    return FV.paint_view(view, scale, size=R.ANIM_SIZE, P=P)


def _locked_merge(path, meta, v):
    """Write walk.json with this view's entry merged into whatever other (parallel) exports wrote."""
    lock = path + ".lock"
    while True:
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL)
            break
        except FileExistsError:
            time.sleep(0.1)
    try:
        cur = json.load(open(path)) if os.path.exists(path) else {}
        cur.update({k: x for k, x in meta.items() if k != "views"})
        cur.setdefault("views", {})[v] = meta["views"][v]
        json.dump(cur, open(path, "w"), indent=1)
    finally:
        os.close(fd)
        os.remove(lock)


def export_walk(views=VIEWS):
    """FS-3b-2: 16-frame walk sheets per painted view (colour, _n, _e, _g) + walk.json.
    Frame 0 is heel strike of her right foot; per-frame boot offsets (1x px from the foot point) are stored so the game
    can check foot slide without re-deriving the curve."""
    os.makedirs(WALK_OUT, exist_ok=True)
    meta_path = os.path.join(WALK_OUT, "walk.json")
    meta = json.load(open(meta_path)) if os.path.exists(meta_path) else {}
    meta.pop("frames", None)
    meta.update({"frames_by_view": W.WALK_FRAMES_VIEW, "cycle_ground_px": W.cycle_ground_px(), "contact": W.CONTACT,
                 "vertical_factor": W.VERTICAL_FACTOR, "glow_pad": GLOW_PAD, "glow_scale": 2, "px_per_unit": W.PX_PER_UNIT})
    meta.setdefault("views", {})
    vmeta = json.load(open(os.path.join(OUT, "views.json")))
    meta["directions"] = vmeta["directions"]
    for v in views:
        t0 = time.time()
        poses = W.cycle_view(v)
        frames = [maps(_posed(v, P, SCALE)) for P in poses]
        union = np.max([f[1] for f in frames], axis=0)
        ys, xs = np.nonzero(union > 1 / 255)
        y0, y1, x0, x1 = max(0, ys.min() - 2), ys.max() + 3, max(0, xs.min() - 2), xs.max() + 3
        fw, fh, n = x1 - x0, y1 - y0, len(frames)
        col = np.zeros((fh, fw * n, 4), np.uint8)
        nrm = np.zeros((fh, fw * n, 4), np.uint8)
        emi = np.zeros((fh, fw * n, 3), np.uint8)
        # glow maps only where there is emission (the lantern): crop to the union of the emission + 2 px
        eu = np.max([f[2].max(-1) for f in frames], axis=0)[y0:y1, x0:x1]
        eys, exs = np.nonzero(eu > 1 / 255)
        gy0, gy1, gx0, gx1 = max(0, eys.min() - 2), eys.max() + 3, max(0, exs.min() - 2), exs.max() + 3
        glows = []
        for i, (rgb, a, e, nn) in enumerate(frames):
            sl = (slice(y0, y1), slice(x0, x1))
            col[:, i * fw:(i + 1) * fw] = np.dstack([u8(rgb[sl]), u8(a[sl])])
            nrm[:, i * fw:(i + 1) * fw] = nrm_img(nn[sl], a[sl])
            emi[:, i * fw:(i + 1) * fw] = u8(e[sl])
            glows.append(glow(e[sl][gy0:gy1, gx0:gx1]))
        gw, gh = glows[0].size
        gsheet = Image.new("RGB", (gw * n, gh))
        for i, g in enumerate(glows):
            gsheet.paste(g, (i * gw, 0))
        key = "char_forager_walk_" + v
        Image.fromarray(col, "RGBA").save(os.path.join(WALK_OUT, key + ".png"))
        Image.fromarray(nrm, "RGBA").save(os.path.join(WALK_OUT, key + "_n.png"))
        Image.fromarray(emi, "RGB").save(os.path.join(WALK_OUT, key + "_e.png"))
        gsheet.save(os.path.join(WALK_OUT, key + "_g.png"))
        k = W.PX_PER_UNIT
        boots = [[[round(P["foot0"][0] * k, 3), round(P["foot0"][1] * k, 3)], [round(P["foot1"][0] * k, 3), round(P["foot1"][1] * k, 3)]]
                 for P in poses]
        contact = [[(i / n) % 1.0 < W.CONTACT, (i / n + 0.5) % 1.0 < W.CONTACT] for i in range(n)]
        meta["views"][v] = {"key": key, "frames": n, "frame_size": [int(fw), int(fh)],
                            "glow_origin": [int(gx0), int(gy0)],
                            "foot": [round(FOOT[0] * k - x0, 2), round((FOOT[1] + R.ANIM_PAD) * k - y0, 2)],
                            "boots": boots, "contact": contact,
                            "paint_seconds_per_frame": round((time.time() - t0) / n, 2)}
        _locked_merge(meta_path, meta, v)
        print("walk %s: %d frames %dx%d, %.1f s/frame" % (v, n, fw, fh, (time.time() - t0) / n), flush=True)
    return meta


def walk_strips(views=VIEWS):
    """Review strip: every view's 16 frames at large size, one row per view (mirrors are not repeated)."""
    os.makedirs(DOCS, exist_ok=True)
    big = 1.2
    rows = []
    for v in views:
        ims = [_posed(v, P, big).image() for P in W.cycle_view(v)]
        w, h = ims[0].size
        row = Image.new("RGBA", (w * len(ims), h), BG)
        for i, im in enumerate(ims):
            row.alpha_composite(im, (i * w, 0))
        rows.append(row)
    sheet = Image.new("RGBA", (rows[0].width, sum(r.height for r in rows)), BG)
    y = 0
    for r in rows:
        sheet.alpha_composite(r, (0, y))
        y += r.height
    sheet.save(os.path.join(DOCS, "fs3b2_walk_frames.png"))


BLINK_VIEWS = ("s", "se", "e")       # the views that show her eyes


def set_poses(kind, v):
    """FS-3b-3 frame lists.  idle: 12 loop frames (+ half/closed blink frames for each, S/SE/E);
    run: the run cycle; settle: SETTLE_ENTRIES x SETTLE_FRAMES (entry-major)."""
    if kind == "run":
        return W.run_cycle_view(v)
    if kind == "idle":
        poses = W.idle_cycle()
        if v in BLINK_VIEWS:                      # half / closed eyes for every loop frame, so a blink can land anywhere
            for P in W.idle_cycle():
                for bl in (0.5, 1.0):
                    Q = dict(P)
                    Q["blink"] = bl
                    poses.append(Q)
        return poses
    if kind == "settle":
        return W.settle_frames(v)
    raise ValueError(kind)


def export_set(kind, v):
    """FS-3b-3: one sheet set (colour, _n, _e, _g) + anim/<kind>/<view>.json for one painted view.
    Per frame: boot offsets and the lantern glass offset from its rest position (1x px, from the emission centroid)."""
    out = os.path.join(ROOT, "game", "assets", "forest", "clearing_01", "anim", kind)
    os.makedirs(out, exist_ok=True)
    t0 = time.time()
    poses = set_poses(kind, v)
    frames = [maps(_posed(v, P, SCALE)) for P in poses]
    union = np.max([f[1] for f in frames], axis=0)
    ys, xs = np.nonzero(union > 1 / 255)
    y0, y1, x0, x1 = max(0, ys.min() - 2), min(union.shape[0], ys.max() + 3), max(0, xs.min() - 2), min(union.shape[1], xs.max() + 3)
    edge = [union[:, 0].max(), union[:, -1].max(), union[0].max(), union[-1].max()]
    if max(edge) > 1 / 255:
        print("WARNING %s %s: art touches the canvas edge (L R T B alpha %s)" % (kind, v, [round(float(e), 3) for e in edge]))
    fw, fh, n = x1 - x0, y1 - y0, len(frames)
    col = np.zeros((fh, fw * n, 4), np.uint8)
    nrm = np.zeros((fh, fw * n, 4), np.uint8)
    emi = np.zeros((fh, fw * n, 3), np.uint8)
    eu = np.max([f[2].max(-1) for f in frames], axis=0)[y0:y1, x0:x1]
    eys, exs = np.nonzero(eu > 1 / 255)
    gy0, gy1, gx0, gx1 = max(0, eys.min() - 2), eys.max() + 3, max(0, exs.min() - 2), exs.max() + 3
    glows, cents = [], []
    for i, (rgb, a, e, nn) in enumerate(frames):
        sl = (slice(y0, y1), slice(x0, x1))
        col[:, i * fw:(i + 1) * fw] = np.dstack([u8(rgb[sl]), u8(a[sl])])
        nrm[:, i * fw:(i + 1) * fw] = nrm_img(nn[sl], a[sl])
        emi[:, i * fw:(i + 1) * fw] = u8(e[sl])
        glows.append(glow(e[sl][gy0:gy1, gx0:gx1]))
        w8 = e.max(-1)
        yy, xx = np.mgrid[0:w8.shape[0], 0:w8.shape[1]]
        cents.append(((xx * w8).sum() / w8.sum(), (yy * w8).sum() / w8.sum()))
    rest = maps(_posed(v, R.pose(), SCALE))[2].max(-1)
    yy, xx = np.mgrid[0:rest.shape[0], 0:rest.shape[1]]
    rc = ((xx * rest).sum() / rest.sum(), (yy * rest).sum() / rest.sum())
    gw, gh = glows[0].size
    gsheet = Image.new("RGB", (gw * n, gh))
    for i, g in enumerate(glows):
        gsheet.paste(g, (i * gw, 0))
    key = "char_forager_%s_%s" % (kind, v)
    Image.fromarray(col, "RGBA").save(os.path.join(out, key + ".png"))
    Image.fromarray(nrm, "RGBA").save(os.path.join(out, key + "_n.png"))
    Image.fromarray(emi, "RGB").save(os.path.join(out, key + "_e.png"))
    gsheet.save(os.path.join(out, key + "_g.png"))
    k = W.PX_PER_UNIT
    meta = {"key": key, "kind": kind, "frames": n, "frame_size": [int(fw), int(fh)], "glow_origin": [int(gx0), int(gy0)],
            "foot": [round(FOOT[0] * k - x0, 2), round((FOOT[1] + R.ANIM_PAD) * k - y0, 2)], "glow_pad": GLOW_PAD, "glow_scale": 2,
            "boots": [[[round(P["foot0"][0] * k, 3), round(P["foot0"][1] * k, 3)],
                       [round(P["foot1"][0] * k, 3), round(P["foot1"][1] * k, 3)]] for P in poses],
            "lantern": [[round((c[0] - rc[0]) / 2, 2), round((c[1] - rc[1]) / 2, 2)] for c in cents],
            "paint_seconds_per_frame": round((time.time() - t0) / n, 2)}
    if kind == "run":
        meta.update({"cycle_ground_px": W.RUN_CYCLE_GROUND_PX, "contact": W.RUN_CONTACT,
                     "contacts": [[(i / n) % 1.0 < W.RUN_CONTACT, (i / n + 0.5) % 1.0 < W.RUN_CONTACT] for i in range(n)]})
    if kind == "idle":
        meta.update({"loop_frames": W.IDLE_FRAMES, "loop_seconds": W.IDLE_SECONDS,
                     "blink": [[W.IDLE_FRAMES + 2 * i, W.IDLE_FRAMES + 2 * i + 1] for i in range(W.IDLE_FRAMES)]
                     if v in BLINK_VIEWS else []})      # per loop frame: [half, closed]
    if kind == "settle":
        meta.update({"entries": list(W.SETTLE_ENTRIES), "frames_per_entry": W.SETTLE_FRAMES, "seconds": W.SETTLE_SECONDS})
    json.dump(meta, open(os.path.join(out, v + ".json"), "w"), indent=1)
    print("%s %s: %d frames %dx%d, %.1f s/frame" % (kind, v, n, fw, fh, (time.time() - t0) / n), flush=True)


if __name__ == "__main__":
    for kind in ("run", "idle", "settle"):
        if "--" + kind in sys.argv:
            only = [a.split("=")[1].split(",") for a in sys.argv if a.startswith("--views=")]
            for v in (only[0] if only else VIEWS):
                export_set(kind, v)
    if any(("--" + k) in sys.argv for k in ("run", "idle", "settle")):
        sys.exit(0)
    if "--walk" in sys.argv:
        only = [a.split("=")[1].split(",") for a in sys.argv if a.startswith("--views=")]
        export_walk(only[0] if only else VIEWS)
        if "--strips" in sys.argv:
            walk_strips()
        sys.exit(0)
    m = export_godot()
    print(json.dumps(m["directions"], indent=0))
    sheets()
    print("sheets written")
