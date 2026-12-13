class_name GreyboxClearing
extends Node2D
## G-1 / B10 R-3: one clearing of the night, drawn with placeholder shapes (scripts/run/clearing_layout.gd) and lit by
## the forest's lights (shaders/run/greybox.gdshader). The forager, her animation, lantern and camera are the slice's.
## Every placeholder is drawn by one function per kind (_draw_kind), so the real art replaces it one kind at a time.

signal sketched(creature: String, behaviour: String)
signal exit_reached(slot: String)
signal caught                        # the Gloamjaw's catch: the director ejects you to the next clearing
signal message(text: String)
signal station_used(id: String)       # G-2: the hub's stations
signal story(kind: String, id: String)  # G-3: a note or the camp was found

const T := preload("res://scripts/run/run_tuning.gd")
const HARVEST := {"glowcap": "pluck", "fen_pearl_rice": "hold", "thornberry": "timed", "moonroot_sap": "steady_dark"}
const DIR_VEC := {"e": Vector2(1, 0), "se": Vector2(1, 1), "s": Vector2(0, 1), "sw": Vector2(-1, 1), "w": Vector2(-1, 0),
	"nw": Vector2(-1, -1), "n": Vector2(0, -1), "ne": Vector2(1, -1)}

const SLICE_DIR := "res://assets/forest/clearing_01"
const PICK_RANGE := 80.0
const AMBER := Color("#ffb066")       # D-039: the reserved "you can use this" colour

const LOOK := {
	"hollow": {"ambient": [0.20, 0.25, 0.42], "moon_rim_color": "#9ab0f0", "moon_rim_k": 0.55, "fog": Color("#26344e")},
	"fen": {"ambient": [0.20, 0.27, 0.42], "moon_rim_color": "#b0d0f0", "moon_rim_k": 0.65, "fog": Color("#2a3e4a")},
	"thorn": {"ambient": [0.22, 0.19, 0.30], "moon_rim_color": "#b09ad0", "moon_rim_k": 0.45, "fog": Color("#3a2a2e")},
	"deep": {"ambient": [0.15, 0.16, 0.32], "moon_rim_color": "#a8b8ff", "moon_rim_k": 0.6, "fog": Color("#1c2240")},
	"market": {"ambient": [0.30, 0.25, 0.40], "moon_rim_color": "#c8b0f0", "moon_rim_k": 0.4, "fog": Color("#2a2238")},   # G-4
}

var L: Dictionary
var lighting: FsLighting
var world: Node2D
var player: ForestPlayer
var anim: ForagerAnim
var camera: FollowCamera
var tuning: PlayerTuning
var spawns: Array = []               # [{id, pos, node, ring, light, picked, q?, false_light?, owner?, kind?}]
var creatures: Array = []
var lures_out: Array = []            # [{pos, node, light, life}]
var water_polys: Array = []
var warning := 0.0                   # 0..1: the Gloamjaw's warning (the director darkens the screen edge)
var flash := 0.0                     # a hit
var _meter: Node2D
var _meter_fill: Polygon2D
var _meter_mark: Polygon2D
var _harvest := {}                   # the active harvest action: {i, kind, t, fill}
var _n_light := 0
var _mats := {}
var _picking := -1
var _lantern_k := 1.0
var _clock := 0.0
var _exits_armed := false


func setup(layout: Dictionary) -> void:
	L = layout
	var area := String(L["area"])
	lighting = FsLighting.new()
	lighting.name = "Lighting"
	add_child(lighting)
	var look: Dictionary = LOOK[area].duplicate()
	var fog_a := 0.3
	if String(L.get("kind", "")) != "hub":            # G-3 (D-063): tonight's moon and weather
		var k := Conditions.ambient_k()
		look["ambient"] = [look["ambient"][0] * k, look["ambient"][1] * k, look["ambient"][2] * k]
		fog_a = Conditions.fog_alpha()
	lighting.set_look(look)
	var fog: Color = look["fog"]
	RenderingServer.global_shader_parameter_set("fs_fog", Vector4(fog.r, fog.g, fog.b, fog_a))
	RenderingServer.global_shader_parameter_set("fs_mist_layers", 0)
	tuning = load("res://data/player_tuning.tres") if ResourceLoader.exists("res://data/player_tuning.tres") else PlayerTuning.new()
	_build_ground()
	world = Node2D.new()
	world.name = "World"
	world.y_sort_enabled = true
	add_child(world)
	for d in L["wall"]:
		_place(String(d["kind"]), d["pos"], float(d["r"]), true)
	for d in L["props"]:
		_place(String(d["kind"]), d["pos"], float(d["r"]))
	for d in L["foliage"]:
		_place("foliage", d["pos"], float(d["r"]))
	for d in L.get("decor", []):
		_place(String(d["kind"]), d["pos"], float(d["r"]))
	for w in L["water"]:
		water_polys.append(w)
	_build_landmark()
	_build_spawns()
	_build_player()
	_build_meter()
	_build_creatures()
	_build_collision()
	_build_exits()
	camera = FollowCamera.new()
	camera.target = player
	camera.tuning = tuning
	camera.plate_rect = Rect2(-L["rx"] * 1.25, -L["ry"] * 1.55, L["rx"] * 2.5, L["ry"] * 2.9)
	camera.framing_offset = Vector2(0, -60)
	add_child(camera)
	camera.make_current()
	camera.snap()
	if KIT_ON:
		_add_ambient()


# ------------------------------------------------------------------ G-4 rev 4: liveliness (ambient particles)
static var _dot: Texture2D


static func soft_dot() -> Texture2D:
	if _dot == null:
		var g := Gradient.new()
		g.set_color(0, Color(1, 1, 1, 1))
		g.set_color(1, Color(1, 1, 1, 0))
		var t := GradientTexture2D.new()
		t.gradient = g
		t.fill = GradientTexture2D.FILL_RADIAL
		t.fill_from = Vector2(0.5, 0.5)
		t.fill_to = Vector2(1.0, 0.5)
		t.width = 32
		t.height = 32
		_dot = t
	return _dot


static func emitter(parent: Node, pos: Vector2, cfg: Dictionary) -> CPUParticles2D:
	"""A soft particle emitter. cfg: amount, life, rect (Vector2 half-size) or radius, vel (Vector2 dir), speed [a, b],
	gravity, size [a, b], color, fade, additive, spread, z."""
	var p := CPUParticles2D.new()
	p.position = pos
	p.texture = soft_dot()
	p.amount = int(cfg.get("amount", 20))
	p.lifetime = float(cfg.get("life", 3.0))
	p.preprocess = p.lifetime
	if cfg.has("rect"):
		p.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
		p.emission_rect_extents = cfg["rect"]
	elif cfg.has("radius"):
		p.emission_shape = CPUParticles2D.EMISSION_SHAPE_SPHERE
		p.emission_sphere_radius = float(cfg["radius"])
	p.direction = cfg.get("vel", Vector2(0, -1))
	p.spread = float(cfg.get("spread", 25.0))
	var sp: Array = cfg.get("speed", [10.0, 30.0])
	p.initial_velocity_min = float(sp[0])
	p.initial_velocity_max = float(sp[1])
	p.gravity = cfg.get("gravity", Vector2.ZERO)
	var sz: Array = cfg.get("size", [0.2, 0.5])
	p.scale_amount_min = float(sz[0])
	p.scale_amount_max = float(sz[1])
	var col: Color = cfg.get("color", Color.WHITE)
	var ramp := Gradient.new()
	ramp.set_color(0, Color(col, 0.0))
	ramp.add_point(0.2, col)
	ramp.add_point(0.75, Color(col, col.a * 0.8))
	ramp.set_color(ramp.get_point_count() - 1, Color(col, 0.0))
	p.color_ramp = ramp
	if cfg.get("additive", false):
		var m := CanvasItemMaterial.new()
		m.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
		p.material = m
	if cfg.has("grow"):
		var c := Curve.new()
		c.add_point(Vector2(0, 0.5))
		c.add_point(Vector2(1, float(cfg["grow"])))
		p.scale_amount_curve = c
	p.angular_velocity_min = -float(cfg.get("spin", 0.0))
	p.angular_velocity_max = float(cfg.get("spin", 0.0))
	p.z_index = int(cfg.get("z", 30))
	parent.add_child(p)
	return p


func _add_ambient() -> void:
	"""Slow, small motion everywhere, never louder than the things you can act on (critic rule)."""
	var area := String(L.get("area", ""))
	var r := Vector2(float(L.get("rx", 600)) * 0.9, float(L.get("ry", 400)) * 0.9)
	match area:
		"hollow":
			if String(L.get("kind", "")) == "hub":
				return
			emitter(self, Vector2(0, -60), {"amount": 26, "life": 6.0, "rect": r, "vel": Vector2(0.3, -1), "spread": 60.0,
				"speed": [4.0, 14.0], "size": [0.18, 0.32], "color": Color(0.55, 1.0, 0.95, 0.85), "additive": true})   # fireflies
			emitter(self, Vector2(0, -60), {"amount": 30, "life": 9.0, "rect": r, "vel": Vector2(0.4, -1), "spread": 40.0,
				"speed": [3.0, 9.0], "size": [0.08, 0.16], "color": Color(0.75, 0.7, 1.0, 0.5), "additive": true})     # spores
		"fen":
			emitter(self, Vector2(0, -40), {"amount": 40, "life": 3.0, "rect": r, "vel": Vector2(1, 0), "spread": 180.0,
				"speed": [10.0, 26.0], "size": [0.06, 0.1], "color": Color(0.85, 0.95, 1.0, 0.6), "additive": true})   # midges
		"thorn":
			emitter(self, Vector2(0, -420), {"amount": 22, "life": 7.0, "rect": Vector2(r.x, 40), "vel": Vector2(0.3, 1), "spread": 20.0,
				"speed": [30.0, 60.0], "size": [0.35, 0.6], "color": Color(0.55, 0.2, 0.32, 0.9), "spin": 90.0,
				"gravity": Vector2(6, 8)})                                                                              # falling leaves
		"deep":
			emitter(self, Vector2(0, -60), {"amount": 34, "life": 10.0, "rect": r, "vel": Vector2(0, -1), "spread": 30.0,
				"speed": [3.0, 8.0], "size": [0.1, 0.2], "color": Color(0.8, 0.85, 1.0, 0.6), "additive": true})       # silver motes
		"market":
			emitter(self, Vector2(0, -200), {"amount": 16, "life": 8.0, "rect": Vector2(r.x, 200), "vel": Vector2(0.2, -1), "spread": 50.0,
				"speed": [3.0, 8.0], "size": [0.12, 0.22], "color": Color(1.0, 0.8, 0.55, 0.45), "additive": true})    # lantern dust


