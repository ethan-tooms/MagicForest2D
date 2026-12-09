extends Node
## FS-4 capture: depth sorting & occlusion.
##   godot --path game -- --fs4-shots          stills: the forager placed behind / beside each tall prop and along the
##       log, occlusion on and off side by side -> docs/slice/fs4/fs4_shots.png
##   godot --path game -- --fs4 --quick        (~40 s) circles round the log, willow, mushroom tree, shrine and pale tree
##       with the sorting probe; 10 s fps check; PASS / FAIL lines
##   godot --path game -- --fs4 [--stress] [--bench-seconds=30] [--tag=plugged]   circles round every prop she can
##       reach, the sorting probe, then a benchmark on the same route. Report: game/benchmarks/fs4_<tag>.json
##   godot --path game --write-movie f.avi --fixed-fps 30 -- --fs4-route      the full route, labelled, then quit
## Sorting probe: every frame, for each prop whose sprite overlaps hers on screen, the draw order (y-sort keys) must agree
## with the true depth from the footprints (her foot vs the footprint's centre line at her x). A mismatch is an error.

var clearing: Node2D

const SHOT_W := 360
const SHOT_H := 300
const SPOTS := [
	["behind mushroom tree", Vector2(531, -116)],
	["behind willow trunk", Vector2(578, 180)],
	["in willow curtain", Vector2(512, 196)],
	["behind shrine", Vector2(-372, -182)],
	["behind pale tree", Vector2(757, 46)],
	["behind pod plant", Vector2(-93, -201)],
	["in front of log, right end", Vector2(272, -196)],
	["behind log, left end", Vector2(40, -207)],
]

var _mode := ""
var _quick := false
var _tag := "default"
var _bench_seconds := 30.0
const QUICK_TARGETS := ["log_mossy_61", "tree_willow_721", "landmark_mushroom_tree", "landmark_shrine", "tree_pale_51"]
const WALK_RX := 840.0               # the walkable floor (clearing_01.json "walkable")
const WALK_RY := 375.0
const WALK_C := Vector2(0, 25)
const TOL := 4.0                     # px: depth differences smaller than this aren't sorting errors
# route
var _targets: Array = []             # [name, centre, radii]
var _ti := -1
var _wps: Array = []
var _wi := 0
var _wt := 0.0
var _label: Label
var _log: Array = []
var _leg_f0 := 0
var _benching := false
var _passes := 0
# probe
var _sprites: Array = []             # [Sprite2D, expected-depth func data]
var _checked := 0
var _errors := 0
var _err_by: Dictionary = {}
var _frames: PackedFloat32Array = []
var _gpu: PackedFloat32Array = []
var _last_us := 0
var _skip := 0
var _i := -1
var _wait := 0
var _off := false
var _sheet: Image


func _ready() -> void:
	process_priority = -20
	var args := OS.get_cmdline_user_args()
	if "--fs4-shots" in args:
		_mode = "shots"
	if "--fs4-logshot" in args:
		_mode = "logshot"
	if "--fs4" in args or "--fs4-route" in args:
		_mode = "probe" if "--fs4" in args else "route"
		_quick = "--quick" in args
		for x in args:
			if x.begins_with("--bench-seconds="):
				_bench_seconds = float(x.get_slice("=", 1))
			elif x.begins_with("--tag="):
				_tag = x.get_slice("=", 1)
		if _quick:
			_tag = "quick"
			_bench_seconds = 10.0
		if "--no-strips" in args:
			_tag += "_nostrips"
		if "--no-occlusion" in args:
			_tag += "_noocc"
		if clearing.stress:
			_tag += "_stress"
		call_deferred("_setup_route")


func _process(_delta: float) -> void:
	if _mode == "shots":
		_shots()
	elif _mode == "logshot":
		_logshot()
	elif _mode == "probe" or _mode == "route":
		_route(_delta)


func _screen(world_pos: Vector2, img: Image) -> Vector2:
	## world -> pixel in the captured image (the window can be smaller than the 1920x1080 viewport)
	var k := float(img.get_width()) / get_viewport().get_visible_rect().size.x
	return get_viewport().get_canvas_transform() * world_pos * k


func _logshot() -> void:
	## the log with the forager well clear of it, for comparing the strips with the whole sprite (--no-strips)
	var p: ForestPlayer = clearing.player
	p.autopilot_input = Vector2.ZERO
	if _i < 0:
		p.global_position = Vector2(166, 40)
		clearing.camera.snap()
		clearing.lighting.set_process(false)
		_i = 0
		_wait = 40
		return
	if _wait > 0:
		_wait -= 1
		return
	var img := get_viewport().get_texture().get_image()
	var a := _screen(Vector2(166 - 150, -176 - 90), img)
	var b := _screen(Vector2(166 + 150, -176 + 30), img)
	var out := img.get_region(Rect2i(Vector2i(a), Vector2i(b - a)))
	var name := "logshot_nostrips.png" if "--no-strips" in OS.get_cmdline_user_args() else "logshot_strips.png"
	out.save_png(OS.get_user_data_dir().path_join(name))
	print("FS4 logshot -> ", OS.get_user_data_dir().path_join(name))
	get_tree().quit()


