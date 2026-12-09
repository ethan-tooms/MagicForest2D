extends Node
## FS-8: performance validation & slice capture, on one scripted "typical play" route (no teleports after the start).
##   godot --path game -- --fs8 [--stress] [--tag=plugged|battery]   the route, vsync off: frame times + monitors + spikes
##       -> game/benchmarks/fs8_<tag>.json  (graph: python tools/fs8_report.py)
##   godot --path game -- --fs8-sweep        camera over a grid of every reachable framing, then 30 s at the slowest
##   godot --path game --write-movie docs/slice/fs8/movie/fs8_playthrough.avi --fixed-fps 30 -- --fs8-movie
##       the route at 30 fps for the movie, with screenshots at set moments and a leg log for the GIFs
## Route: look round at the start -> pick the shrine-side glowcaps -> behind the log (occlusion), running -> pick the
##   willow glowcaps -> the snoutroot: approach with the lantern bright (alert), back off (calm), dim it and creep up,
##   press on (flee, burrow) -> pick the cluster by its patch -> walk away west until it comes back up -> mushroom tree.

var clearing: Node2D

var _mode := "bench"
var _tag := "default"
var _p: ForestPlayer
var _g: FsGathering
var _s: Snoutroot
var _legs: Array = []                 # [name, Callable(delta) -> bool done]
var _leg := 0
var _leg_t := 0.0
var _leg_f0 := 0
var _t := 0.0
var _last_us := 0
var _frames: PackedFloat32Array = []
var _proc: PackedFloat32Array = []
var _spikes: Array = []
var _mon := {"draw_calls": 0.0, "objects": 0.0, "lights": 0.0, "particles_max": 0, "tex_mb_max": 0.0, "vid_mb_max": 0.0,
	"cpu_ms": 0.0, "gpu_ms": 0.0, "n": 0}
var _leg_log: Array = []
var _shots_done := {}
var _stuck_t := 0.0
var _side_t := 0.0
var _last_pos := Vector2.ZERO
var _sub := 0
var _ci := -1
var _notes: Array = []
# sweep
var _cells: Array = []
var _cell := 0
var _cell_ms: PackedFloat32Array = []


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	_mode = "sweep" if "--fs8-sweep" in args else ("movie" if "--fs8-movie" in args else "bench")
	for x in args:
		if x.begins_with("--tag="):
			_tag = x.get_slice("=", 1)
	if clearing.stress:
		_tag += "_stress"
	call_deferred("_setup")


class Stamp extends Node:
	## brackets every _process of the frame: one at the very start (priority -1000), one at the very end (+1000);
	## the end one keeps the span (ms) of the frame's process callbacks
	var t_us := 0
	var start: Stamp
	var span_ms := 0.0
	func _process(_d: float) -> void:
		t_us = Time.get_ticks_usec()
		if start:
			span_ms = (t_us - start.t_us) / 1000.0


var _st0: Stamp
var _st1: Stamp
var _script: PackedFloat32Array = []


