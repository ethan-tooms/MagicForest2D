extends Node2D
## VX-1 / P1 — "Ink Storybook" 2D prototype.
## Hand-made (code-generated) vector art, cutout rigs, 2D lights, mist and a
## paper finish, viewed from a diagonal dimetric camera.
## Controls: WASD/arrows move, Shift run, L dims the lantern, F3 stats, Esc menu.

const ART := "res://assets/vx1/p1/"
const PLAYER_SCALE := 0.68     # ~136 px tall on a 1080p screen (D-007 proposal)
const CREATURE_SCALE := 0.8
const WALK_SPEED := 170.0
const RUN_SPEED := 280.0
const BOUNDS := Vector2(980, 470)   # walkable ellipse radii (dimetric 2:1)

var world: Node2D
var player: CutoutRig
var snoutroot: CutoutRig
var camera: Camera2D
var lantern_light: PointLight2D
var lantern_glow: Sprite2D
var overlay: Label
var autopilot := false
var lantern_dimmed := false
var _waypoints := [Vector2(-160, 120), Vector2(260, 40), Vector2(120, -180), Vector2(-320, -60)]
var _wp := 0
var _sway_nodes: Array[Node2D] = []
var _glow_lights: Array[PointLight2D] = []
var _t := 0.0
var _snout_timer := 0.0


func _ready() -> void:
	var cm := CanvasModulate.new()
	cm.color = Color("2c3555")
	add_child(cm)

	var moon := DirectionalLight2D.new()
	moon.color = Color("9fc4e8")
	moon.energy = 0.16
	moon.blend_mode = Light2D.BLEND_MODE_ADD
	add_child(moon)

	_add_sprite(self, "ground", Vector2.ZERO, 1.0)

	world = Node2D.new()
	world.y_sort_enabled = true
	add_child(world)

	# Trees (back row, mid, framing)
	_add_prop("tree_b", Vector2(-180, -430), 0.95)
	_add_prop("tree_a", Vector2(430, -320), 1.0)
	_add_prop("tree_c", Vector2(-700, -170), 1.0)
	_add_prop("tree_b", Vector2(880, 90), 1.05, true)
	_add_prop("tree_a", Vector2(-960, 330), 1.15, true)
	# Undergrowth
	var ferns := [[-520, -40], [-300, -300], [80, -360], [560, -120], [720, 300], [-640, 260],
			[-80, 360], [340, 340], [-860, 40], [900, -220], [200, -260]]
	for i in ferns.size():
		_add_prop("fern_a" if i % 2 == 0 else "fern_b", Vector2(ferns[i][0], ferns[i][1]), 0.9 + (i % 3) * 0.1, i % 2 == 1)
	# Dense border ring (Bastion-style framing): bushes and ferns crowd the clearing's edge.
	var rng := RandomNumberGenerator.new()
	rng.seed = 77
	for i in 34:
		var a := TAU * i / 34.0 + rng.randf_range(-0.05, 0.05)
		var r := rng.randf_range(0.93, 1.12)
		var pos := Vector2(cos(a) * BOUNDS.x * 1.12 * r, sin(a) * BOUNDS.y * 1.15 * r)
		var art: String = ["bush_a", "bush_b", "fern_a", "bush_a"][i % 4]
		_add_prop(art, pos, rng.randf_range(0.9, 1.3), rng.randf() < 0.5)
	# Glowcaps (the ingredient)
	for pos in [Vector2(170, 150), Vector2(-420, 70), Vector2(610, -70)]:
		var g := _add_prop("glowcap", pos, CREATURE_SCALE, false)
		_add_glow(g, Vector2(0, -60), Color("7df5e6"), 0.8, 0.8)
		_add_glow(g, Vector2(10, -40), Color("ffb84a"), 0.6, 0.45)

	# Snoutroot (creature) sniffing near a glowcap
	snoutroot = CutoutRig.new()
	snoutroot.rig_name = "snoutroot"
	snoutroot.position = Vector2(330, 190)
	snoutroot.scale = Vector2(-CREATURE_SCALE, CREATURE_SCALE)
	world.add_child(snoutroot)
	snoutroot.state = "calm"

	# Player
	player = CutoutRig.new()
	player.rig_name = "player"
	player.position = _waypoints[0]
	player.scale = Vector2(PLAYER_SCALE, PLAYER_SCALE)
	world.add_child(player)

	lantern_light = PointLight2D.new()
	lantern_light.texture = _radial(512)
	lantern_light.color = Color("ffcf86")
	lantern_light.energy = 1.35
	lantern_light.texture_scale = 2.6
	add_child(lantern_light)
	lantern_glow = _glow_sprite(Color(1.0, 0.8, 0.45, 0.55), 0.55)
	add_child(lantern_glow)

	camera = Camera2D.new()
	camera.position_smoothing_enabled = true
	camera.position_smoothing_speed = 4.0
	camera.zoom = Vector2(1.0, 1.0)
	add_child(camera)
	camera.global_position = player.global_position + Vector2(60, -40)

	_add_fog(Vector2(-1300, -380), Vector2(2600, 420), 0.18, 0)
	_add_fog(Vector2(-1400, 120), Vector2(2800, 520), 0.22, 1)
	_add_canopy_overhang()
	_add_fireflies()
	_add_paper_overlay()
	_add_overlay()
	if has_meta("demo"):
		autopilot = true