func spawn_at(slot: String) -> void:
	"""Put the forager just inside an exit, walking in (no exit fires until she has left its zone)."""
	var e: Dictionary = L["exits"][slot]
	player.global_position = e["pos"] - e["dir"] * 90.0
	player.autopilot_input = -_screen_dir(e["dir"])
	camera.snap()
	_exits_armed = false
	get_tree().create_timer(0.45).timeout.connect(func():
		player.autopilot_input = null
		_exits_armed = true)


func _screen_dir(v: Vector2) -> Vector2:
	return Vector2(v.x, v.y * 2.0).normalized()


# ------------------------------------------------------------------ materials
func _mat(standing: bool, emission := 0.0) -> ShaderMaterial:
	var key := "%s_%.2f" % [standing, emission]
	if not _mats.has(key):
		var m := ShaderMaterial.new()
		m.shader = preload("res://shaders/run/greybox.gdshader")
		m.set_shader_parameter("standing", standing)
		m.set_shader_parameter("emission", emission)
		_mats[key] = m
	return _mats[key]


func _poly(parent: Node2D, pts: PackedVector2Array, col: Color, standing := true, emission := 0.0) -> Polygon2D:
	var p := Polygon2D.new()
	p.polygon = pts
	p.color = col
	p.material = _mat(standing, emission)
	parent.add_child(p)
	return p


static func ellipse(c: Vector2, rx: float, ry: float, n := 20, wob := 0.0, ph := 0.0) -> PackedVector2Array:
	var pts := PackedVector2Array()
	for i in n:
		var a := TAU * i / n
		var k := 1.0 + wob * sin(a * 3.0 + ph) + wob * 0.5 * sin(a * 5.0 + ph * 2.0)
		pts.append(c + Vector2(cos(a) * rx * k, sin(a) * ry * k))
	return pts


func _add_light(name_: String, pos: Vector2, radius: Vector2, col: Color, power: float, height := 60.0) -> void:
	lighting.add_light({"name": name_, "pool": [pos.x, pos.y], "pos": [pos.x, pos.y - height], "radius": [radius.x, radius.y],
		"color": col.to_html(false), "power": power, "height": height})


# ------------------------------------------------------------------ ground
func _build_ground() -> void:
	var rec: Dictionary = L["recipe"]
	if false and KIT_ON and String(L["area"]) == "hollow":     # (G-4: replaced by the ground textures) floor tones pulled from the owner's Hollow paintings (violet moss, plum path)
		rec = rec.duplicate()
		rec["ground"] = Color("#2a2c48")
		rec["ground2"] = Color("#30304e")
		rec["path"] = Color("#4a3a4c")
		rec["wall"] = Color("#0e0c22")
	var g := Node2D.new()
	g.name = "Ground"
	g.z_index = -10
	add_child(g)
	_poly(g, PackedVector2Array([Vector2(-4000, -3000), Vector2(4000, -3000), Vector2(4000, 3000), Vector2(-4000, 3000)]),
		rec["wall"], false)
	var b: PackedVector2Array = L["boundary"]
	var outer := PackedVector2Array()
	for p in b:
		outer.append(p * 1.12)
	_poly(g, outer, Color(rec["ground2"]).darkened(0.35), false)
	var floor_poly := _poly(g, b, rec["ground"], false)
	var textured := KIT_ON and (KIT.has(String(L["area"])) or String(L["area"]) == "market")
	if textured:                              # G-4 (D-080): the owner's ground textures, mirrored so the tiles don't seam
		var garea := "hollow" if String(L["area"]) == "market" else String(L["area"])    # the market sits at the Hollow's edge
		floor_poly.texture = load("res://assets/kit/%s/ground.png" % garea)
		floor_poly.texture_repeat = CanvasItem.TEXTURE_REPEAT_MIRROR
		floor_poly.texture_scale = Vector2(1.6, 1.6)
		floor_poly.color = Color(0.85, 0.85, 0.9) if garea == String(L["area"]) else Color(0.62, 0.52, 0.52)   # market: quieter, so people read
		var rim := _poly(g, outer, Color(0.4, 0.4, 0.45), false)
		rim.texture = floor_poly.texture
		rim.texture_repeat = CanvasItem.TEXTURE_REPEAT_MIRROR
		rim.texture_scale = floor_poly.texture_scale
		g.move_child(rim, floor_poly.get_index())
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(L["id"])
	if textured:                              # G-4: a few of the owner's ground decals, off the paths
		var pool: Array = {"hollow": ["moss_a", "moss_b", "stones_a", "stones_c"], "fen": ["puddle_a", "puddle_b", "moss_c", "stones_b"],
			"thorn": ["leaves", "stones_a", "moss_b"], "deep": ["stones_a", "stones_c", "moss_c", "puddle_b"],
			"market": ["stones_a", "stones_c", "stones_b"]}[String(L["area"])]
		var drng := RandomNumberGenerator.new()
		drng.seed = hash(String(L["id"]) + "decal")
		for i in int(14 * ClearingLayout.SIZE):
			var c := Vector2(drng.randf_range(-0.85, 0.85) * L["rx"], drng.randf_range(-0.85, 0.85) * L["ry"])
			var t: Texture2D = load("res://assets/kit/decals/%s.png" % String(pool[drng.randi() % pool.size()]))
			var sp := Sprite2D.new()
			sp.texture = t
			sp.position = c
			var k := drng.randf_range(150.0, 260.0) / float(t.get_width())
			sp.scale = Vector2(k, k)
			sp.flip_h = drng.randf() < 0.5
			sp.modulate = Color(0.8, 0.8, 0.85, 0.85)
			sp.material = _mat(false)
			g.add_child(sp)
	for i in (0 if textured else int(9 * ClearingLayout.SIZE * ClearingLayout.SIZE * 0.7)):   # moss / soil patches so the floor isn't a flat colour
		var c := Vector2(rng.randf_range(-0.8, 0.8) * L["rx"], rng.randf_range(-0.8, 0.8) * L["ry"])
		_poly(g, ellipse(c, rng.randf_range(90, 200), rng.randf_range(50, 110), 18, 0.15, rng.randf() * TAU), rec["ground2"], false)
	for pth: PackedVector2Array in L["paths"]:
		var ln := Line2D.new()
		ln.points = pth
		ln.width = 74.0
		ln.default_color = Color(rec["path"], 0.75) if not (KIT_ON and KIT.has(String(L["area"]))) else Color(Color(rec["path"]).darkened(0.55), 0.45)
		ln.joint_mode = Line2D.LINE_JOINT_ROUND
		ln.begin_cap_mode = Line2D.LINE_CAP_ROUND
		ln.end_cap_mode = Line2D.LINE_CAP_ROUND
		ln.material = _mat(false)
		g.add_child(ln)
	for w: PackedVector2Array in L["water"]:
		var rim := PackedVector2Array()
		var c := Vector2.ZERO
		for p in w:
			c += p
		c /= w.size()
		for p in w:
			rim.append(c + (p - c) * 1.08)
		_poly(g, rim, Color("#1e2a2a"), false)
		_poly(g, w, Color("#1c3c48"), false, 0.18)
		_poly(g, ellipse(c + Vector2(-20, -10), 50, 14, 12), Color("#6a90b0"), false, 0.35)   # moon glint


# ------------------------------------------------------------------ props (one function per kind = one art swap each)
func _place(kind: String, pos: Vector2, r: float, wall := false) -> Node2D:
	var n := Node2D.new()
	n.position = pos
	n.name = kind
	world.add_child(n)
	_draw_kind(n, kind, r, wall)
	return n


# ------------------------------------------------------------------ art kits (G-4, D-080): the owner's four area sheets, cut by
# tools/art/cut_kit.py into assets/kit/<area>/. On by default; --no-kit for greybox. Entry: sprite pool, width as a multiple of r.
static var KIT_ON := true
const KIT := {
	"hollow": {
		"tree": [["tree_a", "tree_b"], 5.2],
		"rock": [["rock_l", "rock_m", "rock_m", "stump", "log"], 3.0],
		"fern": [["fern_a", "fern_b", "palecap_s", "palecap_m", "palecap_l", "bloom", "moss_mound", "rock_s"], 3.4],
		"foliage": [["bush_red", "bush_teal"], 2.9],
	},
	"fen": {
		"stilt_tree": [["willow_a", "willow_b"], 5.4],
		"hummock": [["hummock_a", "hummock_b", "roots", "driftlog"], 3.6],
		"reeds": [["pampas_a", "pampas_b", "pampas_c", "cattail_a", "cattail_b", "cattail_c", "lily_s"], 2.6],
		"foliage": [["pampas_a", "pampas_b", "pampas_c"], 2.9],
	},
	"thorn": {
		"thicket": [["thicket_a", "thicket_b", "thicket_c"], 3.2],
		"thorn_tree": [["thorn_tree_a", "thorn_tree_b"], 4.4],
		"shrub": [["shrub_a", "shrub_b", "bramble", "leaves_a", "leaves_b", "log"], 3.2],
		"foliage": [["shrub_a", "shrub_b"], 2.9],
	},
	"deep": {
		"root": [["column_twist", "hanging_a", "hanging_b", "trunk_sap", "stump_pool"], 3.0],
		"column": [["column_twist", "crystal_a", "crystal_b"], 3.4],
		"silver_fern": [["fern_a", "fern_b", "fern_c", "mushrooms", "crystal_c"], 3.4],
		"foliage": [["fern_a", "fern_b", "fern_c"], 2.9],
	},
}
var _kit_tex := {}


