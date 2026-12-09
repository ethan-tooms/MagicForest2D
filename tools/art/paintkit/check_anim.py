"""Quick offline checks of the forager's exported sheets: seconds, no Godot.

    python tools/art/paintkit/check_anim.py

Checks (PASS / FAIL per line, exit code 1 on any failure):
  sheets   every sheet's PNG width = frames x frame width, and its _n/_e/_g maps exist
  seams    idle frame 0 and the last frame of every settle entry are pixel-identical to the view's still
  edges    no frame's art is cut off at the top or bottom of the canvas (alpha > 0.05 on the edge row)
  slide    planted-boot slide for walk and run in all 8 directions, sampled at 240 Hz with the same distance-driven
           frame choice ForagerAnim uses (speeds from PlayerTuning); limit 2 px
  blinks   S/SE/E have half + closed eyes for every idle frame; NE/N none
  harvest  (FS-5) 16 frames per view, last frame = the still, boots planted (pose offsets 0), the hand point on her
           mitten, the held cap only between the pop and the drop
  glowcaps (FS-5) every cluster has n + 1 pick states; in state k the k picked caps are gone (low alpha at the cap)
           and their stubs are there (alpha at the stem foot)
The game probe (godot --path game -- --fs3b3 --quick) covers what this can't: state switching, blinks over time, fps.
"""
from __future__ import annotations

import json
import math
import os
import re
import sys

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
ANIM = os.path.join(ROOT, "game", "assets", "forest", "clearing_01", "anim")
VIEWS = ["s", "se", "e", "ne", "n"]
DIRS = {"s": (0, 1), "n": (0, -1), "e": (1, 0), "w": (-1, 0), "se": (.7071, .7071), "nw": (-.7071, -.7071),
        "ne": (.7071, -.7071), "sw": (-.7071, .7071)}
VIEW_OF = {"s": "s", "n": "n", "e": "e", "w": "e", "se": "se", "nw": "ne", "ne": "ne", "sw": "se"}
VIEW_OF["nw"] = "ne"
SLIDE_LIMIT = 2.0
fails = 0


def report(ok, what):
    global fails
    fails += 0 if ok else 1
    print(("PASS  " if ok else "FAIL  ") + what)


def tuning():
    src = open(os.path.join(ROOT, "game", "scripts", "forest", "player_tuning.gd"), encoding="utf-8").read()
    get = lambda k: float(re.search(r"var %s := ([0-9.]+)" % k, src).group(1))
    t = {"walk": get("walk_speed"), "run": get("run_speed"), "vf": get("vertical_factor")}
    tres = os.path.join(ROOT, "game", "data", "player_tuning.tres")
    if os.path.exists(tres):                                  # saved F6 values override the defaults
        s = open(tres, encoding="utf-8").read()
        for k, key in (("walk", "walk_speed"), ("run", "run_speed"), ("vf", "vertical_factor")):
            m = re.search(r"^%s = ([0-9.]+)" % key, s, re.M)
            if m:
                t[k] = float(m.group(1))
    return t


def meta(kind, v):
    if kind == "walk":
        w = json.load(open(os.path.join(ANIM, "walk", "walk.json")))
        m = dict(w["views"][v])
        m["cycle_ground_px"] = w["cycle_ground_px"]
        return m
    m = json.load(open(os.path.join(ANIM, kind, v + ".json")))
    if kind == "run":
        m["contact"] = m["contacts"]
    return m


def sheet(kind, m):
    return np.asarray(Image.open(os.path.join(ANIM, kind, m["key"] + ".png")))


def frame(sh, m, i):
    fw = m["frame_size"][0]
    return sh[:, i * fw:(i + 1) * fw]


def check_sheets():
    bad = []
    for kind in ("walk", "run", "idle", "settle", "harvest"):
        for v in VIEWS:
            m = meta(kind, v)
            im = Image.open(os.path.join(ANIM, kind, m["key"] + ".png"))
            if im.size != (m["frame_size"][0] * m["frames"], m["frame_size"][1]):
                bad.append("%s %s size" % (kind, v))
            for suf in ("_n", "_e", "_g"):
                if not os.path.exists(os.path.join(ANIM, kind, m["key"] + suf + ".png")):
                    bad.append("%s %s %s missing" % (kind, v, suf))
    report(not bad, "sheets: 25 sets consistent with their JSON" + ("  " + ", ".join(bad) if bad else ""))


