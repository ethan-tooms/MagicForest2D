"""FS-1: export the approved VF-B clearing (forest_still2.py) as separate Godot assets.

One command regenerates everything:   python tools/art/paintkit/export_forest.py [--force] [--only-sprites]
Writes game/assets/forest/clearing_01/ :
  ground.png            painted ground plate (unlit colour, contact shadows of static props baked in), 3072 x 1728
  ground_extra.png      RGB = ground emission (puddle reflections), A = hand-placed moon dapples
  sprites/<key>.png     colour (RGBA, 1x, painted at 2x)          sprites/<key>_n.png  normal (Godot +Y up)
  sprites/<key>_e.png   emission (only for glowing sprites)       sprites/<key>_g.png  bloom of the emission (half res)
  fx/*.png              mist, moon shafts, far-fog ramp, foreground frame, vignette+grain, sparkle kernels, actor shadows
  clearing_01.json      placements (world px, foot = origin), lights, sparkles, camera, look constants

World px: origin = the forager's feet in VF-B; x right, y down; VF-B screen px = world + (960, 600).
The VF-B frame sits in the middle of the plate; the 576 / 324 px border around it is new dressing (same designs, new seeds).
Placements, seeds and lights inside the frame are forest_still2.build()'s, replayed with the same random sequence.
Lighting is NOT baked: Godot applies VF-B's grade (ambient, dapples, moon rim, light pools, N.L) live (fs_world.gdshader).
Sprites are cached by key; --force repaints them.
"""
from __future__ import annotations

import json
import math
import os
import pickle
import random
import sys
import time
from contextlib import contextmanager

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
import designs2 as D  # noqa: E402
import designs3 as D3  # noqa: E402
import face  # noqa: E402
import forest_still as F  # noqa: E402
import forest_still2 as F2  # noqa: E402
from paintkit2 import blur, hexc, smoothstep, value_noise  # noqa: E402

ROOT = F.ROOT
OUT = os.path.join(ROOT, "game", "assets", "forest", "clearing_01")
CACHE = os.path.join(ROOT, "tools", "art", "paintkit", "_cache")
SW, SH = 1920, 1080              # VF-B frame
OX, OY = 576, 324                # frame offset inside the plate
PW, PH = SW + 2 * OX, SH + 2 * OY
VCX, VCY = 960, 600              # VF-B screen position of the world origin (forager's feet)
FORCE = "--force" in sys.argv
LANTERN = (43, -92)              # lantern light position relative to the forager's feet (VF-B)


def tm(x):
    """VF-B's soft tonemap (forest_still.finish)."""
    x = np.asarray(x, np.float32)
    return x / (1 + x * 0.35) * 1.18


@contextmanager
def frame(w, h, cx, cy):
    """Temporarily point forest_still / forest_still2 at another canvas size and origin."""
    old = (F.W, F.H, F.CX, F.CY, F2.W, F2.H, F2.CX, F2.CY)
    F.W, F.H, F.CX, F.CY = w, h, cx, cy
    F2.W, F2.H, F2.CX, F2.CY = w, h, cx, cy
    try:
        yield
    finally:
        F.W, F.H, F.CX, F.CY, F2.W, F2.H, F2.CX, F2.CY = old


def S(x, z):  # VF-B screen px
    return (VCX + (x - z) * F.KX, VCY + (x + z) * F.KY)


def to_world(p):
    return [round(p[0] - VCX, 2), round(p[1] - VCY, 2)]


def save(img, *parts):
    path = os.path.join(OUT, *parts)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path, optimize=False)
    return path


def u8(a):
    return (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)


# --------------------------------------------------------------------------- random sequence of VF-B
def vfb_rng_after_ground():
    """forest_still2.build() places the back wall, outer ring, sparkles and foreground with the random state left by painting
    the 1080p ground. Painting that ground once (about 3 min) and caching the state replays VF-B's composition exactly."""
    os.makedirs(CACHE, exist_ok=True)
    p = os.path.join(CACHE, "vfb_rng_after_ground.pkl")
    if os.path.exists(p):
        return pickle.load(open(p, "rb"))
    F.SEAMLESS = True
    rnd = random.Random(7)
    F.paint_ground(rnd, path=F2.PATH, branch=None, lift=1.18, extras=F2.ground_extras)
    st = rnd.getstate()
    pickle.dump(st, open(p, "wb"))
    return st


# --------------------------------------------------------------------------- placements
GLOW_K = 0.55 * 2                       # glowcap painter scale (units -> 2x px); 1x px = units * GLOW_K / 2


def glow_variant(i):
    return "C" if i == 2 else "B"      # FS-5: glowcap_33 is the flat-cap variant


def glowcap_specs(picked=None):
    """The clearing's glowcap clusters (FS-1 placements; FS-5 variant).  picked: {index: set of picked caps} for states."""
    out = []
    for i, g in enumerate(F.LAYOUT["glowcaps"]):
        pk = (picked or {}).get(i)
        f = (lambda i=i, pk=pk: (D.glowcaps(glow_variant(i), GLOW_K, seed=31 + i, n=5 - i,
                                            picked=pk if pk is not None else -1), D.GLOW_FOOT))
        out.append(Spec(f"glowcap_{31 + i}", f, S(*g["pos"]), shadow=45, cat="ingredient"))
    return out


