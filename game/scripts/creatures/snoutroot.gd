class_name Snoutroot
extends CharacterBody2D
## FS-7: the snoutroot (D-040). Origin = foot = sort point (it lives in the y-sorted World).
## wander -> sniff -> notice (distance; light-shy: a bright lantern is noticed from further) -> alert (freeze, tendrils up)
##   -> calm (you backed off) or flee (you pressed on / came too close) -> burrow -> hidden -> emerge at a burrow -> wander
## Sheets: anim/snoutroot/<kind>_<view> (export_snoutroot.py); W/SW/NW painted, E/SE/NE mirrored (6 directions).

signal state_changed(old: String, new: String)

const STATES := ["idle", "walk", "alert_in", "alert", "calm", "flee", "burrow", "hidden", "emerge"]

var clearing: Node2D
var tuning: SnoutrootTuning
var state := "idle"
var home := Vector2.ZERO
var burrows: Array[Vector2] = []
var view := "W"
var mirror := false
var shadow: Sprite2D
var notice_now := 0.0                       # this frame's notice distance (probes, F9)
var dist_now := 0.0                         # ground distance to the forager
var history: Array = []                     # [t, state] (probes)

var _meta: Dictionary
var _sprites := {}                          # "kind_view" -> Sprite2D
var _holder: Node2D
var _kind := "idle"
var _frame := 0.0
var _phase := 0.0                           # distance-driven cycles
var _t := 0.0
var _state_t := 0.0
var _clock := 0.0
var _target := Vector2.ZERO
var _sniffs := 0
var _alert_hold := 0.0
var _alert_ref := 0.0
var _clear_t := 0.0
var _hide_need := 0.0
var _flee_to := Vector2.ZERO
var _flee_spot := false
var _stuck_t := 0.0
var _rng := RandomNumberGenerator.new()
var _tracks: Array = []                     # [Sprite2D, age]
var _track_i := 0
var _track_dist := 0.0
var _track_side := 1.0
var _puff: CPUParticles2D
var _debug: Node2D
var _spot_mound: Sprite2D


func setup(c: Node2D, t: SnoutrootTuning, mat: ShaderMaterial, anim_dir: String, home_pos: Vector2,
		burrow_pos: Array[Vector2], shadow_sprite: Sprite2D, decals: Node2D) -> void:
	clearing = c
	tuning = t
	home = home_pos
	burrows = burrow_pos
	shadow = shadow_sprite
	position = home_pos
	process_priority = -3                   # after the player, ForagerAnim and gathering; before occlusion and lights
	motion_mode = CharacterBody2D.MOTION_MODE_FLOATING
	collision_layer = 0                     # the forager walks through it; it slides along props and the edge
	collision_mask = 1
	var cs := CollisionShape2D.new()
	var cap := CapsuleShape2D.new()
	cap.radius = 7.0
	cap.height = 30.0
	cs.shape = cap
	cs.rotation = PI / 2
	add_child(cs)
	_rng.seed = 707
	_meta = JSON.parse_string(FileAccess.get_file_as_string(anim_dir.path_join("snoutroot.json")))
	_holder = Node2D.new()
	add_child(_holder)
	for kind: String in _meta["kinds"]:
		for v: String in _meta["views"]:
			var ct := CanvasTexture.new()
			ct.diffuse_texture = load(anim_dir.path_join("%s_%s.png" % [kind, v]))
			ct.normal_texture = load(anim_dir.path_join("%s_%s_n.png" % [kind, v]))
			ct.specular_color = Color.BLACK
			var s := Sprite2D.new()
			s.texture = ct
			s.hframes = int(_meta["kinds"][kind]["frames"])
			s.centered = false
			var f: Array = _meta["views"][v]["foot"]
			s.offset = -Vector2(f[0], f[1])
			s.material = mat
			s.visible = false
			_holder.add_child(s)
			_sprites["%s_%s" % [kind, v]] = s
	for i in 40:
		var tr := Sprite2D.new()
		tr.texture = load(anim_dir.path_join("track.png"))
		tr.material = c._mul_mat
		tr.visible = false
		tr.scale = Vector2(0.5, 0.5)
		decals.add_child(tr)
		_tracks.append([tr, 99.0])
	_puff = CPUParticles2D.new()
	_puff.emitting = false
	_puff.one_shot = true
	_puff.amount = 18
	_puff.lifetime = 0.7
	_puff.explosiveness = 0.85
	_puff.direction = Vector2(0, -1)
	_puff.spread = 75.0
	_puff.initial_velocity_min = 25.0
	_puff.initial_velocity_max = 60.0
	_puff.gravity = Vector2(0, 140)
	_puff.scale_amount_min = 1.5
	_puff.scale_amount_max = 3.0
	_puff.color = Color(0.36, 0.27, 0.2, 0.9)
	_puff.z_index = 5
	add_child(_puff)
	_debug = Node2D.new()
	_debug.z_index = 90
	_debug.draw.connect(_draw_debug)
	add_child(_debug)
	_set_anim("idle", 0.0)
	_enter("idle")