func _setup() -> void:
	_st0 = Stamp.new()
	_st0.process_priority = -1000
	clearing.add_child(_st0)
	_st1 = Stamp.new()
	_st1.process_priority = 1000
	_st1.start = _st0
	clearing.add_child(_st1)
	_p = clearing.player
	_g = clearing.gathering
	_s = clearing.snoutroot
	if _mode != "movie":
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_EXCLUSIVE_FULLSCREEN)
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	if _mode == "sweep":
		_setup_sweep()
		return
	_legs = [
		["look", func(_d: float) -> bool: return _leg_t > 2.5],
		["walk_to_shrine_caps", func(d: float) -> bool: return _goto(Vector2(-150, -20), false, d)],
		["pick_shrine_caps", func(d: float) -> bool: return _pick(0, d)],
		["walk_behind_shrine", func(d: float) -> bool: return _path([Vector2(-300, -40), Vector2(-330, -205), Vector2(-150, -245)], false, d)],
		["run_behind_log", func(d: float) -> bool: return _path([Vector2(60, -245), Vector2(280, -245), Vector2(420, -150)], true, d)],
		["walk_to_willow_caps", func(d: float) -> bool: return _goto(Vector2(440, 110), false, d)],
		["pick_willow_caps", func(d: float) -> bool: return _pick(2, d)],
		["snoutroot_bright_approach", _bright_approach],
		["snoutroot_back_off", _back_off],
		["snoutroot_dim_creep", _dim_creep],
		["snoutroot_press_on", _press_on],
		["pick_patch_caps", func(d: float) -> bool: return _pick(1, d)],
		["walk_away_west", func(d: float) -> bool: return _path([Vector2(-200, 120), Vector2(-470, 190)], false, d)],
		["wait_for_emerge", func(_d: float) -> bool: return _s.state == "idle" and _s.history.size() > 0 and _leg_t > 1.0 and _seen_emerge() or _leg_t > 20.0],
		["walk_to_mushroom_tree", func(d: float) -> bool: return _path([Vector2(-200, -40), Vector2(250, -70), Vector2(450, -20)], false, d)],
		["stroll_east_and_willow", func(d: float) -> bool: return _path([Vector2(680, -40), Vector2(740, 120), Vector2(640, 150), Vector2(560, 290)], false, d)],
		["run_south_west", func(d: float) -> bool: return _path([Vector2(250, 320), Vector2(-150, 330), Vector2(-430, 250)], true, d)],
		["stroll_stump_and_west", func(d: float) -> bool: return _path([Vector2(-600, 150), Vector2(-700, 0), Vector2(-560, -130), Vector2(-420, -230)], false, d)],
		["lantern_dim_stroll", func(d: float) -> bool: return _dim_walk([Vector2(-200, -150), Vector2(0, -90), Vector2(120, 0)], d)],
		["back_to_start", func(d: float) -> bool: return _path([Vector2(0, 0)], false, d)],
		["end", func(_d: float) -> bool: return _leg_t > 2.0],
	]
	_leg_f0 = Engine.get_frames_drawn()


func _seen_emerge() -> bool:
	for h in _s.history:
		if h[1] == "emerge":
			return true
	return false


# ------------------------------------------------------------------ driving
func _goto(to: Vector2, run: bool, delta: float) -> bool:
	var d := to - _p.global_position
	if Vector2(d.x, d.y / 0.5).length() < 14.0:
		_p.autopilot_input = Vector2.ZERO
		return true
	var dir := Vector2(d.x, d.y / 0.5).normalized()
	if _side_t > 0.0:                                     # stuck on a prop: sidestep for a moment
		_side_t -= delta
		dir = Vector2(-dir.y, dir.x)
	_p.autopilot_input = dir
	_p.autopilot_run = run
	if _p.global_position.distance_to(_last_pos) < 0.6:
		_stuck_t += delta
		if _stuck_t > 0.5:
			_stuck_t = 0.0
			_side_t = 0.45
			_notes.append("sidestep at %s (%s)" % [str(_p.global_position.round()), _legs[_leg][0]])
	else:
		_stuck_t = 0.0
	_last_pos = _p.global_position
	return false


func _path(pts: Array, run: bool, delta: float) -> bool:
	if _sub >= pts.size():
		return true
	if _goto(pts[_sub], run, delta):
		_sub += 1
	return _sub >= pts.size()


func _cap_foot(ci: int) -> Vector2:
	## the next cap's foot (world px, from the clearing JSON pick block)
	var caps: Array = _g.clusters[ci]["pick"]["caps"]
	var k := mini(int(_g.clusters[ci]["k"]), caps.size() - 1)
	return Vector2(caps[k]["foot"][0], caps[k]["foot"][1])


func _pick(ci: int, delta: float) -> bool:
	if _g.remaining(ci) == 0 and _g.mode == "free":
		_p.autopilot_input = Vector2.ZERO
		return _leg_t > 0.4
	if _g.mode == "free":
		if _g.target == ci and _g.in_range_t > 0.2:
			_p.autopilot_input = Vector2.ZERO
			_g.request_pick()
		else:
			_goto(_cap_foot(ci) + Vector2(-10, 36), false, delta)
	elif _g.mode == "harvest" and clearing.anim.shown_frame() >= 10 and not _g.queued and _g.remaining(ci) >= 1:
		_g.request_pick()
	return false


