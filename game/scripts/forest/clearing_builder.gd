extends Node2D
## FS-1: builds a forest clearing from the Paintkit export (tools/art/paintkit/export_forest.py).
##
## Layers, bottom to top (mirrors VF-B's compositor, forest_still.py):
##   ground plate (fs_ground.gdshader) · actor contact shadows (multiply) · y-sorted world (fs_world.gdshader)
##   · emission bloom (additive) · sparkles (additive) · mist · moon shafts (additive)
##   · [screen] far fog · foreground frame · vignette + grain (multiply) · [debug] reference compare, stats
##
## FS-2: the forager is a ForestPlayer (scenes/forest/player.tscn) with collision; FollowCamera; footprints from the JSON.
##
## Keys: WASD/arrows/left stick move · Shift/B/RT run · E/A gather · L/Y lantern bright/dim · F3 stats · F4 compare with VF-B (stand at the start)
##       F6 tuning panel · F7 colliders · F8 free camera · F9 sort points & occlusion (arrows pan) · Home snap camera · F10 VX-1 archive · Esc quit
## Command line:  godot --path game -- --fs1-capture | --fs2-capture | --fs2-route | --fs3b-views | --fs3b-walk | --fs3b-route | --fs3b3 | --fs3b3-route | --fs4 | --fs4-shots | --fs4-route | --fs5 | --fs5-shots | --fs5-route | --fs6 | --fs6-shots | --fs6-clips  [--stress] [--no-motion] [--bench-seconds=60] [--tag=name]

@export_file("*.json") var clearing_json := "res://assets/forest/clearing_01/clearing_01.json"
@export var reference_image := "res://assets/forest/clearing_01/debug/vfb_reference.png"

const PAN_SPEED := 700.0

var data: Dictionary
var base_dir: String
var lighting: FsLighting
var world: Node2D
var camera: FollowCamera
var forager: Node2D          # the painted forager sprite
var player: ForestPlayer
var anim: ForagerAnim        # FS-3b-2: 8-way facing + walk frames (D-034 = A)
var tuning: PlayerTuning
var colliders: Node2D
var stress := false

var _world_mat: ShaderMaterial
var _occ_mat: ShaderMaterial         # FS-4: same shader, occluder = true (props >= OCCLUDER_MIN_H tall)
var occlusion: FsOcclusion
var basket: ForestBasket                 # FS-5
var gathering: FsGathering
var hud: FsHud
var creature: Sprite2D               # the snoutroot (FS-4 window actor; FS-7 makes it move)
var sort_strips: Array = []          # FS-4: [Sprite2D strip, parent key] for sliced long props (debug view)
const OCCLUDER_MIN_H := 150.0        # px: props this tall turn see-through in front of an actor
var _glow_mat: ShaderMaterial
var _add_mat: CanvasItemMaterial
var _mul_mat: CanvasItemMaterial
var _compare: TextureRect
var _stats: Label
var _counts := {"sprites": 0, "glows": 0, "sparkles": 0}
var _tuning_panel: Control
const TUNING_PATH := "res://data/player_tuning.tres"
const ENV_TUNING_PATH := "res://data/env_tuning.tres"
var env_tuning: EnvTuning                    # FS-6
var env: FsEnv
const SNOUT_TUNING_PATH := "res://data/snoutroot_tuning.tres"
var snoutroot: Snoutroot                     # FS-7
var creature_shadow: Sprite2D
const SNOUT_BURROWS := [Vector2(20, 175), Vector2(300, 95)]   # clear of props (FS-7 plan §5), inside the walkable edge
var _mats := {}
var _player_mat: ShaderMaterial               # FS-6: the forager's own (her lantern glass dims and flickers)
var _player_glow_mat: ShaderMaterial                              # FS-6: world materials by (occluder, motion profile)

