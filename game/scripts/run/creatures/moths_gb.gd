class_name MothsGB
extends CreatureGB
## Lampwick moths (Hollow): a swarm that drifts round its glowcaps, comes to a bright lantern (doubling the oil
## drain while it circles you) and scatters when you dim or shut it. A thrown lure draws the swarm away.

const N := 9
var _moths: Array = []               # [Polygon2D, phase]
var _target := Vector2.ZERO
var _speed := 120.0


func mark_height() -> float:
	return 40.0


func _build_body() -> void:
	for i in N:
		var p := Polygon2D.new()
		p.polygon = GreyboxClearing.ellipse(Vector2.ZERO, 7, 4, 8)
		p.color = Color("#e8f4ff")
		p.material = clearing._mat(true, 1.2)
		add_child(p)
		_moths.append([p, randf() * TAU, randf_range(0.7, 1.3)])
	_target = home


func tick(delta: float) -> void:
	var lure := clearing.nearest_lure(global_position, 700.0)
	var dpl := to_player().length()
	var drawn := RunState.lantern == "bright" and dpl < T.MOTH_NOTICE and not clearing.player_hidden()
	if lure != Vector2.INF:
		set_state("lure")
		_target = lure + Vector2(0, -50)
	elif drawn or (state == "swarm" and RunState.lantern == "bright" and dpl < T.MOTH_NOTICE * 1.4):
		set_state("swarm")
		_target = player().global_position + clearing.lantern_offset()
	else:
		set_state("idle")
		_target = home + Vector2(sin(_t * 0.4) * 60.0, -60.0 + cos(_t * 0.3) * 20.0)
	awareness = 1.0 if state == "swarm" else 0.0
	RunState.moth_swarm = RunState.moth_swarm or (state == "swarm" and global_position.distance_to(_target) < 120.0)
	var spd := 260.0 if state != "idle" else 60.0
	global_position = global_position.move_toward(_target, spd * delta)
	# each moth flutters on its own orbit round the swarm centre (avoiding false lights is the Gloamjaw tell)
	for m in _moths:
		var ph: float = m[1] + _t * 3.0 * float(m[2])
		var r := 46.0 if state == "swarm" else 34.0
		(m[0] as Polygon2D).position = Vector2(cos(ph) * r, sin(ph * 1.3) * r * 0.55 - 10.0)
		(m[0] as Polygon2D).scale.x = 0.6 + 0.4 * absf(sin(_t * 18.0 * float(m[2])))
	_mark.text = ""
