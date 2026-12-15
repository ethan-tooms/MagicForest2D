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
	var args := OS.get_cmdline_user_args()
	if compare:
		await _compare()
	elif "--g4-vessa" in args:
		await _vessa()
	elif "--g4-idle" in args:
		await _idle_study()
	elif "--g4-pim" in args:
		await _pim_trace()
	elif "--g4-p3" in args:
		await _p3()
	else:
		await _probe()
	DirAccess.remove_absolute(ProjectSettings.globalize_path(SAVE))
	var fails := 0
	for r in results:
		print("G4 ", r)
		if r.begins_with("FAIL"):
			fails += 1
	var checks := results.filter(func(r): return not r.begins_with("INFO")).size()
	print("G4 %d/%d passed" % [checks - fails, checks])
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


# ------------------------------------------------------------------ Vessa (queue items 1-10)
func _vessa_world(day_ivette: int, day: int) -> void:
	Progress.reset()
	Progress.world_seed = 4242
	Progress.day = day_ivette
	Progress.set_flag("met_ivette")
	Progress.day = day
	Progress.coins = 300
	Progress.reputation = 0.45
	Progress.gear["burners"] = 1
	Progress.gear["tray"] = 1
	for g in ["glowcap", "fen_pearl_rice", "thornberry"]:
		Progress.seen.append(g)
	Progress.teach_possible()
	_stock(10)


func _contest_night(menu: Array, bot := true, limit_s := 60.0) -> Market:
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
		await _wait(0.2)
	Engine.time_scale = 1.0
	return m


