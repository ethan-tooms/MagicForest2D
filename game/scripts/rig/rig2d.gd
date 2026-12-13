class_name Rig2D
extends Node2D
## G-4 rev 3: a real cutout skeleton for any character, built at runtime from data/rigs/<name>.json.
## Format, clips and how to add a character: docs/art/RIG_PIPELINE.md. Rules it animates by: ANIMATION_RESEARCH.md.
##
##   Body (Node2D, scale.x = -1 when mirrored)
##     Skeleton2D -> Bone2D hierarchy (rest pose kept in Bone2D.rest)
##     Parts (Node2D) -> one holder per part in draw order; RemoteTransform2D on the bone drives each rigid
##                       holder (Godot's cutout setup), skinned parts are Polygon2D weighted to the Skeleton2D
##
## Animation, every frame, in bone order (parents first):
##   1. the clip pose: keyed bone rotation / offset / volume-keeping squash, eased pose to pose, per-track lag
##      so nothing starts or stops together; clips crossfade on play()
##   2. springs on secondary bones, in world space so they react to the body and to the rig moving:
##      jiggle (drag + follow-through on a rotation), pendulum (hangs under gravity), lag (a hem trailing)
##   3. overlays: groups of parts swapped by state (eyes open/closed/happy, mittens fist/open, lantern on/off)
##
## API: setup(name), play(clip, blend), set_facing(view, mirror), set_overlay(group, state), attach_prop(tex, ...),
##      nudge(bone, impulse), ground_velocity (springs feel the world sliding past while walking in place).
## Origin = the point between the feet.

signal clip_event(name: String)
signal clip_finished(name: String)

const RIG_DIR := "res://data/rigs/"
const CLIP_DIR := "res://data/rigs/clips/"

var data: Dictionary
var body: Node2D
var skeleton: Skeleton2D
var parts_node: Node2D
var bones := {}              # name -> Bone2D
var bone_names: Array[String] = []   # parents before children
var bone_ref := {}           # name -> Vector2, rest joint in rig space
var bone_parent := {}        # name -> parent name ("" for the root)
var bone_children := {}      # name -> Array of child names
var parts := {}              # name -> {"node": Node2D, "def": Dictionary, "z": float}
var groups := {}             # group -> current state
var clips := {}              # name -> Dictionary (merged with its base)
var view := "front"
var mirrored := false
var _view_bone_off := {}     # bone -> Vector2, the current view's shift of a bone's rest (a backpack seen from behind)
var ground_velocity := Vector2.ZERO
var time_scale := 1.0

var clip_name := ""
var clip_t := 0.0
var _prev_clip := ""
var _prev_t := 0.0
var _blend := 1.0            # 0 -> 1 while crossfading from the previous clip
var _blend_len := 0.0
var _group_keyed := {}       # group -> true while the current clip keys it (no auto blink then)
var _springs: Array = []     # {bone, mode, spring: Spring2, limit, tip: Vector2, gain}
var _spring_ready := false
var _blink_in := 3.0
var _blink_left := -1.0
var _rng := RandomNumberGenerator.new()
var _parts_tex := {}         # tex name -> {"size", "origin", "scale", "flip"} from parts.json


func setup(rig_name: String) -> void:
	data = _load_json(RIG_DIR + rig_name + ".json")
	var pj: Variant = _load_json(data.parts_dir + "/parts.json")
	_parts_tex = pj if pj is Dictionary else {}
	_rng.seed = hash(rig_name)
	body = Node2D.new()
	body.name = "Body"
	add_child(body)
	skeleton = Skeleton2D.new()
	skeleton.name = "Skeleton"
	body.add_child(skeleton)
	parts_node = Node2D.new()
	parts_node.name = "Parts"
	body.add_child(parts_node)
	_build_bones()
	_build_parts()
	for g in data.get("groups", {}):
		groups[g] = data.groups[g]
	for s in data.get("springs", []):
		_add_spring(s)
	for lib in data.get("clips", []):
		var c: Dictionary = _load_json(CLIP_DIR + str(lib) + ".json")
		for k in c:
			if not str(k).begins_with("_"):
				clips[k] = c[k]
	for k in data.get("clip_overrides", {}):
		clips[k] = data.clip_overrides[k]
	for k in clips.keys():
		clips[k] = _merge_base(k)
	set_facing("front", false)
	_apply_groups()
	if clips.has("idle"):
		play("idle", 0.0)


