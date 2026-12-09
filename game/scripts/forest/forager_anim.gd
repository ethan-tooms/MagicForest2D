class_name ForagerAnim
extends Node2D
## FS-3a: the forager's front (S) walk, two ways, switchable with F9 (A -> B -> off):
##   A  rendered frames: a sheet painted pose by pose (tools/art/paintkit/export_forager_anim.py)
##   B  cut-out: parts painted once, posed here every frame with the same walk_pose as forager_walk.py
##   off the FS-2 placeholder (static sprite + step-bob)
## The cycle phase is driven by distance walked along the ground, so the planted boot stays on the ground at any
## speed (walking toward the camera; walking away plays the cycle backwards; sideways is not handled in this test).
## Origin = the foot point; the player mirrors this node with scale.x = facing.

const MODES := ["a", "b", "off"]

var player: ForestPlayer
var mode := "a"
var phase := 0.0
var walking := false
var static_sprite: Sprite2D
var frames_a: Sprite2D
var cutout_b: Node2D
var part_mat: ShaderMaterial

var _meta_a: Dictionary
var _meta_b: Dictionary
var _parts := {}
var _pxu := 130.0 / 242.0
var _contact := 0.56
var _step_px := 0.0
var _lift_px := 0.0
var _cycle_px := 60.0
var _last_pos := Vector2.ZERO


func setup(p: ForestPlayer, forager_sprite: Sprite2D, anim_dir: String, world_mat: ShaderMaterial,
		glow_mat: ShaderMaterial, look: Dictionary) -> void:
	player = p
	process_priority = -5   # after the player (-10), before the camera (0) and the lights (10)
	static_sprite = forager_sprite
	static_sprite.get_parent().remove_child(static_sprite)
	static_sprite.position = Vector2.ZERO
	add_child(static_sprite)
	_meta_a = JSON.parse_string(FileAccess.get_file_as_string(anim_dir.path_join("char_forager_walk_s.json")))
	_meta_b = JSON.parse_string(FileAccess.get_file_as_string(anim_dir.path_join("cutout.json")))
	var w: Dictionary = _meta_b["walk"]
	_pxu = float(w["px_per_unit"])
	_contact = float(w["contact"])
	_step_px = float(w["step_units_px"])
	_lift_px = float(w["lift_px"])
	_cycle_px = float(w["cycle_ground_px"])
	_build_a(anim_dir, world_mat, glow_mat)
	_build_b(anim_dir, glow_mat, look)
	_last_pos = player.global_position
	set_mode(mode)


func _ctex(base: String, emission: bool) -> CanvasTexture:
	var ct := CanvasTexture.new()
	ct.diffuse_texture = load(base + ".png")
	ct.normal_texture = load(base + "_n.png")
	if emission:
		ct.specular_texture = load(base + "_e.png")
		ct.specular_color = Color.WHITE
	else:
		ct.specular_color = Color.BLACK
	return ct


func _build_a(dir: String, world_mat: ShaderMaterial, glow_mat: ShaderMaterial) -> void:
	var m := _meta_a
	frames_a = Sprite2D.new()
	frames_a.name = "FramesA"
	frames_a.texture = _ctex(dir.path_join(m["key"]), true)
	frames_a.hframes = int(m["frames"])
	frames_a.centered = false
	frames_a.offset = -Vector2(m["foot"][0], m["foot"][1])
	frames_a.material = world_mat
	add_child(frames_a)
	var gl := Sprite2D.new()
	gl.name = "Glow"
	gl.texture = load(dir.path_join(m["key"] + "_g.png"))
	gl.hframes = int(m["frames"])
	gl.centered = false
	var pad := float(m["glow_pad"])
	var k := float(m["glow_scale"])
	gl.offset = -(Vector2(m["foot"][0], m["foot"][1]) + Vector2(pad, pad)) / k
	gl.scale = Vector2(k, k)
	gl.material = glow_mat
	frames_a.add_child(gl)


