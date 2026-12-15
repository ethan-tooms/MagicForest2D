extends Node
## B10 R-3 + G-1 + G-2: the director. The day: the home hub (stall, Brannoch's cart, recipe board, forest gate; Tab
## quick menu) -> a night of clearings (each clearing's entry leads back the way you came) -> haul summary -> hub.
##   godot --path game -- --run [--run-seed=N] [--clearing=<id>] [--fresh-save]
## Keys: F5 next clearing (debug) · F8 reset save (debug) · F9 run graph · Esc quit (from the hub)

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
var _oil_lab: Label
var mode := "night"                  # night / summary / hub / market / panel
var hub: GreyboxClearing
var market: Market
var panel: HubPanel
var _ui: CanvasLayer
var _say_box: PanelContainer
var _say_queue: Array = []


func _ready() -> void:
	var ui := CanvasLayer.new()
	ui.layer = 20
	add_child(ui)
	_ui = ui
	_hud = _label(ui, 20, Vector2(24, 18), Color("#e8e4d8"))
	_graph = _label(ui, 18, Vector2(24, 180), Color("#c8d0e8"))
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
	_oil_back.position = Vector2(80, 138)
	_oil_back.size = Vector2(260, 14)
	_oil_back.color = Color(0.05, 0.05, 0.08, 0.8)
	ui.add_child(_oil_back)
	_oil_bar = ColorRect.new()
	_oil_bar.position = Vector2(82, 140)
	_oil_lab = _label(ui, 20, Vector2(24, 130), Color("#e8e4d8"))
	_oil_lab.text = "Oil"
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
	var args := OS.get_cmdline_user_args()
	var night_first: bool = "--g1-probe" in args or "--run-probe" in args or "--run-shots" in args
	for a in args:
		if a.begins_with("--clearing="):
			night_first = true
	if night_first:
		Progress.save_enabled = false
		RunState.new_night(seed_v)
		RunState.trail.append(start)
		_load(start, RunGraph.node(start)["entry"], false)
	else:
		_go_hub(false)
	if "--no-kit" in args:
		GreyboxClearing.KIT_ON = false         # G-4: kits are on by default (D-080); this gives the greybox back
	if "--g2-shots" in args:
		var g2s := preload("res://scripts/meta/g2_shots.gd").new()
		g2s.main = self
		add_child(g2s)
	if "--pim-sample" in args:                 # G-4 (D-081): Pim's animation sample (record with --write-movie)
		var ps := preload("res://scripts/meta/pim_sample.gd").new()
		ps.main = self
		add_child(ps)
	if "--g3-shots" in args:
		var g3s := preload("res://scripts/meta/g3_shots.gd").new()
		g3s.main = self
		add_child(g3s)
	if "--g2-probe" in args:
		Progress.save_enabled = false
		var g2 := preload("res://scripts/meta/g2_probe.gd").new()
		g2.main = self
		add_child(g2)
	if "--g4-probe" in args or "--g4-compare" in args:
		Progress.save_enabled = false
		var g4 := preload("res://scripts/meta/g4_probe.gd").new()
		g4.main = self
		g4.compare = "--g4-compare" in args
		add_child(g4)
	if "--g3-probe" in args:
		Progress.save_enabled = false
		var g3 := preload("res://scripts/meta/g3_probe.gd").new()
		g3.main = self
		add_child(g3)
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


func _fade_out() -> void:
	var t := create_tween()
	t.tween_property(_fade, "color:a", 1.0, FADE)
	await t.finished


func _fade_in() -> void:
	var t := create_tween()
	t.tween_property(_fade, "color:a", 0.0, FADE)


func _clear_scene() -> void:
	for n in [clearing, hub, market]:
		if n != null and is_instance_valid(n):
			n.queue_free()
	clearing = null
	hub = null
	market = null
	await get_tree().process_frame