func _kit_sprite(parent: Node2D, tex_name: String, width: float, dk := 1.0, flip := false, wind := 0.0) -> Sprite2D:
	if not _kit_tex.has(tex_name):
		if tex_name.begins_with("res://"):
			_kit_tex[tex_name] = load(tex_name)
		elif "/" in tex_name:
			_kit_tex[tex_name] = load("res://assets/kit/" + tex_name + ".png")
		else:
			_kit_tex[tex_name] = load(("res://assets/kit/%s/" % _kit_area()) + tex_name + ".png")
	var t: Texture2D = _kit_tex[tex_name]
	var sp := Sprite2D.new()
	sp.texture = t
	var k := width / float(t.get_width())
	sp.scale = Vector2(k, k)
	sp.offset = Vector2(0, -t.get_height() * 0.47)          # node origin = the foot (the base of the leaves)
	sp.flip_h = flip
	sp.modulate = Color(dk, dk, dk)
	var key := "kit_%.3f" % wind
	if not _mats.has(key):
		var m := _mat(true).duplicate() as ShaderMaterial
		m.set_shader_parameter("glow_pick", 1.6)
		m.set_shader_parameter("wind", wind)
		m.set_shader_parameter("sway_top", 0.7)
		_mats[key] = m
	sp.material = _mats[key]
	parent.add_child(sp)
	return sp


func _kit_area() -> String:
	var a := String(L.get("area", "hollow"))
	return a if KIT.has(a) else "hollow"


func _kit_draw(n: Node2D, kind: String, r: float, wall: bool) -> bool:
	if not KIT_ON or not KIT.has(String(L.get("area", ""))) or not KIT[_kit_area()].has(kind):
		return false
	var rng := RandomNumberGenerator.new()
	rng.seed = int(n.position.x * 31 + n.position.y * 17)
	var pool: Array = KIT[_kit_area()][kind][0]
	var tex: String = pool[rng.randi() % pool.size()]
	if kind in ["tree", "rock", "stilt_tree", "thicket", "thorn_tree", "root", "column"]:
		_poly(n, ellipse(Vector2(0, 0), r * 1.1, r * 0.4, 16), Color(0, 0, 0, 0.35), false)
	var wind := {"fern": 0.022, "reeds": 0.03, "foliage": 0.02, "silver_fern": 0.02, "shrub": 0.016, "tree": 0.006,
		"stilt_tree": 0.008, "thorn_tree": 0.007, "thicket": 0.008}.get(kind, 0.0) as float      # G-4 rev 4: wind
	_kit_sprite(n, tex, r * float(KIT[_kit_area()][kind][1]) * rng.randf_range(0.9, 1.15), 0.6 if wall else 1.0, rng.randf() < 0.5, wind)
	return true


func _draw_kind(n: Node2D, kind: String, r: float, wall: bool) -> void:
	if _kit_draw(n, kind, r, wall):
		return
	var dk := 0.55 if wall else 1.0
	var shadow := ellipse(Vector2(0, 0), r * 0.9, r * 0.35, 16)
	match kind:
		"tree":
			_poly(n, shadow, Color(0, 0, 0, 0.35), false)
			_poly(n, PackedVector2Array([Vector2(-r * 0.22, 0), Vector2(r * 0.22, 0), Vector2(r * 0.16, -r * 2.2), Vector2(-r * 0.16, -r * 2.2)]), Color("#2c2420") * dk)
			_poly(n, ellipse(Vector2(0, -r * 2.5), r * 1.35, r * 1.0, 18, 0.12, r), Color("#22382e") * dk)
			_poly(n, ellipse(Vector2(r * 0.3, -r * 2.8), r * 0.7, r * 0.5, 14, 0.1, r), Color("#2e4a3a") * dk)
		"stilt_tree":
			_poly(n, shadow, Color(0, 0, 0, 0.35), false)
			for k in 3:
				var x := (k - 1) * r * 0.4
				_poly(n, PackedVector2Array([Vector2(x - 4, 0), Vector2(x + 4, 0), Vector2(r * 0.06, -r * 0.9), Vector2(-r * 0.06, -r * 0.9)]), Color("#3a3830") * dk)
			_poly(n, PackedVector2Array([Vector2(-r * 0.14, -r * 0.8), Vector2(r * 0.14, -r * 0.8), Vector2(r * 0.1, -r * 2.2), Vector2(-r * 0.1, -r * 2.2)]), Color("#3a3830") * dk)
			_poly(n, ellipse(Vector2(0, -r * 2.5), r * 1.2, r * 0.8, 18, 0.15, r), Color("#24403c") * dk)
		"rock":
			_poly(n, shadow, Color(0, 0, 0, 0.3), false)
			_poly(n, ellipse(Vector2(0, -r * 0.35), r, r * 0.7, 14, 0.12, r), Color("#4a4a56"))
			_poly(n, ellipse(Vector2(-r * 0.2, -r * 0.55), r * 0.5, r * 0.3, 10), Color("#5e6070"))
		"fern", "silver_fern":
			var c := Color("#3a6a4a") if kind == "fern" else Color("#8a94b8")
			for k in 6:
				var a := -PI / 2 + (k - 2.5) * 0.45
				var tip := Vector2(cos(a) * r * 1.4, sin(a) * r * 1.1 - r * 0.3)
				_poly(n, PackedVector2Array([Vector2(-3, 0), Vector2(3, 0), tip + Vector2(3, 0), tip]), c)
		"hummock":
			_poly(n, ellipse(Vector2(0, -r * 0.2), r * 1.2, r * 0.6, 16, 0.1, r), Color("#3e5a40"))
		"reeds", "foliage":
			var c2 := Color("#a8a88a") if kind == "reeds" else _foliage_color()
			var rng := RandomNumberGenerator.new()
			rng.seed = int(n.position.x * 7 + n.position.y * 13)
			_poly(n, ellipse(Vector2(0, 0), r, r * 0.4, 14), Color(0, 0, 0, 0.3), false)
			for k in 11:
				var x := rng.randf_range(-r, r)
				var h := rng.randf_range(r * 1.2, r * 2.0)
				var y := rng.randf_range(-r * 0.3, r * 0.3)
				_poly(n, PackedVector2Array([Vector2(x - 5, y), Vector2(x + 5, y), Vector2(x + rng.randf_range(-12, 12), y - h)]), c2.darkened(rng.randf() * 0.25))
		"thicket":
			_poly(n, shadow, Color(0, 0, 0, 0.35), false)
			_poly(n, ellipse(Vector2(0, -r * 0.8), r * 1.1, r * 0.95, 20, 0.18, r), Color("#3a1e30") * dk)
			_poly(n, ellipse(Vector2(r * 0.2, -r * 1.1), r * 0.6, r * 0.45, 14, 0.15, r), Color("#56283e") * dk)
			for k in 7:
				var a := TAU * k / 7.0
				var p := Vector2(cos(a) * r * 1.0, -r * 0.8 + sin(a) * r * 0.85)
				_poly(n, PackedVector2Array([p, p + Vector2(cos(a), sin(a)) * 16 + Vector2(-3, 0), p + Vector2(cos(a), sin(a)) * 16 + Vector2(3, 0)]), Color("#d8ccb0") * dk)
		"thorn_tree":
			_poly(n, shadow, Color(0, 0, 0, 0.35), false)
			_poly(n, PackedVector2Array([Vector2(-r * 0.2, 0), Vector2(r * 0.2, 0), Vector2(r * 0.05, -r * 2.4), Vector2(-r * 0.08, -r * 2.4)]), Color("#5a3424"))
			_poly(n, ellipse(Vector2(0, -r * 2.5), r * 1.1, r * 0.75, 12, 0.3, r), Color("#4a1e2e"))
		"shrub":
			_poly(n, ellipse(Vector2(0, -r * 0.5), r, r * 0.7, 14, 0.15, r), Color("#4e2a40"))
		"root":
			_poly(n, shadow, Color(0, 0, 0, 0.35), false)
			var pts := PackedVector2Array()
			for k in 13:
				var t := k / 12.0
				pts.append(Vector2(lerpf(-r * 1.5, r * 1.5, t), -sin(t * PI) * r * 1.6 + r * 0.1))
			for k in 13:
				var t := 1.0 - k / 12.0
				pts.append(Vector2(lerpf(-r * 1.5, r * 1.5, t) * 0.8, -sin(t * PI) * r * 1.2 + r * 0.1))
			_poly(n, pts, Color("#34344a") * dk)
		"column":
			_poly(n, shadow, Color(0, 0, 0, 0.35), false)
			_poly(n, PackedVector2Array([Vector2(-r * 0.5, 0), Vector2(r * 0.5, 0), Vector2(r * 0.4, -r * 4.0), Vector2(-r * 0.4, -r * 4.0)]), Color("#2c2c42") * dk)
		_:
			_poly(n, ellipse(Vector2(0, -r * 0.5), r, r * 0.7, 12), Color("#444444"))


func _foliage_color() -> Color:
	return {"hollow": Color("#2e5a40"), "fen": Color("#3e6450"), "thorn": Color("#5a2a44"), "deep": Color("#4a3e72")}[L["area"]]