# ------------------------------------------------------------ building ----

func _add_sprite(parent: Node, art: String, pos: Vector2, scl: float, flip := false) -> Sprite2D:
	var manifest: Dictionary = _manifest()
	var s := Sprite2D.new()
	s.texture = load(ART + art + ".svg")
	s.centered = false
	var anchor: Array = manifest[art].anchor
	s.offset = -Vector2(anchor[0], anchor[1])
	s.position = pos
	s.scale = Vector2(-scl if flip else scl, scl)
	parent.add_child(s)
	return s


var _manifest_cache: Dictionary
func _manifest() -> Dictionary:
	if _manifest_cache.is_empty():
		_manifest_cache = JSON.parse_string(FileAccess.get_file_as_string(ART + "rig.json"))
	return _manifest_cache


func _add_prop(art: String, pos: Vector2, scl: float, flip := false) -> Sprite2D:
	var s := _add_sprite(world, art, pos, scl, flip)
	if art.begins_with("fern") or art.begins_with("tree"):
		s.set_meta("sway_phase", randf() * TAU)
		s.set_meta("sway_amp", 0.035 if art.begins_with("fern") else 0.012)
		_sway_nodes.append(s)
	return s


func _radial(size: int) -> GradientTexture2D:
	var g := Gradient.new()
	g.set_color(0, Color(1, 1, 1, 1))
	g.add_point(0.4, Color(1, 1, 1, 0.5))
	g.set_color(g.get_point_count() - 1, Color(1, 1, 1, 0))
	var t := GradientTexture2D.new()
	t.gradient = g
	t.width = size
	t.height = size
	t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5)
	t.fill_to = Vector2(0.5, 0.0)
	return t


func _glow_sprite(col: Color, scl: float) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = load(ART + "glow.svg")
	s.modulate = col
	s.scale = Vector2(scl, scl * 0.75)
	var m := CanvasItemMaterial.new()
	m.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	m.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	s.material = m
	return s


func _add_glow(parent: Node2D, offset: Vector2, col: Color, energy: float, scl: float) -> void:
	var l := PointLight2D.new()
	l.texture = _radial(256)
	l.color = col
	l.energy = energy
	l.texture_scale = scl * 2.0
	l.position = offset
	l.set_meta("base", energy)
	l.set_meta("phase", randf() * TAU)
	parent.add_child(l)
	_glow_lights.append(l)
	var gs := _glow_sprite(Color(col, 0.35), scl * 0.6)
	gs.position = offset
	parent.add_child(gs)


func _add_fog(pos: Vector2, size: Vector2, density: float, idx: int) -> void:
	var r := ColorRect.new()
	r.position = pos
	r.size = size
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var noise := FastNoiseLite.new()
	noise.seed = 40 + idx
	noise.frequency = 0.012
	noise.fractal_octaves = 3
	var nt := NoiseTexture2D.new()
	nt.width = 512
	nt.height = 256
	nt.seamless = true
	nt.noise = noise
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/vx1_fog_soft.gdshader")
	mat.set_shader_parameter("noise_tex", nt)
	mat.set_shader_parameter("density", density)
	mat.set_shader_parameter("drift", Vector2(0.006 + idx * 0.004, 0.0015))
	r.material = mat
	r.z_index = 5
	add_child(r)


func _add_canopy_overhang() -> void:
	# Dark leaf masses hanging into the top of frame: framing + depth.
	for i in 3:
		var s := _add_sprite(self, "tree_c", Vector2(-1100 + i * 1050, -700), 1.6, i % 2 == 1)
		s.modulate = Color(0.16, 0.18, 0.28)
		s.z_index = 6
		s.set_meta("sway_phase", i * 1.7)
		s.set_meta("sway_amp", 0.006)
		_sway_nodes.append(s)


func _add_fireflies() -> void:
	var p := GPUParticles2D.new()
	p.amount = 70
	p.lifetime = 8.0
	p.preprocess = 8.0
	p.texture = load(ART + "glow.svg")
	var cim := CanvasItemMaterial.new()
	cim.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	cim.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	p.material = cim
	var m := ParticleProcessMaterial.new()
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	m.emission_box_extents = Vector3(1000, 480, 0)
	m.gravity = Vector3.ZERO
	m.direction = Vector3(0, -1, 0)
	m.spread = 180.0
	m.initial_velocity_min = 4.0
	m.initial_velocity_max = 14.0
	m.scale_min = 0.03
	m.scale_max = 0.06
	m.turbulence_enabled = true
	m.turbulence_noise_strength = 2.0
	var ramp := Gradient.new()
	ramp.set_color(0, Color(0.85, 1.0, 0.6, 0.0))
	ramp.add_point(0.3, Color(0.85, 1.0, 0.6, 0.9))
	ramp.add_point(0.5, Color(0.85, 1.0, 0.6, 0.2))
	ramp.add_point(0.7, Color(0.85, 1.0, 0.6, 0.9))
	ramp.set_color(ramp.get_point_count() - 1, Color(0.85, 1.0, 0.6, 0.0))
	var rt := GradientTexture1D.new()
	rt.gradient = ramp
	m.color_ramp = rt
	p.process_material = m
	p.visibility_rect = Rect2(-1200, -700, 2400, 1400)
	p.z_index = 4
	add_child(p)