func _load(id: String, slot: String, fade_out := true) -> void:
	_busy = true
	RunState.running = false
	if fade_out:
		await _fade_out()
	await _clear_scene()
	if id == "home":
		RunState.current = "home"
		mode = "summary"
		_show_summary()
		_busy = false
		return
	mode = "night"
	var first_in_area := RunState.enter(id)
	_mark_reached(id)
	clearing = GreyboxClearing.new()
	clearing.name = id
	add_child(clearing)
	var lay := ClearingLayout.build(id, RunState.night_seed)
	# G-2: the entry leads back the way you came (the walk home costs oil too, like surfacing in Dave the Diver)
	var entry: Dictionary = lay["exits"][lay["entry"]]
	if not entry.has("to"):
		var prev: String = RunState.trail[RunState.trail.size() - 2] if RunState.trail.size() >= 2 else "home"
		entry["to"] = prev
		entry["to_slot"] = _slot_toward(prev, id)
		entry["back"] = true
	clearing.setup(lay)
	clearing.spawn_at(slot)
	clearing.exit_reached.connect(_on_exit)
	clearing.caught.connect(_on_caught)
	clearing.message.connect(toast)
	clearing.story.connect(_on_story)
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


func _mark_reached(id: String) -> void:
	"""G-3: milestone flags (story and Ivette's arrival) and the Almanac's place pages."""
	var area := RunGraph.area_of(id)
	var place := "waystone" if RunGraph.node(id)["kind"] == "camp" else area
	if int(Progress.almanac.get("place:" + place, 0)) == 0:
		Progress.almanac["place:" + place] = 1
		if place != "hollow":
			toast("New Almanac page: " + String(AlmanacPanel.PLACES[place]))
	Progress.set_flag("reached_" + place)
	if area in ["fen", "thorn"]:
		Progress.set_flag("reached_edge")


func _on_story(kind: String, id: String) -> void:
	"""G-3: Odile's notes and her camp read as a short scene; the night holds still while you read."""
	if kind == "camp":
		say(Dialogue.scene("camp"))
		Progress.almanac["place:waystone"] = 1
	else:
		if not id in Progress.notes:
			Progress.notes.append(id)
		var lines: Array = [{"speaker": "forager", "text": "\"%s\"  (O.)" % String(Dialogue.note(id).get("text", ""))}]
		lines.append_array(Dialogue.pick("note_found"))
		say(lines)
	Progress.save_game()


func _show_card(title: String, sub: String) -> void:
	_card.text = title
	_sub.text = sub
	var t := create_tween()
	t.tween_property(_card, "modulate:a", 1.0, 0.5)
	t.parallel().tween_property(_sub, "modulate:a", 1.0, 0.5)
	t.tween_interval(2.2)
	t.tween_property(_card, "modulate:a", 0.0, 0.8)
	t.parallel().tween_property(_sub, "modulate:a", 0.0, 0.8)


func _slot_toward(from_id: String, to_id: String) -> String:
	"""The exit slot in from_id that leads to to_id (where you arrive when walking back)."""
	if from_id == "home":
		return ""
	var ex: Dictionary = RunGraph.node(from_id)["exits"]
	for sl in ex:
		if String(ex[sl][0]) == to_id:
			return String(sl)
	return String(RunGraph.node(from_id)["entry"])


func _on_exit(slot: String) -> void:
	if _busy or clearing == null:
		return
	var e: Dictionary = clearing.L["exits"][slot]
	var to := String(e["to"])
	if e.get("back", false):
		RunState.trail.pop_back()
	elif to != "home":
		RunState.trail.append(to)
	_load.call_deferred(to, String(e.get("to_slot", "")))


