class_name ForestPlayer
extends CharacterBody2D
## FS-2: the forager in the forest. Origin = foot point. Screen-relative 8-direction movement with weighted
## acceleration; equal ground speed in every direction (vertical screen speed x vertical_factor).
## Moves in _process (not _physics_process) so the body, camera and lantern light update once per rendered frame in a
## fixed order: player -> camera -> lighting. That keeps them in lockstep at any frame rate without interpolation.

signal moved

@export var tuning: PlayerTuning

var facing := 1.0                       # 1 = right (as painted), -1 = mirrored
var sprite: Node2D                      # the painted forager (child)
var autopilot_input = null              # Vector2 or null: scripted input for captures (same path as the player's input)
var override_input = null               # FS-5: Vector2 or null: the gathering step-in / harvest lock (wins over everything)
var autopilot_run := false
var input_enabled := true
var bob_enabled := true                 # FS-2 placeholder step-bob; ForagerAnim turns it off (frames carry the motion)
var auto_facing := true                 # mirror from velocity.x; ForagerAnim takes over with 8-way facing (FS-3b-2)
var speed_scale := 1.0                  # G-1: sneaking (0.45) and other slows; 1 = normal
var external_push := Vector2.ZERO       # G-1: knockback (world px/s), decays
var lantern_offset = null               # Vector2 (world px from the foot, already mirrored) or null: lantern light position

var _bob_phase := 0.0
var _sprite_base_y := 0.0


func _ready() -> void:
	motion_mode = CharacterBody2D.MOTION_MODE_FLOATING
	process_priority = -10
	if sprite:
		_sprite_base_y = sprite.position.y


func read_input() -> Vector2:
	if override_input != null:
		return override_input
	if autopilot_input != null:
		return autopilot_input
	if not input_enabled:
		return Vector2.ZERO
	return Input.get_vector("move_left", "move_right", "move_up", "move_down")


func wants_input() -> Vector2:
	"""What the player (or a capture's autopilot) is asking for, ignoring the gathering override: used to cancel."""
	if autopilot_input != null:
		return autopilot_input
	if not input_enabled:
		return Vector2.ZERO
	return Input.get_vector("move_left", "move_right", "move_up", "move_down")


func is_running() -> bool:
	if override_input != null:
		return false
	if autopilot_input != null:
		return autopilot_run
	return input_enabled and Input.is_action_pressed("run")


func _process(delta: float) -> void:
	var t := tuning
	var d := read_input()
	if d.length() > 1.0:
		d = d.normalized()
	var max_speed := (t.run_speed if is_running() else t.walk_speed) * speed_scale
	# target velocity in "ground" space (screen axes, vertical not yet foreshortened)
	var target := d * max_speed
	var ground := Vector2(velocity.x, velocity.y / t.vertical_factor)
	var rate: float
	if target == Vector2.ZERO:
		rate = t.run_speed / t.decel_time
	elif ground.dot(target) < 0.0:
		rate = t.run_speed / t.turn_time
	else:
		rate = t.run_speed / t.accel_time
	ground = ground.move_toward(target, rate * delta)
	velocity = Vector2(ground.x, ground.y * t.vertical_factor) + external_push
	external_push = external_push.move_toward(Vector2.ZERO, 900.0 * delta)
	var before := global_position
	move_and_slide()
	var moved_dist := (global_position - before).length()

	if auto_facing:
		if velocity.x < -12.0:
			facing = -1.0
		elif velocity.x > 12.0:
			facing = 1.0
	if sprite and auto_facing:
		sprite.scale.x = facing
		if t.step_bob and bob_enabled and moved_dist > 0.01:
			_bob_phase += moved_dist / t.step_length_px * PI
			sprite.position.y = _sprite_base_y - absf(sin(_bob_phase)) * t.step_bob_px
		else:
			_bob_phase = 0.0
			sprite.position.y = move_toward(sprite.position.y, _sprite_base_y, 30.0 * delta)
	moved.emit()


func ground_speed() -> float:
	return Vector2(velocity.x, velocity.y / tuning.vertical_factor).length()