# ---------------------------------------------------------------- build

func _ref_to_rig(p: Array) -> Vector2:
	return Vector2(p[0], p[1]) - Vector2(data.ref_origin[0], data.ref_origin[1])


func _build_bones() -> void:
	for b in data.bones:
		var n: String = b.name
		var parent: String = b.get("parent", "")
		bone_ref[n] = _ref_to_rig(b.ref)
		bone_parent[n] = parent
		bone_children[n] = []
		if parent != "":
			bone_children[parent].append(n)
		var bone := Bone2D.new()
		bone.name = n
		bone.set_autocalculate_length_and_angle(false)
		bone.set_length(12.0)
		var local: Vector2 = bone_ref[n] - (bone_ref[parent] if parent != "" else Vector2.ZERO)
		bone.rest = Transform2D(0.0, local)
		bone.transform = bone.rest
		(bones[parent] if parent != "" else skeleton).add_child(bone)
		bones[n] = bone
		bone_names.append(n)


func _tex_pivot(def: Dictionary, tex: Texture2D) -> Vector2:
	## the texture pixel that sits on the bone's joint
	var px: Vector2
	if def.has("pivot"):
		px = Vector2(def.pivot[0], def.pivot[1])
	else:
		var m: Dictionary = _parts_tex[def.tex]
		px = (Vector2(def.sheet_pivot[0], def.sheet_pivot[1]) - Vector2(m.origin[0], m.origin[1])) * float(m.scale)
		if m.get("flip", false):
			px.x = tex.get_width() - px.x
	if def.get("flip", false):
		px.x = tex.get_width() - px.x
	return px


func _build_parts() -> void:
	var defs: Array = data.parts.duplicate()
	for def in defs:
		var tex: Texture2D = load(data.parts_dir + "/" + def.tex + ".png")
		var pivot := _tex_pivot(def, tex)
		var sc: float = def.get("scale", 1.0)
		var rot := deg_to_rad(def.get("rot", 0.0))
		var node: Node2D
		if def.has("skin"):
			node = _build_skin(def, tex, pivot, sc, rot)
		else:
			node = Node2D.new()
			var spr := Sprite2D.new()
			spr.texture = tex
			spr.centered = false
			spr.offset = -pivot
			spr.flip_h = def.get("flip", false)
			spr.scale = Vector2(sc, sc)
			spr.rotation = rot
			node.add_child(spr)
			var rt := RemoteTransform2D.new()
			rt.name = "to_" + def.name
			bones[def.bone].add_child(rt)
			parts_node.add_child(node)
			rt.remote_path = rt.get_path_to(node)
		node.name = def.name
		if node.get_parent() == null:
			parts_node.add_child(node)
		parts[def.name] = {"node": node, "def": def, "z": float(def.get("z", 0))}


func _build_skin(def: Dictionary, tex: Texture2D, pivot: Vector2, sc: float, rot: float) -> Polygon2D:
	## A grid mesh over the painted pixels, in rig space at rest, weighted to the skin's bones.
	##   chain:  bones in a line (arm -> elbow); weight moves to the next bone across each joint over `blend` px
	##   radial: everything on `base`, except near each listed bone's segment (within r px) where it follows it
	var skin: Dictionary = def.skin
	var step: float = skin.get("step", 10)
	var img := tex.get_image()
	if img.is_compressed():
		img.decompress()
	var w := img.get_width()
	var h := img.get_height()
	var nx := int(ceil(w / step))
	var ny := int(ceil(h / step))
	var xf := Transform2D(rot, Vector2(sc, sc), 0.0, bone_ref[def.bone]) * Transform2D(0.0, -pivot)
	var flip: bool = def.get("flip", false)
	var index := {}
	var verts := PackedVector2Array()
	var uvs := PackedVector2Array()
	var polys: Array = []
	for cy in ny:
		for cx in nx:
			var used := false
			var x0 := int(cx * step)
			var y0 := int(cy * step)
			for yy in range(y0, mini(int(y0 + step) + 1, h), 2):
				for xx in range(x0, mini(int(x0 + step) + 1, w), 2):
					if img.get_pixel(xx, yy).a > 0.02:
						used = true
						break
				if used:
					break
			if not used:
				continue
			var quad := PackedInt32Array()
			for corner in [Vector2i(cx, cy), Vector2i(cx + 1, cy), Vector2i(cx + 1, cy + 1), Vector2i(cx, cy + 1)]:
				if not index.has(corner):
					var uv := Vector2(minf(corner.x * step, w), minf(corner.y * step, h))
					index[corner] = verts.size()
					uvs.append(uv)
					var tp := uv
					if flip:
						tp.x = w - uv.x
					verts.append(xf * tp)
				quad.append(index[corner])
			polys.append(quad)
	var poly := Polygon2D.new()
	poly.texture = tex
	poly.polygon = verts
	poly.uv = uvs                # mirrored parts keep the uv each vertex was made from
	poly.polygons = polys
	parts_node.add_child(poly)
	poly.skeleton = poly.get_path_to(skeleton)
	var names: Array = []
	var weights: Array = []
	if skin.mode == "chain":
		names = skin.bones
		weights = _chain_weights(verts, names, skin.get("blend", 20.0))
	else:
		names = [skin.base]
		var radii: Array = [0.0]
		for e in skin.bones:
			names.append(e[0])
			radii.append(e[1])
		weights = _radial_weights(verts, names, radii)
	for i in names.size():
		poly.add_bone(skeleton.get_path_to(bones[names[i]]), weights[i])
	return poly