# ------------------------------------------------------------------ helpers
static func ground(v: Vector2) -> Vector2:
	return Vector2(v.x, v.y / 0.5)


func _player() -> ForestPlayer:
	return clearing.player


func notice_distance() -> float:
	var lvl := 1.0
	if clearing.env:
		lvl = clearing.env.lantern_level
	var d := lerpf(tuning.notice_dim, tuning.notice_bright, smoothstep(0.0, 1.0, lvl))
	var p := _player()
	var sp := p.ground_speed()
	if p.is_running() and sp > 200.0:
		d *= tuning.notice_run_k
	elif sp < 5.0:
		d *= tuning.notice_still_k
	return d


func _enter(s: String) -> void:
	var old := state
	state = s
	_state_t = 0.0
	history.append([snappedf(_clock, 0.01), s])
	match s:
		"idle":
			_sniffs = _rng.randi_range(1, 2)
			_set_anim("idle", 0.0)
			if _rng.randf() < 0.3:
				_face_point(_nearest_cluster())
		"walk":
			_target = _pick_target()
			_stuck_t = 0.0
		"alert_in":
			_face_point(_player().global_position)
			_set_anim("alert", 0.0)
		"alert":
			_alert_hold = _rng.randf_range(tuning.alert_min, tuning.alert_max)
			_alert_ref = dist_now
		"calm":
			_set_anim("alert", 5.0)
		"flee":
			_pick_flee()
			_stuck_t = 0.0
		"burrow":
			velocity = Vector2.ZERO
			_set_anim("burrow", 0.0)
			_puff.restart()
			if _flee_spot:
				_add_spot_mound()
		"hidden":
			_holder.visible = false
			visible = false
			if shadow:
				shadow.visible = false
			_clear_t = 0.0
			_hide_need = _rng.randf_range(tuning.hide_min, tuning.hide_max)
		"emerge":
			var best := burrows[0]
			for b in burrows:
				if ground(b - _player().global_position).length() > ground(best - _player().global_position).length():
					best = b
			global_position = best
			visible = true
			_holder.visible = true
			if shadow:
				shadow.visible = true
			_face_point(home)
			_set_anim("emerge", 0.0)
			_puff.restart()
	state_changed.emit(old, s)


func _nearest_cluster() -> Vector2:
	var best := global_position + Vector2(-50, 0)
	var bd := 250.0
	if clearing.gathering:
		for c: Dictionary in clearing.gathering.clusters:
			var p: Vector2 = (c["sprite"] as Node2D).global_position
			if p.distance_to(global_position) < bd:
				bd = p.distance_to(global_position)
				best = p
	return best


func _pick_target() -> Vector2:
	var space := get_world_2d().direct_space_state
	for i in 12:
		var a := _rng.randf() * TAU
		var r := sqrt(_rng.randf())
		var p := home + Vector2(cos(a) * tuning.home_rx, sin(a) * tuning.home_ry) * r
		if p.distance_to(global_position) < 30.0:
			continue
		var q := PhysicsRayQueryParameters2D.create(global_position, p, 1)
		if space.intersect_ray(q).is_empty():
			return p
	return home


func _pick_flee() -> void:
	## the nearer burrow that isn't toward the forager; none -> run straight away and dig in on the spot
	var pp := _player().global_position
	var away := ground(global_position - pp).normalized()
	var best := Vector2.INF
	for b in burrows:
		var to := ground(b - global_position)
		if to.length() < 12.0 or to.normalized().dot(away) > -0.2:
			if best == Vector2.INF or to.length() < ground(best - global_position).length():
				best = b
	_flee_spot = best == Vector2.INF
	if _flee_spot:
		var dir := away if away != Vector2.ZERO else Vector2.LEFT
		best = global_position + Vector2(dir.x, dir.y * 0.5) * 90.0
	_flee_to = best