def export_glow_states(data):
    """FS-5: every pick state of every glowcap cluster (sprites glowcap_<n>_p<k>.png, k caps picked) and a "pick" block
    on each cluster in the clearing data: pick order, per-cap world positions and light shares, the state sprites."""
    sprites = {s["key"]: s for s in data["sprites"]}
    for i, spec in enumerate(glowcap_specs()):
        sd = sprites[spec.key]
        n = 5 - i
        caps, order = D.glowcap_caps(glow_variant(i), n)
        mirror = -1.0 if sd["mirror"] else 1.0
        tot = sum(c[5] ** 2 for c in caps)
        states = []
        for k in range(n + 1):
            st = Spec(spec.key if k == 0 else f"{spec.key}_p{k}",
                      glowcap_specs({i: set(order[:k])})[i].factory, spec.pos, cat="ingredient")
            meta = export_sprite(st)
            states.append({"key": st.key, **{kk: v for kk, v in meta.items() if kk != "key"}})
        fx, fy = D.GLOW_FOOT
        u = GLOW_K / 2
        cap_d = {c[0]: c for c in caps}
        sd["pick"] = {
            "_doc": "FS-5: caps are picked in 'order' (front to back); state k = the first k caps picked",
            "ingredient": "glowcap",
            "light": f"glowcap_{i}",
            "order": order,
            "caps": [{"index": c[0],
                      "foot": [round(sd["pos"][0] + (c[1] - fx) * u * mirror, 2), round(sd["pos"][1] + (c[2] - fy) * u, 2)],
                      "cap": [round(sd["pos"][0] + (c[3] - fx) * u * mirror, 2), round(sd["pos"][1] + (c[4] - fy) * u, 2)],
                      "radius": round(c[5] * u, 2),
                      "share": round(c[5] ** 2 / tot, 4)} for c in (cap_d[j] for j in order)],
            "states": states,
        }
        sd.update({kk: v for kk, v in states[0].items() if kk != "key"})
    return data


class Spec:
    def __init__(self, key, factory, pos, mirror=False, shadow=0.0, cat="plant", name=""):
        self.key, self.factory, self.pos, self.mirror, self.shadow, self.cat, self.name = key, factory, pos, mirror, shadow, cat, name


