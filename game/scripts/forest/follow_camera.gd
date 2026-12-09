class_name FollowCamera
extends Camera2D
## FS-2: critically damped follow with eased velocity look-ahead. Standing still frames the player's feet at
## VF-B's screen position (framing_offset). The view is clamped to the clearing plate manually (no Camera2D limits,
## which would fight the smoothing). Runs after the player each frame (process_priority).

@export var target: ForestPlayer
@export var tuning: PlayerTuning
var framing_offset := Vector2(0, -60)
var plate_rect := Rect2()
var follow := true

var _vel := Vector2.ZERO
var _look := Vector2.ZERO


func _ready() -> void:
	process_priority = 0
	position_smoothing_enabled = false


func snap() -> void:
	_look = Vector2.ZERO
	_vel = Vector2.ZERO
	if target:
		position = _clamp(target.global_position + framing_offset)
	reset_smoothing()


func _process(delta: float) -> void:
	if not follow or target == null:
		return
	var t := tuning
	var sp := target.ground_speed()
	var dir := Vector2.ZERO
	if sp > 5.0:
		var g := Vector2(target.velocity.x, target.velocity.y / t.vertical_factor).normalized()
		dir = Vector2(g.x * t.look_ahead_x, g.y * t.look_ahead_y) * clampf(sp / t.walk_speed, 0.0, 1.3)
	_look = _look.lerp(dir, 1.0 - exp(-delta / t.look_ahead_time))
	var goal := _clamp(target.global_position + framing_offset + _look)
	position = _smooth_damp(position, goal, delta, t.camera_smooth_time)


func _smooth_damp(cur: Vector2, goal: Vector2, dt: float, smooth: float) -> Vector2:
	# critically damped spring (Game Programming Gems 4, 1.10): no overshoot, continuous velocity
	var omega := 2.0 / maxf(smooth, 0.0001)
	var x := omega * dt
	var e := 1.0 / (1.0 + x + 0.48 * x * x + 0.235 * x * x * x)
	var change := cur - goal
	var temp := (_vel + change * omega) * dt
	_vel = (_vel - temp * omega) * e
	return goal + (change + temp) * e


func _clamp(p: Vector2) -> Vector2:
	if plate_rect.size == Vector2.ZERO:
		return p
	var half := get_viewport_rect().size / 2.0
	return p.clamp(plate_rect.position + half, plate_rect.end - half)
