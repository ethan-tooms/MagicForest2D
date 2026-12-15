class_name AlmanacPanel
extends HubPanel
## G-3: the Forager's Almanac (J, or the quick menu). Creatures (behaviours sketched with V), ingredients brought home,
## places visited, and Odile's notes. The open book is the owner's generated Almanac art; the pages get paper panels
## for text. Opened during a night it pauses the forest.

const CREATURES := {
	"moths": {"name": "Lampwick moths", "b": {"drift": "drifting", "swarm": "swarming a lantern", "lure": "chasing a thrown light"}},
	"brambleback": {"name": "Brambleback", "b": {"graze": "grazing", "stamp": "stamping (about to charge)", "retreat": "retreating"}},
	"glasswader": {"name": "Glasswader", "b": {"wade": "wading", "stalk": "stalking a reflection", "shriek": "shrieking"}},
	"gloamjaw": {"name": "Gloamjaw", "b": {"false_light": "hanging false lights", "creep": "creeping in the dark"}},
}
const PLACES := {"hollow": "Glowcap Hollow", "fen": "Mirror Fen", "thorn": "Thornwood", "waystone": "The Waystone camp", "deep": "Moonroot Deep"}
const TABS := ["Creatures", "Ingredients", "Places", "Odile's notes"]
const PAPER := Color("#ecdcc0")
const INK := Color("#3a2a3a")

var tab := 0
var sel := ""
var _right: VBoxContainer


func open(_title: String, _pos := Vector2.ZERO, _size := Vector2.ZERO) -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	process_mode = Node.PROCESS_MODE_ALWAYS
	var dim := ColorRect.new()
	dim.color = Color(0, 0, 0, 0.6)
	dim.size = Vector2(1920, 1080)
	add_child(dim)
	var book := TextureRect.new()
	book.texture = load("res://assets/ui/almanac_book.png")
	book.position = Vector2(192, 36)
	book.size = Vector2(1536, 1024)
	book.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	add_child(book)
	for r in [Rect2(192 + 175, 36 + 100, 570, 760), Rect2(192 + 800, 36 + 100, 570, 760)]:
		var p := Panel.new()
		var sb := StyleBoxFlat.new()
		sb.bg_color = Color(PAPER, 0.94)
		sb.set_corner_radius_all(14)
		p.add_theme_stylebox_override("panel", sb)
		p.position = r.position
		p.size = r.size
		add_child(p)
	var left := VBoxContainer.new()
	left.position = Vector2(192 + 200, 36 + 120)
	left.custom_minimum_size = Vector2(520, 0)
	left.add_theme_constant_override("separation", 6)
	add_child(left)
	var tabs := HBoxContainer.new()
	left.add_child(tabs)
	for i in _tabs().size():
		var b := _ink_button(_tabs()[i], _tab.bind(i), 18, i == tab)
		tabs.add_child(b)
	box = VBoxContainer.new()
	box.add_theme_constant_override("separation", 4)
	left.add_child(box)
	_right = VBoxContainer.new()
	_right.position = Vector2(192 + 830, 36 + 125)
	_right.custom_minimum_size = Vector2(510, 0)
	_right.add_theme_constant_override("separation", 10)
	add_child(_right)
	var hint := UIKit.label("J or Esc: close", 16, INK, false)
	hint.position = Vector2(192 + 200, 36 + 830)
	add_child(hint)
	refresh()


func _ink(t: String, size := 20, col := INK) -> Label:
	var l := UIKit.label(t, size, col)
	return l


func _ink_button(t: String, cb: Callable, size := 20, on := false) -> Button:
	var b := Button.new()
	b.text = t
	b.flat = true
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.add_theme_font_size_override("font_size", size)
	for st in ["font_color", "font_hover_color", "font_focus_color", "font_pressed_color"]:
		b.add_theme_color_override(st, Color("#8a2a2a") if (on or st != "font_color") else INK)
	b.pressed.connect(cb)
	return b


const REGULARS := {
	"pim": {"name": "Pim", "what": "A whisperling. Pays in buttons, sometimes generously.",
		"quirk": "Pockets a glowing dish left on the pass too long.", "wont": "Won't eat anything bitter.", "tips": "Buttons"},
	"toad": {"name": "The Tallowtoads", "what": "Wax-sweating toad spirits. Always two, always the same order.",
		"quirk": "Serve both within a few seconds of each other for a bigger tip.", "wont": "Won't eat anything smoky.", "tips": "Tallow"},
	"warden": {"name": "The Warden Who Visits", "what": "Silent, enormous, gentle. Takes a whole table and eats slowly.",
		"quirk": "While it's seated, nobody's patience drops below half.", "wont": "Won't eat anything from Thornwood.", "tips": "Warden moss"},
}
const UNLOCKS := ["Their page in the Almanac", "They visit more often", "They can be hired as a server", "A story, after closing", "A gift"]


func _tabs() -> Array:
	"""G-4 (D-075): the Regulars tab appears once any regular has reached their first heart."""
	var t: Array = TABS.duplicate()
	if REGULARS.keys().any(func(w): return Progress.kin_reached(w, 1)):
		t.append("Regulars")
	return t


func _tab(i: int) -> void:
	tab = i
	sel = ""
	for c in get_children():
		c.queue_free()
	open("")


