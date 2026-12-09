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


# ---------------------------------------------------------------------------------------------- FS-3b-2: every view
WALK_FRAMES = 16                   # D-034: 16 frames per walk cycle (planted-boot slide within a hold <= 2 px)
# The slide within one frame hold is the screen distance she covers during it: a cycle covers 60 ground px, which is
# 30 screen px toward/away from the camera but 60 px side-on (47 px on a diagonal).  So the side and diagonal views need
# more frames for the same <= 2 px: 60/32 = 1.9, 47.4/24 = 2.0, 30/16 = 1.9 (FS-3b-2 measurement).
WALK_FRAMES_VIEW = {"s": 16, "n": 16, "e": 32, "se": 24, "ne": 24}
# ground direction of travel for each painted view (game ground coords, +y = toward the camera); W/SW/NW are mirrors
GROUND_DIR = {"s": (0.0, 1.0), "se": (0.7071, 0.7071), "e": (1.0, 0.0), "ne": (0.7071, -0.7071), "n": (0.0, -1.0)}


def step_vec(view):
    """Sprite-space distance (units) the planted boot travels during one contact phase: opposite to the motion."""
    gx, gy = GROUND_DIR[view]
    k = cycle_ground_px() * CONTACT / PX_PER_UNIT
    return (gx * k, gy * VERTICAL_FACTOR * k)


def foot_view(phi, view):
    Dx, Dy = step_vec(view)
    phi %= 1.0
    if phi < CONTACT:                        # planted: slides back against the motion at ground speed
        t = 0.5 - phi / CONTACT
        return (Dx * t, Dy * t)
    u = (phi - CONTACT) / (1 - CONTACT)
    t = -0.5 + _ease(u)
    return (Dx * t, Dy * t - LIFT * math.sin(math.pi * u))


HALF_STANCE = 15.0                 # half the distance between her feet across the direction of travel (units)


def _planar(phi, view):
    """Boot offset along the ground without the lift: (screen units)."""
    Dx, Dy = step_vec(view)
    phi %= 1.0
    t = 0.5 - phi / CONTACT if phi < CONTACT else -0.5 + _ease((phi - CONTACT) / (1 - CONTACT))
    return Dx * t, Dy * t


def depth_view(phi, view):
    """Nearness to the camera of each boot (+ = nearer): its ground position along y, plus her right foot (foot0) being
    to the side of her travel (her right = facing turned clockwise)."""
    gx, gy = GROUND_DIR[view]
    side = gx * HALF_STANCE * VERTICAL_FACTOR          # y component of her right side, (-gy, gx) -> gx
    return _planar(phi, view)[1] + side, _planar(phi + 0.5, view)[1] - side


def walk_pose_view(phi, view):
    """Walk pose for any painted view.  S keeps the FS-3a pose (with 16 frames); the others swing the hands along their
    own forward direction and lift the hem by how much the legs move in depth."""
    if view == "s":
        return walk_pose(phi)
    gx, gy = GROUND_DIR[view]
    fx, fy = gx, gy * VERTICAL_FACTOR
    n = math.hypot(fx, fy)
    fx, fy = fx / n, fy / n
    s2 = math.sin(2 * math.pi * phi)
    lag = lambda f, d: f(2 * math.pi * phi - d)
    swing1 = 1.0 if (phi + 0.5) % 1.0 >= CONTACT else 0.0
    swing0 = 1.0 if phi % 1.0 >= CONTACT else 0.0
    d0, d1 = depth_view(phi, view)
    return R.pose(
        depth0=d0, depth1=d1,
        bob=3.2 * math.cos(4 * math.pi * phi),
        foot0=foot_view(phi, view), foot1=foot_view(phi + 0.5, view),
        bhand=(4.0 * s2 * fx, 4.0 * s2 * fy),
        fhand=(-2.5 * s2 * fx, -2.5 * s2 * fy),
        pole_rot=-0.05 * s2 * (fx if abs(fx) > 0.3 else 1.0),
        lantern_rot=0.10 * lag(math.sin, 0.9),
        hem_dx=1.6 * lag(math.sin, 0.5) - 1.5 * fx * abs(math.cos(2 * math.pi * phi)),
        hem_lift=3.0 * (swing1 - swing0) * abs(fy),
        scarf_dx=2.2 * lag(math.sin, 1.1) - 1.0 * fx,
        basket_dy=1.4 * math.cos(4 * math.pi * phi - 0.9),
        head_dy=0.9 * math.cos(4 * math.pi * phi - 0.7),
        tip=0.07 * math.cos(4 * math.pi * phi - 1.2),
        sway=0.35 * lag(math.sin, 1.3),
        moth=(1.5 * math.sin(6 * math.pi * phi), 1.2 * math.cos(4 * math.pi * phi)),
    )


def cycle_view(view, frames=None):
    frames = frames or WALK_FRAMES_VIEW[view]
    return [walk_pose_view(i / frames, view) for i in range(frames)]
