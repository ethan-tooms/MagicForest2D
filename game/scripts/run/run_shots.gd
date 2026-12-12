extends Node
## G-1 capture: a screenshot of every clearing in the chain (one night seed), then quit.
##   godot --path game -- --run --run-shots [--run-seed=N]  ->  docs/run/g1/shots/<id>.png

var main: Node
const OUT := "res://../docs/run/g1/shots"


func _ready() -> void:
	# stay out of the owner's way: no keyboard focus, window parked off-screen (launch with --position -10000,-10000)
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_NO_FOCUS, true)
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	await get_tree().create_timer(1.0).timeout
	for id in RunGraph.NODES:
		main._load(id, RunGraph.node(id)["entry"], false)
		await get_tree().create_timer(1.6).timeout
		var img := get_viewport().get_texture().get_image()
		img.save_png(ProjectSettings.globalize_path(OUT).path_join("%s.png" % id))
		print("shot ", id)
	get_tree().quit()