func _build_landmark() -> void:
	var lm: Dictionary = L["landmark"]
	var p: Vector2 = lm["pos"]
	var n := Node2D.new()
	n.position = p
	n.name = "Landmark"
	world.add_child(n)
	match String(lm["kind"]):
		"cottage" when KIT_ON:
			_poly(n, ellipse(Vector2(0, 0), 190, 60, 18), Color(0, 0, 0, 0.35), false)
			_kit_sprite(n, "yard/cottage", 380.0)
			emitter(n, Vector2(-40, -470), {"amount": 14, "life": 4.5, "radius": 6.0, "vel": Vector2(0.25, -1), "spread": 12.0,
				"speed": [18.0, 30.0], "size": [0.6, 0.9], "grow": 3.0, "color": Color(0.55, 0.5, 0.65, 0.35),
				"gravity": Vector2(5, -4)})    # G-4 rev 4: chimney smoke
			_add_light("landmark", p + Vector2(80, 10), Vector2(380, 190), Color("#ffb066"), 0.7, 90)
		"cottage":
			_poly(n, PackedVector2Array([Vector2(-150, 0), Vector2(150, 0), Vector2(150, -150), Vector2(-150, -150)]), Color("#5a4a3c"))
			_poly(n, PackedVector2Array([Vector2(-180, -150), Vector2(180, -150), Vector2(0, -290)]), Color("#3a2a3a"))
			_poly(n, PackedVector2Array([Vector2(-30, 0), Vector2(30, 0), Vector2(30, -80), Vector2(-30, -80)]), Color("#2a1e1a"))
			_poly(n, PackedVector2Array([Vector2(60, -70), Vector2(110, -70), Vector2(110, -120), Vector2(60, -120)]), Color("#ffb066"), true, 1.2)
			_add_light("landmark", p + Vector2(80, 10), Vector2(380, 190), Color("#ffb066"), 0.7, 90)
		"mushroom_tree" when KIT_ON:
			_poly(n, ellipse(Vector2(0, 0), 170, 60, 20), Color(0, 0, 0, 0.35), false)
			_kit_sprite(n, "hollow/glowcap_l", 420.0)
			_add_light("landmark", p, Vector2(460, 230), Color("#5fe0e8"), 1.0, 200)
		"mushroom_tree":
			_poly(n, PackedVector2Array([Vector2(-30, 0), Vector2(30, 0), Vector2(20, -220), Vector2(-20, -220)]), Color("#cfc6b0"))
			_poly(n, ellipse(Vector2(0, -240), 190, 80, 24, 0.06), Color("#3ab8c8"), true, 0.9)
			_add_light("landmark", p, Vector2(420, 210), Color("#5fe0e8"), 0.9, 200)
		"drowned_willow" when KIT_ON:
			_poly(n, ellipse(Vector2(0, 10), 240, 90, 24, 0.1), Color("#1c3c48"), false, 0.25)
			water_polys.append(_offset(ellipse(Vector2(0, 10), 240, 90, 24, 0.1), p))
			_kit_sprite(n, "fen/willow_b", 420.0)
			for k in 3:
				var lp := _kit_sprite(n, "fen/" + ["lily_l", "lily_m", "lily_s"][k], 70.0 - k * 12)
				lp.position = Vector2(-150 + k * 140, 40 - (k % 2) * 30)
			_add_light("landmark", p, Vector2(380, 190), Color("#5ad0c0"), 0.6, 40)
		"root_arch" when KIT_ON and String(L.get("area", "")) == "deep":
			_kit_sprite(n, "deep/arch_a", 460.0)
			_add_light("landmark", p + Vector2(0, 20), Vector2(260, 130), Color("#5fe0e8"), 0.35, 120)
		"moonroot" when KIT_ON:
			_poly(n, ellipse(Vector2(0, 0), 220, 80, 20), Color(0, 0, 0, 0.35), false)
			_kit_sprite(n, "deep/arch_b", 560.0)
			var col := _kit_sprite(n, "deep/column_twist", 260.0)
			col.position = Vector2(0, 30)
			_add_light("landmark", p, Vector2(480, 240), Color("#8aa8ff"), 1.0, 160)
		"root_arch":
			for s in [-1, 1]:
				_poly(n, PackedVector2Array([Vector2(s * 150 - 30, 0), Vector2(s * 150 + 30, 0), Vector2(s * 60, -260), Vector2(s * 20, -260)]), Color("#3a3428"))
			_poly(n, ellipse(Vector2(0, -260), 80, 40, 14), Color("#3a3428"))
			_add_light("landmark", p + Vector2(0, 20), Vector2(260, 130), Color("#5fe0e8"), 0.35, 120)
		"drowned_willow":
			_poly(n, ellipse(Vector2(0, 10), 240, 90, 24, 0.1), Color("#1c3c48"), false, 0.25)
			water_polys.append(_offset(ellipse(Vector2(0, 10), 240, 90, 24, 0.1), p))
			_poly(n, PackedVector2Array([Vector2(-26, 0), Vector2(26, 0), Vector2(18, -180), Vector2(-18, -180)]), Color("#3a3830"))
			for k in 9:
				var x := (k - 4) * 36.0
				_poly(n, PackedVector2Array([Vector2(x - 14, -200), Vector2(x + 14, -200), Vector2(x * 1.3 + 4, -20), Vector2(x * 1.3 - 4, -20)]), Color("#2a5a50"))
			_add_light("landmark", p, Vector2(380, 190), Color("#5ad0c0"), 0.6, 40)
		"moon_pool":
			_poly(n, ellipse(Vector2(0, 0), 200, 90, 24, 0.08), Color("#3a6a90"), false, 0.6)
			water_polys.append(_offset(ellipse(Vector2(0, 0), 200, 90, 24, 0.08), p))
			_add_light("landmark", p, Vector2(360, 180), Color("#a8c8ff"), 0.6, 30)
		"antler_stone" when KIT_ON:
			_poly(n, ellipse(Vector2(0, 0), 110, 40, 16), Color(0, 0, 0, 0.35), false)
			_kit_sprite(n, "thorn/antler_stone", 260.0)
			_add_light("landmark", p, Vector2(240, 120), Color("#c07090"), 0.3, 80)
		"antler_stone":
			_poly(n, PackedVector2Array([Vector2(-34, 0), Vector2(34, 0), Vector2(24, -170), Vector2(-20, -180)]), Color("#6a6458"))
			for s in [-1, 1]:
				_poly(n, PackedVector2Array([Vector2(s * 10, -150), Vector2(s * 16, -150), Vector2(s * 70, -230), Vector2(s * 62, -236)]), Color("#e0d6c0"))
			_add_light("landmark", p, Vector2(240, 120), Color("#c07090"), 0.3, 80)
		"glade":
			_poly(n, ellipse(Vector2(0, 30), 300, 140, 24, 0.1), Color("#4e5a3a"), false)
		"waystone":
			_poly(n, PackedVector2Array([Vector2(-40, 0), Vector2(40, 0), Vector2(30, -230), Vector2(-26, -240)]), Color("#6a6a74"))
			_poly(n, ellipse(Vector2(0, -120), 14, 30, 10), AMBER, true, 1.2)
			_add_light("landmark", p, Vector2(300, 150), AMBER, 0.55, 120)
			spawns.append({"id": "waystone", "kind": "waystone", "pos": p + Vector2(0, 40), "node": null,
				"ring": _poly(n, ellipse(Vector2(0, 40), 70, 30, 24), Color(AMBER, 0.0), false, 1.0), "light": "", "picked": false})
			if not Progress.flag("camp_found"):
				_add_camp(p + Vector2(260, 70))
		"moonroot":
			for s in [-1, 1]:
				_poly(n, PackedVector2Array([Vector2(s * 170 - 40, 0), Vector2(s * 170 + 40, 0), Vector2(s * 40, -300), Vector2(s * 10, -300)]), Color("#4a5078"), true, 0.25)
			_poly(n, ellipse(Vector2(0, -300), 70, 40, 14), Color("#4a5078"), true, 0.25)
			_poly(n, ellipse(Vector2(0, -130), 70, 130, 18), Color("#8aa8ff"), true, 0.9)
			_add_light("landmark", p, Vector2(480, 240), Color("#8aa8ff"), 1.0, 160)


func _add_camp(p: Vector2) -> void:
	"""G-3 Act 3: Odile's old camp beside the Waystone (placeholder shapes; prompt 35 is its design)."""
	var n := Node2D.new()
	n.position = p
	n.name = "OdileCamp"
	world.add_child(n)
	var ring := _poly(n, ellipse(Vector2.ZERO, 90, 38, 24), Color(AMBER, 0.0), false, 1.0)
	if KIT_ON:                                                 # G-4 (D-080): the owner's camp pieces
		_kit_sprite(n, "camp/stove", 110.0)
		var br := _kit_sprite(n, "camp/bedroll", 110.0)
		br.position = Vector2(110, 10)
		var cr := _kit_sprite(n, "camp/crate", 90.0)
		cr.position = Vector2(-110, -6)
		var sf := _kit_sprite(n, "camp/staff", 80.0)
		sf.position = Vector2(-60, -30)
		_add_light("camp", p + Vector2(30, -20), Vector2(260, 130), Color("#c8c0e0"), 0.35, 40)
		spawns.append({"id": "camp", "kind": "camp", "pos": p, "node": n, "ring": ring, "light": "", "picked": false})
		return
	_poly(n, PackedVector2Array([Vector2(-30, 0), Vector2(30, 0), Vector2(24, -46), Vector2(-24, -46)]), Color("#3a3434"))   # cold stove
	_poly(n, ellipse(Vector2(0, -48), 26, 8, 12), Color("#2a2426"))
	_poly(n, PackedVector2Array([Vector2(-4, -50), Vector2(4, -50), Vector2(4, -96), Vector2(-4, -96)]), Color("#3a3434"))
	_poly(n, ellipse(Vector2(70, -6), 46, 16, 16), Color("#6a4a5a"))                                                      # bedroll
	_poly(n, ellipse(Vector2(100, -10), 16, 14, 12), Color("#7a5a6a"))
	_add_light("camp", p + Vector2(30, -20), Vector2(260, 130), Color("#c8c0e0"), 0.35, 40)   # cold moonlight, not fire
	spawns.append({"id": "camp", "kind": "camp", "pos": p, "node": n, "ring": ring, "light": "", "picked": false})


func _note_choice() -> String:
	"""G-3 (D-062): at most one unfound note is out each night, in one eligible nook. '' = none here tonight."""
	if not Progress.flag("met_ivette") or not L["kind"] in ["forage", "start"]:
		return ""
	if RunState.note_at != "" and RunState.note_at != String(L["id"]):
		return ""
	var area := String(L["area"])
	if area == "deep" and not (Progress.flag("act3") and Progress.flag("reached_deep")):
		return ""
	if RunState.note_at == String(L["id"]):
		return RunState.note_id if not RunState.note_id in Progress.notes else ""
	var ids: Array = []
	for k in Dialogue.data()["notes"]:
		if String(Dialogue.note(k).get("area", "")) == area and not k in Progress.notes:
			ids.append(k)
	if ids.is_empty():
		return ""
	var rng := RandomNumberGenerator.new()
	rng.seed = RunGraph.clearing_seed(RunState.night_seed, L["id"]) + 31
	if rng.randf() > 0.5:                  # not every eligible clearing: it's whichever one you happen to be in
		return ""
	RunState.note_at = String(L["id"])
	RunState.note_id = String(ids[0])
	return RunState.note_id


func _add_note(id: String, p: Vector2) -> void:
	var n := Node2D.new()
	n.position = p
	n.name = "OdileNote"
	world.add_child(n)
	var ring := _poly(n, ellipse(Vector2.ZERO, 46, 20, 24), Color(AMBER, 0.0), false, 1.0)
	if KIT_ON:
		var look: Array = ["notes/under_stone", "notes/pinned", "notes/moss", "notes/scroll", "notes/bottle", "notes/bell"]
		_kit_sprite(n, String(look[absi(hash(id)) % look.size()]), 64.0)
	else:
		_poly(n, ellipse(Vector2(0, -6), 26, 14, 12), Color("#5a5660"))                                            # a flat stone
		_poly(n, PackedVector2Array([Vector2(-12, -14), Vector2(14, -18), Vector2(12, -30), Vector2(-14, -26)]), Color("#e8dcc0"), true, 0.5)
	var lname := "note_%d" % _n_light
	_n_light += 1
	_add_light(lname, p, Vector2(110, 55), Color("#ffe0b0"), 0.3, 20)
	spawns.append({"id": "note", "kind": "note", "note": id, "pos": p, "node": n, "ring": ring, "light": lname, "picked": false})