# FS-6 motion profiles by sprite key prefix (FOREST_SLICE_PLAN FS-6 §1–2).  sway = [px, speed rad/s, reference
# height px]: the sway at the top of a sprite that tall; a gust can lift it to 1.65x, so px = the plan's peak / 1.6.
# pulse = [amount, period s, phase, mode 0 breath / 1 flicker]; twinkle per column; drape = the willow's strands.
const SWAY_FERN := [1.25, 1.3, 120.0]        # ferns and small plants: 1-2 px
const SWAY_BUSH := [0.75, 1.0, 120.0]        # bushes: about 1 px
const SWAY_CROWN := [1.8, 0.6, 220.0]        # crowns: 1.5-3 px at the top, slower
const SWAY_TREE := [1.0, 0.5, 300.0]         # whole trees without a separate crown (their tops)
const MOTION := {
	"plant_fern": {"sway": SWAY_FERN}, "plant_fern_lady": {"sway": SWAY_FERN}, "plant_fern_sword": {"sway": SWAY_FERN},
	"plant_frond": {"sway": SWAY_FERN}, "plant_vine": {"sway": SWAY_FERN},
	"plant_broadleaf": {"sway": SWAY_BUSH}, "plant_bramble": {"sway": SWAY_BUSH}, "plant_berry": {"sway": SWAY_BUSH},
	"plant_moss": {},
	"plant_pod": {"sway": SWAY_FERN, "pulse": [0.08, 5.0, 0.0, 0.0]},          # lantern-pods: slow warm breath +-8%
	"glowcap": {"pulse": [0.12, 3.7, 0.0, 0.0]},                               # +-12%, 3.1-4.3 s
	"landmark_mushroom": {"pulse": [0.05, 7.0, 0.5, 0.0]},                     # very slow, +-5%
	"landmark": {"pulse": [0.10, 1.0, 0.0, 1.0]},                              # the shrine candle's flame
	"tree_willow": {"sway": [0.8, 0.5, 300.0], "drape": [2.75, 0.9, 0.3, 0.13], "pulse": [0.04, 4.0, 0.0, 0.0],
		"twinkle": 0.25},                                                       # strand tips 3-4 px, faint twinkle
}
# lights that pulse with a glow: light name prefix -> sprite key prefix
const LIGHT_GLOW := {"glowcap_": "glowcap", "lantern_pod_": "plant_pod", "mushroom_tree": "landmark_mushroom",
	"shrine_candle": "landmark", "willow_tips": "tree_willow"}


func _ready() -> void:
	if "--run" in OS.get_cmdline_user_args():      # G-1 / B10 R-3: the night run
		get_tree().change_scene_to_file.call_deferred("res://scenes/run/run_main.tscn")
		return
	stress = "--stress" in OS.get_cmdline_user_args()
	base_dir = clearing_json.get_base_dir()
	data = JSON.parse_string(FileAccess.get_file_as_string(clearing_json))
	_world_mat = ShaderMaterial.new()
	_world_mat.shader = preload("res://shaders/forest/fs_world.gdshader")
	_world_mat.set_shader_parameter("ground_compress", data["look"]["ground_y_compress"])
	_world_mat.set_shader_parameter("emission_k", data["look"]["emission_k"])
	_occ_mat = _world_mat.duplicate()
	_occ_mat.set_shader_parameter("occluder", true)
	_glow_mat = ShaderMaterial.new()
	_glow_mat.shader = preload("res://shaders/forest/fs_glow.gdshader")
	_glow_mat.set_shader_parameter("glow_k", data["look"].get("glow_k", 1.0))
	_add_mat = CanvasItemMaterial.new()
	_add_mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_mul_mat = CanvasItemMaterial.new()
	_mul_mat.blend_mode = CanvasItemMaterial.BLEND_MODE_MUL

	lighting = FsLighting.new()
	lighting.name = "Lighting"
	add_child(lighting)
	lighting.set_look(data["look"])
	_set_atmosphere_globals()

	tuning = load(TUNING_PATH) if ResourceLoader.exists(TUNING_PATH) else PlayerTuning.new()
	env_tuning = load(ENV_TUNING_PATH) if ResourceLoader.exists(ENV_TUNING_PATH) else EnvTuning.new()
	_build_ground()
	_build_world()
	_build_player()
	_build_collision()
	_build_lights()
	_build_gathering()
	_build_atmosphere()
	_build_env()
	_build_snoutroot()
	_build_screen_layers()
	_build_camera()
	_build_debug()
	if "--fs1-capture" in OS.get_cmdline_user_args():
		var cap := preload("res://scripts/forest/fs1_capture.gd").new()
		cap.clearing = self
		add_child(cap)
	elif "--fs3-capture" in OS.get_cmdline_user_args() or "--fs3-route" in OS.get_cmdline_user_args():
		var cap3 := preload("res://scripts/forest/fs3_capture.gd").new()
		cap3.clearing = self
		add_child(cap3)
	elif "--fs4" in OS.get_cmdline_user_args() or "--fs4-shots" in OS.get_cmdline_user_args() or "--fs4-logshot" in OS.get_cmdline_user_args() or "--fs4-route" in OS.get_cmdline_user_args():
		var cap4 := preload("res://scripts/forest/fs4_capture.gd").new()
		cap4.name = "FS4Capture"
		cap4.clearing = self
		add_child(cap4)
	elif "--fs5" in OS.get_cmdline_user_args() or "--fs5-shots" in OS.get_cmdline_user_args() or "--fs5-route" in OS.get_cmdline_user_args():
		var cap5 := preload("res://scripts/forest/fs5_capture.gd").new()
		cap5.name = "FS5Capture"
		cap5.clearing = self
		add_child(cap5)
	elif "--fs6" in OS.get_cmdline_user_args() or "--fs6-shots" in OS.get_cmdline_user_args() or "--fs6-clips" in OS.get_cmdline_user_args():
		var cap6 := preload("res://scripts/forest/fs6_capture.gd").new()
		cap6.name = "FS6Capture"
		cap6.clearing = self
		add_child(cap6)
	elif "--fs8" in OS.get_cmdline_user_args() or "--fs8-sweep" in OS.get_cmdline_user_args() or "--fs8-movie" in OS.get_cmdline_user_args():
		var cap8 := preload("res://scripts/forest/fs8_capture.gd").new()
		cap8.name = "FS8Capture"
		cap8.clearing = self
		add_child(cap8)
	elif "--fs7" in OS.get_cmdline_user_args() or "--fs7-clip" in OS.get_cmdline_user_args():
		var cap7 := preload("res://scripts/forest/fs7_capture.gd").new()
		cap7.name = "FS7Capture"
		cap7.clearing = self
		add_child(cap7)
	elif "--fs3b3" in OS.get_cmdline_user_args() or "--fs3b3-route" in OS.get_cmdline_user_args():
		var cap3b3 := preload("res://scripts/forest/fs3b3_capture.gd").new()
		cap3b3.name = "FS3b3Capture"
		cap3b3.clearing = self
		add_child(cap3b3)
	elif "--fs3b-walk" in OS.get_cmdline_user_args() or "--fs3b-route" in OS.get_cmdline_user_args():
		var cap3b2 := preload("res://scripts/forest/fs3b2_capture.gd").new()
		cap3b2.clearing = self
		add_child(cap3b2)
	elif "--fs3b-views" in OS.get_cmdline_user_args():
		var cap3b := preload("res://scripts/forest/fs3b_capture.gd").new()
		cap3b.clearing = self
		add_child(cap3b)
	elif "--fs2-capture" in OS.get_cmdline_user_args() or "--fs2-route" in OS.get_cmdline_user_args():
		var cap2 := preload("res://scripts/forest/fs2_capture.gd").new()
		cap2.clearing = self
		add_child(cap2)


