extends Node
## G-1 quick probe: walk out of the start clearing's north exit and pick an ingredient on the way; report.
##   godot --path game -- --run --run-probe --run-seed=7
var main: Node


func _ready() -> void:
	await get_tree().create_timer(1.0).timeout
	var c: GreyboxClearing = main.clearing
	var ok_pick := false
	if not c.spawns.is_empty():
		var s: Dictionary = c.spawns[0]
		var t1 := Time.get_ticks_msec()
		while Time.get_ticks_msec() - t1 < 8000:
			var to: Vector2 = s["pos"] - c.player.global_position
			if to.length() < 50.0:
				break
			c.player.autopilot_input = Vector2(to.x, to.y * 2.0).normalized()
			await get_tree().process_frame
		c.player.autopilot_input = null
		c._start_pick(0)
		await get_tree().create_timer(3.0).timeout
		ok_pick = RunState.total() > 0
	var e: Dictionary = c.L["exits"]["n"]
	var route: Array = []          # along the paths: back to the heart, then out along the exit's path
	for pth: PackedVector2Array in c.L["paths"]:
		if pth[0].distance_to(c.L["exits"][c.L["entry"]]["pos"]) < 1.0:
			for i in range(pth.size() - 1, -1, -1):
				route.append(pth[i])
	route.reverse()
	for pth: PackedVector2Array in c.L["paths"]:
		if pth[0].distance_to(e["pos"]) < 1.0:
			for i in range(pth.size() - 1, -1, -1):
				route.append(pth[i])
	route.append(e["pos"] + e["dir"] * 150.0)
	var wi := 0
	var t0 := Time.get_ticks_msec()
	while Time.get_ticks_msec() - t0 < 25000:
		if not is_instance_valid(c) or RunState.current != "hollow_arch" or main.clearing != c:
			break
		var to2: Vector2 = route[wi] - c.player.global_position
		if to2.length() < 40.0 and wi < route.size() - 1:
			wi += 1
		c.player.autopilot_input = Vector2(to2.x, to2.y * 2.0).normalized()
		await get_tree().process_frame
	await get_tree().create_timer(1.0).timeout
	print("PROBE pick=%s basket=%d now_in=%s player=%s exit=%s" % [ok_pick, RunState.total(), RunState.current, "-", e["pos"]])
	get_tree().quit()
