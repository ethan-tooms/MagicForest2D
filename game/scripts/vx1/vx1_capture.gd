extends Node
## Automated capture for a VX-1 prototype:
## 1. screenshot with lantern on, 2. lantern dimmed, 3. enlarged crop around the
## focus area, 4. a 12-second frame-time benchmark while the player auto-walks.
## Outputs go to <repo>/docs/vx1/<proto>/. Then quits.
##
## A prototype scene must provide:
##   set_lantern_dimmed(bool), set_autopilot(bool), get_focus_rect() -> Rect2 (viewport px)

const SETTLE_SEC := 3.0
const MEASURE_SEC := 12.0

var proto_key := ""
var target: Node

var _t := 0.0
var _stage := 0
var _frames: PackedFloat32Array = []


func _ready() -> void:
	DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)


func _out_dir() -> String:
	var dir := ProjectSettings.globalize_path("res://").path_join("../docs/vx1").path_join(proto_key).simplify_path()
	DirAccess.make_dir_recursive_absolute(dir)
	return dir


func _renderer() -> String:
	return RenderingServer.get_current_rendering_method()


func _shot(name: String) -> Image:
	var img := get_viewport().get_texture().get_image()
	img.save_png(_out_dir().path_join("%s_%s.png" % [name, _renderer()]))
	return img


func _process(delta: float) -> void:
	_t += delta
	if not is_instance_valid(target) or not target.has_method("get_focus_rect"):
		if _t > 5.0:
			push_error("VX1 capture: prototype failed to load; quitting.")
			get_tree().quit(1)
		return
	match _stage:
		0:
			if _t > SETTLE_SEC:
				var img := _shot("lantern_on")
				var r: Rect2 = target.get_focus_rect()
				var crop := img.get_region(Rect2i(r))
				crop.resize(crop.get_width() * 2, crop.get_height() * 2, Image.INTERPOLATE_NEAREST)
				crop.save_png(_out_dir().path_join("enlarged_x2_%s.png" % _renderer()))
				target.set_lantern_dimmed(true)
				_t = 0.0
				_stage = 1
		1:
			if _t > 1.5:
				_shot("lantern_dimmed")
				target.set_lantern_dimmed(false)
				target.set_autopilot(true)
				_t = 0.0
				_stage = 2
		2:
			if _t > 1.0:
				_frames.append(delta * 1000.0)
			if _t > 1.0 + MEASURE_SEC:
				_finish()
				_stage = 3


func _finish() -> void:
	var s := _frames.duplicate()
	s.sort()
	var n := s.size()
	var total := 0.0
	for v in s:
		total += v
	var over := 0
	for v in s:
		if v > 16.7:
			over += 1
	var report := {
		"prototype": proto_key,
		"renderer": _renderer(),
		"adapter": RenderingServer.get_video_adapter_name(),
		"window": DisplayServer.window_get_size(),
		"avg_fps": snappedf(1000.0 / (total / n), 0.1),
		"one_percent_low_fps": snappedf(1000.0 / s[clampi(int(n * 0.99), 0, n - 1)], 0.1),
		"pct_frames_over_16_7ms": snappedf(100.0 * over / n, 0.01),
		"worst_frame_ms": snappedf(s[n - 1], 0.01),
		"video_mem_mb": snappedf(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0, 0.1),
		"draw_calls_last_frame": Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
	}
	var f := FileAccess.open(_out_dir().path_join("bench_%s.json" % _renderer()), FileAccess.WRITE)
	f.store_string(JSON.stringify(report, "  "))
	f.close()
	print("VX1 ", JSON.stringify(report))
	get_tree().quit()
