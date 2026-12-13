class_name SpiritAnim
extends Node2D
## G-4 (D-081, docs/art/ANIMATION_RESEARCH.md): a spirit customer drawn from the owner's pose paintings, moved by the
## researched rules rather than tweens:
##   pose to pose     the drawn poses are the keys (stand / sit / coin...), swapped on an anticipation dip
##   squash, stretch  one spring on vertical scale, x = 1/y so the volume holds; stretch in the air, squash on landing
##   arcs             a hop is a sine arc, never a straight slide; a short ground contact between hops
##   overlap / drag   the ears (the sprite's top) are a looser, slower spring that lags the body and settles late
##   timing = weight  each kind has its own hop, spring and speed numbers (Pim: quick, light, floppy)
##   idle             a slow breath on the squash spring so a sitting spirit is never a still picture
## Origin = the feet. Call walk_to / pose / nod / hop from the market; it runs itself in _process.

const KINDS := {
	"pim": {"dir": "res://assets/spirits/pim/", "width": 118.0, "speed": 200.0, "hop_s": 0.30, "hop_h": 26.0,
		"sq_f": 4.2, "sq_d": 0.42, "ear_f": 2.6, "ear_d": 0.28, "ear_drag": 0.00042, "sway_top": 0.42, "breath": 0.018},
}

var kind := "pim"
var K: Dictionary
var sprite: Sprite2D
var mat: ShaderMaterial
var body: Node2D
var squash := Spring2.new(4.0, 0.45)       # x = vertical scale
var ear := Spring2.new(2.6, 0.3)           # x = sway (UV shift at the top of the sprite)
var _lift_t := -1.0                        # a hop on the spot: time into its arc, -1 = none
var moving := false
var target := Vector2.ZERO
var _arrive: Callable
var _hop := 0.0
var _t := 0.0
var _vx := 0.0
var nodding := false
var _pending_pose := ""
var _pose_t := 0.0


func setup(k: String, lit_material: ShaderMaterial) -> void:
	kind = k
	K = KINDS[k]
	squash = Spring2.new(K["sq_f"], K["sq_d"])
	squash.snap(Vector2(1, 0))
	ear = Spring2.new(K["ear_f"], K["ear_d"])
	body = Node2D.new()
	add_child(body)
	sprite = Sprite2D.new()
	body.add_child(sprite)
	mat = lit_material.duplicate() as ShaderMaterial
	mat.set_shader_parameter("sway_top", K["sway_top"])
	sprite.material = mat
	set_pose("stand", false)


func set_pose(name_: String, anticipate := true) -> void:
	"""Swap to a drawn pose. With anticipation: dip first (squash), swap at the bottom, let the spring overshoot."""
	if anticipate:
		squash.vel.x -= 2.6
		ear.vel.x += 0.25
		_pending_pose = name_
		_pose_t = 0.09
		return
	var t: Texture2D = load(String(K["dir"]) + name_ + ".png")
	sprite.texture = t
	var s := float(K["width"]) / float(t.get_width())
	sprite.scale = Vector2(s, s)
	sprite.offset = Vector2(0, -t.get_height() * 0.5 + 6.0)


func walk_to(p: Vector2, then := Callable()) -> void:
	target = p
	moving = true
	_arrive = then
	_hop = 0.0


func hop() -> void:
	"""A little hop on the spot (paying, delight)."""
	_lift_t = 0.0
	squash.vel.x -= 2.0                        # anticipation: crouch first


func _process(delta: float) -> void:
	_t += delta
	if _pending_pose != "":
		_pose_t -= delta
		if _pose_t <= 0.0:
			set_pose(_pending_pose, false)
			_pending_pose = ""
	var sq_target := 1.0 + float(K["breath"]) * sin(_t * 2.4)      # the idle breath
	var y_off := 0.0
	_vx = 0.0
	if moving:
		var dv := target - position
		var period := float(K["hop_s"])
		var prev := _hop
		_hop += delta / period
		var ph := fmod(_hop, 1.0)
		if floor(_hop) > floor(prev):                                # a landing: squash, ears flop down
			squash.vel.x -= 3.2
			ear.vel.x += 0.12 * signf(dv.x)
		var air := ph < 0.78                                         # 78% airborne, 22% ground contact
		if air:
			var a := ph / 0.78
			y_off = -float(K["hop_h"]) * sin(PI * a)                 # the arc
			sq_target = 1.07 if a < 0.5 else 1.02                    # stretched rising, settling falling
			var step := minf(dv.length(), float(K["speed"]) * delta / 0.78)
			if dv.length() > 0.5:
				position += dv.normalized() * step
				_vx = dv.normalized().x * float(K["speed"])
		else:
			sq_target = 0.94
		if dv.length() < 4.0 and not air:
			moving = false
			position = target
			squash.vel.x -= 1.5
			if _arrive.is_valid():
				_arrive.call()
		if absf(dv.x) > 2.0:
			sprite.flip_h = dv.x > 0.0
	if _lift_t >= 0.0:
		_lift_t += delta
		var a := (_lift_t - 0.08) / 0.34                             # 0.08 s crouch, then a 0.34 s arc
		if a >= 1.0:
			_lift_t = -1.0
			squash.vel.x -= 2.8                                      # landing
			ear.vel.x -= 0.1
		elif a > 0.0:
			y_off -= float(K["hop_h"]) * 1.3 * sin(PI * a)
			sq_target = 1.08 if a < 0.5 else 1.0
	body.position.y = y_off
	var sy := squash.step(Vector2(sq_target, 0), delta).x
	body.scale = Vector2(1.0 / sy, sy)                               # volume holds
	# ears: lag behind the motion, settle late; a faint idle drift so they're alive at rest
	var ear_target := -_vx * float(K["ear_drag"]) + 0.006 * sin(_t * 1.3)
	var e := ear.step(Vector2(ear_target, 0), delta).x
	mat.set_shader_parameter("sway", clampf(e * (-1.0 if sprite.flip_h else 1.0), -0.12, 0.12))
	body.rotation = 0.05 * maxf(0.0, sin(_t * 7.0)) if nodding else lerpf(body.rotation, 0.0, minf(1.0, delta * 8.0))