func _add_paper_overlay() -> void:
	var layer := CanvasLayer.new()
	layer.layer = 50
	var r := ColorRect.new()
	r.set_anchors_preset(Control.PRESET_FULL_RECT)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/vx1_paper_overlay.gdshader")
	var grain := FastNoiseLite.new()
	grain.frequency = 0.9
	var gt := NoiseTexture2D.new()
	gt.width = 512
	gt.height = 512
	gt.seamless = true
	gt.noise = grain
	var mottle := FastNoiseLite.new()
	mottle.frequency = 0.01
	mottle.fractal_octaves = 4
	var mt := NoiseTexture2D.new()
	mt.width = 512
	mt.height = 512
	mt.seamless = true
	mt.noise = mottle
	mat.set_shader_parameter("grain_tex", gt)
	mat.set_shader_parameter("mottle_tex", mt)
	r.material = mat
	layer.add_child(r)
	add_child(layer)


func _add_overlay() -> void:
	var layer := CanvasLayer.new()
	layer.layer = 100
	overlay = Label.new()
	overlay.position = Vector2(16, 12)
	overlay.add_theme_font_size_override("font_size", 20)
	overlay.visible = false
	layer.add_child(overlay)
	add_child(layer)


# ------------------------------------------------------------ runtime -----

func _process(delta: float) -> void:
	_t += delta
	_move_player(delta)

	lantern_light.global_position = player.lantern_glass_global()
	lantern_glow.global_position = lantern_light.global_position
	var flicker := 1.0 + sin(_t * 9.0) * 0.03 + sin(_t * 23.0) * 0.02
	lantern_light.energy = (0.35 if lantern_dimmed else 1.35) * flicker
	lantern_light.texture_scale = 1.3 if lantern_dimmed else 2.6
	lantern_glow.modulate.a = 0.15 if lantern_dimmed else 0.55

	for l in _glow_lights:
		l.energy = l.get_meta("base") * (0.85 + 0.15 * sin(_t * 1.6 + l.get_meta("phase")))
	for s in _sway_nodes:
		s.skew = sin(_t * 1.1 + s.get_meta("sway_phase")) * s.get_meta("sway_amp")

	# Snoutroot: calm sniffing, startles when the player comes close (or every few seconds in demo).
	_snout_timer += delta
	var near := player.global_position.distance_to(snoutroot.global_position) < 260.0
	if near or (_snout_timer > 4.0 and fmod(_snout_timer, 6.0) < 1.8):
		snoutroot.state = "alert"
	else:
		snoutroot.state = "calm"

	camera.global_position = player.global_position + Vector2(40, -60)

	if Input.is_action_just_pressed("toggle_lantern"):
		set_lantern_dimmed(not lantern_dimmed)
	if Input.is_action_just_pressed("toggle_debug"):
		overlay.visible = not overlay.visible
	if overlay.visible:
		overlay.text = "P1 Ink Storybook 2D | FPS %d | %s | draw calls %d" % [
			Engine.get_frames_per_second(), RenderingServer.get_current_rendering_method(),
			Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)]


func _move_player(delta: float) -> void:
	var dir := Vector2.ZERO
	var run := Input.is_action_pressed("run")
	if autopilot:
		var target: Vector2 = _waypoints[_wp]
		var to := target - player.position
		if to.length() < 12.0:
			_wp = (_wp + 1) % _waypoints.size()
		else:
			dir = to.normalized()
			dir.y *= 2.0  # undo the dimetric squash applied below
			dir = dir.normalized()
	else:
		dir = Input.get_vector("move_left", "move_right", "move_up", "move_down")
	var speed := RUN_SPEED if run else WALK_SPEED
	var vel := Vector2(dir.x, dir.y * 0.5) * speed  # dimetric: vertical ground distance is halved on screen
	var next := player.position + vel * delta
	if (next.x / BOUNDS.x) ** 2 + (next.y / BOUNDS.y) ** 2 < 1.0:
		player.position = next
	player.state = "walk" if dir.length() > 0.1 else "idle"
	player.move_speed = 1.0 if run else 0.6
	if absf(dir.x) > 0.1:
		player.scale.x = PLAYER_SCALE * signf(dir.x)


# ------------------------------------------------ capture interface -------

func set_lantern_dimmed(v: bool) -> void:
	lantern_dimmed = v


func set_autopilot(v: bool) -> void:
	autopilot = v


func get_focus_rect() -> Rect2:
	var p := player.get_global_transform_with_canvas().origin
	var r := Rect2(p - Vector2(180, 220), Vector2(640, 320))
	return r.intersection(Rect2(Vector2.ZERO, get_viewport_rect().size))
