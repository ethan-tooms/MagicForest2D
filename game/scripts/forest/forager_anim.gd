class_name ForagerAnim
extends Node2D
## FS-3b-2/3: the forager's rendered-frame animation (D-034 = A) in 8 directions.
##   5 painted views (S, SE, E, NE, N); W / SW / NW are E / SE / NE mirrored with scale.x = -1 (D-037).
##   States:
##     idle    12-frame breathing loop on a clock (frame 0 = the still), random blinks in S / SE / E over any loop frame
##     walk    walk sheet, phase driven by ground distance (one cycle = 60 ground px)
##     run     run sheet, the same phase, one cycle = 90 ground px
##     settle  6-frame settle when she stops, from the walk phase nearest the stop, ending on the still -> idle
##     harvest (FS-5) 16 frames at 18 fps, played once by play_harvest(); "pop" / "drop" / "done" events (harvest_event)
##   Walk <-> run follows ground speed with hysteresis (run_on_speed / run_off_speed) and switches only at a heel strike
##   (phase 0 or 0.5 in both cycles), so the feet don't pop.  Frames per cycle keep a frame hold under 2 px of foot slide.
## Facing comes from the ground velocity in 45-degree sectors, with hysteresis so she doesn't flicker on a diagonal.
## The lantern light follows the painted lantern of the current direction and frame (player.lantern_offset, eased).
## Origin = the foot point.  Sheets: tools/art/paintkit/export_forager_views.py (--walk, --run, --idle, --settle).

# sector order, counter-clockwise from east in ground space (+y = toward the camera)
const DIRS := ["e", "se", "s", "sw", "w", "nw", "n", "ne"]
const KINDS := ["walk", "run", "idle", "settle", "harvest"]

signal harvest_event(name: String)    # FS-5: "pop" (the cap comes free), "drop" (into the basket), "done"
const WALK_SPEED_MIN := 8.0          # ground px/s: below this she is standing
const LANTERN_TAU := 0.035           # s: lantern light easing (≈ 0.1 s to settle)
const BLINK_FRAME_S := 0.06          # s per blink frame (half, closed, half)

var player: ForestPlayer
var direction := "s"
var state := "idle"                  # idle / walk / run / settle / harvest
var phase := 0.0                     # gait phase, shared by walk and run (0 = her right heel strike)
var walking := false                 # walk or run on screen (FS-3b-2 captures read this)
var turns := 0                       # direction changes since start (captures count flicker)
var gait_switches := 0               # walk <-> run changes since start
var switch_phases: Array[float] = []  # gait phase on the first frame after each switch (heel strike = 0 / 0.5)
var blinks := 0
var blink_times: Array[float] = []   # seconds since start at each blink (captures check the interval)

var _meta := {}                      # kind -> view -> Dictionary (frames, foot, boots, contact, lantern, ...)
var _sheets := {}                    # kind -> view -> Sprite2D (hframes)
var _views_meta: Dictionary
var _want_run := false
var _last_pos := Vector2.ZERO
var _lantern := Vector2.ZERO
var _clock := 0.0                    # seconds since setup
var _idle_t := 0.0
var _settle_t := 0.0
var _settle_entry := 0
var _blink_at := 0.0
var _blink_t := -1.0                 # >= 0 while a blink plays
var _frame := 0
var _harvest_t := -1.0               # >= 0 while a harvest plays
var harvest_frames_shown: Array[int] = []   # FS-5 probe: every frame index shown during the last harvest


