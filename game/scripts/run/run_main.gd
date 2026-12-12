extends Node
## B10 R-3: the night's director. Loads one clearing at a time, fades between them, shows the area card, the camp
## choice hint and the haul summary at home.  godot --path game -- --run [--run-seed=N] [--clearing=<id>]
## Keys: F5 next clearing in the chain (debug) · F9 run graph · Enter (at home) a new night · Esc quit

const FADE := 0.22
const NAMES := {"glowcap": "Glowcap", "fen_pearl_rice": "Fen-pearl rice", "thornberry": "Thornberry",
	"moonroot_sap": "Moonroot sap", "tallow": "Tallow"}

var clearing: GreyboxClearing
var _fade: ColorRect
var _card: Label
var _sub: Label
var _hud: Label
var _graph: Label
var _summary: PanelContainer
var _busy := false
var _toast: Label
var _vignette: ColorRect
var _oil_bar: ColorRect
var _oil_back: ColorRect


func _ready() -> void:
	var ui := CanvasLayer.new()
	ui.layer = 20
	add_child(ui)
	_hud = _label(ui, 20, Vector2(24, 18), Color("#e8e4d8"))
	_graph = _label(ui, 18, Vector2(24, 160), Color("#c8d0e8"))
	_graph.visible = false
	_card = _label(ui, 54, Vector2(0, 360), Color("#f0ecdf"))
	_card.size = Vector2(1920, 80)
	_card.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_sub = _label(ui, 26, Vector2(0, 432), Color("#c8c4b8"))
	_sub.size = Vector2(1920, 40)
	_sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_card.modulate.a = 0.0
	_sub.modulate.a = 0.0
	_vignette = ColorRect.new()
	_vignette.size = Vector2(1920, 1080)
	_vignette.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var vm := ShaderMaterial.new()
	var vs := Shader.new()
	vs.code = """shader_type canvas_item;
uniform float warn = 0.0;
uniform float flash = 0.0;
void fragment() {
	vec2 d = UV - 0.5;
	float r = length(d * vec2(1.78, 1.0));
	float edge = smoothstep(0.35, 0.95, r);
	vec3 col = mix(vec3(0.0), vec3(0.9, 0.2, 0.15), flash);
	COLOR = vec4(col, clamp(edge * (warn * 0.95 + flash * 0.6), 0.0, 1.0));
}"""
	vm.shader = vs
	_vignette.material = vm
	ui.add_child(_vignette)
	_oil_back = ColorRect.new()
	_oil_back.position = Vector2(70, 101)
	_oil_back.size = Vector2(260, 14)
	_oil_back.color = Color(0.05, 0.05, 0.08, 0.8)
	ui.add_child(_oil_back)
	_oil_bar = ColorRect.new()
	_oil_bar.position = Vector2(72, 103)
	_oil_bar.size = Vector2(256, 10)
	_oil_bar.color = Color("#ffb066")
	ui.add_child(_oil_bar)
	_toast = _label(ui, 28, Vector2(0, 930), Color("#f4e8d0"))
	_toast.size = Vector2(1920, 40)
	_toast.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_toast.modulate.a = 0.0
	_fade = ColorRect.new()
	_fade.color = Color(0.01, 0.01, 0.03, 1.0)
	_fade.size = Vector2(4000, 3000)
	_fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.add_child(_fade)
	RunState.basket_changed.connect(_update_hud)
	RunState.dawn.connect(_on_dawn)
	RunState.lantern_died.connect(func(): toast("Your lantern is out. Something in the dark has noticed."))
	var seed_v := -1
	var start := RunGraph.START
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--run-seed="):
			seed_v = int(a.get_slice("=", 1))
		elif a.begins_with("--clearing="):
			start = a.get_slice("=", 1)
	RunState.new_night(seed_v)
	_load(start, RunGraph.node(start)["entry"], false)
	if "--run-probe" in OS.get_cmdline_user_args():
		var pr := preload("res://scripts/run/run_probe.gd").new()
		pr.main = self
		add_child(pr)
	if "--g1-probe" in OS.get_cmdline_user_args():
		var gp := preload("res://scripts/run/g1_probe.gd").new()
		gp.main = self
		add_child(gp)
	if "--run-shots" in OS.get_cmdline_user_args():
		var cap := preload("res://scripts/run/run_shots.gd").new()
		cap.main = self
		add_child(cap)