# ------------------------------------------------------------------ ingredients
const MATERIAL_OF := {"hollow": "tallow", "fen": "mirror_glass", "thorn": "thorn_wire", "deep": "heartwood"}
const ING_LOOK := {
	"glowcap": [Color("#3ab8c8"), Color("#5fe0e8")], "fen_pearl_rice": [Color("#d8e0d0"), Color("#c8f0e0")],
	"thornberry": [Color("#a01830"), Color("#ff6080")], "moonroot_sap": [Color("#7aa0ff"), Color("#a8c0ff")],
	"tallow": [Color("#e8d8b0"), Color("#ffc890")],
	"mirror_glass": [Color("#c8e8f0"), Color("#d8f4ff")], "thorn_wire": [Color("#8a5a6a"), Color("#e090b0")],
	"heartwood": [Color("#c8b8ff"), Color("#b0a0ff")],
}


static func _offset(pts: PackedVector2Array, o: Vector2) -> PackedVector2Array:
	var out := PackedVector2Array()
	for q in pts:
		out.append(q + o)
	return out


func _build_spawns() -> void:
	for s in L["spawns"]:
		add_spawn(String(s["id"]), s["pos"])
	var rng := RandomNumberGenerator.new()
	rng.seed = RunGraph.clearing_seed(RunState.night_seed, L["id"]) + 7
	# D-053: each area's rare material, hidden off the paths near the edge (in the Hollow it's tallow: oil + material)
	if L["kind"] in ["forage", "start"] and rng.randf() < float(Progress.E["material_chance"]):
		var mat := MATERIAL_OF[String(L["area"])] as String
		var nooks: Array = L.get("nooks", [])
		if not nooks.is_empty():                   # the end of a side trail: exploring pays
			add_spawn(mat, nooks[rng.randi() % nooks.size()] * 1.04, {"material": true})
		for tries in (0 if not nooks.is_empty() else 30):
			var a := rng.randf() * TAU
			var k := rng.randf_range(0.7, 0.88)
			var p := Vector2(cos(a) * L["rx"] * k, sin(a) * L["ry"] * k)
			if not ClearingLayout._near_path(L, p, 150.0) and ClearingLayout._clear_of(p, L["props"], 70.0):
				add_spawn(mat, p, {"material": true})
				break
	var note := _note_choice()
	var nk: Array = L.get("nooks", [])
	if note != "" and not nk.is_empty():
		_add_note(note, nk[(rng.randi() + 1) % nk.size()] * 0.97)
	elif note != "":                           # no side trails tonight: off the paths, near the edge, like materials
		for tries in 40:
			var a := rng.randf() * TAU
			var k := rng.randf_range(0.65, 0.85)
			var p := Vector2(cos(a) * L["rx"] * k, sin(a) * L["ry"] * k)
			if not ClearingLayout._near_path(L, p, 140.0) and ClearingLayout._clear_of(p, L["props"], 70.0):
				_add_note(note, p)
				break
	for i in RunState.picked.get(L["id"], []):        # walking back through: what you took stays taken
		if i < spawns.size():
			var sp: Dictionary = spawns[i]
			sp["picked"] = true
			if sp["node"] != null:
				(sp["node"] as Node2D).visible = false
				lighting.set_power(String(sp["light"]), 0.0)


func add_spawn(id: String, pos: Vector2, extra := {}) -> Dictionary:
	"""An ingredient (or tallow, a dropped item, or a Gloamjaw false light: same look, that's the point)."""
	var n := Node2D.new()
	n.position = pos
	n.name = "Spawn_%s" % id
	world.add_child(n)
	var lk: Array = ING_LOOK[id]
	var ring := _poly(n, ellipse(Vector2.ZERO, 46, 20, 24), Color(AMBER, 0.0), false, 1.0)
	var art := Node2D.new()
	n.add_child(art)
	match id:
		"glowcap" when KIT_ON:
			_kit_sprite(art, "hollow/" + ["glowcap_s", "glowcap_m"][int(absf(pos.x)) % 2], 96.0)
		"glowcap":
			for k in 3:
				var o := Vector2((k - 1) * 18, -(k % 2) * 6)
				_poly(art, PackedVector2Array([o + Vector2(-4, 0), o + Vector2(4, 0), o + Vector2(3, -24), o + Vector2(-3, -24)]), Color("#d8d0c0"))
				_poly(art, ellipse(o + Vector2(0, -26), 16, 9, 12), lk[0], true, 1.0)
		"tallow", "mirror_glass", "thorn_wire", "heartwood" when KIT_ON:     # G-4: the owner's material icons
			_kit_sprite(art, "res://assets/icons/materials/%s.png" % id, 46.0)
		"fen_pearl_rice" when KIT_ON:
			_kit_sprite(art, "fen/" + ["rice_a", "rice_b", "rice_c"][int(absf(pos.x)) % 3], 70.0)
		"thornberry" when KIT_ON:
			_kit_sprite(art, "thorn/" + ["berry_a", "berry_b"][int(absf(pos.x)) % 2], 84.0)
		"moonroot_sap" when KIT_ON:
			_kit_sprite(art, "deep/trunk_sap", 70.0)
		"fen_pearl_rice":
			for k in 7:
				var x := (k - 3) * 6.0
				_poly(art, PackedVector2Array([Vector2(x - 2, 0), Vector2(x + 2, 0), Vector2(x * 1.6, -40)]), Color("#a8b090"))
				_poly(art, ellipse(Vector2(x * 1.6, -42), 4, 6, 8), lk[0], true, 0.8)
		"thornberry":
			_poly(art, PackedVector2Array([Vector2(-3, 0), Vector2(3, 0), Vector2(10, -50), Vector2(4, -52)]), Color("#5a3424"))
			for k in 6:
				_poly(art, ellipse(Vector2(-14 + (k * 37) % 32, -14 - k * 6), 6, 6, 8), lk[0], true, 0.35)
		"moonroot_sap":
			_poly(art, ellipse(Vector2(0, -8), 30, 14, 14), Color("#34344a"))
			for k in 4:
				_poly(art, ellipse(Vector2(-12 + k * 8, -16 - (k % 2) * 6), 5, 7, 8), lk[0], true, 1.0)
		"tallow":
			_poly(art, ellipse(Vector2(0, -10), 18, 12, 12), lk[0], true, 0.5)
			_poly(art, ellipse(Vector2(-4, -16), 6, 4, 8), Color("#fff0d0"), true, 0.8)
		"mirror_glass":
			_poly(art, PackedVector2Array([Vector2(-10, 0), Vector2(8, 0), Vector2(4, -30), Vector2(-4, -22)]), lk[0], true, 0.9)
		"thorn_wire":
			for k in 3:
				_poly(art, ellipse(Vector2(0, -10 - k * 6), 16 - k * 3, 6, 12), lk[0], true, 0.4)
		"heartwood":
			_poly(art, PackedVector2Array([Vector2(-14, 0), Vector2(14, 0), Vector2(8, -26), Vector2(-8, -26)]), Color("#4a3a5a"))
			_poly(art, ellipse(Vector2(0, -14), 6, 8, 10), lk[0], true, 1.2)
	var lname := "spawn_%d" % _n_light
	_n_light += 1
	_add_light(lname, pos, Vector2(120, 60), lk[1], 0.45, 30)
	var d := {"id": id, "pos": pos, "node": n, "art": art, "ring": ring, "light": lname, "picked": false,
		"phase": randf() * TAU}
	d.merge(extra, true)
	spawns.append(d)
	return d


func add_station(st: Dictionary) -> void:
	"""G-2 hub: a station you walk up to and press E at (uses the same amber in-range ring as picking)."""
	var pos: Vector2 = st["pos"]
	var n := Node2D.new()
	n.position = pos
	n.name = "Station_" + String(st["id"])
	world.add_child(n)
	var ring := _poly(n, ellipse(Vector2.ZERO, 80, 34, 24), Color(AMBER, 0.0), false, 1.0)
	var yard_art := {"stall": ["yard/stall", 300.0, "#ffb066"], "cart": ["yard/cart", 250.0, "#ffb066"],
		"board": ["yard/board", 190.0, "#ffb066"], "gate": ["yard/gate", 290.0, "#5fe0e8"], "desk": ["yard/desk", 300.0, "#ffb066"]}
	var drew := false
	if KIT_ON and yard_art.has(String(st["id"])):          # G-4 (D-080): the owner's yard stations
		var a: Array = yard_art[String(st["id"])]
		_poly(n, ellipse(Vector2(0, 0), float(a[1]) * 0.42, float(a[1]) * 0.15, 16), Color(0, 0, 0, 0.35), false)
		_kit_sprite(n, String(a[0]), float(a[1]))
		_add_light(String(st["id"]), pos + Vector2(0, -40), Vector2(220, 110), Color(String(a[2])), 0.45, 60)
		drew = true
	match ("" if drew else String(st["id"])):
		"stall":
			_poly(n, PackedVector2Array([Vector2(-80, 0), Vector2(80, 0), Vector2(80, -70), Vector2(-80, -70)]), Color("#6a4a34"))
			_poly(n, PackedVector2Array([Vector2(-95, -130), Vector2(95, -130), Vector2(80, -100), Vector2(-80, -100)]), Color("#a03a3a"))
			for x in [-75, 75]:
				_poly(n, PackedVector2Array([Vector2(x - 4, -70), Vector2(x + 4, -70), Vector2(x + 4, -125), Vector2(x - 4, -125)]), Color("#4a3424"))
		"cart":
			_poly(n, PackedVector2Array([Vector2(-90, -20), Vector2(90, -20), Vector2(80, -100), Vector2(-80, -100)]), Color("#5a4a5a"))
			for x in [-55, 55]:
				_poly(n, ellipse(Vector2(x, -18), 22, 22, 14), Color("#2a2420"))
			_poly(n, ellipse(Vector2(60, -110), 12, 12, 10), Color("#ffb066"), true, 1.4)
		"board":
			_poly(n, PackedVector2Array([Vector2(-6, 0), Vector2(6, 0), Vector2(6, -60), Vector2(-6, -60)]), Color("#4a3424"))
			_poly(n, PackedVector2Array([Vector2(-60, -60), Vector2(60, -60), Vector2(60, -140), Vector2(-60, -140)]), Color("#7a6a50"))
		"gate":
			for x in [-70, 70]:
				_poly(n, PackedVector2Array([Vector2(x - 10, 0), Vector2(x + 10, 0), Vector2(x + 8, -170), Vector2(x - 8, -170)]), Color("#3a3428"))
			_poly(n, PackedVector2Array([Vector2(-80, -170), Vector2(80, -170), Vector2(70, -190), Vector2(-70, -190)]), Color("#3a3428"))
			_add_light("gate", pos + Vector2(0, -40), Vector2(240, 120), Color("#5fe0e8"), 0.5, 60)
		"desk":                              # G-3: Ivette's field desk (placeholder; prompt 37 is its design)
			_poly(n, PackedVector2Array([Vector2(-70, 0), Vector2(70, 0), Vector2(70, -55), Vector2(-70, -55)]), Color("#6a5a40"))
			_poly(n, PackedVector2Array([Vector2(-85, -120), Vector2(85, -120), Vector2(70, -95), Vector2(-70, -95)]), Color("#8a8a5a"))
			for k in 3:
				_poly(n, ellipse(Vector2(-40 + k * 30, -66), 8, 11, 10), Color("#5fe0e8"), true, 0.9)
			_poly(n, PackedVector2Array([Vector2(40, -55), Vector2(66, -55), Vector2(66, -90), Vector2(40, -90)]), Color("#e8dcc0"))
			_add_light("desk", pos + Vector2(0, -60), Vector2(200, 100), Color("#ffb066"), 0.45, 50)
	var lab := Label.new()
	lab.text = String(st["title"])
	lab.add_theme_font_size_override("font_size", 22)
	lab.add_theme_color_override("font_color", Color("#f0e6d0"))
	lab.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	lab.add_theme_constant_override("outline_size", 6)
	lab.position = Vector2(-90, -215 if st["id"] == "gate" else -180)
	lab.z_index = 50
	n.add_child(lab)
	spawns.append({"id": String(st["id"]), "kind": "station", "pos": pos, "node": n, "ring": ring, "light": "", "picked": false})


