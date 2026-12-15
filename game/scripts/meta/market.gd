class_name Market
extends Node2D
## G-4 (D-070..D-079): the walkable stall. One fixed screen in the market-threshold layout: your stall on the left
## (stove, pot, pass, menu board), tables in the middle, the lane on the right where customers walk in.
## The forager walks it (same controls as the forest). E at a station:
##   seat      take the order (a craving: W/S picks which menu dish, E again to confirm) · serve the dish you carry
##   stove     play a burner in its window (flip / take off) · else start the oldest ticket · else a dish for the pass
##   pass      pick dishes up (hands: 1, the Tray 2/3) · or put down what you carry
##   board     swap a dish on tonight's menu (time runs on; a dish with an open ticket can't come off)
## The evening runs to a closing bell (D-078): last orders 30 s before; the seated are finished, the queue goes home.
## Dishes aren't tied to a customer: any matching dish serves any order for it. Pay = price x quality (+ craving
## bonus) + tip from patience left. Walk-outs give the ingredients back and cost reputation.
## Keeps the G-2/G-3 API the probes use: menu, _open, auto_menu, autoplay, customers, burners, phase, start_shelf,
## fits, cravings_seen/served, ivette_done, walkouts, served_now, to_come.

signal finished

const PORTRAIT := "res://assets/portraits/brannoch.png"
const SPIRITS := "res://assets/spirits/"
const STOVE := Vector2(-560, -70)
const POT := Vector2(-400, -130)
const PASS := Vector2(-300, 40)
const BOARD := Vector2(-700, 130)
const STALL_ART := Vector2(-540, -150)
const TABLES := [Vector2(-60, -110), Vector2(250, -110), Vector2(-60, 170), Vector2(250, 170)]
const SEAT_DX := 92.0
const DOOR := Vector2(860, 260)
const QUEUE := [Vector2(500, 230), Vector2(580, 262), Vector2(660, 294), Vector2(740, 326)]
const FOLK_COLS := ["#8a6a5a", "#6a7a8a", "#7a6a8a", "#8a7a5a", "#5a7a6a", "#9a6a6a"]

var M: Dictionary
var stall: GreyboxClearing
var phase := "menu"
var menu: Array = []
var customers: Array = []            # {type, state, seat, recipe, craving, choice, items, cooked, patience, max, node, ...}
var burners: Array = []              # {recipe, ticket, t, tech, flipped, flip_ok, ing_q}
var tickets: Array = []              # customers who've ordered and not been served, oldest first
var pass_dishes: Array = []          # [{recipe, q, t}]
var hands: Array = []                # [{recipe, q}]
var seats: Array = []                # Vector2 per seat
var seat_taken: Array = []           # customer dict or null
var spare: Array = []                # (G-3 name, kept for the probes: the pass is the shelf now)
var to_come := 0
var _next := 1.0
var _gap := 6.0
var pim_done := false
var takings := 0
var tips := 0
var walkouts := 0
var served_now: Array = []
var autoplay := false
var ivette_done := false
var cravings_served := 0
var cravings_seen := 0
var cravings_unfit := 0              # rev 2: cravings nothing on the menu fitted when ordered (the sim's fit rate)
var swaps := 0
var shelf_pick := 0
var svc_t := 0.0                     # seconds of service so far
var last_orders := false
var bell := false
var ui: CanvasLayer
var _menu_panel: Control
var _hint: Label
var _top: Label
var _toast: Label
var _clock: Label
var _rail: HBoxContainer
var _carry: Node2D
var _carry_spring := Spring2.new(5.0, 0.55)     # ANIMATION_RESEARCH: the carried dish drags and settles
var _t := 0.0
var _bot_cd := 0.0
var pot := {}                        # G-4 §5: {recipe, prog, q, since, bowls, burnt}; empty = idle
var calm_t := 0.0                    # the Warden's moss tea: everyone waits calmer for a while
var spirits_tonight: Array = []      # regulars who've come tonight (each comes once)
var kin_log: Array = []              # [who, delta] tonight, for the close panel and the probes
var _choosing = null
var staff_nodes: Array = []           # G-4 §6: MarketStaff helpers working tonight
var wages_paid := 0
var made := {}                        # dishes finished tonight by recipe (stove + pot): the probes' ingredient ledger
var bot_actions := 0                  # the bot's station actions and distance walked (solo vs helper comparison)
var bot_walk := 0.0
var _bot_last := Vector2.INF
var diverted := 0                     # G-4 §7: walk-ins Vessa's stall took tonight (not walk-outs)
var traffic_rng := RandomNumberGenerator.new()    # her share of walk-ins rolls on its own seeded stream
var contest := {}                     # cook-off night: {t, judges, targets, resolved, warned, result}; {} = a normal evening
var service_log: Array = []           # [svc_t, event, data] for the probes and Codex's timing handoff
var player_log: Array = []            # [svc_t, kind] the player's own actions (the helper idle study)
signal service_event(name: String, data: Dictionary)
signal contest_event(name: String, data: Dictionary)
var _say_panel: Control
var _staff_acting := false
const MEANINGFUL := ["craving", "window", "swap", "stir"]    # the idle study: decisions vs routine trips
var _smoke: CPUParticles2D
var _steam: CPUParticles2D
var _pot_steam: CPUParticles2D
var _lanterns: Array = []
var _flyby_t := 12.0                 # the craving customer whose dish you're picking (W/S, E confirms, Esc backs off)


func _ready() -> void:
	M = Progress.E["market"]
	stall = GreyboxClearing.new()
	stall.name = "Stall"
	add_child(stall)
	stall.setup(layout())
	_build_scene()
	stall.station_used.connect(act)
	stall.message.connect(_say_toast)
	stall.player.global_position = STOVE + Vector2(110, 60)
	stall.camera.set_process(false)          # one fixed screen (D-070)
	stall.camera.limit_left = -100000
	stall.camera.limit_top = -100000
	stall.camera.limit_right = 100000
	stall.camera.limit_bottom = 100000
	stall.camera.global_position = Vector2(-70, -110)
	stall.camera.zoom = Vector2(1.2, 1.2)
	ui = CanvasLayer.new()
	ui.layer = 25
	add_child(ui)
	_top = UIKit.label("", 24, UIKit.TEXT, false)
	_top.position = Vector2(30, 20)
	ui.add_child(_top)
	_clock = UIKit.label("", 26, UIKit.EDGE, false)
	_clock.position = Vector2(1500, 20)
	_clock.size = Vector2(390, 40)
	_clock.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	ui.add_child(_clock)
	_rail = HBoxContainer.new()
	_rail.position = Vector2(30, 64)
	_rail.add_theme_constant_override("separation", 8)
	ui.add_child(_rail)
	_hint = UIKit.label("", 20, UIKit.DIM, false)
	_hint.position = Vector2(30, 1030)
	_hint.size = Vector2(1860, 40)
	ui.add_child(_hint)
	_toast = UIKit.label("", 26, UIKit.EDGE, false)
	_toast.position = Vector2(0, 150)
	_toast.size = Vector2(1920, 40)
	_toast.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	ui.add_child(_toast)
	traffic_rng.seed = hash("traffic:%d:%d" % [Progress.world_seed, Progress.day])
	if Vessa.arrived() or Vessa.should_arrive_tonight():
		_add_vessa_stall()
	if Vessa.contest_due() and not Progress.stall_opened_today:
		contest = {"t": 0.0, "judges": [], "targets": Vessa.targets(), "resolved": false, "warned": false, "result": {}}
	if Vessa.should_arrive_tonight():
		Vessa.arrive()                          # her lane introduction plays once, then an ordinary evening
		_say_lines(Dialogue.scene("vessa_arrival"), _show_menu)
	else:
		_show_menu()


# ------------------------------------------------------------------ the place
static func layout() -> Dictionary:
	var L := {"id": "stall", "area": "market", "kind": "stall", "title": "The night market",
		"recipe": {"ground": Color("#3a3040"), "ground2": Color("#30283a"), "path": Color("#5a4a46"), "wall": Color("#120e1c")},
		"rx": 860.0, "ry": 420.0}
	var b := PackedVector2Array()
	for p in [Vector2(-860, -330), Vector2(860, -330), Vector2(900, 400), Vector2(-900, 400)]:
		b.append(p)
	L["boundary"] = b
	L["exits"] = {}
	L["entry"] = ""
	L["paths"] = []
	L["props"] = []
	L["wall"] = []
	L["foliage"] = []
	L["water"] = []
	L["decor"] = []
	L["landmark"] = {"kind": "", "pos": Vector2(0, -2000)}
	L["spawns"] = []
	return L


func n_seats() -> int:
	return int(Progress.gear_value("awning"))      # G-4: the awning line is Tables now: 4 / 6 / 8 seats (D-072)


func has_pot() -> bool:
	return int(Progress.gear.get("pot", 0)) > 0


func is_pot(r: String) -> bool:
	return String(Progress.recipe(r)["tech"]) == "pot"


func dish_tex(r: String) -> Texture2D:
	return load("res://assets/icons/dishes/%s.png" % String(Progress.recipe(r).get("icon", r)))


func max_menu() -> int:
	return int(Progress.gear_value("menu_board")) if Progress.E["gear"].has("menu_board") else int(M["max_menu"])


func carry_max() -> int:
	return int(Progress.gear_value("tray")) if Progress.E["gear"].has("tray") else 1


