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
        python tools/art/paintkit/export_forager_views.py --all [--kinds=run,idle] [--views=s] [--force]
            every Godot sheet set, cached (only sets whose poses or painter code changed) and painted in parallel
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):   # one thread per worker process
    os.environ.setdefault(_k, "1")
import numpy as np  # noqa: E402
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
        rgb, a, e, n = _mp(v, R.pose())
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


HAND_REST = {"s": (66.0, R.D2.FORAGER_FOOT[1] - 254 + FV.SH + 61)}   # the free mitten's rest centre (units); views: FV.GEO
HELD_R = 15.0                        # held glowcap radius (units)


def _hand_rest(view):
    return HAND_REST["s"] if view == "s" else FV.GEO[view]["bhand"]


def _posed(view, P, scale):
    if view == "s":
        cv = R.forager_posed(P, scale, size=R.ANIM_SIZE)
    else:
        cv = FV.paint_view(view, scale, size=R.ANIM_SIZE, P=P)
    if "expr" in P or "knee" in P:          # FS-5 harvest frames: the free hand's position, the held cap
        cv.P = P
        cv.part("bmitt")
        hx, hy = _hand_rest(view)
        pt = cv._lean([cv.xf((hx, hy))])[0]
        cv.hand_units = (pt[0], pt[1] + cv.oy)                   # canvas units (oy = the animation canvas headroom)
        cv.emit_lantern = cv.emit.copy()                         # emission before the cap: the lantern light ignores it
        if P.get("held", 0.0) > 0:
            D2.held_cap(cv, hx, hy, HELD_R * P["held"], seed=5)
        cv.part(None)
    return cv


def _maps_ext(cv):
    """maps() plus, for harvest frames, extras: the emission without the held cap and the hand position (1x px)."""
    m = maps(cv)
    if not hasattr(cv, "hand_units"):
        return m
    hh, ww = cv.a.shape[0] // K, cv.a.shape[1] // K
    from export_forager_anim import down
    el = np.clip(down(cv.emit_lantern, ww, hh), 0, 1) * m[1][..., None]
    k = W.PX_PER_UNIT
    hand = ((cv.hand_units[0] - FOOT[0]) * k, (cv.hand_units[1] - FOOT[1] - R.ANIM_PAD) * k)
    return m + ({"e_lantern": el, "hand": hand},)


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


_PRE = {}                            # (view, pose key) -> 1x maps, filled by export_all's worker pool


def _pkey(P):
    return repr(sorted(P.items()))


def _mp(view, P):
    """1x maps of one frame: from the pool's results if export_all painted it, else painted here."""
    got = _PRE.get((view, _pkey(P)))
    return got if got is not None else _maps_ext(_posed(view, P, SCALE))


def _paint_one(task):
    view, key, P = task
    m = _maps_ext(_posed(view, P, SCALE))
    return view, key, (m, FV.LANTERN.get(view))          # the painters fill FV.LANTERN as a side effect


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
        frames = [_mp(v, P) for P in poses]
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
    if kind == "harvest":
        return W.harvest_frames(v)
    raise ValueError(kind)


