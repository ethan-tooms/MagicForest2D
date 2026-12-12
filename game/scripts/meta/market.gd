class_name Market
extends Node2D
## G-2: the evening market (D-049, D-052, D-054). Placeholder art.
## 1. Menu: pick up to 3 dishes the pantry can make.
## 2. Service: customers queue with an order and a patience ring. A/D (or arrows) picks a customer, E starts their
##    dish on a free burner. Each burner is played with its number key (1/2/3) or Space (the burner whose window is open):
##      grill: flip once in the middle window, take it off in the end window
##      steam: take it off when the lid rattles (one wider window, later)
##    Pay = price (with mastery) x quality (ingredients x cooking); tips from patience left. Walk-outs return the
##    ingredients and cost reputation. Esc closes the stall early.
## 3. Close: takings, reputation, a line from Brannoch.

signal finished

const PORTRAIT := "res://assets/portraits/brannoch.png"
const PIM_PORTRAIT := "res://assets/portraits/pim.png"
const QUEUE_X := [560.0, 820.0, 1080.0, 1340.0]
const BURNER_X := [700.0, 960.0, 1220.0]

var M: Dictionary
var phase := "menu"
var menu: Array = []
var customers: Array = []            # {type, recipe, items, patience, max, node, bar, bubble, cooking}
var burners: Array = []              # {recipe, cust, t, tech, flipped, flip_ok, node, bar, label}
var spare: Array = []                # dishes cooked for someone who left: {recipe, q}
var selected := 0
var to_come := 0
var _next := 1.0
var pim_done := false
var takings := 0
var tips := 0
var walkouts := 0
var served_now: Array = []           # [{recipe, q}]
var autoplay := false                # probes and capture
var ui: CanvasLayer
var _menu_panel: Control
var _hint: Label
var _top: Label
var _toast: Label
var _t := 0.0


func _ready() -> void:
	M = Progress.E["market"]
	ui = CanvasLayer.new()
	ui.layer = 25
	add_child(ui)
	_build_scene()
	_top = UIKit.label("", 24, UIKit.TEXT, false)
	_top.position = Vector2(30, 20)
	ui.add_child(_top)
	_hint = UIKit.label("", 20, UIKit.DIM, false)
	_hint.position = Vector2(30, 1030)
	_hint.size = Vector2(1860, 40)
	ui.add_child(_hint)
	_toast = UIKit.label("", 26, UIKit.EDGE, false)
	_toast.position = Vector2(0, 120)
	_toast.size = Vector2(1920, 40)
	_toast.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	ui.add_child(_toast)
	_show_menu()


# ------------------------------------------------------------------ scene (greybox)
func _rect(parent: Node, r: Rect2, col: Color) -> Polygon2D:
	var p := Polygon2D.new()
	p.polygon = PackedVector2Array([r.position, Vector2(r.end.x, r.position.y), r.end, Vector2(r.position.x, r.end.y)])
	p.color = col
	parent.add_child(p)
	return p


