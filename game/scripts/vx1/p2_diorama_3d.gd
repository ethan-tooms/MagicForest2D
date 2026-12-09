extends Node3D
## VX-1 / P2 — "Painterly Diorama" stylised 3D prototype.
## Blender-built low-poly models, painterly toon shader + ink hull outlines,
## orthographic 2:1 dimetric camera (30° down, 45° yaw), moonlight + lantern.
## The prop layout mirrors P1 so screenshots compare like for like.
## Controls: WASD/arrows move, Shift run, L dims the lantern, F3 stats, Esc menu.

const ART := "res://assets/vx1/p2/"
const ORTHO_SIZE := 11.5          # => player ~130 px tall at 1080p
const PPU := 1080.0 / ORTHO_SIZE  # screen pixels per world metre
const WALK_SPEED := 1.8
const RUN_SPEED := 3.0
const RADIUS := 10.0

## Colour per Blender material role (kept in sync with tools/blender/p2_build_models.py).
const ROLE_COLORS := {
	"bark": Color(0.23, 0.19, 0.29), "leaf": Color(0.11, 0.18, 0.27), "fern": Color(0.16, 0.31, 0.27),
	"moss": Color(0.31, 0.48, 0.23), "ground": Color(0.13, 0.25, 0.24), "stone": Color(0.29, 0.31, 0.39),
	"cap": Color(0.18, 0.2, 0.48), "stem": Color(0.85, 0.8, 0.71), "glow_gill": Color(1.0, 0.78, 0.35),
	"glow_spot": Color(0.49, 0.96, 0.9), "hide": Color(0.48, 0.34, 0.38), "snout": Color(0.55, 0.4, 0.38),
	"root": Color(0.81, 0.65, 0.5), "eye": Color(0.96, 0.93, 0.85), "ink": Color(0.08, 0.06, 0.12),
	"hood": Color(0.42, 0.3, 0.6), "skin": Color(0.95, 0.83, 0.7), "scarf": Color(0.85, 0.41, 0.17),
	"apron": Color(0.94, 0.88, 0.75), "cloak": Color(0.25, 0.31, 0.48), "boot": Color(0.23, 0.14, 0.09),
	"basket": Color(0.69, 0.48, 0.23), "pole": Color(0.42, 0.29, 0.18), "brass": Color(0.88, 0.66, 0.28),
	"glow_lamp": Color(1.0, 0.89, 0.63), "berry": Color(0.84, 0.78, 0.91),
}

var camera: Camera3D
var player: Node3D
var snoutroot: Node3D
var lantern_light: OmniLight3D
var overlay: Label
var autopilot := false
var lantern_dimmed := false
var _brush: NoiseTexture2D
var _mats := {}
var _t := 0.0
var _wp := 0
var _waypoints: Array[Vector3] = []
var _parts := {}         # rig name -> {part name -> Node3D}
var _rest := {}          # Node3D -> rest transform
var _walk_phase := 0.0
var _moving := false
var _alert := 0.0
var _snout_timer := 0.0
var _lantern_ang := 0.0
var _lantern_vel := 0.0
var _sway: Array[Node3D] = []
var _glows: Array[OmniLight3D] = []


