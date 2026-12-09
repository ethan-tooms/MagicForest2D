class_name ForagerAnim
extends Node2D
## FS-3b-2: the forager walks in 8 directions with rendered frames (D-034 = A).
##   5 painted views (S, SE, E, NE, N); W / SW / NW are E / SE / NE mirrored with scale.x = -1 (D-037).
##   Standing: the view's accepted still (anim/views/).  Walking: the view's walk sheet (anim/walk/): 16 frames for S/N,
##   24 for SE/NE, 32 for E (more where she crosses the screen faster, so a frame hold never slides the boot > 2 px).
## Facing comes from the ground velocity in 45-degree sectors, with hysteresis so she doesn't flicker on a diagonal.
## The walk phase is driven by distance along the ground (one cycle = cycle_ground_px), so the planted boot stays on the
## ground at any speed; the phase carries over when she turns.  The lantern light follows the painted lantern of the
## current direction (player.lantern_offset, eased over ~0.1 s).
## Origin = the foot point.  Sheets: tools/art/paintkit/export_forager_views.py (--walk).

# sector order, counter-clockwise from east in ground space (+y = toward the camera)
const DIRS := ["e", "se", "s", "sw", "w", "nw", "n", "ne"]
const WALK_SPEED_MIN := 8.0          # ground px/s: below this she is standing
const LANTERN_TAU := 0.035           # s: lantern light easing (≈ 0.1 s to settle)

var player: ForestPlayer
var direction := "s"
var phase := 0.0
var walking := false
var turns := 0                       # direction changes since start (captures count flicker)

var _walk_meta: Dictionary
var _views_meta: Dictionary
var _stills := {}                    # view -> Sprite2D
var _walks := {}                     # view -> Sprite2D (hframes)
var _cycle_px := 60.0
var _last_pos := Vector2.ZERO
var _lantern := Vector2.ZERO


func setup(p: ForestPlayer, forager_sprite: Sprite2D, anim_dir: String, world_mat: ShaderMaterial,
		glow_mat: ShaderMaterial, _look: Dictionary) -> void:
	player = p
	player.bob_enabled = false       # FS-2 step-bob retired: the frames carry the motion
	player.auto_facing = false       # this node decides which way she faces
	process_priority = -5            # after the player (-10), before the camera (0) and the lights (10)
	forager_sprite.visible = false   # the FS-1/FS-2 static sprite; the S still replaces it
	_views_meta = _json(anim_dir.path_join("views/views.json"))
	_walk_meta = _json(anim_dir.path_join("walk/walk.json"))
	_cycle_px = float(_walk_meta["cycle_ground_px"])
	for v: String in _walk_meta["views"]:
		var vm: Dictionary = _views_meta["views"][v]
		_stills[v] = _sprite(anim_dir.path_join("views").path_join(vm["key"]), 1,
			Vector2(_views_meta["foot"][0], _views_meta["foot"][1]), Vector2.ZERO, _views_meta, world_mat, glow_mat)
		var wm: Dictionary = _walk_meta["views"][v]
		var go: Array = wm.get("glow_origin", [0, 0])
		_walks[v] = _sprite(anim_dir.path_join("walk").path_join(wm["key"]), int(wm["frames"]),
			Vector2(wm["foot"][0], wm["foot"][1]), Vector2(go[0], go[1]), _walk_meta, world_mat, glow_mat)
	_last_pos = player.global_position
	_lantern = _lantern_target()
	_apply()


func _json(path: String) -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(path))


func _sprite(base: String, hframes: int, foot: Vector2, glow_origin: Vector2, meta: Dictionary,
		world_mat: ShaderMaterial, glow_mat: ShaderMaterial) -> Sprite2D:
	## glow_origin: where the (cropped) glow map's source region starts inside the frame, 1x px
	var s := Sprite2D.new()
	var ct := CanvasTexture.new()
	ct.diffuse_texture = load(base + ".png")
	ct.normal_texture = load(base + "_n.png")
	ct.specular_texture = load(base + "_e.png")
	ct.specular_color = Color.WHITE
	s.texture = ct
	s.hframes = hframes
	s.centered = false
	s.offset = -foot
	s.material = world_mat
	s.visible = false
	add_child(s)
	var gl := Sprite2D.new()
	gl.name = "Glow"
	gl.texture = load(base + "_g.png")
	gl.hframes = hframes
	gl.centered = false
	var pad := float(meta["glow_pad"])
	var k := float(meta["glow_scale"])
	gl.offset = -(foot - glow_origin + Vector2(pad, pad)) / k
	gl.scale = Vector2(k, k)
	gl.material = glow_mat
	s.add_child(gl)
	return s


# ------------------------------------------------------------------------------------------- per frame
func _process(delta: float) -> void:
	var pos := player.global_position
	var d := pos - _last_pos
	_last_pos = pos
	var g := Vector2(d.x, d.y / player.tuning.vertical_factor)
	var dist := g.length()
	walking = player.ground_speed() > WALK_SPEED_MIN
	if walking:
		var vg := Vector2(player.velocity.x, player.velocity.y / player.tuning.vertical_factor)
		_update_direction(vg)
		phase = fposmod(phase + dist / _cycle_px, 1.0)
	else:
		phase = 0.0
	var target := _lantern_target()
	_lantern = target + (_lantern - target) * exp(-delta / LANTERN_TAU)
	_apply()


func _update_direction(vg: Vector2) -> void:
	if vg.length() < 1.0:
		return
	var ang := rad_to_deg(atan2(vg.y, vg.x))                 # 0 = east, 90 = toward the camera (south)
	var cur := DIRS.find(direction) * 45.0
	var off := absf(wrapf(ang - cur, -180.0, 180.0))
	if off <= 22.5 + player.tuning.turn_hysteresis_deg:
		return
	var idx := int(roundf(wrapf(ang, 0.0, 360.0) / 45.0)) % 8
	if DIRS[idx] != direction:
		direction = DIRS[idx]
		turns += 1


func _info() -> Dictionary:
	return _views_meta["directions"][direction]


func _lantern_target() -> Vector2:
	var l: Array = _info()["lantern"]
	return Vector2(l[0], l[1])


func _apply() -> void:
	var info := _info()
	var view: String = info["view"]
	var mirror := -1.0 if info["mirror"] else 1.0
	scale.x = mirror
	player.facing = mirror
	player.lantern_offset = _lantern
	for v in _stills:
		(_stills[v] as Sprite2D).visible = (v == view) and not walking
		(_walks[v] as Sprite2D).visible = (v == view) and walking
	if walking:
		(_walks[view] as Sprite2D).frame = shown_frame()


func frames() -> int:
	return (_walks[view_name()] as Sprite2D).hframes


func shown_frame() -> int:
	return int(phase * frames()) % frames()


func shown_phase() -> float:
	return float(shown_frame()) / frames()


func view_name() -> String:
	return _info()["view"]


func cycle_px() -> float:
	return _cycle_px


func planted_boot_world() -> Array:
	"""[boot index in contact (or -1), world position of its sole] for the frame on screen (from walk.json)."""
	if not walking:
		return [-1, Vector2.ZERO]
	var vm: Dictionary = _walk_meta["views"][view_name()]
	var f := shown_frame()
	var contact: Array = vm["contact"][f]
	var i := 0 if contact[0] and not contact[1] else (1 if contact[1] and not contact[0] else -1)
	if i < 0:
		return [-1, Vector2.ZERO]       # double support: not a clean single-boot sample
	var b: Array = vm["boots"][f][i]
	return [i, global_position + Vector2(float(b[0]) * scale.x, float(b[1]))]