func _build_scene() -> void:
	var cam := Camera2D.new()
	cam.position = Vector2(960, 540)
	add_child(cam)
	cam.make_current()
	_rect(self, Rect2(-200, -200, 2400, 1500), Color("#141224"))            # night sky
	_rect(self, Rect2(-200, 300, 2400, 900), Color("#24202e"))              # market ground
	for i in 7:                                                            # paper lanterns along a string
		var c := Polygon2D.new()
		c.polygon = GreyboxClearing.ellipse(Vector2(200 + i * 260, 120 + (i % 2) * 20), 22, 28, 12)
		c.color = Color("#ffb066") if i % 3 != 1 else Color("#5fe0e8")
		add_child(c)
	_rect(self, Rect2(420, 640, 1080, 60), Color("#6a4a34"))                # counter top
	_rect(self, Rect2(420, 700, 1080, 220), Color("#4a3424"))               # counter front
	_rect(self, Rect2(400, 560, 1120, 24), Color("#a03a3a"))                # awning edge
	var n_b := int(Progress.gear_value("burners"))
	for i in n_b:
		var b := Node2D.new()
		b.position = Vector2(BURNER_X[i], 760)
		add_child(b)
		_rect(b, Rect2(-90, -40, 180, 80), Color("#2a2426"))
		var bar := _rect(b, Rect2(-80, 50, 0, 14), Color("#ffb066"))
		var lab := UIKit.label("%d: free" % (i + 1), 20, UIKit.TEXT, false)
		lab.position = Vector2(-80, -36)
		b.add_child(lab)
		var zone1 := _rect(b, Rect2(0, 50, 0, 14), Color(1, 1, 1, 0.25))
		var zone2 := _rect(b, Rect2(0, 50, 0, 14), Color(1, 1, 1, 0.25))
		burners.append({"recipe": "", "cust": null, "t": 0.0, "node": b, "bar": bar, "label": lab, "z1": zone1, "z2": zone2})
	# the forager behind the counter (placeholder silhouette)
	var f := Polygon2D.new()
	f.polygon = PackedVector2Array([Vector2(930, 640), Vector2(990, 640), Vector2(985, 560), Vector2(960, 470), Vector2(935, 560)])
	f.color = Color("#7a4a9a")
	add_child(f)


# ------------------------------------------------------------------ 1. menu
func _show_menu() -> void:
	phase = "menu"
	_menu_panel = Control.new()
	ui.add_child(_menu_panel)
	_rebuild_menu()


func _rebuild_menu() -> void:
	for c in _menu_panel.get_children():
		c.queue_free()
	var p := UIKit.panel(Vector2(560, 160), Vector2(800, 0))
	_menu_panel.add_child(p)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 8)
	p.add_child(v)
	v.add_child(UIKit.label("Tonight's menu (up to %d)" % int(M["max_menu"]), 30, UIKit.EDGE))
	var first: Button = null
	for r in Progress.E["recipe_order"]:
		if not r in Progress.recipes_known:
			continue
		var n := Progress.servings(r)
		var on: bool = r in menu
		var b := UIKit.button("%s %s   %s   %d coins   can make %d" % ["[x]" if on else "[ ]", Progress.recipe(r)["name"],
			Progress.recipe(r)["tech"], int(round(Progress.dish_price(r))), n], _toggle.bind(String(r)), n > 0)
		v.add_child(b)
		if first == null and n > 0:
			first = b
	var open_b := UIKit.button("Open the stall", _open, not menu.is_empty())
	v.add_child(open_b)
	v.add_child(UIKit.label("Esc: back to the yard (the stall stays shut tonight is fine too)", 17, UIKit.DIM))
	await get_tree().process_frame
	if not menu.is_empty():
		open_b.grab_focus()
	elif first:
		first.grab_focus()


func _toggle(r: String) -> void:
	if r in menu:
		menu.erase(r)
	elif menu.size() < int(M["max_menu"]):
		menu.append(r)
	_rebuild_menu()


func _open() -> void:
	if menu.is_empty():
		return
	_menu_panel.queue_free()
	phase = "service"
	Progress.stall_opened_today = true
	var awn := int(Progress.gear.get("awning", 0))
	to_come = int(round(float(M["base_customers"]) + float(M["per_reputation"]) * Progress.reputation + float(M["per_awning"]) * awn))
	_next = 1.0
	_hint.text = "A/D pick a customer · E cook their order · 1/2/3 or Space play a burner · Esc close early"


func auto_menu() -> void:
	"""Probe/capture: the best-paying dishes the pantry can make."""
	var known: Array = Progress.recipes_known.filter(func(r): return Progress.servings(r) > 0)
	known.sort_custom(func(a, b): return Progress.dish_price(a) > Progress.dish_price(b))
	menu = known.slice(0, int(M["max_menu"]))
	_open()


