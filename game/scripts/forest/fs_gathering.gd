class_name FsGathering
extends Node2D
## FS-5: gathering glowcaps.
##   Target: the cluster whose next cap's foot is within the interact ellipse of her foot (facing first, then nearest).
##   Highlight: warm rim (world shader, global fs_hl), warm motes, and a key prompt over the target after 0.3 s.
##   E / A: she steps to the stand point that puts her free mitten on the cap's stem (always on the camera side of the
##   cluster, facing it), then plays the harvest. Pop frame: the cluster shows its next pick state, its light dims by the
##   cap's share, spores puff. Drop frame: the basket count goes up. Moving cancels the step-in and the wind-up.
## Clusters and caps come from clearing_01.json ("pick" blocks, tools/art/paintkit/export_forest.py --glowcaps).

signal picked(cluster_key: String, remaining: int)

const REACH_FRAME := 6                       # harvest frame whose hand position defines the stand point
const STAND_DIRS := ["e", "ne", "n", "nw", "w"]   # she faces the cluster from its camera side
const DIR_COST := {"e": 0.0, "w": 0.0, "ne": 14.0, "nw": 14.0, "n": 34.0}   # px: side-on reads best, from behind least
const GRASP_UP := 10.0                       # px above the cap's foot where the mitten takes the stem
const STEP_TOL := 3.0                        # px: close enough to the stand point
const STEP_TIMEOUT := 1.4                    # s: give up walking and pick from where she is
const HL_IN := 0.15
const HL_OUT := 0.2
const PROMPT_DELAY := 0.3
const AMBER := Color(1.0, 0.69, 0.4)
const BASKET_OFFSET := {"s": Vector2(-35, -90), "se": Vector2(-35, -86), "e": Vector2(-27, -66),
		"ne": Vector2(17, -61), "n": Vector2(23, -66)}   # 1x px from the foot, unmirrored (from the stills)

var clearing: Node2D
var basket: ForestBasket
var clusters: Array[Dictionary] = []         # {key, sprite, glow, pick, k, light, base_power}
var target := -1                             # cluster index highlighted now
var mode := "free"                           # free / step / harvest
var hl := 0.0
var queued := false
var in_range_t := 0.0
var last_pad := false
# probe counters
var highlight_frames := {}                   # cluster key -> frames highlighted
var picks := 0
var harvest_started_at := 0.0
var press_to_pop: Array[float] = []          # s from the press to the pop (responsiveness)
var still_drift := 0.0                       # max px she moved during harvests

var _cur := -1                               # cluster being picked
var _stand := Vector2.ZERO
var _dir := "n"
var _step_t := 0.0
var _press_clock := 0.0
var _clock := 0.0
var _harvest_pos := Vector2.ZERO
var _prompt: Node2D
var _motes: CPUParticles2D
var _spores: CPUParticles2D
var _hand_marker: Node2D
var _basket_marker: Node2D
var _held_power := 0.0
var hl_value := Vector4.ZERO                 # what fs_hl was last set to (captures read it here)
var _dbg_drawn := false
var _hl_ci := -1                             # cluster the highlight is on (kept while it fades out)


func setup(c: Node2D, b: ForestBasket) -> void:
	clearing = c
	basket = b
	process_priority = -4                    # after ForagerAnim (-5), before the camera, occlusion and lights
	z_index = 70
	for s: Dictionary in c.data["sprites"]:
		if not s.has("pick"):
			continue
		var sp := c.world.get_node(NodePath(s["key"])) as Sprite2D
		var lname: String = s["pick"]["light"]
		var l: Dictionary = c.lighting.find(lname)
		clusters.append({"key": s["key"], "sprite": sp, "glow": sp.get_node_or_null("Glow"), "pick": s["pick"], "k": 0,
			"light": lname, "base_power": float(l.get("power", 0.0)), "mirror": s["mirror"], "tex": _preload(s["pick"])})
	_prompt = Node2D.new()
	_prompt.set_script(preload("res://scripts/forest/gather_prompt.gd"))
	_prompt.modulate.a = 0.0
	add_child(_prompt)
	_motes = _particles(Color(1.0, 0.72, 0.42, 0.9), 5, 1.8, false)
	_motes.emitting = false
	_spores = _particles(Color(0.42, 0.98, 0.9, 1.0), 12, 1.1, true)
	_hand_marker = Node2D.new()
	_hand_marker.name = "HeldCapLight"
	c.player.add_child(_hand_marker)
	_basket_marker = Node2D.new()
	_basket_marker.name = "BasketLight"
	c.player.add_child(_basket_marker)
	c.lighting.add_light({"name": "held_cap", "pool": [0, 16], "pos": [0, -2], "radius": [70, 35], "color": "#4ee6d8",
		"power": 0.0, "height": 12}, _hand_marker)
	c.lighting.add_light({"name": "basket_glow", "pool": [0, 70], "pos": [0, 0], "radius": [60, 30], "color": "#4ee6d8",
		"power": 0.0, "height": 20}, _basket_marker)
	c.anim.harvest_event.connect(_on_harvest_event)