func _dim_walk(pts: Array, delta: float) -> bool:
	if _leg_t < 0.1 and not clearing.env.lantern_dim:
		clearing.env.toggle_lantern()
	var done := _path(pts, false, delta)
	if done and clearing.env.lantern_dim:
		clearing.env.toggle_lantern()
	return done


func _toward_s(slow: float) -> Vector2:
	var d := Snoutroot.ground(_s.global_position - _p.global_position)
	return d.normalized() * slow


func _bright_approach(delta: float) -> bool:
	if _sub == 0:                               # get east of it first
		if _goto(_s.global_position + Vector2(360, -10), false, delta):
			_sub = 1
		return false
	_p.autopilot_input = _toward_s(0.6)
	_p.autopilot_run = false
	return _s.state in ["alert_in", "alert"]


func _back_off(delta: float) -> bool:
	if _leg_t < 1.2:
		_p.autopilot_input = Vector2.ZERO
		return false
	_p.autopilot_input = -_toward_s(1.0)
	return (_s.state == "idle" and _leg_t > 1.5) or _leg_t > 6.0


func _dim_creep(_delta: float) -> bool:
	if _sub == 0:
		clearing.env.toggle_lantern()
		_sub = 1
	_p.autopilot_input = Vector2.ZERO if _leg_t < 0.8 else _toward_s(0.45)
	return _s.state in ["alert_in", "alert"] or _leg_t > 12.0


func _press_on(_delta: float) -> bool:
	_p.autopilot_input = _toward_s(0.7) if _s.state in ["alert_in", "alert", "flee"] else Vector2.ZERO
	if _s.state == "hidden":
		if _sub == 0:
			clearing.env.toggle_lantern()
			_sub = 1
		return _leg_t > 0.5
	return _leg_t > 14.0


# ------------------------------------------------------------------ tick
func _process(delta: float) -> void:
	if _p == null:
		return
	_t += delta
	var now := Time.get_ticks_usec()
	var ms := (now - _last_us) / 1000.0
	_last_us = now
	if _mode == "sweep":
		_sweep(ms)
		return
	if _t > 2.0 and ms < 1000.0:
		_record(ms)
	if _leg >= _legs.size():
		return
	_leg_t += delta
	var leg: Array = _legs[_leg]
	if _leg_t > 40.0:                                  # a leg that never finishes: note it and move on
		_notes.append("leg %s timed out at %s" % [leg[0], str(_p.global_position.round())])
		print("[fs8] TIMEOUT " + str(leg[0]) + " at " + str(_p.global_position.round()))
		_leg_t = 0.0
		_leg += 1
		_sub = 0
		if _leg >= _legs.size():
			_finish()
		return
	if (leg[1] as Callable).call(delta):
		_leg_log.append({"leg": leg[0], "frames": [_leg_f0, Engine.get_frames_drawn()], "t": snappedf(_t, 0.01)})
		print("[fs8] %6.1f s  %s done  (snoutroot %s)" % [_t, leg[0], _s.state])
		_leg += 1
		_leg_t = 0.0
		_sub = 0
		_leg_f0 = Engine.get_frames_drawn()
		_p.autopilot_input = Vector2.ZERO
		_p.autopilot_run = false
		if _leg >= _legs.size():
			_finish()
	if _mode == "movie":
		_shots()


