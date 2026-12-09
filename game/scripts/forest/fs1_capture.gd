extends Node
## FS-1 automated capture + benchmark (run from the command line; quits when done).
##   godot --path game -- --fs1-capture [--stress] [--bench-seconds=60] [--tag=plugged]
## 1. screenshots: VF-B framing, four panned views of the larger plate, the F3 overlay
## 2. benchmark (vsync off): half at VF-B's framing, half while the camera sweeps the whole plate
## 3. cost breakdown: short runs at VF-B's framing with one layer group switched off at a time
## Outputs: docs/slice/fs1/*.png and game/benchmarks/fs1_<tag>.json

var clearing: Node2D

const SETTLE := 2.5
const SEGMENT := 8.0

var _t := 0.0
var _stage := "settle"
var _bench_seconds := 60.0
var _tag := "default"
var _frames: PackedFloat32Array = []
var _frames_static: PackedFloat32Array = []
var _frames_pan: PackedFloat32Array = []
var _draw_calls := 0.0
var _gpu_ms: PackedFloat32Array = []
var _cpu_ms: PackedFloat32Array = []
var _shots: Array = []
var _segments: Array = []
var _seg_i := 0
var _seg_frames: PackedFloat32Array = []
var _report := {}


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--bench-seconds="):
			_bench_seconds = float(a.get_slice("=", 1))
		elif a.begins_with("--tag="):
			_tag = a.get_slice("=", 1)
	if clearing.stress:
		_tag += "_stress"
	clearing.camera.follow = false   # FS-1 capture drives the camera itself
	DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_EXCLUSIVE_FULLSCREEN)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	var lim: Array = clearing.data["camera"]["limits"]
	var half := Vector2(960, 540)
	var c0: Vector2 = Vector2(clearing.data["camera"]["center"][0], clearing.data["camera"]["center"][1])
	_shots = [
		["fs1_godot", c0, false],
		["fs1_pan_left", Vector2(lim[0] + half.x, c0.y), false],
		["fs1_pan_right", Vector2(lim[2] - half.x, c0.y), false],
		["fs1_pan_up", Vector2(c0.x, lim[1] + half.y), false],
		["fs1_pan_down", Vector2(c0.x, lim[3] - half.y), false],
		["fs1_overlay", c0, true],
	]
	_segments = ["all", "no_lights", "no_glow_fx", "no_screen_layers", "no_world_sprites", "ground_only"]


func _out_dir() -> String:
	var d := ProjectSettings.globalize_path("res://").path_join("../docs/slice/fs1").simplify_path()
	DirAccess.make_dir_recursive_absolute(d)
	return d


func _shot(name: String) -> void:
	var img := get_viewport().get_texture().get_image()
	img.save_png(_out_dir().path_join(name + ("_stress" if clearing.stress else "") + ".png"))


func _process(delta: float) -> void:
	_t += delta
	match _stage:
		"settle":
			if _t > SETTLE:
				_stage = "shots"
				_t = 0.0
				_apply_shot(0)
		"shots":
			# hold each view for 0.4 s so the frame is fully drawn, then save it
			var i := int(_t / 0.4)
			if i >= 1 and _shots.size() > 0:
				var s: Array = _shots.pop_front()
				_shot(s[0])
				clearing.get_node("Debug").get_child(-1).visible = false
				_t = 0.0
				if _shots.is_empty():
					clearing.reset_camera()
					_stage = "bench"
				else:
					_apply_shot(0)
		"bench":
			_frames.append(delta * 1000.0)
			_draw_calls += Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)
			var vp := get_viewport().get_viewport_rid()
			_gpu_ms.append(RenderingServer.viewport_get_measured_render_time_gpu(vp))
			_cpu_ms.append(RenderingServer.viewport_get_measured_render_time_cpu(vp))
			if _t < _bench_seconds * 0.5:
				_frames_static.append(delta * 1000.0)
			else:
				_frames_pan.append(delta * 1000.0)
				# slow sweep across the whole plate (worst and typical views)
				var lim: Array = clearing.data["camera"]["limits"]
				var u := (_t - _bench_seconds * 0.5) / (_bench_seconds * 0.5)
				var cx := lerpf(lim[0] + 960.0, lim[2] - 960.0, 0.5 + 0.5 * sin(u * TAU))
				var cy := lerpf(lim[1] + 540.0, lim[3] - 540.0, 0.5 + 0.5 * sin(u * TAU * 2.0 + 0.7))
				clearing.camera.position = Vector2(cx, cy)
			if _t >= _bench_seconds:
				_report["main"] = _summary(_frames)
				_report["main"]["avg_draw_calls"] = snappedf(_draw_calls / _frames.size(), 0.1)
				_report["main"]["avg_gpu_ms"] = snappedf(_avg(_gpu_ms), 0.01)
				_report["main"]["avg_cpu_render_ms"] = snappedf(_avg(_cpu_ms), 0.01)
				_report["static_framing"] = _summary(_frames_static)
				_report["camera_sweep"] = _summary(_frames_pan)
				clearing.reset_camera()
				_stage = "segments"
				_t = 0.0
				_set_segment(_segments[0])
		"segments":
			if _t > 1.0:
				_seg_frames.append(delta * 1000.0)
			if _t > SEGMENT:
				_report["breakdown_" + _segments[_seg_i]] = _summary(_seg_frames)
				_seg_frames = []
				_seg_i += 1
				_t = 0.0
				if _seg_i >= _segments.size():
					_set_segment("all")
					_finish()
				else:
					_set_segment(_segments[_seg_i])


