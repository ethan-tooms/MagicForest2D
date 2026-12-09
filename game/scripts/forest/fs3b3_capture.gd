extends Node
## FS-3b-3 capture: idle, blinks, run, walk <-> run, stopping, in all 8 directions.
##   godot --path game -- --fs3b3-route [--write-movie f.avi --fixed-fps 60]   one labelled pass, then quit; writes
##       docs/slice/fs3b/fs3b3_route_log.json (movie frame range of every leg and of the stop after it, for GIFs)
##   godot --path game -- --fs3b3 [--stress] [--bench-seconds=30] [--tag=plugged]
##   godot --path game -- --fs3b3 --quick      (~35 s) a short route: walk, run, ramp, threshold jitter, a stop into an
##       8 s idle; 10 s benchmark; prints PASS / FAIL lines.  Foot slide is checked offline (check_anim.py).
##       the same route with probes, then benchmarks while it loops.  Report: game/benchmarks/fs3b3_<tag>.json
## Probes:
##   planted-boot slide per gait and direction (steady speed only; the boot offsets come from the sheet JSON)
##   walk <-> run switches on the hover legs (speed jittering 280..310 px/s around the 300 run-on threshold), with the tuned
##       hysteresis and with none (run_off = run_on), and the gait phase at every switch (heel strike = 0 or 0.5)
##   blinks: count, intervals during the long idle at the end, blinks outside idle (must be 0)
##   a run close-frame sheet: docs/slice/fs3b/fs3b3_run_frames.png (8 directions x 8 samples across a run cycle)

var clearing: Node2D

const SHOT_W := 120
const SHOT_H := 170
const DIR8 := [["s", 90.0], ["n", -90.0], ["e", 0.0], ["w", 180.0], ["se", 45.0], ["nw", -135.0], ["ne", -45.0], ["sw", 135.0]]

var _mode := "probe"
var _quick := false
var _tag := "default"
var _bench_seconds := 30.0
var _benching := false
var _legs: Array = []
var _leg := -1
var _t := 0.0
var _pausing := true
var _pause_len := 1.5
var _label: Label
var _log: Array = []
var _leg_frame0 := 0
var _pause_frame0 := 0
# probes
var _seg_boot := -1
var _seg_key := ""
var _seg_pts: Array = []
var _drift := {}                 # "walk_s" / "run_e" ... -> [slides]
var _hover := {}                 # leg name -> {switches, phases}
var _sw0 := 0
var _ph0 := 0
var _saved := {}
var _long_idle := [0.0, 0.0]     # clock window of the final long idle (blink intervals)
var _blinks_outside_idle := 0
var _blinks0 := 0
var _seen := {}                  # states seen during the probe pass
# run close frames
var _sheet: Image
var _shot_dist := 0.0
var _shot_next := 0
var _last_pos := Vector2.ZERO
# bench
var _last_us := 0
var _frames: PackedFloat32Array = []
var _gpu: PackedFloat32Array = []
var _dc := 0.0
var _skip := 0


func _ready() -> void:
	process_priority = -20
	var args := OS.get_cmdline_user_args()
	_mode = "probe" if "--fs3b3" in args else "route"
	_quick = "--quick" in args
	if _quick:
		_bench_seconds = 10.0
		_tag = "quick"
	for a in args:
		if a.begins_with("--bench-seconds="):
			_bench_seconds = float(a.get_slice("=", 1))
		elif a.begins_with("--tag="):
			_tag = a.get_slice("=", 1)
	if clearing.stress:
		_tag += "_stress"
	var t: PlayerTuning = clearing.tuning
	_saved = {"on": t.run_on_speed, "off": t.run_off_speed}
	_build_legs()
	if _mode == "probe":
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_EXCLUSIVE_FULLSCREEN)
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	else:
		var cl := CanvasLayer.new()
		cl.layer = 50
		add_child(cl)
		_label = Label.new()
		_label.position = Vector2(40, 30)
		_label.add_theme_font_size_override("font_size", 34)
		_label.add_theme_constant_override("outline_size", 8)
		_label.add_theme_color_override("font_outline_color", Color.BLACK)
		cl.add_child(_label)


func _leg_def(name: String, ang: float, dur: float, run: bool, pause: float, extra := {}) -> Dictionary:
	var d := {"name": name, "ang": ang, "dur": dur, "run": run, "pause": pause, "mag": 1.0, "hover": false,
		"ramp": false, "nohyst": false}
	d.merge(extra, true)
	return d


