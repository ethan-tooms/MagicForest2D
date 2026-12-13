extends Node
## G-2 capture: the hub, the quick menu, Brannoch's cart, the recipe board and the market mid-service.
##   godot --path game --position -10000,-10000 -- --run --g2-shots  ->  docs/run/g2/shots/*.png
var main: Node
const OUT := "res://../docs/run/g2/shots"


func _shot(name: String) -> void:
	await get_tree().create_timer(0.6).timeout
	get_viewport().get_texture().get_image().save_png(ProjectSettings.globalize_path(OUT).path_join(name + ".png"))
	print("shot ", name)


func _ready() -> void:
	if DisplayServer.window_get_position().x < -5000:     # parked off-screen: never take focus; on-screen: the owner is watching
		DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS, true)
	else:
		DisplayServer.window_move_to_foreground()     # on-screen: the owner is watching (G-4)
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	Progress.save_enabled = false
	Progress.reset()                       # a mid-game state so the panels have something to show
	Progress.day = 9
	Progress.coins = 260
	Progress.gear["shutter"] = 1
	Progress.gear["oil"] = 1
	Progress.gear["basket"] = 1
	Progress.seen = ["glowcap", "fen_pearl_rice"]
	Progress.recipes_known.append("rice_porridge")
	Progress.served = {"glowcap_skewer": 7, "glowcap_dumplings": 12, "rice_porridge": 3}
	Progress.mastery = {"glowcap_dumplings": 1}
	Progress.materials = {"tallow": 2}
	for i in 6:
		Progress.pantry.append({"id": "glowcap", "area": "hollow", "q": 0.9 - i * 0.08})
	for i in 4:
		Progress.pantry.append({"id": "fen_pearl_rice", "area": "fen", "q": 0.85})
	await get_tree().create_timer(2.0).timeout
	main._go_hub(false)
	await get_tree().create_timer(3.2).timeout
	await _shot("hub")
	main.open_panel("quick")
	await _shot("quick_menu")
	main.panel.close()
	main.open_panel("cart")
	await _shot("cart")
	main.panel.close()
	main.open_panel("board")
	await _shot("recipe_board")
	main.panel.close()
	await get_tree().create_timer(0.3).timeout
	main.open_market()
	await get_tree().create_timer(1.0).timeout
	await _shot("market_menu")
	main.market.autoplay = true
	main.market.auto_menu()
	await get_tree().create_timer(70.0).timeout      # game time (the bot plays at 4x): well into the evening
	await _shot("market_service")
	get_tree().quit()