func _label(parent: Node, size_px: int, pos: Vector2, col: Color) -> Label:
	var l := Label.new()
	l.position = pos
	l.add_theme_font_size_override("font_size", size_px)
	l.add_theme_color_override("font_color", col)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.85))
	l.add_theme_constant_override("outline_size", 8)
	parent.add_child(l)
	return l


func _load(id: String, slot: String, fade_out := true) -> void:
	_busy = true
	RunState.running = false
	if fade_out:
		var t := create_tween()
		t.tween_property(_fade, "color:a", 1.0, FADE)
		await t.finished
	if clearing:
		clearing.queue_free()
		clearing = null
		await get_tree().process_frame
	if id == "home":
		RunState.current = "home"
		_show_summary()
		_busy = false
		return
	var first_in_area := RunState.enter(id)
	clearing = GreyboxClearing.new()
	clearing.name = id
	add_child(clearing)
	clearing.setup(ClearingLayout.build(id, RunState.night_seed))
	clearing.spawn_at(slot)
	clearing.exit_reached.connect(_on_exit)
	clearing.caught.connect(_on_caught)
	clearing.message.connect(toast)
	RunState.running = true
	_update_hud()
	var t2 := create_tween()
	t2.tween_property(_fade, "color:a", 0.0, FADE)
	_busy = false
	var n := RunGraph.node(id)
	if first_in_area:
		_show_card(RunGraph.AREAS[n["area"]]["name"], String(n["title"]))
	elif n["kind"] == "camp":
		_show_card(String(n["title"]), "West: go home with your basket.   North: push deeper.")


func _show_card(title: String, sub: String) -> void:
	_card.text = title
	_sub.text = sub
	var t := create_tween()
	t.tween_property(_card, "modulate:a", 1.0, 0.5)
	t.parallel().tween_property(_sub, "modulate:a", 1.0, 0.5)
	t.tween_interval(2.2)
	t.tween_property(_card, "modulate:a", 0.0, 0.8)
	t.parallel().tween_property(_sub, "modulate:a", 0.0, 0.8)


func _on_exit(slot: String) -> void:
	if _busy or clearing == null:
		return
	var e: Dictionary = clearing.L["exits"][slot]
	_load.call_deferred(String(e["to"]), String(e.get("to_slot", "")))


func _process(_delta: float) -> void:
	var w := 0.0
	var f := 0.0
	if clearing and is_instance_valid(clearing):
		w = clearing.warning
		f = clearing.flash
	(_vignette.material as ShaderMaterial).set_shader_parameter("warn", w)
	(_vignette.material as ShaderMaterial).set_shader_parameter("flash", f)
	_oil_bar.size.x = 256.0 * RunState.oil
	_oil_bar.color = Color("#ff5a40") if RunState.oil < 0.2 else Color("#ffb066")
	if Engine.get_process_frames() % 15 == 0:
		_update_hud()


func toast(text: String) -> void:
	_toast.text = text
	var t := create_tween()
	t.tween_property(_toast, "modulate:a", 1.0, 0.2)
	t.tween_interval(2.4)
	t.tween_property(_toast, "modulate:a", 0.0, 0.6)


func _on_caught() -> void:
	if _busy or clearing == null:
		return
	toast("The Gloamjaw drags you away into the dark...")
	var entry := String(clearing.L["entry"])
	var exits: Dictionary = clearing.L["exits"]
	var pick := ""
	for sl in exits:
		if sl != entry:
			pick = sl
			break
	if pick == "":
		pick = exits.keys()[0]
	_load.call_deferred(String(exits[pick]["to"]), String(exits[pick].get("to_slot", "")))


func _on_dawn() -> void:
	toast("Dawn. The forest sweeps you home.")
	_load.call_deferred("home", "")


