extends Node
## FS-2 automated capture. Drives the forager with scripted input through the SAME input path as the player.
##   godot --path game -- --fs2-route                       one pass of the route, then quit (use with --write-movie)
##   godot --path game -- --fs2-capture [--stress] [--bench-seconds=60] [--tag=plugged]
##       screenshots (start framing, collider view, three lantern spots incl. facing left), snag/push checks,
##       then a benchmark while the route loops. Outputs docs/slice/fs2/* and game/benchmarks/fs2_<tag>.json

var clearing: Node2D

# [x, y, run, kind, extra]  kind: "go" | "shot" (stop, settle, screenshot) | "push" (hold toward a blocker for extra s)
const ROUTE := [
	[0, 0, false, "shot", "fs2_start"],
	[-220, -10, false, "go", 0],
	[-380, -80, false, "shot", "fs2_lantern_shrine"],
	[-372, -260, false, "push", 1.2],          # walk into the shrine stone: must be blocked
	[-600, -110, false, "go", 0],
	[-200, 30, true, "go", 0],
	[140, 40, true, "go", 0],
	[240, 105, true, "shot", "fs2_lantern_path"],
	[480, 110, true, "go", 0],
	[480, 700, false, "push", 1.4],             # walk off the clearing's south edge: must be blocked
	[660, 230, true, "go", 0],
	[520, 300, false, "go", 0],
	[300, 250, false, "shot", "fs2_lantern_facing_left"],
	[0, 120, true, "go", 0],
	[0, 0, false, "go", 0],
]
const ARRIVE := 16.0
const SETTLE := 1.3

var _mode := "route"
var _i := 0
var _t := 0.0
var _stage := "warm"
var _shots := {}
var _snags: Array = []
var _pushes: Array = []
var _best_d := INF
var _since_progress := 0.0
var _push_start := Vector2.ZERO
var _bench_seconds := 60.0
var _tag := "default"
var _frames: PackedFloat32Array = []
var _gpu: PackedFloat32Array = []
var _cpu: PackedFloat32Array = []
var _dc := 0.0
var _distance := 0.0
var _last_pos := Vector2.ZERO
var _benching := false
var _last_us := 0         # real frame time (delta is smoothed under vsync)
var _windowed := false   # --windowed-vsync: maximised window, vsync on, no screenshots


func _ready() -> void:
	process_priority = -20       # before the player reads its input
	var args := OS.get_cmdline_user_args()
	_mode = "capture" if "--fs2-capture" in args else "route"
	for a in args:
		if a.begins_with("--bench-seconds="):
			_bench_seconds = float(a.get_slice("=", 1))
		elif a.begins_with("--tag="):
			_tag = a.get_slice("=", 1)
		elif a == "--windowed-vsync":
			_windowed = true
	if clearing.stress:
		_tag += "_stress"
	if _mode == "capture" and _windowed:
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_MAXIMIZED)
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED)
		RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	elif _mode == "capture":
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_EXCLUSIVE_FULLSCREEN)
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	clearing.player.autopilot_input = Vector2.ZERO


func _out_dir() -> String:
	var d := ProjectSettings.globalize_path("res://").path_join("../docs/slice/fs2").simplify_path()
	DirAccess.make_dir_recursive_absolute(d)
	return d


func _player_screen() -> Vector2:
	return get_viewport().get_canvas_transform() * clearing.player.global_position


func _shot(name: String) -> void:
	if _mode != "capture" or _benching or _windowed:
		return
	get_viewport().get_texture().get_image().save_png(_out_dir().path_join(name + ("_stress" if clearing.stress else "") + ".png"))
	var ps := _player_screen()
	_shots[name] = {"player_screen": [snappedf(ps.x, 0.1), snappedf(ps.y, 0.1)], "facing": clearing.player.facing}


func _steer(goal: Vector2, run: bool) -> float:
	var p: ForestPlayer = clearing.player
	var diff := goal - p.global_position
	var g := Vector2(diff.x, diff.y / p.tuning.vertical_factor)
	p.autopilot_input = g.normalized() if g.length() > 1.0 else Vector2.ZERO
	p.autopilot_run = run
	return diff.length()


func _process(delta: float) -> void:
	_t += delta
	var p: ForestPlayer = clearing.player
	var now := Time.get_ticks_usec()
	var real_ms := (now - _last_us) / 1000.0
	_last_us = now
	if _benching:
		_frames.append(real_ms)
		_dc += Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)
		var vp := get_viewport().get_viewport_rid()
		_gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(vp))
		_cpu.append(RenderingServer.viewport_get_measured_render_time_cpu(vp))
		_distance += (p.global_position - _last_pos).length()
	_last_pos = p.global_position
	match _stage:
		"warm":
			p.autopilot_input = Vector2.ZERO
			if _t > 2.0:
				clearing.reset_camera()
				_next_stage("shot_colliders" if _mode == "capture" else "route")
		"shot_colliders":
			if _t > 0.5:
				clearing.get_node("ColliderDebug").visible = true
			if _t > 0.9:
				_shot("fs2_colliders")
				clearing.get_node("ColliderDebug").visible = false
				_next_stage("route")
		"route":
			_route_step(delta)
		"done":
			p.autopilot_input = Vector2.ZERO


