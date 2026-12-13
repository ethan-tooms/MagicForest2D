extends Node
## G-4 (D-081): Pim's animation sample, the quality gate before the other regulars are animated.
## Pim hops in, sits at a stool, orders (the bubble pops on a spring), waits breathing, eats, pays with a hop, hops off.
## Lit by the market's own lights. Record it with Godot's movie maker (fixed 30 fps, exact timing):
##   godot --path game --write-movie <dir>/pim.png --fixed-fps 30 -- --run --pim-sample
## then tools/art/frames_to_gif.py turns the frames into docs/art/anim/pim_sample.gif.

var main: Node
var stage: GreyboxClearing
var pim: SpiritAnim
var bubble: Node2D
var bub_spring := Spring2.new(4.5, 0.45)
var bub_on := false
const SEAT := Vector2(0, 40)


func _ready() -> void:
	await get_tree().process_frame
	for c in main.get_children():
		if c is GreyboxClearing:
			c.queue_free()
	if main.has_node("HUD"):
		main.get_node("HUD").visible = false
	stage = GreyboxClearing.new()
	main.add_child(stage)
	stage.setup(Market.layout())
	stage.player.visible = false
	stage.player.input_enabled = false
	stage.camera.set_process(false)
	stage.camera.limit_left = -100000
	stage.camera.limit_top = -100000
	stage.camera.limit_right = 100000
	stage.camera.limit_bottom = 100000
	stage.camera.global_position = Vector2(30, -70)
	stage.camera.zoom = Vector2(2.4, 2.4)
	# a table and Pim's stool, as in the stall
	var tn := Node2D.new()
	tn.position = SEAT + Vector2(92, -22)
	stage.world.add_child(tn)
	stage._poly(tn, GreyboxClearing.ellipse(Vector2(0, 6), 96, 34, 18), Color(0, 0, 0, 0.35), false)
	for lx in [-50, 50]:
		stage._poly(tn, PackedVector2Array([Vector2(lx - 5, 0), Vector2(lx + 5, 0), Vector2(lx + 5, -44), Vector2(lx - 5, -44)]), Color("#3a2a22"))
	stage._poly(tn, GreyboxClearing.ellipse(Vector2(0, -50), 86, 32, 20), Color("#6a4a34"))
	stage._poly(tn, GreyboxClearing.ellipse(Vector2(0, -54), 78, 27, 20), Color("#7a5a40"))
	stage._add_light("table", tn.position + Vector2(-40, -20), Vector2(300, 150), Color("#ffb066"), 0.9, 160)
	pim = SpiritAnim.new()
	pim.position = Vector2(420, 60)
	stage.world.add_child(pim)
	var kit_mat: ShaderMaterial = stage._mat(true).duplicate()
	kit_mat.set_shader_parameter("glow_pick", 1.6)
	pim.setup("pim", kit_mat)
	bubble = _make_bubble()
	await _wait(0.6)
	pim.walk_to(SEAT)
	while pim.moving:
		await get_tree().process_frame
	await _wait(0.25)
	pim.set_pose("sit")
	await _wait(0.6)
	bub_on = true
	bub_spring.vel.x += 9.0
	await _wait(2.2)
	bub_on = false
	await _wait(0.3)
	pim.nodding = true                       # eating
	await _wait(1.8)
	pim.nodding = false
	await _wait(0.3)
	pim.set_pose("coin")
	await _wait(0.35)
	pim.hop()
	await _wait(1.0)
	pim.set_pose("stand")
	await _wait(0.3)
	pim.walk_to(Vector2(-460, 80))
	while pim.moving:
		await get_tree().process_frame
	await _wait(0.3)
	get_tree().quit()


func _wait(s: float) -> void:
	await get_tree().create_timer(s).timeout


func _make_bubble() -> Node2D:
	var b := Node2D.new()
	b.z_index = 60
	stage.world.add_child(b)
	var bg := Polygon2D.new()
	bg.polygon = PackedVector2Array([Vector2(-40, -44), Vector2(40, -44), Vector2(40, 22), Vector2(8, 22), Vector2(0, 34), Vector2(-8, 22), Vector2(-40, 22)])
	bg.color = Color(0.08, 0.07, 0.12, 0.88)
	b.add_child(bg)
	var ic := Sprite2D.new()
	ic.texture = load("res://assets/icons/dishes/rice_porridge.png")
	ic.scale = Vector2.ONE * (60.0 / ic.texture.get_width())
	ic.position = Vector2(0, -11)
	b.add_child(ic)
	b.scale = Vector2.ZERO
	return b


func _process(delta: float) -> void:
	if bubble == null or pim == null:
		return
	bubble.position = pim.position + Vector2(0, -150)
	var s := bub_spring.step(Vector2(1.0 if bub_on else 0.0, 0), delta).x
	bubble.scale = Vector2.ONE * maxf(0.0, s)