func _build_legs() -> void:
	_legs.clear()
	if _quick:
		_legs.append(_leg_def("walk_se", 45.0, 1.0, false, 0.45))
		_legs.append(_leg_def("run_e", 0.0, 1.0, true, 0.7))
		_legs.append(_leg_def("run_n", -90.0, 1.0, true, 0.5))
		_legs.append(_leg_def("ramp_s", 90.0, 2.6, false, 0.5, {"ramp": true}))
		_legs.append(_leg_def("hover_out", 0.0, 3.0, true, 0.5, {"hover": true}))
		_legs.append(_leg_def("stop_walk_s", 90.0, 0.9, false, 8.0))
		return
	for l in DIR8:
		_legs.append(_leg_def("walk_" + l[0], l[1], 1.3, false, 0.45))
	for l in DIR8:
		_legs.append(_leg_def("run_" + l[0], l[1], 1.1, true, 0.7))
	_legs.append(_leg_def("ramp_s", 90.0, 2.6, false, 0.6, {"ramp": true}))
	_legs.append(_leg_def("ramp_n", -90.0, 2.6, false, 0.6, {"ramp": true}))
	_legs.append(_leg_def("hover_out", 0.0, 4.0, true, 0.5, {"hover": true}))
	_legs.append(_leg_def("hover_back", 180.0, 4.0, true, 0.5, {"hover": true}))
	_legs.append(_leg_def("hover_out_nohyst", 0.0, 4.0, true, 0.5, {"hover": true, "nohyst": true}))
	_legs.append(_leg_def("hover_back_nohyst", 180.0, 4.0, true, 0.5, {"hover": true, "nohyst": true}))
	_legs.append(_leg_def("stop_walk_se", 45.0, 0.9, false, 5.0))
	_legs.append(_leg_def("stop_run_nw", -135.0, 0.9, true, 2.5))
	_legs.append(_leg_def("stop_run_e", 0.0, 0.9, true, 5.0))
	_legs.append(_leg_def("stop_walk_n", -90.0, 0.9, false, 3.0))
	_legs.append(_leg_def("stop_walk_s", 90.0, 0.9, false, 16.0))


func _process(delta: float) -> void:
	var now := Time.get_ticks_usec()
	var real_ms := (now - _last_us) / 1000.0
	_last_us = now
	if _benching and _skip > 0:
		_skip -= 1
	elif _benching:
		_frames.append(real_ms)
		_dc += Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)
		_gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid()))
	var anim: ForagerAnim = clearing.anim
	if not _benching:
		_seen[anim.state] = true
	if anim.blinks != _blinks0:
		if anim.state != "idle":
			_blinks_outside_idle += 1
		_blinks0 = anim.blinks
	_t += delta
	var p: ForestPlayer = clearing.player
	if _pausing:
		p.autopilot_input = Vector2.ZERO
		if _t > _pause_len:
			if _mode == "route" and _leg >= 0:
				_log.append({"leg": str(_legs[_leg]["name"]) + "_stop", "frames": [_pause_frame0, Engine.get_frames_drawn()]})
			_start_leg(_leg + 1)
		return
	var L: Dictionary = _legs[_leg]
	var mag: float = L["mag"]
	var run: bool = L["run"]
	if L["hover"]:
		var target := 295.0 + 15.0 * sin(TAU * 1.2 * _t)
		mag = target / p.tuning.run_speed
	if L["ramp"]:
		run = _t > 0.8 and _t < 1.8
	p.autopilot_input = Vector2.RIGHT.rotated(deg_to_rad(L["ang"])) * mag
	p.autopilot_run = run
	if not _benching:
		_probe(L)
		_close_frames(L)
	if _t > L["dur"]:
		_end_leg(L)


func _start_leg(i: int) -> void:
	if i >= _legs.size():
		_end_pass()
		return
	_leg = i
	_t = 0.0
	_pausing = false
	var L: Dictionary = _legs[i]
	var t: PlayerTuning = clearing.tuning
	t.run_off_speed = t.run_on_speed if L["nohyst"] else float(_saved["off"])
	_sw0 = clearing.anim.gait_switches
	_ph0 = clearing.anim.switch_phases.size()
	_leg_frame0 = Engine.get_frames_drawn()
	_shot_dist = 0.0
	_shot_next = 0
	_last_pos = clearing.player.global_position
	if _label:
		_label.text = "FS-3b-3  " + str(L["name"]).to_upper().replace("_", " ")


