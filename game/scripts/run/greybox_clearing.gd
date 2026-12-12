class_name GreyboxClearing
extends Node2D
## G-1 / B10 R-3: one clearing of the night, drawn with placeholder shapes (scripts/run/clearing_layout.gd) and lit by
## the forest's lights (shaders/run/greybox.gdshader). The forager, her animation, lantern and camera are the slice's.
## Every placeholder is drawn by one function per kind (_draw_kind), so the real art replaces it one kind at a time.

signal exit_reached(slot: String)

const SLICE_DIR := "res://assets/forest/clearing_01"
const PICK_RANGE := 80.0
const AMBER := Color("#ffb066")       # D-039: the reserved "you can use this" colour

const LOOK := {
	"hollow": {"ambient": [0.20, 0.25, 0.42], "moon_rim_color": "#9ab0f0", "moon_rim_k": 0.55, "fog": Color("#26344e")},
	"fen": {"ambient": [0.20, 0.27, 0.42], "moon_rim_color": "#b0d0f0", "moon_rim_k": 0.65, "fog": Color("#2a3e4a")},
	"thorn": {"ambient": [0.22, 0.19, 0.30], "moon_rim_color": "#b09ad0", "moon_rim_k": 0.45, "fog": Color("#3a2a2e")},
	"deep": {"ambient": [0.15, 0.16, 0.32], "moon_rim_color": "#a8b8ff", "moon_rim_k": 0.6, "fog": Color("#1c2240")},
}

var L: Dictionary
var lighting: FsLighting
var world: Node2D
var player: ForestPlayer
var anim: ForagerAnim
var camera: FollowCamera
var tuning: PlayerTuning
var spawns: Array = []               # [{id, pos, node, light, picked}]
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
	var look: Dictionary = LOOK[area]
	lighting.set_look(look)
	var fog: Color = look["fog"]
	RenderingServer.global_shader_parameter_set("fs_fog", Vector4(fog.r, fog.g, fog.b, 0.3))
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
	_build_landmark()
	_build_spawns()
	_build_player()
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
	_poly(g, b, rec["ground"], false)
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(L["id"])
	for i in 9:   # moss / soil patches so the floor isn't a flat colour
		var c := Vector2(rng.randf_range(-0.8, 0.8) * L["rx"], rng.randf_range(-0.8, 0.8) * L["ry"])
		_poly(g, ellipse(c, rng.randf_range(90, 200), rng.randf_range(50, 110), 18, 0.15, rng.randf() * TAU), rec["ground2"], false)
	for pth: PackedVector2Array in L["paths"]:
		var ln := Line2D.new()
		ln.points = pth
		ln.width = 74.0
		ln.default_color = Color(rec["path"], 0.75)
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


func _draw_kind(n: Node2D, kind: String, r: float, wall: bool) -> void:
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
		"mushroom_tree":
			_poly(n, PackedVector2Array([Vector2(-30, 0), Vector2(30, 0), Vector2(20, -220), Vector2(-20, -220)]), Color("#cfc6b0"))
			_poly(n, ellipse(Vector2(0, -240), 190, 80, 24, 0.06), Color("#3ab8c8"), true, 0.9)
			_add_light("landmark", p, Vector2(420, 210), Color("#5fe0e8"), 0.9, 200)
		"root_arch":
			for s in [-1, 1]:
				_poly(n, PackedVector2Array([Vector2(s * 150 - 30, 0), Vector2(s * 150 + 30, 0), Vector2(s * 60, -260), Vector2(s * 20, -260)]), Color("#3a3428"))
			_poly(n, ellipse(Vector2(0, -260), 80, 40, 14), Color("#3a3428"))
			_add_light("landmark", p + Vector2(0, 20), Vector2(260, 130), Color("#5fe0e8"), 0.35, 120)
		"drowned_willow":
			_poly(n, ellipse(Vector2(0, 10), 240, 90, 24, 0.1), Color("#1c3c48"), false, 0.25)
			_poly(n, PackedVector2Array([Vector2(-26, 0), Vector2(26, 0), Vector2(18, -180), Vector2(-18, -180)]), Color("#3a3830"))
			for k in 9:
				var x := (k - 4) * 36.0
				_poly(n, PackedVector2Array([Vector2(x - 14, -200), Vector2(x + 14, -200), Vector2(x * 1.3 + 4, -20), Vector2(x * 1.3 - 4, -20)]), Color("#2a5a50"))
			_add_light("landmark", p, Vector2(380, 190), Color("#5ad0c0"), 0.6, 40)
		"moon_pool":
			_poly(n, ellipse(Vector2(0, 0), 200, 90, 24, 0.08), Color("#3a6a90"), false, 0.6)
			_add_light("landmark", p, Vector2(360, 180), Color("#a8c8ff"), 0.6, 30)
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
		"moonroot":
			for s in [-1, 1]:
				_poly(n, PackedVector2Array([Vector2(s * 170 - 40, 0), Vector2(s * 170 + 40, 0), Vector2(s * 40, -300), Vector2(s * 10, -300)]), Color("#4a5078"), true, 0.25)
			_poly(n, ellipse(Vector2(0, -300), 70, 40, 14), Color("#4a5078"), true, 0.25)
			_poly(n, ellipse(Vector2(0, -130), 70, 130, 18), Color("#8aa8ff"), true, 0.9)
			_add_light("landmark", p, Vector2(480, 240), Color("#8aa8ff"), 1.0, 160)