func setup(p: ForestPlayer, forager_sprite: Sprite2D, anim_dir: String, world_mat: ShaderMaterial,
		glow_mat: ShaderMaterial, _look: Dictionary) -> void:
	player = p
	player.bob_enabled = false       # FS-2 step-bob retired: the frames carry the motion
	player.auto_facing = false       # this node decides which way she faces
	process_priority = -5            # after the player (-10), before the camera (0) and the lights (10)
	forager_sprite.visible = false   # the FS-1/FS-2 static sprite
	_views_meta = _json(anim_dir.path_join("views/views.json"))
	var walk_meta := _json(anim_dir.path_join("walk/walk.json"))
	for kind: String in KINDS:
		_meta[kind] = {}
		_sheets[kind] = {}
	for v: String in walk_meta["views"]:
		var wm: Dictionary = walk_meta["views"][v]
		wm["cycle_ground_px"] = walk_meta["cycle_ground_px"]
		wm["glow_pad"] = walk_meta["glow_pad"]
		wm["glow_scale"] = walk_meta["glow_scale"]
		_meta["walk"][v] = wm
		for kind: String in ["run", "idle", "settle", "harvest"]:
			var m := _json(anim_dir.path_join(kind).path_join(v + ".json"))
			if kind == "run":
				m["contact"] = m["contacts"]
			_meta[kind][v] = m
		for kind: String in KINDS:
			var m: Dictionary = _meta[kind][v]
			var go: Array = m.get("glow_origin", [0, 0])
			_sheets[kind][v] = _sprite(anim_dir.path_join(kind).path_join(m["key"]), int(m["frames"]),
				Vector2(m["foot"][0], m["foot"][1]), Vector2(go[0], go[1]), m, world_mat, glow_mat)
	_last_pos = player.global_position
	_blink_at = _next_blink()
	_lantern = _lantern_target()
	_apply()


func _json(path: String) -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(path))


func _sprite(base: String, hframes: int, foot: Vector2, glow_origin: Vector2, meta: Dictionary,
		world_mat: ShaderMaterial, glow_mat: ShaderMaterial) -> Sprite2D:
	## glow_origin: where the (cropped) glow map's source region starts inside the frame, 1x px
	var s := Sprite2D.new()
	var ct := CanvasTexture.new()
	ct.diffuse_texture = load(base + ".png")
	ct.normal_texture = load(base + "_n.png")
	ct.specular_texture = load(base + "_e.png")
	ct.specular_color = Color.WHITE
	s.texture = ct
	s.hframes = hframes
	s.centered = false
	s.offset = -foot
	s.material = world_mat
	s.visible = false
	add_child(s)
	var gl := Sprite2D.new()
	gl.name = "Glow"
	gl.texture = load(base + "_g.png")
	gl.hframes = hframes
	gl.centered = false
	var pad := float(meta["glow_pad"])
	var k := float(meta["glow_scale"])
	gl.offset = -(foot - glow_origin + Vector2(pad, pad)) / k
	gl.scale = Vector2(k, k)
	gl.material = glow_mat
	s.add_child(gl)
	return s


func _next_blink() -> float:
	return _clock + randf_range(player.tuning.blink_min_s, maxf(player.tuning.blink_min_s, player.tuning.blink_max_s))


# ------------------------------------------------------------------------------------------- per frame
func _process(delta: float) -> void:
	_clock += delta
	var pos := player.global_position
	var d := pos - _last_pos
	_last_pos = pos
	var t := player.tuning
	var dist := Vector2(d.x, d.y / t.vertical_factor).length()
	var speed := player.ground_speed()
	var moving := speed > WALK_SPEED_MIN
	if state == "harvest":
		_tick_harvest(delta)
		moving = false
	elif moving:
		var vg := Vector2(player.velocity.x, player.velocity.y / t.vertical_factor)
		_update_direction(vg)
		if speed > t.run_on_speed:
			_want_run = true
		elif speed < t.run_off_speed:
			_want_run = false
		if state == "idle" or state == "settle":
			state = "run" if _want_run else "walk"
			_settle_t = 0.0
			_blink_t = -1.0
		var before := phase
		phase = fposmod(phase + dist / cycle_px(), 1.0)
		var want := "run" if _want_run else "walk"
		if want != state and _crossed_heel_strike(before, phase):
			state = want
			gait_switches += 1
			switch_phases.append(phase)
	elif state == "walk" or state == "run":
		state = "settle"
		_settle_t = 0.0
		_settle_entry = _nearest_entry(phase)
	if state == "harvest":
		pass
	elif state == "settle":
		_settle_t += delta
		if _settle_t >= float(_m()["seconds"]):
			state = "idle"
			_idle_t = 0.0
			phase = 0.0
			if _blink_at < _clock + 0.4:          # a blink that came due while she moved waits until she has settled
				_blink_at = _clock + randf_range(0.4, 1.5)
	elif state == "idle":
		_tick_idle(delta)
	walking = state == "walk" or state == "run"
	_frame = _compute_frame()
	if state == "harvest" and (harvest_frames_shown.is_empty() or harvest_frames_shown[-1] != _frame):
		harvest_frames_shown.append(_frame)
	var target := _lantern_target()
	_lantern = target + (_lantern - target) * exp(-delta / LANTERN_TAU)
	_apply()