func _tex(rel: String) -> Texture2D:
	return load(base_dir.path_join(rel)) as Texture2D


# ------------------------------------------------------------------ ground
func _build_ground() -> void:
	var p: Dictionary = data["plate"]
	var g := Sprite2D.new()
	g.name = "Ground"
	g.texture = _tex(p["texture"])
	g.centered = false
	g.position = Vector2(p["pos"][0], p["pos"][1])
	g.z_index = -10
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/forest/fs_ground.gdshader")
	m.set_shader_parameter("extra_tex", _tex(p["extra"]))
	var dc := Color(data["look"]["dapple_color"]) * float(data["look"]["dapple_k"])
	m.set_shader_parameter("dapple_color", Color(dc.r, dc.g, dc.b, 1.0))
	m.set_shader_parameter("emission_k", data["look"]["emission_k"])
	g.material = m
	add_child(g)
	var gg = data.get("ground_glow")
	if gg != null:
		var s := Sprite2D.new()
		s.name = "GroundGlow"
		s.texture = _tex("fx/ground_glow.png")
		s.centered = false
		s.position = Vector2(gg["pos"][0], gg["pos"][1])
		s.scale = Vector2.ONE * float(gg["scale"])
		s.material = _glow_mat
		s.z_index = 10
		add_child(s)


