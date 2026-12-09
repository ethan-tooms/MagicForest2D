"""Side-by-side comparison of Gloamjaw and Moonroot Deep designs 1-5 (docs/run/r1/versions -> docs/run/r1/compare_*.png)."""
import os

from PIL import Image, ImageDraw

V = os.path.join(os.path.dirname(__file__), "..", "..", "..", "docs", "run", "r1", "versions")
OUT = os.path.join(V, "..")
NOTES = {
    1: "design 1: first pass (cartoon)",
    2: "design 2: research 1 - real anatomy, function, radiating roots",
    3: "design 3: research 2 - detail where the eye goes, den foreshadows",
    4: "design 4: research 3 - lure tail, moon marks, story cairn, chiaroscuro",
    5: "design 5: research 4 - warm lantern vs cool moon, night shadows merge",
}


def creatures():
    rows = []
    for n in range(1, 6):
        p = os.path.join(V, f"gloamjaw_d{n}.png")
        if os.path.exists(p):
            im = Image.open(p).convert("RGB")
            im = im.crop((0, 0, int(im.width * 0.7), im.height))      # the three states, without silhouette/scale panels
            k = 1800 / im.width
            rows.append((n, im.resize((1800, int(im.height * k)), Image.LANCZOS)))
    H = sum(r.height + 30 for _, r in rows)
    sheet = Image.new("RGB", (1800, H), (20, 22, 30))
    d = ImageDraw.Draw(sheet)
    y = 0
    for n, r in rows:
        d.text((8, y + 8), NOTES[n], fill=(220, 225, 240))
        sheet.paste(r, (0, y + 30))
        y += r.height + 30
    sheet.save(os.path.join(OUT, "compare_gloamjaw.png"))


def deeps():
    ims = []
    for n in range(1, 6):
        p = os.path.join(V, f"deep_d{n}.png")
        if os.path.exists(p):
            ims.append((n, Image.open(p).convert("RGB").resize((960, 540), Image.LANCZOS)))
    cols = 2
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 960, rows * 570), (20, 22, 30))
    d = ImageDraw.Draw(sheet)
    for i, (n, im) in enumerate(ims):
        x, y = (i % cols) * 960, (i // cols) * 570
        d.text((x + 8, y + 8), NOTES[n], fill=(220, 225, 240))
        sheet.paste(im, (x, y + 30))
    sheet.save(os.path.join(OUT, "compare_deep.png"))


if __name__ == "__main__":
    creatures()
    deeps()
