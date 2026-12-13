extends Node
## G-3 probe (headless): conditions, observe + Almanac, Ivette's desk, the market slice, the story beats, save.
##   godot --headless --path game -- --run --g3-probe --run-seed=7
var main: Node
var results: Array[String] = []


func _ok(name: String, cond: bool, detail := "") -> void:
	results.append("%s %s %s" % ["PASS" if cond else "FAIL", name, detail])


func _wait(s: float) -> void:
	var t := Time.get_ticks_msec()
	while Time.get_ticks_msec() - t < int(s * 1000.0):
		await get_tree().process_frame


func _goto(id: String) -> GreyboxClearing:
	main._load(id, RunGraph.node(id)["entry"], false)
	await _wait(1.2)
	return main.clearing


func _drain_say() -> void:
	while main._say_box != null:
		main._next_say()
		await get_tree().process_frame


func _observe(c: GreyboxClearing, secs: float, move := false) -> void:
	Input.action_press("observe")
	await get_tree().process_frame
	await get_tree().process_frame
	var t := 0.0
	while t < secs:
		if move and t > 0.8:
			c.player.autopilot_input = Vector2.RIGHT
		await get_tree().process_frame
		t += get_process_delta_time()
	Input.action_release("observe")
	c.player.autopilot_input = null
	await get_tree().process_frame


