class_name CutoutRig
extends Node2D
## Builds a 2D cutout ("paper puppet") rig from SVG parts listed in
## assets/vx1/p1/rig.json, and animates it procedurally.
##
## Every part SVG shares one canvas, so a part's joint (pivot) is given in that
## canvas' pixel coordinates. The rig origin is the character's foot point,
## which is what y-sorting uses.
##
## Parts are drawn in tree order (sorted by "z"); z_index is NOT used so the
## whole rig still sorts correctly against other world objects.

const ASSET_DIR := "res://assets/vx1/p1/"

@export var rig_name := "player"

var parts := {}           # part name -> Node2D (pivot)
var rest := {}            # part name -> rest position
var state := "idle"       # player: idle / walk Â· snoutroot: calm / alert
var move_speed := 0.0     # 0..1, drives walk cycle intensity
var lantern_spin := 0.0   # angular velocity of the swinging lantern
var _t := 0.0
var _phase := 0.0
var _prev_x := 0.0
var _alert_blend := 0.0


func _ready() -> void:
	var manifest: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(ASSET_DIR + "rig.json"))
	var rig: Dictionary = manifest[rig_name]
	var foot := Vector2(rig.foot[0], rig.foot[1])
	var names: Array = rig.parts.keys()
	names.sort_custom(func(a, b): return rig.parts[a].z < rig.parts[b].z)
	for part_name: String in names:
		var info: Dictionary = rig.parts[part_name]
		var joint := Vector2(info.joint[0], info.joint[1])
		var pivot := Node2D.new()
		pivot.name = part_name
		pivot.position = joint - foot
		var spr := Sprite2D.new()
		spr.texture = load(ASSET_DIR + "%s_%s.svg" % [rig_name, part_name])
		spr.centered = false
		spr.offset = -joint
		pivot.add_child(spr)
		add_child(pivot)
		parts[part_name] = pivot
		rest[part_name] = pivot.position
	_prev_x = global_position.x
	if parts.has("eyes_alert"):
		parts.eyes_alert.visible = false


func _process(delta: float) -> void:
	_t += delta
	if rig_name == "player":
		_animate_player(delta)
	else:
		_animate_snoutroot(delta)


func _pose(part: String, offset := Vector2.ZERO, rot := 0.0, scl := Vector2.ONE) -> void:
	if not parts.has(part):
		return
	var p: Node2D = parts[part]
	p.position = rest[part] + offset
	p.rotation = rot
	p.scale = scl


func _animate_player(delta: float) -> void:
	var walking := state == "walk"
	var amt := move_speed if walking else 0.0
	_phase += delta * (7.0 + 5.0 * amt) * (1.0 if walking else 0.0)
	var s := sin(_phase)
	var breathe := sin(_t * 2.2)
	var bob := -absf(s) * 5.0 * amt + breathe * 1.2 * (1.0 - amt)
	var lean := 0.07 * amt

	# Legs swing opposite; body bobs on each step (squash on contact).
	_pose("leg_front", Vector2.ZERO, s * 0.45 * amt)
	_pose("leg_back", Vector2.ZERO, -s * 0.45 * amt)
	var squash := 1.0 + (0.035 * (1.0 - absf(s)) * amt) + breathe * 0.008 * (1.0 - amt)
	_pose("body", Vector2(0, bob), lean, Vector2(1.0 + (squash - 1.0) * 0.6, 2.0 - squash))
	# Head lags slightly behind the body (follow-through) and tilts.
	var head_lag := sin(_phase - 0.6)
	_pose("head", Vector2(0, bob - absf(head_lag) * 1.5 * amt), lean * 0.6 + sin(_t * 1.3) * 0.025)
	_pose("basket", Vector2(0, bob * 1.2 + absf(sin(_phase - 0.9)) * 2.0 * amt), lean - sin(_phase - 0.9) * 0.05 * amt)
	_pose("arm_back", Vector2(0, bob), lean + s * 0.35 * amt)
	_pose("arm_front", Vector2(0, bob), lean * 0.5 - s * 0.08 * amt + breathe * 0.01)

	# Lantern: a damped pendulum driven by horizontal acceleration.
	var vx := (global_position.x - _prev_x) / maxf(delta, 0.0001)
	_prev_x = global_position.x
	var target_push := -vx * 0.0009 * signf(scale.x if scale.x != 0.0 else 1.0)
	var ang: float = parts.lantern.rotation if parts.has("lantern") else 0.0
	lantern_spin += (-ang * 30.0 - lantern_spin * 3.5 + target_push * 60.0) * delta
	ang += lantern_spin * delta
	if parts.has("lantern"):
		var arm: Node2D = parts.arm_front
		# Lantern pivot follows the pole's hook as the arm moves and rotates.
		var hook_local: Vector2 = rest.lantern - rest.arm_front
		var hook_pos: Vector2 = arm.position + hook_local.rotated(arm.rotation)
		_pose("lantern", hook_pos - rest.lantern, ang + sin(_t * 1.7) * 0.03)


func _animate_snoutroot(delta: float) -> void:
	var alert := state == "alert"
	_alert_blend = move_toward(_alert_blend, 1.0 if alert else 0.0, delta * (6.0 if alert else 2.0))
	var a := _alert_blend
	var breathe := sin(_t * 2.6) * (1.0 - a)
	# Sniffing: quick snout twitches in bursts while calm.
	var sniff := sin(_t * 22.0) * 0.06 * maxf(0.0, sin(_t * 1.4)) * (1.0 - a)
	_pose("body", Vector2(0, breathe * 1.2 - a * 5.0), 0.0, Vector2(1.0 - a * 0.04, 1.0 + breathe * 0.02 + a * 0.06))
	_pose("head", Vector2(0, -a * 9.0), -a * 0.12)
	_pose("snout", Vector2(0, -a * 9.0), sniff - a * 0.25)
	_pose("ear_f", Vector2(0, -a * 9.0), -a * 0.7 + sin(_t * 3.1) * 0.05 * (1.0 - a))
	_pose("ear_b", Vector2(0, -a * 9.0), -a * 0.5 + sin(_t * 2.7 + 1.0) * 0.05 * (1.0 - a))
	_pose("eyes_calm", Vector2(0, -a * 9.0))
	_pose("eyes_alert", Vector2(0, -a * 9.0))
	_pose("tail", Vector2(0, -a * 3.0), sin(_t * (3.0 + a * 14.0)) * (0.12 + a * 0.18))
	if parts.has("eyes_alert"):
		parts.eyes_alert.visible = a > 0.5
		parts.eyes_calm.visible = a <= 0.5


## Global position of the lantern glass, for attaching the light.
func lantern_glass_global() -> Vector2:
	if not parts.has("lantern"):
		return global_position
	var p: Node2D = parts.lantern
	return p.to_global(Vector2(0, 20))