# ------------------------------------------------------------------ world
func _build_world() -> void:
	world = Node2D.new()
	world.name = "World"
	world.y_sort_enabled = true
	add_child(world)
	var decals := Node2D.new()
	decals.name = "ActorShadows"
	decals.z_index = -5
	add_child(decals)

	for s: Dictionary in data["sprites"]:
		var key: String = s["key"]
		var occ: bool = float(s["size"][1]) >= OCCLUDER_MIN_H and not (s["cat"] in ["player", "creature"])
		var ct := CanvasTexture.new()
		ct.diffuse_texture = _tex("sprites/%s.png" % key)
		ct.normal_texture = _tex("sprites/%s_n.png" % key)
		if s.get("emission", false):
			ct.specular_texture = _tex("sprites/%s_e.png" % key)
			ct.specular_color = Color.WHITE
		else:
			ct.specular_color = Color.BLACK
		if s.has("sort_line") and not ("--no-strips" in OS.get_cmdline_user_args()):
			_build_strips(s, ct, occ)
			continue
		var sp := Sprite2D.new()
		sp.name = key
		sp.texture = ct
		sp.centered = false
		sp.offset = -Vector2(s["foot"][0], s["foot"][1])
		sp.position = Vector2(s["pos"][0], s["pos"][1])
		if s["mirror"]:
			sp.scale.x = -1.0
		var mo := motion_for(key)
		var sway: Array = mo.get("sway", [])
		if s.has("crown") and not sway.is_empty():
			sway = []                        # the trunk stays put, its crown sways
		elif s.has("crown") and s["cat"] == "tree":
			mo = mo.duplicate()
			mo.erase("sway")
		if s["cat"] == "tree" and not s.has("crown") and not mo.has("sway"):
			mo = mo.duplicate()
			mo["sway"] = SWAY_TREE
		sp.material = _mat(occ, mo)
		sp.set_meta("occluder", occ)
		sp.set_meta("cat", s["cat"])
		world.add_child(sp)
		_counts["sprites"] += 1
		if s.has("crown"):
			# canopy crown finishing a trunk that is cut at the top; origin stays at the tree's foot for lighting
			var c: Dictionary = s["crown"]
			var cct := CanvasTexture.new()
			cct.diffuse_texture = _tex("sprites/%s.png" % c["key"])
			cct.normal_texture = _tex("sprites/%s_n.png" % c["key"])
			cct.specular_color = Color.BLACK
			var cr := Sprite2D.new()
			cr.name = "Crown"
			cr.texture = cct
			cr.centered = false
			cr.offset = Vector2(c["anchor"][0], c["anchor"][1]) - Vector2(c["foot"][0], c["foot"][1])
			cr.material = _mat(occ, {"sway": SWAY_CROWN})
			sp.add_child(cr)
			_counts["crowns"] = _counts.get("crowns", 0) + 1
		if s["cat"] == "player":
			forager = sp
		if s["cat"] == "creature":
			creature = sp
			var sh := Sprite2D.new()
			sh.texture = _tex(data["fx"]["shadows"]["creature"])
			var w := float(sh.texture.get_width())
			var h := float(sh.texture.get_height())
			sh.centered = false
			# the blob is built with the foot at (2r, r) of a (5r x 2.4r) image
			sh.offset = -Vector2(w * 0.4, h / 2.4)
			sh.position = sp.position
			sh.material = _mul_mat
			decals.add_child(sh)
			creature_shadow = sh
		if s.get("emission", false):
			# child of its sprite: drawn right after it in the y-sort, so sprites in front cover the bloom
			var gl := Sprite2D.new()
			gl.name = "Glow"
			gl.texture = _tex("sprites/%s_g.png" % key)
			gl.centered = false
			var pad := float(s["glow_pad"])
			var k := float(s["glow_scale"])
			gl.offset = -(Vector2(s["foot"][0], s["foot"][1]) + Vector2(pad, pad)) / k
			gl.scale = Vector2(k, k)
			gl.material = _glow_for(mo, float(s["size"][1]))
			sp.add_child(gl)
			_counts["glows"] += 1


func motion_for(key: String) -> Dictionary:
	## FS-6: the motion profile for a sprite key (longest matching prefix; numbered suffix ignored)
	var best := ""
	for k: String in MOTION:
		if key.begins_with(k) and k.length() > best.length():
			best = k
	return MOTION.get(best, {}) if best != "" else {}


func _mat(occ: bool, mo: Dictionary) -> ShaderMaterial:
	## shared world materials, one per (occluder, motion profile)
	var id := "%s|%s" % [occ, mo]
	if not _mats.has(id):
		var m: ShaderMaterial = (_occ_mat if occ else _world_mat)
		if not mo.is_empty():
			m = m.duplicate()
			var sw: Array = mo.get("sway", [])
			if not sw.is_empty():
				m.set_shader_parameter("sway", Vector4(sw[0], sw[1], sw[2], 0.0))
			var dr: Array = mo.get("drape", [])
			if not dr.is_empty():
				m.set_shader_parameter("drape", Vector4(dr[0], dr[1], dr[2], dr[3]))
			var pu: Array = mo.get("pulse", [])
			if not pu.is_empty():
				m.set_shader_parameter("pulse", Vector4(pu[0], pu[1], pu[2], pu[3]))
			m.set_shader_parameter("twinkle", float(mo.get("twinkle", 0.0)))
		_mats[id] = m
	return _mats[id]


