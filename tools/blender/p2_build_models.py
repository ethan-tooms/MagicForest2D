"""VX-1 / P2 "Painterly Diorama" model builder for Blender (5.x).

Builds chunky, stylised low-poly models for the forest vignette and exports
each as a .glb into game/assets/vx1/p2/. Characters are exported as a
hierarchy of separately-pivoted parts (named for procedural animation in Godot).

Run headless:
  blender -b --factory-startup --python tools/blender/p2_build_models.py

Conventions: Blender Z-up, 1 unit = 1 metre, player ~1.6 m tall, characters
face Blender -Y. Material names carry the colour role; Godot replaces them with
the painterly toon shader (see game/shaders/vx1_toon.gdshader).
"""
import math
import random
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

OUT = Path(__file__).resolve().parents[2] / "game" / "assets" / "vx1" / "p2"

COLORS = {
    "bark": (0.23, 0.19, 0.29), "leaf": (0.11, 0.18, 0.27), "fern": (0.16, 0.31, 0.27),
    "moss": (0.31, 0.48, 0.23), "ground": (0.13, 0.25, 0.24), "stone": (0.29, 0.31, 0.39),
    "cap": (0.18, 0.2, 0.48), "stem": (0.85, 0.8, 0.71), "glow_gill": (1.0, 0.78, 0.35),
    "glow_spot": (0.49, 0.96, 0.9), "hide": (0.48, 0.34, 0.38), "snout": (0.55, 0.4, 0.38),
    "root": (0.81, 0.65, 0.5), "eye": (0.96, 0.93, 0.85), "ink": (0.08, 0.06, 0.12),
    "hood": (0.42, 0.3, 0.6), "skin": (0.95, 0.83, 0.7), "scarf": (0.85, 0.41, 0.17),
    "apron": (0.94, 0.88, 0.75), "cloak": (0.25, 0.31, 0.48), "boot": (0.23, 0.14, 0.09),
    "basket": (0.69, 0.48, 0.23), "pole": (0.42, 0.29, 0.18), "brass": (0.88, 0.66, 0.28),
    "glow_lamp": (1.0, 0.89, 0.63), "berry": (0.84, 0.78, 0.91),
}


def reset():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.textures):
        for d in list(coll):
            if d.users == 0:
                coll.remove(d)


def mat(role):
    m = bpy.data.materials.get(role)
    if m is None:
        m = bpy.data.materials.new(role)
        c = COLORS[role]
        m.diffuse_color = (*c, 1.0)
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (*c, 1.0)
            bsdf.inputs["Roughness"].default_value = 1.0
            if role.startswith("glow"):
                bsdf.inputs["Emission Color"].default_value = (*c, 1.0)
                bsdf.inputs["Emission Strength"].default_value = 2.0
    return m


def finish(obj, role, pivot=(0, 0, 0), parent=None, noise=0.0, seed=0, smooth=True, subdiv=0):
    """Apply modifiers, bake transform into the mesh, set the pivot, assign material."""
    if subdiv:
        m = obj.modifiers.new("sub", "SUBSURF")
        m.levels = subdiv
    if noise > 0:
        tex = bpy.data.textures.new(f"n{seed}", "CLOUDS")
        tex.noise_scale = 0.6
        d = obj.modifiers.new("disp", "DISPLACE")
        d.texture = tex
        d.strength = noise
        d.texture_coords = "GLOBAL"
    dg = bpy.context.evaluated_depsgraph_get()
    new_mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
    new_mesh.transform(obj.matrix_world)
    new_mesh.transform(Matrix.Translation(-Vector(pivot)))
    old = obj.data
    obj.modifiers.clear()
    obj.data = new_mesh
    bpy.data.meshes.remove(old)
    obj.matrix_world = Matrix.Translation(Vector(pivot))
    for p in obj.data.polygons:
        p.use_smooth = smooth
    obj.data.materials.clear()
    obj.data.materials.append(mat(role))
    if parent is not None:
        bpy.context.view_layer.update()
        obj.parent = parent
        obj.matrix_parent_inverse = parent.matrix_world.inverted()
    return obj


def empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(e)
    e.location = loc
    if parent is not None:
        bpy.context.view_layer.update()
        e.parent = parent
        e.matrix_parent_inverse = parent.matrix_world.inverted()
    return e


def sphere(name, loc, scale, sub=2):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1.0, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    return o


def uvsphere(name, loc, scale, seg=16, rings=10):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, radius=1.0, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    return o


def cyl(name, loc, r, depth, verts=10, rot=(0, 0, 0), r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    return o


def deform(obj, kind, amount, axis="Z"):
    m = obj.modifiers.new(kind, "SIMPLE_DEFORM")
    m.deform_method = kind
    m.deform_axis = axis
    if kind in ("TWIST", "BEND"):
        m.angle = amount
    else:
        m.factor = amount
    return m


def join_meshes():
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    if len(meshes) < 2:
        return
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()


def export(name, root=None, join=False):
    OUT.mkdir(parents=True, exist_ok=True)
    if join:
        join_meshes()
    bpy.ops.object.select_all(action="SELECT")
    kw = dict(filepath=str(OUT / f"{name}.glb"), export_format="GLB",
              use_selection=True, export_apply=True, export_yup=True)
    try:  # Blender 4.2+: export vertex colours even when no material node uses them
        bpy.ops.export_scene.gltf(**kw, export_vertex_color="ACTIVE")
    except TypeError:
        bpy.ops.export_scene.gltf(**kw, export_colors=True)
    print("exported", name)


# ------------------------------------------------------------------ props --
def build_tree(name, seed, height=4.6, lean=0.0):
    reset()
    rng = random.Random(seed)
    root = empty(name)
    t = cyl("trunk", (0, 0, height / 2), 0.42, height, verts=12)
    deform(t, "TAPER", -0.55)
    deform(t, "TWIST", math.radians(rng.uniform(50, 90)))
    deform(t, "BEND", math.radians(lean * 40), axis="X")
    finish(t, "bark", parent=root, noise=0.12, seed=seed, subdiv=1)
    for i in range(6):  # roots splaying over the ground
        a = i / 6 * math.tau + rng.uniform(-0.3, 0.3)
        r = cyl(f"root{i}", (math.cos(a) * 0.55, math.sin(a) * 0.55, 0.12), 0.2, 1.3, verts=8,
                rot=(0, math.radians(78), a), r2=0.02)
        finish(r, "bark", parent=root, noise=0.05, seed=seed + i)
    for i in range(7):  # lumpy canopy clumps
        a = rng.uniform(0, math.tau)
        rr = rng.uniform(0.4, 1.3)
        s = rng.uniform(0.9, 1.5)
        c = sphere(f"canopy{i}", (math.cos(a) * rr + lean, math.sin(a) * rr, height + rng.uniform(-0.3, 0.6)),
                   (s * 1.2, s * 1.2, s * 0.85))
        finish(c, "leaf", parent=root, noise=0.35, seed=seed * 10 + i)
    for k in range(3):  # glowing shelf fungi on the trunk
        sh = uvsphere(f"glow_shelf{k}", (0.36, -0.2, 1.1 + k * 0.3), (0.12, 0.09, 0.03), 10, 6)
        finish(sh, "glow_spot", parent=root)
    export(name, join=True)


def build_fern(name, seed):
    reset()
    rng = random.Random(seed)
    root = empty(name)
    for i in range(9):
        a = i / 9 * math.tau + rng.uniform(-0.2, 0.2)
        tilt = math.radians(rng.uniform(40, 65))
        b = cyl(f"blade{i}", (0, 0, 0.35), 0.11, 0.75, verts=4, r2=0.0)
        b.scale = (1.0, 0.18, 1.0)
        bpy.context.view_layer.update()
        b.matrix_world = Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(tilt, 4, "X") @ b.matrix_world
        deform(b, "BEND", math.radians(-35), axis="X")
        finish(b, "fern", parent=root, smooth=False)
    export(name, join=True)


def build_bush(name, seed):
    reset()
    rng = random.Random(seed)
    root = empty(name)
    for i in range(5):
        a = rng.uniform(0, math.tau)
        s = rng.uniform(0.45, 0.75)
        c = sphere(f"clump{i}", (math.cos(a) * 0.45, math.sin(a) * 0.45, s * 0.7), (s * 1.2, s * 1.2, s))
        finish(c, "leaf", parent=root, noise=0.2, seed=seed + i)
    for i in range(5):
        a = rng.uniform(0, math.tau)
        b = uvsphere(f"berry{i}", (math.cos(a) * 0.8, math.sin(a) * 0.8, rng.uniform(0.5, 0.9)), (0.06,) * 3, 8, 6)
        finish(b, "berry", parent=root)
    export(name, join=True)


def build_glowcap(name, seed):
    reset()
    rng = random.Random(seed)
    root = empty(name)
    caps = [(-0.35, 0.1, 0.55, 0.22), (0.05, -0.05, 0.95, 0.32), (0.38, 0.12, 0.45, 0.18),
            (-0.1, 0.3, 0.35, 0.13), (0.22, -0.3, 0.28, 0.1)]
    for i, (x, y, h, r) in enumerate(caps):
        st = cyl(f"stem{i}", (x, y, h / 2), r * 0.17, h, verts=8, r2=r * 0.12)
        deform(st, "BEND", math.radians(rng.uniform(-20, 20)), axis="X")
        finish(st, "stem", parent=root)
        g = cyl(f"glow_gill{i}", (x, y, h - 0.01), r * 0.95, 0.03, verts=16)
        finish(g, "glow_gill", parent=root)
        cap = uvsphere(f"cap{i}", (x, y, h), (r, r, r * 0.62), 18, 10)
        finish(cap, "cap", parent=root)
        for k in range(4):
            a = rng.uniform(0, math.tau)
            sp = uvsphere(f"glow_spot{i}_{k}", (x + math.cos(a) * r * 0.55, y + math.sin(a) * r * 0.55, h + r * 0.42),
                          (r * 0.2, r * 0.2, r * 0.07), 8, 5)
            finish(sp, "glow_spot", parent=root)
    export(name, join=True)


def build_ground(name):
    reset()
    bpy.ops.mesh.primitive_circle_add(vertices=64, radius=12.5, fill_type="TRIFAN", location=(0, 0, 0))
    g = bpy.context.active_object
    g.name = name
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.subdivide(number_cuts=6)
    bpy.ops.object.mode_set(mode="OBJECT")
    # vertex colours: worn path in the middle, moss, dark rim
    rng = random.Random(3)
    col = g.data.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
    for poly in g.data.polygons:
        for li in poly.loop_indices:
            v = g.data.vertices[g.data.loops[li].vertex_index].co
            d = math.hypot(v.x, v.y) / 12.5
            n = math.sin(v.x * 0.9) * math.cos(v.y * 1.1) * 0.5 + 0.5
            base = (0.85, 0.85, 0.85)
            path = max(0.0, 1.0 - math.hypot(v.x - 0.5, v.y * 1.4 + 0.5) / 6.0)
            c = [b + path * 0.55 for b in base]
            if n > 0.78 and d < 0.85:
                c = [c[0] * 1.3, c[1] * 1.7, c[2] * 0.9]
            rim = max(0.0, (d - 0.75) / 0.25)
            c = [x * (1.0 - rim * 0.8) for x in c]
            col.data[li].color = (min(c[0], 1), min(c[1], 1), min(c[2], 1), 1.0)
    finish(g, "ground", noise=0.15, seed=99)
    for i in range(14):  # stones
        a, r = rng.uniform(0, math.tau), rng.uniform(2, 10)
        s = sphere(f"stone{i}", (math.cos(a) * r, math.sin(a) * r, 0.05), (0.18, 0.13, 0.09), 1)
        finish(s, "stone", noise=0.04, seed=i)
    export(name, join=True)


# ------------------------------------------------------------- characters --
def build_snoutroot():
    reset()
    root = empty("snoutroot")
    body = empty("body", (0, 0, 0.42), root)
    b = sphere("body_mesh", (0, 0, 0.42), (0.55, 0.36, 0.32))
    finish(b, "hide", pivot=(0, 0, 0.42), parent=body, noise=0.06, seed=4)
    moss = sphere("moss", (0, 0.05, 0.68), (0.4, 0.25, 0.1))
    finish(moss, "moss", pivot=(0, 0, 0.42), parent=body, noise=0.06, seed=5)
    for i in range(6):
        sp = cyl(f"sprout{i}", (-0.25 + i * 0.1, 0.05, 0.8), 0.018, 0.2, verts=5)
        finish(sp, "root", pivot=(0, 0, 0.42), parent=body)
    head = empty("head", (0, -0.5, 0.55), root)
    h = sphere("head_mesh", (0, -0.6, 0.55), (0.24, 0.22, 0.22))
    finish(h, "hide", pivot=(0, -0.5, 0.55), parent=head, noise=0.03, seed=6)
    snout = empty("snout", (0, -0.78, 0.52), head)
    sn = cyl("snout_mesh", (0, -1.0, 0.52), 0.09, 0.5, verts=10, rot=(math.radians(90), 0, 0), r2=0.05)
    deform(sn, "BEND", math.radians(-55), axis="X")
    finish(sn, "snout", pivot=(0, -0.78, 0.52), parent=snout)
    for k in range(4):
        tn = cyl(f"tendril{k}", (-0.04 + k * 0.03, -1.2, 0.32), 0.008, 0.16, verts=4)
        finish(tn, "root", pivot=(0, -0.78, 0.52), parent=snout)
    for side, name in ((1, "ear_l"), (-1, "ear_r")):
        ear = empty(name, (side * 0.15, -0.55, 0.74), head)
        e = sphere(name + "_mesh", (side * 0.2, -0.55, 0.88), (0.06, 0.03, 0.16))
        finish(e, "hide", pivot=(side * 0.15, -0.55, 0.74), parent=ear)
    eyes = empty("eyes", (0, -0.78, 0.62), head)
    for side in (1, -1):
        ew = uvsphere("eye", (side * 0.1, -0.8, 0.62), (0.06, 0.04, 0.065), 12, 8)
        finish(ew, "eye", pivot=(0, -0.78, 0.62), parent=eyes)
        pu = uvsphere("pupil", (side * 0.1, -0.835, 0.62), (0.022,) * 3, 8, 6)
        finish(pu, "ink", pivot=(0, -0.78, 0.62), parent=eyes)
    for i, (x, y) in enumerate(((0.3, -0.18), (-0.3, -0.18), (0.3, 0.2), (-0.3, 0.2))):
        leg = empty(f"leg{i}", (x * 0.7, y, 0.25), root)
        l = cyl(f"leg{i}_mesh", (x * 0.7, y, 0.12), 0.08, 0.26, verts=8, r2=0.06)
        finish(l, "hide", pivot=(x * 0.7, y, 0.25), parent=leg)
    tail = empty("tail", (0, 0.5, 0.45), root)
    tl = cyl("tail_mesh", (0, 0.65, 0.55), 0.03, 0.35, verts=6, rot=(math.radians(-50), 0, 0), r2=0.01)
    finish(tl, "root", pivot=(0, 0.5, 0.45), parent=tail)
    export("snoutroot")


def build_player():
    reset()
    root = empty("player")
    for side, name in ((1, "leg_r"), (-1, "leg_l")):
        leg = empty(name, (side * 0.11, 0, 0.42), root)
        l = cyl(name + "_mesh", (side * 0.11, 0, 0.24), 0.075, 0.38, verts=8)
        finish(l, "cloak", pivot=(side * 0.11, 0, 0.42), parent=leg)
        bt = sphere(name + "_boot", (side * 0.11, -0.05, 0.06), (0.1, 0.15, 0.07), 2)
        finish(bt, "boot", pivot=(side * 0.11, 0, 0.42), parent=leg)
    body = empty("body", (0, 0, 0.42), root)
    cl = cyl("cloak", (0, 0, 0.72), 0.34, 0.62, verts=16, r2=0.2)
    finish(cl, "cloak", pivot=(0, 0, 0.42), parent=body, noise=0.03, seed=11)
    ap = sphere("apron", (0, -0.2, 0.68), (0.2, 0.06, 0.26), 2)
    finish(ap, "apron", pivot=(0, 0, 0.42), parent=body)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.2, minor_radius=0.07, location=(0, 0, 1.02))
    sc = bpy.context.active_object
    finish(sc, "scarf", pivot=(0, 0, 0.42), parent=body)
    bk = empty("basket", (0, 0.28, 0.9), body)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0.34, 0.82))
    bx = bpy.context.active_object
    bx.scale = (0.3, 0.2, 0.36)
    finish(bx, "basket", pivot=(0, 0.28, 0.9), parent=bk, smooth=False)
    for k in range(3):
        hb = cyl(f"herb{k}", (-0.08 + k * 0.08, 0.36, 1.08), 0.02, 0.25, verts=4)
        finish(hb, "moss", pivot=(0, 0.28, 0.9), parent=bk)
    head = empty("head", (0, 0, 1.05), body)
    hd = sphere("hood", (0, 0.02, 1.3), (0.3, 0.3, 0.29), 3)
    finish(hd, "hood", pivot=(0, 0, 1.05), parent=head, noise=0.02, seed=12)
    tip = cyl("hood_tip", (0, 0.3, 1.52), 0.12, 0.5, verts=10, rot=(math.radians(-60), 0, 0), r2=0.02)
    deform(tip, "BEND", math.radians(70), axis="X")
    finish(tip, "hood", pivot=(0, 0, 1.05), parent=head)
    bell = uvsphere("bell", (0, 0.62, 1.42), (0.05,) * 3, 10, 6)
    finish(bell, "brass", pivot=(0, 0, 1.05), parent=head)
    face = sphere("face", (0, -0.2, 1.26), (0.19, 0.12, 0.17), 3)
    finish(face, "skin", pivot=(0, 0, 1.05), parent=head)
    for side in (1, -1):
        ew = uvsphere("eye", (side * 0.075, -0.305, 1.29), (0.045, 0.025, 0.055), 12, 8)
        finish(ew, "eye", pivot=(0, 0, 1.05), parent=head)
        pu = uvsphere("pupil", (side * 0.075, -0.325, 1.28), (0.02, 0.012, 0.025), 8, 6)
        finish(pu, "ink", pivot=(0, 0, 1.05), parent=head)
    for side, name in ((1, "arm_r"), (-1, "arm_l")):
        arm = empty(name, (side * 0.3, 0, 0.98), body)
        a = cyl(name + "_mesh", (side * 0.34, -0.05, 0.8), 0.06, 0.36, verts=8, rot=(math.radians(-15), 0, 0))
        finish(a, "cloak", pivot=(side * 0.3, 0, 0.98), parent=arm)
        hnd = uvsphere(name + "_hand", (side * 0.36, -0.1, 0.62), (0.06,) * 3, 10, 6)
        finish(hnd, "skin", pivot=(side * 0.3, 0, 0.98), parent=arm)
    arm_r = bpy.data.objects["arm_r"]
    pole = cyl("pole", (0.5, -0.12, 1.1), 0.022, 1.15, verts=6, rot=(math.radians(-12), math.radians(28), 0))
    finish(pole, "pole", pivot=(0.3, 0, 0.98), parent=arm_r)
    lantern = empty("lantern", (0.78, -0.24, 1.62), arm_r)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0.78, -0.24, 1.46))
    lb = bpy.context.active_object
    lb.scale = (0.13, 0.13, 0.17)
    finish(lb, "glow_lamp", pivot=(0.78, -0.24, 1.62), parent=lantern, smooth=False)
    for z in (1.37, 1.56):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0.78, -0.24, z))
        cap = bpy.context.active_object
        cap.scale = (0.17, 0.17, 0.035)
        finish(cap, "brass", pivot=(0.78, -0.24, 1.62), parent=lantern, smooth=False)
    export("player")


def main():
    build_ground("ground")
    build_tree("tree_a", 3, lean=0.3)
    build_tree("tree_b", 8, height=4.0, lean=-0.4)
    build_tree("tree_c", 13, height=5.2)
    build_fern("fern_a", 1)
    build_bush("bush_a", 21)
    build_glowcap("glowcap", 7)
    build_snoutroot()
    build_player()


main()
