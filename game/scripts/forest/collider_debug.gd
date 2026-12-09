class_name ColliderDebug
extends Node2D
## FS-2 debug view (F7): draws every collision polygon of `source` and the player's foot capsule.

var source: Node


func _process(_delta: float) -> void:
	if visible:
		queue_redraw()


func _draw() -> void:
	if source == null:
		return
	for c in source.get_children():
		var cp := c as CollisionPolygon2D
		if cp == null:
			continue
		var pts := cp.polygon
		if cp.build_mode == CollisionPolygon2D.BUILD_SEGMENTS:
			draw_polyline(pts, Color(1.0, 0.85, 0.2, 0.9), 3.0)
		else:
			draw_colored_polygon(pts, Color(1.0, 0.25, 0.25, 0.28))
			var closed := pts.duplicate()
			closed.append(pts[0])
			draw_polyline(closed, Color(1.0, 0.35, 0.3, 0.95), 2.0)
	var p := get_parent().get("player") as Node2D
	if p:
		var foot := p.get_node("Foot") as CollisionShape2D
		var cap := foot.shape as CapsuleShape2D
		var r := cap.radius
		var half := cap.height / 2.0 - r
		var o := p.global_position
		draw_line(o + Vector2(-half, 0), o + Vector2(half, 0), Color(0.3, 1.0, 0.6), r * 2.0)
		draw_circle(o + Vector2(-half, 0), r, Color(0.3, 1.0, 0.6))
		draw_circle(o + Vector2(half, 0), r, Color(0.3, 1.0, 0.6))
