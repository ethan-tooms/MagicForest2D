extends Node
## FS-3b-2 capture: the walk in all 8 directions.
##   godot --path game -- --fs3b-route [--write-movie f.avi --fixed-fps 60]   one labelled pass, then quit; writes
##       docs/slice/fs3b/fs3b2_route_log.json (movie frame range of every leg, for cutting per-direction GIFs)
##   godot --path game -- --fs3b-walk [--stress] [--bench-seconds=30] [--tag=plugged]
##       the same route with probes: planted-boot slide per direction (steady walking only), direction changes on two
##       wobbling legs along a sector edge (with the tuned hysteresis, then with none), a close-frame sheet
##       (docs/slice/fs3b/fs3b2_close_frames.png: 8 directions x 8 samples across a cycle), then benchmarks while the
##       route loops.  Report: game/benchmarks/fs3b2_<tag>.json
## Route, from the start point: out-and-back legs S/N, E/W, SE/NW, NE/SW (1.3 s each), then the edge legs: input at
## 22.5 degrees (between E and SE) wobbling +-6 degrees at 2.5 Hz like a stick, out and back.

var clearing: Node2D

const LEG_S := 1.3
const EDGE_S := 2.2
const PAUSE_S := 0.45
const LEGS := [["s", 90.0], ["n", -90.0], ["e", 0.0], ["w", 180.0], ["se", 45.0], ["nw", -135.0], ["ne", -45.0], ["sw", 135.0]]
const SHOT_W := 120
const SHOT_H := 170

var _mode := "walk"
var _tag := "default"
var _bench_seconds := 30.0
var _benching := false
var _legs: Array = []
var _leg := -1
var _t := 0.0
var _pausing := true
var _label: Label
var _log: Array = []
var _leg_frame0 := 0
# probes
var _seg_boot := -1
var _seg_pts: Array = []
var _drift := {}                 # direction -> [slides]
var _edge := {}                  # leg name -> turns
var _turns0 := 0
var _hyst_saved := 10.0
# close frames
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
	_mode = "walk" if "--fs3b-walk" in args else "route"
	for a in args:
		if a.begins_with("--bench-seconds="):
			_bench_seconds = float(a.get_slice("=", 1))
		elif a.begins_with("--tag="):
			_tag = a.get_slice("=", 1)
	if clearing.stress:
		_tag += "_stress"
	_hyst_saved = clearing.tuning.turn_hysteresis_deg
	_build_legs()
	if _mode == "walk":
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


func _build_legs() -> void:
	_legs.clear()
	for l in LEGS:
		_legs.append({"name": l[0], "ang": l[1], "dur": LEG_S, "wobble": false, "hyst": _hyst_saved})
	_legs.append({"name": "edge_out", "ang": 22.5, "dur": EDGE_S, "wobble": true, "hyst": _hyst_saved})
	_legs.append({"name": "edge_back", "ang": 202.5, "dur": EDGE_S, "wobble": true, "hyst": _hyst_saved})
	_legs.append({"name": "edge_out_nohyst", "ang": 22.5, "dur": EDGE_S, "wobble": true, "hyst": 0.0})
	_legs.append({"name": "edge_back_nohyst", "ang": 202.5, "dur": EDGE_S, "wobble": true, "hyst": 0.0})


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
	_t += delta
	var p: ForestPlayer = clearing.player
	if _pausing:
		p.autopilot_input = Vector2.ZERO
		if _t > (1.5 if _leg < 0 else PAUSE_S):
			_start_leg(_leg + 1)
		return
	var L: Dictionary = _legs[_leg]
	var ang: float = L["ang"]
	if L["wobble"]:
		ang += 6.0 * sin(TAU * 2.5 * _t)
	p.autopilot_input = Vector2.RIGHT.rotated(deg_to_rad(ang))
	p.autopilot_run = false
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
	clearing.tuning.turn_hysteresis_deg = L["hyst"]
	_turns0 = clearing.anim.turns
	_leg_frame0 = Engine.get_frames_drawn()
	_shot_dist = 0.0
	_shot_next = 0
	_last_pos = clearing.player.global_position
	if _label:
		_label.text = "FS-3b-2  walk  " + str(L["name"]).to_upper().replace("_", " ")


func _end_leg(L: Dictionary) -> void:
	_end_segment()
	if str(L["name"]).begins_with("edge") and not _benching:
		# the first turn into the leg's direction is expected; count the rest
		_edge[L["name"]] = clearing.anim.turns - _turns0
	if _mode == "route":
		_log.append({"leg": L["name"], "frames": [_leg_frame0, Engine.get_frames_drawn()]})
	_pausing = true
	_t = 0.0