func _record(ms: float) -> void:
	_frames.append(ms)
	var proc := _st1.span_ms                                # all _process callbacks of the previous frame
	_proc.append(proc)
	var vp := get_viewport().get_viewport_rid()
	_mon["n"] += 1
	_mon["draw_calls"] += Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)
	_mon["objects"] += Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME)
	_mon["lights"] += (clearing.lighting as FsLighting).uploaded.size() - 1
	_mon["cpu_ms"] += RenderingServer.viewport_get_measured_render_time_cpu(vp)
	_mon["gpu_ms"] += RenderingServer.viewport_get_measured_render_time_gpu(vp)
	_mon["tex_mb_max"] = maxf(_mon["tex_mb_max"], Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1048576.0)
	_mon["vid_mb_max"] = maxf(_mon["vid_mb_max"], Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0)
	if _frames.size() % 30 == 0:
		_mon["particles_max"] = maxi(_mon["particles_max"], _live_particles())
	if ms > 25.0:
		_spikes.append({"t": snappedf(_t, 0.01), "ms": snappedf(ms, 0.1), "leg": _legs[_leg][0] if _leg < _legs.size() else "",
			"anim": clearing.anim.state, "frame": clearing.anim.shown_frame(), "gather": _g.mode, "snout": _s.state,
			"proc_ms": snappedf(proc, 0.1), "cpu_ms": snappedf(RenderingServer.viewport_get_measured_render_time_cpu(vp), 0.1),
			"gpu_ms": snappedf(RenderingServer.viewport_get_measured_render_time_gpu(vp), 0.1)})


func _live_particles() -> int:
	## emitting CPUParticles2D (their full amount) + the scripted sparkles that are showing
	var n := 0
	for node in clearing.find_children("*", "CPUParticles2D", true, false):
		var cp := node as CPUParticles2D
		if cp.emitting and cp.is_visible_in_tree():
			n += cp.amount
	for sp in clearing.get_node("Sparkles").get_children():
		if (sp as Sprite2D).modulate.a > 0.01:
			n += 1
	return n


static func _pct_low(a: PackedFloat32Array, pct: float) -> float:
	var s := a.duplicate()
	s.sort()
	var k := maxi(1, int(s.size() * pct))
	var tot := 0.0
	for i in range(s.size() - k, s.size()):
		tot += s[i]
	return 1000.0 / (tot / k)


func _finish() -> void:
	var tot := 0.0
	for f in _frames:
		tot += f
	var n := float(_mon["n"])
	var ptot := 0.0
	var pmax := 0.0
	for p in _proc:
		ptot += p
		pmax = maxf(pmax, p)
	var worst := 0.0
	for f in _frames:
		worst = maxf(worst, f)
	var rep := {
		"tag": _tag, "stress": clearing.stress, "seconds": snappedf(tot / 1000.0, 0.1), "frames": _frames.size(),
		"avg_fps": snappedf(1000.0 * _frames.size() / tot, 0.1),
		"one_percent_low_fps": snappedf(_pct_low(_frames, 0.01), 0.1),
		"point_one_percent_low_fps": snappedf(_pct_low(_frames, 0.001), 0.1),
		"worst_frame_ms": snappedf(worst, 0.1),
		"frames_over_25ms": _spikes.size(),
		"script_ms_avg": snappedf(ptot / maxf(1, _proc.size()), 0.01), "script_ms_max": snappedf(pmax, 0.01),
		"script_ms": _proc,
		"draw_calls_avg": snappedf(_mon["draw_calls"] / n, 0.1), "objects_avg": snappedf(_mon["objects"] / n, 0.1),
		"lights_avg": snappedf(_mon["lights"] / n, 0.1),
		"render_cpu_ms_avg": snappedf(_mon["cpu_ms"] / n, 0.01), "render_gpu_ms_avg": snappedf(_mon["gpu_ms"] / n, 0.01),
		"texture_mb_max": snappedf(_mon["tex_mb_max"], 0.1), "video_mb_max": snappedf(_mon["vid_mb_max"], 0.1),
		"live_particles_max": _mon["particles_max"],
		"legs": _leg_log, "spikes": _spikes, "notes": _notes, "snoutroot_history": _s.history,
		"picks": _g.picks, "frame_ms": _frames,
	}
	var d := ProjectSettings.globalize_path("res://benchmarks")
	DirAccess.make_dir_recursive_absolute(d)
	var name := "fs8_%s%s.json" % [_mode if _mode != "bench" else "", _tag] if _mode != "bench" else "fs8_%s.json" % _tag
	FileAccess.open(d.path_join(name), FileAccess.WRITE).store_string(JSON.stringify(rep))
	var summary := rep.duplicate()
	summary.erase("frame_ms")
	summary.erase("script_ms")
	summary.erase("legs")
	summary.erase("snoutroot_history")
	summary["spikes"] = _spikes.slice(0, 12)
	print("FS8 " + JSON.stringify(summary))
	get_tree().quit()