func _vessa() -> void:
	seed(11)
	var menu := ["glowcap_dumplings", "glowcap_skewer", "rice_porridge", "jam_bowl"]
	# 1. fixtures: each builds to its own file; the player's save path is never written
	var owner_save := ProjectSettings.globalize_path("user://save.json")
	var owner_t := FileAccess.get_modified_time(owner_save) if FileAccess.file_exists(owner_save) else 0
	var built := 0
	Progress.save_enabled = true
	for n in Fixtures.NAMES:
		Progress.SAVE_PATH = Fixtures.path_for(n)
		if Fixtures.build(n) and FileAccess.file_exists(Fixtures.path_for(n)):
			built += 1
		DirAccess.remove_absolute(ProjectSettings.globalize_path(Fixtures.path_for(n)))
	Progress.save_enabled = false
	Progress.SAVE_PATH = SAVE
	var owner_t2 := FileAccess.get_modified_time(owner_save) if FileAccess.file_exists(owner_save) else 0
	_ok("v_fixtures", built == Fixtures.NAMES.size() and owner_t == owner_t2, "built %d/%d, owner save untouched=%s" % [built, Fixtures.NAMES.size(), owner_t == owner_t2])
	# 2. the gate: Act 2 and the week after Ivette
	Progress.reset()
	Progress.day = 40
	var no_ivette := not Vessa.eligible()
	_vessa_world(10, 16)
	var day16 := Vessa.eligible()
	Progress.day = 17
	var day17 := Vessa.eligible()
	_vessa_world(20, 26)
	var late := not Vessa.eligible()
	Progress.day = 27
	late = late and Vessa.eligible() and int(Vessa.st()["anchor"]) == 20
	_ok("v_gate", no_ivette and not day16 and day17 and late, "anchor = Ivette's day; eligible 7 days later")
	var f := FileAccess.open(SAVE, FileAccess.WRITE)
	f.store_string(JSON.stringify({"v": 1, "day": 30, "flags": {"met_ivette": true}}))
	f.close()
	Progress.load_game()
	_ok("v_old_act2_save", Vessa.eligible() and not Vessa.arrived(), "anchor %d" % Vessa.anchor())
	# arrival: the lane introduction plays once, at the market, then an ordinary evening
	_vessa_world(10, 17)
	Progress.stall_opened_today = false
	main.use_station("stall")
	await _wait(0.8)
	var m: Market = main.market
	var intro: bool = is_instance_valid(m._say_panel) and Vessa.arrived() and m.contest.is_empty()
	while is_instance_valid(m._say_panel):
		for b in m._say_panel.find_children("*", "Button", true, false):
			(b as Button).pressed.emit()
			break
		await _wait(0.1)
	_ok("v_arrival_once", intro and m.phase == "menu" and Progress.flag("vessa_arrived"))
	m.finished.emit()
	await _wait(1.6)
	await _drain_say()
	Progress.save_enabled = true
	Progress.save_game()
	var st := JSON.stringify(Vessa.st())
	Progress.reset()
	Progress.load_game()
	Progress.save_enabled = false
	Progress.day = 18
	Progress.stall_opened_today = false
	main.use_station("stall")
	await _wait(0.8)
	m = main.market
	_ok("v_reload_no_reintro", JSON.stringify(Vessa.st()) == st and not is_instance_valid(m._say_panel) and m.contest.is_empty())
	m.finished.emit()
	await _wait(1.6)
	# 3. her share: 0-25% by relative reputation; diverted walk-ins counted apart; scripted visits kept
	Vessa.st()["rep"] = 0.45
	var eq := Vessa.share(0.45)
	Vessa.st()["rep"] = 0.9
	var hi := Vessa.share(0.0)
	Vessa.st()["rep"] = 0.0
	var lo := Vessa.share(1.0)
	for case in [[0.45, 0.45], [0.9, 0.0], [0.0, 1.0]]:
		Vessa.st()["rep"] = case[0]
		Progress.reputation = case[1]
		var mk := Market.new()
		mk.traffic_rng.seed = 99
		var n := 0
		for i in 2000:
			if mk.divert_check():
				n += 1
		mk.free()
		var want := Vessa.share(case[1])
		_ok("v_share_seeded_%.2f" % want, absf(n / 2000.0 - want) < 0.025, "%d/2000 diverted (want %.3f)" % [n, want])
	Vessa.st()["rep"] = 0.45
	_ok("v_share_bounds", is_equal_approx(eq, 0.125) and is_equal_approx(hi, 0.25) and lo == 0.0, "equal %.3f high %.3f low %.3f" % [eq, hi, lo])
	for case in [[0.9, 0.0], [0.0, 1.0]]:
		_vessa_world(10, 21)                       # day 21: an Ivette day (a scripted visit)
		Vessa.arrive()
		Progress.day = 21
		Vessa.st()["arrived_day"] = 21
		Vessa.st()["next_contest"] = 28
		Vessa.st()["rep"] = case[0]
		Progress.reputation = case[1]
		_stock(6)
		m = await _service(menu, true)
		results.append("INFO share %.2f: diverted %d, walk-outs %d, served %d, Ivette visited %s" % [Vessa.share(Progress.reputation), m.diverted, m.walkouts, m.served_now.size(), m.ivette_done])
		if case[0] > 0.5:
			_ok("v_share_high_keeps_visits", m.ivette_done, "diverted=%d walkouts=%d ivette=%s" % [m.diverted, m.walkouts, m.ivette_done])
		else:
			_ok("v_share_zero", m.diverted == 0 and m.ivette_done, "diverted=%d" % m.diverted)
		await _back_home(m)
	# 4. her reputation: once a week, lazily, the same however often it's loaded
	_vessa_world(10, 17)
	Vessa.arrive()
	Progress.day = 24
	var r1 := Vessa.rep()
	var r2 := Vessa.rep()
	Progress.save_enabled = true
	Progress.save_game()
	Progress.reset()
	Progress.load_game()
	Progress.load_game()
	Progress.save_enabled = false
	var r3 := Vessa.rep()
	Progress.day = 38
	var r4 := Vessa.rep()
	var g := float(Progress.E["vessa"]["rep_growth_week"])
	_ok("v_rep_weekly", is_equal_approx(r1, 0.3 + g) and r1 == r2 and is_equal_approx(r1, r3) and is_equal_approx(r4, 0.3 + 3 * g), "%.2f %.2f %.2f → %.2f" % [r1, r2, r3, r4])
	# 5-9. cook-off nights
	_vessa_world(10, 17)
	Vessa.arrive()
	Progress.day = 23
	var d23 := Vessa.contest_due()
	Progress.day = 24
	var d24 := Vessa.contest_due()
	_ok("v_contest_schedule", not d23 and d24, "due on day 24 (7 after arrival day 17)")
	var targets := Vessa.targets()
	Progress.save_enabled = true
	Progress.save_game()
	Progress.reset()
	Progress.load_game()
	Progress.save_enabled = false
	_ok("v_targets_stable", JSON.stringify(Vessa.targets()) == JSON.stringify(targets), str(targets))
	Progress.gear["awning"] = 1                   # six seats: the Help Wanted board is open
	Staff.hire({"id": "v_cook", "kind": "folk", "name": "Odo", "role": "cook", "trait": "steady", "speed": 0.5,
		"skill": 0.5, "charm": 0.5, "wage": 12, "nights": 0})
	var coins0 := Progress.coins
	var day0 := Progress.day
	m = await _contest_night(menu)
	var judges: Array = m.contest["judges"]
	var kinds: Array = judges.map(func(j): return String(j["judge"]))
	_ok("v_contest_judges", kinds.size() == 3 and kinds[0] == "villager" and kinds[2] == "brannoch" and kinds[1] in ["pim", "toad", "warden"]
		and judges.all(func(j): return not j["craving"].is_empty()), str(kinds))
	var normal := m.customers.filter(func(c): return c["type"] != "judge")
	_ok("v_contest_no_leaks", Progress.staff.size() == 1 and normal.is_empty() and m.staff_nodes.is_empty() and m.wages_paid == 0 and m.diverted == 0,
		"others=%d staff=%d wages=%d" % [normal.size(), m.staff_nodes.size(), m.wages_paid])
	var res: Dictionary = m.contest["result"]
	results.append("INFO first contest: you %.1f vs Vessa %.1f, won=%s, served %d/3 at t=%.1f s" % [float(res["mine"]), float(res["hers"]), res["won"],
		judges.filter(func(j): return j.has("score")).size(), float(m.contest["t"])])
	_ok("v_contest_resolves_once", m.contest["resolved"] and int(Vessa.st()["contests"]) == 1 and Vessa.st()["resolved"] == [0]
		and Progress.coins == coins0 + int(res["coins"]) + _unsold(m))
	m._resolve_contest()
	_ok("v_resolve_idempotent", int(Vessa.st()["contests"]) == 1)
	await _back_home(m)
	Progress.end_night([], {})
	_ok("v_single_rollover", Progress.day == day0 + 1 and not Vessa.contest_due() and not Progress.stall_opened_today)
	_stock(6)
	m = await _service(menu, true)
	_ok("v_next_evening_normal", m.contest.is_empty() and m.served_now.size() >= 3 and m.wages_paid == 12,
		"served=%d wages=%d" % [m.served_now.size(), m.wages_paid])
	await _back_home(m)
	Progress.day = int(Vessa.st()["next_contest"]) + 2       # a skipped week day: still due, not lost
	_ok("v_contest_delayed_not_lost", Vessa.contest_due())
	# 7. the clock: pause, early finish, final delivery, timeout with a plate in hand
	Progress.staff.clear()
	_stock(6)
	Progress.stall_opened_today = false
	main.use_station("stall")
	await _wait(0.8)
	m = main.market
	m.menu = menu
	m._open()
	await _wait(0.5)
	var t_before := float(m.contest["t"])
	get_tree().paused = true
	await _wait(1.5)
	get_tree().paused = false
	var paused_ok := absf(float(m.contest["t"]) - t_before) < 0.1
	var j0: Dictionary = m.contest["judges"][0]
	m.place_order(j0, String(m._makeable()[0]))
	m.contest["t"] = float(Vessa.V()["contest_s"]) - 0.01       # the last frame: this delivery counts
	m._serve(j0, 0.9)
	var last_counts := j0.has("score")
	var j1: Dictionary = m.contest["judges"][1]
	m.place_order(j1, String(m._makeable()[0]))
	m.hands.append({"recipe": String(j1["recipe"]), "q": 0.9, "t": 0.0})     # a plate in flight at the bell
	await _wait(0.5)
	_ok("v_clock_pause_deadline", paused_ok and last_counts and m.contest["resolved"] and not j1.has("score"),
		"paused=%s last=%s j1 scored=%s" % [paused_ok, last_counts, j1.has("score")])
	var rows: Array = m.contest["result"]["rows"]
	_ok("v_missing_plate_zero", rows.filter(func(r): return not r["served"]).all(func(r): return float(r["score"]) == 0.0))
	await _back_home(m)
	# 8. scoring boundaries and the tie policy
	_ok("v_scoring", Vessa.judge_score(true, true, 1.0, 0.0) == 10.0 and Vessa.judge_score(false, true, 1.0, 0.0) == 0.0
		and Vessa.judge_score(true, false, 1.0, 0.0) < Vessa.judge_score(true, true, 1.0, 0.0)
		and is_equal_approx(Vessa.judge_score(true, true, 0.5, 90.0), 6.5) and not Vessa.won(15.0, 15.0) and Vessa.won(15.1, 15.0))
	# 6. unwinnable and overlapping judge draws (reported, the selection rule is unchanged)
	for stock in [6, 2, 1]:
		_vessa_world(10, 24)
		Progress.pantry.clear()
		_stock(stock)
		var mk := Market.new()
		mk.menu = menu
		var unwinnable := 0
		var overlap := 0
		var none_fit := 0
		for i in 300:
			seed(1000 + i)
			var opts := mk._makeable()
			var cs: Array = []
			for k in 3:
				cs.append(mk._make_craving(opts) if not opts.is_empty() else {})
			var texts := cs.map(func(c): return String(c.get("text", "")))
			if texts[0] == texts[1] or texts[1] == texts[2] or texts[0] == texts[2]:
				overlap += 1
			var fitting: Array = cs.map(func(c): return opts.filter(func(r): return not c.is_empty() and mk.fits(c, r)))
			if fitting.any(func(f): return f.is_empty()):
				none_fit += 1
			if not _assignable(fitting, Progress.pantry_counts()):
				unwinnable += 1
		mk.free()
		results.append("INFO judge draws with %d of each ingredient: %d/300 can't all be met at once (%d have a craving nothing fits), %d/300 repeat a craving" % [stock, unwinnable, none_fit, overlap])
	# 9. results: nonconsecutive wins, respect once on the third, nothing on the fourth, no loss penalty
	_vessa_world(10, 17)
	Vessa.arrive()
	var seq := [true, false, true, true, true]
	var respect_at := -1
	var scenes := 0
	var loss_ok := true
	for i in seq.size():
		Progress.day = int(Vessa.st()["next_contest"])
		var c0 := Progress.coins
		var r0 := Progress.reputation
		Progress.pending_say.clear()
		var out := Vessa.resolve(20.0 if seq[i] else 5.0, 15.0)
		if not seq[i]:
			loss_ok = loss_ok and Progress.coins == c0 and Progress.reputation == r0
		if Progress.pending_say.any(func(l): return String(l["text"]).contains("Three times")):
			scenes += 1
			respect_at = i
	_ok("v_results", int(Vessa.st()["wins"]) == 4 and int(Vessa.st()["trust"]) == 4 and int(Vessa.st()["losses"]) == 1
		and scenes == 1 and respect_at == 3 and loss_ok, "respect on contest #%d, scenes %d" % [respect_at + 1, scenes])
	# 10. the evening after a cook-off, with Pim, the pot and a cook: ledger, wages, seats, save/load
	Progress.save_enabled = true
	Progress.SAVE_PATH = Fixtures.path_for("after_contest")
	Fixtures.build("after_contest")
	Progress.save_enabled = false
	Progress.SAVE_PATH = SAVE
	Progress.add_kinship("pim", 0.0)
	var before := _counts()
	var coins1 := Progress.coins
	m = await _service(["glowcap_dumplings", "glowcap_skewer", "rice_porridge", "warden_tea"], true)
	var after := _counts()
	var bad := _ledger_ok(m, before, after)
	var seats_free: bool = m.seat_taken.all(func(x): return x == null or x["state"] == "leave")
	_ok("v_after_contest_evening", m.contest.is_empty() and bad.is_empty() and m.wages_paid == 13 and seats_free
		and Progress.coins == coins1 + m.takings + m.tips + _unsold(m) - 13,
		"served=%d made=%s pim=%s %s" % [m.served_now.size(), str(m.made), "pim" in m.spirits_tonight, "; ".join(bad)])
	await _back_home(m)
	Progress.save_enabled = true
	Progress.save_game()
	var whole := JSON.stringify({"v": Progress.vessa, "s": Progress.staff, "k": Progress.kinship, "p": Progress.pantry.size()})
	Progress.reset()
	Progress.load_game()
	Progress.save_enabled = false
	_ok("v_save_load_all", JSON.stringify({"v": Progress.vessa, "s": Progress.staff, "k": Progress.kinship, "p": Progress.pantry.size()}) == whole)
	DirAccess.remove_absolute(ProjectSettings.globalize_path(Fixtures.path_for("after_contest")))