def export_set(kind, v):
    """FS-3b-3: one sheet set (colour, _n, _e, _g) + anim/<kind>/<view>.json for one painted view.
    Per frame: boot offsets and the lantern glass offset from its rest position (1x px, from the emission centroid)."""
    out = os.path.join(ROOT, "game", "assets", "forest", "clearing_01", "anim", kind)
    os.makedirs(out, exist_ok=True)
    t0 = time.time()
    poses = set_poses(kind, v)
    frames = [_mp(v, P) for P in poses]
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
    glows, cents, hands = [], [], []
    for i, fr in enumerate(frames):
        rgb, a, e, nn = fr[:4]
        ex = fr[4] if len(fr) > 4 else {}
        sl = (slice(y0, y1), slice(x0, x1))
        col[:, i * fw:(i + 1) * fw] = np.dstack([u8(rgb[sl]), u8(a[sl])])
        nrm[:, i * fw:(i + 1) * fw] = nrm_img(nn[sl], a[sl])
        emi[:, i * fw:(i + 1) * fw] = u8(e[sl])
        glows.append(glow(e[sl][gy0:gy1, gx0:gx1]))
        w8 = ex.get("e_lantern", e).max(-1)
        if "hand" in ex:
            hands.append([round(ex["hand"][0], 2), round(ex["hand"][1], 2)])
        yy, xx = np.mgrid[0:w8.shape[0], 0:w8.shape[1]]
        cents.append(((xx * w8).sum() / w8.sum(), (yy * w8).sum() / w8.sum()))
    rest = _mp(v, R.pose())[2].max(-1)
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
    if kind == "harvest":
        meta.update({"fps": W.HARVEST_FPS, "pop_frame": W.HARVEST_POP, "drop_frame": W.HARVEST_DROP,
                     "commit_frame": W.HARVEST_COMMIT, "hand": hands,
                     "held": [float(P.get("held", 0.0)) for P in poses],
                     "_doc": "hand: the free mitten's centre per frame (1x px from the foot, unmirrored); held: cap shown"})
    json.dump(meta, open(os.path.join(out, v + ".json"), "w"), indent=1)
    print("%s %s: %d frames %dx%d, %.1f s/frame" % (kind, v, n, fw, fh, (time.time() - t0) / n), flush=True)


# ---------------------------------------------------------------------------------------------- cached parallel export
PAINTER_SOURCES = ["paintkit.py", "paintkit2.py", "designs2.py", "face.py", "forager_rig.py", "forager_views.py",
                   "export_forager_anim.py", "export_forager_views.py"]
CACHE = os.path.join(ROOT, "game", "assets", "forest", "clearing_01", "anim", "export_cache.json")
KINDS = ["still", "walk", "run", "idle", "settle", "harvest"]


def _job_poses(kind, v):
    if kind == "still":
        return [R.pose()]
    if kind == "walk":
        return W.cycle_view(v)
    return set_poses(kind, v) + [R.pose()]           # + the rest pose (lantern baseline)


def export_all(kinds=KINDS, views=VIEWS, force=False, workers=None):
    """Repaint only the sheet sets whose poses or painter code changed (export_cache.json), painting every needed
    frame in a pool of worker processes, then write the sheets exactly as the single-set exporters do."""
    from multiprocessing import Pool
    t0 = time.time()
    here = os.path.dirname(os.path.abspath(__file__))
    painter = hashlib.sha1(b"".join(open(os.path.join(here, f), "rb").read() for f in PAINTER_SOURCES)).hexdigest()
    cache = json.load(open(CACHE)) if os.path.exists(CACHE) and not force else {}
    todo, keys = [], {}
    for kind in kinds:
        for v in views:
            poses = _job_poses(kind, v)
            keys[(kind, v)] = hashlib.sha1((painter + kind + v + "".join(_pkey(P) for P in poses)).encode()).hexdigest()
            if cache.get("%s/%s" % (kind, v)) != keys[(kind, v)]:
                todo.append((kind, v, poses))
    if "still" in [k for k, _, _ in todo]:            # views.json needs all five stills together
        todo = [t for t in todo if t[0] != "still"] + [("still", v, [R.pose()]) for v in VIEWS]
    if not todo:
        print("export: nothing changed (%.1f s)" % (time.time() - t0))
        return
    tasks, seen = [], set()
    for kind, v, poses in todo:
        for P in poses:
            k = (v, _pkey(P))
            if k not in seen:
                seen.add(k)
                tasks.append((v, k[1], P))
    tasks.sort(key=lambda t: VIEWS.index(t[0]))        # S / SE are the slowest to paint: start them first
    n = workers or max(1, (os.cpu_count() or 2) - 1)
    print("export: %d sets, %d frames on %d workers" % (len(todo), len(tasks), n), flush=True)
    with Pool(n) as pool:
        for i, (v, k, (m, lan)) in enumerate(pool.imap_unordered(_paint_one, tasks, chunksize=1)):
            _PRE[(v, k)] = m
            if lan is not None:
                FV.LANTERN[v] = lan
            if (i + 1) % 50 == 0:
                print("  %d / %d frames (%.0f s)" % (i + 1, len(tasks), time.time() - t0), flush=True)
    for kind, v, _ in todo:
        if kind == "walk":
            export_walk([v])
        elif kind in ("run", "idle", "settle", "harvest"):
            export_set(kind, v)
    if any(k == "still" for k, _, _ in todo):
        export_godot()
    cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    for kind, v, _ in todo:
        cache["%s/%s" % (kind, v)] = keys.get((kind, v)) or hashlib.sha1(b"").hexdigest()
    for v in VIEWS:
        if ("still", v) in keys:
            cache["still/%s" % v] = keys[("still", v)]
    json.dump(cache, open(CACHE, "w"), indent=1, sort_keys=True)
    _PRE.clear()
    print("export: done in %.0f s" % (time.time() - t0))