func _apply_shot(_i: int) -> void:
	var s: Array = _shots[0]
	clearing.camera.position = s[1]
	clearing.camera.reset_smoothing()
	var stats: Label = clearing.get_node("Debug").get_child(-1)
	stats.visible = s[2]


func _set_segment(seg: String) -> void:
	var all_on := seg == "all"
	RenderingServer.global_shader_parameter_set("fs_light_count", 0 if seg in ["no_lights"] else clearing.lighting.light_count())
	clearing.lighting.set_process(seg != "no_lights")
	var fx_on := all_on or not (seg in ["no_glow_fx", "ground_only"])
	for n in ["Sparkles", "MoonShafts", "GroundGlow"]:
		var node := clearing.get_node_or_null(n)
		if node:
			node.visible = fx_on
	for sp in clearing.world.get_children():
		var g: Node = sp.get_node_or_null("Glow")
		if g:
			g.visible = fx_on
	RenderingServer.global_shader_parameter_set("fs_mist_layers", (2 if clearing.stress else 1) if fx_on else 0)
	for n in ["ScreenAtmosphere", "ScreenFinish"]:
		clearing.get_node(n).visible = all_on or not (seg in ["no_screen_layers", "ground_only"])
	clearing.get_node("World").visible = all_on or not (seg in ["no_world_sprites", "ground_only"])
	clearing.get_node("ActorShadows").visible = clearing.get_node("World").visible


func _avg(a: PackedFloat32Array) -> float:
	var t := 0.0
	for v in a:
		t += v
	return t / maxf(1.0, a.size())


func _summary(a: PackedFloat32Array) -> Dictionary:
	var s := a.duplicate()
	s.sort()
	var n := s.size()
	if n == 0:
		return {}
	var avg := _avg(s)
	var over := 0
	for v in s:
		if v > 16.7:
			over += 1
	return {
		"frames": n,
		"avg_fps": snappedf(1000.0 / avg, 0.1),
		"avg_frame_ms": snappedf(avg, 0.01),
		"one_percent_low_fps": snappedf(1000.0 / s[clampi(int(n * 0.99), 0, n - 1)], 0.1),
		"worst_frame_ms": snappedf(s[n - 1], 0.01),
		"pct_frames_over_16_7ms": snappedf(100.0 * over / n, 0.01),
	}


func _finish() -> void:
	_report["tag"] = _tag
	_report["stress"] = clearing.stress
	_report["renderer"] = RenderingServer.get_current_rendering_method()
	_report["video_adapter"] = RenderingServer.get_video_adapter_name()
	_report["driver"] = RenderingServer.get_video_adapter_api_version()
	_report["window_size"] = str(DisplayServer.window_get_size())
	_report["video_mem_mb"] = snappedf(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0, 0.1)
	_report["texture_mem_mb"] = snappedf(Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1048576.0, 0.1)
	_report["lights"] = clearing.lighting.light_count()
	_report["counts"] = clearing._counts
	_report["bench_seconds"] = _bench_seconds
	var dir := ProjectSettings.globalize_path("res://benchmarks")
	DirAccess.make_dir_recursive_absolute(dir)
	var f := FileAccess.open(dir.path_join("fs1_%s.json" % _tag), FileAccess.WRITE)
	f.store_string(JSON.stringify(_report, "  "))
	f.close()
	print("FS1 ", JSON.stringify(_report))
	get_tree().quit()