func _segment_end(b: String) -> Vector2:
	var kids: Array = bone_children[b]
	if kids.size() > 0:
		return bone_ref[kids[0]]
	return bone_ref[b] + Vector2(0, 20)


func _chain_weights(verts: PackedVector2Array, names: Array, blend: float) -> Array:
	var out: Array = []
	for i in names.size():
		out.append(PackedFloat32Array())
		out[i].resize(verts.size())
	for v in verts.size():
		var p := verts[v]
		var w: Array = [1.0]
		for i in range(1, names.size()):
			var j: Vector2 = bone_ref[names[i]]
			var din: Vector2 = (j - bone_ref[names[i - 1]]).normalized()
			var dout: Vector2 = (_segment_end(names[i]) - j).normalized() if i < names.size() - 1 else din
			var d := (p - j).dot((din + dout).normalized())
			var f := smoothstep(-blend * 0.5, blend * 0.5, d)
			for k in w.size():
				w[k] *= (1.0 - f)
			w.append(f)
		for i in names.size():
			out[i][v] = w[i]
	return out


func _radial_weights(verts: PackedVector2Array, names: Array, radii: Array) -> Array:
	var out: Array = []
	for i in names.size():
		out.append(PackedFloat32Array())
		out[i].resize(verts.size())
	for v in verts.size():
		var p := verts[v]
		var w: Array = [0.0]
		var top := 0.0
		for i in range(1, names.size()):
			var a: Vector2 = bone_ref[names[i]]
			var b := _segment_end(names[i])
			var q := Geometry2D.get_closest_point_to_segment(p, a, b)
			var f := clampf(1.0 - p.distance_to(q) / float(radii[i]), 0.0, 1.0)
			f = f * f * (3.0 - 2.0 * f)
			w.append(f)
			top = maxf(top, f)
		w[0] = 1.0 - top
		var sum := 0.0
		for x in w:
			sum += x
		for i in names.size():
			out[i][v] = w[i] / maxf(sum, 1e-5)
	return out


func _add_spring(s: Dictionary) -> void:
	var b: String = s.bone
	var tip := Vector2(0, s.get("len", 0.0))
	if tip == Vector2.ZERO:
		tip = _segment_end(b) - bone_ref[b]
	_springs.append({"bone": b, "mode": s.get("mode", "jiggle"), "spring": Spring2.new(s.get("freq", 3.0), s.get("damp", 0.5)),
		"limit": float(s.get("limit", 20.0)), "tip": tip, "gain": float(s.get("gain", 1.0))})


# ---------------------------------------------------------------- API

func play(clip: String, blend := -1.0) -> void:
	if not clips.has(clip) or clip == clip_name:
		return
	var c: Dictionary = clips[clip]
	_prev_clip = clip_name
	_prev_t = clip_t
	clip_name = clip
	clip_t = 0.0
	_blend_len = blend if blend >= 0.0 else float(c.get("blend", 0.15))
	_blend = 0.0 if _blend_len > 0.0 and _prev_clip != "" else 1.0
	_group_keyed.clear()
	_reset_z()
	for g in c.get("groups", {}):
		_group_keyed[g] = true
	for g in c.get("set", {}):
		set_overlay(g, c.set[g])