def placements(rnd):
    """forest_still2.build()'s sprite list, in the same order and with the same random calls, as lazy specs."""
    sp = []
    add = lambda key, f, pos, **kw: sp.append(Spec(key, f, pos, **kw))
    add("tree_hero_41", lambda: D.hero_tree(0.87 * 2), S(-6.6, -3.4), shadow=150, cat="tree", name="hero tree")
    add("tree_pale_51", lambda: D.pale_tree(0.8 * 2), S(6.8, -4.6), shadow=60, cat="tree")
    add("tree_hero_44", lambda: D.hero_tree(0.7 * 2, seed=44), S(-8.8, 3.4), mirror=True, shadow=120, cat="tree")
    add("tree_pale_55", lambda: D.pale_tree(0.62 * 2, seed=55), S(-1.0, -8.0), shadow=50, cat="tree")
    add("log_mossy_61", lambda: D.mossy_log(0.8 * 2), S(-1.4, -3.9), shadow=150, cat="prop")
    add("landmark_mushroom_tree", lambda: D3.mushroom_tree(0.74 * 2), S(2.8, -5.2), shadow=110, cat="landmark", name="mushroom tree")
    add("landmark_shrine", lambda: D3.shrine_stone(0.9 * 2), S(-5.0, 0.6), shadow=90, cat="landmark", name="shrine")
    add("tree_corkscrew_701", lambda: D3.corkscrew_tree(0.72 * 2), S(-9.6, -1.0), shadow=90, cat="tree")
    add("tree_willow_721", lambda: D3.glowmoss_willow(0.78 * 2), S(7.6, -1.2), shadow=130, cat="tree")
    add("stump_shelf_711", lambda: D3.shelf_stump(0.8 * 2), S(-2.4, 5.4), shadow=80, cat="prop")
    for i, (x, z) in enumerate(F.LAYOUT["stones"]):
        w_, h_ = 40 + (i % 3) * 14, 26 + (i % 2) * 8
        add(f"rock_strata_{771 + i}", (lambda i=i, w_=w_, h_=h_: D3.strata_rock(1.0 * 2, seed=771 + i, w=w_, h=h_)), S(x, z),
            shadow=34, cat="rock")
    glows = []
    for g in glowcap_specs():
        sp.append(g)
        glows.append(g.pos)
    add("creature_snoutroot_idle", lambda: (D.snoutroot("B", 0.5 * 2, "idle"), D.SNOUT_FOOT), S(*F.LAYOUT["snoutroot"]["pos"]),
        shadow=75, cat="creature", name="snoutroot")
    add("char_forager_neutral_s", lambda: (face.forager("A", "neutral", F.CHAR_SCALE * 2), D.FORAGER_FOOT), S(0, 0), shadow=36,
        cat="player", name="forager")
    pods = []
    for (x, z, kind) in ((-3.6, -2.2, "pod"), (4.6, -3.0, "pod"), (-0.6, 3.4, "vine"), (5.6, 2.2, "frond"), (-6.6, -0.8, "frond"),
                         (2.4, -2.6, "vine")):
        sd = int(x * 10)
        if kind == "pod":
            f = (lambda sd=sd: D.lantern_pod(0.9 * 2, seed=sd + 90))
            pods.append(S(x, z))
        elif kind == "vine":
            f = (lambda sd=sd: D.bladder_vine(0.8 * 2, seed=sd + 100))
        else:
            f = (lambda sd=sd: D.whisper_frond(0.85 * 2, seed=sd + 110))
        add(f"plant_{kind}_{sd}", f, S(x, z), shadow=26, cat="plant")

    kinds = ["fern", "fern_sword", "fern_lady", "berry", "broadleaf", "bramble", "moss"]
    counter = {"n": 0}

    def plant(kind, sc, pos, mirror=False, shadow=30):
        counter["n"] += 1
        sd = 900 + counter["n"] * 7
        f = {"fern": lambda: D.fern(sc * 2, seed=sd), "fern_sword": lambda: D3.fern_sword(sc * 2, seed=sd),
             "fern_lady": lambda: D3.fern_lady(sc * 2, seed=sd), "berry": lambda: D.berry_bush(sc * 2, seed=sd),
             "broadleaf": lambda: D3.bush_broadleaf(sc * 2, seed=sd), "bramble": lambda: D3.bush_bramble(sc * 2, seed=sd),
             "moss": lambda: D3.moss_cushion(sc * 2, seed=sd, n=2 + sd % 3)}[kind]
        add(f"plant_{kind}_{sd}", f, pos, mirror=mirror, shadow=shadow, cat="plant")

    clusters = [
        ((-6.6, -3.4), [("fern_lady", 0.8, 70, 30), ("moss", 0.9, -60, 40), ("fern_sword", 0.7, 130, 10)]),
        ((-1.4, -3.9), [("bramble", 0.7, -150, 20), ("moss", 0.8, 120, 26), ("fern", 0.6, 170, 14)]),
        ((-5.0, 0.6), [("moss", 0.8, -70, 16), ("fern_sword", 0.6, 70, 6)]),
        ((2.8, -5.2), [("fern_lady", 0.7, -90, 20), ("moss", 0.9, 80, 24), ("broadleaf", 0.6, 150, -10)]),
        ((7.6, -1.2), [("fern_sword", 0.8, -100, 30), ("moss", 0.8, 60, 30)]),
        ((-2.4, 5.4), [("fern_lady", 0.8, 90, 16), ("bramble", 0.7, -100, 10)]),
        ((6.8, -4.6), [("berry", 0.7, 60, 20), ("fern", 0.6, -70, 14)]),
        ((-8.8, 3.4), [("broadleaf", 0.9, 90, 20), ("fern_sword", 0.8, -40, 40)]),
        ((-3.9, -1.0), [("moss", 0.6, 40, 12)]),
        ((4.0, 2.6), [("fern_lady", 0.6, 60, 8), ("moss", 0.6, -50, 10)]),
    ]
    for (wx, wz), items in clusters:
        bx, by = S(wx, wz)
        for k, (kind, sc, dx, dy) in enumerate(items):
            plant(kind, sc, (bx + dx, by + dy), mirror=(k + int(wx)) % 2 == 0)
    for i in range(13):  # back wall
        x = -40 + i * 160 + (rnd.random() - 0.5) * 70
        y = 120 + rnd.random() * 110 + (40 if 600 < x < 1300 else 0)
        if 560 < x < 900 or 1380 < x < 1600:
            continue
        r = rnd.random()
        if r < 0.35:
            sc = (0.45 + rnd.random() * 0.2) * 2
            key, f = f"tree_pale_{500 + i}", (lambda sc=sc, i=i: D.pale_tree(sc, seed=500 + i))
        elif r < 0.65:
            sc = (0.38 + rnd.random() * 0.15) * 2
            key, f = f"tree_hero_{520 + i}", (lambda sc=sc, i=i: D.hero_tree(sc, seed=520 + i))
        else:
            sc = (0.45 + rnd.random() * 0.15) * 2
            key, f = f"tree_corkscrew_{560 + i}", (lambda sc=sc, i=i: D3.corkscrew_tree(sc, seed=560 + i))
        add(key, f, (x, y), mirror=rnd.random() < 0.5, shadow=0, cat="tree")
        plant(kinds[(i * 3) % 6], 0.8, (x + 70, y + 20), mirror=i % 3 == 0, shadow=0)
    for i in range(24):  # outer ring
        a = i / 24 * math.tau + rnd.random() * 0.2
        ex, ey = 960 + math.cos(a) * (900 + rnd.random() * 120), 540 + math.sin(a) * (470 + rnd.random() * 80)
        if 0 < ey < 160 or rnd.random() < 0.15:
            continue
        plant(kinds[rnd.randrange(6)], 0.7 + rnd.random() * 0.3, (ex, ey), mirror=rnd.random() < 0.5, shadow=45)
    return sp, glows, pods, plant