func _process(_delta: float) -> void:
	var w := 0.0
	var f := 0.0
	if clearing and is_instance_valid(clearing):
		w = clearing.warning
		f = clearing.flash
	(_vignette.material as ShaderMaterial).set_shader_parameter("warn", w)
	(_vignette.material as ShaderMaterial).set_shader_parameter("flash", f)
	var night := mode == "night"
	_oil_bar.visible = night
	_oil_back.visible = night
	_oil_lab.visible = night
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
	if RunState.lantern == "out":           # no light at all: it drags you to the edge of the forest
		_load.call_deferred("home", "")
		return
	var entry := String(clearing.L["entry"])
	var exits: Dictionary = clearing.L["exits"]
	var pick := ""
	for sl in exits:
		if sl != entry:
			pick = sl
			break
	if pick == "":
		pick = exits.keys()[0]
	var to := String(exits[pick]["to"])
	if exits[pick].get("back", false):
		RunState.trail.pop_back()
	elif to != "home":
		RunState.trail.append(to)
	_load.call_deferred(to, String(exits[pick].get("to_slot", "")))


func _on_dawn() -> void:
	toast("Dawn. The forest sweeps you home.")
	_load.call_deferred("home", "")


func _update_hud() -> void:
	var lines := PackedStringArray()
	if mode != "night":
		if mode == "hub" or mode == "panel":
			_hud.text = "Day %d  ·  Home  ·  %d coins  ·  reputation %d%%\nTonight: %s\nWalk to a station and press E, or Tab for the quick menu" % [
				Progress.day, Progress.coins, int(Progress.reputation * 100.0), Conditions.label()]
		else:
			_hud.text = ""
		return
	var id := RunState.current
	if id != "" and RunGraph.NODES.has(id):
		var n := RunGraph.node(id)
		lines.append("%s  ·  %s" % [RunGraph.AREAS[n["area"]]["name"], n["title"]])
	var items := PackedStringArray()
	for k in RunState.basket:
		items.append("%s ×%d" % [NAMES.get(k, k), RunState.basket[k]])
	lines.append("Basket %d/%d: " % [RunState.total(), RunState.capacity()] + (", ".join(items) if not items.is_empty() else "empty"))
	if not RunState.found.is_empty():
		var mats := PackedStringArray()
		for m in RunState.found:
			mats.append("%s ×%d" % [Progress.E["materials"][m]["name"], RunState.found[m]])
		lines[lines.size() - 1] += "   ·   Found: " + ", ".join(mats)
	var mins := int(RunState.clock * 8.0 * 60.0)          # moonrise 22:00 to dawn 06:00
	lines.append("Tonight: %s" % Conditions.label())
	lines.append("Lantern: %s  (L bright/dim%s%s)   Lures: %d (F)   V sketch · J Almanac   %02d:%02d   day %d · seed %d" % [RunState.lantern,
		" · Q shutter" if RunState.has_shutter() else "", " · R lens" if int(Progress.gear.get("lens", 0)) > 0 else "",
		RunState.lures, (22 + mins / 60) % 24, mins % 60, Progress.day, RunState.night_seed])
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
	for m in RunState.found:
		lines.append("  %s  ×%d   (for Brannoch's cart)" % [Progress.E["materials"][m]["name"], RunState.found[m]])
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
	lines.append("Press Enter to go home to the yard")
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
				if mode == "summary" and _summary and is_instance_valid(_summary):
					finish_night()
			KEY_F8:
				if mode == "hub":
					Progress.reset()
					Progress.save_game()
					toast("Save reset (debug)")
			KEY_F5:
				if clearing and not _busy:
					var exits: Dictionary = RunGraph.node(RunState.current)["exits"]
					var s: String = exits.keys()[0]
					if String(exits[s][0]) != "home":
						RunState.trail.append(String(exits[s][0]))
					_load(String(exits[s][0]), String(exits[s][1]))
			KEY_F9:
				_graph.visible = not _graph.visible
			KEY_ESCAPE:
				if mode == "hub" or mode == "night":
					print("quit: Esc pressed (%s)" % mode)
					get_tree().quit()
	if mode == "hub" and event.is_action_pressed("quick_menu"):
		open_panel("quick")
	elif (mode == "hub" or mode == "night") and event.is_action_pressed("almanac") and not _busy and _say_box == null:
		get_viewport().set_input_as_handled()
		open_panel("almanac")
	elif _say_box != null and (event.is_action_pressed("interact") or event.is_action_pressed("ui_accept")):
		get_viewport().set_input_as_handled()
		_next_say()