func _end_leg(L: Dictionary) -> void:
	_end_segment()
	var anim: ForagerAnim = clearing.anim
	if L["hover"] and not _benching:
		_hover[L["name"]] = {"switches": anim.gait_switches - _sw0,
			"phases": anim.switch_phases.slice(_ph0).map(func(x): return snappedf(x, 0.001))}
	if _mode == "route":
		_log.append({"leg": L["name"], "frames": [_leg_frame0, Engine.get_frames_drawn()]})
	_pausing = true
	_t = 0.0
	_pause_len = L["pause"] if not _benching else minf(L["pause"], 0.6)
	_pause_frame0 = Engine.get_frames_drawn()
	if L["name"] == "stop_walk_s" and not _benching:
		_long_idle = [anim._clock + 0.6, anim._clock + L["pause"]]
	if _label:
		_label.text = "FS-3b-3  " + str(L["name"]).to_upper().replace("_", " ") + "  -> stop / idle"


func _end_pass() -> void:
	clearing.tuning.run_off_speed = _saved["off"]
	if _mode == "route":
		var f := FileAccess.open(_out_dir().path_join("fs3b3_route_log.json"), FileAccess.WRITE)
		f.store_string(JSON.stringify({"fps": Engine.max_fps, "legs": _log}, " "))
		f.close()
		get_tree().quit()
		return
	if not _benching:
		if _sheet:
			_sheet.save_png(_out_dir().path_join("fs3b3_run_frames%s.png" % ("_stress" if clearing.stress else "")))
		_benching = true
		_skip = 3                  # don't time the frames that include the sheet save
		get_tree().create_timer(_bench_seconds).timeout.connect(_finish)
	_leg = -1
	_pausing = true
	_t = 0.0
	_pause_len = 0.5


func _out_dir() -> String:
	var d := ProjectSettings.globalize_path("res://").path_join("../docs/slice/fs3b").simplify_path()
	DirAccess.make_dir_recursive_absolute(d)
	return d


# ------------------------------------------------------------------------------------------- planted-boot slide
func _probe(L: Dictionary) -> void:
	var p: ForestPlayer = clearing.player
	var anim: ForagerAnim = clearing.anim
	var nm: String = L["name"]
	var gait := "run" if nm.begins_with("run_") else ("walk" if nm.begins_with("walk_") else "")
	var full := p.tuning.run_speed if gait == "run" else p.tuning.walk_speed
	if gait == "" or anim.state != gait or p.ground_speed() < full * 0.95:
		_end_segment()
		return
	var r: Array = anim.planted_boot_world()
	var b: int = r[0]
	if b != _seg_boot:
		_end_segment()
		_seg_boot = b
		_seg_key = gait + "_" + anim.direction
	if b >= 0:
		_seg_pts.append(r[1])


func _end_segment() -> void:
	# run contacts last ~5 frames at 60 fps (35% of a 0.24 s cycle), so 4+ samples count
	if _seg_boot >= 0 and _seg_pts.size() >= 4:
		var lo := Vector2(INF, INF)
		var hi := Vector2(-INF, -INF)
		for q: Vector2 in _seg_pts:
			lo = lo.min(q)
			hi = hi.max(q)
		if not _drift.has(_seg_key):
			_drift[_seg_key] = []
		(_drift[_seg_key] as Array).append((hi - lo).length())
	_seg_boot = -1
	_seg_pts.clear()


# ------------------------------------------------------------------------------------------- run close frames
func _close_frames(L: Dictionary) -> void:
	var nm: String = L["name"]
	if _quick or not nm.begins_with("run_") or _shot_next >= 8:
		return
	var idx := -1
	for i in DIR8.size():
		if "run_" + DIR8[i][0] == nm:
			idx = i
	var p: ForestPlayer = clearing.player
	var pos := p.global_position
	_shot_dist += Vector2(pos.x - _last_pos.x, (pos.y - _last_pos.y) / p.tuning.vertical_factor).length()
	_last_pos = pos
	if p.ground_speed() < p.tuning.run_speed * 0.95 or clearing.anim.state != "run":
		_shot_dist = 0.0
		return
	var cyc: float = clearing.anim.cycle_px()
	if _shot_dist >= cyc * (_shot_next / 8.0):
		var img := get_viewport().get_texture().get_image()
		if _sheet == null:
			_sheet = Image.create(SHOT_W * 8, SHOT_H * DIR8.size(), false, img.get_format())
			_sheet.fill(Color(0.13, 0.15, 0.2))
		var ps := get_viewport().get_canvas_transform() * pos
		var r := Rect2i(int(ps.x) - SHOT_W / 2, int(ps.y) - SHOT_H + 20, SHOT_W, SHOT_H)
		_sheet.blit_rect(img, r, Vector2i(_shot_next * SHOT_W, idx * SHOT_H))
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