func _build_scene() -> void:
	var w := stall.world
	# the backdrop: other stalls' roofs and a string of lanterns across the top (placeholder; the threshold painting's)
	var back := Node2D.new()
	back.z_index = -6
	stall.add_child(back)
	for i in 7:
		var x := -980.0 + i * 330.0
		var h := 70.0 + float((i * 53) % 50)
		stall._poly(back, PackedVector2Array([Vector2(x, -330), Vector2(x + 260, -330), Vector2(x + 250, -330 - h),
			Vector2(x + 130, -360 - h), Vector2(x + 10, -330 - h)]), Color("#1e1828"), false)
	for i in 13:
		var p := Vector2(-900.0 + i * 150.0, -395.0 + 22.0 * sin(i * 1.1))
		_lanterns.append(stall._poly(back, GreyboxClearing.ellipse(p, 13, 17, 10), Color("#ffb066") if i % 4 else Color("#5fe0e8"), false, 1.4))
	# your stall: the owner's forager-stall painting (D-080)
	var sn := Node2D.new()
	sn.position = STALL_ART
	w.add_child(sn)
	stall._poly(sn, GreyboxClearing.ellipse(Vector2.ZERO, 260, 70, 18), Color(0, 0, 0, 0.35), false)
	stall._kit_sprite(sn, "yard/stall", 560.0)
	stall._add_light("stall", STALL_ART + Vector2(0, 40), Vector2(420, 210), Color("#ffb066"), 0.9, 120)
	# the stations (rings and E, from the clearing's station code)
	for st in [{"id": "stove", "title": "Stove", "pos": STOVE}, {"id": "pass", "title": "Pass", "pos": PASS},
			{"id": "board", "title": "Menu board", "pos": BOARD}]:
		stall.add_station(st)
	if has_pot():
		stall.add_station({"id": "pot", "title": "Simmer pot", "pos": POT})
	_add_board_art()
	_add_pass_art()
	# tables and seats
	var ns := n_seats()
	var nt := int(ceil(ns / 2.0))
	var body := StaticBody2D.new()
	stall.add_child(body)
	for t in nt:
		var tp: Vector2 = TABLES[t]
		var tn := Node2D.new()
		tn.position = tp
		w.add_child(tn)
		stall._poly(tn, GreyboxClearing.ellipse(Vector2(0, 6), 96, 34, 18), Color(0, 0, 0, 0.35), false)
		for lx in [-50, 50]:
			stall._poly(tn, PackedVector2Array([Vector2(lx - 5, 0), Vector2(lx + 5, 0), Vector2(lx + 5, -44), Vector2(lx - 5, -44)]), Color("#3a2a22"))
		stall._poly(tn, GreyboxClearing.ellipse(Vector2(0, -50), 86, 32, 20), Color("#6a4a34"))
		stall._poly(tn, GreyboxClearing.ellipse(Vector2(0, -54), 78, 27, 20), Color("#7a5a40"))
		var cs := CollisionShape2D.new()
		var sh := CircleShape2D.new()
		sh.radius = 58.0
		cs.shape = sh
		cs.position = tp
		cs.scale = Vector2(1.0, 0.5)
		body.add_child(cs)
		stall._add_light("table_%d" % t, tp + Vector2(0, -20), Vector2(240, 120), Color("#ffb066"), 0.55, 160)
		for k in 2:
			if seats.size() >= ns:
				break
			var sp: Vector2 = tp + Vector2(-SEAT_DX if k == 0 else SEAT_DX, 22)
			seats.append(sp)
			seat_taken.append(null)
			var stool := Node2D.new()
			stool.position = sp
			w.add_child(stool)
			stall._poly(stool, GreyboxClearing.ellipse(Vector2(0, 4), 26, 10, 12), Color(0, 0, 0, 0.3), false)
			stall._poly(stool, PackedVector2Array([Vector2(-14, 0), Vector2(14, 0), Vector2(12, -30), Vector2(-12, -30)]), Color("#4a3428"))
			stall._poly(stool, GreyboxClearing.ellipse(Vector2(0, -32), 22, 9, 12), Color("#6a4a34"))
			stall.add_station({"id": "seat_%d" % (seats.size() - 1), "title": "", "pos": sp + Vector2(0, 46)})
	# G-4 rev 4: smoke over a grilling burner, steam over a steaming one and the pot (on only while they cook)
	_smoke = GreyboxClearing.emitter(stall.world, STOVE + Vector2(-65, -275), {"amount": 18, "life": 2.6, "radius": 14.0,
		"vel": Vector2(0.15, -1), "spread": 14.0, "speed": [30.0, 50.0], "size": [0.5, 0.8], "grow": 3.2,
		"color": Color(0.5, 0.45, 0.55, 0.4), "gravity": Vector2(6, -6), "z": 50})
	_steam = GreyboxClearing.emitter(stall.world, STOVE + Vector2(-40, -270), {"amount": 16, "life": 2.0, "radius": 12.0,
		"vel": Vector2(0, -1), "spread": 18.0, "speed": [26.0, 44.0], "size": [0.4, 0.7], "grow": 2.6,
		"color": Color(0.9, 0.92, 1.0, 0.35), "z": 50})
	_pot_steam = GreyboxClearing.emitter(stall.world, STALL_ART + Vector2(-30, -210), {"amount": 14, "life": 2.2, "radius": 14.0,
		"vel": Vector2(0, -1), "spread": 16.0, "speed": [20.0, 36.0], "size": [0.4, 0.7], "grow": 2.8,
		"color": Color(0.9, 0.92, 1.0, 0.3), "z": 50})
	for e in [_smoke, _steam, _pot_steam]:
		e.emitting = false
	# the carried dishes ride above the forager's head on a spring
	_carry = Node2D.new()
	_carry.z_index = 40
	stall.add_child(_carry)


func _add_board_art() -> void:
	var n := Node2D.new()
	n.position = BOARD
	stall.world.add_child(n)
	stall._poly(n, PackedVector2Array([Vector2(-4, 0), Vector2(4, 0), Vector2(4, -60), Vector2(-4, -60)]), Color("#3a2a22"))
	stall._poly(n, PackedVector2Array([Vector2(-58, -60), Vector2(58, -60), Vector2(52, -160), Vector2(-52, -160)]), Color("#2a2a2e"))
	stall._poly(n, PackedVector2Array([Vector2(-50, -66), Vector2(50, -66), Vector2(45, -154), Vector2(-45, -154)]), Color("#3a4a3e"))


func _add_pass_art() -> void:
	var n := Node2D.new()
	n.position = PASS
	n.name = "PassArt"
	stall.world.add_child(n)
	stall._poly(n, GreyboxClearing.ellipse(Vector2(0, 4), 92, 28, 14), Color(0, 0, 0, 0.3), false)
	stall._poly(n, PackedVector2Array([Vector2(-80, 0), Vector2(80, 0), Vector2(80, -52), Vector2(-80, -52)]), Color("#4a3426"))
	stall._poly(n, PackedVector2Array([Vector2(-90, -52), Vector2(90, -52), Vector2(80, -70), Vector2(-80, -70)]), Color("#7a5a40"))


# ------------------------------------------------------------------ 1. the menu (and rev 2's mid-shift swaps)
func _show_menu(swap := false) -> void:
	if not swap:
		phase = "menu"
	stall.player.input_enabled = false
	_menu_panel = Control.new()
	ui.add_child(_menu_panel)
	_rebuild_menu(swap)


func _locked(r: String) -> bool:
	"""A dish can't come off the menu while someone's ticket wants it or it's cooking."""
	return tickets.any(func(c): return String(c["recipe"]) == r) or burners.any(func(b): return String(b["recipe"]) == r)


func _rebuild_menu(swap := false) -> void:
	for c in _menu_panel.get_children():
		c.queue_free()
	var p := UIKit.panel(Vector2(560, 160), Vector2(800, 0))
	_menu_panel.add_child(p)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 8)
	p.add_child(v)
	v.add_child(UIKit.label(("Swap a dish (%d slots; the evening carries on)" if swap else "Tonight's menu (up to %d)") % max_menu(), 30, UIKit.EDGE))
	if not contest.is_empty() and not swap:
		v.add_child(UIKit.label("Cook-off night: three judges, three cravings, %d seconds. Vessa's bowls: %s" % [
			int(Vessa.V()["contest_s"]), "  ".join(contest["targets"].map(func(x): return "%.1f" % x))], 21, UIKit.EDGE))
	v.add_child(UIKit.label("Tonight: %s.   Brannoch: \"%s\"" % [Conditions.label(), Conditions.brannoch_hint()], 19, UIKit.DIM))
	var first: Button = null
	for r in Progress.E["recipe_order"]:
		if not r in Progress.recipes_known:
			continue
		var n := Progress.servings(r)
		var on: bool = r in menu
		var lock := swap and on and _locked(r)
		var b := UIKit.button("%s %s   %s   %d coins   can make %d   (%s)%s" % ["[x]" if on else "[ ]", Progress.recipe(r)["name"],
			Progress.recipe(r)["tech"], int(round(Progress.dish_price(r))), n, ", ".join(Progress.recipe_tags(r)),
			"   - on a ticket" if lock else ""], _toggle.bind(String(r), swap), (n > 0 or on) and not lock)
		v.add_child(b)
		if first == null and (n > 0 or on) and not lock:
			first = b
	var go := UIKit.button("Back to service" if swap else "Open the stall", _close_swap if swap else _open, not menu.is_empty())
	v.add_child(go)
	v.add_child(UIKit.label("Esc: back to service" if swap else "Esc: back to the yard (the stall stays shut tonight is fine too)", 17, UIKit.DIM))
	await get_tree().process_frame
	if not is_instance_valid(go):
		return
	if not menu.is_empty() and not swap:
		go.grab_focus()
	elif first:
		first.grab_focus()


func _toggle(r: String, swap := false) -> void:
	if r in menu:
		if swap and _locked(r):
			return
		menu.erase(r)
	elif is_pot(r):                              # the pot dish has its own slot (one at a time)
		if not has_pot() or menu.any(func(x): return is_pot(x)):
			return
		menu.append(r)
		if swap:
			swaps += 1
			_plog("swap")
	elif menu.filter(func(x): return not is_pot(x)).size() < max_menu():
		menu.append(r)
		if swap:
			swaps += 1
			_plog("swap")
	_rebuild_menu(swap)


func swap_dish(out_r: String, in_r: String) -> bool:
	"""rev 2 (D-079): the board's swap, for the bot and the probes."""
	if not out_r in menu or _locked(out_r) or in_r in menu or Progress.servings(in_r) <= 0:
		return false
	menu[menu.find(out_r)] = in_r
	swaps += 1
	_plog("swap")
	for c in customers:
		if c["state"] == "order" and not c["craving"].is_empty():
			c["choice"] = _best_choice(c)
			_update_bubble(c)
	return true


func _close_swap() -> void:
	if is_instance_valid(_menu_panel):
		_menu_panel.queue_free()
	_menu_panel = null
	stall.player.input_enabled = true
	for c in customers:
		if c["state"] == "order" and not c["craving"].is_empty():
			c["choice"] = _best_choice(c)
			_update_bubble(c)


func _open() -> void:
	if menu.is_empty():
		return
	if is_instance_valid(_menu_panel):
		_menu_panel.queue_free()
	_menu_panel = null
	stall.player.input_enabled = true
	phase = "service"
	Progress.stall_opened_today = true
	var awn := int(Progress.gear.get("awning", 0))
	to_come = int(round(float(M["base_customers"]) + float(M["per_reputation"]) * Progress.reputation + float(M["per_awning"]) * awn))
	to_come = maxi(1, int(round(to_come * Conditions.customers_k())))     # D-066
	_next = float(M.get("quiet_start_s", 8.0))                             # D-067
	var span := float(M["service_s"]) - float(M["last_orders_s"]) - _next - 10.0
	_gap = span / maxf(1.0, float(to_come))                                # D-078: spread across the evening
	burners.clear()
	for i in int(Progress.gear_value("burners")):
		burners.append({"recipe": "", "ticket": null, "t": 0.0})
	if not contest.is_empty():
		_open_contest()
		return
	_spawn_staff()
	_hint.text = "Walk to a seat and E to take an order · the stove: E plays a burner · the pass: E picks up / puts down · the board: swap a dish · Esc close early"
	_say_toast("Quiet for a moment: E at the stove puts a dish on the pass (W/S there to choose)")


func auto_menu() -> void:
	"""Probe/capture: the best-paying dishes the pantry can make."""
	var known: Array = Progress.recipes_known.filter(func(r): return Progress.servings(r) > 0)
	known.sort_custom(func(a, b): return Progress.dish_price(a) > Progress.dish_price(b))
	var plain: Array = known.filter(func(r): return not is_pot(r))
	menu = plain.slice(0, max_menu())
	var pots: Array = known.filter(func(r): return is_pot(r) and has_pot())
	if not pots.is_empty():
		menu.append(pots[0])
	_open()


# ------------------------------------------------------------------ 2. customers
func _makeable() -> Array:
	return menu.filter(func(r): return _can_serve(r))


func _can_serve(r: String) -> bool:
	if is_pot(r):
		return has_pot() and ((not pot.is_empty() and String(pot["recipe"]) == r and int(pot["bowls"]) > _pot_claimed(r))
			or (pot.is_empty() and Progress.servings(r) > 0))
	return Progress.servings(r) > 0


func _pot_claimed(r: String) -> int:
	return tickets.filter(func(c): return String(c["recipe"]) == r).size()