func _crossed_heel_strike(a: float, b: float) -> bool:
	## true when the phase passed 0 or 0.5 between a and b (moving forward)
	if b < a:
		return true                               # wrapped past 0
	return a < 0.5 and b >= 0.5


func _nearest_entry(ph: float) -> int:
	var entries: Array = _meta["settle"][view_name()]["entries"]
	var best := 0
	var bd := 9.0
	for i in entries.size():
		var dd := absf(wrapf(ph - float(entries[i]), -0.5, 0.5))
		if dd < bd:
			bd = dd
			best = i
	return best


func _tick_idle(delta: float) -> void:
	## breathing runs on; a blink (half, closed, half) overlays whichever loop frame is showing
	_idle_t += delta
	if _blink_t >= 0.0:
		_blink_t += delta
		if _blink_t >= BLINK_FRAME_S * 3.0:
			_blink_t = -1.0
	elif _clock >= _blink_at:
		if (_m()["blink"] as Array).is_empty():
			_blink_at = _next_blink()             # NE / N don't show her eyes
		else:
			_blink_t = 0.0
			_blink_at = _next_blink()             # interval measured start to start
			blinks += 1
			blink_times.append(_clock)


func _tick_harvest(delta: float) -> void:
	var m := _m()
	var fps := float(m["fps"])
	var before := int(_harvest_t * fps)
	_harvest_t += delta
	var now := int(_harvest_t * fps)
	for f in range(before + 1, now + 1):
		if f == int(m["pop_frame"]):
			harvest_event.emit("pop")
		elif f == int(m["drop_frame"]):
			harvest_event.emit("drop")
	if now >= int(m["frames"]):
		state = "idle"
		_harvest_t = -1.0
		_idle_t = 0.0
		phase = 0.0
		_blink_at = maxf(_blink_at, _clock + randf_range(0.6, 1.8))
		harvest_event.emit("done")


func _compute_frame() -> int:
	var m := _m()
	match state:
		"harvest":
			return mini(int(_harvest_t * float(m["fps"])), int(m["frames"]) - 1)
		"walk", "run":
			return int(phase * int(m["frames"])) % int(m["frames"])
		"settle":
			var per := int(m["frames_per_entry"])
			var k := mini(int(_settle_t / (float(m["seconds"]) / per)), per - 1)
			return _settle_entry * per + k
		_:
			var hold := float(m["loop_seconds"]) / float(m["loop_frames"])
			var f := int(_idle_t / hold) % int(m["loop_frames"])
			if _blink_t >= 0.0 and not (m["blink"] as Array).is_empty():
				var b: Array = m["blink"][f]
				return int(b[1]) if int(_blink_t / BLINK_FRAME_S) == 1 else int(b[0])
			return f


func _update_direction(vg: Vector2) -> void:
	if vg.length() < 1.0:
		return
	var ang := rad_to_deg(atan2(vg.y, vg.x))                 # 0 = east, 90 = toward the camera (south)
	var cur := DIRS.find(direction) * 45.0
	var off := absf(wrapf(ang - cur, -180.0, 180.0))
	if off <= 22.5 + player.tuning.turn_hysteresis_deg:
		return
	var idx := int(roundf(wrapf(ang, 0.0, 360.0) / 45.0)) % 8
	if DIRS[idx] != direction:
		direction = DIRS[idx]
		turns += 1