# ------------------------------------------------------------------ 2. service
func _makeable() -> Array:
	return menu.filter(func(r): return Progress.servings(r) > 0)


func _spawn_customer() -> void:
	var opts := _makeable()
	if opts.is_empty():
		to_come = 0
		return
	var r: String = opts[randi() % opts.size()]
	var items: Array = []
	for ing in Progress.recipe(r)["needs"]:
		items.append_array(Progress.take_from_pantry(ing, int(Progress.recipe(r)["needs"][ing])))
	var type := "villager"
	var awn := int(Progress.gear.get("awning", 0))
	if not pim_done and Progress.day >= int(M["pim_from_day"]) and randf() < float(M["pim_chance"]) * 3.0:
		type = "pim"
		pim_done = true
	elif randf() < float(M["owl_share"][awn]):
		type = "owl"
	var pat := float(M["patience_s"]) * (float(M["owl_patience"]) if type == "owl" else 1.0)
	pat *= 1.0 + float(Progress.E["mastery"]["patience_per_level"]) * int(Progress.mastery.get(r, 0))
	var c := {"type": type, "recipe": r, "items": items, "patience": pat, "max": pat, "cooking": false}
	var n := Node2D.new()
	add_child(n)
	var col := {"villager": Color("#8a7a6a"), "owl": Color("#5a6a9a"), "pim": Color("#3a2a5a")}[type] as Color
	var body := Polygon2D.new()
	body.polygon = GreyboxClearing.ellipse(Vector2(0, -60), 55, 80, 16)
	body.color = col
	n.add_child(body)
	if type == "pim":
		var tex := TextureRect.new()
		tex.texture = load(PIM_PORTRAIT)
		tex.size = Vector2(140, 124)
		tex.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		tex.position = Vector2(-70, -150)
		n.add_child(tex)
	var lab := UIKit.label({"villager": "Villager", "owl": "Night owl", "pim": "Pim!"}[type], 18, UIKit.DIM, false)
	lab.position = Vector2(-50, 30)
	n.add_child(lab)
	var bubble := UIKit.label(Progress.recipe(r)["name"], 18, UIKit.TEXT, false)
	bubble.position = Vector2(-110, -230)
	bubble.size = Vector2(220, 60)
	bubble.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	n.add_child(bubble)
	var bar := _rect(n, Rect2(-60, -160, 120, 10), UIKit.GOOD)
	var sel := _rect(n, Rect2(-70, 55, 140, 6), UIKit.EDGE)
	c["node"] = n
	c["bar"] = bar
	c["sel"] = sel
	customers.append(c)
	# a spare dish of the same order is served at once
	for d in spare:
		if d["recipe"] == r:
			spare.erase(d)
			_serve(c, float(d["q"]))
			break


func _layout_queue() -> void:
	for i in customers.size():
		var c: Dictionary = customers[i]
		var n: Node2D = c["node"]
		n.position = n.position.lerp(Vector2(QUEUE_X[i], 560), 0.15) if n.position != Vector2.ZERO else Vector2(QUEUE_X[i], 560)
		(c["sel"] as Polygon2D).visible = i == selected
		var k := clampf(float(c["patience"]) / float(c["max"]), 0.0, 1.0)
		(c["bar"] as Polygon2D).scale.x = k
		(c["bar"] as Polygon2D).color = UIKit.GOOD if k > 0.5 else (UIKit.EDGE if k > 0.25 else UIKit.BAD)