func _craving_share() -> float:
	if Progress.day < int(M.get("craving_from_day", 4)):
		return 0.0
	return minf(float(M["craving_share_max"]), float(M["craving_share_per_day"]) * (Progress.day - int(M["craving_from_day"]) + 1))


func fits(craving: Dictionary, r: String) -> bool:
	"""D-065: a dish fits only if it has every wanted taste and none of the unwanted ones."""
	var t := Progress.recipe_tags(r)
	for w in craving.get("want", []):
		if not w in t:
			return false
	for n in craving.get("not", []):
		if n in t:
			return false
	return true


func _make_craving(opts: Array) -> Dictionary:
	"""A craving some dish in `opts` satisfies, weighted by tonight's conditions. Rev 2 (D-079): opts is every known
	recipe you could make, not tonight's menu, so sometimes nothing on the menu fits and a swap is the answer."""
	var cands: Array = []
	var seen := {}
	for r in opts:
		var t := Progress.recipe_tags(r)
		for g in t:
			if not seen.has(g):
				seen[g] = true
				cands.append([{"want": [g], "text": "something %s" % g}, Conditions.craving_weight(g)])
		if not "bitter" in t and not seen.has("!bitter"):
			seen["!bitter"] = true
			cands.append([{"not": ["bitter"], "text": "nothing bitter"}, 1.0])
		if "sweet" in t and "tart" in t and not seen.has("sweet+tart"):
			seen["sweet+tart"] = true
			cands.append([{"want": ["sweet", "tart"], "text": "something sweet and tart"}, 0.8])
	var total := 0.0
	for c in cands:
		total += float(c[1])
	var x := randf() * total
	for c in cands:
		x -= float(c[1])
		if x <= 0.0:
			return c[0]
	return cands[0][0] if not cands.is_empty() else {}


func _best_choice(c: Dictionary) -> String:
	var opts := _makeable()
	var best := ""
	for r in opts:
		if fits(c["craving"], r) and (best == "" or Progress.dish_price(r) > Progress.dish_price(best)):
			best = r
	return best if best != "" else (opts[0] if not opts.is_empty() else "")


func _free_seat() -> int:
	for i in seat_taken.size():
		if seat_taken[i] == null:
			return i
	return -1


func _spawn_customer() -> void:
	seed(traffic_rng.randi())                # each arrival is a function of (world, day, arrival number): reproducible
	var opts := _makeable()
	var known: Array = Progress.recipes_known.filter(func(r): return Progress.servings(r) > 0)
	if opts.is_empty() and known.is_empty():
		to_come = 0
		return
	var type := "villager"
	var awn := int(Progress.gear.get("awning", 0))
	var full_k := 1.5 if Conditions.moon(Progress.day) == "full" else 1.0
	if not ivette_done and Progress.flag("met_ivette") and Progress.day % int(M.get("ivette_every_days", 7)) == 0:
		type = "ivette"
		ivette_done = true
	elif randf() < spirit_share() * full_k * (2.0 if spirits_tonight.is_empty() else 1.0):
		var who := _pick_spirit()
		if who != "":
			pim_done = pim_done or who == "pim"
			_spawn_spirit(who)
			return
	if type == "villager" and randf() < float(M["owl_share"][awn]) * Conditions.owl_k():
		type = "owl"
	if type in ["villager", "owl"] and divert_roll():
		return
	var craving := {}
	if (type == "ivette" or (type != "pim" and randf() < _craving_share())) and not known.is_empty():
		craving = _make_craving(known)
	if craving.is_empty() and opts.is_empty():
		return                                  # nothing on the menu to order and no craving: they walk on by
	var pat := float(M["stall_patience_s"]) * (float(M["owl_patience"]) if type == "owl" else 1.0) * Conditions.patience_k()
	var c := {"type": type, "state": "walk_in", "seat": -1, "recipe": "", "craving": craving, "items": [], "cooked": false,
		"patience": pat, "max": pat, "t": 0.0, "eat": 0.0, "walk": 0.0}
	if craving.is_empty():
		c["recipe"] = opts[randi() % opts.size()]
	else:
		c["choice"] = _best_choice(c)
		cravings_seen += 1
	_make_customer_node(c)
	customers.append(c)
	log_event("arrival", {"type": type, "craving": String(craving.get("text", "")), "recipe": String(c["recipe"])})
	var s := _free_seat()
	if s >= 0:
		_sit(c, s)
	else:
		c["state"] = "queue"
	if type == "ivette":
		var said := Dialogue.pick("ivette_customer", {"craving": String(craving.get("text", "something good")).trim_prefix("something ")})
		_say_toast("Ivette: \"%s\"" % (String(said[0]["text"]) if not said.is_empty() else "Hello!"))


func _make_customer_node(c: Dictionary) -> void:
	var n := Node2D.new()
	n.position = DOOR
	stall.world.add_child(n)
	var body := Node2D.new()
	body.name = "Body"
	n.add_child(body)
	match String(c["type"]):
		"pim":
			c["sprite"] = stall._kit_sprite(body, SPIRITS + "pim/stand.png", 120.0)
		"toad":
			c["sprite"] = stall._kit_sprite(body, SPIRITS + "toad/front.png", 118.0)
		"warden":
			c["sprite"] = stall._kit_sprite(body, SPIRITS + "warden/walk.png", 300.0)     # placeholder: redesign pending (prompt 55)
		"ivette":
			var tex := TextureRect.new()
			tex.texture = load("res://assets/portraits/ivette.png")
			tex.size = Vector2(120, 106)
			tex.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			tex.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
			tex.position = Vector2(-60, -170)
			stall._poly(body, GreyboxClearing.ellipse(Vector2(0, -50), 34, 56, 14), Color("#5a6a3a"))
			body.add_child(tex)
		_:
			var col := Color(FOLK_COLS[randi() % FOLK_COLS.size()]) if c["type"] == "villager" else Color("#4a5a8a")
			stall._poly(body, GreyboxClearing.ellipse(Vector2(0, 4), 30, 11, 12), Color(0, 0, 0, 0.3), false)
			stall._poly(body, PackedVector2Array([Vector2(-26, 0), Vector2(26, 0), Vector2(20, -80), Vector2(0, -96), Vector2(-20, -80)]), col)
			stall._poly(body, GreyboxClearing.ellipse(Vector2(0, -112), 20, 20, 14), col.lightened(0.35))
			if c["type"] == "owl":
				stall._poly(body, PackedVector2Array([Vector2(-26, -118), Vector2(26, -118), Vector2(0, -150)]), Color("#2a3060"))
	var bub := Node2D.new()
	bub.name = "Bubble"
	bub.z_index = 60
	n.add_child(bub)
	var bg := Polygon2D.new()
	bg.polygon = PackedVector2Array([Vector2(-110, -250), Vector2(110, -250), Vector2(110, -168), Vector2(12, -168), Vector2(0, -154), Vector2(-12, -168), Vector2(-110, -168)])
	bg.color = Color(0.08, 0.07, 0.12, 0.85)
	bub.add_child(bg)
	var icon := TextureRect.new()
	icon.size = Vector2(60, 60)
	icon.position = Vector2(-104, -242)
	icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	bub.add_child(icon)
	var lab := UIKit.label("", 17, UIKit.TEXT, false)
	lab.position = Vector2(-40, -246)
	lab.size = Vector2(146, 70)
	lab.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	bub.add_child(lab)
	var bar := Polygon2D.new()
	bar.polygon = PackedVector2Array([Vector2(-100, -262), Vector2(100, -262), Vector2(100, -256), Vector2(-100, -256)])
	bar.color = UIKit.GOOD
	bub.add_child(bar)
	c["node"] = n
	c["body"] = body
	c["bubble"] = bub
	c["icon"] = icon
	c["label"] = lab
	c["bar"] = bar
	bub.visible = false


func _sit(c: Dictionary, s: int) -> void:
	c["seat"] = s
	seat_taken[s] = c
	c["state"] = "walk_in"
	c["from"] = (c["node"] as Node2D).position
	c["walk"] = 0.0


func _update_bubble(c: Dictionary) -> void:
	var bub: Node2D = c["bubble"]
	var lab: Label = c["label"]
	var icon: TextureRect = c["icon"]
	bub.visible = c["state"] in ["order", "wait", "eat"]
	lab.remove_theme_color_override("font_color")
	match String(c["state"]):
		"order":
			if c["craving"].is_empty():
				lab.text = "Ready to order"
				icon.texture = null
			else:
				var ch := String(c.get("choice", ""))
				var ok := ch != "" and fits(c["craving"], ch)
				lab.text = "\"%s\"\n%s %s" % [String(c["craving"]["text"]).capitalize(), "→" if ok else "✗",
					Progress.recipe(ch)["name"] if ch != "" and c.get("choosing", false) else ("nothing on the menu" if not ok else "")]
				if not ok:
					lab.add_theme_color_override("font_color", UIKit.BAD)
				icon.texture = dish_tex(ch) if ch != "" and c.get("choosing", false) else null
		"wait":
			lab.text = String(Progress.recipe(c["recipe"])["name"])
			icon.texture = dish_tex(String(c["recipe"]))
		"eat":
			lab.text = "Mm..."
			icon.texture = dish_tex(String(c["recipe"]))


func cycle_choice(dir: int) -> void:
	"""W/S: at a craving customer's seat, which menu dish; at the stove with nothing to cook, which dish for the pass."""
	var c = _choosing if _choosing != null else _near_customer()
	if c != null and c["state"] == "order" and not c["craving"].is_empty():
		var opts := _makeable()
		if opts.is_empty():
			return
		c["choosing"] = true
		var i := opts.find(String(c.get("choice", "")))
		c["choice"] = opts[(i + dir + opts.size()) % opts.size()]
		_update_bubble(c)
		return
	var opts2 := _makeable()
	if opts2.is_empty():
		return
	shelf_pick = (shelf_pick + dir + opts2.size()) % opts2.size()
	_say_toast("For the pass: " + String(Progress.recipe(opts2[shelf_pick])["name"]))


func _near_customer():
	var best = null
	var bd := 140.0
	for c in customers:
		if int(c["seat"]) < 0:
			continue
		var d := stall.player.global_position.distance_to(seats[int(c["seat"])] + Vector2(0, 46))
		if d < bd:
			bd = d
			best = c
	return best


# ------------------------------------------------------------------ 3. the stations
func act(id: String) -> void:
	if phase != "service" or _menu_panel != null:
		return
	if id.begins_with("seat_"):
		var c = seat_taken[int(id.trim_prefix("seat_"))]
		if c != null:
			_act_seat(c)
		return
	match id:
		"stove": _act_stove()
		"pass": _act_pass()
		"pot": _act_pot()
		"board":
			if last_orders:
				_say_toast("Too late to change the menu tonight")
			else:
				_show_menu(true)


func _act_seat(c: Dictionary) -> void:
	match String(c["state"]):
		"order":
			if not c["craving"].is_empty() and not c.get("choosing", false):
				c["choosing"] = true             # first E: show the dish you'd make; W/S changes it, E confirms
				if not autoplay:
					_choosing = c
					stall.player.input_enabled = false
					_say_toast("W/S: which dish · E: take the order · Esc: not yet")
				_update_bubble(c)
				return
			_end_choosing()
			var r := String(c["recipe"]) if c["craving"].is_empty() else String(c.get("choice", ""))
			if not c["craving"].is_empty() and (r == "" or not fits(c["craving"], r)) and c["type"] != "judge":
				_say_toast("Nothing on the menu fits: swap a dish at the board")
				return
			if not place_order(c, r):
				_say_toast("You're out of %s: swap it at the board" % (Progress.recipe(r)["name"] if r != "" else "that"))
				return
			_plog("craving" if not c["craving"].is_empty() else "order")
			_say_toast("Order: %s" % Progress.recipe(r)["name"])
		"wait":
			for d in hands:
				if String(d["recipe"]) == String(c["recipe"]):
					hands.erase(d)
					_plog("serve")
					_serve(c, float(d["q"]))
					_draw_carry()
					return
			_say_toast("They're waiting for %s" % Progress.recipe(c["recipe"])["name"])