func _add_spot_mound() -> void:
	if _spot_mound == null:
		_spot_mound = Sprite2D.new()
		var ct := CanvasTexture.new()
		var dir: String = "res://assets/forest/clearing_01/anim/snoutroot/"
		ct.diffuse_texture = load(dir + "burrow.png")
		ct.normal_texture = load(dir + "burrow_n.png")
		ct.specular_color = Color.BLACK
		_spot_mound.texture = ct
		_spot_mound.material = _sprites.values()[0].material
		_spot_mound.offset = Vector2(0, -6)
		get_parent().add_child(_spot_mound)
	_spot_mound.global_position = global_position
	_spot_mound.visible = true
	_spot_mound.modulate.a = 1.0


func _face_point(p: Vector2) -> void:
	_face(p - global_position)


func _face(d: Vector2) -> void:
	if d.length() < 0.5:
		return
	var g := ground(d)
	mirror = g.x > 0.0
	var ang := absf(atan2(g.y, absf(g.x)))          # 0 = side-on, +-90 = straight down / up the screen
	if ang < deg_to_rad(30.0):
		view = "W"
	else:
		view = "SW" if g.y > 0.0 else "NW"
	_holder.scale.x = -1.0 if mirror else 1.0


func _set_anim(kind: String, frame: float) -> void:
	_kind = kind
	_frame = frame
	_show()


func _show() -> void:
	var key := "%s_%s" % [_kind, view]
	for k: String in _sprites:
		var s: Sprite2D = _sprites[k]
		s.visible = k == key
	var cur: Sprite2D = _sprites[key]
	cur.frame = clampi(int(_frame), 0, cur.hframes - 1)


func current_sprite() -> Sprite2D:
	return _sprites["%s_%s" % [_kind, view]]


func frames(kind: String) -> int:
	return int(_meta["kinds"][kind]["frames"])


# ------------------------------------------------------------------ tick
func _process(delta: float) -> void:
	_clock += delta
	_state_t += delta
	var p := _player()
	dist_now = ground(p.global_position - global_position).length()
	notice_now = notice_distance()
	var noticed := dist_now < notice_now
	match state:
		"idle":
			velocity = Vector2.ZERO
			_frame += delta * float(_meta["kinds"]["idle"]["fps"])
			if _frame >= frames("idle"):
				_frame -= frames("idle")
				_sniffs -= 1
				if _sniffs <= 0:
					_enter("walk")
			if noticed:
				_enter("alert_in")
		"walk":
			_move_to(_target, tuning.walk_speed, "walk", delta)
			if noticed:
				_enter("alert_in")
			elif global_position.distance_to(_target) < 4.0 or _stuck_t > 0.6:
				_enter("idle")
		"alert_in":
			velocity = Vector2.ZERO
			_frame += delta * float(_meta["kinds"]["alert"]["fps"])
			if _frame >= frames("alert") - 1:
				_frame = frames("alert") - 1
				_enter("alert")
		"alert":
			velocity = Vector2.ZERO
			_face_point(p.global_position)
			if dist_now < tuning.flee_dist:
				_enter("flee")
			elif dist_now > notice_now + tuning.calm_margin:
				_enter("calm")
			elif _state_t > _alert_hold:
				if _alert_ref - dist_now > tuning.press_px:
					_enter("flee")
				else:
					_state_t = 0.0
					_alert_hold = _rng.randf_range(tuning.alert_min, tuning.alert_max)
					_alert_ref = dist_now
		"calm":
			velocity = Vector2.ZERO
			_frame -= delta * float(_meta["kinds"]["alert"]["fps"])
			if _frame <= 0.0:
				_frame = 0.0
				_enter("idle")
			elif dist_now < notice_now:
				_kind = "alert"
				_enter("alert_in")
		"flee":
			_move_to(_flee_to, tuning.flee_speed, "flee", delta)
			if global_position.distance_to(_flee_to) < 6.0 or _stuck_t > 0.4 or _state_t > 4.0:
				if not _flee_spot and global_position.distance_to(_flee_to) < 20.0:
					global_position = _flee_to
				else:
					_flee_spot = true
				_enter("burrow")
		"burrow":
			_frame += delta * float(_meta["kinds"]["burrow"]["fps"])
			if _frame >= frames("burrow"):
				_frame = frames("burrow") - 1
				_enter("hidden")
		"hidden":
			if dist_now > tuning.hide_clear:
				_clear_t += delta
			else:
				_clear_t = 0.0
			if _spot_mound and _spot_mound.visible:
				_spot_mound.modulate.a = maxf(0.0, _spot_mound.modulate.a - delta / 12.0)
			if _clear_t > _hide_need:
				_enter("emerge")
		"emerge":
			_frame += delta * float(_meta["kinds"]["emerge"]["fps"])
			if _frame >= frames("emerge"):
				_enter("idle")
	if state != "hidden":
		_show()
	if shadow:
		shadow.global_position = global_position
		var sunk := 0.0
		if _kind in ["burrow", "emerge"]:
			var n := float(frames(_kind))
			sunk = clampf(_frame / n, 0.0, 1.0)
			if _kind == "emerge":
				sunk = 1.0 - clampf(_frame / (n - 4.0), 0.0, 1.0)
		shadow.self_modulate = Color(1, 1, 1).lerp(Color(3, 3, 3), sunk)   # multiply blob: lift to white as it sinks
	_tick_tracks(delta)
	if _debug.visible != _debug_on():
		_debug.visible = _debug_on()
	if _debug.visible:
		_debug.queue_redraw()


