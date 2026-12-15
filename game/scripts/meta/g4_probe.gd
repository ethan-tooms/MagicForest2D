extends Node
## G-4 probe (headless): Kinship (unlocks, one-time rewards, the cap, older saves) and staff (the board's gate,
## candidates, hiring limit, a staff-only service with an ingredient ledger, a mixed service with the bot, wages,
## growth), then save/reload and day rollover. An isolated save file; the owner's save is never written.
##   godot --headless --path game -- --run --g4-probe --run-seed=7
##   godot --headless --path game -- --run --g4-compare     (the same stocked evening: solo, + server, + cook)
var main: Node
var compare := false
var results: Array[String] = []
const SAVE := "user://probe_g4_save.json"


func _ok(name: String, cond: bool, detail := "") -> void:
	results.append("%s %s %s" % ["PASS" if cond else "FAIL", name, detail])


func _wait(s: float) -> void:
	var t := Time.get_ticks_msec()
	while Time.get_ticks_msec() - t < int(s * 1000.0):
		await get_tree().process_frame


func _drain_say() -> void:
	while main._say_box != null:
		main._next_say()
		await get_tree().process_frame


func _ready() -> void:
	Progress.SAVE_PATH = SAVE
	Progress.save_enabled = false
	await _wait(1.0)
	await _drain_say()
	if compare:
		await _compare()
	else:
		await _probe()
	DirAccess.remove_absolute(ProjectSettings.globalize_path(SAVE))
	var fails := 0
	for r in results:
		print("G4 ", r)
		if r.begins_with("FAIL"):
			fails += 1
	print("G4 %d/%d passed" % [results.size() - fails, results.size()])
	get_tree().quit(1 if fails > 0 else 0)


func _stock(n: int) -> void:
	for i in n:
		Progress.pantry.append({"id": "glowcap", "area": "hollow", "q": 0.9, "age": 0})
		Progress.pantry.append({"id": "fen_pearl_rice", "area": "fen", "q": 0.9, "age": 0})
		Progress.pantry.append({"id": "thornberry", "area": "thorn", "q": 0.9, "age": 0})


func _world(day: int) -> void:
	Progress.reset()
	Progress.day = day
	Progress.coins = 500
	Progress.reputation = 0.5
	Progress.set_flag("met_ivette")
	for r in ["glowcap_dumplings", "glowcap_skewer", "rice_porridge", "jam_bowl"]:
		if not r in Progress.recipes_known:
			Progress.recipes_known.append(r)
	for g in ["glowcap", "fen_pearl_rice", "thornberry"]:
		Progress.seen.append(g)


func _counts() -> Dictionary:
	return Progress.pantry_counts()


func _service(menu: Array, bot: bool, limit_s := 200.0) -> Market:
	"""Opens the stall with this menu and runs the evening at 4x until it closes."""
	Progress.stall_opened_today = false
	main.use_station("stall")
	await _wait(0.8)
	var m: Market = main.market
	m.menu = menu
	m._open()
	m.autoplay = bot
	Engine.time_scale = 4.0
	var t0 := Time.get_ticks_msec()
	while m.phase != "closed" and Time.get_ticks_msec() - t0 < int(limit_s * 1000.0):
		await _wait(0.25)
	Engine.time_scale = 1.0
	return m


func _back_home(m: Market) -> void:
	if m.phase == "closed":
		m.finished.emit()
	await _wait(1.6)
	await _drain_say()


func _ledger_ok(m: Market, before: Dictionary, after: Dictionary) -> Array:
	"""Every ingredient that left the pantry went into exactly one dish or pot: none spent twice, none lost."""
	var used := {}
	for k in m.made:
		var r := String(k).trim_prefix("pot:")
		if is_pot(r) != String(k).begins_with("pot:"):
			continue
		for ing in Progress.recipe(r)["needs"]:
			used[ing] = int(used.get(ing, 0)) + int(m.made[k]) * int(Progress.recipe(r)["needs"][ing])
	var bad: Array = []
	for ing in before:
		var gone := int(before[ing]) - int(after.get(ing, 0))
		if gone != int(used.get(ing, 0)):
			bad.append("%s gone %d made-from %d" % [ing, gone, int(used.get(ing, 0))])
	return bad


func is_pot(r: String) -> bool:
	return String(Progress.recipe(r)["tech"]) == "pot"