func build() -> void:
	match tab:
		0:
			for c in CREATURES:
				var seen := 0
				for b in CREATURES[c]["b"]:
					seen += Progress.sketches(c, b)
				var nm: String = CREATURES[c]["name"] if seen > 0 else "???"
				box.add_child(_ink_button("%s   %s" % [nm, _done_mark(c)], _show.bind(c), 21, sel == c))
		1:
			if Progress.seen.is_empty():
				box.add_child(_ink("Nothing brought home yet.", 19))
			for id in Progress.seen:
				box.add_child(_ink_button(String(Progress.E["ingredients"][id]["name"]), _show.bind(String(id)), 21, sel == id))
		2:
			for p in PLACES:
				var been := int(Progress.almanac.get("place:" + p, 0)) > 0
				box.add_child(_ink_button(PLACES[p] if been else "???", _show.bind(p), 21, sel == p))
		3:
			if Progress.notes.is_empty():
				box.add_child(_ink("No notes yet. Somewhere off the paths, maybe.", 19))
			for n in Progress.notes:
				box.add_child(_ink_button("A note (%s)" % PLACES.get(String(Dialogue.note(n).get("area", "")), "?"), _show.bind(String(n)), 21, sel == n))
		4:
			for w in REGULARS:
				if Progress.kin_reached(w, 1):
					var h := int(floor(Progress.hearts(w)))
					box.add_child(_ink_button("%s   %s" % [REGULARS[w]["name"], "♥".repeat(h) + "♡".repeat(5 - h)], _show.bind(String(w)), 21, sel == w))
	_draw_right()


func _done_mark(c: String) -> String:
	var full := 0
	for b in CREATURES[c]["b"]:
		if Progress.sketches(c, b) >= Progress.SKETCHES_PER:
			full += 1
	return "%d/%d" % [full, CREATURES[c]["b"].size()]


func _show(id: String) -> void:
	sel = id
	refresh()


func _draw_right() -> void:
	for c in _right.get_children():
		c.queue_free()
	if sel == "":
		_right.add_child(_ink(["Sketch creatures with V while they haven't seen you. Three sketches fill a behaviour.",
			"Everything you bring home gets a page.", "Every place you reach gets a page.", "Odile's notes, as you find them.",
			"The spirits who've come back to the market. Feed them well."][tab], 19))
		return
	match tab:
		0:
			var c: Dictionary = CREATURES[sel]
			_right.add_child(_ink(c["name"], 28))
			var poses := HBoxContainer.new()          # the owner's creature sheets: one pose per sketched behaviour
			poses.add_theme_constant_override("separation", 6)
			_right.add_child(poses)
			for b in c["b"]:
				var t := TextureRect.new()
				t.custom_minimum_size = Vector2(160, 130)
				t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
				t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
				if Progress.sketches(sel, b) > 0:
					t.texture = load("res://assets/almanac/%s_%s.png" % [sel, b])
				else:
					t.texture = load("res://assets/almanac/%s_%s.png" % [sel, b])
					t.modulate = Color(0.2, 0.15, 0.2, 0.25)     # an unsketched shape, just a shadow
				poses.add_child(t)
			for b in c["b"]:
				var n := Progress.sketches(sel, b)
				var dots := "●".repeat(n) + "○".repeat(Progress.SKETCHES_PER - n)
				_right.add_child(_ink("%s   %s" % [dots, c["b"][b] if n > 0 else "???"], 20))
				if n >= Progress.SKETCHES_PER:
					_right.add_child(_ink("    " + Dialogue.margin("%s:%s" % [sel, b]), 17, Color("#5a3a5a")))
		1:
			var t := TextureRect.new()
			t.texture = load("res://assets/icons/ingredients/%s.png" % sel)
			t.custom_minimum_size = Vector2(150, 150)
			t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
			_right.add_child(t)
			_right.add_child(_ink(String(Progress.E["ingredients"][sel]["name"]), 28))
			var tags := PackedStringArray(Progress.E["ingredients"][sel].get("tags", []))
			if not tags.is_empty():
				_right.add_child(_ink("Tastes: " + ", ".join(tags), 19))
			_right.add_child(_ink(Dialogue.margin(sel), 18, Color("#5a3a5a")))
		2:
			if int(Progress.almanac.get("place:" + sel, 0)) > 0:
				_right.add_child(_ink(PLACES[sel], 28))
				_right.add_child(_ink(Dialogue.margin("place:" + sel), 19, Color("#5a3a5a")))
			else:
				_right.add_child(_ink("Not yet.", 22))
		4:
			var r: Dictionary = REGULARS[sel]
			_right.add_child(_ink(r["name"], 28))
			_right.add_child(_ink("%s   (%.1f of 5)" % ["♥".repeat(int(floor(Progress.hearts(sel)))), Progress.hearts(sel)], 22, Color("#8a2a4a")))
			for k in ["what", "quirk", "wont"]:
				_right.add_child(_ink(String(r[k]), 19))
			_right.add_child(_ink("Tips in: " + String(r["tips"]), 19))
			for i in UNLOCKS.size():
				var got := Progress.kin_reached(sel, i + 1)
				_right.add_child(_ink("%s %d ♥  %s" % ["●" if got else "○", i + 1, UNLOCKS[i] if got or i == 0 else "???"], 18,
					INK if got else Color("#8a7a6a")))
		3:
			_right.add_child(_ink("— O.", 24))
			_right.add_child(_ink("\"%s\"" % String(Dialogue.note(sel).get("text", "")), 21))


func close() -> void:
	get_tree().paused = false
	super.close()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("almanac"):
		get_viewport().set_input_as_handled()
		close()
		return
	super._unhandled_input(event)