def check_seams():
    foot = json.load(open(os.path.join(ANIM, "views", "views.json")))["foot"]
    bad = []
    for v in VIEWS:
        st = np.asarray(Image.open(os.path.join(ANIM, "views", "char_forager_%s.png" % v)))
        for kind in ("idle", "settle", "harvest"):
            m = meta(kind, v)
            sh = sheet(kind, m)
            idx = [0] if kind == "idle" else ([m["frames"] - 1] if kind == "harvest" else
                                              [(e + 1) * m["frames_per_entry"] - 1 for e in range(len(m["entries"]))])
            dx, dy = round(foot[0] - m["foot"][0]), round(foot[1] - m["foot"][1])
            fw, fh = m["frame_size"]
            for i in idx:
                if not np.array_equal(frame(sh, m, i), st[dy:dy + fh, dx:dx + fw]):
                    bad.append("%s %s f%d" % (kind, v, i))
    report(not bad, "seams: idle frame 0, every settle end and the harvest end match the stills" + ("  " + ", ".join(bad) if bad else ""))


def check_edges():
    bad = []
    for kind in ("walk", "run", "idle", "settle", "harvest"):
        for v in VIEWS:
            m = meta(kind, v)
            a = sheet(kind, m)[..., 3]
            if a[0].max() > 13 or a[-1].max() > 13:
                bad.append("%s %s" % (kind, v))
    report(not bad, "edges: no art cut off at the top or bottom" + ("  " + ", ".join(bad) if bad else ""))


def slide(kind, d, t):
    """Max planted-boot slide (screen px) over 3 cycles at full speed in direction d, sampled at 240 Hz (an upper bound
    for any real frame rate)."""
    m = meta(kind, VIEW_OF[d])
    speed = t[kind]
    gx, gy = DIRS[d]
    vel = (gx * speed, gy * speed * t["vf"])
    mirror = -1.0 if d in ("w", "sw", "nw") else 1.0
    n, cyc = m["frames"], m["cycle_ground_px"]
    pos, phase, dt = [0.0, 0.0], 0.0, 1 / 240
    seg, segb, worst = [], -1, 0.0
    for _ in range(int(3 * cyc / speed / dt)):
        pos[0] += vel[0] * dt
        pos[1] += vel[1] * dt
        phase = (phase + speed * dt / cyc) % 1.0
        f = int(phase * n) % n
        c = m["contact"][f]
        b = 0 if c[0] and not c[1] else (1 if c[1] and not c[0] else -1)
        if b != segb:
            if segb >= 0 and len(seg) >= 8:
                xs, ys = zip(*seg)
                worst = max(worst, math.hypot(max(xs) - min(xs), max(ys) - min(ys)))
            seg, segb = [], b
        if b >= 0:
            bo = m["boots"][f][b]
            seg.append((pos[0] + bo[0] * mirror, pos[1] + bo[1]))
    return worst


def check_slide():
    t = tuning()
    for kind in ("walk", "run"):
        res = {d: slide(kind, d, t) for d in DIRS}
        w = max(res.values())
        report(w <= SLIDE_LIMIT, "slide %s: worst %.2f px (%s)" % (
            kind, w, " ".join("%s %.2f" % (d.upper(), x) for d, x in res.items())))


def check_blinks():
    bad = []
    for v in VIEWS:
        m = meta("idle", v)
        want = m["loop_frames"] if v in ("s", "se", "e") else 0
        if len(m["blink"]) != want or m["frames"] != m["loop_frames"] * (3 if want else 1):
            bad.append(v)
    report(not bad, "blinks: half + closed eyes for every idle frame in S/SE/E" + ("  " + ", ".join(bad) if bad else ""))


def check_harvest():
    bad = []
    for v in VIEWS:
        m = meta("harvest", v)
        if m["frames"] != 16 or len(m["hand"]) != 16 or len(m["held"]) != 16:
            bad.append("%s frames" % v)
            continue
        if any(abs(c) > 1e-6 for fr in m["boots"] for b in fr for c in b):
            bad.append("%s boots move" % v)
        sh = sheet("harvest", m)
        for i in range(16):
            a = frame(sh, m, i)[..., 3]
            x, y = int(round(m["foot"][0] + m["hand"][i][0])), int(round(m["foot"][1] + m["hand"][i][1]))
            if not (0 <= y < a.shape[0] and 0 <= x < a.shape[1]) or a[max(0, y - 2):y + 3, max(0, x - 2):x + 3].max() < 128:
                bad.append("%s f%d hand off her" % (v, i))
        held = [i for i, h in enumerate(m["held"]) if h > 0]
        if held != list(range(m["pop_frame"], m["drop_frame"])):
            bad.append("%s held %s" % (v, held))
    report(not bad, "harvest: 5 views x 16 frames, boots planted, hand on the mitten, cap held pop..drop"
           + ("  " + ", ".join(bad) if bad else ""))


