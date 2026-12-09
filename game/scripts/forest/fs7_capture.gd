extends Node
## FS-7 capture: the snoutroot.
##   godot --path game -- --fs7 --quick     (~35 s) wander (home range, never inside a prop), approach with the lantern
##       bright (notice distance), back off (calms), approach with it dim (noticed closer), press on (flee -> burrow ->
##       hidden), leave (emerges at a burrow), fps. PASS / FAIL lines; report game/benchmarks/fs7_<tag>.json.
##   godot --path game --fixed-fps 15 -- --fs7-clip    the same sequence (slower) -> docs/slice/fs7/clips/behaviour/
##       (GIF: python tools/frames_to_gif.py --dir fs7)

var clearing: Node2D

var _clip := false
var _tag := "quick"
var _s: Snoutroot
var _p: ForestPlayer
var _step := 0
var _t := 0.0
var _step_t := 0.0
var _fails := 0
var _log: Array = []
var _report := {}
var _frames: PackedFloat32Array = []
var _last_us := 0
var _max_home := 0.0
var _inside := 0
var _samples := 0
var _seen := {}
var _notice := {}
var _clip_i := 0


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	_clip = "--fs7-clip" in args
	for x in args:
		if x.begins_with("--tag="):
			_tag = x.get_slice("=", 1)
	if clearing.stress:
		_tag += "_stress"
	call_deferred("_setup")


func _setup() -> void:
	_s = clearing.snoutroot
	_p = clearing.player
	_s.tuning.hide_min = 1.5 if not _clip else 2.5          # (probe: shorter wait underground)
	_s.tuning.hide_max = 2.0 if not _clip else 3.0
	_s.state_changed.connect(func(_o: String, n: String) -> void: _seen[n] = _seen.get(n, 0) + 1)
	if not _clip:
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)


func _check(name: String, ok: bool, detail: String) -> void:
	var line := "%s  %s  %s" % ["PASS" if ok else "FAIL", name, detail]
	print("[fs7] " + line)
	_log.append(line)
	if not ok:
		_fails += 1


func _place_player(ground_dist: float) -> void:
	## west of the snoutroot, on its row, this far away (ground px)
	_p.autopilot_input = Vector2.ZERO
	_p.velocity = Vector2.ZERO
	_p.global_position = _s.global_position + Vector2(-ground_dist, 0)
	clearing.camera.snap()


func _toward() -> Vector2:
	var d := Snoutroot.ground(_s.global_position - _p.global_position)
	return Vector2(d.x, d.y).normalized() * 0.55     # a slow walk


func _next() -> void:
	_step += 1
	_step_t = 0.0