func _info() -> Dictionary:
	return _views_meta["directions"][direction]


func _m() -> Dictionary:
	return _meta[state][view_name()]


func _lantern_target() -> Vector2:
	var l: Array = _info()["lantern"]
	var base := Vector2(l[0], l[1])
	var m := _m()
	if m.has("lantern"):
		var f: Array = m["lantern"][_frame]
		base += Vector2(float(f[0]) * (-1.0 if _info()["mirror"] else 1.0), float(f[1]))
	return base


func _apply() -> void:
	var info := _info()
	var view: String = info["view"]
	var mirror := -1.0 if info["mirror"] else 1.0
	scale.x = mirror
	player.facing = mirror
	player.lantern_offset = _lantern
	for kind: String in KINDS:
		for v: String in _sheets[kind]:
			(_sheets[kind][v] as Sprite2D).visible = kind == state and v == view
	var s := _sheets[state][view] as Sprite2D
	_frame = _frame % maxi(1, s.hframes * s.vframes)      # turning mid-cycle into a view with fewer frames (G-2 probe)
	s.frame = _frame
	(s.get_node("Glow") as Sprite2D).frame = _frame


# ------------------------------------------------------------------------------------------- API (captures, stats)
func face_toward(dir_name: String) -> void:
	"""FS-5: turn to one of the 8 directions at once (the gathering step-in decides it)."""
	if dir_name != direction:
		direction = dir_name
		turns += 1
	_apply()


func play_harvest() -> void:
	state = "harvest"
	_harvest_t = 0.0
	_blink_t = -1.0
	harvest_frames_shown.clear()
	_frame = 0
	_apply()


func cancel_harvest() -> bool:
	"""Only during the wind-up (before the commit frame). Returns whether it was cancelled."""
	if state != "harvest" or _frame >= int(_m()["commit_frame"]):
		return false
	state = "idle"
	_harvest_t = -1.0
	_idle_t = 0.0
	_apply()
	return true


func harvest_hand(view: String, frame: int) -> Vector2:
	"""The free mitten's offset from the foot (1x px, unmirrored) in a harvest frame."""
	var h: Array = _meta["harvest"][view]["hand"][frame]
	return Vector2(h[0], h[1])


func hand_world() -> Vector2:
	"""The free mitten in world px for the frame on screen (harvest only; the foot otherwise)."""
	if state != "harvest":
		return global_position
	var h := harvest_hand(view_name(), _frame)
	return global_position + Vector2(h.x * scale.x, h.y)


func cap_held() -> bool:
	return state == "harvest" and float(_meta["harvest"][view_name()]["held"][_frame]) > 0.0


func harvest_meta(view: String) -> Dictionary:
	return _meta["harvest"][view]


func direction_info(dir_name: String) -> Dictionary:
	return _views_meta["directions"][dir_name]


func current_sprite() -> Sprite2D:
	"""The sheet sprite on screen (FS-4 silhouette)."""
	return _sheets[state][view_name()] as Sprite2D


func frames() -> int:
	return int(_m()["frames"]) if walking else int(_meta["walk"][view_name()]["frames"])


func shown_frame() -> int:
	return _frame


func shown_phase() -> float:
	return float(_frame) / frames() if walking else 0.0


func view_name() -> String:
	return _info()["view"]


func cycle_px() -> float:
	var kind := "run" if state == "run" else "walk"
	return float(_meta[kind][view_name()]["cycle_ground_px"])


func planted_boot_world() -> Array:
	"""[boot index in contact (or -1), world position of its sole] for the frame on screen (walk / run only)."""
	if not walking:
		return [-1, Vector2.ZERO]
	var vm := _m()
	var contact: Array = vm["contact"][_frame]
	var i := 0 if contact[0] and not contact[1] else (1 if contact[1] and not contact[0] else -1)
	if i < 0:
		return [-1, Vector2.ZERO]       # double support / flight: not a clean single-boot sample
	var b: Array = vm["boots"][_frame][i]
	return [i, global_position + Vector2(float(b[0]) * scale.x, float(b[1]))]
