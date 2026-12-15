class_name MarketStaff
extends Node2D
## G-4 §6: one hired helper working the stall for an evening. Simple, readable AI with claims so a helper and the
## player never work the same thing twice:
##   - a customer being walked to for their order carries c["order_claim"]; a dish being fetched carries d["claim"]
##     and its customer c["deliver_claim"]. The player ignores claims (you can always do anything yourself); a helper
##     re-checks on arrival and gives the job up if the player got there first.
##   - a dish a helper carries is counted by Market._covered (staff_carried), so nobody cooks it again.
##   - a cook only lights burners for tickets (their ingredients were reserved when the order was taken), never for
##     the pass, so a cook and the player can't spend the same ingredient.
## Gameplay timings (take_order_s, pickup_s, serve_s, walk speed) come from economy.json, never from an animation.
## Placeholder look: folk are greybox capsules, spirits use their existing still pose (art is Codex's).

signal event(name: String, data: Dictionary)      # for presentation: see docs/run/G4_GAMEPLAY_EVENTS.md

var m                                             # the Market
var data: Dictionary                              # the Progress.staff entry
var role := "server"
var state := "idle"                               # server: idle, to_order, to_pickup, to_serve, to_return
var target: Variant = null                                 # cook: idle, to_stove, to_pot
var dish: Variant = null                                 # what a server carries
var busy := 0.0                                   # an action in progress (taking an order, picking up, serving)
var walk_speed := 160.0
var orders_taken := 0
var served := 0
var cooked := 0
var _body: Node2D
var _carry_icon: TextureRect
var _rng := RandomNumberGenerator.new()


func setup(market, entry: Dictionary, start: Vector2, seed: int) -> void:
	m = market
	data = entry
	role = String(entry["role"])
	var S: Dictionary = Progress.E["staff"]
	walk_speed = lerpf(float(S["walk_min"]), float(S["walk_max"]), float(entry["speed"]))
	position = start
	_rng.seed = seed
	z_index = 20
	_body = Node2D.new()
	add_child(_body)
	var kind := String(entry["kind"])
	if kind == "folk":
		m.stall._poly(_body, GreyboxClearing.ellipse(Vector2(0, 0), 34, 12, 14), Color(0, 0, 0, 0.35), false)
		m.stall._poly(_body, GreyboxClearing.ellipse(Vector2(0, -60), 26, 56, 16), Color("#7a8a6a") if role == "cook" else Color("#6a6a9a"), false)
		m.stall._poly(_body, GreyboxClearing.ellipse(Vector2(0, -40), 20, 30, 12), Color("#d8ccb0"), false)     # apron
		m.stall._poly(_body, GreyboxClearing.ellipse(Vector2(0, -128), 20, 20, 12), Color("#c8a080"), false)
	else:
		var pose := {"pim": "pim/stand.png", "toad": "toad/front.png", "warden": "warden/walk.png"}.get(kind, "") as String
		m.stall._kit_sprite(_body, Market.SPIRITS + pose, {"pim": 110.0, "toad": 110.0, "warden": 240.0}.get(kind, 110.0) as float)
	var tag := UIKit.label("%s · %s" % [entry["name"], role], 16, UIKit.EDGE, false)
	tag.position = Vector2(-80, -190 if kind != "warden" else -300)
	tag.size = Vector2(160, 24)
	tag.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	add_child(tag)
	_carry_icon = TextureRect.new()
	_carry_icon.custom_minimum_size = Vector2(44, 44)
	_carry_icon.size = Vector2(44, 44)
	_carry_icon.position = Vector2(-22, -180)
	_carry_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_carry_icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	add_child(_carry_icon)


func S() -> Dictionary:
	return Progress.E["staff"]


func skill() -> float:
	return float(data["skill"])


func tick(delta: float) -> void:
	if busy > 0.0:
		busy -= delta
		return
	if role == "server":
		_tick_server(delta)
	else:
		_tick_cook(delta)


# ------------------------------------------------------------------ moving
func _walk_to(p: Vector2, delta: float) -> bool:
	"""Steps toward p; true on arrival."""
	var dv := p - position
	if dv.length() <= 8.0:
		_body.position.y = 0.0
		return true
	position += dv.normalized() * minf(dv.length(), walk_speed * delta)
	_body.position.y = -absf(sin(m._t * 9.0)) * 3.0       # placeholder step bob (presentation is Codex's)
	_body.scale.x = -1.0 if dv.x < 0 else 1.0
	return false


func _seat_spot(c: Dictionary) -> Vector2:
	var p: Vector2 = m.seats[int(c["seat"])]
	if c.has("seat2"):
		p = (p + m.seats[int(c["seat2"])]) * 0.5
	return p + Vector2(0, 60)


func _id() -> String:
	return String(data["id"])


func _emit(n: String, d := {}) -> void:
	d["staff"] = _id()
	event.emit(n, d)