func _ready() -> void:
	_brush = NoiseTexture2D.new()
	var n := FastNoiseLite.new()
	n.frequency = 0.015
	n.fractal_octaves = 4
	_brush.noise = n
	_brush.seamless = true
	_brush.generate_mipmaps = true

	_setup_environment()
	_setup_camera()

	_spawn("ground", Vector2.ZERO, 1.0, 0.0, false)
	# Same layout as P1 (P1 screen-space positions converted to ground metres).
	_spawn("tree_b", Vector2(-180, -430), 0.95)
	_spawn("tree_a", Vector2(430, -320), 1.0)
	_spawn("tree_c", Vector2(-700, -170), 1.0)
	_spawn("tree_b", Vector2(880, 90), 1.05)
	_spawn("tree_a", Vector2(-960, 330), 1.15)
	var ferns := [[-520, -40], [-300, -300], [80, -360], [560, -120], [720, 300], [-640, 260],
			[-80, 360], [340, 340], [-860, 40], [900, -220], [200, -260]]
	for f in ferns:
		_spawn("fern_a", Vector2(f[0], f[1]), randf_range(0.9, 1.2))
	var rng := RandomNumberGenerator.new()
	rng.seed = 77
	for i in 34:
		var a := TAU * i / 34.0
		var r := rng.randf_range(0.93, 1.12)
		_spawn("bush_a" if i % 4 != 2 else "fern_a", Vector2(cos(a) * 980 * 1.12 * r, sin(a) * 470 * 1.15 * r),
				rng.randf_range(0.9, 1.3))
	for pos in [Vector2(170, 150), Vector2(-420, 70), Vector2(610, -70)]:
		var g := _spawn("glowcap", pos, 0.9)
		_add_glow(g, Vector3(0, 0.8, 0), Color("7df5e6"), 1.2, 2.6)
		_add_glow(g, Vector3(0, 0.45, 0), Color("ffb84a"), 0.8, 1.4)

	snoutroot = _spawn("snoutroot", Vector2(330, 190), 1.0, deg_to_rad(-60), false)
	_index_rig("snoutroot", snoutroot)
	player = _spawn("player", Vector2(-160, 120), 1.0, deg_to_rad(45), false)  # face the camera
	_index_rig("player", player)
	_add_blob_shadow(player, 0.45)
	_add_blob_shadow(snoutroot, 0.6)

	lantern_light = OmniLight3D.new()
	lantern_light.light_color = Color("ffcf86")
	lantern_light.omni_range = 7.0
	lantern_light.omni_attenuation = 1.2
	add_child(lantern_light)

	for p in [Vector2(-160, 120), Vector2(260, 40), Vector2(120, -180), Vector2(-320, -60)]:
		_waypoints.append(_to_world(p))

	_add_overlay()
	if has_meta("demo"):
		autopilot = true


# ------------------------------------------------------------ setup -------

func _setup_environment() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.03, 0.04, 0.08)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.22, 0.25, 0.48)
	env.ambient_light_energy = 0.28
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.fog_enabled = true
	env.fog_light_color = Color(0.32, 0.42, 0.58)
	env.fog_density = 0.01
	env.fog_sky_affect = 0.0  # keep the void around the clearing dark (Bastion-style framing)
	env.fog_height = 0.6
	env.fog_height_density = 0.35
	env.glow_enabled = true
	env.glow_intensity = 0.6
	env.glow_bloom = 0.05
	env.glow_hdr_threshold = 1.1
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)

	var moon := DirectionalLight3D.new()
	moon.light_color = Color("9fc4e8")
	moon.light_energy = 0.3
	moon.rotation_degrees = Vector3(-50, 120, 0)
	moon.shadow_enabled = true
	moon.directional_shadow_max_distance = 40.0
	add_child(moon)


func _setup_camera() -> void:
	camera = Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = ORTHO_SIZE
	camera.near = 0.1
	camera.far = 200.0
	camera.rotation_degrees = Vector3(-30, 45, 0)
	add_child(camera)


## P1 used screen pixels (2:1 squashed ground). Convert to ground metres for this camera.
func _to_world(p: Vector2) -> Vector3:
	var right := Vector3(cos(deg_to_rad(45)), 0, -sin(deg_to_rad(45)))
	var toward_cam := Vector3(sin(deg_to_rad(45)), 0, cos(deg_to_rad(45)))
	return right * (p.x / PPU) + toward_cam * (p.y * 2.0 / PPU)


func _material(role: String) -> ShaderMaterial:
	if _mats.has(role):
		return _mats[role]
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/vx1_toon.gdshader")
	var c: Color = ROLE_COLORS.get(role, Color(0.5, 0.5, 0.5))
	m.set_shader_parameter("albedo", c)
	m.set_shader_parameter("brush_noise", _brush)
	if role == "ground":
		m.set_shader_parameter("use_vertex_color", true)
		m.set_shader_parameter("brush_strength", 0.12)
	if role.begins_with("glow"):
		m.set_shader_parameter("emission_color", c)
		m.set_shader_parameter("emission_energy", 4.0)
	if role not in ["ground", "eye", "ink"] and not role.begins_with("glow"):
		var o := ShaderMaterial.new()
		o.shader = preload("res://shaders/vx1_outline.gdshader")
		o.set_shader_parameter("width", 0.03 if role in ["leaf", "bark"] else 0.018)
		m.next_pass = o
	_mats[role] = m
	return m


