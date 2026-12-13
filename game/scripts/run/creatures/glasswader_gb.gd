class_name GlasswaderGB
extends CreatureGB
## Glasswader (Mirror Fen): wades in its pool and sees only reflections. You're invisible to it on dry ground or in
## foliage; stand in water within range and it notices your reflection. Fully alarmed, it shrieks (every creature in
## the clearing is alerted) and stalks off across the water. A lure draws it to investigate.

var _wade_to := Vector2.ZERO
var _gone := 0.0


func mark_height() -> float:
	return 150.0


func _build_body() -> void:
	poly(GreyboxClearing.ellipse(Vector2(0, 0), 26, 8, 12), Color(0, 0, 0, 0.3), 0.0, false)
	for x in [-8, 8]:
		poly(PackedVector2Array([Vector2(x - 2, 0), Vector2(x + 2, 0), Vector2(x + 1, -80), Vector2(x - 1, -80)]), Color("#c8d8e0"))
	poly(GreyboxClearing.ellipse(Vector2(0, -92), 26, 16, 16), Color("#d8e8f0"), 0.2)
	poly(GreyboxClearing.ellipse(Vector2(2, -92), 6, 6, 8), Color("#5ae0c8"), 1.4)                 # its glowing heart
	poly(PackedVector2Array([Vector2(-14, -100), Vector2(-8, -100), Vector2(-20, -140), Vector2(-26, -138)]), Color("#d8e8f0"))
	poly(GreyboxClearing.ellipse(Vector2(-26, -142), 9, 6, 10), Color("#e8f4ff"), 0.4)              # mirror face
	poly(PackedVector2Array([Vector2(-32, -144), Vector2(-32, -140), Vector2(-62, -138)]), Color("#b8b090"))
	_wade_to = home


func tick(delta: float) -> void:
	if state == "gone":
		_gone -= delta
		visible = _gone < 0.0
		if _gone < 0.0:
			global_position = home
			set_state("wade")
		return
	match state:
		"idle", "wade":
			if walk_toward(_wade_to, 30.0, delta) and _t > 3.0:
				_wade_to = clearing.random_water_point(home, 220.0)
				_t = 0.0
			var lure := clearing.nearest_lure(global_position, 600.0)
			if lure != Vector2.INF:
				walk_toward(lure, 60.0, delta)
			var d := to_player().length()
			if clearing.player_in_water() and not clearing.player_hidden() and d < (T.WADER_RANGE * Conditions.water_sight_k()):
				var k := 1.2 if RunState.lantern == "bright" else 0.75     # a lit reflection shows more
				k += clearing.player_noise() * 0.8                           # splashing gives you away (soft boots help)
				awareness = minf(1.0, awareness + delta * k * (1.3 - d / (T.WADER_RANGE * Conditions.water_sight_k())))
				if awareness > 0.4:
					facing = Vector2(signf(to_player().x), 0)
			else:
				awareness = maxf(0.0, awareness - delta * 0.3)
			if awareness >= 1.0:
				set_state("shriek")
				clearing.shriek(global_position)
		"shriek":
			body.position.x = sin(_t * 40.0) * 3.0
			if _t > 0.8:
				body.position.x = 0.0
				facing = Vector2(-signf(to_player().x), 0)
				set_state("stalk")
		"stalk":
			global_position += Vector2(facing.x, -0.3).normalized() * 110.0 * delta
			modulate.a = maxf(0.0, 1.0 - _t / 2.5)
			if _t > 2.5:
				modulate.a = 1.0
				awareness = 0.0
				_gone = 20.0
				set_state("gone")


func alert(_source: Vector2) -> void:
	pass
