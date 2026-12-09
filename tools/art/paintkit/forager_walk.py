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


# ---------------------------------------------------------------------------------------------- FS-3b-3: run, idle, settle
RUN_CYCLE_GROUND_PX = 90.0         # one run cycle along the ground (each step 1.5x the walk's)
RUN_CONTACT = 0.35                 # a boot is planted 35% of the cycle; the rest is swing (with a flight phase between)
RUN_LIFT = 12.0
RUN_LEAN = 6.0                     # units at the hood top, along her forward direction
RUN_FRAMES_VIEW = {"s": 24, "n": 24, "e": 48, "se": 36, "ne": 36}   # screen px per cycle / frames <= 2 px
IDLE_FRAMES = 12
IDLE_SECONDS = 2.4
SETTLE_FRAMES = 6
SETTLE_SECONDS = 0.3
SETTLE_ENTRIES = (0.0, 0.25, 0.5, 0.75)   # walk phases a settle can start from (nearest is used)


def _fwd(view):
    gx, gy = GROUND_DIR[view]
    fx, fy = gx, gy * VERTICAL_FACTOR
    n = math.hypot(fx, fy)
    return fx / n, fy / n


def _gait_foot(phi, view, cycle_px, contact, lift, planar=False):
    gx, gy = GROUND_DIR[view]
    k = cycle_px * contact / PX_PER_UNIT
    Dx, Dy = gx * k, gy * VERTICAL_FACTOR * k
    phi %= 1.0
    if phi < contact:
        t = 0.5 - phi / contact
        return (Dx * t, Dy * t)
    u = (phi - contact) / (1 - contact)
    t = -0.5 + _ease(u)
    return (Dx * t, Dy * t - (0.0 if planar else lift * math.sin(math.pi * u)))


def _gait_depth(phi, view, cycle_px, contact):
    gx, _ = GROUND_DIR[view]
    side = gx * HALF_STANCE * VERTICAL_FACTOR
    return (_gait_foot(phi, view, cycle_px, contact, 0, True)[1] + side,
            _gait_foot(phi + 0.5, view, cycle_px, contact, 0, True)[1] - side)


def run_pose_view(phi, view):
    """Run: flight phase, higher lift, body low at mid-stance and high in flight, arms ~2x, upper body sheared forward,
    hood tip / lantern / scarf / hem trailing."""
    fx, fy = _fwd(view)
    s2 = math.sin(2 * math.pi * phi)
    lag = lambda f, d: f(2 * math.pi * phi - d)
    mid = RUN_CONTACT / 2
    d0, d1 = _gait_depth(phi, view, RUN_CYCLE_GROUND_PX, RUN_CONTACT)
    swing1 = 1.0 if (phi + 0.5) % 1.0 >= RUN_CONTACT else 0.0
    swing0 = 1.0 if phi % 1.0 >= RUN_CONTACT else 0.0
    return R.pose(
        depth0=d0, depth1=d1,
        bob=3.5 * math.cos(4 * math.pi * (phi - mid)),
        foot0=_gait_foot(phi, view, RUN_CYCLE_GROUND_PX, RUN_CONTACT, RUN_LIFT),
        foot1=_gait_foot(phi + 0.5, view, RUN_CYCLE_GROUND_PX, RUN_CONTACT, RUN_LIFT),
        bhand=(8.0 * s2 * fx, 8.0 * s2 * fy - 1.5),
        fhand=(-4.5 * s2 * fx, -4.5 * s2 * fy - 1.0),
        pole_rot=-0.09 * s2 * (fx if abs(fx) > 0.3 else 1.0) - 0.05 * fx,
        lantern_rot=0.14 * lag(math.sin, 0.9),          # no trailing bias: it would swing the lantern into the hood
        hem_dx=2.4 * lag(math.sin, 0.5) - 3.0 * fx,
        hem_lift=4.5 * (swing1 - swing0) * abs(fy),
        scarf_dx=3.0 * lag(math.sin, 1.1) - 3.0 * fx,
        basket_dy=2.5 * math.cos(4 * math.pi * phi - 0.9),
        head_dy=1.4 * math.cos(4 * math.pi * phi - 0.7),
        tip=0.12 * math.cos(4 * math.pi * phi - 1.2) + 0.06,
        sway=0.6 * lag(math.sin, 1.3),
        moth=(2.5 * math.sin(6 * math.pi * phi), 2.0 * math.cos(4 * math.pi * phi)),
        lean=(RUN_LEAN * fx, RUN_LEAN * fy * 0.5),
    )


def run_cycle_view(view):
    n = RUN_FRAMES_VIEW[view]
    return [run_pose_view(i / n, view) for i in range(n)]