def check_glowcaps():
    cl = json.load(open(os.path.join(ROOT, "game", "assets", "forest", "clearing_01", "clearing_01.json")))
    sp = os.path.join(ROOT, "game", "assets", "forest", "clearing_01", "sprites")
    bad, n = [], 0
    for s in cl["sprites"]:
        if "pick" not in s:
            continue
        pk = s["pick"]
        caps, states = pk["caps"], pk["states"]
        n += 1
        if len(states) != len(caps) + 1 or abs(sum(c["share"] for c in caps) - 1.0) > 1e-3:
            bad.append(s["key"] + " states/shares")
            continue
        mir = -1 if s["mirror"] else 1
        for k, st in enumerate(states):
            a = np.asarray(Image.open(os.path.join(sp, st["key"] + ".png")))[..., 3]
            def at(w, a=a, st=st):
                y, x = int(round(st["foot"][1] + w[1] - s["pos"][1])), int(round(st["foot"][0] + (w[0] - s["pos"][0]) * mir))
                return a[y, x] if 0 <= y < a.shape[0] and 0 <= x < a.shape[1] else 0   # outside the trimmed sprite
            for j, c in enumerate(caps):
                cap_a, foot_a = at(c["cap"]), at((c["foot"][0], c["foot"][1] - 2))
                if foot_a < 128:
                    bad.append("%s s%d cap%d: no stem/stub at the foot" % (s["key"], k, j))
                if j < k and c["radius"] > 6 and cap_a > 200 and abs(c["cap"][1] - c["foot"][1]) > 12:
                    bad.append("%s s%d cap%d: still there" % (s["key"], k, j))
                if j >= k and cap_a < 128:
                    bad.append("%s s%d cap%d: missing" % (s["key"], k, j))
    report(not bad and n == 3, "glowcaps: %d clusters, every pick state removes exactly the picked caps" % n
           + ("  " + ", ".join(bad[:6]) if bad else ""))


def check_snoutroot():
    """FS-7: snoutroot sheets match the JSON, idle W frame 0 is the approved still, nothing clipped at the frame edges"""
    d = os.path.join(ANIM, "snoutroot")
    m = json.load(open(os.path.join(d, "snoutroot.json")))
    fw, fh = m["frame"]
    bad, clip = [], []
    for kind, km in m["kinds"].items():
        for v in m["views"]:
            for suf in ("", "_n"):
                im = Image.open(os.path.join(d, f"{kind}_{v}{suf}.png"))
                if im.size != (fw * km["frames"], fh):
                    bad.append(f"{kind}_{v}{suf} {im.size}")
            a = np.asarray(Image.open(os.path.join(d, f"{kind}_{v}.png")))[..., 3]
            for i in range(km["frames"]):
                f = a[:, i * fw:(i + 1) * fw]
                if max(f[0].max(), f[:, 0].max(), f[:, -1].max()) > 25 or (kind not in ("burrow", "emerge") and f[-1].max() > 25):
                    clip.append(f"{kind}_{v}#{i}")
    report(not bad, "snoutroot sheets: sizes match snoutroot.json" + ("  " + ", ".join(bad[:6]) if bad else ""))
    report(not clip, "snoutroot frames: nothing touches the frame edge" + ("  " + ", ".join(clip[:8]) if clip else ""))
    still = np.asarray(Image.open(os.path.join(ROOT, "game", "assets", "forest", "clearing_01", "sprites",
                                               "creature_snoutroot_idle.png")), np.float32)
    js = json.load(open(os.path.join(ROOT, "game", "assets", "forest", "clearing_01", "clearing_01.json")))
    sf = [s_["foot"] for s_ in js["sprites"] if s_["cat"] == "creature"][0]
    f0 = np.asarray(Image.open(os.path.join(d, "idle_W.png")), np.float32)[:, :fw]
    ox, oy = round(m["views"]["W"]["foot"][0] - sf[0]), round(m["views"]["W"]["foot"][1] - sf[1])
    crop = f0[oy:oy + still.shape[0], ox:ox + still.shape[1]]
    diff = np.abs(crop - still).max() if crop.shape == still.shape else 999
    # frame 0 is the approved design on the animation canvas (re-grained, as the forager's stills were); the design
    # itself is checked pixel-exact by snoutroot_rig.py --check.  Here: same shape and values, within the grain.
    a0 = crop[..., 3] > 128
    a1 = still[..., 3] > 128
    iou = (a0 & a1).sum() / max(1, (a0 | a1).sum()) if crop.shape == still.shape else 0
    md = np.abs(crop[..., :3] - still[..., :3])[a0 & a1].mean() if crop.shape == still.shape else 999
    report(iou > 0.97 and md < 14, "snoutroot idle W frame 0 matches the approved still (silhouette overlap %.3f, mean colour diff %.1f/255)" % (iou, md))


if __name__ == "__main__":
    for fn in (check_sheets, check_seams, check_edges, check_slide, check_blinks, check_harvest, check_glowcaps,
               check_snoutroot):
        fn()
    print("ALL PASS" if fails == 0 else "%d FAILED" % fails)
    sys.exit(1 if fails else 0)
