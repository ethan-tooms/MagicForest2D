class_name UIKit
extends RefCounted
## G-2: placeholder UI pieces in one style (dark plum panels, amber edge for what you can act on).

const BG := Color("#16141e")
const EDGE := Color("#ffb066")
const TEXT := Color("#ece6d6")
const DIM := Color("#8a8496")
const GOOD := Color("#9fe0a0")
const BAD := Color("#ff8a7a")


static func panel(pos: Vector2, size: Vector2) -> PanelContainer:
	var p := PanelContainer.new()
	p.position = pos
	p.custom_minimum_size = size
	var sb := StyleBoxFlat.new()
	sb.bg_color = BG
	sb.border_color = EDGE
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(10)
	sb.set_content_margin_all(22)
	p.add_theme_stylebox_override("panel", sb)
	return p


static func label(text: String, size := 22, col := TEXT, wrap := true) -> Label:
	"""wrap only inside containers (a free-floating label has no width and would wrap every letter)."""
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", col)
	if wrap:
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	return l


static func button(text: String, on_press: Callable, enabled := true) -> Button:
	var b := Button.new()
	b.text = text
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.add_theme_font_size_override("font_size", 21)
	b.disabled = not enabled
	b.focus_mode = Control.FOCUS_ALL
	var n := StyleBoxFlat.new()
	n.bg_color = Color("#221e2c")
	n.set_corner_radius_all(6)
	n.set_content_margin_all(10)
	var f := n.duplicate() as StyleBoxFlat
	f.bg_color = Color("#3a2e30")
	f.border_color = EDGE
	f.set_border_width_all(2)
	b.add_theme_stylebox_override("normal", n)
	b.add_theme_stylebox_override("hover", f)
	b.add_theme_stylebox_override("focus", f)
	b.add_theme_stylebox_override("pressed", f)
	b.add_theme_stylebox_override("disabled", n)
	b.add_theme_color_override("font_disabled_color", DIM)
	b.pressed.connect(on_press)
	return b


static func mats_text(mat: Dictionary) -> String:
	var parts := PackedStringArray()
	for m in mat:
		parts.append("%d %s" % [int(mat[m]), Progress.E["materials"][m]["name"]])
	return " + ".join(parts)
