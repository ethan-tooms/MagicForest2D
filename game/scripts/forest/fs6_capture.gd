extends Node
## FS-6 capture: environment motion & lighting.
##   godot --path game -- --fs6 --quick       (~30 s) at VF-B's framing: motion on vs off (frames really move, and
##       not at all when off), light pulses in range, VF-B value check with everything moving (T-3), lantern dim and
##       back, fireflies wander, spores stop over an emptied cluster, fps with motion on vs off. PASS / FAIL lines.
##   godot --path game -- --fs6 [--stress] [--tag=plugged]    the same, report in game/benchmarks/fs6_<tag>.json
##   godot --path game -- --fs6-shots         stills -> docs/slice/fs6/ (motion off / on, bright / dim, colour + grey)
##   godot --path game --fixed-fps 15 -- --fs6-clips     frame sequences -> docs/slice/fs6/clips/<name>/ (GIFs:
##       python tools/frames_to_gif.py)

var clearing: Node2D

var _mode := ""
var _quick := false
var _tag := "default"
var _env: FsEnv
var _t := 0.0
var _step := 0
var _step_t := 0.0
var _log: Array = []
var _report := {}
var _fails := 0
var _frames_on: PackedFloat32Array = []
var _frames_off: PackedFloat32Array = []
var _last_us := 0
var _prev: Image
var _ratios: Array = []
var _pw: Array = []                      # [t, glowcap_0 power, base]
var _fly0: Array = []
var _fly_max := 0.0
var _clip := ""
var _clip_i := 0
var _clips: Array = []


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
	_mode = "shots" if "--fs6-shots" in args else ("clips" if "--fs6-clips" in args else "probe")
	call_deferred("_setup")


func _setup() -> void:
	_env = clearing.env
	DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_EXCLUSIVE_FULLSCREEN)
	if _mode == "probe":
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	clearing.reset_camera()
	for f in _env._flies:
		_fly0.append(f[1])


func _out_dir(sub := "") -> String:
	var d := ProjectSettings.globalize_path("res://").path_join("../docs/slice/fs6").path_join(sub).simplify_path()
	DirAccess.make_dir_recursive_absolute(d)
	return d


func _frame() -> Image:
	var img := get_viewport().get_texture().get_image()
	if img.get_size() != Vector2i(1920, 1080):
		img.resize(1920, 1080, Image.INTERPOLATE_BILINEAR)
	img.convert(Image.FORMAT_RGB8)
	return img


func _check(name: String, ok: bool, detail: String) -> void:
	var line := "%s  %s  %s" % ["PASS" if ok else "FAIL", name, detail]
	print("[fs6] " + line)
	_log.append(line)
	if not ok:
		_fails += 1


# ------------------------------------------------------------------ measures
static func value_stats(img: Image) -> Dictionary:
	## same measure as tools/art/paintkit/fs1_compare.py stats() (every 2nd pixel)
	var pool_s := 0.0
	var pool_n := 0
	var out: PackedFloat32Array = []
	for y in range(0, 1080, 2):
		for x in range(0, 1920, 2):
			var c := img.get_pixel(x, y)
			var g := c.r * 0.299 + c.g * 0.587 + c.b * 0.114
			var px := (x - 1003.0) / 360.0
			var py := (y - 604.0) / 180.0
			if px * px + py * py < 1.0:
				pool_s += g
				pool_n += 1
			elif x > 160 and x < 1760 and y > 140 and y < 940:
				out.append(g)
	var mean := 0.0
	for v in out:
		mean += v
	mean /= out.size()
	var pool := pool_s / pool_n
	return {"pool": pool, "mean": mean, "ratio": pool / mean}


func _diff(a: Image, b: Image) -> Dictionary:
	## fraction of pixels (every 2nd) that changed by > 2/255, outside the forager's box (her idle animates)
	var fp: Vector2 = (clearing.player as Node2D).get_global_transform_with_canvas().origin
	var n := 0
	var ch := 0
	for y in range(0, 1080, 2):
		for x in range(0, 1920, 2):
			if absf(x - fp.x) < 110 and y > fp.y - 200 and y < fp.y + 40:
				continue
			n += 1
			var ca := a.get_pixel(x, y)
			var cb := b.get_pixel(x, y)
			if absf(ca.r - cb.r) + absf(ca.g - cb.g) + absf(ca.b - cb.b) > 0.024:
				ch += 1
	return {"changed": float(ch) / n}


func _light_power(lname: String) -> float:
	## the power actually uploaded this frame (0 when the light is left out)
	return float((clearing.lighting as FsLighting).uploaded.get(lname, 0.0))


# ------------------------------------------------------------------ probe
const STEPS := ["settle", "static", "moving", "values", "lantern_dim", "lantern_back", "spores", "fps_on", "fps_off",
	"done"]