# ------------------------------------------------------------------ the probe
func _probe() -> void:
	seed(7)
	# 1. Kinship: unlocks fire once, never repeat, stop at five, rewards are one-time
	_world(5)
	var h1 := Progress.add_kinship("pim", 1.0)
	_ok("kin_first_heart", h1 == 1 and Progress.kin_reached("pim", 1) and not Progress.pending_say.is_empty(),
		"h=%d lines=%d" % [h1, Progress.pending_say.size()])
	var al := AlmanacPanel.new()
	_ok("kin_regulars_tab", "Regulars" in al._tabs())
	al.free()
	Progress.pending_say.clear()
	Progress.add_kinship("pim", -0.6)                 # a walk-out takes some back...
	var again := Progress.add_kinship("pim", 0.6)     # ...and regaining it repeats nothing
	_ok("kin_no_repeat", again == -1 and Progress.pending_say.is_empty(), "h=%d" % again)
	var tallow0 := int(Progress.materials.get("tallow", 0))
	Progress.add_kinship("toad", 12.0)
	var tallow1 := int(Progress.materials.get("tallow", 0))
	Progress.add_kinship("toad", -2.5)
	Progress.add_kinship("toad", 5.0)
	_ok("kin_cap_and_gift_once", Progress.hearts("toad") == 5.0 and tallow1 == tallow0 + 3
		and int(Progress.materials.get("tallow", 0)) == tallow1 and Progress.kin_reached("toad", 4),
		"hearts=%.1f tallow %d→%d" % [Progress.hearts("toad"), tallow0, int(Progress.materials.get("tallow", 0))])
	var scene := Progress.pending_say.any(func(l): return String(l["text"]).contains("candles"))
	_ok("kin_scene_queued", scene, "lines=%d" % Progress.pending_say.size())
	Progress.pending_say.clear()
	# 2. an older save (G-3, no kinship/staff fields) loads cleanly
	var f := FileAccess.open(SAVE, FileAccess.WRITE)
	f.store_string(JSON.stringify({"v": 1, "day": 9, "coins": 77, "gear": {"oil": 1}, "flags": {"met_ivette": true}}))
	f.close()
	var loaded := Progress.load_game()
	_ok("old_save_loads", loaded and Progress.day == 9 and Progress.kinship.is_empty() and Progress.staff.is_empty()
		and not Staff.board_open())
	# 3. the Help Wanted board's gate: Act 2 AND (six seats OR the pot)
	_world(8)
	Progress.flags.erase("met_ivette")
	Progress.gear["awning"] = 1
	var g_no_act := Staff.board_open()
	Progress.set_flag("met_ivette")
	Progress.gear["awning"] = 0
	var g_no_gear := Staff.board_open()
	Progress.gear["awning"] = 1
	var g_seats := Staff.board_open()
	Progress.gear["awning"] = 0
	Progress.gear["pot"] = 1
	var g_pot := Staff.board_open()
	_ok("board_gate", not g_no_act and not g_no_gear and g_seats and g_pot and HubLayout.stations().any(func(s): return s["id"] == "help"),
		"act2-only=%s seats6=%s pot=%s" % [g_no_gear, g_seats, g_pot])
	# 4. candidates: 3 folk a week, the same on reopening; a 3-heart spirit joins as a server only
	var c1 := Staff.candidates()
	var c2 := Staff.candidates()
	Progress.add_kinship("pim", 3.0)
	var c3 := Staff.candidates()
	var pim_c: Array = c3.filter(func(c): return c["kind"] == "pim")
	_ok("candidates", c1.size() == 3 and JSON.stringify(c1) == JSON.stringify(c2) and pim_c.size() == 1
		and pim_c[0]["role"] == "server" and c1.all(func(c): return int(c["wage"]) >= 8 and int(c["wage"]) <= 20),
		"folk=%d wages=%s" % [c1.size(), str(c1.map(func(c): return c["wage"]))])
	# 5. hiring limit and firing
	var a := Staff.hire(c3[0])
	var b := Staff.hire(c3[1])
	var c := Staff.hire(c3[2])
	Staff.fire(String(c3[1]["id"]))
	var relisted := Staff.candidates().any(func(x): return x["id"] == c3[1]["id"])
	_ok("hire_limit_fire", a and b and not c and Progress.staff.size() == 1 and not relisted)
	var hired_pim := Progress.staff.any(func(h): return h["kind"] == "pim")
	var mk := Market.new()
	var elig := mk._eligible_spirits()
	mk.free()
	_ok("hired_spirit_not_customer", not hired_pim or not "pim" in elig, "elig=%s" % str(elig))
	# 6. a staff-only evening: the player stands still; a server takes orders and serves, a cook cooks
	_world(10)
	Progress.gear["awning"] = 1
	Progress.gear["burners"] = 1
	var folk := Staff.candidates().filter(func(x): return x["kind"] == "folk")
	var srv: Dictionary = folk[0].duplicate()
	srv["role"] = "server"
	srv["skill"] = 0.6
	srv["speed"] = 0.6
	srv["id"] = "probe_server"
	var ck: Dictionary = folk[1].duplicate()
	ck["role"] = "cook"
	ck["skill"] = 0.7
	ck["id"] = "probe_cook"
	Staff.hire(srv)
	Staff.hire(ck)
	srv = Progress.staff[0]
	ck = Progress.staff[1]
	var skill0 := float(ck["skill"])
	_stock(10)
	var before := _counts()
	var coins0 := Progress.coins
	var m := await _service(["glowcap_dumplings", "glowcap_skewer", "rice_porridge"], false)
	var after := _counts()
	var sn = m.staff_nodes.filter(func(s): return s.role == "server")[0]
	var cn = m.staff_nodes.filter(func(s): return s.role == "cook")[0]
	_ok("staff_server_works", sn.orders_taken >= 3 and sn.served >= 3, "orders=%d served=%d" % [sn.orders_taken, sn.served])
	_ok("staff_cook_works", cn.cooked >= 3 and m.made.size() > 0, "cooked=%d made=%s" % [cn.cooked, str(m.made)])
	var bad := _ledger_ok(m, before, after)
	_ok("no_double_spend", bad.is_empty(), "; ".join(bad))
	var paid_once: bool = m.served_now.size() == sn.served
	_ok("closes_and_pays_once", m.phase == "closed" and paid_once,
		"phase=%s served_now=%d server=%d walkouts=%d" % [m.phase, m.served_now.size(), sn.served, m.walkouts])
	var unsold := 0
	for d in m.pass_dishes + m.hands:
		unsold += int(round(Progress.dish_price(String(d["recipe"])) * 0.3))
	var wages := int(srv["wage"]) + int(ck["wage"])
	_ok("wages_paid", m.wages_paid == wages and Progress.coins == coins0 + m.takings + m.tips + unsold - wages,
		"wages=%d coins %d→%d takings=%d tips=%d unsold=%d" % [m.wages_paid, coins0, Progress.coins, m.takings, m.tips, unsold])
	_ok("staff_grow", int(ck["nights"]) == 1 and float(ck["skill"]) > skill0, "skill %.2f→%.2f" % [skill0, float(ck["skill"])])
	await _back_home(m)
	# 7. player (bot) and a server together: nobody paid twice, nobody served twice, the evening closes
	Progress.staff = [srv]
	Progress.stall_opened_today = false
	_stock(10)
	before = _counts()
	m = await _service(["glowcap_dumplings", "glowcap_skewer", "rice_porridge"], true)
	after = _counts()
	var paid := m.customers.filter(func(x): return x.get("paid", false)).size()
	bad = _ledger_ok(m, before, after)
	_ok("bot_and_server", m.phase == "closed" and bad.is_empty() and m.served_now.size() >= 3,
		"served=%d server=%d walkouts=%d %s" % [m.served_now.size(), m.staff_nodes[0].served, m.walkouts, "; ".join(bad)])
	await _back_home(m)
	# 8. save/reload keeps kinship and staff; a day rolls over with staff kept and a new week's board
	Progress.add_kinship("warden", 2.4)
	Progress.save_enabled = true
	Progress.save_game()
	var kin := Progress.kinship.duplicate()
	var st := JSON.stringify(Progress.staff)
	Progress.reset()
	Progress.load_game()
	Progress.save_enabled = false
	_ok("save_reload", JSON.stringify(Progress.kinship) == JSON.stringify(kin) and JSON.stringify(Progress.staff) == st and Progress.kin_reached("warden", 2),
		"kin %s vs %s | staff %s vs %s" % [str(Progress.kinship), str(kin), JSON.stringify(Progress.staff), st])
	var day0 := Progress.day
	var wk0 := Staff.week()
	var board0 := JSON.stringify(Staff.candidates())
	Progress.end_night([], {})
	var same_day_board := JSON.stringify(Staff.candidates()) == board0 or Staff.week() != wk0
	Progress.day += 7
	_ok("day_rollover", Progress.day == day0 + 8 and not Progress.stall_opened_today and Progress.staff.size() == 1
		and same_day_board and JSON.stringify(Staff.candidates()) != board0)