func place_order(c: Dictionary, r: String) -> bool:
	"""One order, from the player or a server: reserve the ingredients now (a pot bowl reserves nothing: the pot
	took them), so nobody can spend them twice."""
	if c["state"] != "order" or r == "" or not _can_serve(r):
		return false
	c["recipe"] = r
	if is_pot(r):
		c["cooked"] = true                # a bowl from the pot (its ingredients went in when you started it)
	else:
		for ing in Progress.recipe(r)["needs"]:
			c["items"].append_array(Progress.take_from_pantry(ing, int(Progress.recipe(r)["needs"][ing])))
	c["state"] = "wait"
	c["patience"] = c["max"]              # they relax once they've ordered
	c.erase("order_claim")
	tickets.append(c)
	_update_bubble(c)
	return true


func _end_choosing() -> void:
	if _choosing != null:
		_choosing = null
		if phase == "service" and _menu_panel == null:
			stall.player.input_enabled = true


func _near_stove() -> bool:
	return stall.player.global_position.distance_to(STOVE) < 190.0


func _act_stove() -> void:
	for i in burners.size():                    # a burner in its window comes first
		if _in_window(burners[i], 0.25):
			play_burner(i)
			return
	var free := -1
	for i in burners.size():
		if burners[i]["recipe"] == "":
			free = i
			break
	if free < 0:
		_say_toast("Every burner is busy")
		return
	for c in tickets:                           # the oldest ticket nobody's cooking yet
		if not c["cooked"] and not _covered(c) and not is_pot(String(c["recipe"])):
			c["cooked"] = true
			_light_burner(burners[free], String(c["recipe"]), c, c["items"])
			c["items"] = []
			return
	start_shelf()


func _covered(c: Dictionary) -> bool:
	"""Is there already a dish for this ticket (cooking, on the pass, in hand) that older tickets don't claim?"""
	var r := String(c["recipe"])
	var have := 0
	for b in burners:
		if String(b["recipe"]) == r:
			have += 1
	for d in pass_dishes + hands + staff_carried():
		if String(d["recipe"]) == r:
			have += 1
	if not pot.is_empty() and String(pot["recipe"]) == r:
		have += int(pot["bowls"])
	var before := 0
	for t in tickets:
		if t == c:
			break
		if String(t["recipe"]) == r:
			before += 1
	return have > before


func start_shelf() -> void:
	"""Cook a menu dish nobody has ordered yet: it goes to the pass for the next order that wants it."""
	var opts := _makeable()
	if opts.is_empty():
		_say_toast("Nothing to cook")
		return
	opts = opts.filter(func(x): return not is_pot(x))
	if opts.is_empty():
		_say_toast("The pot dish is cooked at the pot")
		return
	var r: String = opts[clampi(shelf_pick, 0, opts.size() - 1)]
	for b in burners:
		if b["recipe"] == "":
			var items: Array = []
			for ing in Progress.recipe(r)["needs"]:
				items.append_array(Progress.take_from_pantry(ing, int(Progress.recipe(r)["needs"][ing])))
			_light_burner(b, r, null, items)
			_say_toast("A %s for the pass" % Progress.recipe(r)["name"])
			return
	_say_toast("Every burner is busy")


func _act_pass() -> void:
	_plog("pass")
	if not pass_dishes.is_empty() and hands.size() < carry_max():
		log_event("pass_pickup", {"dishes": pass_dishes.map(func(d): return [String(d["recipe"]), float(d["t"])])})
		while not pass_dishes.is_empty() and hands.size() < carry_max():
			hands.append(pass_dishes.pop_front())
		_draw_carry()
		_draw_pass()
		return
	if not hands.is_empty():
		if pass_dishes.size() + hands.size() > int(M["pass_max"]):
			_say_toast("The pass is full")
			return
		for d in hands:
			log_event("pass_dish_added", {"recipe": String(d["recipe"])})
		pass_dishes.append_array(hands)
		hands.clear()
		_draw_carry()
		_draw_pass()
		return
	_say_toast("Nothing on the pass")


# ------------------------------------------------------------------ G-4 §5: the simmer pot
func _act_pot() -> void:
	if pot.is_empty():
		var rs: Array = menu.filter(func(r): return is_pot(r))
		if rs.is_empty():
			_say_toast("Put a pot dish on the menu at the board first")
			return
		var r := String(rs[0])
		if Progress.servings(r) <= 0:
			_say_toast("Not enough for a pot of %s" % Progress.recipe(r)["name"])
			return
		var q := 0.0
		var n := 0
		for ing in Progress.recipe(r)["needs"]:
			for it in Progress.take_from_pantry(ing, int(Progress.recipe(r)["needs"][ing])):
				q += float(it["q"])
				n += 1
		var bowls := int(Progress.recipe(r).get("bowls", 3)) + (1 if int(Progress.mastery.get(r, 0)) >= 3 else 0)
		made["pot:" + r] = int(made.get("pot:" + r, 0)) + 1
		pot = {"recipe": r, "prog": 0.0, "q": q / maxf(1.0, n) * 0.85, "since": 0.0, "bowls": bowls, "ready": false, "t": 0.0}
		_say_toast("A pot of %s on: stir it on the pulse (E)" % Progress.recipe(r)["name"])
		return
	if not pot["ready"]:
		var ph := fmod(float(pot["t"]), float(M["pot_pulse_s"])) / float(M["pot_pulse_s"])
		var on_beat := ph < 0.18 or ph > 0.88
		_plog("stir")
		pot["q"] = clampf(float(pot["q"]) + (0.05 if on_beat else -0.03), 0.05, 1.0)
		pot["since"] = 0.0
		_say_toast("A good stir" if on_beat else "Off the beat")
		return
	if int(pot["bowls"]) <= 0:
		pot = {}
		_act_pot()
		return
	if hands.size() >= carry_max():
		_say_toast("Your hands are full")
		return
	hands.append({"recipe": String(pot["recipe"]), "q": float(pot["q"]), "t": 0.0})
	pot["bowls"] = int(pot["bowls"]) - 1
	_draw_carry()
	if int(pot["bowls"]) <= 0:
		_say_toast("The pot's empty")
		pot = {}


func _tick_pot(delta: float) -> void:
	if pot.is_empty():
		return
	pot["t"] = float(pot["t"]) + delta
	if pot["ready"]:
		return
	pot["prog"] = float(pot["prog"]) + delta / float(M["pot_s"])
	pot["since"] = float(pot["since"]) + delta
	if float(pot["since"]) > float(M["pot_catch_s"]):
		pot["q"] = maxf(0.05, float(pot["q"]) - delta * 0.08)      # catching on the bottom
	if float(pot["since"]) > float(M["pot_burn_s"]):
		_say_toast("The pot burnt!")
		pot = {}
		return
	if float(pot["prog"]) >= 1.0:
		pot["ready"] = true
		_say_toast("The pot's ready: E at the pot ladles a bowl")


# ------------------------------------------------------------------ G-4 §4: spirit regulars and Kinship
const REGULARS := ["pim", "toad", "warden"]
const REG_NAMES := {"pim": "Pim", "toad": "the Tallowtoads", "warden": "the Warden"}


func _eligible_spirits() -> Array:
	var out: Array = []
	var hired: Array = Progress.staff.map(func(h): return String(h["kind"]))
	if not "pim" in spirits_tonight and not "pim" in hired and Progress.day >= int(M["pim_from_day"]):
		out.append("pim")
	if not "toad" in spirits_tonight and not "toad" in hired and Progress.flag("met_ivette"):
		out.append("toad")
	if not "warden" in spirits_tonight and not "warden" in hired and Progress.flag("act3"):
		out.append("warden")
	return out


func spirit_share() -> float:
	"""D-075: the Pact returning. Total Kinship raises the spirit share of customers from a trickle to ~35%."""
	var k := clampf(Progress.total_hearts() / 9.0, 0.0, 1.0)
	return lerpf(float(M["spirit_share_base"]), float(M["spirit_share_max"]), k)


func regular_ok(who: String, r: String) -> bool:
	"""What each regular won't eat."""
	match who:
		"pim": return not "bitter" in Progress.recipe_tags(r)
		"toad": return not "smoky" in Progress.recipe_tags(r)
		"warden":
			for ing in Progress.recipe(r)["needs"]:
				if String(Progress.E["ingredients"][ing].get("area", "")) == "thorn":
					return false
			return true
	return true


func _free_table() -> int:
	for t in range(0, seats.size() - 1, 2):
		if seat_taken[t] == null and seat_taken[t + 1] == null:
			return t
	return -1


func _pick_spirit() -> String:
	var el := _eligible_spirits()
	var pool: Array = []
	for who in el:
		if not _makeable().any(func(r): return regular_ok(who, r)):
			continue
		if who in ["toad", "warden"] and _free_table() < 0:
			continue
		var w := 2.0 if Progress.hearts(who) >= 2.0 else 1.0       # 2 hearts: they visit more often
		pool.append([who, w])
	if pool.is_empty():
		return ""
	var tot := 0.0
	for p in pool:
		tot += float(p[1])
	var x := randf() * tot
	for p in pool:
		x -= float(p[1])
		if x <= 0.0:
			return String(p[0])
	return String(pool[0][0])


func _spawn_spirit(who: String) -> void:
	spirits_tonight.append(who)
	var opts: Array = _makeable().filter(func(r): return regular_ok(who, r))
	var r := String(opts[randi() % opts.size()])
	var pat := float(M["stall_patience_s"]) * Conditions.patience_k() * (1.4 if who == "warden" else 1.0)
	var n := 2 if who == "toad" else 1
	var made: Array = []
	var t := _free_table()
	for k in n:
		var c := {"type": who, "state": "walk_in", "seat": -1, "recipe": r, "craving": {}, "items": [], "cooked": false,
			"patience": pat, "max": pat, "t": float(k) * 0.4, "eat": 0.0, "walk": 0.0}
		_make_customer_node(c)
		(c["node"] as Node2D).position += Vector2(60.0 * k, 20.0 * k)
		customers.append(c)
		if who == "pim":
			var s := _free_seat()
			if s >= 0:
				_sit(c, s)
			else:
				c["state"] = "queue"
		elif who == "warden":
			_sit(c, t)
			seat_taken[t + 1] = c                   # the Warden takes the whole table
			c["seat2"] = t + 1
		else:
			_sit(c, t + k)
		made.append(c)
	if who == "toad":
		made[0]["mate"] = made[1]
		made[1]["mate"] = made[0]
	var said := Dialogue.pick("regular_arrives_" + who)
	_say_toast(String(said[0]["text"]) if not said.is_empty() else "%s arrive%s" % [String(REG_NAMES[who]).capitalize(), "" if who == "toad" else "s"])