func _move_to(goal: Vector2, speed: float, kind: String, delta: float) -> void:
	var d := goal - global_position
	var g := ground(d)
	if g.length() < 0.5:
		velocity = Vector2.ZERO
		return
	var dir := g.normalized()
	var v := dir * speed
	velocity = Vector2(v.x, v.y * 0.5)
	_face(d)
	var before := global_position
	move_and_slide()
	var moved := ground(global_position - before).length()
	if moved < speed * delta * 0.3:
		_stuck_t += delta
	else:
		_stuck_t = 0.0
	if _kind != kind:
		_kind = kind
		_phase = 0.0
	_phase += moved / float(_meta["kinds"][kind]["cycle_px"])
	_frame = fposmod(_phase, 1.0) * frames(kind)
	_track_dist += moved
	var step := float(_meta["kinds"][kind]["cycle_px"]) * 0.5
	if _track_dist > step:
		_track_dist -= step
		_drop_track(dir)


func _drop_track(dir: Vector2) -> void:
	var tr: Array = _tracks[_track_i]
	_track_i = (_track_i + 1) % _tracks.size()
	var sp: Sprite2D = tr[0]
	var side := Vector2(-dir.y, dir.x * 0.5) * 4.0 * _track_side
	_track_side = -_track_side
	sp.global_position = global_position + side + Vector2(0, 1)
	sp.rotation = atan2(dir.y * 0.5, dir.x)
	sp.visible = true
	tr[1] = 0.0


func _tick_tracks(delta: float) -> void:
	for tr in _tracks:
		var sp: Sprite2D = tr[0]
		if not sp.visible:
			continue
		tr[1] = float(tr[1]) + delta
		var k := clampf(float(tr[1]) / tuning.track_fade, 0.0, 1.0)
		# multiply blend (white = no change): fade by lifting the print toward white (the output clamps at 1)
		sp.self_modulate = Color(1, 1, 1).lerp(Color(1.9, 1.9, 1.9), k)
		if k >= 1.0:
			sp.visible = false


func visible_tracks() -> int:
	var n := 0
	for tr in _tracks:
		if (tr[0] as Sprite2D).visible:
			n += 1
	return n


# ------------------------------------------------------------------ F9
func _debug_on() -> bool:
	var sd := clearing.get_node_or_null("SortDebug") as Node2D
	return tuning.debug_draw or (sd != null and sd.visible)


func _draw_debug() -> void:
	var to_local := func(p: Vector2) -> Vector2: return p - global_position
	var pts := PackedVector2Array()
	for i in 49:
		var a := TAU * i / 48.0
		pts.append(Vector2(cos(a) * notice_now, sin(a) * notice_now * 0.5))
	_debug.draw_polyline(pts, Color(1.0, 0.8, 0.3, 0.8), 1.5)
	var hp := PackedVector2Array()
	for i in 49:
		var a := TAU * i / 48.0
		hp.append(to_local.call(home + Vector2(cos(a) * tuning.home_rx, sin(a) * tuning.home_ry)))
	_debug.draw_polyline(hp, Color(0.5, 0.9, 0.6, 0.7), 1.0)
	for b in burrows:
		_debug.draw_circle(to_local.call(b), 4.0, Color(0.9, 0.5, 0.3))
	_debug.draw_string(ThemeDB.fallback_font, Vector2(-30, -60), "%s  %.0f / %.0f" % [state, dist_now, notice_now],
		HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color.WHITE)