func _process(delta: float) -> void:
	_t += delta
	_top.text = "Day %d · The market · coins %d (+%d tonight) · customers still to come %d · walk-outs %d" % [
		Progress.day, Progress.coins, takings + tips, to_come, walkouts]
	if phase != "service":
		return
	_next -= delta
	if _next <= 0.0 and to_come > 0 and customers.size() < int(M["queue"]):
		_spawn_customer()
		if to_come > 0:
			to_come -= 1
		_next = float(M["arrival_s"]) * randf_range(0.7, 1.3)
	for c in customers.duplicate():
		c["patience"] = float(c["patience"]) - delta * (0.5 if c["cooking"] else 1.0)     # cooking for them: they wait calmer
		if float(c["patience"]) <= 0.0:
			_walk_out(c)
	for b in burners:
		_tick_burner(b, delta)
	selected = clampi(selected, 0, maxi(0, customers.size() - 1))
	_layout_queue()
	if autoplay:
		_autoplay()
	if to_come <= 0 and customers.is_empty() and burners.all(func(b): return b["recipe"] == ""):
		_close()


func _walk_out(c: Dictionary) -> void:
	customers.erase(c)
	(c["node"] as Node2D).queue_free()
	walkouts += 1
	for b in burners:                       # the dish keeps cooking; it goes on the spare shelf
		if b["cust"] == c:
			b["cust"] = null
	if not c["cooking"]:
		Progress.give_back(c["items"])
	_say_toast("A customer gave up waiting")


func _start_cooking(c: Dictionary) -> void:
	if c["cooking"]:
		return
	for b in burners:
		if b["recipe"] == "":
			b["recipe"] = c["recipe"]
			b["cust"] = c
			b["t"] = 0.0
			b["tech"] = Progress.recipe(c["recipe"])["tech"]
			b["flipped"] = false
			b["flip_ok"] = 1.0
			var q := 0.0
			for it in c["items"]:
				q += float(it["q"])
			b["ing_q"] = q / maxf(1.0, c["items"].size())
			c["cooking"] = true
			_draw_zones(b)
			return
	_say_toast("Every burner is busy")


func _total(b: Dictionary) -> float:
	return float(M["grill_s"]) if b["tech"] == "grill" else float(M["steam_s"])


func _windows(b: Dictionary) -> Array:
	"""[[start, end, kind]...] in seconds."""
	var T := _total(b)
	if b["tech"] == "grill":
		return [[T * 0.38, T * 0.6, "flip"], [T * 0.85, T * 1.05, "done"]]
	return [[T * 0.88, T * 1.12, "done"]]


func _draw_zones(b: Dictionary) -> void:
	var w := _windows(b)
	var span := _total(b) * 1.3
	for k in 2:
		var z: Polygon2D = b["z1"] if k == 0 else b["z2"]
		if k < w.size():
			var x0 := -80.0 + 160.0 * float(w[k][0]) / span
			var x1 := -80.0 + 160.0 * float(w[k][1]) / span
			z.polygon = PackedVector2Array([Vector2(x0, 50), Vector2(x1, 50), Vector2(x1, 64), Vector2(x0, 64)])
			z.visible = true
		else:
			z.visible = false


func _tick_burner(b: Dictionary, delta: float) -> void:
	var i := burners.find(b)
	if b["recipe"] == "":
		(b["label"] as Label).text = "%d: free" % (i + 1)
		(b["bar"] as Polygon2D).polygon = PackedVector2Array()
		(b["z1"] as Polygon2D).visible = false
		(b["z2"] as Polygon2D).visible = false
		return
	b["t"] = float(b["t"]) + delta
	var span := _total(b) * 1.3
	var x := -80.0 + 160.0 * minf(1.0, float(b["t"]) / span)
	(b["bar"] as Polygon2D).polygon = PackedVector2Array([Vector2(-80, 50), Vector2(x, 50), Vector2(x, 64), Vector2(-80, 64)])
	var state := "cooking"
	var w := _windows(b)
	if b["tech"] == "grill" and not b["flipped"] and float(b["t"]) > float(w[0][1]):
		b["flipped"] = true                 # missed the flip: one side scorched
		b["flip_ok"] = 0.6
	for win in w:
		if float(b["t"]) >= float(win[0]) and float(b["t"]) <= float(win[1]) and not (win[2] == "flip" and b["flipped"]):
			state = "FLIP!" if win[2] == "flip" else ("TAKE OFF!" if b["tech"] == "grill" else "LID RATTLES!")
	(b["label"] as Label).text = "%d: %s %s" % [i + 1, Progress.recipe(b["recipe"])["name"], state]
	(b["label"] as Label).add_theme_color_override("font_color", UIKit.EDGE if state != "cooking" else UIKit.TEXT)
	if float(b["t"]) > span:                # burnt
		_finish(b, 0.15)