func _kin(who: String, d: float) -> void:
	if not who in REGULARS:
		return
	kin_log.append([who, d])
	var h := Progress.add_kinship(who, d)           # rewards, lines and scenes are queued for home (Progress)
	if h > 0:
		var unlock := {1: "their Almanac page", 2: "they'll visit more often", 3: "they could help at the stall",
			4: "they have a story to tell", 5: "a gift"}[h] as String
		_say_toast("%s: %d heart%s (%s)" % [String(REG_NAMES[who]).capitalize(), h, "" if h == 1 else "s", unlock])


func _regular_tips(c: Dictionary) -> String:
	"""Spirits tip in kind: the Toads in tallow, the Warden in moss."""
	match String(c["type"]):
		"toad":
			Progress.materials["tallow"] = int(Progress.materials.get("tallow", 0)) + 1
			return " +1 tallow"
		"warden":
			var n := 1 + (1 if float(c["q"]) > 0.7 else 0)
			for i in n:
				Progress.pantry.append({"id": "warden_moss", "area": "market", "q": 0.9, "age": 0})
			if not "warden_moss" in Progress.seen:
				Progress.seen.append("warden_moss")
				Progress.teach_possible()
			return " +%d warden moss" % n
	return ""


func _pim_steals() -> void:
	"""Pim pockets a glowing dish left on the pass too long while Pim's here (unpaid)."""
	if not customers.any(func(c): return c["type"] == "pim" and c["state"] in ["order", "wait", "eat"]):
		return
	for d in pass_dishes:
		if float(d["t"]) > float(M["pim_steal_s"]) and "glowing" in Progress.recipe_tags(String(d["recipe"])):
			pass_dishes.erase(d)
			_draw_pass()
			log_event("pim_steal", {"recipe": String(d["recipe"]), "age": float(d["t"])})
			_say_toast("Pim pockets the %s from the pass!" % String(Progress.recipe(d["recipe"])["name"]).to_lower())
			return


func _warden_seated() -> bool:
	return customers.any(func(c): return c["type"] == "warden" and c["state"] in ["order", "wait", "eat"])


# ------------------------------------------------------------------ G-4 §7: Vessa across the lane
const VESSA_STALL := Vector2(560, -250)


func _add_vessa_stall() -> void:
	"""Placeholder greybox: her stall across the lane (art waits for her redesign, prompt 46)."""
	var n := Node2D.new()
	n.position = VESSA_STALL
	n.z_index = -2
	stall.world.add_child(n)
	stall._poly(n, PackedVector2Array([Vector2(-130, 0), Vector2(130, 0), Vector2(120, -110), Vector2(-120, -110)]), Color("#4a3a5a"))
	stall._poly(n, PackedVector2Array([Vector2(-150, -110), Vector2(150, -110), Vector2(110, -170), Vector2(-110, -170)]), Color("#c8a060"))
	stall._poly(n, GreyboxClearing.ellipse(Vector2(60, -30), 26, 56, 14), Color("#e0c890"))     # Vessa (placeholder)
	var l := UIKit.label("Vessa's noodles", 18, UIKit.EDGE, false)
	l.position = Vector2(-90, -205)
	l.size = Vector2(180, 24)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	n.add_child(l)


func divert_check() -> bool:
	"""The decision alone, on the seeded traffic stream (the probes count it over many walk-ins)."""
	if not Vessa.arrived() or not contest.is_empty():
		return false
	return traffic_rng.randf() < Vessa.share(Progress.reputation)


func divert_roll() -> bool:
	"""An ordinary walk-in heads to Vessa's stall instead (0-25% by relative reputation). Counted apart from walk-outs."""
	if not divert_check():
		return false
	diverted += 1
	log_event("walkin_diverted", {"share": Vessa.share(Progress.reputation)})
	var w := Node2D.new()                         # they cross the lane to her stall and are gone
	w.position = DOOR
	stall.world.add_child(w)
	stall._poly(w, PackedVector2Array([Vector2(-22, 0), Vector2(22, 0), Vector2(16, -70), Vector2(0, -84), Vector2(-16, -70)]), Color("#7a6a7a"))
	var tw := create_tween()
	tw.tween_property(w, "position", VESSA_STALL + Vector2(-60, 40), 3.0)
	tw.tween_property(w, "modulate:a", 0.0, 0.6)
	tw.tween_callback(w.queue_free)
	return true


func _say_lines(lines: Array, then: Callable) -> void:
	"""A small say box at the stall (placeholder UI): E, Enter or the button for the next line."""
	if lines.is_empty():
		then.call()
		return
	stall.player.input_enabled = false
	if is_instance_valid(_say_panel):
		_say_panel.queue_free()
	var ln: Dictionary = lines[0]
	_say_panel = UIKit.panel(Vector2(360, 760), Vector2(1200, 0))
	ui.add_child(_say_panel)
	var v := VBoxContainer.new()
	_say_panel.add_child(v)
	v.add_child(UIKit.label(String(Dialogue.speaker(String(ln["speaker"]))["name"]), 22, UIKit.EDGE))
	var t := UIKit.label(String(ln["text"]), 21)
	t.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	t.custom_minimum_size = Vector2(1140, 0)
	v.add_child(t)
	var rest := lines.slice(1)
	var b := UIKit.button("Next" if not rest.is_empty() else "Go on", func():
		_say_panel.queue_free()
		_say_panel = null
		_say_lines(rest, then))
	v.add_child(b)
	await get_tree().process_frame
	if is_instance_valid(b):
		b.grab_focus()


func _plog(kind: String) -> void:
	if not _staff_acting:
		player_log.append([svc_t, kind])


func log_event(name: String, data := {}) -> void:
	service_log.append([svc_t, name, data])
	service_event.emit(name, data)


# ------------------------------------------------------------------ G-4 §7: the weekly cook-off
func _open_contest() -> void:
	"""Three judges at the centre tables, one craving each, from what tonight's menu can make. No ordinary walk-ins,
	no helpers (it's your cook-off; no wages either), the same ordering, cooking and serving rules as any evening."""
	to_come = 0
	var opts := _makeable()
	var kinds := ["villager", _judge_spirit(), "brannoch"]
	for i in 3:
		var craving := _make_craving(opts) if not opts.is_empty() else {}
		var c := {"type": "judge", "judge": kinds[i], "state": "order", "seat": -1, "recipe": "", "craving": craving,
			"items": [], "cooked": false, "patience": 9999.0, "max": 9999.0, "t": 0.0, "eat": 0.0, "walk": 0.0}
		if not craving.is_empty():
			c["choice"] = _best_choice(c)
		_make_customer_node(c)
		_dress_judge(c)
		customers.append(c)
		c["seat"] = i
		seat_taken[i] = c
		(c["node"] as Node2D).position = seats[i]
		(c["bar"] as Polygon2D).visible = false
		_update_bubble(c)
		contest["judges"].append(c)
	_hint.text = "Cook-off! Take each judge's order (E at the seat, W/S to choose), cook it and serve it before the clock runs out"
	var said := Dialogue.pick("contest_start")
	_say_toast("Vessa: \"%s\"" % String(said[0]["text"]) if not said.is_empty() else "The cook-off begins!")
	_contest_emit("contest_start", {"duration": float(Vessa.V()["contest_s"]), "targets": contest["targets"]})


func _judge_spirit() -> String:
	var best := "pim"
	for w in REGULARS:
		if Progress.hearts(w) > Progress.hearts(best):
			best = w
	return best


func _dress_judge(c: Dictionary) -> void:
	"""Placeholder looks: the spirit judge in its still pose, Brannoch as a stout greybox with his name."""
	var body: Node2D = c["body"]
	match String(c["judge"]):
		"pim", "toad", "warden":
			for ch in body.get_children():
				ch.queue_free()
			var pose := {"pim": "pim/sit.png", "toad": "toad/side.png", "warden": "warden/rest.png"}[c["judge"]] as String
			c["sprite"] = stall._kit_sprite(body, SPIRITS + pose, 120.0 if c["judge"] != "warden" else 260.0)
		"brannoch":
			stall._poly(body, GreyboxClearing.ellipse(Vector2(0, -60), 40, 50, 14), Color("#7a5a3a"))
	var tag := UIKit.label({"villager": "Judge", "brannoch": "Brannoch"}.get(String(c["judge"]), String(REG_NAMES.get(c["judge"], "Judge")).capitalize()), 16, UIKit.EDGE, false)
	tag.position = Vector2(-60, -150)
	tag.size = Vector2(120, 22)
	tag.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	(c["node"] as Node2D).add_child(tag)


func contest_left() -> float:
	return maxf(0.0, float(Vessa.V()["contest_s"]) - float(contest["t"]))


func _tick_contest(delta: float) -> void:
	if contest["resolved"]:
		return
	contest["t"] = float(contest["t"]) + delta
	_clock.text = "Cook-off  %d s" % int(ceil(contest_left()))
	if not contest["warned"] and contest_left() <= float(Vessa.V()["warning_s"]):
		contest["warned"] = true
		_say_toast("%d seconds!" % int(Vessa.V()["warning_s"]))
		_contest_emit("contest_warning", {"left": contest_left()})
	for c in customers.duplicate():
		if c["state"] in ["eat", "leave"]:
			_tick_customer(c, delta)              # judges taste, then step away (no patience during a cook-off)
	for b in burners:
		_tick_burner(b, delta)
	for d in pass_dishes:
		d["t"] = float(d["t"]) + delta
	_tick_pot(delta)
	_draw_rail()
	if autoplay:
		_autoplay(delta)
	if contest_left() <= 0.0 or contest["judges"].all(func(j): return j.has("score")):
		_resolve_contest()


func _judge_served(c: Dictionary, q: float) -> void:
	"""A plate reaches a judge: scored on fit, quality and speed. Only plates served before the clock runs out count
	(the clock is checked before this frame's tick, so a delivery in the last frame counts)."""
	if contest.is_empty() or contest["resolved"] or c.has("score"):
		return
	var fit: bool = c["craving"].is_empty() or fits(c["craving"], String(c["recipe"]))
	c["score"] = Vessa.judge_score(true, fit, q, float(contest["t"]))
	c["fit"] = fit
	_contest_emit("contest_judge_served", {"judge": String(c["judge"]), "score": c["score"], "fit": fit, "t": float(contest["t"])})


func _resolve_contest() -> void:
	"""Exactly once: missing plates score 0, the totals are compared, the result is applied, the stall closes."""
	if contest["resolved"]:
		return
	contest["resolved"] = true
	var mine := 0.0
	var rows: Array = []
	for j in contest["judges"]:
		var sc := float(j.get("score", 0.0))
		mine += sc
		rows.append({"judge": String(j["judge"]), "score": sc, "served": j.has("score"), "fit": j.get("fit", false)})
	var hers := 0.0
	for t in contest["targets"]:
		hers += float(t)
	var res := Vessa.resolve(snappedf(mine, 0.1), snappedf(hers, 0.1))
	contest["result"] = {"mine": snappedf(mine, 0.1), "hers": snappedf(hers, 0.1), "rows": rows, "won": res.get("won", false),
		"coins": int(res.get("coins", 0)), "lines": res.get("lines", [])}
	_contest_emit("contest_finish", contest["result"])
	_close()


func _contest_emit(name: String, data: Dictionary) -> void:
	log_event(name, data)
	contest_event.emit(name, data)


# ------------------------------------------------------------------ G-4 §6: staff (rules in Staff, AI in MarketStaff)
func _spawn_staff() -> void:
	var i := 0
	for h in Progress.staff:
		var s := MarketStaff.new()
		stall.world.add_child(s)
		var start := STOVE + Vector2(60, 70) if String(h["role"]) == "cook" else PASS + Vector2(60 + 40 * i, 70)
		s.setup(self, h, start, hash("%s:%d" % [String(h["id"]), Progress.day]))
		staff_nodes.append(s)
		i += 1


