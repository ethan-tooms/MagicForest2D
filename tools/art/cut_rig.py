"""Cut a character rig part sheet into clean transparent part PNGs, driven by a small cut spec.

    python tools/art/cut_rig.py <sheet.png> <spec.json> <out_dir>

The sheet: parts painted apart on a flat dark background (prompts 49-53 in docs/art/ASSET_PROMPTS.md).
The spec (one per character, tools/art/rig_cuts/<name>.json) lists each part:

    {"name": "arm_l", "box": [x0, y0, x1, y1],        sheet pixels to look in
     "pick": "largest" | "all" | [x, y],              which connected piece in the box (default largest)
     "scale": 0.83,                                   bake a scale (so every part shares one pixel density)
     "keep": [[x, y], ...],                           only keep inside this polygon (sheet px)
     "erase": [[[x, y], ...], ...],                   remove inside these polygons
     "stroke": 3,                                     paint the art's outline colour along edges made by keep/erase
     "hue": [lo, hi],                                 only keep this hue range (degrees) plus dark outline next to it
     "not": ["other_part"],                           remove another part's pixels (e.g. the face minus the hood)
     "bleed": 6,                                      grow solid colour this far under where the part is hidden
     "flip": true,                                    mirror left-right
     "ink": [r, g, b, tol],                           keep only what this outline colour encloses (drops glow halos)
     "hole": {"seed": [x, y], "keep": poly},          with "hue": cut out the opening the hue part wraps (a hood's
                                                      face hole), flooding from seed; "from_hole": "hood" keeps it
     "clean": true,                                   keep only the largest solid piece
     "fill": true,                                    fill holes left inside the kept mask
     "lids": {...}}                                   derive eyelid overlays (see _lids)

Background = median of the sheet border; alpha ramps with colour distance from it, the background is un-mixed
from soft edge pixels (no navy halo), and anything enclosed by an object's outline is made solid.
Writes <name>.png (trimmed, 2 px pad) and parts.json: {name: {"size", "origin" (sheet px of the png's
top-left before scaling), "scale"}} so pivots can be read back to sheet positions.
"""
import json, os, sys, colorsys
from collections import deque
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

T0, T1 = 8.0, 26.0
PAD = 2


def grow(b, n, op=np.logical_or):
    for _ in range(n):
        g = b.copy()
        g[1:] = op(g[1:], b[:-1]); g[:-1] = op(g[:-1], b[1:]); g[:, 1:] = op(g[:, 1:], b[:, :-1]); g[:, :-1] = op(g[:, :-1], b[:, 1:])
        b = g
    return b


def poly_mask(shape, poly, off):
    m = Image.new("L", (shape[1], shape[0]), 0)
    ImageDraw.Draw(m).polygon([(x - off[0], y - off[1]) for x, y in poly], fill=255)
    return np.asarray(m) > 127


def components(mask):
    h, w = mask.shape
    lab = np.zeros((h, w), np.int32)
    sizes = [0]
    for y in range(h):
        row = mask[y]
        for x in np.nonzero(row & (lab[y] == 0))[0]:
            if lab[y, x]:
                continue
            n = len(sizes); sizes.append(0)
            q = deque([(y, x)]); lab[y, x] = n
            while q:
                cy, cx = q.popleft(); sizes[n] += 1
                for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                    if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not lab[ny, nx]:
                        lab[ny, nx] = n; q.append((ny, nx))
    return lab, sizes


def fill_holes(mask):
    p = np.pad(mask, 1)
    m = Image.fromarray((p * 255).astype(np.uint8)).copy()
    ImageDraw.floodfill(m, (0, 0), 128, thresh=0)
    return (np.asarray(m) != 128)[1:-1, 1:-1]