func _preload(pk: Dictionary) -> Array:
	## every pick state's textures, loaded now so a pop never waits on the disk
	var out := []
	for st: Dictionary in pk["states"]:
		var key: String = st["key"]
		var e: bool = st.get("emission", false)
		out.append({"d": clearing._tex("sprites/%s.png" % key), "n": clearing._tex("sprites/%s_n.png" % key),
			"e": clearing._tex("sprites/%s_e.png" % key) if e else null,
			"g": clearing._tex("sprites/%s_g.png" % key) if e else null})
	return out


func _particles(col: Color, n: int, life: float, burst: bool) -> CPUParticles2D:
	var p := CPUParticles2D.new()
	p.texture = clearing._tex("fx/spark_spore.png")
	p.amount = n
	p.lifetime = life
	p.one_shot = burst
	p.explosiveness = 1.0 if burst else 0.0
	p.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	p.emission_rect_extents = Vector2(8, 3) if burst else Vector2(26, 10)
	p.direction = Vector2(0, -1)
	p.spread = 70.0 if burst else 25.0
	p.gravity = Vector2(0, 14) if burst else Vector2(0, -4)
	p.initial_velocity_min = 18.0 if burst else 4.0
	p.initial_velocity_max = 34.0 if burst else 9.0
	p.damping_min = 20.0 if burst else 0.0
	p.damping_max = 30.0 if burst else 0.0
	p.scale_amount_min = 0.35
	p.scale_amount_max = 0.6
	var g := Gradient.new()
	g.set_color(0, Color(col.r, col.g, col.b, 0.0))
	g.add_point(0.2, col)
	g.set_color(g.get_point_count() - 1, Color(col.r, col.g, col.b, 0.0))
	p.color_ramp = g
	var m := CanvasItemMaterial.new()
	m.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	p.material = m
	add_child(p)
	return p


