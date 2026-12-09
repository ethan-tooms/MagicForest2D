class_name FsOcclusion
extends Node
## FS-4: feeds the world shader's occlusion globals every frame (shaders/forest/fs_world.gdshader).
##   Actor windows (up to 4): an ellipse round each actor's body; occluders (props >= 150 px tall) drawn in front of an
##   actor turn see-through inside it, ramping in over the first `depth_ramp_px` of depth so crossing a foot line
##   doesn't pop.  Actor 0 is the forager; actor 1 the snoutroot (static until FS-7).
##   Silhouette: the forager's current animation frame (texture, frame rect, foot, mirror), so occluders in front of
##   her draw her outline (and a plum fill outside the window) exactly in her pose.
## Runs after ForagerAnim (-5) has chosen the frame, before the frame is drawn.

const WINDOW_ALPHA := 0.4            # occluder opacity at the window centre
const DEPTH_RAMP_PX := 12.0
const FILL := 0.45
const RIM := 0.8
const PLAYER_WINDOW := Vector4(0.0, -64.0, 48.0, 80.0)     # centre offset from the foot (x, y), radii (x, y), px
const CREATURE_WINDOW := Vector4(0.0, -34.0, 52.0, 42.0)

var player: ForestPlayer
var anim: ForagerAnim
var creature: Node2D
var enabled := true


func setup(p: ForestPlayer, a: ForagerAnim, c: Node2D) -> void:
	player = p
	anim = a
	creature = c
	process_priority = 6
	RenderingServer.global_shader_parameter_set("fs_occ_style", Vector4(WINDOW_ALPHA, DEPTH_RAMP_PX, FILL, RIM))
	_update()


func _process(_delta: float) -> void:
	_update()


func _window(foot: Vector2, w: Vector4) -> Vector4:
	return Vector4(foot.x + w.x, foot.y + w.y, w.z, w.w)


func _update() -> void:
	var k := Vector4.ZERO
	var feet := Vector4.ZERO
	var pf := player.global_position
	RenderingServer.global_shader_parameter_set("fs_occ0", _window(pf, PLAYER_WINDOW))
	feet.x = pf.y
	k.x = 1.0 if enabled else 0.0
	if creature and creature.visible:
		var cf := creature.global_position
		RenderingServer.global_shader_parameter_set("fs_occ1", _window(cf, CREATURE_WINDOW))
		feet.y = cf.y
		k.y = 1.0 if enabled else 0.0
	RenderingServer.global_shader_parameter_set("fs_occ_foot", feet)
	RenderingServer.global_shader_parameter_set("fs_occ_k", k)
	var s := anim.current_sprite()
	var tex := (s.texture as CanvasTexture).diffuse_texture
	var tw := float(tex.get_width())
	var th := float(tex.get_height())
	var fw := tw / s.hframes
	RenderingServer.global_shader_parameter_set("fs_sil_tex", tex)
	RenderingServer.global_shader_parameter_set("fs_sil_rect", Vector4(s.frame * fw / tw, 0.0, fw / tw, 1.0))
	RenderingServer.global_shader_parameter_set("fs_sil_xf", Vector4(s.global_position.x, s.global_position.y,
		signf(anim.scale.x), 1.0 if enabled else 0.0))
	RenderingServer.global_shader_parameter_set("fs_sil_frame", Vector4(-s.offset.x, -s.offset.y, fw, th))


func occluders_in_front(world: Node2D) -> Array:
	"""Occluder sprites drawn in front of the forager whose rect overlaps her window (debug view, probes)."""
	var out := []
	var pf := player.global_position
	var win := Rect2(pf.x + PLAYER_WINDOW.x - PLAYER_WINDOW.z, pf.y + PLAYER_WINDOW.y - PLAYER_WINDOW.w,
		PLAYER_WINDOW.z * 2.0, PLAYER_WINDOW.w * 2.0)
	for c in world.get_children():
		if c is Sprite2D and c.get_meta("occluder", false) and c.global_position.y > pf.y:
			if (c as Sprite2D).get_rect().abs().size.x > 0.0:
				var r: Rect2 = (c as Sprite2D).get_global_transform() * (c as Sprite2D).get_rect()
				if r.abs().intersects(win):
					out.append(c)
	return out
