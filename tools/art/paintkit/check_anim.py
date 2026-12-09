"""Quick offline checks of the forager's exported sheets: seconds, no Godot.

    python tools/art/paintkit/check_anim.py

Checks (PASS / FAIL per line, exit code 1 on any failure):
  sheets   every sheet's PNG width = frames x frame width, and its _n/_e/_g maps exist
  seams    idle frame 0 and the last frame of every settle entry are pixel-identical to the view's still
  edges    no frame's art is cut off at the top or bottom of the canvas (alpha > 0.05 on the edge row)
  slide    planted-boot slide for walk and run in all 8 directions, sampled at 240 Hz with the same distance-driven
           frame choice ForagerAnim uses (speeds from PlayerTuning); limit 2 px
  blinks   S/SE/E have half + closed eyes for every idle frame; NE/N none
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
    for kind in ("walk", "run", "idle", "settle"):
        for v in VIEWS:
            m = meta(kind, v)
            im = Image.open(os.path.join(ANIM, kind, m["key"] + ".png"))
            if im.size != (m["frame_size"][0] * m["frames"], m["frame_size"][1]):
                bad.append("%s %s size" % (kind, v))
            for suf in ("_n", "_e", "_g"):
                if not os.path.exists(os.path.join(ANIM, kind, m["key"] + suf + ".png")):
                    bad.append("%s %s %s missing" % (kind, v, suf))
    report(not bad, "sheets: 20 sets consistent with their JSON" + ("  " + ", ".join(bad) if bad else ""))


def check_seams():
    foot = json.load(open(os.path.join(ANIM, "views", "views.json")))["foot"]
    bad = []
    for v in VIEWS:
        st = np.asarray(Image.open(os.path.join(ANIM, "views", "char_forager_%s.png" % v)))
        for kind in ("idle", "settle"):
            m = meta(kind, v)
            sh = sheet(kind, m)
            idx = [0] if kind == "idle" else [(e + 1) * m["frames_per_entry"] - 1 for e in range(len(m["entries"]))]
            dx, dy = round(foot[0] - m["foot"][0]), round(foot[1] - m["foot"][1])
            fw, fh = m["frame_size"]
            for i in idx:
                if not np.array_equal(frame(sh, m, i), st[dy:dy + fh, dx:dx + fw]):
                    bad.append("%s %s f%d" % (kind, v, i))
    report(not bad, "seams: idle frame 0 and every settle end match the stills" + ("  " + ", ".join(bad) if bad else ""))


def check_edges():
    bad = []
    for kind in ("walk", "run", "idle", "settle"):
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


if __name__ == "__main__":
    for fn in (check_sheets, check_seams, check_edges, check_slide, check_blinks):
        fn()
    print("ALL PASS" if fails == 0 else "%d FAILED" % fails)
    sys.exit(1 if fails else 0)
