extends Node
## FS-3b-1 review capture: the forager's 8 view design keys standing in the clearing, lit by the game's shaders.
##   godot --path game -- --fs3b-views
## Reads assets/forest/clearing_01/anim/views/views.json (tools/art/paintkit/export_forager_views.py).
## W / SW / NW are E / SE / NE with scale.x = -1 (D-037).  The real forager is hidden; each still gets a contact
## shadow and its glow sprite.  Writes docs/slice/fs3b/fs3b_clearing.png (full frame) and fs3b_clearing_close.png
## (each figure cropped at 1x, shown x3), then quits.

var clearing: Node2D

const ORDER := ["s", "se", "e", "ne", "n", "nw", "w", "sw"]
const SPACING := 118.0
var _t := 0.0
var _done := false
var _positions: Array = []


func _ready() -> void:
	var dir: String = clearing.base_dir.path_join("anim/views")
	var meta: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(dir.path_join("views.json")))
	var p: ForestPlayer = clearing.player
	p.set_physics_process(false)
	p.set_process(false)
	var origin := p.global_position
	for c in p.get_children():
		if c is CanvasItem and c.name != "Shadow":
			(c as CanvasItem).visible = false
	var shadow_tex: Texture2D = load(clearing.base_dir.path_join(clearing.data["fx"]["shadows"]["player"]))
	var mul := CanvasItemMaterial.new()
	mul.blend_mode = CanvasItemMaterial.BLEND_MODE_MUL
	var foot := Vector2(meta["foot"][0], meta["foot"][1])
	var pad := float(meta["glow_pad"])
	var k := float(meta["glow_scale"])
	for i in ORDER.size():
		var d: String = ORDER[i]
		var info: Dictionary = meta["directions"][d]
		var key: String = meta["views"][info["view"]]["key"]
		var root := Node2D.new()
		root.name = "View_" + d
		root.position = origin + Vector2((i - 3.5) * SPACING, 40.0)
		if info["mirror"]:
			root.scale = Vector2(-1, 1)
		clearing.world.add_child(root)
		_positions.append(root.position)
		var sp := Sprite2D.new()
		var ct := CanvasTexture.new()
		ct.diffuse_texture = load(dir.path_join(key + ".png"))
		ct.normal_texture = load(dir.path_join(key + "_n.png"))
		ct.specular_texture = load(dir.path_join(key + "_e.png"))
		ct.specular_color = Color.WHITE
		sp.texture = ct
		sp.centered = false
		sp.offset = -foot
		sp.material = clearing._world_mat
		root.add_child(sp)
		var gl := Sprite2D.new()
		gl.texture = load(dir.path_join(key + "_g.png"))
		gl.centered = false
		gl.offset = -(foot + Vector2(pad, pad)) / k
		gl.scale = Vector2(k, k)
		gl.material = clearing._glow_mat
		sp.add_child(gl)
		var sh := Sprite2D.new()
		sh.texture = shadow_tex
		sh.centered = false
		sh.offset = -Vector2(shadow_tex.get_width() * 0.4, shadow_tex.get_height() / 2.4)
		sh.material = mul
		sh.z_index = -5
		root.add_child(sh)


func _process(delta: float) -> void:
	_t += delta
	if _done or _t < 2.0:
		return
	_done = true
	var out := ProjectSettings.globalize_path("res://").path_join("../docs/slice/fs3b").simplify_path()
	DirAccess.make_dir_recursive_absolute(out)
	var img := get_viewport().get_texture().get_image()
	img.save_png(out.path_join("fs3b_clearing.png"))
	var xf := get_viewport().get_canvas_transform()
	var w := 112
	var h := 190
	var sheet := Image.create(w * ORDER.size(), h, false, img.get_format())
	for i in _positions.size():
		var ps: Vector2 = xf * (_positions[i] as Vector2)
		var r := Rect2i(int(ps.x) - w / 2, int(ps.y) - h + 14, w, h)
		sheet.blit_rect(img, r, Vector2i(i * w, 0))
	sheet.resize(sheet.get_width() * 3, sheet.get_height() * 3, Image.INTERPOLATE_NEAREST)
	sheet.save_png(out.path_join("fs3b_clearing_close.png"))
	print("FS-3b views captured -> ", out)
	get_tree().quit()
