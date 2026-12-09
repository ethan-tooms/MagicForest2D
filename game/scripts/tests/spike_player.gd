extends CharacterBody2D
## Throwaway side-view mover for the performance spike.
## Real movement feel (acceleration curves, coyote time, sneaking) is Bucket 4.

signal wrapped

const WALK_SPEED := 90.0
const RUN_SPEED := 150.0
const JUMP_VELOCITY := -260.0
const GRAVITY := 900.0

## When true (benchmark mode) the player walks right on its own.
var autopilot := false
var world_width := 3840.0

@onready var sprite: Sprite2D = $Sprite


func _physics_process(delta: float) -> void:
	if not is_on_floor():
		velocity.y += GRAVITY * delta

	var dir := 1.0 if autopilot else Input.get_axis("move_left", "move_right")
	var speed := RUN_SPEED if (autopilot or Input.is_action_pressed("run")) else WALK_SPEED
	velocity.x = dir * speed
	if dir != 0.0:
		sprite.flip_h = dir < 0.0

	if not autopilot and Input.is_action_just_pressed("jump") and is_on_floor():
		velocity.y = JUMP_VELOCITY

	move_and_slide()

	# Wrap around so the benchmark can pan forever.
	if position.x > world_width - 40.0:
		position.x = 40.0
		wrapped.emit()
	elif position.x < 40.0 and not autopilot:
		position.x = 40.0