func set_facing(v: String, mirror := false) -> void:
	view = v
	var vd: Dictionary = data.get("views", {}).get(v, {})
	mirrored = mirror != bool(vd.get("mirror", false))
	body.scale.x = -1.0 if mirrored else 1.0
	_view_bone_off.clear()
	var bo: Dictionary = vd.get("bone_offset", {})
	for b in bo:
		_view_bone_off[b] = Vector2(bo[b][0], bo[b][1])
	var ps: Dictionary = vd.get("part_scale", {})
	for n in parts:
		var p: Dictionary = parts[n]
		if p.node.get_child_count() > 0 and p.node.get_child(0) is Sprite2D:
			var sc: float = ps.get(n, p.def.get("scale", 1.0))
			(p.node.get_child(0) as Sprite2D).scale = Vector2(sc, sc)
	_reset_z()
	_apply_groups()


func _reset_z() -> void:
	## draw order back to the view's (a clip's z keys only last while it plays)
	var zo: Dictionary = data.get("views", {}).get(view, {}).get("z", {})
	for n in parts:
		var p: Dictionary = parts[n]
		p.z = float(zo.get(n, p.def.get("z", 0)))
	_sort_parts()


func set_overlay(group: String, state: String) -> void:
	groups[group] = state
	_apply_groups()


func attach_prop(tex: Texture2D, bone := "prop", pivot := Vector2(-1, -1), sc := 1.0, z := 7.5, pname := "prop",
		region := Rect2()) -> Node2D:
	## a held thing (a dish, a coin) on a bone, in the draw order like any part; region crops the texture
	detach_prop(pname)
	var node := Node2D.new()
	node.name = pname
	var spr := Sprite2D.new()
	spr.texture = tex
	if region.has_area():
		spr.region_enabled = true
		spr.region_rect = region
	spr.centered = pivot.x < 0
	if pivot.x >= 0:
		spr.offset = -pivot
	spr.scale = Vector2(sc, sc)
	node.add_child(spr)
	parts_node.add_child(node)
	var rt := RemoteTransform2D.new()
	rt.name = "to_" + pname
	bones[bone].add_child(rt)
	rt.remote_path = rt.get_path_to(node)
	parts[pname] = {"node": node, "def": {"name": pname, "z": z}, "z": z, "remote": rt}
	_sort_parts()
	return node


func detach_prop(pname := "prop") -> void:
	if parts.has(pname) and parts[pname].has("remote"):
		parts[pname].remote.queue_free()
		parts[pname].node.queue_free()
		parts.erase(pname)


func nudge(bone: String, impulse: Vector2) -> void:
	for s in _springs:
		if s.bone == bone:
			s.spring.vel += impulse


func bone_global(b: String) -> Vector2:
	return bones[b].global_position


# ---------------------------------------------------------------- per frame

func _process(delta: float) -> void:
	if data.is_empty():
		return
	var dt := delta * time_scale
	_advance(dt)
	var pose := _sample(clip_name, clip_t)
	if _blend < 1.0 and _prev_clip != "":
		var a := _sample(_prev_clip, _prev_t)
		var k := smoothstep(0.0, 1.0, _blend)
		pose = _mix(a, pose, k)
	_apply_pose(pose, dt)
	_auto_blink(dt)


func _advance(dt: float) -> void:
	if clip_name == "":
		return
	var c: Dictionary = clips[clip_name]
	var length: float = c.get("len", 1.0)
	var t0 := clip_t
	clip_t += dt
	for e in c.get("events", []):
		var et: float = e[0]
		if (t0 <= et and et < clip_t) or (c.get("loop", false) and clip_t >= length and et < clip_t - length):
			clip_event.emit(e[1])
	for g in c.get("groups", {}):
		var st := _step_key(c.groups[g], fposmod(clip_t, length) if c.get("loop", false) else minf(clip_t, length))
		if st != "" and groups.get(g, "") != st:
			set_overlay(g, st)
	for pz in c.get("z", {}):
		var zv := float(_step_key(c.z[pz], fposmod(clip_t, length) if c.get("loop", false) else minf(clip_t, length), "0"))
		if parts.has(pz) and parts[pz].z != zv:
			parts[pz].z = zv
			_sort_parts()
	if c.get("loop", false):
		clip_t = fposmod(clip_t, length)
	elif clip_t >= length:
		var done := clip_name
		clip_t = length
		clip_finished.emit(done)
		if c.has("next") and clip_name == done:
			play(c.next)
	if _blend < 1.0:
		_prev_t += dt
		var pc: Dictionary = clips.get(_prev_clip, {})
		if pc.get("loop", false):
			_prev_t = fposmod(_prev_t, float(pc.get("len", 1.0)))
		else:
			_prev_t = minf(_prev_t, float(pc.get("len", 1.0)))
		_blend = minf(1.0, _blend + dt / maxf(_blend_len, 1e-4))