func _unsold(m: Market) -> int:
	var u := 0
	for d in m.pass_dishes + m.hands:
		u += int(round(Progress.dish_price(String(d["recipe"])) * 0.3))
	return u


func _assignable(fitting: Array, stock: Dictionary, i := 0) -> bool:
	"""Can every judge get a fitting dish from this stock at the same time?"""
	if i >= fitting.size():
		return true
	for r in fitting[i]:
		var needs: Dictionary = Progress.recipe(r)["needs"]
		if needs.keys().all(func(g): return int(stock.get(g, 0)) >= int(needs[g])):
			var left := stock.duplicate()
			for g in needs:
				left[g] = int(left[g]) - int(needs[g])
			if _assignable(fitting, left, i + 1):
				return true
	return false


# ------------------------------------------------------------------ queue 11: the passive two-helper night
func _idle_study() -> void:
	var menu := ["glowcap_dumplings", "glowcap_skewer", "rice_porridge", "jam_bowl"]
	var sigs: Array = []
	for setup in ["solo", "cook", "server", "both"]:
		_world(12)
		Progress.world_seed = 777
		Progress.gear["awning"] = 1
		Progress.gear["burners"] = 1
		Progress.reputation = 0.7
		var base := {"kind": "folk", "trait": "steady", "speed": 0.5, "skill": 0.5, "charm": 0.5, "nights": 0}
		for role in ["server", "cook"]:
			if setup == role or setup == "both":
				var h := base.duplicate()
				h.merge({"id": "idle_" + role, "name": role.capitalize(), "role": role})
				h["wage"] = Staff.wage_for(h)
				Progress.staff.append(h)
		_stock(12)
		seed(42)
		var coins0 := Progress.coins
		var m := await _service(menu, true, 300.0)
		var times: Array = [0.0]
		var meaningful: Array = []
		var kinds := {}
		for e in m.player_log:
			times.append(float(e[0]))
			kinds[e[1]] = int(kinds.get(e[1], 0)) + 1
			if e[1] in Market.MEANINGFUL:
				meaningful.append(float(e[0]))
		times.append(m.svc_t)
		times.sort()
		var gap := 0.0
		var gap_at := 0.0
		for i in range(1, times.size()):
			if float(times[i]) - float(times[i - 1]) > gap:
				gap = float(times[i]) - float(times[i - 1])
				gap_at = float(times[i - 1])
		var mg := [0.0] + meaningful + [m.svc_t]
		var mgap := 0.0
		for i in range(1, mg.size()):
			mgap = maxf(mgap, float(mg[i]) - float(mg[i - 1]))
		var last_m := float(meaningful.back()) if not meaningful.is_empty() else 0.0
		var arrivals: Array = m.service_log.filter(func(e): return e[1] == "arrival").map(func(e): return "%s/%s" % [e[2]["type"], e[2]["craving"]])
		sigs.append(JSON.stringify(arrivals.slice(0, 8)))
		results.append("INFO %s: plates %d, walk-outs %d, net %d (wages %d) | player actions %d, meaningful %d %s | longest idle %.0f s (from %.0f s), longest without a decision %.0f s, last decision at %.0f of %.0f s | arrivals %d" % [
			setup, m.served_now.size(), m.walkouts, Progress.coins - coins0, m.wages_paid, m.player_log.size(), meaningful.size(),
			JSON.stringify(kinds), gap, gap_at, mgap, last_m, m.svc_t, arrivals.size()])
		await _back_home(m)
	var same := sigs.all(func(x): return x == sigs[0])
	results.append("INFO the first 8 arrivals are %s across the four setups" % ("identical" if same else "NOT identical"))


