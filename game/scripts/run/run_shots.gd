extends Node
## G-1 capture: a screenshot of every clearing in the chain (one night seed), then quit.
##   godot --path game -- --run --run-shots [--run-seed=N]  ->  docs/run/g1/shots/<id>.png

var main: Node
const OUT := "res://../docs/run/g1/shots"


func _ready() -> void:
	# stay out of the owner's way: no keyboard focus, window parked off-screen (launch with --position -10000,-10000)
	if DisplayServer.window_get_position().x < -5000:     # parked off-screen: never take focus; on-screen: the owner is watching
		DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS, true)
	else:
		DisplayServer.window_move_to_foreground()     # on-screen: the owner is watching (G-4)
	var out := OUT if not GreyboxClearing.KIT_ON else "res://../docs/art/kit_all"     # G-4: every area in the owner's kits
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(out))
	await get_tree().create_timer(1.0).timeout
	for id in RunGraph.NODES:
		main._load(id, RunGraph.node(id)["entry"], false)
		await get_tree().create_timer(1.6).timeout
		var img := get_viewport().get_texture().get_image()
		img.save_png(ProjectSettings.globalize_path(out).path_join("%s.png" % id))
		print("shot ", id)
		if GreyboxClearing.KIT_ON:             # the kit sample: also the forager at the heart, and beside an ingredient
			var c: Node = main.clearing
			c.player.global_position = c.L["landmark"]["pos"] + Vector2(210, 240)
			c.camera.snap()
			await get_tree().create_timer(1.2).timeout
			get_viewport().get_texture().get_image().save_png(ProjectSettings.globalize_path(out).path_join("%s_heart.png" % id))
			if not c.spawns.is_empty() and c.spawns[0].get("kind", "") != "waystone":
				c.player.global_position = c.spawns[0]["pos"] + Vector2(20, 110)
				c.camera.snap()
				await get_tree().create_timer(1.2).timeout
				get_viewport().get_texture().get_image().save_png(ProjectSettings.globalize_path(out).path_join("%s_forage.png" % id))
		var cam: Camera2D = main.clearing.camera
		cam.set_process(false)                 # overview: the whole clearing at once (for layout review only)
		cam.limit_left = -100000
		cam.limit_top = -100000
		cam.limit_right = 100000
		cam.limit_bottom = 100000
		cam.global_position = Vector2(0, -120)
		cam.zoom = Vector2(0.36, 0.36)
		await get_tree().create_timer(0.5).timeout
		get_viewport().get_texture().get_image().save_png(ProjectSettings.globalize_path(out).path_join("%s_overview.png" % id))
	get_tree().quit()