func _next_stage(s: String) -> void:
	_stage = s
	_t = 0.0


func _route_step(delta: float) -> void:
	var p: ForestPlayer = clearing.player
	var w: Array = ROUTE[_i]
	var goal := Vector2(w[0], w[1])
	var kind: String = w[3]
	if kind == "shot" and not _benching:
		var d := _steer(goal, w[2])
		if d < ARRIVE or (_i == 0):
			p.autopilot_input = Vector2.ZERO
			if _t > SETTLE + (0.0 if _i > 0 else 0.0) and p.ground_speed() < 1.0:
				if _t > SETTLE:
					_shot(w[4])
					_advance()
		return
	if kind == "push":
		if _t < 0.02:
			_push_start = p.global_position
		_steer(goal, w[2])
		if _t > float(w[4]):
			var gone := p.global_position.distance_to(goal)
			_pushes.append({"toward": [goal.x, goal.y], "stopped_at": [snappedf(p.global_position.x, 0.1), snappedf(p.global_position.y, 0.1)],
				"distance_left": snappedf(gone, 0.1), "blocked": gone > 40.0})
			_advance()
		return
	var dist := _steer(goal, w[2])
	if dist < _best_d - 3.0:
		_best_d = dist
		_since_progress = 0.0
	else:
		_since_progress += delta
	if dist < ARRIVE:
		_advance()
	elif _since_progress > 1.0:
		_snags.append({"waypoint": _i, "at": [snappedf(p.global_position.x, 0.1), snappedf(p.global_position.y, 0.1)]})
		_advance()


func _advance() -> void:
	_i += 1
	_t = 0.0
	_best_d = INF
	_since_progress = 0.0
	if _i < ROUTE.size():
		return
	_i = 0
	if _mode == "route":
		_finish_route_only()
	elif not _benching:
		_benching = true
		_t = 0.0
		get_tree().create_timer(_bench_seconds).timeout.connect(_finish)


func _finish_route_only() -> void:
	_stage = "done"
	print("FS2 route snags=", _snags, " pushes=", _pushes)
	get_tree().quit()


func _summary(a: PackedFloat32Array) -> Dictionary:
	var s := a.duplicate()
	s.sort()
	var n := s.size()
	var tot := 0.0
	for v in s:
		tot += v
	var avg := tot / maxf(1.0, n)
	var over := 0
	var missed := 0
	for v in s:
		if v > 16.7:
			over += 1
		if v > 20.0:
			missed += 1
	return {"frames": n, "avg_fps": snappedf(1000.0 / avg, 0.1), "avg_frame_ms": snappedf(avg, 0.01),
		"one_percent_low_fps": snappedf(1000.0 / s[clampi(int(n * 0.99), 0, n - 1)], 0.1),
		"worst_frame_ms": snappedf(s[n - 1], 0.01), "pct_frames_over_16_7ms": snappedf(100.0 * over / n, 0.01),
		"pct_frames_over_20ms": snappedf(100.0 * missed / n, 0.01)}


func _avg(a: PackedFloat32Array) -> float:
	var t := 0.0
	for v in a:
		t += v
	return t / maxf(1.0, a.size())


func _finish() -> void:
	var r := {
		"tag": _tag, "stress": clearing.stress,
		"walking": _summary(_frames),
		"avg_gpu_ms": snappedf(_avg(_gpu), 0.01), "avg_cpu_render_ms": snappedf(_avg(_cpu), 0.01),
		"avg_draw_calls": snappedf(_dc / maxf(1.0, _frames.size()), 0.1),
		"distance_walked_px": snappedf(_distance, 1.0),
		"snags": _snags, "pushes": _pushes, "shots": _shots,
		"video_mem_mb": snappedf(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0, 0.1),
		"texture_mem_mb": snappedf(Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1048576.0, 0.1),
		"renderer": RenderingServer.get_current_rendering_method(),
		"video_adapter": RenderingServer.get_video_adapter_name(),
		"window_size": str(DisplayServer.window_get_size()),
		"tuning": _tuning_dict(),
	}
	var dir := ProjectSettings.globalize_path("res://benchmarks")
	var f := FileAccess.open(dir.path_join("fs2_%s.json" % _tag), FileAccess.WRITE)
	f.store_string(JSON.stringify(r, "  "))
	f.close()
	if _windowed:
		print("FS2 ", JSON.stringify(r))
		get_tree().quit()
		return
	var f2 := FileAccess.open(_out_dir().path_join("fs2_shots%s.json" % ("_stress" if clearing.stress else "")), FileAccess.WRITE)
	f2.store_string(JSON.stringify(_shots, "  "))
	f2.close()
	print("FS2 ", JSON.stringify(r))
	get_tree().quit()


func _tuning_dict() -> Dictionary:
	var d := {}
	for prop in clearing.tuning.get_property_list():
		if prop["usage"] & PROPERTY_USAGE_SCRIPT_VARIABLE:
			d[prop["name"]] = clearing.tuning.get(prop["name"])
	return d