func _apply_materials(node: Node) -> void:
	if node is MeshInstance3D:
		var mi: MeshInstance3D = node
		for i in mi.mesh.get_surface_count():
			var src := mi.mesh.surface_get_material(i)
			var role := src.resource_name if src else "ground"
			mi.set_surface_override_material(i, _material(role))
	for c in node.get_children():
		_apply_materials(c)


func _spawn(art: String, p1_pos: Vector2, scl: float, yaw := -1.0, sway := true) -> Node3D:
	var inst: Node3D = load(ART + art + ".glb").instantiate()
	inst.position = _to_world(p1_pos)
	inst.scale = Vector3.ONE * scl
	inst.rotation.y = randf() * TAU if yaw < 0.0 else yaw
	add_child(inst)
	_apply_materials(inst)
	if sway and (art.begins_with("fern") or art.begins_with("tree") or art.begins_with("bush")):
		inst.set_meta("phase", randf() * TAU)
		inst.set_meta("amp", 0.05 if art.begins_with("fern") else 0.012)
		_sway.append(inst)
	return inst


func _add_glow(parent: Node3D, offset: Vector3, col: Color, energy: float, rng: float) -> void:
	var l := OmniLight3D.new()
	l.light_color = col
	l.light_energy = energy
	l.omni_range = rng
	l.position = offset
	l.set_meta("base", energy)
	l.set_meta("phase", randf() * TAU)
	parent.add_child(l)
	_glows.append(l)


func _add_blob_shadow(parent: Node3D, radius: float) -> void:
	var g := Gradient.new()
	g.set_color(0, Color(0, 0, 0.05, 0.55))
	g.set_color(1, Color(0, 0, 0.05, 0.0))
	var t := GradientTexture2D.new()
	t.gradient = g
	t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5)
	t.fill_to = Vector2(0.5, 0.0)
	# A flat transparent quad (decals are unavailable in the Compatibility renderer).
	var q := QuadMesh.new()
	q.size = Vector2(radius * 2.4, radius * 2.4)
	q.orientation = PlaneMesh.FACE_Y
	var m := StandardMaterial3D.new()
	m.albedo_texture = t
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	var mi := MeshInstance3D.new()
	mi.mesh = q
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.position = Vector3(0, 0.03, 0)
	parent.add_child(mi)


func _index_rig(rig: String, root: Node) -> void:
	var map := {}
	var stack: Array[Node] = [root]
	while not stack.is_empty():
		var n: Node = stack.pop_back()
		if n is Node3D:
			map[n.name] = n
			_rest[n] = (n as Node3D).transform
		stack.append_array(n.get_children())
	_parts[rig] = map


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
	_animate_player(delta)
	_animate_snoutroot(delta)

	var lamp: Node3D = _parts.player.get("lantern")
	if lamp:
		lantern_light.global_position = lamp.global_position + Vector3(0, -0.15, 0)
	var flicker := 1.0 + sin(_t * 9.0) * 0.03 + sin(_t * 23.0) * 0.02
	lantern_light.light_energy = (0.45 if lantern_dimmed else 2.2) * flicker
	lantern_light.omni_range = 4.0 if lantern_dimmed else 7.0

	for l in _glows:
		l.light_energy = l.get_meta("base") * (0.85 + 0.15 * sin(_t * 1.6 + l.get_meta("phase")))
	for s in _sway:
		s.rotation.x = sin(_t * 1.1 + s.get_meta("phase")) * s.get_meta("amp")

	camera.global_position = player.global_position + camera.global_basis.z * 30.0 + Vector3(0, 0.6, 0)

	if Input.is_action_just_pressed("toggle_lantern"):
		set_lantern_dimmed(not lantern_dimmed)
	if Input.is_action_just_pressed("toggle_debug"):
		overlay.visible = not overlay.visible
	if overlay.visible:
		overlay.text = "P2 Painterly Diorama 3D | FPS %d | %s | draw calls %d" % [
			Engine.get_frames_per_second(), RenderingServer.get_current_rendering_method(),
			Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)]


