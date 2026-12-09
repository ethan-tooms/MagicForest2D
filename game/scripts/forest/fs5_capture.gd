extends Node
## FS-5 capture: gathering.
##   godot --path game -- --fs5 --quick        (~40 s) walks into range of each glowcap cluster and picks it empty
##       (the first pick by a press, the rest queued during the harvest; one step-in cancelled by moving). Checks the
##       highlight, the counts, the states and lights, the animation, the draw order and fps; PASS / FAIL lines.
##   godot --path game -- --fs5 [--stress] [--tag=plugged]     the same, with the report in game/benchmarks/fs5_<tag>.json
##   godot --path game -- --fs5-shots          highlight (colour + greyscale), a pick in sequence -> docs/slice/fs5/
##   godot --path game --write-movie f.avi --fixed-fps 30 -- --fs5-route     the gathering route, labelled, then quit

var clearing: Node2D

var _mode := ""
var _quick := false
var _tag := "default"
var _g: FsGathering
var _ci := 0
var _phase := "start"
var _wait := 0
var _t := 0.0
var _cancel_done := false
var _presses := 0
var _queued_picks := 0
var _harvests := 0
var _full_frames := 0
var _missing: Array = []
var _hl_frames := 0
var _hl_bad := 0
var _hl_empty := 0
var _order_checks := 0
var _order_bad := 0
var _target_empty := 0
var _pop_after_start: Array[float] = []
var _frames: PackedFloat32Array = []
var _spikes: Array = []
var _last_us := 0
var _label: Label
var _log: Array = []
var _leg_f0 := 0
# shots
var _sheet: Image
var _shot_i := 0
var _seq_want := [1, 3, 5, 7, 9, 11, 12, 15]
var _seq: Array = []


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	_quick = "--quick" in args
	for x in args:
		if x.begins_with("--tag="):
			_tag = x.get_slice("=", 1)
	if _quick:
		_tag = "quick"
	if clearing.stress:
		_tag += "_stress"
	_mode = "shots" if "--fs5-shots" in args else ("route" if "--fs5-route" in args else "probe")
	call_deferred("_setup")


func _setup() -> void:
	_g = clearing.gathering
	clearing.anim.harvest_event.connect(_on_event)
	if _mode == "probe":
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	if _mode == "route":
		var cl := CanvasLayer.new()
		cl.layer = 50
		add_child(cl)
		_label = Label.new()
		_label.position = Vector2(40, 90)
		_label.add_theme_font_size_override("font_size", 30)
		_label.add_theme_constant_override("outline_size", 8)
		_label.add_theme_color_override("font_outline_color", Color.BLACK)
		cl.add_child(_label)
	_phase = "place"


func _cap_foot(ci: int) -> Vector2:
	var caps: Array = _g.clusters[ci]["pick"]["caps"]
	var k := mini(int(_g.clusters[ci]["k"]), caps.size() - 1)
	return Vector2(caps[k]["foot"][0], caps[k]["foot"][1])


func _on_event(ev: String) -> void:
	if ev != "done":
		return
	_harvests += 1
	var shown: Array = clearing.anim.harvest_frames_shown
	var miss := []
	for f in 16:
		if not (f in shown):
			miss.append(f)
	if miss.is_empty():
		_full_frames += 1
	else:
		_missing.append(miss)


func _process(delta: float) -> void:
	if _g == null or _phase == "start":
		return
	var now := Time.get_ticks_usec()
	if _last_us > 0 and _wait == 0 and _phase != "place":     # teleport frames (camera snap) aren't gameplay
		_frames.append((now - _last_us) / 1000.0)
		if (now - _last_us) / 1000.0 > 16.0:
			_spikes.append([_phase, _g.mode, clearing.anim.state, clearing.anim.direction, clearing.anim.shown_frame(), _ci,
				_g.picks, snappedf(_t, 0.01), snappedf((now - _last_us) / 1000.0, 0.1),
				"proc", snappedf(Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0, 0.1),
				"cpu", snappedf(RenderingServer.viewport_get_measured_render_time_cpu(get_viewport().get_viewport_rid()), 0.1),
				"gpu", snappedf(RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid()), 0.1),
				"objs", Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME)])
	_last_us = now
	if _mode == "shots":
		_shots()
		return
	_observe()
	var p: ForestPlayer = clearing.player
	_t += delta
	if _wait > 0:
		_wait -= 1
		return
	match _phase:
		"place":
			if _ci >= _g.clusters.size():
				_finish()
				return
			p.global_position = _cap_foot(_ci) + Vector2(-120, 70)
			p.velocity = Vector2.ZERO
			clearing.camera.snap()
			_leg_f0 = Engine.get_frames_drawn()
			if _label:
				_label.text = "FS-5  gather " + String(_g.clusters[_ci]["key"]).replace("_", " ")
			_phase = "approach"
			_t = 0.0
			_wait = 3
		"approach":
			var to := _cap_foot(_ci) + Vector2(-10, 36) - p.global_position
			p.autopilot_input = Vector2(to.x, to.y / p.tuning.vertical_factor).normalized()
			p.autopilot_run = false
			if _g.target == _ci and (_mode == "route" or _g.in_range_t > 0.35):
				p.autopilot_input = Vector2.ZERO
				_phase = "press"
			elif _t > 6.0:
				push_error("FS5: never came into range of " + str(_g.clusters[_ci]["key"]))
				_ci += 1
				_phase = "place"
		"press":
			_presses += 1
			_g.request_pick()
			if not _cancel_done and _mode == "probe":
				_phase = "cancel"
				_wait = 2
			else:
				_phase = "picking"
		"cancel":
			# move during the step-in: it must cancel without picking
			p.autopilot_input = Vector2(1, 0)
			_wait = 6
			_phase = "cancel_check"
		"cancel_check":
			p.autopilot_input = Vector2.ZERO
			_cancel_done = true
			if _g.mode != "free" or _g.picks != 0:
				push_error("FS5: cancel failed")
			_phase = "approach"
			_t = 0.0
		"picking":
			p.autopilot_input = Vector2.ZERO
			if _g.mode == "harvest" and clearing.anim.shown_frame() >= 10 and not _g.queued and _g.remaining(_ci) >= 1:
				_g.request_pick()                    # queue the next cap of this cluster
				_queued_picks += 1
			if _g.mode == "free" and _g.remaining(_ci) == 0:
				_phase = "empty_check"
				_wait = 0
				_t = 0.0
		"empty_check":
			# standing right by an empty cluster: it must not be targeted or highlighted
			if _g.target == _ci:
				_target_empty += 1
			if _t > 0.4:
				if _mode == "route":
					_log.append({"leg": _g.clusters[_ci]["key"], "frames": [_leg_f0, Engine.get_frames_drawn()]})
				_ci += 1
				_phase = "place"


