class_name GloamjawGB
extends CreatureGB
## Gloamjaw (Deep; elsewhere late in the night or when your lantern dies). D-044 false lights: it hangs lures that look
## exactly like the area's ingredient with the amber "pick me up" glow. Tells: they don't sway, the moths avoid them,
## nothing grows there, and they shrink away when a bright lantern comes close.
## It lurks in the dark at the edge, creeps closer while you're dim or shut, recoils from a bright lantern, and hunts
## in total darkness. Before it strikes it always warns (the lure goes still, the screen edge darkens): brighten to
## drive it off. Caught: a third of the basket and some oil, and you're thrown out to the next clearing (D-045).

var lurk := Vector2.ZERO
var lures: Array = []                # spawn dicts the clearing made for its false lights
var _eyes: Array = []
var _warn_reason := ""


func mark_height() -> float:
	return 170.0


func _build_body() -> void:
	var dark := Color("#141420")
	poly(GreyboxClearing.ellipse(Vector2(0, 0), 40, 12, 12), Color(0, 0, 0, 0.4), 0.0, false)
	for x in [-26, -10, 10, 26]:     # long folded spider legs
		poly(PackedVector2Array([Vector2(x - 3, 0), Vector2(x + 3, 0), Vector2(x * 1.6 + 2, -60), Vector2(x * 1.6 - 2, -60)]), dark)
		poly(PackedVector2Array([Vector2(x * 1.6 - 2, -60), Vector2(x * 1.6 + 2, -60), Vector2(x * 0.6 + 2, -96), Vector2(x * 0.6 - 2, -96)]), dark)
	poly(GreyboxClearing.ellipse(Vector2(0, -104), 26, 18, 14), dark)
	poly(PackedVector2Array([Vector2(-20, -110), Vector2(-8, -112), Vector2(-26, -150), Vector2(-40, -146)]), dark)   # long skull
	for s in [-1.0, 1.0]:            # root-antlers
		poly(PackedVector2Array([Vector2(-24 + s * 4, -146), Vector2(-20 + s * 4, -146), Vector2(-24 + s * 40, -200), Vector2(-28 + s * 40, -198)]), Color("#1e1e2c"))
	for e in [Vector2(-34, -142), Vector2(-28, -140)]:
		var g := poly(GreyboxClearing.ellipse(e, 2.2, 1.6, 8), Color("#6af0d0"), 2.5)
		_eyes.append(g)


func place(at_edge: Vector2) -> void:
	lurk = at_edge
	global_position = at_edge


func tick(delta: float) -> void:
	var pl := player()
	var d := to_player().length()
	var light := RunState.light_radius()
	var bright := RunState.lantern == "bright"
	var dark_all := RunState.lantern == "out"
	# false lights shrink from a bright lantern (a tell), and go still while it warns
	for s in lures:
		var near: bool = bright and pl.global_position.distance_to(s["pos"]) < 230.0
		clearing.set_false_light_shown(s, not near)
	match state:
		"idle", "lurk":
			walk_toward(lurk, 90.0, delta)
			awareness = maxf(0.0, awareness - delta * 0.2)
			if (not bright and d < 560.0) or dark_all:
				set_state("creep")
		"creep":
			var spd := T.GLOAM_HUNT if dark_all else T.GLOAM_CREEP
			if bright and d < T.GLOAM_RECOIL_R:
				set_state("recoil")
			elif bright and not dark_all and d > 400.0:
				set_state("lurk")
			else:
				var lure := clearing.nearest_lure(global_position, 500.0)
				walk_toward(lure if lure != Vector2.INF else pl.global_position, spd, delta)
				awareness = minf(1.0, awareness + delta * 0.25)
				if d < T.GLOAM_STRIKE_R * 1.6:
					warn("close")
		"recoil":
			body.position.x = sin(_t * 30.0) * 4.0 * maxf(0.0, 0.4 - _t)
			walk_toward(lurk, 260.0, delta)
			if _t > 2.5:
				body.position.x = 0.0
				set_state("lurk")
		"warn":
			clearing.set_warning(clampf(_t / T.GLOAM_WARN, 0.0, 1.0))
			if bright and not dark_all:
				clearing.set_warning(0.0)
				set_state("recoil")
			elif _t >= T.GLOAM_WARN:
				clearing.set_warning(0.0)
				if to_player().length() < T.GLOAM_STRIKE_R * 3.0:
					set_state("strike")
				else:
					set_state("creep")
			else:
				walk_toward(pl.global_position, T.GLOAM_CREEP * 2.0, delta)
		"strike":
			global_position = global_position.move_toward(pl.global_position, 900.0 * delta)
			if to_player().length() < 40.0 or _t > 0.35:
				clearing.gloam_catch()
				set_state("lurk")
	# seen only by what light reaches it: a dark shape with eye glints in the dark
	var lit := clampf(1.0 - (d - light * 0.8) / 200.0, 0.0, 1.0)
	body.modulate = Color(1, 1, 1, 0.25 + 0.75 * lit)
	for g in _eyes:
		(g as Polygon2D).visible = state in ["creep", "warn", "strike"] or lit > 0.2 or fmod(_t, 4.0) < 0.15


func warn(reason: String) -> void:
	if state in ["warn", "strike", "recoil"]:
		return
	_warn_reason = reason
	awareness = 1.0
	set_state("warn")


func lure_touched(_s: Dictionary) -> void:
	"""The forager reached for a false light: it warns, then strikes unless she brightens."""
	global_position = global_position.lerp(player().global_position, 0.6)
	warn("lure")
