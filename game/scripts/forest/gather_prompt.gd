extends Node2D
## FS-5 placeholder prompt (Art Bible §13, forest UI: carved wood, cream glyph): E on a keyboard, A on a gamepad.

var pad := false:
	set(v):
		if v != pad:
			pad = v
			queue_redraw()


func _draw() -> void:
	var r := Rect2(-14, -14, 28, 28)
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.2, 0.13, 0.09, 0.92)
	sb.border_color = Color(0.48, 0.33, 0.2)
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(7)
	sb.shadow_color = Color(0, 0, 0, 0.35)
	sb.shadow_size = 3
	draw_style_box(sb, r)
	var f := ThemeDB.fallback_font
	var s := "A" if pad else "E"
	var w := f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, 18).x
	draw_string(f, Vector2(-w / 2.0, 6.5), s, HORIZONTAL_ALIGNMENT_LEFT, -1, 18, Color(0.96, 0.89, 0.76))
