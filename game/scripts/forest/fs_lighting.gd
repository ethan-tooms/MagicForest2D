class_name FsLighting
extends Node
## Owns the forest's light list and uploads it to the global shader parameters used by
## shaders/forest/fs_light.gdshaderinc (one row per light in a small float texture).
## Lights with an "attach" target follow that node (the lantern follows the forager, mirrored with its "facing").

const MAX_LIGHTS := 32

var lights: Array[Dictionary] = []      # {pool, pos, radius, color, power, height, attach_node?}
var _img: Image
var _tex: ImageTexture
var _dirty := true


func _ready() -> void:
	process_priority = 10   # after the player (-10) and the camera (0)
	_img = Image.create_empty(3, MAX_LIGHTS, false, Image.FORMAT_RGBAF)
	_tex = ImageTexture.create_from_image(_img)
	RenderingServer.global_shader_parameter_set("fs_light_data", _tex)


func set_look(look: Dictionary) -> void:
	var amb: Array = look["ambient"]
	RenderingServer.global_shader_parameter_set("fs_ambient", Vector4(amb[0], amb[1], amb[2], 1.0))
	var rim := Color(look["moon_rim_color"]) * float(look["moon_rim_k"])
	RenderingServer.global_shader_parameter_set("fs_moon_rim", Vector4(rim.r, rim.g, rim.b, 1.0))


func add_light(d: Dictionary, attach_node: Node2D = null) -> void:
	var l := {
		"name": d.get("name", ""),
		"pool": Vector2(d["pool"][0], d["pool"][1]),
		"pos": Vector2(d["pos"][0], d["pos"][1]),
		"radius": Vector2(d["radius"][0], d["radius"][1]),
		"color": Color(d["color"]),
		"power": float(d["power"]),
		"height": float(d["height"]),
		"node": attach_node,
	}
	lights.append(l)
	_dirty = true


func light_count() -> int:
	return mini(lights.size(), MAX_LIGHTS)


func _process(_delta: float) -> void:
	for l in lights:
		if l["node"] != null:
			_dirty = true
			break
	if _dirty:
		_upload()


func _upload() -> void:
	var n := light_count()
	for i in n:
		var l: Dictionary = lights[i]
		var off := Vector2.ZERO
		var flip := Vector2.ONE
		if l["node"] != null and is_instance_valid(l["node"]):
			off = (l["node"] as Node2D).global_position
			var f = l["node"].get("facing")
			if f != null:
				flip.x = f   # the lantern hand mirrors with the forager
		var pool: Vector2 = l["pool"] * flip + off
		var pos: Vector2 = l["pos"] * flip + off
		var r: Vector2 = l["radius"]
		var c: Color = l["color"]
		_img.set_pixel(0, i, Color(pool.x, pool.y, r.x, r.y))
		_img.set_pixel(1, i, Color(pos.x, pos.y, l["height"], l["power"]))
		_img.set_pixel(2, i, Color(c.r, c.g, c.b, 1.0))
	_tex.update(_img)
	RenderingServer.global_shader_parameter_set("fs_light_count", n)
	_dirty = false
