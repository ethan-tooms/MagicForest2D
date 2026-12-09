"""FS-3a: the forager's front (S) walk cycle as poses for forager_rig.

Walking toward the camera.  A planted boot must stay fixed on the ground while the sprite moves down the screen,
so in sprite space the planted boot travels *up* by the step's screen length during contact.

Units: Paintkit design units.  In game one unit = PX_PER_UNIT screen px (1x export).
"""
from __future__ import annotations

import math

import forager_rig as R

PX_PER_UNIT = 130 / 242.0          # forest_still.CHAR_SCALE: 1x screen px per design unit
VERTICAL_FACTOR = 0.5              # FS-2: screen-vertical speed = ground speed x 0.5
FRAMES = 8                         # per cycle (two steps)
STEP_GROUND_PX = 30.0              # one step along the ground, screen-horizontal-equivalent px (tunable)
CONTACT = 0.56                     # fraction of the cycle a boot is planted (walk: > 0.5 = double support)
LIFT = 7.0                         # boot lift at mid-swing (units)


def step_units():
    """Screen-vertical distance the planted boot travels in one contact phase, in design units."""
    return STEP_GROUND_PX * VERTICAL_FACTOR / PX_PER_UNIT * (CONTACT * 2.0)


def cycle_ground_px():
    return STEP_GROUND_PX * 2.0


def _ease(u):
    return u * u * (3 - 2 * u)


def foot(phi):
    """Boot offset (dx, dy) at cycle phase phi (0 = heel strike at the front)."""
    D = step_units()
    phi %= 1.0
    if phi < CONTACT:                       # planted: moves up at constant speed (ground-locked)
        return (0.0, D / 2 - D * (phi / CONTACT))
    u = (phi - CONTACT) / (1 - CONTACT)     # swing: comes forward (down) and lifts
    return (0.0, -D / 2 + D * _ease(u) - LIFT * math.sin(math.pi * u))


def walk_pose(phi):
    """Full pose at phase phi.  Foot 1 (image-right, her left) leads by half a cycle."""
    s2 = math.sin(2 * math.pi * phi)
    c4 = math.cos(4 * math.pi * phi)
    lag = lambda f, d: f(2 * math.pi * phi - d)
    f0, f1 = foot(phi), foot(phi + 0.5)
    swing1 = 1.0 if (phi + 0.5) % 1.0 >= CONTACT else 0.0
    swing0 = 1.0 if phi % 1.0 >= CONTACT else 0.0
    return R.pose(
        bob=3.2 * c4,                                     # low at heel strike, high at mid-stance
        foot0=f0, foot1=f1,
        bhand=(-1.2 * s2, 4.0 * s2),                      # her right hand comes forward with her left foot
        fhand=(0.8 * s2, -2.5 * s2),
        pole_rot=-0.05 * s2,
        lantern_rot=0.10 * lag(math.sin, 0.9),
        hem_dx=1.6 * lag(math.sin, 0.5),
        hem_lift=3.0 * (swing1 - swing0),
        scarf_dx=2.2 * lag(math.sin, 1.1),
        basket_dy=1.4 * math.cos(4 * math.pi * phi - 0.9),
        head_dy=0.9 * math.cos(4 * math.pi * phi - 0.7),
        tip=0.07 * math.cos(4 * math.pi * phi - 1.2),
        sway=0.35 * lag(math.sin, 1.3),
        moth=(1.5 * math.sin(6 * math.pi * phi), 1.2 * math.cos(4 * math.pi * phi)),
    )


def cycle():
    return [walk_pose(i / FRAMES) for i in range(FRAMES)]