func _build_b(dir: String, glow_mat: ShaderMaterial, look: Dictionary) -> void:
	part_mat = ShaderMaterial.new()
	part_mat.shader = preload("res://shaders/forest/fs_part.gdshader")
	part_mat.set_shader_parameter("ground_compress", look["ground_y_compress"])
	part_mat.set_shader_parameter("emission_k", look["emission_k"])
	cutout_b = Node2D.new()
	cutout_b.name = "CutoutB"
	add_child(cutout_b)
	for p: Dictionary in _meta_b["parts"]:
		var s := Sprite2D.new()
		s.name = p["name"]
		s.texture = _ctex(dir.path_join("cutout").path_join(p["name"]), p["emission"])
		s.centered = false
		s.material = part_mat
		s.set_meta("origin", Vector2(p["origin"][0], p["origin"][1]))
		cutout_b.add_child(s)
		_parts[p["name"]] = s
		if p["emission"]:
			var gl := Sprite2D.new()
			gl.name = "Glow"
			gl.texture = load(dir.path_join("cutout").path_join(p["name"] + "_g.png"))
			gl.centered = false
			var pad := float(_meta_b["glow_pad"])
			var k := float(_meta_b["glow_scale"])
			gl.scale = Vector2(k, k)
			gl.set_meta("pad", pad / k)
			gl.material = glow_mat
			s.add_child(gl)
	_pose_b(_rest())


func set_mode(m: String) -> void:
	mode = m
	player.bob_enabled = mode == "off"
	_show()


func cycle_mode() -> String:
	set_mode(MODES[(MODES.find(mode) + 1) % MODES.size()])
	return mode


func _show() -> void:
	var anim := walking and mode != "off"
	static_sprite.visible = not anim
	frames_a.visible = anim and mode == "a"
	cutout_b.visible = anim and mode == "b"


# ------------------------------------------------------------------------------------------- per frame
func _process(_delta: float) -> void:
	# runs after the player (priority -10) and before the camera / lighting
	var pos := player.global_position
	var d := pos - _last_pos
	_last_pos = pos
	var g := Vector2(d.x, d.y / player.tuning.vertical_factor)
	var dist := g.length()
	var was := walking
	walking = player.ground_speed() > 8.0
	if walking:
		var sgn := -1.0 if g.y < -0.3 * dist else 1.0
		phase = fposmod(phase + sgn * dist / _cycle_px, 1.0)
	else:
		phase = 0.0
	if was != walking:
		_show()
	if not walking or mode == "off":
		return
	if mode == "a":
		frames_a.frame = int(phase * frames_a.hframes) % frames_a.hframes
	else:
		part_mat.set_shader_parameter("foot_world", pos)
		_pose_b(walk_pose(phase))


func shown_phase() -> float:
	"""The phase actually on screen (method A shows the frame's sample phase)."""
	if mode == "a":
		return float(frames_a.frame) / frames_a.hframes
	return phase


# ------------------------------------------------------------------------------------------- walk (port of forager_walk.py)
func _rest() -> Dictionary:
	return {"bob": 0.0, "foot0": Vector2.ZERO, "foot1": Vector2.ZERO, "bhand": Vector2.ZERO, "fhand": Vector2.ZERO,
		"pole_rot": 0.0, "lantern_rot": 0.0, "hem_dx": 0.0, "hem_lift": 0.0, "scarf_dx": 0.0, "basket_dy": 0.0,
		"head_dy": 0.0}


func _ease(u: float) -> float:
	return u * u * (3.0 - 2.0 * u)


func foot(phi: float) -> Vector2:
	"""Boot offset in 1x px (same curve as forager_walk.foot)."""
	var D := _step_px
	phi = fposmod(phi, 1.0)
	if phi < _contact:
		return Vector2(0.0, D / 2.0 - D * (phi / _contact))
	var u := (phi - _contact) / (1.0 - _contact)
	return Vector2(0.0, -D / 2.0 + D * _ease(u) - _lift_px * sin(PI * u))


func walk_pose(phi: float) -> Dictionary:
	"""px values (amplitudes from forager_walk.walk_pose, which is in design units)."""
	var k := _pxu
	var s2 := sin(TAU * phi)
	var swing1 := 1.0 if fposmod(phi + 0.5, 1.0) >= _contact else 0.0
	var swing0 := 1.0 if fposmod(phi, 1.0) >= _contact else 0.0
	return {
		"bob": 3.2 * cos(2.0 * TAU * phi) * k,
		"foot0": foot(phi), "foot1": foot(phi + 0.5),
		"bhand": Vector2(-1.2 * s2, 4.0 * s2) * k,
		"fhand": Vector2(0.8 * s2, -2.5 * s2) * k,
		"pole_rot": -0.05 * s2,
		"lantern_rot": 0.10 * sin(TAU * phi - 0.9),
		"hem_dx": 1.6 * sin(TAU * phi - 0.5) * k,
		"hem_lift": 3.0 * (swing1 - swing0) * k,
		"scarf_dx": 2.2 * sin(TAU * phi - 1.1) * k,
		"basket_dy": 1.4 * cos(2.0 * TAU * phi - 0.9) * k,
		"head_dy": 0.9 * cos(2.0 * TAU * phi - 0.7) * k,
	}


