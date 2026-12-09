extends Node
## Records frame times during an automated benchmark run, saves a screenshot
## and a JSON report to game/benchmarks/, then quits.

const WARMUP_SEC := 3.0
const MEASURE_SEC := 20.0
const SCREENSHOT_TIMES := [4.0, 8.0, 12.0, 16.0]

var tier_name := ""
var tier: Dictionary
var shadow_light_count := 0

var _elapsed := 0.0
var _frame_ms: PackedFloat32Array = []
var _draw_calls: PackedFloat32Array = []
var _shots_taken := 0


func _process(delta: float) -> void:
	_elapsed += delta
	if _elapsed < WARMUP_SEC:
		return
	_frame_ms.append(delta * 1000.0)
	_draw_calls.append(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))
	if _shots_taken < SCREENSHOT_TIMES.size() and _elapsed >= WARMUP_SEC + SCREENSHOT_TIMES[_shots_taken]:
		_shots_taken += 1
		_save_screenshot()
	if _elapsed >= WARMUP_SEC + MEASURE_SEC:
		_finish()


func _out_dir() -> String:
	var dir := ProjectSettings.globalize_path("res://benchmarks")
	DirAccess.make_dir_recursive_absolute(dir)
	return dir


func _tag() -> String:
	return "%s_%s" % [RenderingServer.get_current_rendering_method(), tier_name]


func _save_screenshot() -> void:
	# The root viewport texture is the 640x360 internal frame (before integer upscaling).
	var img := get_viewport().get_texture().get_image()
	img.save_png(_out_dir().path_join("shot_%s_%d.png" % [_tag(), _shots_taken]))


func _finish() -> void:
	var sorted := _frame_ms.duplicate()
	sorted.sort()
	var n := sorted.size()
	var total := 0.0
	for ms in sorted:
		total += ms
	var avg_ms := total / n
	var p99_ms: float = sorted[clampi(int(n * 0.99), 0, n - 1)]
	var worst_ms: float = sorted[n - 1]
	var over_16_7 := 0
	for ms in sorted:
		if ms > 16.7:
			over_16_7 += 1
	var dc := 0.0
	for d in _draw_calls:
		dc += d

	var report := {
		"renderer": RenderingServer.get_current_rendering_method(),
		"video_adapter": RenderingServer.get_video_adapter_name(),
		"driver_version": RenderingServer.get_video_adapter_api_version(),
		"tier": tier_name,
		"tier_config": tier,
		"shadow_lights_actual": shadow_light_count,
		"window_size": DisplayServer.window_get_size(),
		"internal_size": get_viewport().get_visible_rect().size,
		"frames_measured": n,
		"avg_fps": snappedf(1000.0 / avg_ms, 0.1),
		"one_percent_low_fps": snappedf(1000.0 / p99_ms, 0.1),
		"worst_frame_ms": snappedf(worst_ms, 0.01),
		"pct_frames_over_16_7ms": snappedf(100.0 * over_16_7 / n, 0.01),
		"avg_draw_calls": snappedf(dc / _draw_calls.size(), 0.1),
		"video_mem_mb": snappedf(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0, 0.1),
	}
	var f := FileAccess.open(_out_dir().path_join("result_%s.json" % _tag()), FileAccess.WRITE)
	f.store_string(JSON.stringify(report, "  "))
	f.close()
	print("BENCHMARK ", JSON.stringify(report))
	get_tree().quit()