func _glow_for(mo: Dictionary, h: float) -> ShaderMaterial:
	## the bloom of a glowing sprite sways and pulses with it
	var sw: Array = mo.get("sway", [])
	var pu: Array = mo.get("pulse", [])
	if sw.is_empty() and pu.is_empty():
		return _glow_mat
	var m: ShaderMaterial = _glow_mat.duplicate()
	if not sw.is_empty():
		m.set_shader_parameter("sway", Vector4(float(sw[0]) * clampf(h / float(sw[2]), 0.4, 1.0), sw[1], sw[2], 0.0))
	if not pu.is_empty():
		m.set_shader_parameter("pulse", Vector4(pu[0], pu[1], pu[2], pu[3]))
	return m


func _build_env() -> void:
	## FS-6: the motion clock, sparkle motion, lantern; lights pulse with the glow that casts them
	for l: Dictionary in lighting.lights:
		var lname: String = l["name"]
		for lp: String in LIGHT_GLOW:
			if not lname.begins_with(lp):
				continue
			var mo := motion_for(LIGHT_GLOW[lp])
			var best: Vector2 = Vector2.INF
			for s: Dictionary in data["sprites"]:
				if motion_for(s["key"]) != mo or not s.get("emission", false):
					continue
				var sp := Vector2(s["pos"][0], s["pos"][1])
				if sp.distance_to(l["pool"]) < best.distance_to(l["pool"]):
					best = sp
			if best != Vector2.INF:
				var pu: Array = mo["pulse"]
				lighting.set_pulse(lname, pu[0], pu[1], pu[2], pu[3], best)
	env = FsEnv.new()
	env.name = "Env"
	add_child(env)
	env.setup(self, env_tuning)
	if anim:
		env.set_player_materials(_player_mat, _player_glow_mat)


func _build_snoutroot() -> void:
	## FS-7: the moving snoutroot replaces the still (its frame 0); home patch, 2 burrows, tracks
	if creature == null or not DirAccess.dir_exists_absolute(base_dir.path_join("anim/snoutroot")):
		return
	var dir := base_dir.path_join("anim/snoutroot")
	var home := creature.position
	creature.visible = false
	var mat: ShaderMaterial = _world_mat.duplicate()
	mat.set_shader_parameter("rim_k", 1.6)
	var decals := get_node("ActorShadows") as Node2D
	var patch := Sprite2D.new()
	patch.name = "SnoutrootHome"
	var pct := CanvasTexture.new()
	pct.diffuse_texture = load(dir.path_join("home_patch.png"))
	pct.normal_texture = load(dir.path_join("home_patch_n.png"))
	pct.specular_color = Color.BLACK
	patch.texture = pct
	patch.position = home + Vector2(0, 4)
	patch.material = _world_mat
	patch.z_index = -1
	decals.add_child(patch)
	var bt := CanvasTexture.new()
	bt.diffuse_texture = load(dir.path_join("burrow.png"))
	bt.normal_texture = load(dir.path_join("burrow_n.png"))
	bt.specular_color = Color.BLACK
	var bur: Array[Vector2] = []
	for i in SNOUT_BURROWS.size():
		var b := Sprite2D.new()
		b.name = "Burrow%d" % i
		b.texture = bt
		b.centered = false
		b.offset = -Vector2(30, 22)
		b.position = SNOUT_BURROWS[i]
		b.material = _world_mat
		b.set_meta("cat", "prop")
		world.add_child(b)
		bur.append(SNOUT_BURROWS[i])
	var t: SnoutrootTuning = load(SNOUT_TUNING_PATH) if ResourceLoader.exists(SNOUT_TUNING_PATH) else SnoutrootTuning.new()
	snoutroot = Snoutroot.new()
	snoutroot.name = "Snoutroot"
	world.add_child(snoutroot)
	snoutroot.setup(self, t, mat, dir, home, bur, creature_shadow, decals)
	if occlusion:
		occlusion.creature = snoutroot