func _step_key(keys: Array, t: float, dflt := "") -> String:
	var v := dflt
	for k in keys:
		if float(k[0]) <= t + 1e-6:
			v = str(k[1])
	return v


func _sample(clip: String, t: float) -> Dictionary:
	## bone -> {"rot": deg, "pos": Vector2, "scl": Vector2}
	var out := {}
	if clip == "" or not clips.has(clip):
		return out
	var c: Dictionary = clips[clip]
	var length: float = c.get("len", 1.0)
	var loop: bool = c.get("loop", false)
	for b in c.get("tracks", {}):
		var tr: Dictionary = c.tracks[b]
		var lt := t - float(tr.get("lag", 0.0))
		lt = fposmod(lt, length) if loop else clampf(lt, 0.0, length)
		var r := {"rot": 0.0, "pos": Vector2.ZERO, "scl": Vector2.ONE}
		if tr.has("rot"):
			r.rot = _curve(tr.rot, lt, length, loop, 1)[0]
		if tr.has("pos"):
			var p := _curve(tr.pos, lt, length, loop, 2)
			r.pos = Vector2(p[0], p[1])
		if tr.has("sq"):
			var s: float = _curve(tr.sq, lt, length, loop, 1)[0]
			r.scl = Vector2(1.0 / s, s)          # squash and stretch keep the area
		out[b] = r
	return out


func _curve(keys: Array, t: float, length: float, loop: bool, dim: int) -> Array:
	## keys: [t, v..., "ease"?]; the ease shapes the segment that starts at that key
	var n := keys.size()
	if n == 1:
		return keys[0].slice(1, 1 + dim)
	var i := n - 1
	for k in n:
		if float(keys[k][0]) > t:
			i = k - 1
			break
	var a: Array
	var b: Array
	var ta: float
	var tb: float
	if i < 0:
		if not loop:
			return keys[0].slice(1, 1 + dim)
		a = keys[n - 1]
		b = keys[0]
		ta = float(a[0]) - length
		tb = float(b[0])
	elif i == n - 1:
		if not loop:
			return keys[n - 1].slice(1, 1 + dim)
		a = keys[n - 1]
		b = keys[0]
		ta = float(a[0])
		tb = float(b[0]) + length
	else:
		a = keys[i]
		b = keys[i + 1]
		ta = float(a[0])
		tb = float(b[0])
	var u := clampf((t - ta) / maxf(tb - ta, 1e-5), 0.0, 1.0)
	var ease_name: String = a[1 + dim] if a.size() > 1 + dim else "io"
	u = _ease(u, ease_name)
	var out: Array = []
	for d in dim:
		out.append(lerpf(float(a[1 + d]), float(b[1 + d]), u))
	return out


func _ease(u: float, e: String) -> float:
	match e:
		"lin":
			return u
		"in":                     # slow out of the key, fast into the next
			return u * u
		"out":                    # fast out, slow into the next
			return 1.0 - (1.0 - u) * (1.0 - u)
		"hard":                   # snaps into the next key (an impact)
			return 1.0 - pow(1.0 - u, 3.0)
		"hold":
			return 0.0
		_:                        # slow in, slow out
			return u * u * (3.0 - 2.0 * u)


func _mix(a: Dictionary, b: Dictionary, k: float) -> Dictionary:
	var out := {}
	var zero := {"rot": 0.0, "pos": Vector2.ZERO, "scl": Vector2.ONE}
	for n in a.keys() + b.keys():
		if out.has(n):
			continue
		var pa: Dictionary = a.get(n, zero)
		var pb: Dictionary = b.get(n, zero)
		out[n] = {"rot": lerpf(pa.rot, pb.rot, k), "pos": pa.pos.lerp(pb.pos, k), "scl": pa.scl.lerp(pb.scl, k)}
	return out