def hue_mask(rgb, lo, hi):
    f = rgb / 255.0
    mx, mn = f.max(axis=2), f.min(axis=2)
    d = np.maximum(mx - mn, 1e-6)
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    s = (mx - mn) / np.maximum(mx, 1e-6)
    inr = (h >= lo) & (h <= hi) if lo <= hi else (h >= lo) | (h <= hi)
    tinted = inr & (s > 0.2) & (mx > 0.16)
    other = (~inr) & (s > 0.3) & (mx > 0.22)              # clearly another colour (skin, hair, scarf, leaves)
    return tinted, other


def bleed(rgb, alpha, n):
    """Grow opaque colour n px outward (nearest-neighbour), for parts that sit under another part."""
    rgb = rgb.copy(); a = alpha.copy()
    solid = a > 0.9
    for _ in range(n):
        g = grow(solid, 1)
        new = g & ~solid
        acc = np.zeros_like(rgb); cnt = np.zeros(a.shape)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            src = np.roll(np.roll(solid, dy, 0), dx, 1)
            col = np.roll(np.roll(rgb, dy, 0), dx, 1)
            take = new & src
            acc[take] += col[take]; cnt[take] += 1
        ok = new & (cnt > 0)
        rgb[ok] = acc[ok] / cnt[ok][:, None]
        a[ok] = 1.0
        solid = solid | ok
    return rgb, a


