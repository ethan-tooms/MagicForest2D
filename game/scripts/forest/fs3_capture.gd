extends Node
## FS-3a automated capture: the front walk cycle, method A (rendered frames) vs B (cut-out).
##   godot --path game -- --fs3-route                         A pass then B pass with a label, then quit (--write-movie)
##   godot --path game -- --fs3-capture --anim=a|b [--stress] [--bench-seconds=30] [--tag=plugged]
##       walks north, then south toward the camera (the direction the front view is made for):
##       measures planted-boot drift against the ground, saves 8 close frames across one cycle, then benchmarks
##       while the route loops.  Outputs docs/slice/fs3a/* and game/benchmarks/fs3a_<anim>_<tag>.json

var clearing: Node2D

const NORTH := Vector2(0, -230)
const SOUTH := Vector2(0, 320)
const ARRIVE := 12.0

var _mode := "capture"
var _anim := "a"
var _stage := "warm"
var _t := 0.0
var _tag := "default"
var _bench_seconds := 30.0
var _benching := false
var _route_passes: Array = ["a", "b"]
var _label: Label
var _last_us := 0
var _frames: PackedFloat32Array = []
var _gpu: PackedFloat32Array = []
var _dc := 0.0
# foot-slide probe
var _seg_boot := -1
var _seg_min := INF
var _seg_max := -INF
var _seg_frames := 0
var _drifts: PackedFloat32Array = []
# close frames
var _shot_next := 0
var _shot_dist := 0.0
var _last_pos := Vector2.ZERO


func _ready() -> void:
	process_priority = -20
	var args := OS.get_cmdline_user_args()
	_mode = "capture" if "--fs3-capture" in args else "route"
	for a in args:
		if a.begins_with("--anim="):
			_anim = a.get_slice("=", 1)
		elif a.begins_with("--bench-seconds="):
			_bench_seconds = float(a.get_slice("=", 1))
		elif a.begins_with("--tag="):
			_tag = a.get_slice("=", 1)
	if clearing.stress:
		_tag += "_stress"
	if _mode == "capture":
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_EXCLUSIVE_FULLSCREEN)
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	else:
		_anim = _route_passes[0]
		var cl := CanvasLayer.new()
		cl.layer = 50
		add_child(cl)
		_label = Label.new()
		_label.position = Vector2(40, 30)
		_label.add_theme_font_size_override("font_size", 34)
		_label.add_theme_constant_override("outline_size", 8)
		_label.add_theme_color_override("font_outline_color", Color.BLACK)
		cl.add_child(_label)
	clearing.anim.set_mode(_anim)
	_update_label()


func _update_label() -> void:
	if _label:
		_label.text = "FS-3a  " + ("A  rendered frames" if _anim == "a" else "B  cut-out")


func _out_dir() -> String:
	var d := ProjectSettings.globalize_path("res://").path_join("../docs/slice/fs3a").simplify_path()
	DirAccess.make_dir_recursive_absolute(d)
	return d


func _steer(goal: Vector2) -> float:
	var p: ForestPlayer = clearing.player
	var diff := goal - p.global_position
	var g := Vector2(diff.x, diff.y / p.tuning.vertical_factor)
	p.autopilot_input = g.normalized() if g.length() > 1.0 else Vector2.ZERO
	p.autopilot_run = false
	return diff.length()


func _process(delta: float) -> void:
	_t += delta
	var now := Time.get_ticks_usec()
	var real_ms := (now - _last_us) / 1000.0
	_last_us = now
	var p: ForestPlayer = clearing.player
	if _benching:
		_frames.append(real_ms)
		_dc += Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)
		_gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid()))
	match _stage:
		"warm":
			p.autopilot_input = Vector2.ZERO
			if _t > 1.5:
				_next("north")
		"north":
			if _steer(NORTH) < ARRIVE or _t > 8.0:
				_next("pause")
		"pause":
			p.autopilot_input = Vector2.ZERO
			if _t > 0.6:
				_next("south")
				_last_pos = p.global_position
				_shot_dist = 0.0
				_shot_next = 0
		"south":
			var d := _steer(SOUTH)
			_probe()
			_close_frames()
			if d < ARRIVE or _t > 12.0:
				_end_segment()
				_next("end")
		"end":
			p.autopilot_input = Vector2.ZERO
			if _t > 0.6:
				_end_pass()


func _next(s: String) -> void:
	_stage = s
	_t = 0.0


