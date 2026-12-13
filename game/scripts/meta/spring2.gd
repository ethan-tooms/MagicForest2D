class_name Spring2
extends RefCounted
## G-4 (ANIMATION_RESEARCH.md): a damped spring for secondary motion (a carried dish, ears, a candle flame).
## freq = how fast it follows (Hz); damping 1 = settles with no overshoot, ~0.5 bouncy, 0 = rings forever.
## Semi-implicit Euler, stable at game frame rates. Nudge `vel` for events (a hop, a landing).

var pos := Vector2.ZERO
var vel := Vector2.ZERO
var freq := 4.0
var damping := 0.6


func _init(f := 4.0, d := 0.6) -> void:
	freq = f
	damping = d


func step(target: Vector2, dt: float) -> Vector2:
	var w := TAU * freq
	var acc := -w * w * (pos - target) - 2.0 * damping * w * vel
	vel += acc * dt
	pos += vel * dt
	return pos


func snap(p: Vector2) -> void:
	pos = p
	vel = Vector2.ZERO