func _apply_pose(pose: Dictionary, dt: float) -> void:
	var by_bone := {}
	for s in _springs:
		by_bone[s.bone] = s
	for n in bone_names:
		var bone: Bone2D = bones[n]
		var p: Dictionary = pose.get(n, {})
		var rot := deg_to_rad(float(p.get("rot", 0.0)))
		var pos: Vector2 = bone.rest.origin + p.get("pos", Vector2.ZERO) + _view_bone_off.get(n, Vector2.ZERO)
		var scl: Vector2 = p.get("scl", Vector2.ONE)
		bone.transform = Transform2D(rot, scl, 0.0, pos)
		if by_bone.has(n) and dt > 0.0:
			_spring_bone(by_bone[n], bone, dt)
	_spring_ready = true


func _spring_bone(s: Dictionary, bone: Bone2D, dt: float) -> void:
	## Runs after the bone has its animated pose (its parents are final). Works in world space, so it reacts to
	## the body and to the rig itself moving; the result is put back in the parent's space, so a mirrored body is fine.
	var sp: Spring2 = s.spring
	var parent_xf: Transform2D = (bone.get_parent() as Node2D).global_transform
	var g := bone.global_transform
	var joint := g.origin
	var slide := -ground_velocity * dt
	if s.mode == "lag":
		if not _spring_ready:
			sp.snap(joint)
		sp.pos += slide
		var at := sp.step(joint, dt)
		var off: Vector2 = parent_xf.affine_inverse().basis_xform(at - joint) * float(s.gain)
		bone.position += off.limit_length(float(s.limit))
		return
	var tip: Vector2 = g * (s.tip as Vector2)
	var target := tip
	if s.mode == "pendulum":
		target = joint + Vector2(0, (s.tip as Vector2).length() * absf(global_scale.y))
	if not _spring_ready:
		sp.snap(target)
	sp.pos += slide
	var at := sp.step(target, dt)
	var inv := parent_xf.affine_inverse()
	var want := inv.basis_xform(at - joint)
	var have := inv.basis_xform(tip - joint)
	var lim := deg_to_rad(float(s.limit))
	var d := clampf(have.angle_to(want) * float(s.gain), -lim, lim)
	bone.rotation += d


func _auto_blink(dt: float) -> void:
	## a blink every few seconds (random, seeded per rig) while the eyes are open and the clip doesn't key them:
	## steps = [[state, seconds], ...], e.g. half -> closed -> half, then back to open
	var ab: Dictionary = data.get("auto_blink", {})
	if ab.is_empty():
		return
	var g: String = ab.group
	if _blink_left >= 0.0:
		_blink_left += dt
		var acc := 0.0
		for st in ab.steps:
			acc += float(st[1])
			if _blink_left < acc:
				if groups.get(g, "") != st[0]:
					set_overlay(g, st[0])
				return
		_blink_left = -1.0
		set_overlay(g, ab.open)
		return
	if _group_keyed.has(g) or groups.get(g, "") != ab.open:
		return
	_blink_in -= dt
	if _blink_in <= 0.0:
		_blink_in = _rng.randf_range(ab.every[0], ab.every[1])
		_blink_left = 0.0
		set_overlay(g, ab.steps[0][0])


func _apply_groups() -> void:
	for n in parts:
		var p: Dictionary = parts[n]
		var d: Dictionary = p.def
		var vis := true
		if d.has("view") and d.view != view:
			vis = false
		if d.has("group") and groups.get(d.group, "") != d.get("state", ""):
			vis = false
		(p.node as CanvasItem).visible = vis


func _sort_parts() -> void:
	var names := parts.keys()
	names.sort_custom(func(a, b): return parts[a].z < parts[b].z or (parts[a].z == parts[b].z and str(a) < str(b)))
	for i in names.size():
		parts_node.move_child(parts[names[i]].node, i)


func _merge_base(k: String) -> Dictionary:
	var c: Dictionary = clips[k].duplicate(true)
	if not c.has("base"):
		return c
	var base: Dictionary = _merge_base(c.base)
	var tracks: Dictionary = base.get("tracks", {}).duplicate(true)
	for b in c.get("tracks", {}):
		tracks[b] = c.tracks[b]
	for b in c.get("drop", []):
		tracks.erase(b)
	var out := base.duplicate(true)
	for key in c:
		out[key] = c[key]
	out.tracks = tracks
	out.erase("base")
	return out


static func _load_json(path: String) -> Variant:
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		push_error("Rig2D: cannot read " + path)
		return {}
	return JSON.parse_string(f.get_as_text())
