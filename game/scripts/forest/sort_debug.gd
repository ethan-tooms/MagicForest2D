class_name SortDebug
extends Node2D
## FS-4 debug view (F9): every sprite's sort point (orange = occluder, cyan = a strip of a sliced long prop, grey =
## other), the sliced props' sort lines, the forager's sort line and see-through window, and red outlines on the
## occluders currently drawn in front of her.

var clearing: Node2D


func _process(_delta: float) -> void:
	if visible:
		queue_redraw()


func _draw() -> void:
	var world: Node2D = clearing.world
	var player: Node2D = clearing.player
	var font := ThemeDB.fallback_font
	for c in world.get_children():
		var s := c as Sprite2D
		if s == null:
			continue
		var occ: bool = s.get_meta("occluder", false)
		var strip := s.region_enabled
		var col := Color(0.2, 0.9, 1.0) if strip else (Color(1.0, 0.6, 0.15) if occ else Color(0.75, 0.75, 0.75, 0.7))
		draw_circle(s.global_position, 4.0 if (occ or strip) else 2.5, col)
	# sort lines of sliced props: through their strips' sort points
	var lines := {}
	for e in clearing.sort_strips:
		var pl: PackedVector2Array = lines.get(e[1], PackedVector2Array())
		pl.append((e[0] as Node2D).global_position)
		lines[e[1]] = pl                 # packed arrays are values: store the appended copy back
	for k in lines:
		draw_polyline(lines[k], Color(0.2, 0.9, 1.0, 0.9), 2.0)
	if player == null:
		return
	var pf := player.global_position
	draw_line(pf + Vector2(-140, 0), pf + Vector2(140, 0), Color(0.4, 1.0, 0.5, 0.9), 2.0)
	draw_circle(pf, 5.0, Color(0.4, 1.0, 0.5))
	var w := FsOcclusion.PLAYER_WINDOW
	var pts := PackedVector2Array()
	for i in 33:
		var a := TAU * i / 32.0
		pts.append(pf + Vector2(w.x, w.y) + Vector2(cos(a) * w.z, sin(a) * w.w))
	draw_polyline(pts, Color(0.4, 1.0, 0.5, 0.8), 1.5)
	if clearing.occlusion:
		for o in clearing.occlusion.occluders_in_front(world):
			var sp := o as Sprite2D
			var r: Rect2 = (sp.get_global_transform() * sp.get_rect()).abs()
			draw_rect(r, Color(1.0, 0.25, 0.25, 0.9), false, 2.0)
			draw_string(font, r.position + Vector2(4, 16), "in front", HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color(1, 0.4, 0.4))