func _build_strips(s: Dictionary, ct: CanvasTexture, occ: bool) -> void:
	## FS-4: a long prop is cut into vertical strips (regions of the same texture).  Each strip's node sits at its own
	## sort point on the prop's sort_line, so the y-sort is right along its whole length; its offset keeps every pixel
	## exactly where the whole sprite drew it, and foot_dy keeps the lighting on the prop's real foot.
	## Same strip rule as tools/checks/check_sort.py.
	var sl: Dictionary = s["sort_line"]
	var n := int(sl["strips"])
	var w := float(s["size"][0])
	var h := float(s["size"][1])
	var foot := Vector2(s["foot"][0], s["foot"][1])
	var pos := Vector2(s["pos"][0], s["pos"][1])
	var mirror := -1.0 if s["mirror"] else 1.0
	var a := Vector2(sl["a"][0], sl["a"][1])
	var b := Vector2(sl["b"][0], sl["b"][1])
	for i in n:
		var x0 := roundf(w * i / n)
		var x1 := roundf(w * (i + 1) / n)
		var cx := (x0 + x1) / 2.0 - foot.x
		var t := clampf((cx - a.x) / (b.x - a.x), 0.0, 1.0)
		var sy := lerpf(a.y, b.y, t)
		var sp := Sprite2D.new()
		sp.name = "%s_strip%d" % [s["key"], i]
		sp.texture = ct
		sp.centered = false
		sp.region_enabled = true
		sp.region_rect = Rect2(x0, 0, x1 - x0, h)
		sp.position = pos + Vector2(cx * mirror, sy)
		sp.offset = Vector2(x0 - foot.x - cx, -foot.y - sy)
		sp.scale.x = mirror
		var m: ShaderMaterial = (_occ_mat if occ else _world_mat).duplicate()
		m.set_shader_parameter("foot_dy", -sy)
		sp.material = m
		sp.set_meta("cat", s["cat"])
		sp.set_meta("occluder", occ)
		world.add_child(sp)
		sort_strips.append([sp, s["key"]])
	_counts["sprites"] += 1
	_counts["strips"] = _counts.get("strips", 0) + n


func _build_lights() -> void:
	for l: Dictionary in data["lights"]:
		var node: Node2D = player if l.get("attach", "") == "forager" else null
		lighting.add_light(l, node)
	if stress:  # FS-1 stress tier: twice the lights
		for l: Dictionary in data["lights"].duplicate(true):
			if l.get("attach", "") == "forager":
				continue
			l["name"] = String(l["name"]) + "_x2"      # FS-6: unique names (pulses, probes look lights up by name)
			l["pool"] = [l["pool"][0] + 140.0, l["pool"][1] + 70.0]
			l["pos"] = [l["pos"][0] + 140.0, l["pos"][1] + 70.0]
			lighting.add_light(l)
		for l: Dictionary in data["lights"]:
			if l.get("attach", "") == "forager":
				var l2: Dictionary = l.duplicate(true)
				l2["name"] = String(l2["name"]) + "_x2"
				l2["pool"] = [l2["pool"][0] - 300.0, l2["pool"][1] + 120.0]
				l2["pos"] = [l2["pos"][0] - 300.0, l2["pos"][1] + 120.0]
				lighting.add_light(l2)


# ------------------------------------------------------------------ player + collision (FS-2)
func _build_player() -> void:
	player = (load("res://scenes/forest/player.tscn") as PackedScene).instantiate()
	player.tuning = tuning
	player.position = forager.position
	world.add_child(player)
	forager.get_parent().remove_child(forager)
	forager.position = Vector2.ZERO
	player.add_child(forager)
	player.sprite = forager
	var sh := Sprite2D.new()
	sh.name = "Shadow"
	sh.texture = _tex(data["fx"]["shadows"]["player"])
	sh.centered = false
	sh.offset = -Vector2(sh.texture.get_width() * 0.4, sh.texture.get_height() / 2.4)
	sh.material = _mul_mat
	sh.z_index = -5            # under every standing sprite, above the ground (-10)
	player.add_child(sh)
	if FileAccess.file_exists(base_dir.path_join("anim/walk/walk.json")):
		anim = ForagerAnim.new()
		anim.name = "ForagerAnim"
		player.add_child(anim)
		_player_mat = _world_mat.duplicate()
		_player_glow_mat = _glow_mat.duplicate()
		anim.setup(player, forager, base_dir.path_join("anim"), _player_mat, _player_glow_mat, data["look"])
		player.sprite = anim
		occlusion = FsOcclusion.new()
		occlusion.name = "Occlusion"
		add_child(occlusion)
		occlusion.setup(player, anim, creature)



func _build_gathering() -> void:
	## FS-5: glowcap picking, basket and HUD (after the lights: clusters dim their own light)
	if anim == null or not FileAccess.file_exists(base_dir.path_join("anim/harvest/s.json")):
		return
	basket = ForestBasket.new()
	basket.name = "Basket"
	add_child(basket)
	gathering = FsGathering.new()
	gathering.name = "Gathering"
	add_child(gathering)
	gathering.setup(self, basket)
	hud = FsHud.new()
	hud.name = "Hud"
	add_child(hud)
	hud.setup(basket, load("res://data/ingredients/glowcap.tres"))


func _ellipse_points(c: Vector2, r: Vector2, n: int) -> PackedVector2Array:
	var pts := PackedVector2Array()
	for i in n:
		var a := TAU * i / n
		pts.append(c + Vector2(cos(a) * r.x, sin(a) * r.y))
	return pts