# ------------------------------------------------------------------ queue 13: one Pim theft, timed
func _pim_trace() -> void:
	for case in ["no_intervention", "prevented_at_6s", "no_pim"]:
		_world(9)
		Progress.world_seed = 31
		_stock(6)
		Progress.stall_opened_today = false
		main.use_station("stall")
		await _wait(0.8)
		var m: Market = main.market
		m.menu = ["glowcap_dumplings", "glowcap_skewer"]
		m._open()
		m.to_come = 0                            # nobody else: just Pim and one dish
		if case != "no_pim":
			m._spawn_spirit("pim")
			var t0 := Time.get_ticks_msec()
			while not m.customers.any(func(c): return c["type"] == "pim" and c["state"] == "order") and Time.get_ticks_msec() - t0 < 8000:
				await get_tree().process_frame
		var start := m.svc_t
		m.pass_dishes.append({"recipe": "glowcap_dumplings", "q": 0.9, "t": 0.0})
		m.log_event("pass_dish_added", {"recipe": "glowcap_dumplings"})
		var picked := false
		while m.svc_t - start < 12.0 and m.phase == "service":
			if case == "prevented_at_6s" and not picked and m.svc_t - start >= 6.0:
				m.stall.player.global_position = Market.PASS + Vector2(0, 60)
				m._act_pass()
				picked = true
			await get_tree().process_frame
		var tl: Array = m.service_log.filter(func(e): return e[1] in ["pass_dish_added", "pass_pickup", "pim_steal"]).map(
			func(e): return "%s at %.2f s" % [e[1], float(e[0]) - start])
		var stolen := m.service_log.any(func(e): return e[1] == "pim_steal")
		results.append("INFO pim %s: %s | stolen=%s, dish still on the pass=%s" % [case, ", ".join(tl), stolen, not m.pass_dishes.is_empty()])
		match case:
			"no_intervention": _ok("pim_steals_at_8s", stolen and m.service_log.any(func(e): return e[1] == "pim_steal" and absf(float(e[0]) - start - 8.0) < 0.2))
			"prevented_at_6s": _ok("pim_prevented", not stolen and picked)
			"no_pim": _ok("no_pim_no_theft", not stolen and m.pass_dishes.size() == 1)
		m._close()
		await _back_home(m)


