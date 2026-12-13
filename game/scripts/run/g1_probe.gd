extends Node
## G-1 mechanics probe (headless): drives each system in its own clearing and prints one line per check.
##   godot --headless --path game -- --run --g1-probe --run-seed=7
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


func _walk(c: GreyboxClearing, to: Vector2, secs := 6.0) -> void:
	var t := Time.get_ticks_msec()
	while Time.get_ticks_msec() - t < int(secs * 1000.0) and is_instance_valid(c):
		var d := to - c.player.global_position
		if d.length() < 40.0:
			break
		c.player.autopilot_input = Vector2(d.x, d.y * 2.0).normalized()
		await get_tree().process_frame
	if is_instance_valid(c):
		c.player.autopilot_input = null


func _ready() -> void:
	await _wait(1.0)
	# 1. oil drains faster bright than dim; shutter uses none
	RunState.oil = 1.0
	RunState.set_lantern("bright")
	await _wait(1.0)
	var bright_use := 1.0 - RunState.oil
	RunState.oil = 1.0
	RunState.set_lantern("dim")
	await _wait(1.0)
	var dim_use := 1.0 - RunState.oil
	RunState.oil = 1.0
	RunState.set_lantern("shut")
	await _wait(0.5)
	_ok("oil", bright_use > dim_use * 2.0 and RunState.oil == 1.0, "bright=%.4f dim=%.4f" % [bright_use, dim_use])
	RunState.set_lantern("bright")
	# 2. moths come to a bright lantern and double the drain
	var c := await _goto("hollow_glowcap")
	var moths := c.creatures.filter(func(x): return x is MothsGB)
	if not moths.is_empty():                 # moth homes are random: stand nearby (navigation isn't what's tested)
		c.player.global_position = moths[0].global_position + Vector2(140, 40)
		await _wait(2.5)
	_ok("moths", not moths.is_empty() and moths.any(func(m): return m.state == "swarm"), "n=%d states=%s" % [moths.size(), moths.map(func(m): return m.state)])
	# 3. pluck harvest adds an item with quality
	var n0 := RunState.total()
	for i in c.spawns.size():
		if c.spawns[i]["id"] == "glowcap" and not c.spawns[i].get("false_light", false):
			await _walk(c, c.spawns[i]["pos"], 6.0)
			c._start_pick(i)
			break
	await _wait(3.0)
	_ok("pluck", RunState.total() == n0 + 1)
	# 4. lure: thrown, counted, expires
	var l0 := RunState.lures
	c.throw_lure()
	await _wait(0.6)
	var out := c.lures_out.size()
	_ok("lure", RunState.lures == l0 - 1 and out == 1)
	# 5. Brambleback sees a bright lantern, charges; hit costs oil and drops items
	c = await _goto("thorn_1")
	var bb: BramblebackGB = c.creatures.filter(func(x): return x is BramblebackGB)[0]
	RunState.add_item("glowcap", "hollow", 1.0)
	RunState.add_item("glowcap", "hollow", 1.0)
	var oil0 := RunState.oil
	var items0 := RunState.total()
	bb._graze_to = bb.global_position
	bb.facing = Vector2(-1, 0)
	c.player.global_position = bb.global_position + Vector2(-150.0, 0)
	var hit := false
	var t := Time.get_ticks_msec()
	while Time.get_ticks_msec() - t < 6000:
		if RunState.oil < oil0 - 0.05:
			hit = true
			break
		await get_tree().process_frame
	_ok("bramble_hit", hit and RunState.total() < items0, "oil %.2f→%.2f items %d→%d state=%s" % [oil0, RunState.oil, items0, RunState.total(), bb.state])
	# 6. hiding in foliage: not seen
	await _wait(0.5)
	if not c.L["foliage"].is_empty():
		c.player.external_push = Vector2.ZERO
		c.player.velocity = Vector2.ZERO
		c.player.global_position = c.L["foliage"][0]["pos"]
		await _wait(0.2)
	_ok("hide", c.L["foliage"].is_empty() or c.player_hidden())
	# 7. Glasswader: stand in water, it shrieks
	c = await _goto("fen_1")
	var gw := c.creatures.filter(func(x): return x is GlasswaderGB)
	if not gw.is_empty():
		c.player.global_position = gw[0].global_position + Vector2(-120, 0)
		if not c.player_in_water():
			c.player.global_position = gw[0].global_position + Vector2(-40, 0)
		await _wait(3.5)
	_ok("glasswader", not gw.is_empty() and gw[0].state in ["shriek", "stalk", "gone"], "in_water=%s state=%s" % [c.player_in_water(), gw[0].state if not gw.is_empty() else "-"])
	# 8. timed (thornberry) and hold (rice) harvests give quality
	c = await _goto("fen_2")
	var hold_ok := false
	for i in c.spawns.size():
		if c.spawns[i]["id"] == "fen_pearl_rice":
			var k0 := RunState.total()
			c.player.global_position = c.spawns[i]["pos"] + Vector2(-30, 10)
			c.player.autopilot_input = Vector2.ZERO       # autopilot counts as holding E
			c._start_pick(i)
			await _wait(2.5)
			c.player.autopilot_input = null
			hold_ok = RunState.total() == k0 + 1
			break
	_ok("hold_harvest", hold_ok)
	# 9. Gloamjaw: false light warns then catches unless bright; catch takes a third and ejects
	c = await _goto("deep_1")
	var gj: GloamjawGB = c.creatures.filter(func(x): return x is GloamjawGB)[0]
	for k in 6:
		RunState.add_item("moonroot_sap", "deep", 1.0)
	var before := RunState.total()
	RunState.set_lantern("dim")
	var fl: Dictionary = gj.lures[0]
	c.player.global_position = fl["pos"] + Vector2(-30, 10)
	var fi := c.spawns.find(fl)
	c._start_pick(fi)
	var warned := gj.state == "warn"
	var t2 := Time.get_ticks_msec()
	while Time.get_ticks_msec() - t2 < 4000 and RunState.current == "deep_1":
		await get_tree().process_frame
	await _wait(1.0)
	_ok("gloam_catch", warned and RunState.total() <= before - int(ceil(before / 3.0)) + 0 and RunState.current != "deep_1",
		"warned=%s items %d→%d now=%s" % [warned, before, RunState.total(), RunState.current])
	# 10. brightening during the warning drives it off
	c = await _goto("deep_1")
	gj = c.creatures.filter(func(x): return x is GloamjawGB)[0]
	RunState.set_lantern("dim")
	var b2 := RunState.total()
	fl = gj.lures[0]
	c.player.global_position = fl["pos"] + Vector2(-30, 10)
	c._start_pick(c.spawns.find(fl))
	await _wait(0.3)
	RunState.set_lantern("bright")
	await _wait(1.5)
	_ok("gloam_recoil", RunState.total() == b2 and RunState.current == "deep_1", "state=%s" % gj.state)
	# 11. dawn ends the night with the summary
	RunState.clock = 0.999
	await _wait(1.5)
	_ok("dawn", RunState.ended == "dawn" and RunState.current != "deep_1" or main._summary != null)
	for r in results:
		print("G1 ", r)
	get_tree().quit()