func _process(delta: float) -> void:
	_t += delta
	_step_t += delta
	match _mode:
		"probe":
			_probe(delta)
		"shots":
			_shots()
		"clips":
			_clips_tick()


func _next() -> void:
	_step += 1
	_step_t = 0.0


func _probe(_delta: float) -> void:
	var now := Time.get_ticks_usec()
	var ms := (now - _last_us) / 1000.0
	_last_us = now
	var step: String = STEPS[_step]
	# fireflies: how far from home
	for i in _env._flies.size():
		_fly_max = maxf(_fly_max, (_env._flies[i][0] as Sprite2D).position.distance_to(_fly0[i]))
	match step:
		"settle":
			if _step_t > 2.0:
				_sway_checks()
				_env.tuning.motion = false
				_next()
		"static":
			if _step_t > 0.3 and _prev == null:
				_prev = _frame()
			elif _step_t > 1.0:
				var d := _diff(_prev, _frame())
				_report["changed_motion_off"] = d["changed"]
				_check("still with motion off", d["changed"] < 0.002, "%.4f of pixels changed in 0.7 s" % d["changed"])
				_report["values_static"] = value_stats(_frame())
				_env.tuning.motion = true
				_prev = null
				_next()
		"moving":
			if _step_t > 0.3 and _prev == null:
				_prev = _frame()
			elif _step_t > 1.0:
				var d := _diff(_prev, _frame())
				_report["changed_motion_on"] = d["changed"]
				_check("moves with motion on", d["changed"] > 0.01, "%.4f of pixels changed in 0.7 s" % d["changed"])
				_next()
		"values":
			var base: float = clearing.lighting.find("glowcap_0")["power"]
			_pw.append([_step_t, _light_power("glowcap_0"), base])
			if int(_step_t * 2.0) > _ratios.size():
				_ratios.append(value_stats(_frame()))
			if _step_t > 6.0:
				var lo := 9.0
				var hi := 0.0
				var pr := []
				for r: Dictionary in _ratios:
					lo = minf(lo, r["ratio"])
					hi = maxf(hi, r["ratio"])
					pr.append(snappedf(r["ratio"], 0.001))
				_report["ratios_moving"] = pr
				_report["values_static_ratio"] = _report["values_static"]["ratio"]
				_check("VF-B value: lantern pool / outside >= 2.3 with motion", lo >= 2.3,
					"min %.3f max %.3f (still %.3f)" % [lo, hi, _report["values_static"]["ratio"]])
				var st: Dictionary = _report["values_static"]
				var mean_drift := 0.0
				for r: Dictionary in _ratios:
					mean_drift = maxf(mean_drift, absf(r["mean"] / st["mean"] - 1.0))
				_report["outside_mean_max_drift"] = mean_drift
				_check("outside-pool mean within 3% of still", mean_drift < 0.03, "max drift %.1f%%" % (mean_drift * 100))
				var plo := 9.0
				var phi := 0.0
				for p in _pw:
					plo = minf(plo, p[1] / p[2])
					phi = maxf(phi, p[1] / p[2])
				_report["glowcap_light_pulse"] = [plo, phi]
				_check("glowcap light pulses about +-12%", plo < 0.95 and phi > 1.05 and plo > 0.85 and phi < 1.15,
					"power x %.3f .. %.3f" % [plo, phi])
				_env.toggle_lantern()
				_next()
		"lantern_dim":
			if _step_t > _env.tuning.lantern_dim_time + 0.3:
				var p := _light_power("lantern")
				var want := 1.55 * _env.tuning.lantern_dim_power
				_check("lantern dims", absf(p / want - 1.0) < 0.08 and _light_power("lantern_spill") == 0.0,
					"power %.3f (want %.3f +- flicker), spill %.3f" % [p, want, _light_power("lantern_spill")])
				var vs := value_stats(_frame())
				_report["values_dim"] = vs
				print("[fs6] dim lantern: pool/outside %.3f (not held to 2.3)" % vs["ratio"])
				_log.append("INFO  dim lantern pool / outside ratio %.3f" % vs["ratio"])
				_env.toggle_lantern()
				_next()
		"lantern_back":
			if _step_t > _env.tuning.lantern_dim_time + 0.3:
				var p := _light_power("lantern")
				var fl := _light_power("_flicker")       # the flicker that went into this upload
				var want := 1.55 * (1.0 + fl)
				_check("lantern back exactly to bright", _env.lantern_level == 1.0 and absf(p - want) < 0.002
					and absf(_light_power("lantern_spill") - 0.18 * (1.0 + fl)) < 0.002,
					"power %.4f (bright %.4f), spill %.4f" % [p, want, _light_power("lantern_spill")])
				_check("fireflies wander", _fly_max > 8.0 and _fly_max < 40.0, "max %.1f px from home" % _fly_max)
				# empty glowcap cluster 0 (as if picked clean): its spores must stop, the others keep going
				clearing.gathering.clusters[0]["k"] = (clearing.gathering.clusters[0]["pick"]["caps"] as Array).size()
				_next()
		"spores":
			if _step_t > 10.0:
				var c0n := 0
				var c0gone := 0
				var other_vis := 0
				for s in _env._spores:
					if int(s[2]) == 0:
						c0n += 1
						if (s[0] as Sprite2D).modulate.a == 0.0:
							c0gone += 1
					elif (s[0] as Sprite2D).modulate.a > 0.0:
						other_vis += 1
				_check("spores stop over an empty cluster", c0n > 0 and c0gone == c0n and other_vis > 0,
					"cluster 0: %d/%d gone, %d others still showing" % [c0gone, c0n, other_vis])
				clearing.gathering.clusters[0]["k"] = 0
				_next()
		"fps_on":
			if _step_t > 0.5:
				_frames_on.append(ms)
			if _step_t > (3.0 if _quick else 20.0):
				_env.tuning.motion = false
				_next()
		"fps_off":
			if _step_t > 0.5:
				_frames_off.append(ms)
			if _step_t > (3.0 if _quick else 20.0):
				_env.tuning.motion = true
				_finish()
				_next()
		"done":
			pass