def border_dressing(plant):
    """New: forest beyond the VF-B frame (same designs, new seeds), so the camera can move in FS-2."""
    rnd = random.Random(2024)
    sp = []
    trees = []
    # columns of trunks either side, rows of trunks above, a few at the bottom (in front of the player: FS-4 fades them)
    # side columns kept ~180 px clear of the VF-B frame, so the canopy crowns (up to 360 px wide) stay outside it
    for side, x0, x1 in (("L", -540, -190), ("R", 2110, 2460)):
        y = -260.0
        while y < 1380:
            trees.append((x0 + rnd.random() * (x1 - x0), y + rnd.random() * 80))
            y += 190 + rnd.random() * 90
    for x in range(-200, 2200, 300):
        trees.append((x + rnd.random() * 160, -300 + rnd.random() * 170))
    # (no trunks below the frame: their crowns would cover the approved VF-B view; plants only there)
    for i, (x, y) in enumerate(trees):
        r = rnd.random()
        sd = 600 + i
        if r < 0.33:
            sc = (0.5 + rnd.random() * 0.25) * 2
            key, f = f"tree_pale_{sd}", (lambda sc=sc, sd=sd: D.pale_tree(sc, seed=sd))
        elif r < 0.66:
            sc = (0.45 + rnd.random() * 0.25) * 2
            key, f = f"tree_hero_{sd}", (lambda sc=sc, sd=sd: D.hero_tree(sc, seed=sd))
        else:
            sc = (0.5 + rnd.random() * 0.2) * 2
            key, f = f"tree_corkscrew_{sd}", (lambda sc=sc, sd=sd: D3.corkscrew_tree(sc, seed=sd))
        sp.append(Spec(key, f, (x, y), mirror=rnd.random() < 0.5, shadow=90 if y > 0 else 40, cat="tree"))
    kinds = ["fern", "fern_sword", "fern_lady", "berry", "broadleaf", "bramble", "moss"]
    n_before = 0
    # undergrowth hugging the new trunks + scattered in the bands
    for (x, y) in trees:
        plant(kinds[rnd.randrange(7)], 0.7 + rnd.random() * 0.3, (x + (rnd.random() - 0.5) * 160, y + 20 + rnd.random() * 40),
              mirror=rnd.random() < 0.5, shadow=40)
        n_before += 1
    for _ in range(14):
        side = rnd.random()
        if side < 0.35:
            x, y = -560 + rnd.random() * 560, -200 + rnd.random() * 1560
        elif side < 0.7:
            x, y = 1920 + rnd.random() * 560, -200 + rnd.random() * 1560
        else:
            x, y = rnd.random() * 1920, 1100 + rnd.random() * 280
        plant(kinds[rnd.randrange(7)], 0.7 + rnd.random() * 0.4, (x, y), mirror=rnd.random() < 0.5, shadow=40)
    for i in range(5):
        x = (-450 + rnd.random() * 380) if i % 2 else (2000 + rnd.random() * 400)
        y = 100 + rnd.random() * 1100
        w_, h_ = 44 + rnd.randrange(30), 28 + rnd.randrange(14)
        sp.append(Spec(f"rock_strata_{880 + i}", (lambda i=i, w_=w_, h_=h_: D3.strata_rock(2.0, seed=880 + i, w=w_, h=h_)), (x, y),
                       shadow=34, cat="rock"))
    return sp