def idle_pose(t):
    """Idle at loop time t in [0, 1): breathing, hood tip + bell sway, lantern swing, scarf drift, moth.  t = 0 is REST."""
    if t == 0.0:
        return R.pose()                                   # exactly REST (blink is added on a copy by the exporter)
    c1 = 0.5 - 0.5 * math.cos(2 * math.pi * t)          # 0 at t=0, 1 at mid-breath
    s1 = math.sin(2 * math.pi * t)
    return R.pose(
        bob=-0.8 * c1,
        head_dy=0.25 * (0.5 - 0.5 * math.cos(2 * math.pi * t - 0.6)) - 0.25 * (0.5 - 0.5 * math.cos(-0.6)),
        basket_dy=-0.3 * c1,
        tip=0.045 * s1,
        sway=0.25 * math.sin(2 * math.pi * t),
        lantern_rot=0.05 * s1,
        scarf_dx=0.8 * s1,
        hem_dx=0.4 * s1,
        moth=(1.8 * math.sin(4 * math.pi * t), 1.2 * s1),
    )


def idle_cycle():
    return [idle_pose(i / IDLE_FRAMES) for i in range(IDLE_FRAMES)]


def settle_pose(k, entry, view):
    """Settle frame k (0..SETTLE_FRAMES-1) starting from the walk pose at phase `entry`: the feet come together (the
    moving boot lifts a little), the body dips, the lantern swings forward and back, the hood tip overshoots.  The last
    frame is REST exactly."""
    if k >= SETTLE_FRAMES - 1:
        return R.pose()
    u = k / (SETTLE_FRAMES - 1)
    a = 1.0 - _ease(u)                                    # how much of the walk pose remains
    W0 = walk_pose_view(entry, view)
    f0 = _gait_foot(entry, view, cycle_ground_px(), CONTACT, 0, True)
    f1 = _gait_foot(entry + 0.5, view, cycle_ground_px(), CONTACT, 0, True)
    mover = 0 if math.hypot(*f0) > math.hypot(*f1) else 1
    lift = 4.0 * math.sin(math.pi * u)
    foot0 = (f0[0] * a, f0[1] * a - (lift if mover == 0 else 0.0))
    foot1 = (f1[0] * a, f1[1] * a - (lift if mover == 1 else 0.0))
    fx, fy = _fwd(view)
    ring = math.sin(math.pi * u * 2.0) * (1.0 - u)        # overshoot that dies out
    return R.pose(
        depth0=W0.get("depth0", 0.0) * a, depth1=W0.get("depth1", 0.0) * a,
        bob=1.6 * math.sin(math.pi * u) + W0["bob"] * a,
        foot0=foot0, foot1=foot1,
        bhand=(W0["bhand"][0] * a, W0["bhand"][1] * a), fhand=(W0["fhand"][0] * a, W0["fhand"][1] * a),
        pole_rot=W0["pole_rot"] * a,
        lantern_rot=0.16 * ring * (1.0 if fx >= 0 else -1.0) + W0["lantern_rot"] * a,
        hem_dx=1.5 * ring * fx + W0["hem_dx"] * a,
        hem_lift=W0["hem_lift"] * a,
        scarf_dx=2.0 * ring * fx + W0["scarf_dx"] * a,
        basket_dy=1.8 * math.sin(math.pi * u * 1.5) * (1 - u),
        head_dy=0.8 * math.sin(math.pi * u),
        tip=0.10 * ring + W0["tip"] * a,
        sway=0.4 * ring + W0["sway"] * a,
        moth=(W0["moth"][0] * a, W0["moth"][1] * a),
    )


def settle_frames(view):
    """All settle frames: SETTLE_ENTRIES x SETTLE_FRAMES, entry-major."""
    return [settle_pose(k, e, view) for e in SETTLE_ENTRIES for k in range(SETTLE_FRAMES)]


# ---------------------------------------------------------------------------------------------- harvest (FS-5)
HARVEST_FRAMES = 16
HARVEST_FPS = 18
HARVEST_POP = 9                      # frame the cap comes free (the cluster swaps state, spores puff)
HARVEST_DROP = 12                    # frame the cap goes into the basket (the count goes up)
HARVEST_COMMIT = 4                   # from this frame on the pick can't be cancelled (the tug is coming)
# per view: where the free mitten reaches at full crouch (units, added to its rest position; the body's bob is added by
# the rig), the knee bend (leg0, leg1) and the hand's lift-to-basket target (also relative to rest)
REACH = {
    "s":  dict(reach=(-20.0, 40.0), knee=(-8.0, 8.0), basket=(-22.0, -42.0)),
    "se": dict(reach=(-8.0, 42.0), knee=(-7.0, 8.0), basket=(-18.0, -42.0)),
    "e":  dict(reach=(30.0, 38.0), knee=(9.0, 7.0), basket=(-34.0, -36.0)),
    "ne": dict(reach=(24.0, 32.0), knee=(8.0, 9.0), basket=(-30.0, -38.0)),
    "n":  dict(reach=(20.0, 38.0), knee=(-8.0, 8.0), basket=(-26.0, -42.0)),
}
CROUCH = 20.0                        # units the body lowers at full crouch
BOW = 10.0                           # upper-body lean at full crouch (units at the hood top)
STAFF_HOLD = 0.85                    # the staff hand slides up the staff as she crouches (the staff stays planted)