# ------------------------------------------------------------------ server
func _tick_server(delta: float) -> void:
	match state:
		"idle":
			_pick_server_job()
			if state == "idle":
				_walk_to(Market.PASS + Vector2(60, 70), delta)
		"to_order":
			var c: Dictionary = target
			if not c["state"] == "order" or c.get("choosing", false) or not c in m.customers:
				_release()
				return
			if _walk_to(_seat_spot(c), delta):
				var ok: bool = m.staff_take_order(c, self)
				c.erase("order_claim")
				target = null
				state = "idle"
				if ok:
					orders_taken += 1
					busy = float(S()["take_order_s"])
					_emit("staff_take_order", {"customer": c, "recipe": String(c["recipe"])})
		"to_pickup":
			var d: Dictionary = dish
			if not d in m.pass_dishes:                   # the player took it first
				_release()
				return
			if _walk_to(Market.PASS + Vector2(40, 40), delta):
				m.pass_dishes.erase(d)
				d.erase("claim")
				m._draw_pass()
				if String(data["kind"]) == "pim" and "glowing" in Progress.recipe_tags(String(d["recipe"])) \
						and _rng.randf() < float(S()["pim_nibble_p"]):
					d["q"] = maxf(0.05, float(d["q"]) - float(S()["pim_nibble_q"]))
					m._say_toast("Pim nibbles a glowing garnish on the way")
				_carry_icon.texture = m.dish_tex(String(d["recipe"]))
				busy = float(S()["pickup_s"])
				state = "to_serve"
				_emit("staff_pickup", {"recipe": String(d["recipe"])})
		"to_serve":
			var c: Variant = target
			if c == null or not c in m.customers or c["state"] != "wait" or String(c["recipe"]) != String(dish["recipe"]):
				if c != null:
					c.erase("deliver_claim")
				target = _waiting_for(String(dish["recipe"]))   # someone else wants the same dish?
				if target == null:
					state = "to_return"
				else:
					target["deliver_claim"] = _id()
				return
			if _walk_to(_seat_spot(c), delta):
				c.erase("deliver_claim")
				if m.staff_serve(c, dish, self):
					served += 1
					busy = float(S()["serve_s"])
					_emit("staff_serve", {"customer": c, "recipe": String(dish["recipe"])})
					dish = null
					_carry_icon.texture = null
					target = null
					state = "idle"
		"to_return":
			if _walk_to(Market.PASS + Vector2(40, 40), delta):
				m.pass_dishes.append(dish)
				m._draw_pass()
				dish = null
				_carry_icon.texture = null
				state = "idle"


func _waiting_for(r: String) -> Variant:
	for c in m.tickets:
		if c["state"] == "wait" and String(c["recipe"]) == r and not c.has("deliver_claim") and c in m.customers:
			return c
	return null


func _pick_server_job() -> void:
	for d in m.pass_dishes:                                     # deliveries first: food going cold beats new orders
		if d.has("claim"):
			continue
		var c: Variant = _waiting_for(String(d["recipe"]))
		if c != null:
			d["claim"] = _id()
			c["deliver_claim"] = _id()
			dish = d
			target = c
			state = "to_pickup"
			return
	if m.phase != "service":
		return
	for c in m.customers:
		if c["state"] == "order" and not c.has("order_claim") and not c.get("choosing", false) \
				and float(c.get("staff_skip_until", -1.0)) < m.svc_t:
			c["order_claim"] = _id()
			target = c
			state = "to_order"
			return


func _release() -> void:
	if target != null:
		target.erase("order_claim")
		target.erase("deliver_claim")
	if dish != null and state == "to_pickup":
		dish.erase("claim")
		dish = null
	target = null
	if dish == null:
		state = "idle"
	else:
		state = "to_return"


# ------------------------------------------------------------------ cook
func _tick_cook(delta: float) -> void:
	var at_stove := position.distance_to(Market.STOVE + Vector2(60, 70)) < 30.0
	if m.has_pot() and not m.pot.is_empty() and not m.pot["ready"] and float(m.pot["since"]) > 2.0 \
			and not m.burners.any(func(b): return b.get("cook", "") == _id() and m._in_window(b, 1.0)):
		if _walk_to(Market.POT + Vector2(40, 80), delta):
			var ph := fmod(float(m.pot["t"]), float(m.M["pot_pulse_s"])) / float(m.M["pot_pulse_s"])
			if ph < 0.12 or ph > 0.92:
				m.staff_stir(_rng.randf() < skill())
				_emit("staff_stir")
		return
	if not at_stove:
		if m.burners.any(func(b): return b.get("cook", "") == _id()) or _next_ticket() != null:
			_walk_to(Market.STOVE + Vector2(60, 70), delta)
			return
	var c: Variant = _next_ticket()
	if c != null and at_stove:
		for i in m.burners.size():
			if m.burners[i]["recipe"] == "":
				m.staff_light(i, c, self)
				cooked += 1
				_emit("staff_cook_start", {"recipe": String(c["recipe"])})
				return
	if m.has_pot() and (at_stove or position.distance_to(Market.POT + Vector2(40, 80)) < 30.0):
		if m.staff_pot_step(self):                            # start a pot or ladle a bowl for a waiting ticket
			busy = float(S()["pickup_s"])
			return
	if c == null and not m.burners.any(func(b): return b.get("cook", "") == _id()):
		_walk_to(Market.STOVE + Vector2(60, 70), delta)


func _next_ticket() -> Variant:
	for c in m.tickets:
		if not c["cooked"] and not m._covered(c) and not m.is_pot(String(c["recipe"])):
			return c
	return null


func auto_times(b: Dictionary) -> void:
	"""When this cook will flip and take the dish off: on the mark if their skill roll succeeds, late if not."""
	var w: Array = m._windows(b)
	var t: Array = []
	for win in w:
		var mid := (float(win[0]) + float(win[1])) * 0.5
		if _rng.randf() < skill():
			t.append(mid)
		else:
			t.append(float(win[1]) + _rng.randf_range(0.2, float(S()["cook_miss_late_s"])))
	b["auto"] = t