func _end_pass() -> void:
	if _mode == "route":
		_route_passes.pop_front()
		if _route_passes.is_empty():
			get_tree().quit()
			return
		_anim = _route_passes[0]
		clearing.anim.set_mode(_anim)
		_update_label()
		_next("north")
		return
	if not _benching:
		_benching = true
		get_tree().create_timer(_bench_seconds).timeout.connect(_finish)
	_next("north")


# ------------------------------------------------------------------------------------------- planted-boot drift
func _probe() -> void:
	if _benching or clearing.player.ground_speed() < clearing.player.tuning.walk_speed * 0.95:
		_end_segment()          # only judge steady walking (not the speed-up)
		return
	var r: Array = clearing.anim.planted_boot_world_y()
	var b: int = r[0]
	if b != _seg_boot:
		_end_segment()
		_seg_boot = b
	if b < 0:
		return
	var y: float = r[1]
	_seg_min = minf(_seg_min, y)
	_seg_max = maxf(_seg_max, y)
	_seg_frames += 1


func _end_segment() -> void:
	if _seg_boot >= 0 and _seg_frames > 6:
		_drifts.append(_seg_max - _seg_min)
	_seg_boot = -1
	_seg_min = INF
	_seg_max = -INF
	_seg_frames = 0


# ------------------------------------------------------------------------------------------- 8 frames across a cycle
func _close_frames() -> void:
	if _mode != "capture" or _benching:
		return
	var p: ForestPlayer = clearing.player
	var pos := p.global_position
	_shot_dist += Vector2(pos.x - _last_pos.x, (pos.y - _last_pos.y) / p.tuning.vertical_factor).length()
	_last_pos = pos
	if p.ground_speed() < p.tuning.walk_speed * 0.95 or _shot_next >= 8:
		return
	var cyc: float = clearing.anim._cycle_px
	if _shot_dist >= cyc * (2.0 + _shot_next / 8.0):
		var img := get_viewport().get_texture().get_image()
		var ps := get_viewport().get_canvas_transform() * pos
		var r := Rect2i(int(ps.x) - 90, int(ps.y) - 170, 180, 200)
		img.get_region(r).save_png(_out_dir().path_join("fs3a_%s_close_%d%s.png" % [_anim, _shot_next, "_stress" if clearing.stress else ""]))
		if _shot_next == 0:
			img.save_png(_out_dir().path_join("fs3a_%s_full%s.png" % [_anim, "_stress" if clearing.stress else ""]))
		_shot_next += 1


# ------------------------------------------------------------------------------------------- report
func _summary(a: PackedFloat32Array) -> Dictionary:
	var s := a.duplicate()
	s.sort()
	var n := s.size()
	if n == 0:
		return {}
	var tot := 0.0
	for v in s:
		tot += v
	var avg := tot / n
	return {"frames": n, "avg_fps": snappedf(1000.0 / avg, 0.1), "avg_frame_ms": snappedf(avg, 0.01),
		"one_percent_low_fps": snappedf(1000.0 / s[clampi(int(n * 0.99), 0, n - 1)], 0.1),
		"worst_frame_ms": snappedf(s[n - 1], 0.01)}


func _finish() -> void:
	var d := _drifts.duplicate()
	d.sort()
	var dsum := 0.0
	for v in d:
		dsum += v
	var gt := 0.0
	for v in _gpu:
		gt += v
	var r := {
		"tag": _tag, "anim": _anim, "stress": clearing.stress,
		"walking": _summary(_frames),
		"avg_gpu_ms": snappedf(gt / maxf(1.0, _gpu.size()), 0.01),
		"avg_draw_calls": snappedf(_dc / maxf(1.0, _frames.size()), 0.1),
		"planted_boot_drift_px": {"contacts": d.size(), "mean": snappedf(dsum / maxf(1.0, d.size()), 0.01),
			"max": snappedf(d[d.size() - 1] if d.size() > 0 else 0.0, 0.01)},
		"video_mem_mb": snappedf(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0, 0.1),
		"texture_mem_mb": snappedf(Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1048576.0, 0.1),
		"walk_speed": clearing.tuning.walk_speed,
	}
	var f := FileAccess.open(ProjectSettings.globalize_path("res://benchmarks").path_join("fs3a_%s_%s.json" % [_anim, _tag]), FileAccess.WRITE)
	f.store_string(JSON.stringify(r, "  "))
	f.close()
	print("FS3A ", JSON.stringify(r))
	get_tree().quit()
