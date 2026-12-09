class_name FsEnv
extends Node
## FS-6: the clearing's environment motion, from one clock (frozen when motion is off or --no-motion).
##   shader globals: fs_env (clock, sway, pulse) and fs_mist_move (mist drift + density)
##   fireflies wander (looping Lissajous paths) and blink; spores rise from their glowcap cluster, drift and fade, and
##   stop when the cluster is empty; the moon shafts shimmer, with a few cool dust motes drifting in them
##   the lantern: flicker (light power and position, glass glow) and the bright / dim toggle (L / gamepad Y)

var clearing: Node2D
var tuning: EnvTuning
var clock := 0.0
var lantern_dim := false
var lantern_level := 1.0                     # 1 bright .. 0 dim (eased)
var flicker := 0.0                           # this frame's lantern flicker, -1..1
var player_mat: ShaderMaterial               # the forager's sheets (her lantern glass glows from them)
var player_glow_mat: ShaderMaterial
var _glass_base := 0.9
var _glow_base := 1.0
var _flies: Array = []                       # [Sprite2D, home, rx, ry, fx, fy, phase, blink period, blink phase, colour]
var _spores: Array = []                      # [Sprite2D, home, cluster index or -1, speed, rise, phase, colour]
var _motes: Array = []
var _shafts: Sprite2D
var _shaft_a := 1.0


func setup(c: Node2D, t: EnvTuning) -> void:
	clearing = c
	tuning = t
	process_priority = -8                    # before the player's animation, gathering, occlusion and the lights
	if "--no-motion" in OS.get_cmdline_user_args():
		tuning.motion = false
	var sparks := c.get_node("Sparkles")
	var caps: Array = []
	for s: Dictionary in c.data["sprites"]:
		if s.has("pick"):
			caps.append(Vector2(s["pos"][0], s["pos"][1]))
	var rnd := RandomNumberGenerator.new()
	rnd.seed = 4242
	for d in sparks.get_children():
		var sp := d as Sprite2D
		var home := sp.position
		var col := sp.modulate
		if sp.texture == c._tex("fx/spark_firefly.png"):
			_flies.append([sp, home, rnd.randf_range(12, 30), rnd.randf_range(8, 20), rnd.randf_range(0.08, 0.2),
				rnd.randf_range(0.06, 0.17), rnd.randf() * TAU, rnd.randf_range(3.5, 7.5), rnd.randf(), col])
		else:
			var ci := -1
			var best := 130.0
			for i in caps.size():
				var dd := home.distance_to(caps[i])
				if dd < best:
					best = dd
					ci = i
			_spores.append([sp, home, ci, rnd.randf_range(6, 12), rnd.randf_range(28, 55), rnd.randf(), col])
	_shafts = c.get_node_or_null("MoonShafts")
	if _shafts:
		_add_motes(rnd)


func _add_motes(rnd: RandomNumberGenerator) -> void:
	## cool dust motes inside the moon shafts: placed where the shaft texture is brightest
	var img := _shafts.texture.get_image()
	if img == null:
		return
	if img.is_compressed():
		img.decompress()
	var k := _shafts.scale.x
	var pts: Array = []
	for i in 4000:
		var x := rnd.randi_range(0, img.get_width() - 1)
		var y := rnd.randi_range(0, img.get_height() - 1)
		var c := img.get_pixel(x, y)
		if c.r + c.g + c.b > 0.35:
			pts.append(_shafts.position + Vector2(x, y) * k)
		if pts.size() >= 20:
			break
	var holder := Node2D.new()
	holder.name = "ShaftMotes"
	holder.z_index = 13
	clearing.add_child(holder)
	for p: Vector2 in pts:
		var m := Sprite2D.new()
		m.texture = clearing._tex("fx/spark_spore.png")
		m.material = _shafts.material
		m.scale = Vector2(0.45, 0.45)
		m.position = p
		m.modulate = Color(0.55, 0.62, 0.85, 0.0)
		holder.add_child(m)
		_motes.append([m, p, rnd.randf() * TAU, rnd.randf_range(0.05, 0.12)])


static func hash2(p: Vector2) -> float:
	var v := sin(p.dot(Vector2(12.9898, 78.233))) * 43758.5453
	return v - floorf(v)


static func sway_value(root: Vector2, speed: float, t: float) -> float:
	## CPU copy of fs_sway() in fs_light.gdshaderinc (probes: amplitude and phase checks)
	var h := hash2(root)
	var own := sin(t * speed * (0.8 + 0.4 * h) + h * TAU)
	var wind := 0.6 * sin(t * 0.71 + root.x * 0.004) + 0.4 * sin(t * 0.37 + root.x * 0.0023 + 1.3)
	var g := 0.5 + 0.5 * sin(t * 0.53 - root.x * 0.0035 + 0.7 * sin(t * 0.21))
	return (own * 0.6 + wind * 0.4) * (0.75 + 0.9 * g * g * g)