func _update_hud() -> void:
	var lines := PackedStringArray()
	var id := RunState.current
	if id != "" and RunGraph.NODES.has(id):
		var n := RunGraph.node(id)
		lines.append("%s  ·  %s" % [RunGraph.AREAS[n["area"]]["name"], n["title"]])
	var items := PackedStringArray()
	for k in RunState.basket:
		items.append("%s ×%d" % [NAMES.get(k, k), RunState.basket[k]])
	lines.append("Basket: " + (", ".join(items) if not items.is_empty() else "empty"))
	var mins := int(RunState.clock * 8.0 * 60.0)          # moonrise 22:00 to dawn 06:00
	lines.append("Lantern: %s  (L bright/dim · Q shutter)   Lures: %d (F)   %02d:%02d   night %d · seed %d" % [RunState.lantern,
		RunState.lures, (22 + mins / 60) % 24, mins % 60, RunState.night, RunState.night_seed])
	lines.append("Oil:")
	_hud.text = "\n".join(lines)
	var g := PackedStringArray(["Run graph (F9):"])
	for nid in RunGraph.NODES:
		var nn: Dictionary = RunGraph.NODES[nid]
		var outs := PackedStringArray()
		for s in nn["exits"]:
			outs.append("%s→%s" % [s, nn["exits"][s][0]])
		g.append("%s %s  %s" % ["▶" if nid == id else ("·" if nid in RunState.path else " "), nid, ", ".join(outs)])
	_graph.text = "\n".join(g)


func _show_summary() -> void:
	if _summary:
		_summary.queue_free()
	_summary = PanelContainer.new()
	_summary.position = Vector2(660, 260)
	_summary.custom_minimum_size = Vector2(600, 0)
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color("#16141e")
	sb.border_color = Color("#ffb066")
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(10)
	sb.set_content_margin_all(28)
	_summary.add_theme_stylebox_override("panel", sb)
	var v := VBoxContainer.new()
	_summary.add_child(v)
	var lines := PackedStringArray(["Swept home at dawn" if RunState.ended == "dawn" else "Home before dawn", ""])
	RunState.running = false
	if RunState.basket.is_empty():
		lines.append("Your basket is empty.")
	var qsum := {}
	for it in RunState.items:
		qsum[it["id"]] = float(qsum.get(it["id"], 0.0)) + float(it["q"])
	for k in RunState.basket:
		var avg := float(qsum[k]) / float(RunState.basket[k])
		lines.append("  %s  ×%d   quality %d%%" % [NAMES.get(k, k), RunState.basket[k], int(round(avg * 100.0))])
	lines.append("")
	lines.append("Oil left: %d%%" % int(round(RunState.oil * 100.0)))
	if not RunState.losses.is_empty():
		lines.append("What the night cost you:")
		for ls in RunState.losses:
			lines.append("  · " + ls)
	lines.append("")
	var route := PackedStringArray()
	for p in RunState.path:
		route.append(RunGraph.node(p)["title"])
	lines.append("Route: " + " → ".join(route))
	lines.append("")
	lines.append("Press Enter to start a new night")
	var l := Label.new()
	l.text = "\n".join(lines)
	l.add_theme_font_size_override("font_size", 24)
	l.add_theme_color_override("font_color", Color("#ece6d6"))
	v.add_child(l)
	_fade.get_parent().add_child(_summary)
	_update_hud()


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		match (event as InputEventKey).physical_keycode:
			KEY_ENTER, KEY_KP_ENTER:
				if RunState.current == "home" or (_summary and is_instance_valid(_summary)):
					_summary.queue_free()
					_summary = null
					RunState.new_night()
					_load(RunGraph.START, RunGraph.node(RunGraph.START)["entry"], true)
			KEY_F5:
				if clearing and not _busy:
					var exits: Dictionary = RunGraph.node(RunState.current)["exits"]
					var s: String = exits.keys()[0]
					_load(String(exits[s][0]), String(exits[s][1]))
			KEY_F9:
				_graph.visible = not _graph.visible
			KEY_ESCAPE:
				get_tree().quit()