func staff_carried() -> Array:
	var out: Array = []
	for s in staff_nodes:
		if s.dish != null:
			out.append(s.dish)
	return out


func staff_take_order(c: Dictionary, s) -> bool:
	"""A server takes an order. Cravings: with their Skill they pick the best-fitting dish; otherwise they write down
	a plain order and the craving goes unmet (no craving bonus). Plain customers: what they asked for."""
	if c["state"] != "order":
		return false
	var r := String(c["recipe"])
	if not c["craving"].is_empty():
		r = _best_fit(c)
		if r == "" or s._rng.randf() >= s.skill():
			var opts := _makeable()
			if opts.is_empty():
				c["staff_skip_until"] = svc_t + 5.0
				return false
			r = String(opts[s._rng.randi() % opts.size()])
			if not fits(c["craving"], r):
				c["craving"] = {}                      # the craving goes unmet: a plain order
				c["craving_missed"] = true
	if not place_order(c, r):
		c["staff_skip_until"] = svc_t + 5.0        # out of it: wait for the player to swap the menu
		return false
	return true


func staff_serve(c: Dictionary, d: Dictionary, s) -> bool:
	if c["state"] != "wait" or String(c["recipe"]) != String(d["recipe"]):
		return false
	c["served_charm"] = float(s.data["charm"])
	_serve(c, float(d["q"]))
	return true


func staff_light(i: int, c: Dictionary, s) -> void:
	"""A cook lights a burner for a ticket: that ticket's reserved ingredients go in, nothing from the pantry."""
	var b: Dictionary = burners[i]
	c["cooked"] = true
	_light_burner(b, String(c["recipe"]), c, c["items"])
	c["items"] = []
	b["cook"] = s._id()
	s.auto_times(b)


func staff_stir(on_beat: bool) -> void:
	if pot.is_empty() or pot["ready"]:
		return
	pot["q"] = clampf(float(pot["q"]) + (0.05 if on_beat else -0.03), 0.05, 1.0)
	pot["since"] = 0.0


func staff_pot_step(s) -> bool:
	"""A cook starts a pot for waiting pot orders, or ladles a bowl onto the pass when one is wanted."""
	var waiting: Array = tickets.filter(func(c): return is_pot(String(c["recipe"])) and c["state"] == "wait")
	if waiting.is_empty():
		return false
	var r := String(waiting[0]["recipe"])
	var out := 0
	for d in pass_dishes + hands + staff_carried():
		if String(d["recipe"]) == r:
			out += 1
	if out >= waiting.filter(func(c): return String(c["recipe"]) == r).size():
		return false
	if pot.is_empty():
		if menu.has(r) and Progress.servings(r) > 0:
			_staff_acting = true
			_act_pot()                              # starts the pot (same rules as the player)
			_staff_acting = false
			return true
		return false
	if pot["ready"] and String(pot["recipe"]) == r and int(pot["bowls"]) > 0:
		pass_dishes.append({"recipe": r, "q": float(pot["q"]), "t": 0.0})
		pot["bowls"] = int(pot["bowls"]) - 1
		if int(pot["bowls"]) <= 0:
			pot = {}
		_draw_pass()
		return true
	return false


# ------------------------------------------------------------------ cooking
func _light_burner(b: Dictionary, r: String, ticket, items: Array) -> void:
	b["recipe"] = r
	b["ticket"] = ticket
	b["t"] = 0.0
	b["tech"] = Progress.recipe(r)["tech"]
	b["flipped"] = false
	b["flip_ok"] = 1.0
	var q := 0.0
	for it in items:
		q += float(it["q"])
	b["ing_q"] = q / maxf(1.0, items.size()) if not items.is_empty() else 0.7


func _total(b: Dictionary) -> float:
	return float(M["stall_grill_s"]) if b["tech"] == "grill" else float(M["stall_steam_s"])


func _windows(b: Dictionary) -> Array:
	var T := _total(b)
	if b["tech"] == "grill":
		return [[T * 0.38, T * 0.6, "flip"], [T * 0.85, T * 1.15, "done"]]
	return [[T * 0.85, T * 1.15, "done"]]


func _in_window(b: Dictionary, slack := 0.0) -> bool:
	if b["recipe"] == "":
		return false
	var t := float(b["t"])
	for w in _windows(b):
		if w[2] == "flip" and b["flipped"]:
			continue
		if t >= float(w[0]) - slack and t <= float(w[1]):
			return true
	return false


func _tick_burner(b: Dictionary, delta: float) -> void:
	if b["recipe"] == "":
		return
	b["t"] = float(b["t"]) + delta
	var w := _windows(b)
	if b["tech"] == "grill" and not b["flipped"] and float(b["t"]) > float(w[0][1]):
		b["flipped"] = true                     # missed the flip: one side scorched
		b["flip_ok"] = 0.6
	if float(b["t"]) > _total(b) * float(M["burn_k"]):
		_finish(b, 0.15)
		_say_toast("Something burnt on the stove!")
		return
	if b.has("cook") and b.has("auto"):                  # a hired cook works their burner (if they're at the stove)
		var who = staff_nodes.filter(func(s): return s._id() == String(b["cook"]))
		if who.is_empty() or (who[0] as Node2D).position.distance_to(STOVE + Vector2(60, 70)) > 60.0:
			return
		var t := float(b["t"])
		var a: Array = b["auto"]
		var i := burners.find(b)
		if b["tech"] == "grill" and not b["flipped"] and t >= float(a[0]):
			_resolve_burner(i)
		elif (b["tech"] != "grill" or b["flipped"]) and t >= float(a[a.size() - 1]):
			_resolve_burner(i)


func play_burner(i: int) -> void:
	if i >= burners.size() or not _near_stove():
		return
	if burners[i]["recipe"] != "":
		_plog("window")
	_resolve_burner(i)


func _resolve_burner(i: int) -> void:
	var b: Dictionary = burners[i]
	if b["recipe"] == "":
		return
	var t := float(b["t"])
	var w := _windows(b)
	if b["tech"] == "grill" and not b["flipped"]:
		b["flipped"] = true
		var ok := t >= float(w[0][0]) and t <= float(w[0][1])
		b["flip_ok"] = 1.0 if ok else 0.6
		if not b.has("cook"):
			_say_toast("Flipped!" if ok else "Flipped too early")
		return
	var done: Array = w[w.size() - 1]
	var ideal := (float(done[0]) + float(done[1])) * 0.5
	var tol := (float(done[1]) - float(done[0])) * 0.5
	var cook := clampf(1.0 - maxf(0.0, absf(t - ideal) - tol * 0.3) / (tol * 2.5), 0.25, 1.0)
	if t < float(done[0]) - tol * 2.0:
		cook = 0.3
	_finish(b, cook * float(b["flip_ok"]))


func _finish(b: Dictionary, cook_q: float) -> void:
	var d := {"recipe": String(b["recipe"]), "q": clampf(float(b["ing_q"]) * cook_q, 0.05, 1.0), "t": 0.0}
	made[d["recipe"]] = int(made.get(d["recipe"], 0)) + 1
	var by_cook := b.has("cook")
	b["recipe"] = ""
	b["ticket"] = null
	b.erase("cook")
	b.erase("auto")
	if hands.size() < carry_max() and _near_stove() and not by_cook:
		hands.append(d)
		_draw_carry()
	else:
		pass_dishes.append(d)
		log_event("pass_dish_added", {"recipe": String(d["recipe"])})
		_draw_pass()


# ------------------------------------------------------------------ serving and paying
func _serve(c: Dictionary, q: float) -> void:
	if c["state"] != "wait":
		return                                   # served once only
	var r := String(c["recipe"])
	tickets.erase(c)
	if not c["cooked"]:
		Progress.give_back(c["items"])         # served from someone else's dish: this order's ingredients go back
		c["items"] = []
	c["cooked"] = true
	c["q"] = q
	c["state"] = "eat"
	if c["type"] == "judge":
		_judge_served(c, q)
	c["eat"] = float(M["eat_s"]) * (float(M["warden_eat_k"]) if c["type"] == "warden" else 1.0)
	if c.has("mate"):
		c["served_at"] = svc_t
	_update_bubble(c)


func _pay(c: Dictionary) -> void:
	if c.get("paid", false):
		return                                   # paid once only
	c["paid"] = true
	if c["type"] == "judge":
		_leave(c, false)                         # judges score, they don't pay
		return
	var r := String(c["recipe"])
	var q := float(c["q"])
	var price := Progress.dish_price(r) * q
	if not c["craving"].is_empty():
		price *= 1.0 + float(M.get("craving_bonus", 0.25))
		cravings_served += 1
	var tip := 0.0
	var frac := clampf(float(c["patience"]) / float(c["max"]), 0.0, 1.0)
	match String(c["type"]):
		"owl": tip = Progress.dish_price(r) * float(M["owl_tip"]) * frac * q
		"pim": price = Progress.dish_price(r) * randf_range(0.5, 2.5)
		"toad", "warden":
			price *= 0.85                              # spirits pay a little less...
			tip = Progress.dish_price(r) * float(M["tip_max"]) * 2.0 * frac * q    # ...and tip a lot more
		_: tip = Progress.dish_price(r) * float(M["tip_max"]) * frac * q
	if c.has("served_charm"):
		tip *= 1.0 + float(Progress.E["staff"]["charm_tip_k"]) * float(c["served_charm"])     # a charming server
	var together := false
	if c.has("mate") and (c["mate"] as Dictionary).has("served_at") and c.has("served_at") \
			and absf(float(c["served_at"]) - float(c["mate"]["served_at"])) <= float(M["toad_together_s"]):
		tip *= 1.0 + float(M["toad_together_bonus"])
		together = true
	if Progress.recipe(r).get("calming", false):
		calm_t = float(M["calm_s"])
	var extra := _regular_tips(c)
	if c["type"] in REGULARS:
		_kin(String(c["type"]), float(M["kin_gain"]) * q * (0.5 + 0.5 * frac) * (1.2 if together else 1.0))
	if "warm" in Progress.recipe_tags(r):
		tip *= Conditions.warm_tip_k()            # D-066: drizzle
	takings += int(round(price))                 # (G-3 bug: this line had slipped into the comment above)
	tips += int(round(tip))
	Progress.coins += int(round(price)) + int(round(tip))
	Progress.served[r] = int(Progress.served.get(r, 0)) + 1
	served_now.append({"recipe": r, "q": q})
	var words := "Perfect!" if q > 0.85 else ("Tasty" if q > 0.6 else ("Edible..." if q > 0.35 else "Ugh"))
	_coin_pop(c, "+%d%s%s" % [int(round(price + tip)), "  " + words if c["type"] != "pim" else "  (buttons)", extra])
	_leave(c, false)


func _coin_pop(c: Dictionary, text: String) -> void:
	var l := UIKit.label(text, 22, UIKit.EDGE, false)
	l.position = (c["node"] as Node2D).position + Vector2(-60, -200)
	l.z_index = 70
	stall.world.add_child(l)
	var tw := create_tween()
	tw.tween_property(l, "position:y", l.position.y - 60.0, 1.2)
	tw.parallel().tween_property(l, "modulate:a", 0.0, 1.2)
	tw.tween_callback(l.queue_free)