func play_burner(i: int) -> void:
	if i >= burners.size():
		return
	var b: Dictionary = burners[i]
	if b["recipe"] == "":
		return
	var t := float(b["t"])
	var w := _windows(b)
	if b["tech"] == "grill" and not b["flipped"]:
		b["flipped"] = true
		var ok := t >= float(w[0][0]) and t <= float(w[0][1])
		b["flip_ok"] = 1.0 if ok else 0.6
		_say_toast("Flipped!" if ok else "Flipped too early")
		return
	var done: Array = w[w.size() - 1]
	var ideal := (float(done[0]) + float(done[1])) * 0.5
	var tol := (float(done[1]) - float(done[0])) * 0.5
	var cook := clampf(1.0 - maxf(0.0, absf(t - ideal) - tol * 0.3) / (tol * 2.5), 0.25, 1.0)
	if t < float(done[0]) - tol * 2.0:
		cook = 0.3                          # raw in the middle
	_finish(b, cook * float(b["flip_ok"]))


func _finish(b: Dictionary, cook_q: float) -> void:
	var q := clampf(float(b["ing_q"]) * cook_q, 0.05, 1.0)
	var c = b["cust"]
	var r := String(b["recipe"])
	b["recipe"] = ""
	b["cust"] = null
	if c != null and c in customers:
		_serve(c, q)
	else:
		spare.append({"recipe": r, "q": q})
		_say_toast("Dish kept for the next order")


func _serve(c: Dictionary, q: float) -> void:
	var r := String(c["recipe"])
	var price := Progress.dish_price(r) * q
	var tip := 0.0
	var frac := clampf(float(c["patience"]) / float(c["max"]), 0.0, 1.0)
	match String(c["type"]):
		"owl": tip = Progress.dish_price(r) * float(M["owl_tip"]) * frac * q
		"pim": price = Progress.dish_price(r) * randf_range(0.5, 2.5)
		_: tip = Progress.dish_price(r) * float(M["tip_max"]) * frac * q
	takings += int(round(price))
	tips += int(round(tip))
	Progress.coins += int(round(price)) + int(round(tip))
	Progress.served[r] = int(Progress.served.get(r, 0)) + 1
	served_now.append({"recipe": r, "q": q})
	customers.erase(c)
	(c["node"] as Node2D).queue_free()
	var words := "Perfect!" if q > 0.85 else ("Tasty" if q > 0.6 else ("Edible..." if q > 0.35 else "Ugh"))
	if c["type"] == "pim":
		_say_toast("Pim pays in buttons (%d coins' worth)" % int(round(price)))
	else:
		_say_toast("%s  +%d%s" % [words, int(round(price)), (" (+%d tip)" % int(round(tip))) if tip >= 0.5 else ""])


func _say_toast(t: String) -> void:
	_toast.text = t
	_toast.modulate.a = 1.0
	var tw := create_tween()
	tw.tween_interval(1.4)
	tw.tween_property(_toast, "modulate:a", 0.0, 0.5)


func _autoplay() -> void:
	for i in customers.size():
		if not customers[i]["cooking"] and burners.any(func(b): return b["recipe"] == ""):
			_start_cooking(customers[i])
	for i in burners.size():
		var b: Dictionary = burners[i]
		if b["recipe"] == "":
			continue
		var w := _windows(b)
		var t := float(b["t"])
		if b["tech"] == "grill" and not b["flipped"] and t > (float(w[0][0]) + float(w[0][1])) * 0.5:
			play_burner(i)
		elif t > (float(w[w.size() - 1][0]) + float(w[w.size() - 1][1])) * 0.5 and (b["tech"] != "grill" or b["flipped"]):
			play_burner(i)


