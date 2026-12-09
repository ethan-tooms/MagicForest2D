class_name FsLighting
extends Node
## Owns the forest's light list and uploads it to the global shader parameters used by
## shaders/forest/fs_light.gdshaderinc (one row per light in a small float texture).
## Lights with an "attach" target follow that node (the lantern follows the forager, mirrored with its "facing").

const MAX_LIGHTS := 32
const LANTERN_POS0 := Vector2(43, -92)   # the authored lantern light position (S view) in clearing_01.json

var lights: Array[Dictionary] = []      # {pool, pos, radius, color, power, height, attach_node?}
var _img: Image
var _tex: ImageTexture
var _dirty := true
# FS-6 (scripts/forest/fs_env.gd): motion clock, pulse strength, lantern state
var uploaded := {}                      # light name -> power sent this frame (probes; absent = left out)
var _clock := 0.0
var _pulse_k := 0.0
var _lantern := {"power": 1.0, "radius": 1.0, "spill": 1.0, "flicker": 0.0, "jitter": Vector2.ZERO}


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
	l["pos0"] = LANTERN_POS0 if attach_node != null else l["pos"]
	lights.append(l)
	_dirty = true


func find(light_name: String) -> Dictionary:
	for l in lights:
		if l["name"] == light_name:
			return l
	return {}


func set_power(light_name: String, power: float) -> void:
	## FS-5: a glowcap cluster's light dims as its caps are picked
	var l := find(light_name)
	if not l.is_empty():
		l["power"] = power
		_dirty = true


func set_pulse(light_name: String, amount: float, period: float, phase: float, mode: float, root: Vector2) -> void:
	## FS-6: the light pulses with the glow that casts it (same formula as fs_pulse_at in fs_light.gdshaderinc)
	var l := find(light_name)
	if not l.is_empty():
		l["pulse"] = [amount, period * (0.85 + 0.3 * fposmod(absf(root.x) * 0.0137, 1.0)),
			phase + root.x * 0.013 + root.y * 0.021, mode]


func set_clock(t: float, pulse_k: float) -> void:
	_clock = t
	_pulse_k = pulse_k
	_dirty = true


func set_lantern(power_k: float, radius_k: float, spill_k: float, flicker: float, jitter: Vector2) -> void:
	## FS-6: bright/dim easing (power and radius) and the flame's flicker (power and a sub-pixel jitter)
	_lantern = {"power": power_k, "radius": radius_k, "spill": spill_k, "flicker": flicker, "jitter": jitter}
	_dirty = true


static func pulse_value(p: Array, t: float) -> float:
	if float(p[3]) < 0.5:
		return sin(TAU * t / float(p[1]) + float(p[2]))
	var ph := float(p[2])
	return 0.5 * sin(t * 13.1 + ph) + 0.3 * sin(t * 23.7 + ph * 2.0) + 0.2 * sin(t * 7.3 + ph * 0.5)


func light_count() -> int:
	var n := 0
	for l in lights:
		if float(l["power"]) > 0.0:
			n += 1
	return mini(n, MAX_LIGHTS)


func _process(_delta: float) -> void:
	for l in lights:
		if l["node"] != null:
			_dirty = true
			break
	if _dirty:
		_upload()


func _upload() -> void:
	## lights at power 0 (FS-5: an empty glowcap cluster, the held-cap light when nothing is held) are left out
	var n := 0
	uploaded.clear()
	uploaded["_flicker"] = _lantern["flicker"]
	for l: Dictionary in lights:
		if n >= MAX_LIGHTS:
			break
		if float(l["power"]) <= 0.0:
			continue
		var i := n
		n += 1
		var off := Vector2.ZERO
		var flip := Vector2.ONE
		var lo = null
		if l["node"] != null and is_instance_valid(l["node"]):
			off = (l["node"] as Node2D).global_position
			var f = l["node"].get("facing")
			if f != null:
				flip.x = f   # the lantern hand mirrors with the forager
			lo = l["node"].get("lantern_offset")
		var pool: Vector2 = l["pool"] * flip + off
		var pos: Vector2 = l["pos"] * flip + off
		if lo is Vector2:
			# FS-3b-2: the lantern sits where the current direction's painting has it (offset already mirrored);
			# the light keeps its authored offset from the lantern, and the lantern's own pool stays under it
			pos = off + lo + (l["pos"] - l["pos0"]) * flip
			if l["name"] == "lantern":
				pool = Vector2(pos.x, off.y + l["pool"].y)
		var r: Vector2 = l["radius"]
		var c: Color = l["color"]
		var pw := float(l["power"])
		if l.has("pulse") and _pulse_k > 0.0:
			pw *= 1.0 + float(l["pulse"][0]) * _pulse_k * pulse_value(l["pulse"], _clock)
		if l["node"] != null and l["name"] in ["lantern", "lantern_spill"]:
			if l["name"] == "lantern":
				pw *= float(_lantern["power"]) * (1.0 + float(_lantern["flicker"]))
				r *= float(_lantern["radius"])
				pos += _lantern["jitter"]
			else:
				pw *= float(_lantern["spill"]) * (1.0 + float(_lantern["flicker"]))
			if pw <= 0.001:
				n -= 1
				continue
		_img.set_pixel(0, i, Color(pool.x, pool.y, r.x, r.y))
		_img.set_pixel(1, i, Color(pos.x, pos.y, l["height"], pw))
		uploaded[l["name"]] = pw
		_img.set_pixel(2, i, Color(c.r, c.g, c.b, 1.0))
	_tex.update(_img)
	RenderingServer.global_shader_parameter_set("fs_light_count", n)
	_dirty = false