func _move_player(delta: float) -> void:
	var dir := Vector3.ZERO
	if autopilot:
		var to: Vector3 = _waypoints[_wp] - player.position
		to.y = 0
		if to.length() < 0.2:
			_wp = (_wp + 1) % _waypoints.size()
		else:
			dir = to.normalized()
	else:
		var v := Input.get_vector("move_left", "move_right", "move_up", "move_down")
		var right := camera.global_basis.x
		right.y = 0
		var fwd := -camera.global_basis.z
		fwd.y = 0
		dir = (right.normalized() * v.x - fwd.normalized() * v.y)
		if dir.length() > 1.0:
			dir = dir.normalized()
	var speed := RUN_SPEED if Input.is_action_pressed("run") else WALK_SPEED
	var next := player.position + dir * speed * delta
	if Vector2(next.x, next.z).length() < RADIUS:
		player.position = next
	_moving = dir.length() > 0.1
	if _moving:
		# Model faces +Z (Blender -Y); turn smoothly toward travel direction.
		var target_yaw := atan2(dir.x, dir.z)
		player.rotation.y = lerp_angle(player.rotation.y, target_yaw, minf(1.0, delta * 10.0))


func _pose(rig: String, part: String, rot: Vector3, offset := Vector3.ZERO) -> void:
	var n: Node3D = _parts[rig].get(part)
	if n == null:
		return
	var r: Transform3D = _rest[n]
	n.transform = Transform3D(r.basis * Basis.from_euler(rot), r.origin + offset)


func _animate_player(delta: float) -> void:
	var amt := 1.0 if _moving else 0.0
	_walk_phase += delta * 9.0 * amt
	var s := sin(_walk_phase)
	var breathe := sin(_t * 2.2)
	var bob := absf(s) * 0.05 * amt + breathe * 0.008 * (1.0 - amt)
	_pose("player", "leg_l", Vector3(s * 0.6 * amt, 0, 0))
	_pose("player", "leg_r", Vector3(-s * 0.6 * amt, 0, 0))
	_pose("player", "body", Vector3(-0.08 * amt, 0, 0), Vector3(0, bob, 0))
	_pose("player", "head", Vector3(sin(_walk_phase - 0.6) * 0.04 * amt, sin(_t * 1.3) * 0.05, 0))
	_pose("player", "arm_l", Vector3(-s * 0.5 * amt, 0, 0))
	_pose("player", "basket", Vector3(sin(_walk_phase - 0.9) * 0.08 * amt, 0, 0))
	# Lantern: damped pendulum, kicked by walking.
	_lantern_vel += (-_lantern_ang * 30.0 - _lantern_vel * 3.5 + (cos(_walk_phase) * 2.5 * amt)) * delta
	_lantern_ang += _lantern_vel * delta
	_pose("player", "lantern", Vector3(_lantern_ang * 0.5, 0, _lantern_ang * 0.2 + sin(_t * 1.7) * 0.03))


func _animate_snoutroot(delta: float) -> void:
	_snout_timer += delta
	var near := player.global_position.distance_to(snoutroot.global_position) < 2.8
	var alert := near or (_snout_timer > 4.0 and fmod(_snout_timer, 6.0) < 1.8)
	_alert = move_toward(_alert, 1.0 if alert else 0.0, delta * (6.0 if alert else 2.0))
	var a := _alert
	var sniff := sin(_t * 22.0) * 0.08 * maxf(0.0, sin(_t * 1.4)) * (1.0 - a)
	_pose("snoutroot", "body", Vector3(0, 0, 0), Vector3(0, sin(_t * 2.6) * 0.01 * (1.0 - a) + a * 0.06, 0))
	_pose("snoutroot", "head", Vector3(a * 0.25, 0, 0), Vector3(0, a * 0.1, 0))
	_pose("snoutroot", "snout", Vector3(sniff + a * 0.4, 0, sniff * 0.5))
	_pose("snoutroot", "ear_l", Vector3(-a * 0.6, 0, -a * 0.4))
	_pose("snoutroot", "ear_r", Vector3(-a * 0.6, 0, a * 0.4))
	var eyes: Node3D = _parts.snoutroot.get("eyes")
	if eyes:
		eyes.scale = Vector3.ONE * (1.0 + a * 0.45)
	_pose("snoutroot", "tail", Vector3(0, sin(_t * (3.0 + a * 14.0)) * (0.2 + a * 0.3), 0))


# ------------------------------------------------ capture interface -------

func set_lantern_dimmed(v: bool) -> void:
	lantern_dimmed = v


func set_autopilot(v: bool) -> void:
	autopilot = v


func get_focus_rect() -> Rect2:
	var p := camera.unproject_position(player.global_position)
	var r := Rect2(p - Vector2(180, 220), Vector2(640, 320))
	return r.intersection(Rect2(Vector2.ZERO, get_viewport().get_visible_rect().size))
