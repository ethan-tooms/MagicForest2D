class_name CreatureGB
extends Node2D
## G-1: base for the placeholder creatures. Origin = foot point (y-sorted with the world). Each creature senses its own
## channel (light, sight, reflection, darkness), fills `awareness` 0..1, and shows it as ? / ! over its head.
## Placeholder bodies are drawn with the clearing's greybox material; the real art replaces _build_body().

const T := preload("res://scripts/run/run_tuning.gd")

var clearing: GreyboxClearing
var home := Vector2.ZERO
var state := "idle"
var awareness := 0.0
var facing := Vector2.LEFT
var body: Node2D
var _mark: Label
var _t := 0.0                        # time in the current state


func setup(c: GreyboxClearing, at: Vector2) -> void:
	clearing = c
	home = at
	position = at
	body = Node2D.new()
	add_child(body)
	_build_body()
	_mark = Label.new()
	_mark.add_theme_font_size_override("font_size", 34)
	_mark.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
	_mark.add_theme_constant_override("outline_size", 8)
	_mark.position = Vector2(-10, -mark_height() - 44)
	_mark.z_index = 60
	add_child(_mark)


func mark_height() -> float:
	return 80.0


func _build_body() -> void:
	pass


func set_state(s: String) -> void:
	if s != state:
		state = s
		_t = 0.0


func alert(_source: Vector2) -> void:
	"""Another creature's alarm (the Glasswader's shriek)."""
	awareness = 1.0


func player() -> ForestPlayer:
	return clearing.player


func to_player() -> Vector2:
	return player().global_position - global_position


func _process(delta: float) -> void:
	_t += delta
	tick(delta)
	if awareness >= 1.0:
		_mark.text = "!"
		_mark.add_theme_color_override("font_color", Color("#ff6a5a"))
	elif awareness > 0.15:
		_mark.text = "?"
		_mark.add_theme_color_override("font_color", Color(1.0, 0.9, 0.6, clampf(awareness * 1.5, 0.3, 1.0)))
	else:
		_mark.text = ""
	if absf(facing.x) > 0.1:
		body.scale.x = -1.0 if facing.x > 0.0 else 1.0     # bodies are drawn facing left


func tick(_delta: float) -> void:
	pass


func walk_toward(goal: Vector2, speed: float, delta: float) -> bool:
	"""Moves on the ground plane (vertical foreshortened like the forager). Returns true when arrived."""
	var d := goal - global_position
	if d.length() < 6.0:
		return true
	var g := Vector2(d.x, d.y * 2.0).normalized()
	var step := Vector2(g.x, g.y * 0.5) * speed * delta
	if step.length() > d.length():
		step = d
	global_position += step
	if absf(d.x) > 2.0:
		facing = Vector2(signf(d.x), 0)
	return false


func poly(pts: PackedVector2Array, col: Color, emission := 0.0, standing := true) -> Polygon2D:
	return clearing._poly(body, pts, col, standing, emission)
