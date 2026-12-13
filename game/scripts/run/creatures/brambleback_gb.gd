class_name BramblebackGB
extends CreatureGB
## Brambleback (Thornwood): grazes and sees in a forward cone that reaches further when your lantern is bright.
## Hidden (in foliage, not running) or behind it, you're safe. Seen long enough: it stamps, then charges. A hit costs
## oil and knocks 1-2 items loose (D-045); then it retreats to graze and cools down.

var _graze_to := Vector2.ZERO
var _charge_dir := Vector2.ZERO
var _cool := 0.0
var _flowers: Array = []


func mark_height() -> float:
	return 90.0


func _build_body() -> void:
	poly(GreyboxClearing.ellipse(Vector2(0, 0), 52, 16, 16), Color(0, 0, 0, 0.35), 0.0, false)
	for x in [-30, -14, 14, 30]:
		poly(PackedVector2Array([Vector2(x - 5, 0), Vector2(x + 5, 0), Vector2(x + 4, -36), Vector2(x - 4, -36)]), Color("#5a4636"))
	poly(GreyboxClearing.ellipse(Vector2(0, -50), 50, 24, 18), Color("#6a5240"))
	poly(GreyboxClearing.ellipse(Vector2(4, -66), 44, 22, 18, 0.25, 2.0), Color("#3e1e30"))       # the bramble back
	for k in 6:
		_flowers.append(poly(GreyboxClearing.ellipse(Vector2(-24 + k * 10, -80 + (k % 2) * 8), 4, 4, 8), Color("#ffb0c8"), 1.0))
	poly(GreyboxClearing.ellipse(Vector2(-52, -58), 16, 12, 12), Color("#7a6050"))                 # head (faces left)
	poly(PackedVector2Array([Vector2(-58, -70), Vector2(-54, -70), Vector2(-60, -84)]), Color("#d8ccb0"))
	_graze_to = home


func sees_player() -> bool:
	if clearing.player_hidden():
		return false
	var d := to_player()
	var reach := (T.BRAMBLE_SIGHT + float(T.BRAMBLE_LIGHT_BONUS[RunState.lantern]) * Conditions.light_k()) * Conditions.sight_k()
	var g := Vector2(d.x, d.y * 2.0)
	if g.length() > reach:
		return false
	return absf(facing.angle_to(g)) < T.BRAMBLE_CONE or g.length() < 70.0


func tick(delta: float) -> void:
	_cool = maxf(0.0, _cool - delta)
	var calm := awareness < 0.5
	for f in _flowers:
		(f as Polygon2D).visible = calm
	match state:
		"idle", "graze":
			if walk_toward(_graze_to, 35.0, delta):
				if _t > 2.5:
					_graze_to = home + Vector2(randf_range(-160, 160), randf_range(-80, 80))
					_t = 0.0
			var lure := clearing.nearest_lure(global_position, 420.0)
			if lure != Vector2.INF:
				facing = Vector2(signf(lure.x - global_position.x), 0)
				awareness = maxf(0.0, awareness - delta * 0.6)
			elif sees_player() and _cool <= 0.0:
				awareness = minf(1.0, awareness + delta * (0.9 if RunState.lantern == "bright" else 0.55))
				if awareness > 0.4:
					facing = Vector2(signf(to_player().x), 0)
			elif _cool <= 0.0 and clearing.player_noise() > 0.2 and to_player().length() < 420.0 * clearing.player_noise():
				awareness = minf(0.9, awareness + delta * clearing.player_noise() * 0.7)     # heard: turns to look
				if awareness > 0.3:
					facing = Vector2(signf(to_player().x), 0)
			else:
				awareness = maxf(0.0, awareness - delta * 0.35)
			if awareness >= 1.0:
				set_state("stamp")
		"stamp":
			facing = Vector2(signf(to_player().x), 0)
			body.position.y = -absf(sin(_t * 18.0)) * 4.0
			if _t > 0.8:
				body.position.y = 0.0
				_charge_dir = to_player()
				_charge_dir = Vector2(_charge_dir.x, _charge_dir.y * 2.0).normalized()
				set_state("charge")
		"charge":
			global_position += Vector2(_charge_dir.x, _charge_dir.y * 0.5) * T.BRAMBLE_CHARGE * delta
			if to_player().length() < 54.0:
				clearing.hit_player("The Brambleback charged you", global_position, T.HIT_OIL, true)
				_end_charge()
			elif _t > 1.1 or not clearing.inside_walkable(global_position, 0.97):
				_end_charge()
		"retreat":
			if walk_toward(home, 120.0, delta) or _t > 4.0:
				set_state("graze")


func _end_charge() -> void:
	awareness = 0.0
	_cool = 6.0
	set_state("retreat")


func alert(_source: Vector2) -> void:
	if state in ["idle", "graze"] and _cool <= 0.0:
		awareness = 1.0