func _observe() -> void:
	var hlv: Vector4 = _g.hl_value
	if hlv.z > 0.0:
		_hl_frames += 1
		var hit := -1
		for i in _g.clusters.size():
			if (_g.clusters[i]["sprite"] as Node2D).global_position.distance_to(Vector2(hlv.x, hlv.y)) < 0.5:
				hit = i
		if hit < 0:
			_hl_bad += 1
		elif _g.remaining(hit) == 0 and hlv.z > 0.05:
			_hl_empty += 1
	if _g.mode == "harvest":
		_order_checks += 1
		var sp: Node2D = _g.clusters[_ci]["sprite"]
		if clearing.player.global_position.y <= sp.global_position.y:
			_order_bad += 1
		if clearing.anim.shown_frame() == 9 and _pop_after_start.size() < _harvests + 1:
			_pop_after_start.append(_g._clock - _g.harvest_started_at)


func _finish() -> void:
	if _mode == "route":
		var f := FileAccess.open(ProjectSettings.globalize_path("res://").path_join("../docs/slice/fs5/fs5_route_log.json").simplify_path(), FileAccess.WRITE)
		f.store_string(JSON.stringify({"legs": _log}, " "))
		f.close()
		get_tree().quit()
		return
	var s := _frames.duplicate()
	s.sort()
	var n := s.size()
	var tot := 0.0
	for v in s:
		tot += v
	var lights_left := 0.0
	for c in _g.clusters:
		lights_left += float(clearing.lighting.find(c["light"]).get("power", 0.0))
	var total := _g.total_caps()
	var pop_max := 0.0
	for v in _pop_after_start:
		pop_max = maxf(pop_max, v)
	var press_pop_max := 0.0
	for v in _g.press_to_pop:
		press_pop_max = maxf(press_pop_max, v)
	var r := {"tag": _tag, "stress": clearing.stress, "caps": total, "picks": _g.picks,
		"basket": clearing.basket.count(&"glowcap"), "harvests": _harvests, "full_frame_harvests": _full_frames,
		"missing_frames": _missing, "presses": _presses, "queued_picks": _queued_picks,
		"still_drift_px": snappedf(_g.still_drift, 0.01), "pop_after_harvest_start_s": snappedf(pop_max, 0.001),
		"press_to_pop_max_s": snappedf(press_pop_max, 0.001), "highlight_frames": _hl_frames,
		"highlight_not_on_cluster": _hl_bad, "highlight_on_empty": _hl_empty, "empty_targeted": _target_empty,
		"order_checks": _order_checks, "order_errors": _order_bad, "lights_left": snappedf(lights_left, 0.001),
		"avg_fps": snappedf(1000.0 / (tot / n), 0.1), "one_percent_low_fps": snappedf(1000.0 / s[clampi(int(n * 0.99), 0, n - 1)], 0.1),
		"worst_frame_ms": snappedf(s[n - 1], 0.01), "cancel_tested": _cancel_done, "spikes_over_16ms": _spikes}
	var f := FileAccess.open(ProjectSettings.globalize_path("res://benchmarks").path_join("fs5_%s.json" % _tag), FileAccess.WRITE)
	f.store_string(JSON.stringify(r, "  "))
	f.close()
	print("FS5 ", JSON.stringify(r))
	var checks := [
		[_g.picks == total and clearing.basket.count(&"glowcap") == total, "counts: %d picks, basket %d, %d caps" % [_g.picks, clearing.basket.count(&"glowcap"), total]],
		[lights_left < 0.001, "lights: the clusters' lights reached 0 (left %.3f)" % lights_left],
		[_harvests == total and _full_frames == _harvests, "animation: %d / %d harvests showed all 16 frames" % [_full_frames, _harvests]],
		[_g.still_drift <= 1.0, "planted: she moved %.2f px during harvests" % _g.still_drift],
		[_hl_bad == 0 and _hl_frames > 0, "highlight: on a cluster in all %d frames (never on decoration)" % _hl_frames],
		[_hl_empty == 0 and _target_empty == 0, "highlight: never on an empty cluster (%d, targeted %d)" % [_hl_empty, _target_empty]],
		[pop_max <= 0.56, "responsive: pop %.2f s after the harvest starts (step-in included: max %.2f s from the press)" % [pop_max, press_pop_max]],
		[_order_bad == 0, "draw order: she's in front of the cluster in all %d harvest frames" % _order_checks],
		[_queued_picks > 0 and _cancel_done, "input: %d picks queued during a harvest; step-in cancel tested" % _queued_picks],
		[float(r["avg_fps"]) >= 60.0, "fps: avg %s, 1%% low %s, worst %s ms" % [r["avg_fps"], r["one_percent_low_fps"], r["worst_frame_ms"]]],
	]
	var ok := true
	for c in checks:
		ok = ok and c[0]
		print(("PASS  " if c[0] else "FAIL  ") + c[1])
	print("FS5 PROBE: ALL PASS" if ok else "FS5 PROBE: FAILED")
	get_tree().quit()