func set_false_light_shown(s: Dictionary, shown: bool) -> void:
	if s["picked"]:
		return
	var n: Node2D = s["node"]
	var k := 1.0 if shown else 0.0
	n.modulate.a = move_toward(n.modulate.a, 0.15 + 0.85 * k, 0.05)
	lighting.set_power(String(s["light"]), 0.45 * n.modulate.a)


func _build_creatures() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = RunGraph.clearing_seed(RunState.night_seed, L["id"]) + 99
	var area := String(L["area"])
	var id := String(L["id"])
	if id == "hollow_glowcap" or (id == "hollow_arch" and rng.randf() < 0.5):
		for k in (2 if id == "hollow_glowcap" else 1):
			var host: Vector2 = L["spawns"][k % maxi(1, L["spawns"].size())]["pos"] if not L["spawns"].is_empty() else Vector2(200, -100)
			_spawn(MothsGB.new(), host + Vector2(0, -40))
	if area == "fen" and not water_polys.is_empty():
		_spawn(GlasswaderGB.new(), _centre(water_polys[0]))
	if area == "thorn":
		var p: Vector2 = L["landmark"]["pos"] + Vector2(rng.randf_range(-700, 700), rng.randf_range(250, 550))
		_spawn(BramblebackGB.new(), p)
	var late: bool = L["kind"] == "forage" and RunState.clock > T.GLOAM_LATE and rng.randf() < Conditions.gloam_late_chance()
	if area == "deep" or late or RunState.lantern == "out":
		var entry_a := deg_to_rad(float(ClearingLayout.SLOT_ANGLE[L["entry"]]))
		var a := entry_a + PI + rng.randf_range(-0.7, 0.7)
		var g: GloamjawGB = GloamjawGB.new()
		_spawn(g, Vector2(cos(a) * L["rx"] * 1.04, sin(a) * L["ry"] * 1.04))
		g.place(g.position)
		var ing := String(L["recipe"]["ingredient"])
		var nl := Conditions.false_lights()       # G-3: more on a new moon
		for k in nl:
			var b := a + (k - (nl - 1) * 0.5) * 0.5
			var fp := Vector2(cos(b) * L["rx"] * 0.8, sin(b) * L["ry"] * 0.8)
			g.lures.append(add_spawn(ing, fp, {"false_light": true, "owner": g}))


func _spawn(c: CreatureGB, at: Vector2) -> void:
	world.add_child(c)
	c.setup(self, at)
	creatures.append(c)


static func _centre(poly: PackedVector2Array) -> Vector2:
	var c := Vector2.ZERO
	for q in poly:
		c += q
	return c / maxi(1, poly.size())


# ------------------------------------------------------------------ the forager (the slice's, unchanged)
func _build_player() -> void:
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(SLICE_DIR.path_join("clearing_01.json")))
	player = (load("res://scenes/forest/player.tscn") as PackedScene).instantiate()
	player.tuning = tuning
	world.add_child(player)
	var dummy := Sprite2D.new()
	player.add_child(dummy)
	player.sprite = dummy
	var sh := Sprite2D.new()
	sh.texture = load(SLICE_DIR.path_join(data["fx"]["shadows"]["player"]))
	sh.centered = false
	sh.offset = -Vector2(sh.texture.get_width() * 0.4, sh.texture.get_height() / 2.4)
	var mul := CanvasItemMaterial.new()
	mul.blend_mode = CanvasItemMaterial.BLEND_MODE_MUL
	sh.material = mul
	sh.z_index = -5
	player.add_child(sh)
	var wm := ShaderMaterial.new()
	wm.shader = preload("res://shaders/forest/fs_world.gdshader")
	wm.set_shader_parameter("ground_compress", data["look"]["ground_y_compress"])
	wm.set_shader_parameter("emission_k", data["look"]["emission_k"])
	var gm := ShaderMaterial.new()
	gm.shader = preload("res://shaders/forest/fs_glow.gdshader")
	gm.set_shader_parameter("glow_k", 1.0)
	anim = ForagerAnim.new()
	anim.name = "ForagerAnim"
	player.add_child(anim)
	anim.setup(player, dummy, SLICE_DIR.path_join("anim"), wm, gm, data["look"])
	player.sprite = anim
	anim.harvest_event.connect(_on_harvest_event)
	for l: Dictionary in data["lights"]:
		if l.get("attach", "") == "forager":
			lighting.add_light(l, player)


func _build_collision() -> void:
	var body := StaticBody2D.new()
	body.name = "Colliders"
	add_child(body)
	var b: PackedVector2Array = L["boundary"]
	for i in b.size():
		var a := b[i]
		var c := b[(i + 1) % b.size()]
		var mid := (a + c) * 0.5
		var gap := false
		for s in L["exits"]:
			if mid.distance_to(L["exits"][s]["pos"]) < 95.0:
				gap = true
		if gap:
			continue
		var seg := SegmentShape2D.new()
		seg.a = a
		seg.b = c
		var cs := CollisionShape2D.new()
		cs.shape = seg
		body.add_child(cs)
	for s in L["exits"]:     # short side walls so the gap is a path, not a hole in the world
		var e: Dictionary = L["exits"][s]
		var side: Vector2 = e["dir"].orthogonal() * 90.0
		for sg in [-1.0, 1.0]:
			var seg2 := SegmentShape2D.new()
			seg2.a = e["pos"] + side * sg
			seg2.b = e["pos"] + side * sg + e["dir"] * 220.0
			var cs2 := CollisionShape2D.new()
			cs2.shape = seg2
			body.add_child(cs2)
	for d in L["props"]:
		var cs3 := CollisionShape2D.new()
		var circ := CircleShape2D.new()
		circ.radius = float(d["r"]) * 0.5
		cs3.shape = circ
		cs3.position = d["pos"]
		body.add_child(cs3)
	var lm: Dictionary = L["landmark"]
	if lm["kind"] in ["mushroom_tree", "antler_stone", "waystone"]:
		var cs4 := CollisionShape2D.new()
		var c4 := CircleShape2D.new()
		c4.radius = 40.0
		cs4.shape = c4
		cs4.position = lm["pos"]
		body.add_child(cs4)


func _build_exits() -> void:
	for s in L["exits"]:
		var e: Dictionary = L["exits"][s]
		if not e.has("to"):
			continue
		var to := String(e["to"])
		var col: Color = RunGraph.AREAS[RunGraph.area_of(to)]["preview"]
		if e.get("back", false):
			col = Color("#ffb066") if to == "home" else col.darkened(0.25)
		var p: Vector2 = e["pos"] + e["dir"] * 40.0
		_add_light("exit_" + s, p, Vector2(220, 110), col, 0.55, 40)
		var glow := Node2D.new()
		glow.position = p
		glow.z_index = -9
		add_child(glow)
		_poly(glow, ellipse(Vector2.ZERO, 90, 40, 20), Color(col, 0.55), false, 0.8)
		var lab := Label.new()
		lab.text = RunGraph.AREAS[RunGraph.area_of(to)]["name"]
		if e.get("back", false):
			lab.text = "Back home" if to == "home" else "Back: " + String(RunGraph.node(to)["title"])
		lab.add_theme_font_size_override("font_size", 22)
		lab.add_theme_color_override("font_color", col.lightened(0.3))
		lab.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.8))
		lab.add_theme_constant_override("outline_size", 6)
		lab.position = p + Vector2(-70, -110)
		lab.z_index = 50
		add_child(lab)
		var area := Area2D.new()
		area.position = e["pos"] + e["dir"] * 70.0
		var cs := CollisionShape2D.new()
		var circ := CircleShape2D.new()
		circ.radius = 70.0
		cs.shape = circ
		area.add_child(cs)
		add_child(area)
		var slot := String(s)
		area.body_entered.connect(func(b: Node):
			if b == player and _exits_armed:
				exit_reached.emit(slot))


# ------------------------------------------------------------------ G-3 observe (D-060): hold V to sketch
const OBSERVE_T := 2.5
const OBSERVE_R := 460.0
# the most interesting behaviour seen during the 2.5 s window is what gets recorded
const BEHAVIOUR_RANK := {"drift": 1, "graze": 1, "wade": 1, "retreat": 2, "stalk": 2, "false_light": 2, "swarm": 3, "lure": 3,
	"creep": 3, "stamp": 4, "shriek": 4}