func _leave(c: Dictionary, angry: bool) -> void:
	if int(c["seat"]) >= 0:
		seat_taken[int(c["seat"])] = null
	if c.has("seat2"):
		seat_taken[int(c["seat2"])] = null
	tickets.erase(c)
	c["state"] = "leave"
	c["from"] = (c["node"] as Node2D).position
	c["walk"] = 0.0
	(c["bubble"] as Node2D).visible = angry
	if angry:
		(c["label"] as Label).text = "Too slow..."
		(c["icon"] as TextureRect).texture = null
	_seat_queue()


func _walk_out(c: Dictionary, counts := true) -> void:
	if c == _choosing:
		_end_choosing()
	if not c["cooked"]:
		Progress.give_back(c["items"])
		c["items"] = []
	if counts:
		walkouts += 1
		_say_toast("A customer gave up waiting")
		if c["type"] in REGULARS:
			_kin(String(c["type"]), -float(M["kin_loss"]))
	_leave(c, counts)


func _seat_queue() -> void:
	for c in customers:
		if c["state"] == "queue":
			var s := _free_seat()
			if s < 0:
				return
			_sit(c, s)


# ------------------------------------------------------------------ the evening
func _process(delta: float) -> void:
	_t += delta
	var ev := clampf(svc_t / float(M["service_s"]), 0.0, 1.0)
	var mins := int(18 * 60 + ev * 240)
	_clock.text = "%02d:%02d%s" % [mins / 60, mins % 60, "  · last orders" if last_orders and not bell else ("  · closing" if bell else "")]
	_top.text = "Day %d · The market · coins %d (+%d tonight) · walk-outs %d · carrying %d/%d" % [
		Progress.day, Progress.coins, takings + tips, walkouts, hands.size(), carry_max()]
	_tick_carry(delta)
	_tick_life(delta)
	if phase != "service":
		return
	svc_t += delta
	if not contest.is_empty():
		_tick_contest(delta)
		return
	if not last_orders and svc_t >= float(M["service_s"]) - float(M["last_orders_s"]):
		last_orders = true
		to_come = 0
		for c in customers.duplicate():
			if c["state"] == "queue":
				_walk_out(c, false)        # the queue goes home: no reputation lost (D-078)
		_say_toast("Last orders!  (Brannoch rings the little bell)")
	if not bell and svc_t >= float(M["service_s"]):
		bell = true
		_say_toast("The closing bell: finish who's seated")
	_next -= delta
	if _next <= 0.0 and to_come > 0 and not last_orders:
		var queued := customers.filter(func(c): return c["state"] == "queue").size()
		if queued < int(M["queue"]):
			_spawn_customer()
			to_come -= 1
		_next = _gap * randf_range(0.7, 1.3)
	for c in customers.duplicate():
		_tick_customer(c, delta)
	for b in burners:
		_tick_burner(b, delta)
	for d in pass_dishes:
		d["t"] = float(d["t"]) + delta
	_tick_pot(delta)
	for s in staff_nodes:
		s.tick(delta)
	_pim_steals()
	calm_t = maxf(0.0, calm_t - delta)
	_draw_rail()
	if autoplay:
		_autoplay(delta)
		if Engine.time_scale < 2.0:
			Engine.time_scale = 4.0             # probes: the evening at 4x
	var seated := customers.any(func(c): return c["state"] in ["walk_in", "order", "wait", "eat", "queue"])
	if (bell or (to_come <= 0 and last_orders)) and not seated:
		_close()
	elif to_come <= 0 and not seated and customers.is_empty() and svc_t > float(M.get("quiet_start_s", 8.0)) + 5.0 \
			and _makeable().is_empty() and burners.all(func(b): return b["recipe"] == ""):
		_close()                                # nothing left to sell


func _tick_customer(c: Dictionary, delta: float) -> void:
	var n: Node2D = c["node"]
	var body: Node2D = c["body"]
	c["t"] = float(c["t"]) + delta
	match String(c["state"]):
		"walk_in", "leave", "queue":
			var to: Vector2
			if c["state"] == "walk_in":
				to = seats[int(c["seat"])] if not c.has("seat2") else (seats[int(c["seat"])] + seats[int(c["seat2"])]) * 0.5 + Vector2(0, 10)
			elif c["state"] == "leave":
				to = DOOR + Vector2(200, 60)
			else:
				var qi := customers.filter(func(x): return x["state"] == "queue").find(c)
				to = QUEUE[clampi(qi, 0, QUEUE.size() - 1)]
			var spd := {"pim": 210.0, "warden": 70.0, "toad": 120.0}.get(String(c["type"]), 150.0) as float
			var dv := to - n.position
			if dv.length() > 4.0:
				n.position += dv.normalized() * minf(dv.length(), spd * delta)
				body.position.y = -absf(sin(c["t"] * 9.0)) * 4.0          # a step bob (placeholder until the rigs)
				body.scale.x = -1.0 if dv.x < 0 else 1.0
			else:
				body.position.y = 0.0
				if c["state"] == "walk_in":
					c["state"] = "order"
					c["patience"] = c["max"]
					if c.has("sprite"):                 # still painted poses until the rigs exist (owner: no warped images)
						var pose := {"pim": "pim/sit.png", "toad": "toad/side.png", "warden": "warden/rest.png"}.get(String(c["type"]), "") as String
						if pose != "":
							(c["sprite"] as Sprite2D).texture = load(SPIRITS + pose)
					if c["type"] == "warden":
						n.position = (seats[int(c["seat"])] + seats[int(c["seat2"])]) * 0.5 + Vector2(0, 10)
					_update_bubble(c)
				elif c["state"] == "leave":
					customers.erase(c)
					n.queue_free()
					return
			if c["state"] == "queue":
				c["patience"] = float(c["patience"]) - delta * float(M["queue_patience_k"])
				if float(c["patience"]) <= 0.0:
					_walk_out(c)
		"order", "wait":
			var rate := (0.6 if c["state"] == "wait" else 1.0) / (float(M["calm_k"]) if calm_t > 0.0 else 1.0)
			c["patience"] = float(c["patience"]) - delta * rate
			if c["type"] != "warden" and _warden_seated():
				c["patience"] = maxf(float(c["patience"]), float(c["max"]) * 0.5)    # everyone minds their manners
			for s in staff_nodes:                     # the Warden as a server: nobody near it walks out
				if String(s.data["kind"]) == "warden" and (s as Node2D).position.distance_to(n.position) < float(Progress.E["staff"]["warden_calm_r"]):
					c["patience"] = maxf(float(c["patience"]), float(c["max"]) * float(Progress.E["staff"]["warden_calm_floor"]))
			if float(c["patience"]) <= 0.0:
				_walk_out(c)
		"eat":
			c["eat"] = float(c["eat"]) - delta
			if float(c["eat"]) <= 0.0:
				_pay(c)
	if c["state"] in ["order", "wait"]:
		var k := clampf(float(c["patience"]) / float(c["max"]), 0.0, 1.0)
		var bar: Polygon2D = c["bar"]
		bar.scale.x = k
		bar.color = UIKit.GOOD if k > 0.5 else (UIKit.EDGE if k > 0.25 else UIKit.BAD)


# ------------------------------------------------------------------ G-4 rev 4: liveliness at the stall
func _tick_life(delta: float) -> void:
	if _smoke == null:
		return
	_smoke.emitting = burners.any(func(b): return b["recipe"] != "" and b.get("tech", "") == "grill")
	_steam.emitting = burners.any(func(b): return b["recipe"] != "" and b.get("tech", "") == "steam")
	_pot_steam.emitting = not pot.is_empty()
	for i in _lanterns.size():                  # lanterns breathe, each on its own beat
		(_lanterns[i] as Polygon2D).modulate.a = 0.82 + 0.18 * sin(_t * (1.7 + 0.23 * i) + i * 2.1)
	_flyby_t -= delta
	if _flyby_t <= 0.0:
		_flyby_t = randf_range(18.0, 40.0)
		_flyby()


func _flyby() -> void:
	"""Now and then a pale moth crosses the backdrop above the other stalls."""
	var m := Node2D.new()
	m.z_index = -5
	stall.add_child(m)
	var body := GreyboxClearing.emitter(m, Vector2.ZERO, {"amount": 6, "life": 0.5, "radius": 2.0, "speed": [0.0, 4.0],
		"size": [0.18, 0.28], "color": Color(0.85, 0.9, 1.0, 0.9), "additive": true, "z": -5})
	body.local_coords = false
	var y0 := randf_range(-470.0, -360.0)
	var left := randf() < 0.5
	m.position = Vector2(-1100.0 if left else 900.0, y0)
	var tw := create_tween()
	tw.tween_method(func(k: float):
		m.position = Vector2(lerpf(-1100.0, 900.0, k if left else 1.0 - k), y0 + 26.0 * sin(k * 19.0)), 0.0, 1.0, randf_range(7.0, 11.0))
	tw.tween_callback(m.queue_free)


# ------------------------------------------------------------------ what you carry, the pass, the ticket rail
func _tick_carry(delta: float) -> void:
	if stall == null or stall.player == null:
		return
	var target := stall.player.global_position + Vector2(0, -165)
	if _carry_spring.pos == Vector2.ZERO:
		_carry_spring.snap(target)
	_carry.global_position = _carry_spring.step(target, delta)
	_carry.rotation = clampf(-_carry_spring.vel.x * 0.0012, -0.25, 0.25)    # it tips as you start and stop


func _dish_icon(r: String, size := 56.0) -> TextureRect:
	var t := TextureRect.new()
	t.texture = dish_tex(r)
	t.size = Vector2(size, size)
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	return t


func _draw_carry() -> void:
	for ch in _carry.get_children():
		ch.queue_free()
	for i in hands.size():
		var ic := _dish_icon(String(hands[i]["recipe"]))
		ic.position = Vector2(-28 + (i - (hands.size() - 1) * 0.5) * 50.0, -28 - i * 6.0)
		_carry.add_child(ic)


func _draw_pass() -> void:
	var n: Node2D = stall.world.get_node("PassArt")
	for ch in n.get_children():
		if ch is TextureRect:
			ch.queue_free()
	for i in pass_dishes.size():
		var ic := _dish_icon(String(pass_dishes[i]["recipe"]), 46.0)
		ic.position = Vector2(-80 + (i % 3) * 52.0, -110 - (i / 3) * 30.0)
		n.add_child(ic)


func _draw_rail() -> void:
	for ch in _rail.get_children():
		ch.queue_free()
	for b in burners:
		var box := UIKit.label("", 17, UIKit.TEXT, false)
		if b["recipe"] == "":
			box.text = "[ burner free ]"
			box.modulate = Color(1, 1, 1, 0.5)
		else:
			var st := "cooking"
			if _in_window(b):
				st = "FLIP!" if b["tech"] == "grill" and not b["flipped"] else "TAKE OFF!"
				box.add_theme_color_override("font_color", UIKit.EDGE)
			elif float(b["t"]) > _total(b) * 1.15:
				st = "BURNING"
				box.add_theme_color_override("font_color", UIKit.BAD)
			box.text = "[ %s: %s ]" % [Progress.recipe(b["recipe"])["name"], st]
		_rail.add_child(box)
	for c in tickets:
		var row := HBoxContainer.new()
		row.add_child(_dish_icon(String(c["recipe"]), 36.0))
		row.add_child(UIKit.label("seat %d%s" % [int(c["seat"]) + 1, " ✓" if c["cooked"] or _covered(c) else ""], 17, UIKit.DIM, false))
		_rail.add_child(row)