func set_player_materials(world: ShaderMaterial, glow: ShaderMaterial) -> void:
	player_mat = world
	player_glow_mat = glow
	_glass_base = float(world.get_shader_parameter("emission_k"))
	_glow_base = float(glow.get_shader_parameter("glow_k"))


func toggle_lantern() -> void:
	lantern_dim = not lantern_dim


func _process(delta: float) -> void:
	var on := tuning.motion
	if on:
		clock += delta
	var t := clock
	RenderingServer.global_shader_parameter_set("fs_env", Vector4(t, tuning.sway if on else 0.0,
		tuning.pulse if on else 0.0, 0.0))
	var md := tuning.mist_drift if on else 0.0
	RenderingServer.global_shader_parameter_set("fs_mist_move", Vector4(
		md * (24.0 * sin(TAU * t / 43.0) + 8.0 * sin(TAU * t / 17.0 + 1.1)),
		md * (9.0 * sin(TAU * t / 37.0 + 0.6)), 1.0 + md * 0.1 * sin(TAU * t / 29.0 + 2.0), 0.0))
	# lantern: dim easing and flicker
	var target := 0.0 if lantern_dim else 1.0
	lantern_level = move_toward(lantern_level, target, delta / maxf(0.01, tuning.lantern_dim_time))
	var e := smoothstep(0.0, 1.0, lantern_level)
	flicker = (0.5 * sin(t * 9.7) + 0.3 * sin(t * 17.3 + 1.7) + 0.2 * sin(t * 31.1 + 0.4)) * (tuning.flicker if on else 0.0)
	var glass := lerpf(0.35, 1.0, e) * (1.0 + 0.04 * flicker)
	if player_mat:
		player_mat.set_shader_parameter("emission_k", _glass_base * glass)
		player_glow_mat.set_shader_parameter("glow_k", _glow_base * glass)
	clearing.lighting.set_lantern(lerpf(tuning.lantern_dim_power, 1.0, e), lerpf(tuning.lantern_dim_radius, 1.0, e),
		e, 0.04 * flicker, Vector2(0.5 * sin(t * 11.0), 0.5 * sin(t * 13.7)) * (tuning.flicker if on else 0.0))
	clearing.lighting.set_clock(t, tuning.pulse if on else 0.0)
	_tick_sparkles(t, on)


func _tick_sparkles(t: float, on: bool) -> void:
	var fk := tuning.fireflies if on else 0.0
	for f in _flies:
		var sp: Sprite2D = f[0]
		if not on:
			sp.position = f[1]
			sp.modulate = f[9]
			continue
		var tt := t * fk
		sp.position = f[1] + Vector2(f[2] * sin(TAU * f[4] * tt + f[6]), f[3] * sin(TAU * f[5] * tt + f[6] * 1.7))
		# blink: lit most of the period, a soft fade out and back in
		var u := fposmod(t / float(f[7]) + float(f[8]), 1.0)
		var a := 1.0 - smoothstep(0.62, 0.72, u) + smoothstep(0.88, 0.98, u)
		var c: Color = f[9]
		sp.modulate = Color(c.r, c.g, c.b, clampf(a, 0.0, 1.0))
	var g: FsGathering = clearing.gathering
	for s in _spores:
		var sp: Sprite2D = s[0]
		if not on:
			sp.position = s[1]
			sp.modulate = s[6]
			continue
		var cyc := float(s[4]) / float(s[3])                   # seconds per rise
		var u := fposmod(t / cyc + float(s[5]), 1.0)
		var empty: bool = g != null and int(s[2]) >= 0 and g.remaining(int(s[2])) == 0
		if empty and u < 0.05:
			s.append(true)                                     # once a rise ends over an empty cluster, it's gone
		var gone: bool = s.size() > 7
		sp.position = s[1] + Vector2(6.0 * sin(t * 0.7 + float(s[5]) * 9.0), -float(s[4]) * (u - 0.5))
		var a := smoothstep(0.0, 0.2, u) * (1.0 - smoothstep(0.7, 1.0, u))
		var c: Color = s[6]
		sp.modulate = Color(c.r, c.g, c.b, 0.0 if gone else a)
	var mk := tuning.mist_drift if on else 0.0
	if _shafts:
		_shafts.modulate.a = 1.0 + 0.15 * mk * (0.6 * sin(t * 0.41) + 0.4 * sin(t * 0.83 + 1.9))
	for m in _motes:
		var sp: Sprite2D = m[0]
		sp.visible = on
		if on:
			sp.position = m[1] + Vector2(10.0 * sin(t * m[3] * 2.0 + m[2]), 14.0 * sin(t * m[3] + m[2] * 1.3))
			sp.modulate.a = 0.5 * (0.5 + 0.5 * sin(t * 0.6 + m[2]))