# ------------------------------------------------------------------------------------------- per frame
func _process(delta: float) -> void:
	_clock += delta
	var player: ForestPlayer = clearing.player
	var anim: ForagerAnim = clearing.anim
	match mode:
		"free":
			target = _find_target()
		"step":
			_tick_step(delta)
		"harvest":
			player.override_input = Vector2.ZERO
			still_drift = maxf(still_drift, player.global_position.distance_to(_harvest_pos))
			if player.wants_input().length() > 0.3 and anim.cancel_harvest():
				_end_pick()
	# highlight: only the target, only while it is in range and has caps left (never during the pick itself)
	var want := target >= 0 and mode == "free"
	hl = move_toward(hl, 1.0 if want else 0.0, delta / (HL_IN if want else HL_OUT))
	in_range_t = in_range_t + delta if want else 0.0
	if target >= 0:
		_hl_ci = target
	var hc := _hl_ci
	if hc >= 0 and hl > 0.0:
		var sp: Sprite2D = clusters[hc]["sprite"]
		var breathe := 0.88 + 0.12 * sin(_clock * TAU / 1.6)
		hl_value = Vector4(sp.global_position.x, sp.global_position.y, hl * breathe, 0.0)
		RenderingServer.global_shader_parameter_set("fs_hl", hl_value)
		if want:
			highlight_frames[clusters[hc]["key"]] = int(highlight_frames.get(clusters[hc]["key"], 0)) + 1
		var top := sp.global_position + Vector2(0, -(sp.texture.get_height() if sp.texture else 60.0) + 10.0)
		_motes.position = top + Vector2(0, 8)
		_prompt.position = top + Vector2(0, -22)
	else:
		hl_value = Vector4.ZERO
		RenderingServer.global_shader_parameter_set("fs_hl", hl_value)
	_motes.emitting = want
	var show_prompt := want and in_range_t >= PROMPT_DELAY and player.tuning.show_prompt
	_prompt.modulate.a = move_toward(_prompt.modulate.a, 1.0 if show_prompt else 0.0, delta / 0.15)
	_prompt.set("pad", last_pad)
	# lights that follow her: the cap in her hand, the basket's faint glow
	var hand := anim.hand_world()
	_hand_marker.global_position = hand
	var want_held := 0.35 if anim.cap_held() else 0.0
	_held_power = move_toward(_held_power, want_held, delta / 0.12)
	clearing.lighting.set_power("held_cap", _held_power)
	var bo: Vector2 = BASKET_OFFSET[anim.view_name()]
	_basket_marker.position = Vector2(bo.x * anim.scale.x, bo.y)
	clearing.lighting.set_power("basket_glow", minf(0.18, 0.015 * basket.total()))
	var sd := clearing.get_node_or_null("SortDebug") as Node2D
	if sd != null and (sd.visible or _dbg_drawn):
		_dbg_drawn = sd.visible
		queue_redraw()


func _next_cap(ci: int) -> Dictionary:
	var c: Dictionary = clusters[ci]
	var caps: Array = c["pick"]["caps"]
	return caps[c["k"]] if int(c["k"]) < caps.size() else {}


func _find_target() -> int:
	var player: ForestPlayer = clearing.player
	var anim: ForagerAnim = clearing.anim
	var t := player.tuning
	var me := player.global_position
	var info := anim.direction_info(anim.direction)
	var fwd := _dir_vec(anim.direction)
	var best := -1
	var bs := INF
	for i in clusters.size():
		var cap := _next_cap(i)
		if cap.is_empty():
			continue
		var f := Vector2(cap["foot"][0], cap["foot"][1])
		var d := (f - me) / Vector2(t.interact_range_x, t.interact_range_y)
		if d.length() > 1.0:
			continue
		var g := Vector2(f.x - me.x, (f.y - me.y) / t.vertical_factor).normalized()
		var score := d.length() - 0.35 * g.dot(fwd)
		if score < bs:
			bs = score
			best = i
	return best


func _dir_vec(dir_name: String) -> Vector2:
	var a := deg_to_rad(ForagerAnim.DIRS.find(dir_name) * 45.0)
	return Vector2(cos(a), sin(a))


# ------------------------------------------------------------------------------------------- picking
func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventJoypadButton or event is InputEventJoypadMotion:
		last_pad = true
	elif event is InputEventKey:
		last_pad = false
	if event.is_action_pressed("interact"):
		request_pick()


func request_pick() -> bool:
	"""E / A (and the probe): start picking the target, or queue the next pick of the same cluster."""
	if mode == "harvest" or mode == "step":
		queued = mode == "harvest"
		return false
	if target < 0:
		return false
	_cur = target
	_press_clock = _clock
	var cap := _next_cap(_cur)
	var foot := Vector2(cap["foot"][0], cap["foot"][1])
	var top := Vector2(cap["cap"][0], cap["cap"][1])
	var grasp := foot + (top - foot).limit_length(GRASP_UP)
	var anim: ForagerAnim = clearing.anim
	var me: Vector2 = clearing.player.global_position
	var bd := INF
	for dn: String in STAND_DIRS:
		var info := anim.direction_info(dn)
		var h := anim.harvest_hand(info["view"], REACH_FRAME)
		if info["mirror"]:
			h.x = -h.x
		var st := grasp - h
		if st.y < foot.y + 2.0:               # keep her on the camera side of the cap
			continue
		var dd: float = st.distance_to(me) + float(DIR_COST[dn])
		if dd < bd:
			bd = dd
			_stand = st
			_dir = dn
	mode = "step"
	_step_t = 0.0
	return true


