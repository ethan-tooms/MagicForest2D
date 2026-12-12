extends Node
## G-2 loop probe (headless): a whole day end to end, then a second day that skips the stall.
##   godot --headless --path game -- --run --g2-probe --run-seed=7
var main: Node
var results: Array[String] = []


func _ok(name: String, cond: bool, detail := "") -> void:
	results.append("%s %s %s" % ["PASS" if cond else "FAIL", name, detail])


func _wait(s: float) -> void:
	var t := Time.get_ticks_msec()
	while Time.get_ticks_msec() - t < int(s * 1000.0):
		await get_tree().process_frame


func _pick_all(c: GreyboxClearing) -> void:
	for i in c.spawns.size():
		var s: Dictionary = c.spawns[i]
		if s["picked"] or s.get("false_light", false) or s.get("kind", "") != "" or s.get("material", false):
			continue
		c.player.global_position = s["pos"] + Vector2(-40, 12)
		c.player.autopilot_input = Vector2.ZERO
		await _wait(0.1)
		c._start_pick(i)
		await _wait(2.6)
		c.player.autopilot_input = null


func _ready() -> void:
	Progress.SAVE_PATH = "user://probe_save.json"
	Progress.reset()
	await _wait(1.5)
	_ok("starts_in_hub", main.mode == "hub" and main.hub != null)
	# --- night 1: fill the 6-item basket across two clearings, walk back home
	main.set_out()
	await _wait(1.5)
	_ok("night_starts", main.mode == "night" and RunState.current == "hollow_arch" and Progress.day == 1, "day=%d" % Progress.day)
	await _pick_all(main.clearing)
	var after_arch := RunState.total()
	main._on_exit("n")
	await _wait(1.5)
	await _pick_all(main.clearing)
	_ok("basket_cap", RunState.total() <= 6 and RunState.capacity() == 6, "items=%d (arch %d)" % [RunState.total(), after_arch])
	var c: GreyboxClearing = main.clearing
	var entry := String(c.L["entry"])
	_ok("back_exit", c.L["exits"][entry].get("back", false) and String(c.L["exits"][entry]["to"]) == "hollow_arch")
	main._on_exit(entry)
	await _wait(1.5)
	var picked_kept: bool = main.clearing != null and main.clearing.spawns.filter(func(s): return s["picked"]).size() >= mini(after_arch, 1)
	_ok("walk_back", RunState.current == "hollow_arch" and picked_kept, "trail=%s" % [RunState.trail])
	main._on_exit(String(main.clearing.L["entry"]))
	await _wait(1.5)
	_ok("home_summary", main.mode == "summary")
	var n_items := RunState.total()
	await main.finish_night()
	await _wait(1.0)
	_ok("pantry", main.mode == "hub" and Progress.pantry.size() == n_items and Progress.day == 2, "pantry=%d day=%d" % [Progress.pantry.size(), Progress.day])
	while main._say_box != null:
		main._next_say()
		await _wait(0.1)
	# --- the market, autoplayed
	main.use_station("stall")
	await _wait(1.0)
	var m: Market = main.market
	m.autoplay = true
	m.auto_menu()
	var t := Time.get_ticks_msec()
	while Time.get_ticks_msec() - t < 120000 and m.phase != "closed":
		await get_tree().process_frame
	_ok("market", m.phase == "closed" and m.served_now.size() > 0 and Progress.coins > 0,
		"served=%d walkouts=%d coins=%d menu=%s" % [m.served_now.size(), m.walkouts, Progress.coins, m.menu])
	m.finished.emit()
	await _wait(1.2)
	_ok("stall_once", main.mode == "hub" and Progress.stall_opened_today)
	# --- the cart: buy the first oil tank
	Progress.coins += 200
	var bought := Progress.buy("oil")
	_ok("buy_oil", bought and Progress.gear_value("oil") == 130.0, "coins left %d" % Progress.coins)
	_ok("mastery_locked", not Progress.can_master("glowcap_skewer"))
	# --- save and load
	Progress.save_enabled = true
	Progress.save_game()
	var coins := Progress.coins
	Progress.coins = 0
	Progress.load_game()
	Progress.save_enabled = false
	_ok("save_load", Progress.coins == coins and int(Progress.gear["oil"]) == 1)
	# --- night 2: the bigger tank drains slower; skip the stall afterwards
	main.set_out()
	await _wait(1.5)
	RunState.oil = 1.0
	RunState.set_lantern("bright")
	await _wait(2.0)
	var used := 1.0 - RunState.oil
	_ok("tank_rate", used > 2.0 / 145.0 and used < 2.0 / 115.0, "used %.4f in 2 s (expect %.4f)" % [used, 2.0 / 130.0])
	_ok("shutter_locked", not RunState.has_shutter())
	main._on_exit(String(main.clearing.L["entry"]))
	await _wait(1.5)
	await main.finish_night()
	await _wait(1.0)
	_ok("day_advances", Progress.day == 3 and not Progress.stall_opened_today, "day=%d" % Progress.day)
	while main._say_box != null:
		main._next_say()
		await _wait(0.1)
	main.use_station("gate")                # straight back out: no stall, no cart
	await _wait(1.5)
	_ok("skip_to_night", main.mode == "night" and Progress.day == 3)
	for r in results:
		print("G2 ", r)
	DirAccess.remove_absolute(ProjectSettings.globalize_path("user://probe_save.json"))
	get_tree().quit()