func _say_toast(t: String) -> void:
	_toast.text = t
	_toast.modulate.a = 1.0
	var tw := create_tween()
	tw.tween_interval(1.4)
	tw.tween_property(_toast, "modulate:a", 0.0, 0.5)


# ------------------------------------------------------------------ the bot (probes and captures): it walks, like you
func _station_pos(id: String) -> Vector2:
	if id.begins_with("seat_"):
		return seats[int(id.trim_prefix("seat_"))] + Vector2(0, 46)
	return {"stove": STOVE, "pass": PASS, "board": BOARD, "pot": POT}[id]


func _bot_goal() -> String:
	for b in burners:                                     # a window is about to open: be at the stove
		if b["recipe"] != "":
			var w := _windows(b)
			for win in w:
				if win[2] == "flip" and b["flipped"]:
					continue
				if float(b["t"]) >= float(win[0]) - 1.2 and float(b["t"]) <= float(win[1]):
					return "stove"
	if not pot.is_empty() and not pot["ready"] and float(pot["since"]) > 2.5:
		return "pot"                                      # keep the pot stirred
	var pot_wait: Array = tickets.filter(func(c): return is_pot(String(c["recipe"])))
	if not pot_wait.is_empty() and hands.size() < carry_max() and not hands.any(func(d): return is_pot(String(d["recipe"]))):
		if not pot.is_empty() and pot["ready"]:
			return "pot"                                  # ladle a bowl
		if pot.is_empty() and menu.any(func(r): return is_pot(r) and Progress.servings(r) > 0):
			return "pot"                                  # start a pot
	for d in hands:                                       # serve what you carry
		for c in tickets:
			if String(c["recipe"]) == String(d["recipe"]):
				return "seat_%d" % int(c["seat"])
	for c in customers:                                   # take orders (swap the menu first if nothing fits)
		if c["state"] == "order" and not c.has("order_claim"):
			if not c["craving"].is_empty() and _best_fit(c) == "":
				var known: Array = Progress.recipes_known.filter(func(r): return Progress.servings(r) > 0 and fits(c["craving"], r))
				if not known.is_empty() and menu.any(func(r): return not _locked(r)):
					return "board"
				if c["type"] != "judge":
					continue
			return "seat_%d" % int(c["seat"])
	if hands.size() < carry_max():                        # pick up from the pass what someone's waiting for
		for d in pass_dishes:
			if not d.has("claim") and tickets.any(func(c): return String(c["recipe"]) == String(d["recipe"]) and not c.has("deliver_claim")):
				return "pass"
	for c in tickets:                                     # cook the next ticket (unless a hired cook has it)
		if not c["cooked"] and not _covered(c) and burners.any(func(b): return b["recipe"] == "") \
				and not staff_nodes.any(func(s): return s.role == "cook"):
			return "stove"
	return "stove"


func _best_fit(c: Dictionary) -> String:
	for r in _makeable():
		if fits(c["craving"], r):
			return r
	return ""


func _autoplay(delta: float) -> void:
	_bot_cd -= delta
	var goal := _bot_goal()
	var p := stall.player
	if _bot_last != Vector2.INF:
		bot_walk += p.global_position.distance_to(_bot_last)
	_bot_last = p.global_position
	var to := _station_pos(goal)
	var dv := to - p.global_position
	if dv.length() > 60.0:
		p.autopilot_input = Vector2(dv.x, dv.y * 2.0).normalized()
		return
	p.autopilot_input = Vector2.ZERO
	if _bot_cd > 0.0:
		return
	_bot_cd = 0.3
	bot_actions += 1
	if goal == "pot":
		if not pot.is_empty() and not pot["ready"]:
			var ph := fmod(float(pot["t"]), float(M["pot_pulse_s"])) / float(M["pot_pulse_s"])
			if ph < 0.12 or ph > 0.92:
				_bot_cd = 0.0
				_act_pot()
			else:
				_bot_cd = 0.0
			return
		_act_pot()
		return
	if goal == "board":
		for c in customers:
			if c["state"] == "order" and not c["craving"].is_empty() and _best_fit(c) == "":
				var want: Array = Progress.recipes_known.filter(func(r): return Progress.servings(r) > 0 and fits(c["craving"], r) and not r in menu)
				var out: Array = menu.filter(func(r): return not _locked(r))
				if not want.is_empty() and not out.is_empty():
					swap_dish(String(out[0]), String(want[0]))
				return
		return
	if goal.begins_with("seat_"):
		var c = seat_taken[int(goal.trim_prefix("seat_"))]
		if c != null and c["state"] == "order" and not c["craving"].is_empty():
			c["choosing"] = true
			c["choice"] = _best_fit(c)
			if c["choice"] == "" and c["type"] == "judge" and not _makeable().is_empty():
				c["choice"] = _makeable()[0]          # a judge gets something rather than nothing
		if c != null:
			_act_seat(c)
		return
	if goal == "stove":
		for i in burners.size():
			var b: Dictionary = burners[i]
			if b["recipe"] == "":
				continue
			var w := _windows(b)
			var t := float(b["t"])
			if b["tech"] == "grill" and not b["flipped"] and t > (float(w[0][0]) + float(w[0][1])) * 0.5:
				play_burner(i)
				return
			var dn: Array = w[w.size() - 1]
			if t > (float(dn[0]) + float(dn[1])) * 0.5 and (b["tech"] != "grill" or b["flipped"]):
				play_burner(i)
				return
		if not _in_window_any(1.2):
			for c in tickets:
				if not c["cooked"] and not _covered(c):
					_act_stove()
					return
		return
	act(goal)


func _in_window_any(slack: float) -> bool:
	return burners.any(func(b): return _in_window(b, slack))


# ------------------------------------------------------------------ 4. close
func _close() -> void:
	if phase == "closed":
		return
	phase = "closed"
	Engine.time_scale = 1.0
	stall.player.input_enabled = false
	stall.player.autopilot_input = null
	for c in customers.duplicate():
		if c["state"] in ["order", "wait", "queue", "walk_in"]:
			if not c["cooked"]:
				Progress.give_back(c["items"])
				c["items"] = []
	for d in staff_carried():                  # a helper's tray goes back on the pass, unclaimed
		pass_dishes.append(d)
	for s in staff_nodes:
		s.dish = null
	if contest.is_empty():                     # D-076: wages only on nights the staff work (not cook-off night)
		wages_paid = Staff.wages_tonight()
		Progress.coins -= wages_paid
		Staff.end_evening()
	for d in hands + pass_dishes:              # unsold dishes: Brannoch buys them cheap at close
		Progress.coins += int(round(Progress.dish_price(String(d["recipe"])) * 0.3))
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
	v.add_child(UIKit.label("The stall closes" if contest.is_empty() else "The cook-off", 30, UIKit.EDGE))
	if not contest.is_empty() and not contest.get("resolved", false):
		v.add_child(UIKit.label("You left before the bell. The cook-off is still on for your next evening.", 22, UIKit.DIM))
	elif not contest.is_empty():
		var r: Dictionary = contest["result"]
		var parts: Array = []
		for row in r.get("rows", []):
			parts.append("%s %s" % [{"villager": "Judge", "brannoch": "Brannoch"}.get(String(row["judge"]), String(REG_NAMES.get(row["judge"], "?")).capitalize()),
				("%.1f%s" % [float(row["score"]), "" if row["fit"] else " (not what they craved)"]) if row["served"] else "no plate"])
		v.add_child(UIKit.label("You %.1f · Vessa %.1f   (%s)" % [float(r.get("mine", 0.0)), float(r.get("hers", 0.0)), " · ".join(parts)], 22))
		var won := bool(r.get("won", false))
		v.add_child(UIKit.label(("You win! +%d coins, reputation up, Vessa's trust +1" % int(r.get("coins", 0))) if won
			else "Vessa wins this week. Nothing lost but pride.", 22, UIKit.GOOD if won else UIKit.EDGE))
		var lines: Array = r.get("lines", [])
		if not lines.is_empty():
			var l := UIKit.label("Vessa: \"%s\"" % String(lines[0]["text"]), 20, UIKit.DIM)
			l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			l.custom_minimum_size = Vector2(740, 0)
			v.add_child(l)
	v.add_child(UIKit.label("Served %d · walk-outs %d · cravings %d/%d · menu swaps %d\nTakings %d + tips %d = %d coins\nReputation %d%% → %d%%" % [
		served_now.size(), walkouts, cravings_served, cravings_seen, swaps, takings, tips, takings + tips,
		int(before * 100.0), int(Progress.reputation * 100.0)], 22))
	if not staff_nodes.is_empty():
		var sp: Array = staff_nodes.map(func(s): return "%s (%s): %s" % [s.data["name"], s.role,
			("%d orders, %d served" % [s.orders_taken, s.served]) if s.role == "server" else ("%d cooked" % s.cooked)])
		v.add_child(UIKit.label("Staff: %s · wages −%d" % ["; ".join(sp), wages_paid], 20, UIKit.DIM))
	if not spirits_tonight.is_empty():
		var parts: Array = []
		for who in spirits_tonight:
			parts.append("%s %s" % [String(REG_NAMES[who]).capitalize(), "♥".repeat(int(floor(Progress.hearts(who)))) + "♡".repeat(5 - int(floor(Progress.hearts(who))))])
		v.add_child(UIKit.label("Tonight's spirits: " + "   ".join(parts), 20, UIKit.EDGE))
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
	var trig := "market_none"
	var ctx := {}
	if not served_now.is_empty():
		var best: Dictionary = served_now[0]
		var worst: Dictionary = served_now[0]
		for d in served_now:
			if float(d["q"]) > float(best["q"]):
				best = d
			if float(d["q"]) < float(worst["q"]):
				worst = d
		ctx = {"best": String(Progress.recipe(best["recipe"])["name"]).to_lower(),
			"worst": String(Progress.recipe(worst["recipe"])["name"]).to_lower(), "n": walkouts}
		trig = "market_bad" if float(worst["q"]) < 0.4 else ("market_good" if float(best["q"]) > 0.85 else "market_mixed")
		if walkouts >= 2:
			var w := Dialogue.pick("market_walkouts", ctx)
			if not w.is_empty():
				return String(w[0]["text"])
	var got := Dialogue.pick(trig, ctx)
	return String(got[0]["text"]) if not got.is_empty() else "..."


func _unhandled_input(event: InputEvent) -> void:
	if _menu_panel != null and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		if phase == "menu":
			finished.emit()
		else:
			_close_swap()
		return
	if phase != "service" or _menu_panel != null:
		return
	if _choosing != null:                       # picking a dish for a craving: the forager stands still
		get_viewport().set_input_as_handled()
		if _choosing["state"] != "order":
			_end_choosing()
		elif event.is_action_pressed("ui_cancel"):
			_choosing["choosing"] = false
			_update_bubble(_choosing)
			_end_choosing()
		elif event.is_action_pressed("move_up") or event.is_action_pressed("ui_up"):
			cycle_choice(-1)
		elif event.is_action_pressed("move_down") or event.is_action_pressed("ui_down"):
			cycle_choice(1)
		elif event.is_action_pressed("interact"):
			_act_seat(_choosing)
		return
	if event.is_action_pressed("ui_cancel"):
		_close()
	elif event is InputEventKey and event.pressed and not event.echo:
		var k := (event as InputEventKey).physical_keycode
		if k in [KEY_1, KEY_2, KEY_3]:
			play_burner(k - KEY_1)
		elif k == KEY_SPACE:
			for i in burners.size():
				if _in_window(burners[i], 0.3):
					play_burner(i)
					return