# ------------------------------------------------------------------------------------------- stills
func _shots() -> void:
	var p: ForestPlayer = clearing.player
	p.autopilot_input = Vector2.ZERO
	if _wait > 0:
		_wait -= 1
		return
	if _i >= 0:
		var img := get_viewport().get_texture().get_image()
		if _sheet == null:
			_sheet = Image.create(SHOT_W * 2, SHOT_H * SPOTS.size(), false, img.get_format())
		var ps := _screen(p.global_position, img)
		var r := Rect2i(int(ps.x) - SHOT_W / 2, int(ps.y) - SHOT_H + 90, SHOT_W, SHOT_H)
		_sheet.blit_rect(img, r, Vector2i(SHOT_W if _off else 0, _i * SHOT_H))
	if not _off and _i >= 0:
		_off = true
		clearing.occlusion.enabled = false
		_wait = 4
		return
	_off = false
	clearing.occlusion.enabled = true
	_i += 1
	if _i >= SPOTS.size():
		var d := ProjectSettings.globalize_path("res://").path_join("../docs/slice/fs4").simplify_path()
		DirAccess.make_dir_recursive_absolute(d)
		_sheet.save_png(d.path_join("fs4_shots.png"))
		print("FS4 shots -> ", d)
		get_tree().quit()
		return
	p.global_position = SPOTS[_i][1]
	p.velocity = Vector2.ZERO
	clearing.camera.snap()
	_wait = 40


# ------------------------------------------------------------------------------------------- route + sorting probe
func _walkable(p: Vector2) -> bool:
	var d := (p - WALK_C) / Vector2(WALK_RX, WALK_RY)
	return d.length() < 0.97


func _setup_route() -> void:
	if "--no-occlusion" in OS.get_cmdline_user_args():
		clearing.occlusion.enabled = false
	var data: Dictionary = clearing.data
	for sd: Dictionary in data["sprites"]:
		var pos := Vector2(sd["pos"][0], sd["pos"][1])
		var key: String = sd["key"]
		if sd["cat"] == "player" or not _walkable(pos):
			continue
		var fp = sd.get("footprint")
		var tall: bool = float(sd["size"][1]) >= 150.0         # clearing_builder.gd OCCLUDER_MIN_H
		if _quick and not (key in QUICK_TARGETS):
			continue
		if not _quick and fp == null and not tall:
			continue
		var c := pos
		var r := Vector2(30, 18)
		if fp is Dictionary and fp["type"] == "ellipse":
			c = pos + Vector2(fp["center"][0], fp["center"][1])
			r = Vector2(fp["radii"][0], fp["radii"][1])
		elif fp is Dictionary:
			var lo := Vector2(INF, INF)
			var hi := Vector2(-INF, -INF)
			for q in fp["points"]:
				lo = lo.min(Vector2(q[0], q[1]))
				hi = hi.max(Vector2(q[0], q[1]))
			c = pos + (lo + hi) / 2.0
			r = (hi - lo) / 2.0
		_targets.append([key, c, r + Vector2(34, 26)])
	# depth truth for the probe: props with a footprint (ellipse centre y) and sliced props (their sort line)
	for ch in clearing.world.get_children():
		var sp := ch as Sprite2D
		if sp == null:
			continue
		var base_key := String(sp.name).get_slice("_strip", 0)
		var sd2 = null
		for sd: Dictionary in data["sprites"]:
			if sd["key"] == base_key:
				sd2 = sd
				break
		if sd2 == null or sd2.get("footprint") == null:
			continue
		_sprites.append([sp, sd2])
	_build_waypoints(0)
	if _mode == "probe":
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


func _build_waypoints(i: int) -> void:
	_ti = i
	_wps.clear()
	_wi = 0
	_wt = 0.0
	if _ti >= _targets.size():
		return
	var c: Vector2 = _targets[_ti][1]
	var r: Vector2 = _targets[_ti][2]
	for k in 17:
		var a := TAU * k / 16.0 + PI / 2.0          # start in front (south) of the prop, go round
		var q := c + Vector2(cos(a) * r.x, sin(a) * r.y)
		if _walkable(q):
			_wps.append(q)
	_leg_f0 = Engine.get_frames_drawn()
	if _label:
		_label.text = "FS-4  round " + str(_targets[_ti][0]).replace("_", " ")
	if not _wps.is_empty():                         # start each circle at its first waypoint
		clearing.player.global_position = _wps[0]
		clearing.player.velocity = Vector2.ZERO
		clearing.camera.snap()