# --------------------------------------------------------------------------- sprite export
def export_sprite(spec):
    meta_p = os.path.join(OUT, "sprites", spec.key + ".json")
    if os.path.exists(meta_p) and not FORCE:
        return json.load(open(meta_p, encoding="utf-8"))
    res = spec.factory()
    canvas, foot = res if isinstance(res, tuple) else (res, None)
    k = 2
    hh, ww = canvas.a.shape[0] // k, canvas.a.shape[1] // k

    def down(arr):
        if arr.ndim == 2:
            return np.asarray(Image.fromarray(arr.astype(np.float32), "F").resize((ww, hh), Image.LANCZOS))
        return np.stack([down(arr[..., i]) for i in range(arr.shape[2])], -1)

    rgb, a, e, n = down(canvas.rgb), np.clip(down(canvas.a), 0, 1), np.clip(down(canvas.emit), 0, 1), down(canvas.nrm)
    ln = np.linalg.norm(n, axis=-1, keepdims=True)
    n = n / np.maximum(ln, 1e-4)
    # trim empty borders (less overdraw), keep the foot point
    ys, xs = np.nonzero(a > 1 / 255)
    m = 8 if spec.cat == "ingredient" else 2      # FS-5: harvestables keep room for the in-range rim (drawn in the quad)
    y0, y1, x0, x1 = max(0, ys.min() - m), min(hh, ys.max() + 1 + m), max(0, xs.min() - m), min(ww, xs.max() + 1 + m)
    rgb, a, e, n = rgb[y0:y1, x0:x1], a[y0:y1, x0:x1], e[y0:y1, x0:x1], n[y0:y1, x0:x1]
    fx, fy = foot[0] * canvas.s / k - x0, foot[1] * canvas.s / k - y0
    save(Image.fromarray(np.dstack([u8(rgb), u8(a)]), "RGBA"), "sprites", spec.key + ".png")
    nn = n * 0.5 + 0.5
    nn[..., 1] = 1 - nn[..., 1]  # Godot convention: +Y up
    save(Image.fromarray(np.dstack([u8(nn), u8(a)]), "RGBA"), "sprites", spec.key + "_n.png")
    meta = {"key": spec.key, "size": [int(x1 - x0), int(y1 - y0)], "foot": [round(fx, 2), round(fy, 2)], "emission": False}
    if e.max() > 2 / 255:
        e = e * a[..., None]
        save(Image.fromarray(u8(e), "RGB"), "sprites", spec.key + "_e.png")
        pad = 120
        ep = np.pad(e, ((pad, pad), (pad, pad), (0, 0)))
        g = blur(ep, 3) * 0.7 + blur(ep, 14) * 0.6 + blur(ep, 40) * 0.5
        gi = Image.fromarray(u8(g), "RGB")
        gi = gi.resize((max(1, gi.width // 2), max(1, gi.height // 2)), Image.LANCZOS)
        save(gi, "sprites", spec.key + "_g.png")
        meta.update(emission=True, glow_pad=pad, glow_scale=2)
    json.dump(meta, open(meta_p, "w", encoding="utf-8"))
    return meta


# --------------------------------------------------------------------------- ground + fx
def shadow_factor(r, fx, fy, xx, yy):
    sh = np.exp(-(((xx - fx) / r) ** 2 + ((yy - fy) / (r * 0.34)) ** 2) * 2.0)
    cast = np.exp(-(((xx - fx - r * 0.7) / (r * 1.3)) ** 2 + ((yy - fy - r * 0.22) / (r * 0.36)) ** 2) * 2.2)
    k = np.clip(sh * 0.6 + cast * 0.3, 0, 0.7)[..., None]
    return 1 - k * np.array([0.75, 0.7, 0.55], np.float32)


def ground_glow_from(ge):
    """Bloom of the ground emission (puddle), cropped; returns its placement."""
    ys, xs = np.nonzero(ge.max(-1) > 2 / 255)
    if not len(xs):
        return None
    pad = 120
    y0, y1, x0, x1 = max(0, ys.min() - pad), min(PH, ys.max() + pad), max(0, xs.min() - pad), min(PW, xs.max() + pad)
    e = ge[y0:y1, x0:x1]
    g = blur(e, 3) * 0.7 + blur(e, 14) * 0.6 + blur(e, 40) * 0.5
    gi = Image.fromarray(u8(g), "RGB")
    save(gi.resize((gi.width // 2, gi.height // 2), Image.LANCZOS), "fx", "ground_glow.png")
    return {"pos": [int(x0) - OX - VCX, int(y0) - OY - VCY], "scale": 2}


def export_ground(specs):
    """Painting the plate is the slow step (about 47 min at 3072 x 1728), so the painted plate is cached before shadows
    (_cache/plate_raw.npz) and the contact shadows of the static props are baked on every export: placements can change
    without repainting. --ground repaints."""
    t0 = time.time()
    raw_p = os.path.join(CACHE, "plate_raw.npz")
    if os.path.exists(raw_p) and "--ground" not in sys.argv:
        z = np.load(raw_p)
        rgb, ge = z["rgb"], z["emit"]
    else:
        F.SEAMLESS = True
        with frame(PW, PH, VCX + OX, VCY + OY):
            rnd = random.Random(7)
            ground, pathm = F.paint_ground(rnd, path=F2.PATH, branch=None, lift=1.18, extras=F2.ground_extras)
        rgb, ge = ground.rgb.astype(np.float32), np.clip(ground.emit, 0, 1).astype(np.float32)
        os.makedirs(CACHE, exist_ok=True)
        np.savez_compressed(raw_p, rgb=rgb, emit=ge)
        print("ground painted", round(time.time() - t0, 1), flush=True)
    alb = rgb.copy()
    for s in sorted(specs, key=lambda s: s.pos[1]):
        if s.shadow <= 0 or s.cat in ("player", "creature"):
            continue
        fx, fy, r = s.pos[0] + OX, s.pos[1] + OY, s.shadow
        bx0, bx1 = int(max(0, fx - r * 2)), int(min(PW, fx + r * 3))
        by0, by1 = int(max(0, fy - r)), int(min(PH, fy + r * 1.4))
        if bx1 > bx0 and by1 > by0:
            yy, xx = np.mgrid[by0:by1, bx0:bx1].astype(np.float32)
            alb[by0:by1, bx0:bx1] *= shadow_factor(r, fx, fy, xx, yy)
    save(Image.fromarray(u8(alb), "RGB"), "ground.png")
    shapes = [(330, 560, 120, 46, 0.2, 1.0), (520, 830, 140, 50, -0.1, 0.9), (760, 330, 110, 40, 0.3, 0.8),
              (1180, 420, 130, 44, -0.2, 0.9), (1380, 880, 150, 52, 0.1, 1.0), (1700, 560, 120, 46, 0.0, 0.8),
              (230, 900, 100, 40, 0.0, 0.7), (1010, 900, 90, 34, 0.25, 0.6), (1600, 340, 90, 34, -0.1, 0.6),
              (560, 640, 70, 28, 0.0, 0.6),
              (-300, 300, 110, 40, 0.1, 0.7), (-200, 1000, 120, 44, -0.2, 0.8), (2200, 450, 120, 44, 0.2, 0.8),
              (2300, 1150, 100, 38, 0.0, 0.7), (700, 1250, 130, 46, 0.1, 0.7), (1500, 1300, 110, 40, -0.1, 0.6),
              (1100, -150, 100, 36, 0.0, 0.6)]
    with frame(PW, PH, VCX + OX, VCY + OY):
        dap = F2.soft_shapes([(x + OX, y + OY, rx, ry, rot, k) for (x, y, rx, ry, rot, k) in shapes], 14, seed=3)
    save(Image.fromarray(np.dstack([u8(ge), u8(dap)]), "RGBA"), "ground_extra.png")
    gg = ground_glow_from(ge)
    print("ground done", round(time.time() - t0, 1), flush=True)
    return gg


def export_fx(rnd_after_place, glows, mx, my):
    """Atmosphere + screen layers. rnd_after_place: VF-B's random state right after the placements."""
    fogc = hexc("#26344e")
    q = 4  # quarter-resolution for soft layers
    # mist (world): VF-B shapes + border shapes; alpha = VF-B's mist amount
    shapes = [(300, 260, 300, 60, 0.0, 1.0), (1500, 230, 340, 70, 0.0, 1.0), (180, 700, 160, 50, 0.0, 0.8),
              (1780, 760, 180, 50, 0.0, 0.8), (900, 200, 260, 50, 0.0, 0.7),
              (-320, 500, 220, 60, 0.0, 0.9), (2260, 380, 240, 60, 0.0, 0.9), (-250, 1150, 200, 50, 0.0, 0.7),
              (2200, 1200, 220, 50, 0.0, 0.7), (900, -200, 400, 70, 0.0, 1.0)]
    with frame(PW, PH, VCX + OX, VCY + OY):
        mist = F2.soft_shapes([(x + OX, y + OY, rx, ry, rot, k) for (x, y, rx, ry, rot, k) in shapes], 30, seed=4) * 0.24
    mi = Image.fromarray(np.dstack([np.broadcast_to(u8(tm(fogc)), (PH, PW, 3)), u8(mist)]), "RGBA")
    save(mi.resize((PW // q, PH // q), Image.LANCZOS), "fx", "mist.png")
    # moon shafts (world), additive; VF-B's three shafts, slanting down-right, fading below VF-B y 900
    yy = (np.arange(PH, dtype=np.float32) - OY)[:, None]
    xx = (np.arange(PW, dtype=np.float32) - OX)[None, :]
    shafts = np.zeros((PH, PW), np.float32)
    for (x0, w, s) in ((420, 70, 0.08), (1240, 90, 0.07), (1560, 50, 0.05), (-260, 60, 0.05), (2150, 70, 0.06)):
        u = (xx - x0) - (yy * 0.55)
        shafts += np.exp(-(u / w) ** 2) * s * smoothstep(900, 0, yy)
    shafts *= 0.6 + 0.8 * value_noise(PH, PW, 60, 51, 2)
    sh = Image.fromarray(u8(shafts[..., None] * hexc("#9ab4ff") * 1.18), "RGB")
    save(sh.resize((PW // q, PH // q), Image.LANCZOS), "fx", "shafts.png")
    # far fog (screen): alpha ramp by screen y
    yv = np.arange(SH, dtype=np.float32)
    far = smoothstep(420, -40, yv) * 0.45
    ramp = np.dstack([np.broadcast_to(u8(tm(fogc)), (SH, 4, 3)), np.broadcast_to(u8(far)[:, None], (SH, 4))])
    save(Image.fromarray(np.ascontiguousarray(ramp), "RGBA"), "fx", "far_fog.png")
    # sparkles: VF-B's fireflies and spores (same random calls as forest_still.particles)
    rnd = random.Random()
    rnd.setstate(rnd_after_place)
    spark = []
    for _ in range(38):
        x, y = rnd.random() * SW, 120 + rnd.random() * 820
        rnd.random()
        spark.append({"pos": to_world((x, y)), "kind": "firefly", "color": [round(v, 4) for v in (hexc("#d8ff8a") * (0.6 + rnd.random() * 0.6))]})
    for (gx, gy) in glows + [(mx, my - 200)]:
        for _ in range(26):
            x = gx + (rnd.random() - 0.5) * 120
            y = gy - rnd.random() * 160
            spark.append({"pos": to_world((x, y)), "kind": "spore", "color": [round(v, 4) for v in (hexc("#7ff0e8") * (0.5 + rnd.random() * 0.5))]})
    # sparkle kernels: a lit 3x3 (firefly) or 1 px (spore) + the two blurs VF-B adds (2.5 x sigma 2, 2.0 x sigma 7)
    for name, core in (("firefly", 3), ("spore", 1)):
        n = 48
        a = np.zeros((n, n), np.float32)
        c0 = n // 2 - core // 2
        a[c0:c0 + core, c0:c0 + core] = 1
        k = a + blur(a, 2) * 2.5 + blur(a, 7) * 2.0
        k = np.clip(tm(k) * 1.0, 0, 1)
        save(Image.fromarray(np.dstack([u8(np.dstack([k] * 3)), np.full((n, n), 255, np.uint8)]), "RGBA"), "fx", f"spark_{name}.png")
    # foreground frame (screen), with the random state right after the sparkles
    st = rnd.getstate()
    with frame(SW, SH, VCX, VCY):
        r0 = random.Random()
        r0.setstate(st)
        p0 = F.foreground(np.zeros((SH, SW, 3), np.float32), r0)
        r1 = random.Random()
        r1.setstate(st)
        p1 = F.foreground(np.ones((SH, SW, 3), np.float32), r1)
    a2 = np.clip(1 - (p1 - p0).mean(-1), 0, 1)
    col = p0 / np.maximum(a2[..., None], 1e-3)
    save(Image.fromarray(np.dstack([u8(tm(col)), u8(a2)]), "RGBA"), "fx", "frame.png")
    # vignette x grain (screen, multiply)
    yy2, xx2 = np.mgrid[0:SH, 0:SW].astype(np.float32)
    v = ((xx2 / SW - 0.5) ** 2 * 1.1 + (yy2 / SH - 0.52) ** 2 * 1.5)
    g = value_noise(SH, SW, 2.0, 91, 2) - 0.5
    mul = (1 - np.clip(v * 0.9, 0, 0.55)) * (1 + g * 0.06)
    save(Image.fromarray(u8(np.dstack([mul] * 3)), "RGB"), "fx", "vignette_grain.png")
    # actor contact shadows (multiply), for sprites that will move
    for name, r in (("shadow_forager", 36), ("shadow_snoutroot", 75)):
        w, h = int(r * 5), int(r * 2.4)
        yy3, xx3 = np.mgrid[0:h, 0:w].astype(np.float32)
        fac = shadow_factor(r, r * 2, r, xx3, yy3)
        save(Image.fromarray(u8(fac), "RGB"), "fx", name + ".png")
    return spark


def lights_json(glows, pods):
    """VF-B's light list (forest_still2.build), in world px. 'attach': moves with the forager's lantern."""
    L = []

    def light(gx, gy, lx, ly, rx, ry, col, power, ht, name, attach=None):
        d = {"name": name, "pool": to_world((gx, gy)), "pos": to_world((lx, ly)), "radius": [rx, ry], "color": col,
             "power": power, "height": ht}
        if attach:
            d["attach"] = attach
            d["pool"] = [round(gx - VCX, 2), round(gy - VCY, 2)]
            d["pos"] = [round(lx - VCX, 2), round(ly - VCY, 2)]
        L.append(d)

    lx, ly = VCX + LANTERN[0], VCY + LANTERN[1]
    light(lx, VCY + 4, lx, ly, 360, 180, "#ffb066", 1.55, 90, "lantern", "forager")
    for i, (gx, gy) in enumerate(glows):
        light(gx, gy, gx, gy - 30, 170, 85, "#4ee6d8", 0.85, 50, f"glowcap_{i}")
    for i, (px_, py_) in enumerate(pods):
        light(px_, py_, px_, py_ - 80, 110, 55, "#ff9a4a", 0.5, 60, f"lantern_pod_{i}")
    mx, my = S(2.8, -5.2)
    light(mx, my, mx, my - 300, 260, 120, "#5ad8e8", 0.42, 160, "mushroom_tree")
    sx_, sy_ = S(-5.0, 0.6)
    light(sx_, sy_, sx_ + 30, sy_ - 60, 120, 60, "#ffb050", 0.45, 40, "shrine_candle")
    wx_, wy_ = S(7.6, -1.2)
    light(wx_, wy_, wx_, wy_ - 120, 200, 90, "#4ee6d8", 0.25, 120, "willow_tips")
    light(lx, VCY + 4, lx, ly, 900, 450, "#ff9a5a", 0.18, 200, "lantern_spill", "forager")
    return L


def export_crown(spec, meta):
    """FS-1 refinement: trees whose sprite is cut at the top get a canopy crown (designs3.tree_crown), drawn as a child of
    the tree. Returns {key, size, foot, anchor} or None; anchor = trunk-top centre relative to the tree's foot (unmirrored)."""
    if spec.cat != "tree":
        return None
    im = Image.open(os.path.join(OUT, "sprites", spec.key + ".png"))
    a = np.asarray(im)[..., 3]
    row = np.nonzero(a[0] > 128)[0]
    if len(row) < 5:
        return None
    x0, x1 = row.min(), row.max()
    tw = float(x1 - x0)
    tx = (x0 + x1) / 2
    w = max(190.0, min(360.0, tw * 5.5))
    ck = "crown_" + spec.key
    sd = sum(ord(ch) for ch in spec.key) * 7 % 997 + 2000
    cm = export_sprite(Spec(ck, lambda: D3.tree_crown(2.0, seed=sd, w=w / 1.0, trunk_w=tw), (0, 0), cat="crown"))
    cm["anchor"] = [round(tx - meta["foot"][0], 2), round(-meta["foot"][1] + 8, 2)]
    return cm


# --------------------------------------------------------------------------- FS-2 collision
BLOCKING = ("tree", "rock", "prop", "landmark")
FOOTPRINT_OVERRIDES = {   # key -> dict(scale=..., rx=..., ry=...) adjustments after checking the F7 view
}


def footprint(key, meta, mirror):
    """Ground footprint of a blocking sprite, auto-derived from its alpha at the foot line: an ellipse (2:1, dimetric)
    for compact props, a capsule polygon for elongated ones (the log). Coordinates relative to the foot, world px."""
    a = np.asarray(Image.open(os.path.join(OUT, "sprites", key + ".png")))[..., 3].astype(np.float32) / 255
    fx, fy = meta["foot"]
    h = a.shape[0]
    y0, y1 = int(max(0, fy - 14)), int(min(h, fy + 2))
    band = a[y0:y1] > 0.5
    cols = np.nonzero(band.any(0))[0]
    if len(cols) == 0:
        return None
    ov = FOOTPRINT_OVERRIDES.get(key, {})
    # elongated props: principal axis of the lower third of the silhouette
    yb = int(max(0, fy - (fy * 0.45)))
    ys, xs = np.nonzero(a[yb:int(fy) + 2] > 0.5)
    if len(xs) > 50:
        pts = np.stack([xs, ys + yb], 1).astype(np.float32)
        c = pts.mean(0)
        ev, evec = np.linalg.eigh(np.cov((pts - c).T))
        if ev[1] > 9 * ev[0] and np.ptp(xs) > 120 and abs(evec[0, 1]) > 0.8:
            ax = evec[:, 1]
            proj = (pts - c) @ ax
            p0, p1 = c + ax * np.percentile(proj, 3), c + ax * np.percentile(proj, 97)
            r = float(np.sqrt(ev[0]) * 1.2 * ov.get("scale", 1.0))
            n = np.array([-ax[1], ax[0]])
            poly = []
            for k in range(9):  # half-circle around p1, then p0
                t = -math.pi / 2 + math.pi * k / 8
                d = ax * math.cos(t) + n * math.sin(t)
                poly.append(p1 + d * np.array([r, r * 0.6]))
            for k in range(9):
                t = math.pi / 2 + math.pi * k / 8
                d = ax * math.cos(t) + n * math.sin(t)
                poly.append(p0 + d * np.array([r, r * 0.6]))
            out = [[round(float(x - fx) * (-1 if mirror else 1), 1), round(float(y - fy), 1)] for x, y in poly]
            return {"type": "polygon", "points": out}
    w = float(cols.max() - cols.min() + 1)
    cx = float((cols.max() + cols.min()) / 2 - fx)
    rx = ov.get("rx", max(8.0, w * 0.5 * 0.75 * ov.get("scale", 1.0)))
    ry = ov.get("ry", rx * 0.5)
    return {"type": "ellipse", "center": [round(cx * (-1 if mirror else 1), 1), -3.0], "radii": [round(rx, 1), round(ry, 1)]}


# ---------------------------------------------------------------------------------------------- FS-4 sorting metadata
FOOT_NOTES = [   # (key prefix, why the foot point is right although the audit's base test flags it)
    ("tree_", "foot = trunk centre on the ground; the roots spread toward the camera below it"),
    ("plant_vine", "soft base: only thin, low-alpha pixels lie below the foot"),
    ("plant_broadleaf_1404", "soft base: only thin, low-alpha pixels lie below the foot"),
    ("log_", "elongated: sorted along its sort_line in strips, not by the foot"),
]
SORT_STRIPS = 4


def annotate(data):
    """FS-4: foot notes, and a sort_line for elongated (capsule-footprint) props: the capsule's axis from end-cap centre
    to end-cap centre, relative to the foot.  The game cuts such a sprite into SORT_STRIPS columns, each sorted at the
    line's y at its centre (clearing_builder.gd)."""
    for s in data["sprites"]:
        for pre, note in FOOT_NOTES:
            if s["key"].startswith(pre):
                s["foot_note"] = note
                break
        fp = s.get("footprint")
        if fp and fp.get("type") == "polygon" and len(fp["points"]) == 18:
            p = fp["points"]
            a = [(p[0][0] + p[8][0]) / 2, (p[0][1] + p[8][1]) / 2]
            b = [(p[9][0] + p[17][0]) / 2, (p[9][1] + p[17][1]) / 2]
            if a[0] > b[0]:
                a, b = b, a
            s["sort_line"] = {"a": [round(a[0], 1), round(a[1], 1)], "b": [round(b[0], 1), round(b[1], 1)],
                              "strips": SORT_STRIPS}
    return data


def main():
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    st = vfb_rng_after_ground()
    print("rng state ready", round(time.time() - t0, 1), flush=True)
    rnd = random.Random()
    rnd.setstate(st)
    specs, glows, pods, plant = placements(rnd)
    after_place = rnd.getstate()
    n_frame = len(specs)
    specs += border_dressing(plant)
    # border_dressing's plants were appended through plant() into the first list object? keep both
    keys = [s.key for s in specs]
    assert len(keys) == len(set(keys)), "duplicate sprite keys"
    print("specs", n_frame, "in frame,", len(specs) - n_frame, "border", flush=True)
    metas = {}
    for i, s in enumerate(specs):
        metas[s.key] = export_sprite(s)
        cr = export_crown(s, metas[s.key])
        if cr:
            metas[s.key] = dict(metas[s.key], crown={k: v for k, v in cr.items() if k != "key"} | {"key": cr["key"]})
        if i % 10 == 0:
            print(f"  sprite {i}/{len(specs)} {s.key}", round(time.time() - t0, 1), flush=True)
    if "--only-sprites" in sys.argv:
        return
    mx, my = S(2.8, -5.2)
    spark = export_fx(after_place, glows, mx, my)
    gg = export_ground(specs)
    lum = hexc("#3e4c80") * 0.86
    data = {
        "_doc": "FS-1 clearing export (tools/art/paintkit/export_forest.py). World px; origin = forager's feet; VF-B screen = world + (960,600).",
        "plate": {"texture": "ground.png", "extra": "ground_extra.png", "pos": [-VCX - OX, -VCY - OY], "size": [PW, PH]},
        "ground_glow": gg,
        "camera": {"center": [0, -60], "limits": [-VCX - OX, -VCY - OY, PW - VCX - OX, PH - VCY - OY]},
        "look": {"ambient": [round(float(v), 4) for v in lum], "dapple_color": "#8aa0e0", "dapple_k": 0.32,
                 "moon_rim_color": "#9ab0f0", "moon_rim_k": 0.55, "emission_k": 0.9, "fog_color": "#26344e", "far_fog_k": 0.45,
                 "glow_k": 1.0, "ground_y_compress": 0.25,
                 "tonemap": "x/(1+0.35x)*1.18"},
        "sprites": [{"key": s.key, "pos": to_world(s.pos), "mirror": s.mirror, "cat": s.cat, "name": s.name,
                     "in_vfb_frame": i < n_frame, **{k: v for k, v in metas[s.key].items() if k != "key"},
                     **({"footprint": footprint(s.key, metas[s.key], s.mirror)} if s.cat in BLOCKING else {})}
                    for i, s in enumerate(specs)],
        "lights": lights_json(glows, pods),
        "walkable": {"_doc": "FS-2: the clearing floor inside VF-B's undergrowth ring (world px); exits arrive with B10",
                     "center": [0, 25], "radii": [840, 375], "points": 64},
        "sparkles": spark,
        "fx": {"mist": {"texture": "fx/mist.png", "scale": 4}, "shafts": {"texture": "fx/shafts.png", "scale": 4},
               "far_fog": "fx/far_fog.png", "frame": "fx/frame.png", "vignette": "fx/vignette_grain.png",
               "shadows": {"player": "fx/shadow_forager.png", "creature": "fx/shadow_snoutroot.png"}},
    }
    annotate(data)
    export_glow_states(data)
    json.dump(data, open(os.path.join(OUT, "clearing_01.json"), "w", encoding="utf-8"), indent=1,
              default=lambda o: o.item() if hasattr(o, "item") else str(o))
    print("done", round(time.time() - t0, 1))


if __name__ == "__main__":
    if "--glowcaps" in sys.argv:          # FS-5: (re)export the glowcap clusters and their pick states into the existing JSON
        path = os.path.join(OUT, "clearing_01.json")
        json.dump(export_glow_states(json.load(open(path, encoding="utf-8"))), open(path, "w", encoding="utf-8"), indent=1)
        sys.exit(0)
    if "--annotate" in sys.argv:          # FS-4: add sorting metadata to the existing clearing JSON, no repaint
        path = os.path.join(OUT, "clearing_01.json")
        json.dump(annotate(json.load(open(path, encoding="utf-8"))), open(path, "w", encoding="utf-8"), indent=1)
        sys.exit(0)
    main()