def main():
    src, spec_path, out = sys.argv[1], sys.argv[2], sys.argv[3]
    spec = json.load(open(spec_path))
    os.makedirs(out, exist_ok=True)
    im = np.asarray(Image.open(src).convert("RGB")).astype(np.float32)
    H, W, _ = im.shape
    border = np.concatenate([im[:6].reshape(-1, 3), im[-6:].reshape(-1, 3), im[:, :6].reshape(-1, 3), im[:, -6:].reshape(-1, 3)])
    bg = np.median(border, axis=0)
    t0, t1 = spec.get("t0", T0), spec.get("t1", T1)
    dist = np.sqrt(((im - bg) ** 2).sum(axis=2))
    alpha = np.clip((dist - t0) / (t1 - t0), 0, 1)
    inside = fill_holes(grow(alpha > 0.5, 1))
    inside = grow(inside, 1, np.logical_and) & (dist > 5)  # enclosed dark shading turns solid; a loop's bare background stays clear
    alpha = np.maximum(alpha, inside.astype(np.float32))
    a3 = np.maximum(alpha, 1e-3)[..., None]
    rgb = np.clip((im - (1 - a3) * bg) / a3, 0, 255)
    outline = np.array(spec.get("outline", [16, 6, 28]), np.float32)

    masks = {}            # name -> (full-sheet bool mask) for "not"
    meta = {}
    for p in spec["parts"]:
        name = p["name"]
        x0, y0, x1, y1 = p["box"]
        a = alpha[y0:y1, x0:x1].copy()
        c = rgb[y0:y1, x0:x1].copy()
        solid = a > 0.5
        pick = p.get("pick", "largest")
        if pick != "all":
            lab, sizes = components(solid)
            if pick == "largest":
                n = int(np.argmax(sizes[1:])) + 1
            else:
                n = lab[pick[1] - y0, pick[0] - x0]
                assert n, f"{name}: seed point is background"
            keep = grow(lab == n, 2) & (a > 0)
            a = a * keep
        m = a > 0
        if "ink" in p:
            # glowing props: keep the ink and warm paint (r > b) and what they enclose; the cool glow halo goes
            ink = np.sqrt(((c - np.array(p["ink"][:3], np.float32)) ** 2).sum(axis=2)) < p["ink"][3]
            ring = (ink | (c[..., 0] > c[..., 2] + 8)) & (a > 0.5)
            lab, sizes = components(ring)
            ring = lab == int(np.argmax(sizes[1:])) + 1
            m = m & fill_holes(grow(ring, 1)) & ~((c[..., 2] > c[..., 0] + 20) & ~ink)
        if "hue" in p:
            tinted, other = hue_mask(c, *p["hue"])
            core = grow(grow(tinted, 3), 3, np.logical_and)       # close small gaps (not holes: a hood keeps its face hole)
            if p.get("hue_largest", True):                        # drop stray specks of the hue elsewhere in the box
                lab, sizes = components(core)
                core = lab == int(np.argmax(sizes[1:])) + 1
            band = grow(core, p.get("band", 3)) & ~other
            m = m & band
            if "hole" in p:
                # the opening the hue part wraps (a hood's face hole): flood from the seed through everything that
                # isn't the hue, inside the hole polygon. The hole is cut from this part and kept for "from_hole".
                hk = poly_mask(a.shape, p["hole"]["keep"], (x0, y0))
                free = (~grow(grow(tinted, 1), 1, np.logical_and)) & hk   # barely closed: thin hair strands stay in the hole
                sx, sy = p["hole"]["seed"][0] - x0, p["hole"]["seed"][1] - y0
                lab, _ = components(free)
                hole = lab == lab[sy, sx]
                m = m & ~hole
                full = np.zeros((H, W), bool); full[y0:y1, x0:x1] = hole
                masks[name + ".hole"] = full
        cutzone = np.zeros_like(m)
        if "keep" in p:
            k = poly_mask(a.shape, p["keep"], (x0, y0))
            cutzone |= m & ~k
            m = m & k
        for e in p.get("erase", []):
            k = poly_mask(a.shape, e, (x0, y0))
            cutzone |= m & k
            m = m & ~k
        if "from_hole" in p:
            m = m & masks[p["from_hole"] + ".hole"][y0:y1, x0:x1]
        for other in p.get("not", []):
            om = masks[other][y0:y1, x0:x1]
            cutzone |= m & om
            m = m & ~om
        if p.get("fill"):
            m = fill_holes(m) & (a > 0)
        a = a * m
        if p.get("clean"):
            lab, sizes = components(a > 0.5)
            a = a * (grow(lab == int(np.argmax(sizes[1:])) + 1, 1))
        if p.get("stroke") and cutzone.any():
            # an outline where the cut went through painted art, matching the sheet's ink line
            near = grow(cutzone, p["stroke"]) & (a > 0.5)
            c[near] = outline
        full = np.zeros((H, W), bool); full[y0:y1, x0:x1] = a > 0.5
        masks[name] = full
        if p.get("bleed"):
            c, a = bleed(c, a, p["bleed"])
        rgba = np.dstack([c, a * 255]).clip(0, 255).astype(np.uint8)
        img = Image.fromarray(rgba)
        _save(img, out, name, (x0, y0), p, meta)
        for lid_name, lid in p.get("lids", {}).items():
            _save(_lids(img, lid), out, lid_name, (x0, y0), p, meta, base=name)
    json.dump(meta, open(os.path.join(out, "parts.json"), "w"), indent=1)
    print(len(meta), "parts ->", out)
    for k, v in meta.items():
        print(" ", k, v["size"], "origin", v["origin"], "scale", v["scale"])


def _save(img, out, name, off, p, meta, base=None):
    """Trim to the alpha box (+PAD), bake scale and flip, save and record. A lid overlay keeps its base's box."""
    key = base or name
    if base is None:
        bb = img.getchannel("A").getbbox()
        _save.boxes[key] = bb
    bb = _save.boxes[key]
    bx = (max(bb[0] - PAD, 0), max(bb[1] - PAD, 0), min(bb[2] + PAD, img.width), min(bb[3] + PAD, img.height))
    img = img.crop(bx)
    s = p.get("scale", 1.0)
    if s != 1.0:
        # premultiply so soft edges don't pick up black when filtered
        arr = np.asarray(img).astype(np.float32)
        pm = arr.copy(); pm[..., :3] *= arr[..., 3:4] / 255
        r = Image.fromarray(pm.clip(0, 255).astype(np.uint8)).resize((round(img.width * s), round(img.height * s)), Image.LANCZOS)
        ra = np.asarray(r).astype(np.float32)
        ra[..., :3] = np.where(ra[..., 3:4] > 0, ra[..., :3] * 255 / np.maximum(ra[..., 3:4], 1), 0)
        img = Image.fromarray(ra.clip(0, 255).astype(np.uint8))
    if p.get("flip"):
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    img.save(os.path.join(out, name + ".png"))
    meta[name] = {"size": [img.width, img.height], "origin": [off[0] + bx[0], off[1] + bx[1]], "scale": s,
                  "flip": bool(p.get("flip", False))}