# ------------------------------------------------------------------------------------------- shots
func _screen(world_pos: Vector2, img: Image) -> Vector2:
	var k := float(img.get_width()) / get_viewport().get_visible_rect().size.x
	return get_viewport().get_canvas_transform() * world_pos * k


func _grab(center: Vector2, w: int, h: int) -> Image:
	var img := get_viewport().get_texture().get_image()
	var c := _screen(center, img)
	var k := float(img.get_width()) / get_viewport().get_visible_rect().size.x
	return img.get_region(Rect2i(int(c.x - w * k / 2.0), int(c.y - h * k / 2.0), int(w * k), int(h * k)))


func _grey(img: Image) -> Image:
	var g := img.duplicate() as Image
	g.convert(Image.FORMAT_L8)
	g.convert(img.get_format())
	return g


func _shots() -> void:
	var p: ForestPlayer = clearing.player
	var out_dir := ProjectSettings.globalize_path("res://").path_join("../docs/slice/fs5").simplify_path()
	if _wait > 0:
		_wait -= 1
		return
	match _phase:
		"place":
			# each cluster in range: highlight + prompt, colour and greyscale
			if _shot_i >= _g.clusters.size():
				_phase = "seq_place"
				return
			p.global_position = _cap_foot(_shot_i) + Vector2(-46, 30)
			p.velocity = Vector2.ZERO
			clearing.camera.snap()
			_phase = "shoot"
			_wait = 50
		"shoot":
			var c: Vector2 = (_g.clusters[_shot_i]["sprite"] as Node2D).global_position + Vector2(-10, -40)
			var a := _grab(c, 420, 260)
			if _sheet == null:
				_sheet = Image.create(a.get_width() * 2, a.get_height() * _g.clusters.size(), false, a.get_format())
			_sheet.blit_rect(a, Rect2i(Vector2i.ZERO, a.get_size()), Vector2i(0, _shot_i * a.get_height()))
			var g := _grey(a)
			_sheet.blit_rect(g, Rect2i(Vector2i.ZERO, g.get_size()), Vector2i(a.get_width(), _shot_i * a.get_height()))
			_shot_i += 1
			_phase = "place"
		"seq_place":
			DirAccess.make_dir_recursive_absolute(out_dir)
			_sheet.save_png(out_dir.path_join("fs5_highlight.png"))
			_sheet = null
			p.global_position = _cap_foot(0) + Vector2(-40, 30)
			clearing.camera.snap()
			_phase = "seq_press"
			_wait = 40
		"seq_press":
			_g.request_pick()
			_phase = "seq_run"
		"seq_run":
			if _g.mode == "harvest":
				var f: int = clearing.anim.shown_frame()
				if not _seq_want.is_empty() and f >= _seq_want[0]:
					_seq.append(_grab(p.global_position + Vector2(0, -60), 200, 190))
					_seq_want.pop_front()
			elif _seq.size() > 0 and _g.mode == "free":
				var w: int = _seq[0].get_width()
				var h: int = _seq[0].get_height()
				var sh := Image.create(w * _seq.size(), h, false, _seq[0].get_format())
				for i in _seq.size():
					sh.blit_rect(_seq[i], Rect2i(Vector2i.ZERO, _seq[i].get_size()), Vector2i(i * w, 0))
				sh.save_png(out_dir.path_join("fs5_pick_sequence.png"))
				print("FS5 shots -> ", out_dir)
				get_tree().quit()