func _sheet_mb() -> float:
	"""VRAM of the forager's sheets (uncompressed RGBA8 as imported 'lossless')."""
	var b := 0.0
	for c in clearing.anim.get_children():
		if c is Sprite2D:
			var ct := (c as Sprite2D).texture as CanvasTexture
			for t in [ct.diffuse_texture, ct.normal_texture, ct.specular_texture]:
				b += t.get_width() * t.get_height() * 4.0
			var g := (c as Sprite2D).get_node("Glow") as Sprite2D
			b += g.texture.get_width() * g.texture.get_height() * 4.0
	return b / 1048576.0


func _finish() -> void:
	var anim: ForagerAnim = clearing.anim
	var drift := {}
	var worst := {"walk": 0.0, "run": 0.0}
	for k: String in _drift:
		var a: Array = _drift[k]
		a.sort()
		var s := 0.0
		for v in a:
			s += v
		drift[k] = {"contacts": a.size(), "mean": snappedf(s / maxf(1.0, a.size()), 0.01), "max": snappedf(a[a.size() - 1], 0.01)}
		var g := k.get_slice("_", 0)
		worst[g] = maxf(worst[g], a[a.size() - 1])
	var iv: Array = []
	var prev := -1.0
	for bt: float in anim.blink_times:
		if bt >= _long_idle[0] and bt <= _long_idle[1]:
			if prev >= 0.0:
				iv.append(snappedf(bt - prev, 0.01))
			prev = bt
	var gt := 0.0
	for v in _gpu:
		gt += v
	var r := {
		"tag": _tag, "stress": clearing.stress,
		"route": _summary(_frames),
		"avg_gpu_ms": snappedf(gt / maxf(1.0, _gpu.size()), 0.01),
		"avg_draw_calls": snappedf(_dc / maxf(1.0, _frames.size()), 0.1),
		"planted_boot_slide_px": drift,
		"planted_boot_slide_worst_px": {"walk": snappedf(worst["walk"], 0.01), "run": snappedf(worst["run"], 0.01)},
		"hover_legs": _hover, "run_on_speed": _saved["on"], "run_off_speed": _saved["off"],
		"blinks_total": anim.blinks, "blinks_outside_idle": _blinks_outside_idle,
		"blink_intervals_long_idle_s": iv,
		"forager_textures_mb": snappedf(_sheet_mb(), 0.1),
		"video_mem_mb": snappedf(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0, 0.1),
		"texture_mem_mb": snappedf(Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1048576.0, 0.1),
		"walk_speed": clearing.tuning.walk_speed, "run_speed": clearing.tuning.run_speed,
	}
	var f := FileAccess.open(ProjectSettings.globalize_path("res://benchmarks").path_join("fs3b3_%s.json" % _tag), FileAccess.WRITE)
	f.store_string(JSON.stringify(r, "  "))
	f.close()
	print("FS3B3 ", JSON.stringify(r))
	if _quick:
		_print_verdict(r, anim)
	get_tree().quit()


func _print_verdict(r: Dictionary, anim: ForagerAnim) -> void:
	var lines: Array[String] = []
	var ok := true
	var h: Dictionary = r["hover_legs"].get("hover_out", {"switches": -1, "phases": []})
	var far := 0.0
	for p: float in anim.switch_phases:
		far = maxf(far, minf(minf(absf(p), absf(p - 0.5)), absf(p - 1.0)))
	var checks := [
		[int(h["switches"]) <= 1, "walk/run: %d switch(es) with speed jittering at the threshold (limit 1)" % h["switches"]],
		[anim.gait_switches >= 2 and far <= 0.06, "walk/run: %d switches, all within %.3f of a heel strike (limit 0.06)" % [anim.gait_switches, far]],
		[r["blinks_total"] >= 1 and r["blinks_outside_idle"] == 0, "blinks: %d while idle, %d outside idle" % [r["blinks_total"], r["blinks_outside_idle"]]],
		[_seen.size() == 4, "states reached: %s (need idle, walk, run, settle)" % ", ".join(_seen.keys())],
		[r["route"].get("avg_fps", 0.0) >= 60.0, "fps: avg %s, 1%% low %s, worst %s ms" % [r["route"].get("avg_fps"), r["route"].get("one_percent_low_fps"), r["route"].get("worst_frame_ms")]],
	]
	for c in checks:
		ok = ok and c[0]
		print(("PASS  " if c[0] else "FAIL  ") + c[1])
	print("QUICK PROBE: ALL PASS" if ok else "QUICK PROBE: FAILED")