func _tick_step(delta: float) -> void:
	var player: ForestPlayer = clearing.player
	_step_t += delta
	if player.wants_input().length() > 0.3:
		_end_pick()                           # she moved: cancel
		return
	var to := _stand - player.global_position
	if to.length() <= STEP_TOL or _step_t > STEP_TIMEOUT:
		player.override_input = Vector2.ZERO
		player.velocity = Vector2.ZERO
		clearing.anim.face_toward(_dir)
		clearing.anim.play_harvest()
		_harvest_pos = player.global_position
		harvest_started_at = _clock
		mode = "harvest"
		return
	var g := Vector2(to.x, to.y / player.tuning.vertical_factor)
	player.override_input = g.normalized() * clampf(g.length() / 40.0, 0.3, 1.0)


func _on_harvest_event(ev: String) -> void:
	if _cur < 0:
		return
	var c: Dictionary = clusters[_cur]
	match ev:
		"pop":
			var cap := _next_cap(_cur)
			c["k"] = int(c["k"]) + 1
			_show_state(_cur)
			var left := 0.0
			var caps: Array = c["pick"]["caps"]
			for j in range(int(c["k"]), caps.size()):
				left += float(caps[j]["share"])
			clearing.lighting.set_power(c["light"], float(c["base_power"]) * left)
			_spores.position = Vector2(cap["foot"][0], cap["foot"][1]) + Vector2(0, -4)
			_spores.restart()
			press_to_pop.append(_clock - _press_clock)
			picked.emit(c["key"], caps.size() - int(c["k"]))
		"drop":
			basket.add(c["pick"]["ingredient"])
			picks += 1
		"done":
			var again := queued and not _next_cap(_cur).is_empty()
			var ci := _cur
			_end_pick()
			if again:
				target = ci
				request_pick()


func _end_pick() -> void:
	clearing.player.override_input = null
	mode = "free"
	queued = false
	_cur = -1


func _show_state(ci: int) -> void:
	var c: Dictionary = clusters[ci]
	var st: Dictionary = c["pick"]["states"][int(c["k"])]
	var sp: Sprite2D = c["sprite"]
	var tx: Dictionary = c["tex"][int(c["k"])]
	var ct := sp.texture as CanvasTexture
	ct.diffuse_texture = tx["d"]
	ct.normal_texture = tx["n"]
	if tx["e"] != null:
		ct.specular_texture = tx["e"]
	sp.offset = -Vector2(st["foot"][0], st["foot"][1])
	var gl: Sprite2D = c["glow"]
	if gl:
		if st.get("emission", false):
			gl.texture = tx["g"]
			var pad := float(st["glow_pad"])
			var k := float(st["glow_scale"])
			gl.offset = -(Vector2(st["foot"][0], st["foot"][1]) + Vector2(pad, pad)) / k
		else:
			gl.visible = false


func remaining(ci: int) -> int:
	return (clusters[ci]["pick"]["caps"] as Array).size() - int(clusters[ci]["k"])


func total_caps() -> int:
	var n := 0
	for c in clusters:
		n += (c["pick"]["caps"] as Array).size()
	return n


# ------------------------------------------------------------------------------------------- F9 debug
func _draw() -> void:
	var sd := clearing.get_node_or_null("SortDebug") as Node2D
	if sd == null or not sd.visible:
		return
	var t: PlayerTuning = clearing.player.tuning
	for i in clusters.size():
		var cap := _next_cap(i)
		if cap.is_empty():
			continue
		var f := Vector2(cap["foot"][0], cap["foot"][1])
		var pts := PackedVector2Array()
		for k in 33:
			var a := TAU * k / 32.0
			pts.append(f + Vector2(cos(a) * t.interact_range_x, sin(a) * t.interact_range_y))
		draw_polyline(pts, AMBER if i == target else Color(1, 1, 1, 0.5), 1.5)
		draw_circle(f, 3.0, AMBER)
	if mode == "step" or mode == "harvest":
		draw_circle(_stand, 4.0, Color(1, 0.3, 0.8))