var _obs := {}
var _obs_ring: Line2D


static func creature_key(c: CreatureGB) -> String:
	if c is MothsGB: return "moths"
	if c is BramblebackGB: return "brambleback"
	if c is GlasswaderGB: return "glasswader"
	if c is GloamjawGB: return "gloamjaw"
	return ""


static func behaviour_of(c: CreatureGB) -> String:
	"""What a sketch of this creature right now would record ("" = nothing worth a page: mid-charge, striking...)."""
	var st := String(c.state)
	if c is MothsGB:
		return {"idle": "drift", "swarm": "swarm", "lure": "lure"}.get(st, "")
	if c is BramblebackGB:
		return {"graze": "graze", "stamp": "stamp", "retreat": "retreat"}.get(st, "")
	if c is GlasswaderGB:
		return {"wade": "wade", "stalk": "stalk", "shriek": "shriek"}.get(st, "")
	if c is GloamjawGB:
		return {"lurk": "false_light", "idle": "false_light", "creep": "creep"}.get(st, "")
	return ""


func _obs_target() -> CreatureGB:
	var best: CreatureGB = null
	var bd := OBSERVE_R
	for c in creatures:
		if not is_instance_valid(c) or behaviour_of(c) == "":
			continue
		var d: Vector2 = c.global_position - player.global_position
		var g := Vector2(d.x, d.y * 2.0).length() * 0.5
		if g < bd:
			bd = g
			best = c
	return best


func _obs_stop(why := "") -> void:
	_obs = {}
	if _obs_ring:
		_obs_ring.visible = false
	if why != "":
		message.emit(why)


func _tick_observe(delta: float) -> void:
	if String(L.get("kind", "")) in ["hub", "stall"] or player == null:
		return
	if not Input.is_action_pressed("observe"):
		if not _obs.is_empty():
			_obs_stop("Sketch abandoned")
		return
	if _obs.is_empty():
		if not Input.is_action_just_pressed("observe"):
			return
		var c := _obs_target()
		if c == null:
			message.emit("Nothing close enough to sketch")
			return
		_obs = {"c": c, "t": 0.0, "best": behaviour_of(c)}
	var tc: CreatureGB = _obs["c"]
	if not is_instance_valid(tc):
		_obs_stop()
		return
	if player.ground_speed() > 8.0 or not _harvest.is_empty():
		_obs_stop("Hold still to sketch")
		return
	if tc.awareness >= 1.0 and not (tc is MothsGB):
		_obs_stop("It noticed you. The sketch is ruined")
		return
	var d: Vector2 = tc.global_position - player.global_position
	if Vector2(d.x, d.y * 2.0).length() * 0.5 > OBSERVE_R * 1.15:
		_obs_stop("Too far away to sketch")
		return
	var b := behaviour_of(tc)
	if b != "" and int(BEHAVIOUR_RANK.get(b, 0)) > int(BEHAVIOUR_RANK.get(String(_obs["best"]), 0)):
		_obs["best"] = b
	_obs["t"] = float(_obs["t"]) + delta
	_draw_obs_ring(float(_obs["t"]) / OBSERVE_T)
	if float(_obs["t"]) >= OBSERVE_T:
		var key := creature_key(tc)
		var beh := String(_obs["best"])
		_obs_stop()
		if beh == "":
			message.emit("Nothing worth drawing. Wait for it to do something")
			return
		var before := Progress.sketches(key, beh)
		var now := Progress.add_sketch(key, beh)
		sketched.emit(key, beh)
		var label := String(AlmanacPanel.CREATURES[key]["b"][beh])
		if now >= Progress.SKETCHES_PER and before < Progress.SKETCHES_PER:
			message.emit("Almanac: %s %s, page complete!" % [AlmanacPanel.CREATURES[key]["name"], label])
		elif before >= Progress.SKETCHES_PER:
			message.emit("%s %s: already a full page" % [AlmanacPanel.CREATURES[key]["name"], label])
		else:
			message.emit("Sketched: %s %s (%d/%d)" % [AlmanacPanel.CREATURES[key]["name"], label, now, Progress.SKETCHES_PER])


func _draw_obs_ring(k: float) -> void:
	if _obs_ring == null:
		_obs_ring = Line2D.new()
		_obs_ring.width = 5.0
		_obs_ring.default_color = Color("#e8dcc0")
		_obs_ring.z_index = 80
		add_child(_obs_ring)
	_obs_ring.visible = true
	var pts := PackedVector2Array()
	var n := int(40 * clampf(k, 0.0, 1.0)) + 1
	for i in n:
		var a := -PI / 2 + TAU * clampf(k, 0.0, 1.0) * i / maxf(1.0, n - 1)
		pts.append(player.global_position + Vector2(cos(a) * 46.0, sin(a) * 23.0 - 150.0))
	_obs_ring.points = pts


# ------------------------------------------------------------------ senses (what the creatures ask)
func player_in_water() -> bool:
	for w: PackedVector2Array in water_polys:
		if Geometry2D.is_point_in_polygon(player.global_position, w):
			return true
	return false


func player_hidden() -> bool:
	if player.is_running():
		return false
	for f in L["foliage"]:
		var d: Vector2 = player.global_position - f["pos"]
		if Vector2(d.x, d.y * 2.0).length() < float(f["r"]) * 1.1:
			return true
	return false


func player_noise() -> float:
	var sp := player.ground_speed()
	var n := 0.0
	if not _harvest.is_empty() or anim.state == "harvest":
		n = T.NOISE["harvest"]
	elif sp < 8.0:
		n = T.NOISE["still"]
	elif Input.is_action_pressed("sneak"):
		n = T.NOISE["sneak"]
	elif player.is_running():
		n = T.NOISE["run"]
	else:
		n = T.NOISE["walk"]
	var boots := int(Progress.gear.get("boots", 0))
	if boots >= 1 and n == T.NOISE["walk"]:
		n *= 0.6
	if boots >= 2 and n == T.NOISE["run"]:
		n *= 0.6
	if player_in_water() and sp > 8.0:
		n += T.NOISE_WATER * (0.6 if boots >= 1 else 1.0)
	return n * Conditions.noise_k()                  # G-3: drizzle covers footsteps


func inside_walkable(p: Vector2, k := 1.0) -> bool:
	return ClearingLayout._inside(L, p, k)


func random_water_point(near: Vector2, r: float) -> Vector2:
	for tries in 20:
		var q := near + Vector2(randf_range(-r, r), randf_range(-r, r) * 0.5)
		for w: PackedVector2Array in water_polys:
			if Geometry2D.is_point_in_polygon(q, w):
				return q
	return near


func lantern_offset() -> Vector2:
	return player.lantern_offset if player.lantern_offset is Vector2 else Vector2(40, -90)


func nearest_lure(p: Vector2, r: float) -> Vector2:
	var best := Vector2.INF
	var bd := r
	for lu in lures_out:
		var d: float = p.distance_to(lu["pos"])
		if d < bd:
			bd = d
			best = lu["pos"]
	return best


func avoid_false_lights(p: Vector2) -> Vector2:
	for s in spawns:
		if s.get("false_light", false) and p.distance_to(s["pos"]) < 170.0:
			p = s["pos"] + (p - s["pos"]).normalized() * 170.0
	return p


# ------------------------------------------------------------------ consequences (D-045: oil, never health)
func hit_player(why: String, from: Vector2, oil: float, drop: bool) -> void:
	RunState.use_oil(oil, why + ": lantern oil spilled")
	var away := player.global_position - from
	away = Vector2(away.x, away.y * 2.0).normalized()
	player.external_push = Vector2(away.x, away.y * 0.5) * 520.0
	flash = 1.0
	_cancel_harvest()
	if drop:
		var taken := RunState.take_items(randi_range(T.HIT_DROP.x, T.HIT_DROP.y), why + ": items knocked loose")
		for it in taken:
			var q := player.global_position + Vector2.from_angle(randf() * TAU) * randf_range(70, 130) * Vector2(1, 0.5)
			if not inside_walkable(q, 0.92):
				q = player.global_position * 0.9
			add_spawn(String(it["id"]), q, {"dropped": true, "q": it["q"], "area": it["area"]})
	message.emit(why + "!")


func shriek(at: Vector2) -> void:
	message.emit("A Glasswader shrieks: everything here is alert!")
	for c in creatures:
		if c.global_position != at:
			c.alert(at)


func gloam_catch() -> void:
	var n := int(ceil(RunState.total() * T.CATCH_BASKET))
	RunState.take_items(n, "The Gloamjaw caught you and took part of your basket")
	RunState.use_oil(T.CATCH_OIL)
	flash = 1.0
	warning = 0.0
	caught.emit()


func set_warning(k: float) -> void:
	warning = k


# ------------------------------------------------------------------ lantern, gathering, tools
func _process(delta: float) -> void:
	_clock += delta
	flash = maxf(0.0, flash - delta * 2.5)
	RenderingServer.global_shader_parameter_set("fs_env", Vector4(_clock, 0.0, 0.0, 0.0))
	var target_k: float = {"bright": 1.0, "dim": 0.45, "shut": 0.0, "out": 0.0}[RunState.lantern]
	_lantern_k = move_toward(_lantern_k, target_k, delta * 4.0)
	var flick := 0.0
	if RunState.lantern != "out" and RunState.oil < 0.15:     # guttering
		flick = (randf() - 0.5) * 0.5 * (1.0 - RunState.oil / 0.15)
	lighting.set_lantern(_lantern_k, lerpf(0.5, 1.0, _lantern_k), _lantern_k, flick, Vector2.ZERO)
	player.speed_scale = T.SNEAK_SCALE if Input.is_action_pressed("sneak") else 1.0
	var hidden := player_hidden()
	player.modulate.a = move_toward(player.modulate.a, 0.55 if hidden else 1.0, delta * 3.0)
	RunState.moth_swarm = false            # the moths set it again this frame if they're on you
	RunState.lens_on = Input.is_action_pressed("lens") and int(Progress.gear.get("lens", 0)) > 0 and RunState.lantern != "out"
	for s in spawns:                       # D-044 + G-2 Moon lens: false lights stutter when seen through it
		if s.get("false_light", false) and not s["picked"]:
			(s["art"] as Node2D).modulate = Color(0.7, 0.6, 1.0, 0.25 + 0.75 * absf(sin(_clock * 23.0))) if RunState.lens_on else Color.WHITE
	_tick_lures(delta)
	_tick_observe(delta)
	for s in spawns:                       # real plants sway; false lights hang dead still (a tell)
		if s["picked"] or s.get("false_light", false) or s.get("art") == null:
			continue
		(s["art"] as Node2D).rotation = sin(_clock * 1.4 + float(s["phase"])) * 0.06
	if not _harvest.is_empty():
		_tick_harvest(delta)
		return
	if not player.input_enabled:           # reading a note or a scene: E advances the text, not the world
		return
	var best := -1
	var bd := PICK_RANGE
	for i in spawns.size():
		var s: Dictionary = spawns[i]
		var ring: Polygon2D = s["ring"]
		ring.color = Color(AMBER, 0.0)
		if s["picked"] or (s.get("kind", "") == "waystone" and RunState.waystone_used):
			continue
		var d := player.global_position.distance_to(s["pos"])
		if s.get("kind", "") == "station":
			d *= 0.6                       # stations are big: reachable from further away
		if d < bd and _picking < 0:
			bd = d
			best = i
	if best >= 0:
		(spawns[best]["ring"] as Polygon2D).color = Color(AMBER, 0.55 + 0.2 * sin(_clock * 5.0))
		if Input.is_action_just_pressed("interact"):
			_start_pick(best)


