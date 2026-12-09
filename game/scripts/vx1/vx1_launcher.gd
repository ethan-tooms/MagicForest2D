extends Control
## VX-1 launcher: pick a prototype with 1 / 2 / 3, Esc returns here.
##
## Command line (used for captures and benchmarks):
##   godot --path game -- --proto=p1 [--capture | --demo]
##   --capture : screenshots (lantern on/dimmed + enlarged crop), 12 s benchmark, quit
##   --demo    : scripted idle + walk for movie recording (use with --write-movie)

const PROTOTYPES := {
	"p1": {"scene": "res://scenes/vx1/p1_storybook_2d.tscn", "label": "P1  Ink Storybook 2D"},
	"p2": {"scene": "res://scenes/vx1/p2_diorama_3d.tscn", "label": "P2  Painterly Diorama 3D"},
	"p3": {"scene": "res://scenes/vx1/p3_hybrid.tscn", "label": "P3  Hybrid (3D world, 2D characters)"},
}

var _current: Node


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	var proto := ""
	var mode := ""
	for a in args:
		if a.begins_with("--proto="):
			proto = a.get_slice("=", 1)
		elif a == "--capture" or a == "--demo":
			mode = a.substr(2)
	_build_menu()
	if proto != "":
		_open(proto, mode)


func _build_menu() -> void:
	var box := VBoxContainer.new()
	box.position = Vector2(120, 120)
	box.add_theme_constant_override("separation", 18)
	add_child(box)
	var title := Label.new()
	title.text = "Night Market Forager — VX-1 visual exploration"
	title.add_theme_font_size_override("font_size", 42)
	box.add_child(title)
	for key in PROTOTYPES:
		var b := Button.new()
		b.text = "%s   (key %s)" % [PROTOTYPES[key].label, key.substr(1)]
		b.add_theme_font_size_override("font_size", 28)
		b.pressed.connect(_open.bind(key, ""))
		box.add_child(b)
	var hint := Label.new()
	hint.text = "In a prototype: WASD / arrows move · Shift run · L dim lantern · F3 stats · Esc back"
	hint.add_theme_font_size_override("font_size", 22)
	box.add_child(hint)


func _open(key: String, mode: String) -> void:
	if not PROTOTYPES.has(key) or not ResourceLoader.exists(PROTOTYPES[key].scene):
		push_warning("Prototype %s is not built yet." % key)
		return
	_close()
	_current = load(PROTOTYPES[key].scene).instantiate()
	get_tree().root.add_child.call_deferred(_current)
	visible = false
	if mode == "capture":
		var cap := preload("res://scripts/vx1/vx1_capture.gd").new()
		cap.proto_key = key
		cap.target = _current
		get_tree().root.add_child.call_deferred(cap)
	elif mode == "demo":
		_current.set_meta("demo", true)


func _close() -> void:
	if is_instance_valid(_current):
		_current.queue_free()
	_current = null
	visible = true


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("back_to_menu"):
		_close()
	for i in 3:
		if event.is_action_pressed("prototype_%d" % (i + 1)):
			_open("p%d" % (i + 1), "")