func _v(a) -> Vector2:
	return Vector2(a[0], a[1])


func _place(s: Sprite2D, pivot: Vector2, xf: Transform2D) -> void:
	"""Pose part s: its texture keeps its rest place relative to pivot; xf maps the pivot frame into the pose."""
	s.offset = (s.get_meta("origin") as Vector2) - pivot
	s.transform = xf
	var gl := s.get_node_or_null("Glow") as Sprite2D
	if gl:
		var pad: float = gl.get_meta("pad")
		gl.position = s.offset - Vector2(pad, pad) * gl.scale.x


func _pose_b(P: Dictionary) -> void:
	var rig: Dictionary = _meta_b["rig"]
	var bob: float = P["bob"]
	var down := Vector2(0, bob)
	_place(_parts["basket"], Vector2.ZERO, Transform2D(0.0, Vector2(0, bob + P["basket_dy"])))
	for arm in [["barm", "bmitt", "bhand"], ["farm", "fmitt", "fhand"]]:
		var a := _v(rig[arm[0]]["a"])
		var b := _v(rig[arm[0]]["b"])
		var h: Vector2 = P[arm[2]]
		var b2 := b + h
		var rot := (b2 - a).angle() - (b - a).angle()
		var sc := (b2 - a).length() / (b - a).length()
		_place(_parts[arm[0]], a, Transform2D(rot, Vector2(sc, sc), 0.0, a + down))
		_place(_parts[arm[1]], Vector2.ZERO, Transform2D(0.0, h + down))
	for i in 2:
		var leg: Dictionary = rig["leg%d" % i]
		var top := _v(leg["top"])
		var low := _v(leg["low"])
		var f: Vector2 = P["foot%d" % i]
		var sy := (low.y + f.y - (top.y + bob)) / (low.y - top.y)
		_place(_parts["leg%d" % i], top, Transform2D(Vector2(1, 0), Vector2(f.x / (low.y - top.y), sy), top + down))
		_place(_parts["boot%d" % i], Vector2.ZERO, Transform2D(0.0, f))
	var y0: float = rig["hem"]["y0"]
	var y1: float = rig["hem"]["y1"]
	var kx: float = P["hem_dx"] / (y1 - y0) * 0.6
	var th: float = -P["hem_lift"] / (50.0 * _pxu) * 0.5
	for n in ["cloak", "apron", "belt"]:
		var piv := Vector2(0, y0)
		_place(_parts[n], piv, Transform2D(Vector2(cos(th), sin(th)), Vector2(kx, 1.0), piv + down))
	var sy0: float = rig["scarf_y0"]
	_place(_parts["scarf"], Vector2(0, sy0),
		Transform2D(Vector2(1, 0), Vector2(P["scarf_dx"] / (40.0 * _pxu), 1.0), Vector2(0, sy0) + down))
	var fh := _v(rig["fhand"])
	var hook := _v(rig["hook"])
	var off: Vector2 = P["fhand"] + down
	var ang: float = P["pole_rot"]
	_place(_parts["pole"], fh, Transform2D(ang, fh + off))
	var hook2 := fh + (hook - fh).rotated(ang) + off
	_place(_parts["lantern"], hook, Transform2D(P["lantern_rot"], hook2))
	_place(_parts["head"], Vector2.ZERO, Transform2D(0.0, Vector2(0, bob + P["head_dy"])))


# ------------------------------------------------------------------------------------------- foot-slide probe
func planted_boot_world_y() -> Array:
	"""[boot index in contact (or -1), world y of its sole offset] for the pose on screen."""
	var ph := shown_phase()
	for i in 2:
		var p := fposmod(ph + 0.5 * i, 1.0)
		if p < _contact:
			return [i, player.global_position.y + foot(ph + 0.5 * i).y]
	return [-1, 0.0]