func _sway_checks() -> void:
	## the sway the shader applies (CPU copy of fs_sway), over 60 s of clock for every swaying sprite: the peak at
	## the top stays within the plan's range per kind, the root offset is 0 (the shear is 0 at the quad's bottom),
	## and neighbours are not in lockstep
	var peaks := {}
	var series := []
	for s: Dictionary in clearing.data["sprites"]:
		var mo: Dictionary = clearing.motion_for(s["key"])
		var sw: Array = mo.get("sway", [])
		if s.has("crown"):
			sw = clearing.SWAY_CROWN
		if sw.is_empty():
			continue
		var h := float(s["crown"]["size"][1]) if s.has("crown") and s["crown"].has("size") else float(s["size"][1])
		var amp := float(sw[0]) * clampf(h / float(sw[2]), 0.4, 1.0)
		var root := Vector2(s["pos"][0], s["pos"][1])
		var kind: String = "crown" if s.has("crown") else String(s["key"]).rsplit("_", true, 1)[0]
		var vals: PackedFloat32Array = []
		var pk := 0.0
		for i in 600:
			var v := FsEnv.sway_value(root, float(sw[1]), i * 0.1)
			vals.append(v)
			pk = maxf(pk, absf(v) * amp)
		peaks[kind] = maxf(peaks.get(kind, 0.0), pk)
		series.append([root, vals])
	var limits := {"plant_fern": 2.0, "plant_fern_lady": 2.0, "plant_fern_sword": 2.0, "plant_frond": 2.0,
		"plant_vine": 2.0, "plant_pod": 2.0, "plant_broadleaf": 1.3, "plant_bramble": 1.3, "plant_berry": 1.3,
		"crown": 3.0, "tree_willow": 3.0, "tree_pale": 3.0, "tree_corkscrew": 3.0, "tree_hero": 3.0}
	var bad := []
	for k: String in peaks:
		if peaks[k] > float(limits.get(k, 3.0)) + 0.01:
			bad.append("%s %.2f" % [k, peaks[k]])
	var pr := {}
	for k: String in peaks:
		pr[k] = snappedf(peaks[k], 0.01)
	_report["sway_peak_px"] = pr
	_check("sway within the plan's range per kind", bad.is_empty(), "peaks %s %s" % [str(pr), str(bad)])
	# willow strands: drape px x max(0.7 * sway + 0.3)
	var dr: Array = clearing.MOTION["tree_willow"]["drape"]
	var dpk := float(dr[0]) * (0.7 * 1.65 + 0.3)
	_check("willow strand tips 3-4 px", dpk >= 3.0 and dpk <= 4.05, "peak %.2f px" % dpk)
	# lockstep: correlation of each sprite's sway with its nearest neighbour's
	var cs := 0.0
	var hi := 0
	for i in series.size():
		var best := -1
		var bd := INF
		for j in series.size():
			if j != i and (series[j][0] as Vector2).distance_to(series[i][0]) < bd:
				bd = (series[j][0] as Vector2).distance_to(series[i][0])
				best = j
		var c := _corr(series[i][1], series[best][1])
		cs += c
		if c > 0.9:
			hi += 1
	var mc := cs / series.size()
	_report["neighbour_sway_correlation"] = snappedf(mc, 0.001)
	_check("neighbours not in lockstep", mc < 0.6 and hi == 0,
		"mean nearest-neighbour correlation %.2f, %d pairs above 0.9 (of %d swaying sprites)" % [mc, hi, series.size()])