_save.boxes = {}


def _lids(img, lid):
    """An eyelid overlay the size of the face image: skin painted over each eye with an ink lid line.
    lid = {"eyes": [[cx, cy, rx, ry], ...] (px in the part box), "skin": [r,g,b] or omitted (sampled below the eye),
           "style": "closed" (a soft downward lid) | "half" (mid-blink) | "happy" (an upward ^ arc), "line": [r,g,b], "width": 3}"""
    W, H = img.size
    over = Image.new("RGBA", (W * 4, H * 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    src = np.asarray(img).astype(np.float32)
    line = tuple(lid.get("line", [52, 26, 24])) + (255,)
    lw = int(lid.get("width", 3) * 4)
    for cx, cy, rx, ry in lid["eyes"]:
        if "skin" in lid and lid.get("sample") is False:
            skin = tuple(lid["skin"])
        else:
            # the skin right around this eye (shading differs side to side): a ring just outside it, ink and blush out
            yy, xx = np.mgrid[0:H, 0:W]
            r = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
            ring = (r > 1.45) & (r < 2.6) & (yy > cy - ry * 0.6) & (src[..., 3] > 200)
            px = src[ring][:, :3]
            lum = px @ np.array([0.3, 0.59, 0.11])
            px = px[(lum > 150) & (px[:, 0] - px[:, 2] < 110)]
            skin = tuple(int(v) for v in np.median(px, axis=0)) if len(px) else tuple(lid.get("skin", [230, 170, 145]))
        S = 4
        # a soft-edged skin patch, so no disc outline shows against the painted shading
        m = Image.new("L", over.size, 0)
        ImageDraw.Draw(m).ellipse([(cx - rx * 1.12) * S, (cy - ry * 1.12) * S, (cx + rx * 1.12) * S, (cy + ry * 1.12) * S], fill=255)
        m = m.filter(ImageFilter.GaussianBlur(S * 1.2))
        m = m.point(lambda v: min(255, v * 2))
        style = lid.get("style", "closed")
        if style == "half":
            # the upper lid halfway down: skin over the top of the eye, the lid's ink line across the middle
            ImageDraw.Draw(m).rectangle([0, (cy + ry * 0.05) * S, over.width, over.height], fill=0)
            over.alpha_composite(_tint(over.size, skin, m))
            d = ImageDraw.Draw(over)
            d.arc([(cx - rx * 1.02) * S, (cy - ry * 0.75) * S, (cx + rx * 1.02) * S, (cy + ry * 0.12) * S], 10, 170, fill=line, width=lw)
            continue
        over.alpha_composite(_tint(over.size, skin, m))
        d = ImageDraw.Draw(over)
        if style == "happy":
            d.arc([(cx - rx) * S, (cy - ry * 0.35) * S, (cx + rx) * S, (cy + ry * 1.25) * S], 200, 340, fill=line, width=lw)
        else:
            d.arc([(cx - rx * 1.05) * S, (cy - ry * 0.9) * S, (cx + rx * 1.05) * S, (cy + ry * 0.55) * S], 20, 160, fill=line, width=lw)
    over = over.resize((W, H), Image.LANCZOS)
    return over


def _tint(size, rgb, mask):
    layer = Image.new("RGBA", size, tuple(rgb) + (0,))
    layer.putalpha(mask)
    return layer


if __name__ == "__main__":
    main()
