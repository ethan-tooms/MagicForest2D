extends Node2D
## Bucket 1 performance spike.
## Builds a representative night-forest scene (parallax, 2D lights, shadows,
## particles, fog) from code and measures frame rate.
##
## Interactive:  run the project, move with A/D or arrows, Shift to run,
##               Space to jump, F3 toggles the debug overlay.
## Benchmark:    godot --path game -- --benchmark --tier=baseline
##               (tiers: baseline, stress). Writes results to game/benchmarks/.

const WORLD_WIDTH := 3840
const GROUND_Y := 320

const TIERS := {
	"baseline": {"lights": 20, "shadow_lights": 4, "fireflies": 400, "spores": 200, "fog_layers": 2},
	"stress": {"lights": 40, "shadow_lights": 8, "fireflies": 1000, "spores": 500, "fog_layers": 3},
}

var tier_name := "baseline"
var tier: Dictionary
var benchmark := false
var mushroom_lights: Array[PointLight2D] = []
var light_phase: Array[float] = []
var shadow_light_count := 0

var player  # spike_player.gd instance (untyped so its custom members resolve)
var camera: Camera2D
var overlay: Label
var recorder: Node


func _ready() -> void:
	_parse_args()
	tier = TIERS[tier_name]
	_build_world()
	_build_overlay()
	if benchmark:
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)
		player.autopilot = true
		recorder = preload("res://scripts/tests/benchmark_recorder.gd").new()
		recorder.tier_name = tier_name
		recorder.tier = tier
		recorder.shadow_light_count = shadow_light_count
		add_child(recorder)


func _parse_args() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg == "--benchmark":
			benchmark = true
		elif arg.begins_with("--tier="):
			var t := arg.get_slice("=", 1)
			if TIERS.has(t):
				tier_name = t


# ---------------------------------------------------------------- world ----

func _build_world() -> void:
	var cm := CanvasModulate.new()
	cm.color = Color("1c2448")
	add_child(cm)

	_add_parallax(PlaceholderArt.sky(640, 360), 0.0, -1, 640)
	_add_parallax(PlaceholderArt.tree_layer(1280, 360, Color("1b2a4a"), 14, 11, Vector2i(6, 10), Vector2i(18, 30)), 0.2, -1, 1280)
	_add_parallax(PlaceholderArt.tree_layer(1280, 360, Color("162238"), 10, 23, Vector2i(10, 16), Vector2i(22, 36)), 0.45, -1, 1280)
	_add_parallax(PlaceholderArt.tree_layer(1280, 360, Color("101a2a"), 8, 37, Vector2i(14, 22), Vector2i(26, 40)), 0.7, -1, 1280)
	for i in tier.fog_layers:
		_add_fog(0.5 + i * 0.25, i)

	# Ground with collision.
	var ground := StaticBody2D.new()
	var shape := CollisionShape2D.new()
	var rect := RectangleShape2D.new()
	rect.size = Vector2(WORLD_WIDTH + 400, 40)
	shape.shape = rect
	shape.position = Vector2(WORLD_WIDTH / 2.0, GROUND_Y + 20)
	ground.add_child(shape)
	var gs := Sprite2D.new()
	gs.texture = PlaceholderArt.ground(WORLD_WIDTH + 640, 200)
	gs.centered = false
	gs.position = Vector2(-320, GROUND_Y)
	ground.add_child(gs)
	add_child(ground)

	_add_trunks()
	_add_mushrooms()
	_add_player()
	_add_particles()
	_add_foreground()


func _add_parallax(tex: Texture2D, scroll: float, z: int, repeat_w: int) -> void:
	var p := Parallax2D.new()
	p.scroll_scale = Vector2(scroll, 1.0)
	p.repeat_size = Vector2(repeat_w, 0)
	p.repeat_times = 3
	p.z_index = z
	var s := Sprite2D.new()
	s.texture = tex
	s.centered = false
	p.add_child(s)
	add_child(p)


func _add_fog(scroll: float, index: int) -> void:
	var p := Parallax2D.new()
	p.scroll_scale = Vector2(scroll, 1.0)
	p.repeat_size = Vector2(1280, 0)
	p.repeat_times = 3
	var r := ColorRect.new()
	r.size = Vector2(1280, 140)
	r.position = Vector2(0, 200 - index * 30)
	var noise := FastNoiseLite.new()
	noise.seed = 100 + index
	noise.frequency = 0.02
	var nt := NoiseTexture2D.new()
	nt.width = 256
	nt.height = 128
	nt.seamless = true
	nt.noise = noise
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/fog_layer.gdshader")
	mat.set_shader_parameter("noise_tex", nt)
	mat.set_shader_parameter("density", 0.16 + index * 0.05)
	mat.set_shader_parameter("drift", Vector2(0.01 + index * 0.006, 0.002))
	r.material = mat
	p.add_child(r)
	add_child(p)


func _add_trunks() -> void:
	# Playfield trunks with light occluders so shadow-casting lights have something to hit.
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	for i in 16:
		var h := rng.randi_range(180, 260)
		var t := Sprite2D.new()
		t.texture = PlaceholderArt.trunk(h)
		t.centered = false
		t.position = Vector2(120 + i * 240 + rng.randi_range(-40, 40), GROUND_Y - h)
		var occ := LightOccluder2D.new()
		var poly := OccluderPolygon2D.new()
		poly.polygon = PackedVector2Array([Vector2(8, 0), Vector2(20, 0), Vector2(20, h), Vector2(8, h)])
		occ.occluder = poly
		t.add_child(occ)
		add_child(t)


