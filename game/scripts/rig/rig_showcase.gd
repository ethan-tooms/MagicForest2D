extends Node2D
## G-4 rev 3: the forager's skeletal rig on a plain stage, for the owner's quality gate (docs/art/anim/forager_rig.gif).
## Plays idle -> walk -> stop -> pleased -> carry (a dish) -> carry walk -> set down -> back view walk -> idle.
## Record off-screen with tools/art/record_rig.sh (movie maker at fixed 30 fps, a 480x520 window placed off-screen
## through a temporary override.cfg, then frames_to_gif.py).
## User args (after --): --rest  one still of the rest pose with the joints drawn (for the contact sheet)
##                       --rig <name>  another character's rig

const SIZE := Vector2(480, 520)

var rig: Rig2D
var caption: Label
var rest_mode := false
var _joints := false
var _overlay: Node2D


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	rest_mode = args.has("--rest")
	var rig_name := "forager"
	var i := args.find("--rig")
	if i >= 0 and i + 1 < args.size():
		rig_name = args[i + 1]
	RenderingServer.set_default_clear_color(Color("#10142a"))
	var bg := _Backdrop.new()
	bg.size = SIZE
	add_child(bg)
	rig = Rig2D.new()
	rig.position = Vector2(SIZE.x * 0.5, SIZE.y - 50)
	rig.scale = Vector2(0.98, 0.98)
	add_child(rig)
	rig.setup(rig_name)
	caption = Label.new()
	caption.position = Vector2(14, 10)
	caption.add_theme_font_size_override("font_size", 18)
	caption.add_theme_color_override("font_color", Color(0.85, 0.82, 0.7, 0.85))
	add_child(caption)
	if rest_mode:
		rig.clip_name = ""
		_joints = true
		var ov := Node2D.new()
		ov.z_index = 50
		add_child(ov)
		ov.draw.connect(_draw_joints.bind(ov))
		_overlay = ov
		caption.text = "rest pose + joints"
		await _wait(0.2)
		get_tree().quit()
		return
	await _run()
	get_tree().quit()


func _run() -> void:
	_say("idle  (breath, weight shift, blink)")
	rig.play("idle", 0.0)
	await _wait(4.8)
	_say("walk")
	rig.play("walk")
	rig.ground_velocity = Vector2(0, 40)
	await _wait(2.88)
	_say("stop  (follow-through settles)")
	rig.ground_velocity = Vector2.ZERO
	rig.play("idle")
	await _wait(1.2)
	_say("pleased")
	rig.play("pleased")
	await _wait(1.25)
	await _wait(0.7)
	_say("carry a dish")
	var dish: Texture2D = load("res://assets/icons/dishes/glowcap_dumplings.png")
	rig.play("carry")
	await _wait(0.12)
	rig.attach_prop(dish, "prop", Vector2(-1, -1), 0.64, 9.6, "prop", Rect2(0, 54, 127, 106))   # the steamer, not its steam
	await _wait(1.8)
	_say("carry walk")
	rig.play("carry_walk")
	rig.ground_velocity = Vector2(0, 40)
	await _wait(2.16)
	rig.ground_velocity = Vector2.ZERO
	_say("carry")
	rig.play("carry")
	await _wait(1.2)
	_say("set down")
	rig.play("idle")
	var tw := create_tween()
	tw.tween_property(rig.parts.prop.node, "modulate:a", 0.0, 0.18)
	await _wait(0.2)
	rig.detach_prop()
	await _wait(0.7)
	_say("back view walk")
	rig.set_facing("back")
	rig.play("walk", 0.0)
	rig.ground_velocity = Vector2(0, -40)
	await _wait(2.16)
	rig.ground_velocity = Vector2.ZERO
	rig.play("idle")
	await _wait(0.6)
	rig.set_facing("front")
	_say("idle")
	await _wait(1.4)


func _say(s: String) -> void:
	caption.text = s


func _wait(s: float) -> void:
	await get_tree().create_timer(s, true, false, true).timeout


func _process(_delta: float) -> void:
	if _overlay:
		_overlay.queue_redraw()


func _draw_joints(ov: Node2D) -> void:
	for n in rig.bones:
		var b: Bone2D = rig.bones[n]
		var p := ov.to_local(b.global_position)
		var par := b.get_parent()
		if par is Bone2D:
			ov.draw_line(ov.to_local((par as Bone2D).global_position), p, Color(1, 0.9, 0.2, 0.8), 1.5)
		ov.draw_circle(p, 3.0, Color(1, 0.3, 0.2))


class _Backdrop:
	extends Node2D
	var size := Vector2(480, 520)

	func _draw() -> void:
		# a dim stall-night floor: soft pool of light and a contact shadow, nothing to compete with the character
		var c := Vector2(size.x * 0.5, size.y - 50)
		draw_rect(Rect2(0, c.y, size.x, size.y - c.y), Color(0.09, 0.1, 0.17))
		var pts := PackedVector2Array()
		for k in 40:
			var a := TAU * k / 40.0
			pts.append(c + Vector2(cos(a) * 70, sin(a) * 13))
		draw_colored_polygon(pts, Color(0, 0, 0, 0.35))