func _build_collision() -> void:
	colliders = Node2D.new()
	colliders.name = "Colliders"
	add_child(colliders)
	var body := StaticBody2D.new()
	body.name = "Props"
	colliders.add_child(body)
	for s: Dictionary in data["sprites"]:
		if not s.has("footprint") or s["footprint"] == null:
			continue
		var f: Dictionary = s["footprint"]
		var foot := Vector2(s["pos"][0], s["pos"][1])
		var pts: PackedVector2Array
		if f["type"] == "ellipse":
			pts = _ellipse_points(foot + Vector2(f["center"][0], f["center"][1]), Vector2(f["radii"][0], f["radii"][1]), 16)
		else:
			for p in f["points"]:
				pts.append(foot + Vector2(p[0], p[1]))
		var cp := CollisionPolygon2D.new()
		cp.polygon = pts
		cp.set_meta("key", s["key"])
		body.add_child(cp)
	var w: Dictionary = data["walkable"]
	var edge := CollisionPolygon2D.new()
	edge.name = "WalkableEdge"
	edge.build_mode = CollisionPolygon2D.BUILD_SEGMENTS
	var ring := _ellipse_points(Vector2(w["center"][0], w["center"][1]), Vector2(w["radii"][0], w["radii"][1]), int(w["points"]))
	ring.append(ring[0])
	edge.polygon = ring
	body.add_child(edge)
	var dbg := ColliderDebug.new()
	dbg.name = "ColliderDebug"
	dbg.source = body
	dbg.z_index = 60
	dbg.visible = false
	add_child(dbg)
	var sd := SortDebug.new()
	sd.name = "SortDebug"
	sd.clearing = self
	sd.z_index = 61
	sd.visible = "--sort-debug" in OS.get_cmdline_user_args()
	add_child(sd)


# ------------------------------------------------------------------ atmosphere (world space)
func _set_atmosphere_globals() -> void:
	# far fog + mist are applied inside the lit shaders before the tonemap (VF-B order); see fs_light.gdshaderinc
	var p: Dictionary = data["plate"]
	RenderingServer.global_shader_parameter_set("fs_mist", _tex(data["fx"]["mist"]["texture"]))
	RenderingServer.global_shader_parameter_set("fs_mist_rect", Vector4(p["pos"][0], p["pos"][1], p["size"][0], p["size"][1]))
	var fc := Color(data["look"]["fog_color"])
	RenderingServer.global_shader_parameter_set("fs_fog", Vector4(fc.r, fc.g, fc.b, data["look"]["far_fog_k"]))
	RenderingServer.global_shader_parameter_set("fs_mist_layers", 2 if stress else 1)


func _build_atmosphere() -> void:
	var plate_pos := Vector2(data["plate"]["pos"][0], data["plate"]["pos"][1])
	var sparks := Node2D.new()
	sparks.name = "Sparkles"
	sparks.z_index = 11
	add_child(sparks)
	var tex := {"firefly": _tex("fx/spark_firefly.png"), "spore": _tex("fx/spark_spore.png")}
	var reps := 2 if stress else 1
	for r in reps:
		for s: Dictionary in data["sparkles"]:
			var d := Sprite2D.new()
			d.texture = tex[s["kind"]]
			d.position = Vector2(s["pos"][0], s["pos"][1]) + Vector2(r * 37.0, r * -23.0)
			d.modulate = Color(s["color"][0], s["color"][1], s["color"][2])
			d.material = _add_mat
			sparks.add_child(d)
			_counts["sparkles"] += 1
	var shafts := Sprite2D.new()
	shafts.name = "MoonShafts"
	shafts.texture = _tex(data["fx"]["shafts"]["texture"])
	shafts.centered = false
	shafts.position = plate_pos
	shafts.scale = Vector2.ONE * float(data["fx"]["shafts"]["scale"])
	shafts.material = _add_mat
	shafts.z_index = 13
	add_child(shafts)


# ------------------------------------------------------------------ screen layers
func _full_rect(tex: Texture2D) -> TextureRect:
	var r := TextureRect.new()
	r.texture = tex
	r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	r.stretch_mode = TextureRect.STRETCH_SCALE
	r.set_anchors_preset(Control.PRESET_FULL_RECT)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return r


func _build_screen_layers() -> void:
	var atmo := CanvasLayer.new()
	atmo.name = "ScreenAtmosphere"
	atmo.layer = 1
	add_child(atmo)
	atmo.add_child(_full_rect(_tex(data["fx"]["frame"])))
	var fin := CanvasLayer.new()
	fin.name = "ScreenFinish"
	fin.layer = 2
	add_child(fin)
	var v := _full_rect(_tex(data["fx"]["vignette"]))
	v.material = _mul_mat
	fin.add_child(v)