# ------------------------------------------------------------------ 3. close
func _close() -> void:
	if phase == "closed":
		return
	phase = "closed"
	for c in customers.duplicate():         # closing early: those still waiting leave, their ingredients come back
		customers.erase(c)
		(c["node"] as Node2D).queue_free()
		if not c["cooking"]:
			Progress.give_back(c["items"])
	var before := Progress.reputation
	if walkouts == 0 and served_now.size() >= 3:
		Progress.reputation += float(M["rep_good"])
	Progress.reputation -= float(M["rep_walkout"]) * walkouts
	Progress.reputation = clampf(Progress.reputation, 0.0, 1.0)
	Progress.save_game()
	var p := UIKit.panel(Vector2(560, 220), Vector2(800, 0))
	ui.add_child(p)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 10)
	p.add_child(v)
	v.add_child(UIKit.label("The stall closes", 30, UIKit.EDGE))
	v.add_child(UIKit.label("Served %d · walk-outs %d\nTakings %d + tips %d = %d coins\nReputation %d%% → %d%%" % [
		served_now.size(), walkouts, takings, tips, takings + tips, int(before * 100.0), int(Progress.reputation * 100.0)], 22))
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 16)
	v.add_child(h)
	var tex := TextureRect.new()
	tex.texture = load(PORTRAIT)
	tex.custom_minimum_size = Vector2(160, 132)
	tex.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	tex.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	h.add_child(tex)
	var line := UIKit.label("Brannoch: \"%s\"" % _verdict(), 21)
	line.custom_minimum_size = Vector2(560, 0)
	h.add_child(line)
	var b := UIKit.button("Back to the yard", func(): finished.emit())
	v.add_child(b)
	await get_tree().process_frame
	b.grab_focus()
	_hint.text = ""


func _verdict() -> String:
	if served_now.is_empty():
		return "Nobody ate. The pans are clean, I'll give you that."
	var best: Dictionary = served_now[0]
	var worst: Dictionary = served_now[0]
	for d in served_now:
		if float(d["q"]) > float(best["q"]):
			best = d
		if float(d["q"]) < float(worst["q"]):
			worst = d
	var bn := String(Progress.recipe(best["recipe"])["name"]).to_lower()
	var wn := String(Progress.recipe(worst["recipe"])["name"]).to_lower()
	if float(worst["q"]) < 0.4:
		return "That %s? I've eaten boots with more care in them. The %s, though... fine. Fine." % [wn, bn]
	if float(best["q"]) > 0.85:
		return "The %s was... acceptable. Don't let it go to your head." % bn
	return "Too much fuss on the %s. Not enough on the %s. Again tomorrow." % [bn, wn]


func _unhandled_input(event: InputEvent) -> void:
	if phase == "menu" and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		finished.emit()
		return
	if phase != "service":
		return
	if event.is_action_pressed("ui_cancel"):
		_close()
	elif event.is_action_pressed("move_left") or event.is_action_pressed("ui_left"):
		selected = maxi(0, selected - 1)
	elif event.is_action_pressed("move_right") or event.is_action_pressed("ui_right"):
		selected = mini(customers.size() - 1, selected + 1)
	elif event.is_action_pressed("interact"):
		if selected < customers.size():
			_start_cooking(customers[selected])
	elif event is InputEventKey and event.pressed and not event.echo:
		var k := (event as InputEventKey).physical_keycode
		if k in [KEY_1, KEY_2, KEY_3]:
			play_burner(k - KEY_1)
		elif k == KEY_SPACE:
			for i in burners.size():
				var b: Dictionary = burners[i]
				if b["recipe"] == "":
					continue
				for win in _windows(b):
					if float(b["t"]) >= float(win[0]) - 0.3 and float(b["t"]) <= float(win[1]):
						play_burner(i)
						return