func _route(delta: float) -> void:
	if _targets.is_empty():
		return
	var now := Time.get_ticks_usec()
	var ms := (now - _last_us) / 1000.0
	_last_us = now
	if _benching and _skip > 0:
		_skip -= 1
	elif _benching:
		_frames.append(ms)
		_gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid()))
	var p: ForestPlayer = clearing.player
	if _ti >= _targets.size():
		_end_pass()
		return
	if _wi >= _wps.size():
		if _mode == "route":
			_log.append({"leg": _targets[_ti][0], "frames": [_leg_f0, Engine.get_frames_drawn()]})
		_build_waypoints(_ti + 1)
		return
	var to: Vector2 = _wps[_wi] - p.global_position
	var g := Vector2(to.x, to.y / p.tuning.vertical_factor)
	_wt += delta
	if g.length() < 14.0 or _wt > 1.6:
		_wi += 1
		_wt = 0.0
		return
	p.autopilot_input = g.normalized()
	p.autopilot_run = false
	if not _benching:
		_probe()


func _expected_front(sd: Dictionary, her: Vector2) -> float:
	"""Signed px: > 0 when the prop truly stands in front of her (its depth line is lower on screen than her foot)."""
	var pos := Vector2(sd["pos"][0], sd["pos"][1])
	var fp: Dictionary = sd["footprint"]
	if sd.has("sort_line"):
		var mirror := -1.0 if sd["mirror"] else 1.0
		var a := Vector2(sd["sort_line"]["a"][0] * mirror, sd["sort_line"]["a"][1])
		var b := Vector2(sd["sort_line"]["b"][0] * mirror, sd["sort_line"]["b"][1])
		var t := clampf((her.x - pos.x - a.x) / (b.x - a.x), 0.0, 1.0)
		return pos.y + lerpf(a.y, b.y, t) - her.y
	if fp["type"] == "ellipse":
		return pos.y + float(fp["center"][1]) - her.y
	return pos.y - her.y


func _probe() -> void:
	var p: ForestPlayer = clearing.player
	var her := p.global_position
	var hs: Sprite2D = clearing.anim.current_sprite()
	var hr: Rect2 = (hs.get_global_transform() * hs.get_rect()).abs()
	for e in _sprites:
		var sp: Sprite2D = e[0]
		var r: Rect2 = (sp.get_global_transform() * sp.get_rect()).abs()
		if not r.intersects(hr):
			continue
		var exp := _expected_front(e[1], her)
		if absf(exp) < TOL:
			continue
		var drawn_front := sp.global_position.y > her.y
		_checked += 1
		if drawn_front != (exp > 0.0):
			_errors += 1
			var k := String(e[1]["key"])
			_err_by[k] = int(_err_by.get(k, 0)) + 1


func _end_pass() -> void:
	if _mode == "route":
		var f := FileAccess.open(ProjectSettings.globalize_path("res://").path_join("../docs/slice/fs4/fs4_route_log.json").simplify_path(), FileAccess.WRITE)
		f.store_string(JSON.stringify({"legs": _log}, " "))
		f.close()
		get_tree().quit()
		return
	_passes += 1
	if not _benching:
		_benching = true
		_skip = 3
		get_tree().create_timer(_bench_seconds).timeout.connect(_finish)
	_build_waypoints(0)


func _finish() -> void:
	var s := _frames.duplicate()
	s.sort()
	var n := s.size()
	var tot := 0.0
	for v in s:
		tot += v
	var gt := 0.0
	for v in _gpu:
		gt += v
	var r := {"tag": _tag, "stress": clearing.stress, "targets": _targets.size(),
		"sort_checks": _checked, "sort_errors": _errors, "sort_errors_by_prop": _err_by,
		"route": {"frames": n, "avg_fps": snappedf(1000.0 / (tot / n), 0.1),
			"one_percent_low_fps": snappedf(1000.0 / s[clampi(int(n * 0.99), 0, n - 1)], 0.1),
			"worst_frame_ms": snappedf(s[n - 1], 0.01)},
		"avg_gpu_ms": snappedf(gt / maxf(1.0, _gpu.size()), 0.01),
		"occlusion": clearing.occlusion.enabled}
	var f := FileAccess.open(ProjectSettings.globalize_path("res://benchmarks").path_join("fs4_%s.json" % _tag), FileAccess.WRITE)
	f.store_string(JSON.stringify(r, "  "))
	f.close()
	print("FS4 ", JSON.stringify(r))
	var checks := [
		[_errors == 0, "sorting: %d errors in %d checks round %d props%s" % [_errors, _checked, _targets.size(),
			"" if _err_by.is_empty() else " " + JSON.stringify(_err_by)]],
		[_checked > 0, "sorting: the probe saw overlaps to check"],
		[float(r["route"]["avg_fps"]) >= 60.0, "fps: avg %s, 1%% low %s, worst %s ms" % [r["route"]["avg_fps"],
			r["route"]["one_percent_low_fps"], r["route"]["worst_frame_ms"]]],
	]
	var ok := true
	for c in checks:
		ok = ok and c[0]
		print(("PASS  " if c[0] else "FAIL  ") + c[1])
	print("FS4 PROBE: ALL PASS" if ok else "FS4 PROBE: FAILED")
	get_tree().quit()