func _add_mushrooms() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 9
	var tex := PlaceholderArt.mushroom()
	var ltex := PlaceholderArt.light_texture()
	var n: int = tier.lights
	for i in n:
		var m := Sprite2D.new()
		m.texture = tex
		m.position = Vector2(60 + (WORLD_WIDTH - 120) * float(i) / n + rng.randi_range(-30, 30), GROUND_Y - 16)
		add_child(m)
		var l := PointLight2D.new()
		l.texture = ltex
		l.color = Color("6ef2e1") if i % 3 else Color("ffc65a")
		l.energy = 1.2
		l.texture_scale = rng.randf_range(1.4, 2.2)
		l.position = Vector2(0, -6)
		# Spread the shadow-casting lights evenly across the level (the lantern is one of them).
		var budget: int = tier.shadow_lights - 1
		if budget > 0 and i % maxi(1, n / budget) == 0 and shadow_light_count < budget:
			l.shadow_enabled = true
			l.shadow_filter = Light2D.SHADOW_FILTER_NONE
			shadow_light_count += 1
		m.add_child(l)
		mushroom_lights.append(l)
		light_phase.append(rng.randf() * TAU)


func _add_player() -> void:
	player = CharacterBody2D.new()
	player.set_script(preload("res://scripts/tests/spike_player.gd"))
	player.world_width = WORLD_WIDTH
	player.position = Vector2(80, GROUND_Y - 30)
	var col := CollisionShape2D.new()
	var cap := CapsuleShape2D.new()
	cap.radius = 6
	cap.height = 38
	col.shape = cap
	player.add_child(col)
	var s := Sprite2D.new()
	s.name = "Sprite"
	s.texture = PlaceholderArt.player()
	s.position = Vector2(0, -1)
	player.add_child(s)

	var lantern := PointLight2D.new()
	lantern.texture = PlaceholderArt.light_texture(256)
	lantern.color = Color("ffd9a0")
	lantern.energy = 1.4
	lantern.texture_scale = 1.6
	lantern.position = Vector2(12, -4)
	lantern.shadow_enabled = true
	lantern.shadow_filter = Light2D.SHADOW_FILTER_NONE
	shadow_light_count += 1
	player.add_child(lantern)

	camera = Camera2D.new()
	camera.position_smoothing_enabled = true
	camera.position_smoothing_speed = 6.0
	camera.offset = Vector2(0, -60)
	player.add_child(camera)
	add_child(player)
	player.wrapped.connect(camera.reset_smoothing)


func _add_particles() -> void:
	_add_emitter(tier.fireflies, Color("e8ff9a"), Vector2(360, 140), Vector2(0, -150), 7.0, 8.0)
	_add_emitter(tier.spores, Color("6ef2e1"), Vector2(360, 60), Vector2(0, -40), 5.0, 4.0)


func _add_emitter(amount: int, color: Color, extents: Vector2, offset: Vector2, life: float, vel: float) -> void:
	var p := GPUParticles2D.new()
	p.amount = amount
	p.lifetime = life
	p.preprocess = life
	p.local_coords = false
	p.texture = PlaceholderArt.dot(1)
	p.position = offset
	var cim := CanvasItemMaterial.new()
	cim.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	p.material = cim
	var m := ParticleProcessMaterial.new()
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	m.emission_box_extents = Vector3(extents.x, extents.y, 0)
	m.direction = Vector3(0, -1, 0)
	m.spread = 180.0
	m.gravity = Vector3.ZERO
	m.initial_velocity_min = vel * 0.4
	m.initial_velocity_max = vel
	var ramp := Gradient.new()
	ramp.set_color(0, Color(color, 0.0))
	ramp.add_point(0.2, color)
	ramp.add_point(0.8, Color(color, 0.7))
	ramp.set_color(ramp.get_point_count() - 1, Color(color, 0.0))
	var rt := GradientTexture1D.new()
	rt.gradient = ramp
	m.color_ramp = rt
	p.process_material = m
	p.visibility_rect = Rect2(-400, -300, 800, 600)
	player.add_child(p)


func _add_foreground() -> void:
	var p := Parallax2D.new()
	p.scroll_scale = Vector2(1.3, 1.0)
	p.repeat_size = Vector2(1280, 0)
	p.repeat_times = 3
	p.z_index = 10
	var s := Sprite2D.new()
	s.texture = PlaceholderArt.tree_layer(1280, 360, Color("05080f"), 4, 51, Vector2i(18, 26), Vector2i(10, 14))
	s.centered = false
	s.position = Vector2(0, 150)
	p.add_child(s)
	add_child(p)


# -------------------------------------------------------------- overlay ----

func _build_overlay() -> void:
	var layer := CanvasLayer.new()
	layer.layer = 100
	overlay = Label.new()
	overlay.position = Vector2(4, 2)
	overlay.add_theme_font_size_override("font_size", 8)
	overlay.add_theme_color_override("font_color", Color.WHITE)
	overlay.add_theme_color_override("font_shadow_color", Color.BLACK)
	layer.add_child(overlay)
	add_child(layer)


func _process(_delta: float) -> void:
	var t := Time.get_ticks_msec() / 1000.0
	for i in mushroom_lights.size():
		mushroom_lights[i].energy = 1.1 + 0.25 * sin(t * 1.3 + light_phase[i])

	if Input.is_action_just_pressed("toggle_debug"):
		overlay.visible = not overlay.visible
	if overlay.visible:
		overlay.text = "FPS %d | %s | tier %s\nlights %d (shadow %d) | particles %d | fog %d\ndraw calls %d | objects %d" % [
			Engine.get_frames_per_second(),
			RenderingServer.get_current_rendering_method(),
			tier_name,
			mushroom_lights.size() + 1, shadow_light_count,
			tier.fireflies + tier.spores, tier.fog_layers,
			Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
			Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME),
		]