def rehash(kinds=("walk", "run", "idle", "settle"), views=VIEWS, sample=1):
    """After a painter-code change that must not alter existing sheets: repaint one sample frame of each set, compare it
    with the frame already in the sheet, and if they match (<= 1/255) mark the set current in the cache without
    repainting.  The still is covered by idle frame 0 (the same painting)."""
    here = os.path.dirname(os.path.abspath(__file__))
    painter = hashlib.sha1(b"".join(open(os.path.join(here, f), "rb").read() for f in PAINTER_SOURCES)).hexdigest()
    cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    k = W.PX_PER_UNIT
    ok_all = True
    for kind in kinds:
        for v in views:
            poses = _job_poses(kind, v)
            if kind == "walk":
                m = json.load(open(os.path.join(WALK_OUT, "walk.json")))["views"][v]
                d = WALK_OUT
            else:
                d = os.path.join(ROOT, "game", "assets", "forest", "clearing_01", "anim", kind)
                m = json.load(open(os.path.join(d, v + ".json")))
            fw, fh = m["frame_size"]
            x0 = int(round(FOOT[0] * k - m["foot"][0]))
            y0 = int(round((FOOT[1] + R.ANIM_PAD) * k - m["foot"][1]))
            i = min(sample, len(poses) - 2) if kind != "still" else 0
            rgb, a = _mp(v, poses[i])[:2]
            mine = np.dstack([u8(rgb), u8(a)])[y0:y0 + fh, x0:x0 + fw].astype(int)
            sheet = np.asarray(Image.open(os.path.join(d, m["key"] + ".png")))[:, i * fw:(i + 1) * fw].astype(int)
            diff = int(np.abs(mine - sheet).max()) if mine.shape == sheet.shape else 999
            ok = diff <= 1
            ok_all = ok_all and ok
            print("%s %s frame %d: max diff %d %s" % (kind, v, i, diff, "ok" if ok else "CHANGED - repaint it"), flush=True)
            if ok:
                cache["%s/%s" % (kind, v)] = hashlib.sha1((painter + kind + v + "".join(_pkey(P) for P in poses)).encode()).hexdigest()
                if kind == "idle":
                    cache["still/%s" % v] = hashlib.sha1((painter + "still" + v + _pkey(R.pose())).encode()).hexdigest()
    json.dump(cache, open(CACHE, "w"), indent=1, sort_keys=True)
    return ok_all


if __name__ == "__main__":
    if "--rehash" in sys.argv:
        sys.exit(0 if rehash() else 1)
    if "--all" in sys.argv:
        arg = lambda name: [a.split("=")[1].split(",") for a in sys.argv if a.startswith("--%s=" % name)]
        export_all(arg("kinds")[0] if arg("kinds") else KINDS, arg("views")[0] if arg("views") else VIEWS,
                   force="--force" in sys.argv)
        sys.exit(0)
    for kind in ("run", "idle", "settle", "harvest"):
        if "--" + kind in sys.argv:
            only = [a.split("=")[1].split(",") for a in sys.argv if a.startswith("--views=")]
            for v in (only[0] if only else VIEWS):
                export_set(kind, v)
    if any(("--" + k) in sys.argv for k in ("run", "idle", "settle", "harvest")):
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
