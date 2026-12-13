extends Node
## G-3 capture: Ivette's desk, the Almanac, the yard showing tonight's conditions, a fog night, a full-moon night,
## Odile's camp, a sketch in progress, and a market with craving orders.
##   godot --path game --position -10000,-10000 -- --run --g3-shots  ->  docs/run/g3/shots/*.png
var main: Node
const OUT := "res://../docs/run/g3/shots"


func _shot(name: String) -> void:
	await get_tree().create_timer(0.6, true, false, true).timeout
	get_viewport().get_texture().get_image().save_png(ProjectSettings.globalize_path(OUT).path_join(name + ".png"))
	print("shot ", name)


func _goto(id: String) -> GreyboxClearing:
	main._load(id, RunGraph.node(id)["entry"], false)
	await get_tree().create_timer(1.6).timeout
	return main.clearing


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	if DisplayServer.window_get_position().x < -5000:     # parked off-screen: never take focus; on-screen: the owner is watching
		DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS, true)
	else:
		DisplayServer.window_move_to_foreground()     # on-screen: the owner is watching (G-4)
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	Progress.save_enabled = false
	Progress.reset()                       # mid-game: Ivette met, a few pages filled, a note found
	Progress.day = 12
	Progress.coins = 340
	Progress.seen = ["glowcap", "fen_pearl_rice", "thornberry"]
	for r in ["rice_porridge", "thorn_skewer", "jam_bowl"]:
		Progress.recipes_known.append(r)
	for f in ["met_ivette", "reached_fen", "reached_thorn", "reached_edge", "reached_waystone"]:
		Progress.set_flag(f)
	for p in ["hollow", "fen", "thorn", "waystone"]:
		Progress.almanac["place:" + p] = 1
	for k in [["moths", "drift", 3], ["moths", "swarm", 2], ["brambleback", "graze", 3], ["brambleback", "stamp", 1],
			["glasswader", "wade", 3], ["glasswader", "stalk", 3], ["glasswader", "shriek", 1]]:
		for i in k[2]:
			Progress.add_sketch(k[0], k[1])
	Progress.notes = ["hollow_1", "fen_2"]
	Progress.ivette_trust = 3
	for i in 8:
		Progress.pantry.append({"id": "glowcap", "area": "hollow", "q": 0.9 - i * 0.04, "age": 0})
		Progress.pantry.append({"id": "fen_pearl_rice", "area": "fen", "q": 0.85, "age": 0})
		Progress.pantry.append({"id": "thornberry", "area": "thorn", "q": 0.8, "age": 0})
	Conditions.force = {"moon": "gibbous_wax", "weather": "drizzle"}
	await get_tree().create_timer(2.0).timeout
	main._go_hub(false)
	await get_tree().create_timer(3.4).timeout
	await _shot("yard_conditions")
	Ivette.restock(true)
	main.open_panel("desk")
	await _shot("ivette_desk")
	if is_instance_valid(main.panel):
		main.panel.close()
	main.open_panel("almanac")
	main.panel._show("glasswader")
	await _shot("almanac_creature")
	if is_instance_valid(main.panel):
		main.panel.close()
	main.open_panel("almanac")
	main.panel._tab(3)
	main.panel._show("fen_2")
	await _shot("almanac_note")
	if is_instance_valid(main.panel):
		main.panel.close()
	# nights
	Conditions.force = {"moon": "waxing", "weather": "fog"}
	main.set_out()
	await get_tree().create_timer(2.0).timeout
	var c := await _goto("fen_1")
	await _shot("night_fog")
	Conditions.force = {"moon": "full", "weather": "clear"}
	c = await _goto("fen_1")
	await _shot("night_full_moon")
	Conditions.force = {"moon": "gibbous_wax", "weather": "clear"}
	c = await _goto("hollow_glowcap")
	RunState.set_lantern("dim")
	var moths := c.creatures.filter(func(x): return x is MothsGB)
	if not moths.is_empty():
		c.player.global_position = moths[0].global_position + Vector2(220, 60)
	await get_tree().create_timer(0.5).timeout
	Input.action_press("observe")
	await get_tree().create_timer(1.6).timeout
	await _shot("sketching")
	Input.action_release("observe")
	c = await _goto("waystone")
	for i in c.spawns.size():
		if c.spawns[i].get("kind", "") == "camp":
			c.player.global_position = c.spawns[i]["pos"] + Vector2(-90, 30)
			await get_tree().create_timer(0.6).timeout
			await _shot("odile_camp")
			c._start_pick(i)
	await get_tree().create_timer(0.4).timeout
	await _shot("odile_camp_scene")
	while main._say_box != null:
		main._next_say()
		await get_tree().process_frame
	# the market, drizzle: warm cravings
	main._load("home", "", false)
	await get_tree().create_timer(0.6).timeout
	RunState.items.clear()
	RunState.basket.clear()
	await main.finish_night()
	while main._say_box != null:
		main._next_say()
		await get_tree().process_frame
	Progress.day = 12
	Conditions.force = {"moon": "gibbous_wax", "weather": "drizzle"}
	Progress.stall_opened_today = false
	main.open_market()
	await get_tree().create_timer(1.0).timeout
	await _shot("market_menu_conditions")
	main.market.menu = ["rice_porridge", "jam_bowl", "thorn_skewer"]
	main.market._open()
	main.market.autoplay = true
	await get_tree().create_timer(16.0).timeout
	await _shot("market_cravings")
	Conditions.force = {}
	get_tree().quit()