def _lerp2(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def harvest_pose(k, view):
    """Harvest frame k (0..15): anticipation (0-1), crouch and reach (2-5), tug (6-8), pop (9), lift and drop into the
    basket (10-13), recover (14-15; 15 is REST).  Boots stay planted.  Expression: neutral -> determined (tug) -> pleased
    (from the pop).  "held" = the picked cap painted in the free mitten (1 = shown)."""
    if k >= HARVEST_FRAMES - 1:
        return R.pose(expr="neutral")             # REST (expr marks it as a harvest frame: the hand gets recorded)
    g = REACH[view]
    fx, fy = _fwd(view)
    lean_dir = (fx, abs(fy) * 0.5 + 0.35)          # the head always dips down (toward the ground) as she bows
    reach, knee, bask = g["reach"], g["knee"], g["basket"]
    P = dict(expr="neutral")
    if k <= 1:                                     # anticipation: a small rise, a look at the cap
        u = (k + 1) / 2.0
        P.update(bob=-1.2 * u, tip=-0.05 * u, head_dy=-0.4 * u, bhand=(reach[0] * 0.1 * u, -2.0 * u),
                 lean=(-lean_dir[0] * 1.0 * u, -0.6 * u), lantern_rot=-0.04 * u)
    elif k <= 5:                                   # crouch and reach
        u = _ease((k - 1) / 4.0)
        P.update(bob=CROUCH * u, knee=(knee[0] * u, knee[1] * u), bhand=_lerp2((0.0, -2.0), reach, u),
                 lean=(BOW * lean_dir[0] * u, BOW * lean_dir[1] * u), tip=0.16 * u, sway=0.3 * u,
                 basket_dy=1.0 * u, lantern_rot=0.08 * math.sin(math.pi * u), hem_dx=1.0 * fx * u,
                 expr="determined" if k >= 4 else "neutral")
    elif k <= 8:                                   # tug: hold, strain back, the hood tip quivers
        j = k - 6
        pull = (0.0, -1.5), (0.5, -3.0), (0.0, -4.0)
        P.update(bob=CROUCH - 0.6 * j, knee=knee, bhand=(reach[0] + pull[j][0], reach[1] + pull[j][1]),
                 lean=(BOW * lean_dir[0] * (1 - 0.12 * j), BOW * lean_dir[1] * (1 - 0.12 * j)),
                 tip=0.16 + (0.06, -0.05, 0.05)[j], sway=0.3 + (0.15, -0.15, 0.1)[j], basket_dy=1.0, expr="determined",
                 head_dy=0.3 * j)
    elif k == HARVEST_POP:                         # pop: the cap comes free, she springs up a little (stretch)
        P.update(bob=CROUCH * 0.55, knee=(knee[0] * 0.5, knee[1] * 0.5), bhand=(reach[0] * 0.8, reach[1] * 0.45),
                 lean=(BOW * lean_dir[0] * 0.4, BOW * lean_dir[1] * 0.2 - 1.0), tip=-0.12, sway=-0.4, head_dy=-1.5,
                 basket_dy=-1.0, held=1.0, expr="pleased", lantern_rot=-0.06)
    elif k <= HARVEST_DROP + 1:                    # lift over the shoulder and drop into the basket
        u = _ease((k - HARVEST_POP) / 4.0)
        start = (reach[0] * 0.8, reach[1] * 0.45)
        P.update(bob=CROUCH * 0.55 * (1 - u) - 0.8 * math.sin(math.pi * u), knee=(knee[0] * 0.5 * (1 - u), knee[1] * 0.5 * (1 - u)),
                 bhand=_lerp2(start, bask, min(1.0, u * 1.15)),
                 lean=(BOW * lean_dir[0] * 0.4 * (1 - u), (BOW * lean_dir[1] * 0.2 - 1.0) * (1 - u)),
                 tip=-0.12 + 0.2 * u, sway=-0.4 + 0.6 * u, head_dy=-1.5 * (1 - u),
                 basket_dy=(2.5 if k == HARVEST_DROP + 1 else (1.2 if k == HARVEST_DROP else 0.0)),
                 held=1.0 if k < HARVEST_DROP else 0.0, expr="pleased", lantern_rot=0.05 * math.sin(math.pi * u))
    else:                                          # recover: the hand comes back down, a small settle
        u = (k - HARVEST_DROP - 1) / 2.0
        P.update(bob=0.6 * math.sin(math.pi * u), bhand=_lerp2(bask, (0.0, 0.0), 0.7 + 0.3 * u), basket_dy=1.2 * (1 - u),
                 tip=0.08 * (1 - u), sway=0.2 * (1 - u), expr="pleased")
    P["fhand"] = (0.0, -STAFF_HOLD * max(0.0, P.get("bob", 0.0)))
    return R.pose(**P)


def harvest_frames(view):
    return [harvest_pose(k, view) for k in range(HARVEST_FRAMES)]