func _build_camera() -> void:
	camera = FollowCamera.new()
	camera.name = "Camera"
	camera.target = player
	camera.tuning = tuning
	var lim: Array = data["camera"]["limits"]
	camera.plate_rect = Rect2(Vector2(lim[0], lim[1]), Vector2(lim[2] - lim[0], lim[3] - lim[1]))
	camera.framing_offset = Vector2(data["camera"]["center"][0], data["camera"]["center"][1])
	add_child(camera)
	camera.make_current()
	reset_camera()


func reset_camera() -> void:
	camera.snap()


# ------------------------------------------------------------------ debug
func _build_debug() -> void:
	var dbg := CanvasLayer.new()
	dbg.name = "Debug"
	dbg.layer = 100
	add_child(dbg)
	if ResourceLoader.exists(reference_image):
		_compare = _full_rect(load(reference_image))
		_compare.visible = false
		dbg.add_child(_compare)
	_stats = Label.new()
	_stats.position = Vector2(16, 12)
	_stats.add_theme_font_size_override("font_size", 20)
	_stats.add_theme_color_override("font_outline_color", Color.BLACK)
	_stats.add_theme_constant_override("outline_size", 6)
	_stats.visible = false
	dbg.add_child(_stats)


func stats_text() -> String:
	return "FPS %d   frame %.2f ms\ndraw calls %d   objects %d\nvideo mem %.0f MB   texture mem %.0f MB\nlights %d   sprites %d   glows %d   sparkles %d%s\ncamera %s%s" % [
		Engine.get_frames_per_second(),
		Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0,
		Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
		Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME),
		Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0,
		Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1048576.0,
		lighting.light_count(), _counts["sprites"], _counts["glows"], _counts["sparkles"],
		"   STRESS x2" if stress else "",
		camera.position, "\nplayer %s  speed %.0f px/s%s%s" % [player.position.round(), player.ground_speed(),
			"  RUN" if player.is_running() else "", "\nF8 FREE CAMERA" if not camera.follow else ""]
			+ (("
facing %s  %s  frame %d  turns %d" % [anim.direction.to_upper(), anim.state,
				anim.shown_frame(), anim.turns]) if anim else "")
			+ ("\nF4: showing VF-B reference" if _compare and _compare.visible else ""),
	]


func _process(delta: float) -> void:
	var pan := Input.get_vector("move_left", "move_right", "move_up", "move_down") if not camera.follow else Vector2.ZERO
	if pan != Vector2.ZERO:
		camera.position += pan * PAN_SPEED * delta * (2.0 if Input.is_action_pressed("run") else 1.0)
		var lim: Array = data["camera"]["limits"]
		var half := get_viewport_rect().size / 2.0
		camera.position = camera.position.clamp(Vector2(lim[0], lim[1]) + half, Vector2(lim[2], lim[3]) - half)
	if _stats.visible:
		_stats.text = stats_text()


func set_compare(on: bool) -> void:
	if _compare:
		if on:
			reset_camera()
		_compare.visible = on


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("toggle_lantern") and env:
		env.toggle_lantern()
	elif event.is_action_pressed("toggle_debug"):
		_stats.visible = not _stats.visible
	elif event.is_action_pressed("compare_reference"):
		set_compare(not (_compare and _compare.visible))
	elif event.is_action_pressed("camera_reset"):
		reset_camera()
	elif event.is_action_pressed("toggle_sort_debug"):
		var sd := get_node("SortDebug") as Node2D
		sd.visible = not sd.visible
	elif event.is_action_pressed("toggle_colliders"):
		var d := get_node("ColliderDebug") as Node2D
		d.visible = not d.visible
	elif event.is_action_pressed("toggle_free_camera"):
		camera.follow = not camera.follow
		player.input_enabled = camera.follow
		if camera.follow:
			reset_camera()
	elif event.is_action_pressed("toggle_tuning"):
		if _tuning_panel == null:
			_tuning_panel = TuningPanel.new()
			_tuning_panel.tuning = tuning
			_tuning_panel.save_path = TUNING_PATH
			_tuning_panel.extra = [["Environment motion (FS-6)", env_tuning, ENV_TUNING_PATH]]
			if snoutroot:
				_tuning_panel.extra.append(["Snoutroot (FS-7)", snoutroot.tuning, SNOUT_TUNING_PATH])
			get_node("Debug").add_child(_tuning_panel)
		else:
			_tuning_panel.visible = not _tuning_panel.visible
	elif event.is_action_pressed("open_vx1_archive"):
		get_tree().change_scene_to_file("res://scenes/vx1/vx1_launcher.tscn")
	elif event.is_action_pressed("back_to_menu"):
		get_tree().quit()