# ------------------------------------------------------------------ G-2: the day between nights
func finish_night() -> void:
	"""Haul summary -> pantry; Brannoch teaches recipes for new ingredients; then the yard."""
	if _summary:
		_summary.queue_free()
		_summary = null
	var taught := Progress.end_night(RunState.items, RunState.found)
	RunState.items.clear()
	RunState.found.clear()
	await _go_hub(true)
	morning(taught)


func morning(taught: Array) -> void:
	"""G-3: what's said when you come home. Story scenes first, then Brannoch's greeting, then new recipes."""
	if Progress.flag("camp_found") and not Progress.flag("act3"):
		say(Dialogue.scene("camp_brannoch"))
	elif Progress.flag("reached_edge") and not Progress.flag("met_ivette"):
		say(Dialogue.scene("ivette_arrival"))
		Ivette.restock()
		_rebuild_hub_stations()
	elif taught.is_empty() or Progress.day != 2:
		say(Dialogue.pick("hub_greeting"))
	for r in taught:
		say(Dialogue.pick("recipe_taught", {"dish": Progress.recipe(r)["name"]}))


func _go_hub(fade := true) -> void:
	_busy = true
	RunState.running = false
	if fade:
		await _fade_out()
	await _clear_scene()
	mode = "hub"
	RunState.current = "hub"
	RunState.lantern = "bright"
	RunState.oil = 1.0
	hub = GreyboxClearing.new()
	hub.name = "Hub"
	add_child(hub)
	hub.setup(HubLayout.build())
	for st in HubLayout.stations():
		hub.add_station(st)
	hub.spawn_at("s")
	hub.station_used.connect(use_station)
	hub.message.connect(toast)
	Progress.save_game()
	_update_hud()
	_fade_in()
	_show_card("Day %d · Home" % Progress.day, "Tonight: %s   ·   %d coins   ·   Tab: quick menu" % [Conditions.label(), Progress.coins])
	_busy = false


func use_station(id: String) -> void:
	if mode != "hub" or _busy:
		return
	match id:
		"stall":
			if Progress.stall_opened_today:
				toast("You've already run the stall today")
			elif Progress.recipes_known.all(func(r): return Progress.servings(r) == 0):
				toast("Nothing in the pantry you can cook. Forage first, or check the recipe board")
			else:
				open_market()
		"cart":
			open_panel("cart")
		"board":
			open_panel("board")
		"gate":
			set_out()
		"desk":
			Ivette.restock()
			open_panel("desk")
		"help":
			open_panel("help")
		"almanac":
			open_panel("almanac")


func open_panel(kind: String) -> void:
	if panel != null and is_instance_valid(panel) and not panel.is_queued_for_deletion():
		return
	var titles := {"cart": "Brannoch's cart", "board": "Recipe board", "quick": "Day %d" % Progress.day,
		"desk": "Ivette's desk", "almanac": "The Forager's Almanac", "help": "Help Wanted"}
	panel = {"cart": CartPanel, "board": RecipePanel, "quick": QuickMenu, "desk": DeskPanel, "almanac": AlmanacPanel,
		"help": HelpPanel}[kind].new()
	_ui.add_child(panel)
	var back_to := mode if mode == "night" else "hub"
	if back_to == "night":
		get_tree().paused = true                 # the Almanac pauses the forest
		panel.process_mode = Node.PROCESS_MODE_ALWAYS
	if hub:
		hub.player.input_enabled = false
	mode = "panel"
	var this_panel := panel
	panel.closed.connect(func():
		if panel != this_panel and panel != null and is_instance_valid(panel) and not panel.is_queued_for_deletion():
			return                         # another panel already took over (quick menu -> station)
		get_tree().paused = false
		mode = back_to
		if hub:
			hub.player.input_enabled = true
			_rebuild_hub_stations()            # buying tables or the pot can open the Help Wanted board
		_update_hud())
	panel.choose.connect(func(sid: String): use_station.call_deferred(sid))
	panel.open(titles[kind], Vector2(460, 90), Vector2(1000, 0))