static func _corr(a: PackedFloat32Array, b: PackedFloat32Array) -> float:
	var ma := 0.0
	var mb := 0.0
	for i in a.size():
		ma += a[i]
		mb += b[i]
	ma /= a.size()
	mb /= b.size()
	var sab := 0.0
	var saa := 0.0
	var sbb := 0.0
	for i in a.size():
		sab += (a[i] - ma) * (b[i] - mb)
		saa += (a[i] - ma) * (a[i] - ma)
		sbb += (b[i] - mb) * (b[i] - mb)
	return sab / sqrt(saa * sbb + 1e-9)


func _avg(a: PackedFloat32Array) -> float:
	var s := 0.0
	for v in a:
		s += v
	return s / maxf(1.0, a.size())


func _finish() -> void:
	var on := 1000.0 / _avg(_frames_on)
	var off := 1000.0 / _avg(_frames_off)
	_report["fps_motion_on"] = snappedf(on, 0.1)
	_report["fps_motion_off"] = snappedf(off, 0.1)
	_check("fps with motion", on > 60.0, "%.1f fps on, %.1f off (%+.1f%%)" % [on, off, (on / off - 1.0) * 100.0])
	_report["log"] = _log
	_report["fails"] = _fails
	var d := ProjectSettings.globalize_path("res://benchmarks")
	DirAccess.make_dir_recursive_absolute(d)
	var f := FileAccess.open(d.path_join("fs6_%s.json" % _tag), FileAccess.WRITE)
	f.store_string(JSON.stringify(_report, "  "))
	print("[fs6] %s (%d failed)" % ["ALL PASS" if _fails == 0 else "FAILURES", _fails])
	get_tree().quit()


# ------------------------------------------------------------------ shots
func _grey(img: Image) -> Image:
	var g := img.duplicate() as Image
	g.convert(Image.FORMAT_L8)
	g.convert(Image.FORMAT_RGB8)
	return g


func _shots() -> void:
	## motion off / on (a moment apart) / dim lantern, each colour + grey
	var plan := [[1.5, "off", func() -> void: _env.tuning.motion = false],
		[2.0, "", func() -> void: _env.tuning.motion = true],
		[3.5, "on_a", Callable()], [5.0, "on_b", Callable()],
		[5.1, "", func() -> void: _env.toggle_lantern()], [6.0, "dim", Callable()]]
	if _step >= plan.size():
		get_tree().quit()
		return
	var p: Array = plan[_step]
	if _t < p[0]:
		return
	if (p[2] as Callable).is_valid():
		(p[2] as Callable).call()
	if p[1] != "":
		var img := _frame()
		img.save_png(_out_dir().path_join("fs6_%s.png" % p[1]))
		_grey(img).save_png(_out_dir().path_join("fs6_%s_grey.png" % p[1]))
	_step += 1


# ------------------------------------------------------------------ clips (run with --fixed-fps 15)
func _clips_tick() -> void:
	## scene (camera still, 8 s) · willow + glowcaps close-up (6 s, 1:1 crop) · lantern dim and back (5 s)
	if _clips.is_empty():
		var wl: Vector2 = Vector2.ZERO
		for s: Dictionary in clearing.data["sprites"]:
			if String(s["key"]).begins_with("tree_willow"):
				wl = Vector2(s["pos"][0], s["pos"][1])
		_clips = [["scene", 8.0, Vector2.ZERO, Rect2i(0, 0, 1920, 1080), 0.5],
			["willow", 6.0, wl + Vector2(-40, -120), Rect2i(480, 160, 960, 760), 1.0],
			["lantern", 5.0, Vector2.ZERO, Rect2i(560, 240, 800, 600), 1.0]]
		_step = 0
		_step_t = -1.0
		return
	if _step >= _clips.size():
		get_tree().quit()
		return
	var c: Array = _clips[_step]
	if _step_t < 0.0:                         # settle after moving the camera
		return
	if _clip != c[0]:
		_clip = c[0]
		_clip_i = 0
		if c[2] != Vector2.ZERO:
			clearing.camera.follow = false
			clearing.player.input_enabled = false
			clearing.camera.position = c[2]
		else:
			clearing.camera.follow = true
			clearing.reset_camera()
		_step_t = -0.8
		return
	if c[0] == "lantern":
		if _clip_i == 15 or _clip_i == 45:
			_env.toggle_lantern()
	var img := _frame()
	var r: Rect2i = c[3]
	var sub := img.get_region(r)
	if float(c[4]) != 1.0:
		sub.resize(int(r.size.x * float(c[4])), int(r.size.y * float(c[4])), Image.INTERPOLATE_LANCZOS)
	sub.save_png(_out_dir("clips/" + String(c[0])).path_join("%04d.png" % _clip_i))
	_clip_i += 1
	if _step_t > float(c[1]):
		_step += 1
		_step_t = -1.0
		_clip = ""