# ------------------------------------------------------------------ movie screenshots
const SHOTS := {"look": 2.0, "pick_shrine_caps": 2.2, "run_behind_log": 1.2, "pick_willow_caps": 2.0,
	"snoutroot_back_off": 0.6, "snoutroot_dim_creep": 1.5, "walk_to_mushroom_tree": 6.0, "end": 1.0}


func _shots() -> void:
	if _leg >= _legs.size():
		return
	var name: String = _legs[_leg][0]
	if SHOTS.has(name) and not _shots_done.has(name) and _leg_t >= float(SHOTS[name]):
		_shots_done[name] = true
		var d := ProjectSettings.globalize_path("res://").path_join("../docs/slice/fs8").simplify_path()
		DirAccess.make_dir_recursive_absolute(d)
		get_viewport().get_texture().get_image().save_png(d.path_join("fs8_%02d_%s.png" % [_shots_done.size(), name]))


# ------------------------------------------------------------------ viewpoint sweep
func _setup_sweep() -> void:
	clearing.camera.follow = false
	_p.input_enabled = false
	var lim: Array = clearing.data["camera"]["limits"]
	var half := get_viewport().get_visible_rect().size / 2.0
	var x0: float = lim[0] + half.x
	var x1: float = lim[2] - half.x
	var y0: float = lim[1] + half.y
	var y1: float = lim[3] - half.y
	for j in 5:
		for i in 7:
			_cells.append(Vector2(lerpf(x0, x1, i / 6.0), lerpf(y0, y1, j / 4.0)))
	_cell = 0
	_t = 0.0


func _sweep(ms: float) -> void:
	if _cell < _cells.size():
		var c: Vector2 = _cells[_cell]
		if _t < 0.3:
			clearing.camera.position = c
			_p.global_position = c + Vector2(0, 80)       # the forager and the snoutroot in shot
			_s.global_position = c + Vector2(120, 110)
			return
		if ms < 1000.0:
			_cell_ms.append(ms)
		if _t > 1.3:
			var tot := 0.0
			for f in _cell_ms:
				tot += f
			_cells[_cell] = [c, 1000.0 * _cell_ms.size() / tot]
			_cell_ms.clear()
			_cell += 1
			_t = 0.0
		return
	if _cell == _cells.size():
		var worst := 0
		for i in _cells.size():
			if float(_cells[i][1]) < float(_cells[worst][1]):
				worst = i
		_report_cell = worst
		clearing.camera.position = _cells[worst][0]
		_p.global_position = _cells[worst][0] + Vector2(0, 80)
		_s.global_position = _cells[worst][0] + Vector2(120, 110)
		_cell += 1
		_t = 0.0
		_frames.clear()
		return
	if _t > 1.0 and ms < 1000.0:
		_frames.append(ms)
	if _t > 31.0:
		var tot := 0.0
		for f in _frames:
			tot += f
		var grid := []
		for c in _cells:
			grid.append([c[0].x, c[0].y, snappedf(c[1], 0.1)])
		var rep := {"tag": _tag, "grid": grid, "worst_cell": grid[_report_cell],
			"worst_30s_avg_fps": snappedf(1000.0 * _frames.size() / tot, 0.1),
			"worst_30s_one_percent_low_fps": snappedf(_pct_low(_frames, 0.01), 0.1)}
		var d := ProjectSettings.globalize_path("res://benchmarks")
		FileAccess.open(d.path_join("fs8_sweep_%s.json" % _tag), FileAccess.WRITE).store_string(JSON.stringify(rep, " "))
		print("FS8SWEEP " + JSON.stringify({"worst": rep["worst_cell"], "avg": rep["worst_30s_avg_fps"],
			"low1": rep["worst_30s_one_percent_low_fps"]}))
		get_tree().quit()


var _report_cell := 0