# ------------------------------------------------------------------ ingredients
const ING_LOOK := {
	"glowcap": [Color("#3ab8c8"), Color("#5fe0e8")], "fen_pearl_rice": [Color("#d8e0d0"), Color("#c8f0e0")],
	"thornberry": [Color("#a01830"), Color("#ff6080")], "moonroot_sap": [Color("#7aa0ff"), Color("#a8c0ff")],
}


func _build_spawns() -> void:
	for i in L["spawns"].size():
		var s: Dictionary = L["spawns"][i]
		var id := String(s["id"])
		var n := Node2D.new()
		n.position = s["pos"]
		n.name = "Spawn_%s" % id
		world.add_child(n)
		var lk: Array = ING_LOOK[id]
		var ring := _poly(n, ellipse(Vector2.ZERO, 46, 20, 24), Color(AMBER, 0.0), false, 1.0)
		match id:
			"glowcap":
				for k in 3:
					var o := Vector2((k - 1) * 18, -k % 2 * 6)
					_poly(n, PackedVector2Array([o + Vector2(-4, 0), o + Vector2(4, 0), o + Vector2(3, -24), o + Vector2(-3, -24)]), Color("#d8d0c0"))
					_poly(n, ellipse(o + Vector2(0, -26), 16, 9, 12), lk[0], true, 1.0)
			"fen_pearl_rice":
				for k in 7:
					var x := (k - 3) * 6.0
					_poly(n, PackedVector2Array([Vector2(x - 2, 0), Vector2(x + 2, 0), Vector2(x * 1.6, -40)]), Color("#a8b090"))
					_poly(n, ellipse(Vector2(x * 1.6, -42), 4, 6, 8), lk[0], true, 0.8)
			"thornberry":
				_poly(n, PackedVector2Array([Vector2(-3, 0), Vector2(3, 0), Vector2(10, -50), Vector2(4, -52)]), Color("#5a3424"))
				for k in 6:
					_poly(n, ellipse(Vector2(randf_range(-14, 18), -14 - k * 6), 6, 6, 8), lk[0], true, 0.35)
			"moonroot_sap":
				_poly(n, ellipse(Vector2(0, -8), 30, 14, 14), Color("#34344a"))
				for k in 4:
					_poly(n, ellipse(Vector2(-12 + k * 8, -16 - (k % 2) * 6), 5, 7, 8), lk[0], true, 1.0)
		var lname := "spawn_%d" % i
		_add_light(lname, s["pos"], Vector2(120, 60), lk[1], 0.45, 30)
		spawns.append({"id": id, "pos": s["pos"], "node": n, "ring": ring, "light": lname, "picked": false})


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
		var p: Vector2 = e["pos"] + e["dir"] * 40.0
		_add_light("exit_" + s, p, Vector2(220, 110), col, 0.55, 40)
		var glow := Node2D.new()
		glow.position = p
		glow.z_index = -9
		add_child(glow)
		_poly(glow, ellipse(Vector2.ZERO, 90, 40, 20), Color(col, 0.55), false, 0.8)
		var lab := Label.new()
		lab.text = RunGraph.AREAS[RunGraph.area_of(to)]["name"]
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


# ------------------------------------------------------------------ gathering and lantern
func _process(delta: float) -> void:
	_clock += delta
	RenderingServer.global_shader_parameter_set("fs_env", Vector4(_clock, 0.0, 0.0, 0.0))
	var goal := 1.0 if RunState.lantern_bright else 0.0
	_lantern_k = move_toward(_lantern_k, goal, delta * 4.0)
	lighting.set_lantern(lerpf(0.45, 1.0, _lantern_k), lerpf(0.6, 1.0, _lantern_k), lerpf(0.4, 1.0, _lantern_k), 0.0, Vector2.ZERO)
	var best := -1
	var bd := PICK_RANGE
	for i in spawns.size():
		var s: Dictionary = spawns[i]
		var ring: Polygon2D = s["ring"]
		if s["picked"]:
			continue
		var d := player.global_position.distance_to(s["pos"])
		if d < bd and _picking < 0:
			bd = d
			best = i
		ring.color = Color(AMBER, 0.0)
	if best >= 0:
		(spawns[best]["ring"] as Polygon2D).color = Color(AMBER, 0.55 + 0.2 * sin(_clock * 5.0))
		if Input.is_action_just_pressed("interact"):
			_start_pick(best)


func _start_pick(i: int) -> void:
	_picking = i
	var to: Vector2 = spawns[i]["pos"] - player.global_position
	var idx := int(round(atan2(to.y * 2.0, to.x) / (PI / 4.0))) % 8
	anim.face_toward(ForagerAnim.DIRS[(idx + 8) % 8])
	player.override_input = Vector2.ZERO
	anim.play_harvest()


func _on_harvest_event(ev: String) -> void:
	if _picking < 0:
		return
	if ev == "drop" or ev == "pop":
		var s: Dictionary = spawns[_picking]
		if not s["picked"]:
			s["picked"] = true
			(s["node"] as Node2D).visible = false
			lighting.set_power(String(s["light"]), 0.0)
			RunState.add_item(String(s["id"]), String(L["area"]))
	if ev == "done":
		player.override_input = null
		_picking = -1


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("toggle_lantern"):
		RunState.lantern_bright = not RunState.lantern_bright
