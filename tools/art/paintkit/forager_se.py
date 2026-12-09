"""FS-3a: the SE (3/4) design key, built from the approved front painter by turning parts (forager_rig).

Facing toward the camera and to the right (south-east).  Model: the body is a rounded form, so its outline barely
changes; things on its surface slide toward the facing side, flat front pieces narrow, the basket on her back
slides back, and the face turns on a sphere inside a hood whose outline stays put.
"""
import forager_rig as R

C = 112.0
SE = R.pose(
    yaw=0.62,
    shift={
        "basket": (C, 1.0, -9.0, 0.0),
        "barm": (C, 1.0, 5.0, 0.0), "bmitt": (C, 1.0, 5.0, 0.0),
        "leg0": (C, 1.0, 3.0, 0.0), "boot0": (98.0, -1.0, 5.0, 2.0),   # toe turned to point the way she faces
        "leg1": (C, 1.0, -2.0, 0.0), "boot1": (C, 1.0, -1.0, -2.0),
        "cloak": (C, 1.0, 2.0, 0.0),
        "apron": (C, 0.78, 12.0, 0.0),
        "belt": (C, 0.82, 10.0, 0.0),
        "scarf": (C, 0.85, 11.0, 0.0),
        "pole": (C, 1.0, -2.0, 0.0), "lantern": (C, 1.0, -2.0, 0.0), "moth": (C, 1.0, -2.0, 0.0),
        "farm": (C, 1.0, -2.0, 0.0), "fmitt": (C, 1.0, -2.0, 0.0),
    },
)


def forager_se(scale, size=None):
    kw = {} if size is None else {"size": size}
    return R.forager_posed(SE, scale, **kw)