func _ready() -> void:
	Progress.SAVE_PATH = "user://probe_save.json"
	Progress.reset()
	await _wait(1.5)
	# 1. the moon cycle and the weather mix
	var w := {"clear": 0, "fog": 0, "drizzle": 0}
	for d in range(3, 403):
		w[Conditions.weather(d)] += 1
	_ok("moon_weather", Conditions.moon(4) == "full" and Conditions.moon(1) == "waxing" and Conditions.moon(8) == "new" and Conditions.weather(1) == "clear"
		and w["fog"] > 60 and w["drizzle"] > 40 and w["clear"] > 170, str(w))
	# 2. fog: shorter light, worse sight; drizzle: quieter, more oil; new moon: more false lights
	Conditions.force = {"moon": "waxing", "weather": "fog"}
	RunState.set_lantern("bright")
	var r_fog := RunState.light_radius()
	Conditions.force = {"moon": "waxing", "weather": "clear"}
	var r_clear := RunState.light_radius()
	_ok("fog", r_fog < r_clear and Conditions.fog_alpha() < 0.31, "light %d vs %d" % [r_fog, r_clear])
	Conditions.force = {"moon": "new", "weather": "drizzle"}
	_ok("drizzle_newmoon", Conditions.noise_k() < 1.0 and Conditions.oil_k() > 1.0 and Conditions.false_lights() == 3
		and Conditions.customers_k() < 1.0 and Conditions.craving_weight("warm") > 1.0)
	Conditions.force = {"moon": "full", "weather": "clear"}
	_ok("full_moon", Conditions.ambient_k() > 1.2 and Conditions.rice_bonus() > 0.0 and Conditions.customers_k() > 1.0)
	Conditions.force = {"moon": "waxing", "weather": "clear"}
	# 3. observe: hold V near the moths (dim lantern: they drift) -> a sketch
	main.set_out()
	await _wait(1.5)
	var c := await _goto("hollow_glowcap")
	RunState.set_lantern("dim")
	var moths := c.creatures.filter(func(x): return x is MothsGB)
	if not moths.is_empty():
		c.player.global_position = moths[0].global_position + Vector2(220, 60)
		await _wait(0.4)
	await _observe(c, 3.0)
	_ok("sketch", Progress.sketches("moths", "drift") + Progress.sketches("moths", "swarm") >= 1, str(Progress.almanac))
	var before: int = Progress.almanac.values().reduce(func(a, b): return a + int(b), 0)
	await _observe(c, 2.0, true)
	var after: int = Progress.almanac.values().reduce(func(a, b): return a + int(b), 0)
	_ok("move_interrupts", after == before, "%d -> %d" % [before, after])
	for i in 5:
		Progress.add_sketch("brambleback", "graze")
	_ok("sketch_cap", Progress.sketches("brambleback", "graze") == Progress.SKETCHES_PER)
	# 4. the Almanac pauses the night and resumes it
	main.open_panel("almanac")
	await _wait(0.3)
	var paused := get_tree().paused
	main.panel.close()
	await _wait(0.3)
	_ok("almanac_pause", paused and not get_tree().paused and main.mode == "night", "mode=%s" % main.mode)
	# 5. milestones + place pages
	c = await _goto("fen_1")
	_ok("milestones", Progress.flag("reached_fen") and Progress.flag("reached_edge") and int(Progress.almanac.get("place:fen", 0)) == 1)
	# 6. the camp at the Waystone
	c = await _goto("waystone")
	var camp := -1
	for i in c.spawns.size():
		if c.spawns[i].get("kind", "") == "camp":
			camp = i
	if camp >= 0:
		c._start_pick(camp)
		await _wait(0.3)
	var reading: bool = main._say_box != null and not RunState.running
	await _drain_say()
	_ok("camp", camp >= 0 and Progress.flag("camp_found") and reading and RunState.running, "idx=%d" % camp)
	# 7. Odile's note (needs Ivette met: set it, place tonight's note here)
	Progress.set_flag("met_ivette")
	RunState.note_at = "hollow_glowcap"
	RunState.note_id = "hollow_1"
	c = await _goto("hollow_glowcap")
	var ni := -1
	for i in c.spawns.size():
		if c.spawns[i].get("kind", "") == "note":
			ni = i
	if ni >= 0:
		c._start_pick(ni)
		await _wait(0.3)
	await _drain_say()
	_ok("note", ni >= 0 and "hollow_1" in Progress.notes, "idx=%d" % ni)
	# 8. home: the camp scene next morning sets Act 3
	main._on_exit(String(main.clearing.L["entry"]))
	await _wait(0.5)
	main._load("home", "", false)
	await _wait(0.5)
	RunState.basket.clear()
	RunState.items.clear()
	await main.finish_night()
	await _wait(0.5)
	await _drain_say()
	_ok("act3", Progress.flag("act3") and main.mode == "hub", "mode=%s" % main.mode)
	# 9. Ivette's desk: on the map, requests, an errand pays, the lens gate
	_ok("desk_station", HubLayout.stations().any(func(s): return s["id"] == "desk"))
	Ivette.restock(true)
	_ok("restock", Progress.requests.size() == int(Ivette.data()["slots"]) and Progress.requests.any(func(r): return r.get("study", false)),
		str(Progress.requests.map(func(r): return r["id"])))
	var errand := {}
	for r in Progress.requests:
		if r["kind"] == "deliver":
			errand = r
	var paid := false
	if not errand.is_empty():
		var p := String(errand["target"]).split(":")
		for i in int(p[1]):
			Progress.pantry.append({"id": p[0], "area": "hollow", "q": 1.0, "age": 0})
		var coins0 := Progress.coins
		var txt := Ivette.complete(errand)        # errands pay coins; only studies build trust
		paid = txt != "" and Progress.coins > coins0 and not errand in Progress.requests
	_ok("errand", paid, str(errand.get("target", "none")))
	var locked := Progress.lock_reason("lens") != ""
	Progress.research.append("false_lights")
	_ok("lens_gate", locked and Progress.lock_reason("lens") == "")
	main.open_panel("desk")
	await _wait(0.3)
	_ok("desk_panel", main.panel is DeskPanel)
	main.panel.close()
	await _wait(0.3)
	# 10. dialogue: greetings resolve, once-lines are remembered
	var g := Dialogue.pick("hub_greeting")
	_ok("dialogue", not g.is_empty() and String(g[0]["text"]) != "" and not Progress.said.is_empty(), "said=%d" % Progress.said.size())
	# 11. the market slice: tastes, fits, quiet start, cravings served, Ivette's visit
	var mk := Market.new()
	_ok("tastes", "warm" in Progress.recipe_tags("rice_porridge") and "smoky" in Progress.recipe_tags("glowcap_skewer")
		and mk.fits({"want": ["warm"]}, "rice_porridge") and not mk.fits({"want": ["warm"]}, "glowcap_skewer")
		and not mk.fits({"not": ["bitter"]}, "glowcap_dumplings"))
	mk.free()
	Progress.day = 7                        # cravings from day 4; Ivette visits on day 7
	Progress.stall_opened_today = false
	for i in 14:
		Progress.pantry.append({"id": "glowcap", "area": "hollow", "q": 0.9, "age": 0})
		Progress.pantry.append({"id": "fen_pearl_rice", "area": "fen", "q": 0.9, "age": 0})
	for r in ["glowcap_dumplings", "glowcap_skewer", "rice_porridge"]:
		if not r in Progress.recipes_known:
			Progress.recipes_known.append(r)
	main.use_station("stall")
	await _wait(0.8)
	var m: Market = main.market
	m.menu = ["glowcap_dumplings", "glowcap_skewer", "rice_porridge"]
	m._open()
	await _wait(3.0)
	var quiet := m.customers.is_empty() and m.to_come > 0
	m.start_shelf()
	var shelf := m.burners.any(func(b): return b["recipe"] != "")
	_ok("quiet_start", quiet and shelf)
	m.autoplay = true
	var t0 := Time.get_ticks_msec()
	while m.phase != "closed" and Time.get_ticks_msec() - t0 < 150000:
		await _wait(0.5)
	_ok("cravings", m.cravings_seen >= 1 and m.cravings_served >= 1 and m.ivette_done,
		"seen=%d served=%d ivette=%s walkouts=%d" % [m.cravings_seen, m.cravings_served, m.ivette_done, m.walkouts])
	# 12. save round trip keeps the G-3 state
	Progress.save_enabled = true
	Progress.save_game()
	var notes := Progress.notes.duplicate()
	var alm := Progress.almanac.duplicate()
	Progress.reset()
	Progress.load_game()
	Progress.save_enabled = false
	_ok("save_load", Progress.notes == notes and Progress.almanac == alm and Progress.flag("act3") and "false_lights" in Progress.research)
	Conditions.force = {}
	var fails := 0
	for r in results:
		print("G3 ", r)
		if r.begins_with("FAIL"):
			fails += 1
	print("G3 %d/%d passed" % [results.size() - fails, results.size()])
	get_tree().quit(1 if fails > 0 else 0)