func _start_pick(i: int) -> void:
	var s: Dictionary = spawns[i]
	if s.get("false_light", false):
		(s["owner"] as GloamjawGB).lure_touched(s)
		return
	if s.get("kind", "") == "station":
		station_used.emit(String(s["id"]))
		return
	if s.get("kind", "") in ["note", "camp"]:   # G-3 (D-062): Odile's notes; her camp at the Waystone
		s["picked"] = true
		if s["kind"] == "note":                # the note is taken; the camp stays where it is
			(s["node"] as Node2D).visible = false
		if String(s["light"]) != "":
			lighting.set_power(String(s["light"]), 0.0)
		_remember_pick(i)
		story.emit(String(s["kind"]), String(s.get("note", "")))
		return
	if s.get("kind", "") == "waystone":
		RunState.waystone_used = true
		RunState.add_oil(float(Progress.E["waystone_refill"]))
		message.emit("You refill your lantern at the Waystone")
		return
	if s.get("material", false):
		s["picked"] = true
		(s["node"] as Node2D).visible = false
		lighting.set_power(String(s["light"]), 0.0)
		_remember_pick(i)
		RunState.add_material(String(s["id"]))
		var nm := String(Progress.E["materials"][s["id"]]["name"])
		if s["id"] == "tallow":
			RunState.add_oil(T.OIL_TALLOW)
			message.emit("%s: a little more oil, and something Brannoch can use" % nm)
		else:
			message.emit("%s! Brannoch will want this" % nm)
		return
	if RunState.basket_full():
		message.emit("Your basket is full (%d). Head back, or upgrade it at Brannoch's cart" % RunState.capacity())
		return
	if s.get("dropped", false):
		_take(i, float(s["q"]))
		return
	_picking = i
	var to: Vector2 = s["pos"] - player.global_position
	var idx := int(round(atan2(to.y * 2.0, to.x) / (PI / 4.0)))
	anim.face_toward(ForagerAnim.DIRS[(idx % 8 + 8) % 8])
	player.override_input = Vector2.ZERO
	var kind := String(HARVEST.get(s["id"], "pluck"))
	if kind == "pluck":
		anim.play_harvest()
	else:
		_harvest = {"i": i, "kind": kind, "t": 0.0, "fill": 0.0}
		_meter.visible = true


func _remember_pick(i: int) -> void:
	var arr: Array = RunState.picked.get(L["id"], [])
	arr.append(i)
	RunState.picked[L["id"]] = arr


func _take(i: int, q: float) -> void:
	var s: Dictionary = spawns[i]
	if String(s["id"]) == "fen_pearl_rice" and not s.get("dropped", false):
		q += Conditions.rice_bonus()                # G-3: rice grows where moonlight reflects; full moon, better rice
	_remember_pick(i)
	s["picked"] = true
	(s["node"] as Node2D).visible = false
	lighting.set_power(String(s["light"]), 0.0)
	RunState.add_item(String(s["id"]), String(s.get("area", L["area"])), q)


func _quality_now(q: float) -> float:
	for c in creatures:                    # picked while something here is alarmed: hurried, bruised
		if c.awareness >= 1.0 and not (c is MothsGB):
			return q - 0.2
	return q


func _build_meter() -> void:
	_meter = Node2D.new()
	_meter.z_index = 70
	_meter.visible = false
	add_child(_meter)
	var bg := Polygon2D.new()
	bg.polygon = PackedVector2Array([Vector2(-60, -8), Vector2(60, -8), Vector2(60, 8), Vector2(-60, 8)])
	bg.color = Color(0.05, 0.05, 0.08, 0.85)
	_meter.add_child(bg)
	var zone := Polygon2D.new()
	zone.polygon = PackedVector2Array([Vector2(-12, -8), Vector2(12, -8), Vector2(12, 8), Vector2(-12, 8)])
	zone.color = Color(AMBER, 0.35)
	zone.name = "Zone"
	_meter.add_child(zone)
	_meter_fill = Polygon2D.new()
	_meter_fill.color = AMBER
	_meter.add_child(_meter_fill)
	_meter_mark = Polygon2D.new()
	_meter_mark.polygon = PackedVector2Array([Vector2(-2, -12), Vector2(2, -12), Vector2(2, 12), Vector2(-2, 12)])
	_meter_mark.color = Color.WHITE
	_meter.add_child(_meter_mark)


func _tick_harvest(delta: float) -> void:
	var h := _harvest
	h["t"] = float(h["t"]) + delta
	_meter.global_position = player.global_position + Vector2(0, -175)
	var kind := String(h["kind"])
	var held := Input.is_action_pressed("interact") or player.autopilot_input != null
	(_meter.get_node("Zone") as Polygon2D).visible = kind == "timed"
	_meter_mark.visible = kind == "timed"
	match kind:
		"hold", "steady_dark":
			var dur := 1.2 if kind == "hold" else 2.0
			if held:
				h["fill"] = minf(1.0, float(h["fill"]) + delta / dur)
			_set_fill(float(h["fill"]))
			if float(h["fill"]) >= 1.0:
				var q := 1.0
				if kind == "steady_dark" and RunState.lantern == "bright":
					q = 0.5
					message.emit("The sap shrinks from bright light: dim the lantern for a full draw")
				_finish(q)
			elif not held and float(h["t"]) > 0.15:
				if kind == "hold":
					_finish(maxf(0.3, float(h["fill"])))     # let go early: some rice spills
				else:
					_cancel_harvest()
		"timed":
			var m := 0.5 + 0.5 * sin(float(h["t"]) * 3.6 - PI / 2.0)
			_meter_mark.position.x = lerpf(-60.0, 60.0, m)
			_set_fill(0.0)
			if Input.is_action_just_pressed("interact") and float(h["t"]) > 0.2:
				_finish(clampf(1.0 - absf(m - 0.5) * 2.4, 0.3, 1.0))
			elif float(h["t"]) > 4.0:
				_finish(0.4)


func _set_fill(k: float) -> void:
	_meter_fill.polygon = PackedVector2Array([Vector2(-60, -8), Vector2(-60 + 120 * k, -8), Vector2(-60 + 120 * k, 8), Vector2(-60, 8)])


func _finish(q: float) -> void:
	var i := int(_harvest["i"])
	_harvest = {}
	_meter.visible = false
	anim.play_harvest()                    # the visual; the item is taken now with the action's quality
	_take(i, _quality_now(q))
	_picking = -2                          # wait for the animation's "done"


func _cancel_harvest() -> void:
	if not _harvest.is_empty():
		_harvest = {}
		_meter.visible = false
	if _picking != -1:
		anim.cancel_harvest()
		player.override_input = null
		_picking = -1


func _on_harvest_event(ev: String) -> void:
	if _picking == -1:
		return
	if (ev == "drop" or ev == "pop") and _picking >= 0:
		var s: Dictionary = spawns[_picking]
		if not s["picked"]:
			_take(_picking, _quality_now(1.0))
	if ev == "done":
		player.override_input = null
		_picking = -1


func throw_lure() -> void:
	if RunState.lures <= 0 or RunState.lantern == "out":
		return
	RunState.lures -= 1
	var dv: Vector2 = DIR_VEC.get(anim.direction, Vector2(0, 1))
	var g := dv.normalized()
	var target := player.global_position + Vector2(g.x, g.y * 0.5) * T.LURE_RANGE
	for k in 10:
		if inside_walkable(target, 0.95):
			break
		target = target.lerp(player.global_position, 0.2)
	var n := Node2D.new()
	n.position = player.global_position
	world.add_child(n)
	_poly(n, ellipse(Vector2(0, -8), 7, 7, 10), Color("#ffd8a0"), true, 2.0)
	var lname := "lure_%d" % _n_light
	_n_light += 1
	_add_light(lname, target, Vector2(160, 80), Color("#ffb066"), 0.7, 30)
	var lu := {"pos": target, "node": n, "light": lname, "life": T.LURE_LIFE}
	lures_out.append(lu)
	var tw := create_tween()
	tw.tween_property(n, "position", target, 0.45).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	message.emit("You throw a lure (%d left)" % RunState.lures)
	RunState.basket_changed.emit()


func _tick_lures(delta: float) -> void:
	for lu in lures_out.duplicate():
		lu["life"] = float(lu["life"]) - delta
		var k := clampf(float(lu["life"]) / 2.0, 0.0, 1.0)
		lighting.set_power(String(lu["light"]), 0.7 * k)
		if float(lu["life"]) <= 0.0:
			(lu["node"] as Node2D).queue_free()
			lures_out.erase(lu)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("toggle_lantern"):
		if RunState.lantern == "bright":
			RunState.set_lantern("dim")
		else:
			RunState.set_lantern("bright")
		RunState.basket_changed.emit()
	elif event.is_action_pressed("shutter"):
		if not RunState.has_shutter():
			message.emit("No shutter yet: Brannoch sells one")
			return
		RunState.set_lantern("dim" if RunState.lantern == "shut" else "shut")
		RunState.basket_changed.emit()
	elif event.is_action_pressed("lens") and int(Progress.gear.get("lens", 0)) == 0:
		message.emit("No Moon lens yet: Brannoch sells one")
	elif event.is_action_pressed("throw_lure"):
		throw_lure()