func _process(delta: float) -> void:
	_t += delta
	_step_t += delta
	var now := Time.get_ticks_usec()
	if _last_us > 0:
		_frames.append((now - _last_us) / 1000.0)
	_last_us = now
	if _s == null:
		return
	if _clip:
		_record()
	# wander bookkeeping, every frame: inside the home range, never inside a prop footprint
	var h := _s.global_position - _s.home
	_max_home = maxf(_max_home, Vector2(h.x / _s.tuning.home_rx, h.y / _s.tuning.home_ry).length())
	var q := PhysicsPointQueryParameters2D.new()
	q.position = _s.global_position
	q.collision_mask = 1
	_samples += 1
	if not _s.get_world_2d().direct_space_state.intersect_point(q, 1).is_empty():
		_inside += 1
	match _step:
		0:  # wander, the forager far away
			if _step_t < 0.1:
				_place_player(700.0)
			if _step_t > (8.0 if not _clip else 6.0):
				_check("wanders: walks and sniffs", _seen.get("walk", 0) >= 1 and _seen.get("idle", 0) >= 1,
					"states %s" % str(_seen))
				_place_player(340.0)
				_next()
		1:  # approach, lantern bright
			_p.autopilot_input = _toward()
			if _s.state == "alert_in":
				_notice["bright"] = _s.dist_now
				_p.autopilot_input = Vector2.ZERO
				_next()
			elif _step_t > 8.0:
				_check("notices a bright lantern", false, "never noticed")
				_next()
		2:  # hold, then step well back: it calms down
			if _step_t > 1.2 and _step_t < 1.3:
				_place_player(480.0)
			if _step_t > 1.3 and _s.state == "idle":
				_check("calms when you back off", _seen.get("calm", 0) >= 1, "alert -> calm -> idle")
				clearing.env.toggle_lantern()
				_next()
			elif _step_t > 6.0:
				_check("calms when you back off", false, "state %s" % _s.state)
				_next()
		3:  # approach, lantern dim
			if _step_t < 0.6:
				return
			if _step_t < 0.7:
				_place_player(340.0)
			_p.autopilot_input = _toward()
			if _s.state == "alert_in":
				_notice["dim"] = _s.dist_now
				var b: float = _notice.get("bright", 0.0)
				var d: float = _notice["dim"]
				_check("notice distance: bright ~%d, dim ~%d, dim closer" % [_s.tuning.notice_bright, _s.tuning.notice_dim],
					absf(b - _s.tuning.notice_bright) < 20.0 and absf(d - _s.tuning.notice_dim) < 20.0 and d < b - 60.0,
					"bright %.0f px, dim %.0f px (ground)" % [b, d])
				_next()
			elif _step_t > 10.0:
				_check("notices a dim lantern", false, "never noticed")
				_next()
		4:  # press on: flee -> burrow -> hidden
			_p.autopilot_input = _toward() if _s.state in ["alert_in", "alert"] else Vector2.ZERO
			if _s.state == "hidden":
				_check("pressing on: flees and burrows", _seen.get("flee", 0) >= 1 and _seen.get("burrow", 0) >= 1,
					"%s; at a burrow: %s" % [str(_s.history.slice(-4)), str(not _s._flee_spot)])
				_report["tracks_visible_after_flee"] = _s.visible_tracks()
				_check("leaves fading tracks", _s.visible_tracks() > 0 and _s.visible_tracks() <= 40,
					"%d prints showing" % _s.visible_tracks())
				clearing.env.toggle_lantern()
				_place_player(700.0)
				_next()
			elif _step_t > 10.0:
				_check("pressing on: flees and burrows", false, "state %s, %s" % [_s.state, str(_s.history.slice(-5))])
				_next()
		5:  # leave: it comes back up at a burrow and wanders again
			if _s.state == "idle" and _seen.get("emerge", 0) >= 1:
				var at := INF
				for b in _s.burrows:
					at = minf(at, b.distance_to(_s.global_position))
				_check("emerges at a burrow once you've gone", at < 2.0, "%.1f px from a burrow" % at)
				_next()
			elif _step_t > 15.0:
				_check("emerges once you've gone", false, "state %s" % _s.state)
				_next()
		6:
			_check("stays near its home range (flee included)", _max_home < 1.6,
				"max %.2f of the home ellipse" % _max_home)
			_check("never inside a prop or past the edge", _inside == 0, "%d of %d frames" % [_inside, _samples])
			var s := 0.0
			for f in _frames:
				s += f
			var fps := 1000.0 / (s / maxf(1, _frames.size()))
			_report["avg_fps"] = snappedf(fps, 0.1)
			_check("fps", _clip or fps > 60.0, "%.1f avg over the probe" % fps)
			_report["notice"] = _notice
			_report["history"] = _s.history
			_report["log"] = _log
			_report["fails"] = _fails
			if not _clip:
				var d := ProjectSettings.globalize_path("res://benchmarks")
				DirAccess.make_dir_recursive_absolute(d)
				FileAccess.open(d.path_join("fs7_%s.json" % _tag), FileAccess.WRITE).store_string(JSON.stringify(_report, "  "))
			print("[fs7] %s (%d failed)" % ["ALL PASS" if _fails == 0 else "FAILURES", _fails])
			get_tree().quit()


func _record() -> void:
	## a 760 x 440 crop around the midpoint of the snoutroot and the forager (half size)
	var img := get_viewport().get_texture().get_image()
	var xf := get_viewport().get_canvas_transform()
	var k := float(img.get_width()) / get_viewport().get_visible_rect().size.x
	var mid := (xf * ((_s.global_position + _p.global_position) * 0.5)) * k
	var w := int(760 * k)
	var h := int(440 * k)
	var r := Rect2i(clampi(int(mid.x) - w / 2, 0, img.get_width() - w), clampi(int(mid.y) - h / 2 - 20, 0, img.get_height() - h), w, h)
	var sub := img.get_region(r)
	sub.resize(380, 220, Image.INTERPOLATE_LANCZOS)
	var d := ProjectSettings.globalize_path("res://").path_join("../docs/slice/fs7/clips/behaviour").simplify_path()
	DirAccess.make_dir_recursive_absolute(d)
	sub.save_png(d.path_join("%04d.png" % _clip_i))
	_clip_i += 1