# ------------------------------------------------------------------ the comparison (report, not pass/fail)
func _compare() -> void:
	var rows: Array = []
	for setup in ["solo", "server", "cook", "both"]:
		_world(12)
		Progress.gear["awning"] = 1
		Progress.gear["burners"] = 1
		Progress.reputation = 0.7
		var folk := Staff.candidates()
		var base := {"kind": "folk", "trait": "steady", "speed": 0.5, "skill": 0.5, "charm": 0.5, "nights": 0}
		if setup in ["server", "both"]:
			var s := base.duplicate()
			s.merge({"id": "cmp_s", "name": "Server", "role": "server"})
			s["wage"] = Staff.wage_for(s)
			Progress.staff.append(s)
		if setup in ["cook", "both"]:
			var k := base.duplicate()
			k.merge({"id": "cmp_c", "name": "Cook", "role": "cook"})
			k["wage"] = Staff.wage_for(k)
			Progress.staff.append(k)
		_stock(12)
		seed(42)
		var coins0 := Progress.coins
		var m := await _service(["glowcap_dumplings", "glowcap_skewer", "rice_porridge", "jam_bowl"], true, 260.0)
		rows.append("%s: served %d, walk-outs %d, cravings %d/%d, takings+tips %d, wages %d, net %d, player actions %d, player walked %d px" % [
			setup, m.served_now.size(), m.walkouts, m.cravings_served, m.cravings_seen, m.takings + m.tips, m.wages_paid,
			Progress.coins - coins0, m.bot_actions, int(m.bot_walk)])
		await _back_home(m)
	for r in rows:
		results.append("INFO " + r)