func _end_pass() -> void:
	clearing.tuning.turn_hysteresis_deg = _hyst_saved
	if _mode == "route":
		var f := FileAccess.open(_out_dir().path_join("fs3b2_route_log.json"), FileAccess.WRITE)
		f.store_string(JSON.stringify({"fps": Engine.max_fps, "legs": _log}, " "))
		f.close()
		get_tree().quit()
		return
	if not _benching:
		if _sheet:
			_sheet.save_png(_out_dir().path_join("fs3b2_close_frames%s.png" % ("_stress" if clearing.stress else "")))
		_benching = true
		_skip = 3                  # don't time the frames that include the sheet save
		get_tree().create_timer(_bench_seconds).timeout.connect(_finish)
	_leg = -1
	_pausing = true
	_t = 1.0


func _out_dir() -> String:
	var d := ProjectSettings.globalize_path("res://").path_join("../docs/slice/fs3b").simplify_path()
	DirAccess.make_dir_recursive_absolute(d)
	return d


# ------------------------------------------------------------------------------------------- planted-boot slide
func _probe(L: Dictionary) -> void:
	var p: ForestPlayer = clearing.player
	if str(L["name"]).begins_with("edge") or p.ground_speed() < p.tuning.walk_speed * 0.95:
		_end_segment()
		return
	var r: Array = clearing.anim.planted_boot_world()
	var b: int = r[0]
	if b != _seg_boot:
		_end_segment()
		_seg_boot = b
	if b >= 0:
		_seg_pts.append(r[1])


func _end_segment() -> void:
	if _seg_boot >= 0 and _seg_pts.size() > 6:
		var lo := Vector2(INF, INF)
		var hi := Vector2(-INF, -INF)
		for q: Vector2 in _seg_pts:
			lo = lo.min(q)
			hi = hi.max(q)
		var key: String = clearing.anim.direction
		if not _drift.has(key):
			_drift[key] = []
		(_drift[key] as Array).append((hi - lo).length())
	_seg_boot = -1
	_seg_pts.clear()


# ------------------------------------------------------------------------------------------- close frames
func _close_frames(L: Dictionary) -> void:
	var idx := -1
	for i in LEGS.size():
		if LEGS[i][0] == L["name"]:
			idx = i
	if idx < 0 or _shot_next >= 8:
		return
	var p: ForestPlayer = clearing.player
	var pos := p.global_position
	_shot_dist += Vector2(pos.x - _last_pos.x, (pos.y - _last_pos.y) / p.tuning.vertical_factor).length()
	_last_pos = pos
	if p.ground_speed() < p.tuning.walk_speed * 0.95:
		return
	var cyc: float = clearing.anim.cycle_px()
	if _shot_dist >= cyc * (1.0 + _shot_next / 8.0):
		var img := get_viewport().get_texture().get_image()
		if _sheet == null:
			_sheet = Image.create(SHOT_W * 8, SHOT_H * LEGS.size(), false, img.get_format())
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
	"""VRAM of the walk + still textures (uncompressed RGBA8 / RGB8 as imported 'lossless')."""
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
	var drift := {}
	var worst := 0.0
	for k in _drift:
		var a: Array = _drift[k]
		a.sort()
		var s := 0.0
		for v in a:
			s += v
		drift[k] = {"contacts": a.size(), "mean": snappedf(s / maxf(1.0, a.size()), 0.01), "max": snappedf(a[a.size() - 1], 0.01)}
		worst = maxf(worst, a[a.size() - 1])
	var gt := 0.0
	for v in _gpu:
		gt += v
	var r := {
		"tag": _tag, "stress": clearing.stress,
		"walking": _summary(_frames),
		"avg_gpu_ms": snappedf(gt / maxf(1.0, _gpu.size()), 0.01),
		"avg_draw_calls": snappedf(_dc / maxf(1.0, _frames.size()), 0.1),
		"planted_boot_slide_px": drift, "planted_boot_slide_worst_px": snappedf(worst, 0.01),
		"edge_leg_turns": _edge, "turn_hysteresis_deg": _hyst_saved,
		"forager_textures_mb": snappedf(_sheet_mb(), 0.1),
		"video_mem_mb": snappedf(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0, 0.1),
		"texture_mem_mb": snappedf(Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1048576.0, 0.1),
		"walk_speed": clearing.tuning.walk_speed,
	}
	var f := FileAccess.open(ProjectSettings.globalize_path("res://benchmarks").path_join("fs3b2_%s.json" % _tag), FileAccess.WRITE)
	f.store_string(JSON.stringify(r, "  "))
	f.close()
	print("FS3B2 ", JSON.stringify(r))
	get_tree().quit()
