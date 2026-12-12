extends Node
## B10 R-3: the night's director. Loads one clearing at a time, fades between them, shows the area card, the camp
## choice hint and the haul summary at home.  godot --path game -- --run [--run-seed=N] [--clearing=<id>]
## Keys: F5 next clearing in the chain (debug) · F9 run graph · Enter (at home) a new night · Esc quit

const FADE := 0.22
const NAMES := {"glowcap": "Glowcap", "fen_pearl_rice": "Fen-pearl rice", "thornberry": "Thornberry",
	"moonroot_sap": "Moonroot sap"}

var clearing: GreyboxClearing
var _fade: ColorRect
var _card: Label
var _sub: Label
var _hud: Label
var _graph: Label
var _summary: PanelContainer
var _busy := false


func _ready() -> void:
	var ui := CanvasLayer.new()
	ui.layer = 20
	add_child(ui)
	_hud = _label(ui, 20, Vector2(24, 18), Color("#e8e4d8"))
	_graph = _label(ui, 18, Vector2(24, 120), Color("#c8d0e8"))
	_graph.visible = false
	_card = _label(ui, 54, Vector2(0, 360), Color("#f0ecdf"))
	_card.size = Vector2(1920, 80)
	_card.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_sub = _label(ui, 26, Vector2(0, 432), Color("#c8c4b8"))
	_sub.size = Vector2(1920, 40)
	_sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_card.modulate.a = 0.0
	_sub.modulate.a = 0.0
	_fade = ColorRect.new()
	_fade.color = Color(0.01, 0.01, 0.03, 1.0)
	_fade.size = Vector2(4000, 3000)
	_fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.add_child(_fade)
	RunState.basket_changed.connect(_update_hud)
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
	if fade_out:
		var t := create_tween()
		t.tween_property(_fade, "color:a", 1.0, FADE)
		await t.finished
	if clearing:
		clearing.queue_free()
		clearing = null
		await get_tree().process_frame
	if id == "home":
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
	lines.append("Lantern: %s   (L)        night %d · seed %d" % ["bright" if RunState.lantern_bright else "dim", RunState.night, RunState.night_seed])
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
	var lines := PackedStringArray(["Home before dawn", ""])
	if RunState.basket.is_empty():
		lines.append("Your basket is empty.")
	for k in RunState.basket:
		lines.append("  %s  ×%d" % [NAMES.get(k, k), RunState.basket[k]])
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