func open_market() -> void:
	_busy = true
	await _fade_out()
	await _clear_scene()
	mode = "market"
	market = Market.new()
	add_child(market)
	market.finished.connect(func():
		await _go_hub(true)
		_rebuild_hub_stations()                  # a new table or the pot can open the Help Wanted board
		say(Progress.take_pending_say()))        # G-4: heart lines and Kinship scenes play at home, in the say box
	_update_hud()
	_fade_in()
	_busy = false


func set_out() -> void:
	"""The forest gate: leftovers age a day, a new night begins at the root arch."""
	if _busy:
		return
	Progress.set_out()
	RunState.new_night()
	RunState.trail.append(RunGraph.START)
	await _load(RunGraph.START, RunGraph.node(RunGraph.START)["entry"], true)
	if Conditions.moon(Progress.day) == "full" and not Progress.flag("bell_rung"):
		Progress.set_flag("bell_rung")         # G-3 story beat 1b: the bell rings on the first full moon
		var b := Dialogue.pick("bell")
		toast(String(b[0]["text"]) if not b.is_empty() else "")


func _rebuild_hub_stations() -> void:
	"""A station appeared (Ivette's desk): add any station the yard doesn't have yet."""
	if hub == null:
		return
	var have := []
	for sp in hub.spawns:
		if sp.get("kind", "") == "station":
			have.append(String(sp["id"]))
	for st in HubLayout.stations():
		if not String(st["id"]) in have:
			hub.add_station(st)


func say(lines: Array) -> void:
	"""Someone talks (portrait + line); E or Enter for the next line. A line is {speaker, text} or a plain string
	(Brannoch)."""
	for ln in lines:
		_say_queue.append(ln if ln is Dictionary else {"speaker": "brannoch", "text": String(ln)})
	if _say_box == null:
		_next_say()


func _next_say() -> void:
	if _say_box:
		_say_box.queue_free()
		_say_box = null
	if hub and mode == "hub":
		hub.player.input_enabled = _say_queue.is_empty()
	if clearing and mode == "night":
		clearing.player.input_enabled = _say_queue.is_empty()
		RunState.running = _say_queue.is_empty()      # the clock and oil wait while you read
	if _say_queue.is_empty():
		return
	if hub:
		hub.player.input_enabled = false
	if clearing and mode == "night":
		clearing.player.input_enabled = false
		RunState.running = false
	_say_box = UIKit.panel(Vector2(360, 760), Vector2(1200, 0))
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 18)
	_say_box.add_child(h)
	var ln: Dictionary = _say_queue.pop_front()
	var sp := Dialogue.speaker(String(ln["speaker"]))
	var tex := TextureRect.new()
	if String(sp.get("portrait", "")) != "":
		tex.texture = load(String(sp["portrait"]))
	tex.custom_minimum_size = Vector2(170, 140)
	tex.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	tex.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	h.add_child(tex)
	var txt := String(ln["text"]) if ln["speaker"] == "forager" else "%s: \"%s\"" % [sp["name"], ln["text"]]
	var l := UIKit.label(txt + "\n\n(E to continue)", 23)
	l.custom_minimum_size = Vector2(940, 0)
	h.add_child(l)
	_ui.add_child(_say_box)


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST:
		print("quit: the window was closed")