# ------------------------------------------------------------------ queue 12: P-3, the night summary off the right edge
func _p3() -> void:
	"""Rebuilds a long night (backtracking, a full basket, several losses) and measures the summary panel against the
	1920x1080 canvas (the project stretches canvas_items, so 1600x900 shows the same canvas scaled). Read-only: the
	summary itself is Codex's (run_main._show_summary)."""
	var win := DisplayServer.window_get_size()
	if DisplayServer.window_get_position().x < -5000:
		DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS, true)
	RunState.new_night(5)
	var route := ["hollow_arch", "hollow_glowcap", "fen_1", "fen_2", "fen_1", "hollow_glowcap", "thorn_1", "thorn_2",
		"thorn_1", "waystone", "deep_1", "waystone", "hollow_glowcap", "hollow_arch"]
	RunState.path.clear()
	for r in route:
		RunState.path.append(r)
	RunState.items.clear()
	for id in ["glowcap", "glowcap", "glowcap", "fen_pearl_rice", "fen_pearl_rice", "thornberry", "thornberry", "moonroot_sap", "moth_dust", "whisper_plum", "burrowbell"]:
		RunState.add_item(id, "hollow", 0.8)
	RunState.found = {"tallow": 1, "thorn_wire": 2, "mirror_glass": 1}
	RunState.losses.clear()
	for ls in ["The Brambleback charged: lantern oil spilled", "The Brambleback charged: items knocked loose (2 items)",
			"The Gloamjaw caught you and took part of your basket (3 items)", "Swept home at dawn: the freshest 2 items bruised"]:
		RunState.losses.append(ls)
	RunState.oil = 0.06
	RunState.ended = "dawn"
	main.mode = "summary"
	main._show_summary()
	await _wait(0.6)
	var r: Rect2 = main._summary.get_global_rect()
	var view: Rect2 = main.get_viewport().get_visible_rect()
	var lab: Label = main._summary.find_children("*", "Label", true, false)[0]
	var lines := lab.text.split("\n")
	var longest := ""
	for l in lines:
		if l.length() > longest.length():
			longest = l
	results.append("INFO window %dx%d, canvas %dx%d: summary panel x %.0f..%.0f, y %.0f..%.0f -> right edge %s by %.0f px, bottom %s by %.0f px; %d lines; widest line (%d chars): %s" % [
		win.x, win.y, view.size.x, view.size.y, r.position.x, r.end.x, r.position.y, r.end.y,
		"OVER" if r.end.x > view.size.x else "inside", absf(r.end.x - view.size.x), "OVER" if r.end.y > view.size.y else "inside",
		absf(r.end.y - view.size.y), lines.size(), longest.length(), longest])
	results.append("INFO continue = the Enter key (mode 'summary'); its prompt line is the last line, %s" % ("visible" if r.end.y <= view.size.y else "below the screen"))
	if DisplayServer.get_name() != "headless":
		DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://../docs/run/g4"))
		main.get_viewport().get_texture().get_image().save_png(ProjectSettings.globalize_path("res://../docs/run/g4/p3_summary_%dx%d.png" % [win.x, win.y]))
	main._summary.queue_free()
	main._summary = null
